#!/usr/bin/env python3
"""Version 5.1: provenance-preserving transcript structuring with resilient semantic stages.

Changes from v5:
- Reuses the v5 structure checkpoint when compatible.
- Unknown-section title generation uses bounded representative context.
- Unknown-title work is checkpointed independently, so cancellation/resume does not
  repeat completed title calls.
- File-level topic discovery uses a compact document representation (section titles
  plus short excerpts) rather than rereading the full transcript in ~50 batches.
- Topic discovery and normalization are independently checkpointed.
- All stdout/stderr activity is written to a logfile as well as the console.
- Ollama prompt/eval token counts are accumulated from every completed API response.
- The FINAL log event, including normal completion, error, or Ctrl-C cancellation,
  reports cumulative input and output tokens observed up to that point.

The LLM never rewrites source transcript content. Python reconstructs the transcript
from the original utterances.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import requests
import yaml
from pydantic import BaseModel, Field, ValidationError

DEFAULT_MODEL = "gemma3:4b"
DEFAULT_OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_COURSE = "Advanced Certificate Programme in Agentic AI and RAG Engineering"
CHECKPOINT_VERSION = 51
STRUCTURE_CHECKPOINT_VERSION = 5
MAX_SECTION_TITLE = 120
MAX_DISCOVERED_TOPICS = 15
MAX_UNKNOWN_TITLE_CHARS = 4500
MAX_SECTION_EXCERPT_CHARS = 450
OLLAMA_TIMEOUT = 600

TS = re.compile(
    r"^\s*(\d{1,2}:\d{2}:\d{2}(?:[.,]\d{1,3})?)\s*(?:-->|->|–>|—>)\s*"
    r"(\d{1,2}:\d{2}:\d{2}(?:[.,]\d{1,3})?)\s*$"
)
SP = re.compile(r"^\s*([^:\n]{1,150}):\s*(.*)$")
VTT_HEADER = re.compile(r"^WEBVTT(?:\s+.*)?$", re.IGNORECASE)
VTT_CUE_NUMBER = re.compile(r"^\d+$")


@dataclass
class Utterance:
    utterance_id: str
    speaker: str
    start: str
    end: str
    raw_text: str
    sequence: int


class SectionRange(BaseModel):
    heading: str
    start_utterance_id: str
    end_utterance_id: str


class StructureAnalysis(BaseModel):
    sections: list[SectionRange] = Field(default_factory=list, min_length=1)


class TitleResult(BaseModel):
    heading: str = Field(min_length=1, max_length=MAX_SECTION_TITLE)


class TopicDiscovery(BaseModel):
    topics: list[str] = Field(default_factory=list, max_length=MAX_DISCOVERED_TOPICS)


class TopicMapping(BaseModel):
    generated_topic: str
    glossary_term: str | None = None
    confidence: str = "medium"
    rationale: str = ""


class TopicNormalization(BaseModel):
    mappings: list[TopicMapping] = Field(default_factory=list)


class TokenTracker:
    """Cumulative Ollama token usage observed from successful API responses."""

    def __init__(self) -> None:
        self.input_tokens = 0
        self.output_tokens = 0
        self.calls = 0
        self.failed_calls = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def add_response(self, response_json: dict[str, Any]) -> None:
        # Ollama /api/chat reports prompt_eval_count and eval_count.
        self.input_tokens += int(response_json.get("prompt_eval_count") or 0)
        self.output_tokens += int(response_json.get("eval_count") or 0)
        self.calls += 1

    def add_failure(self) -> None:
        self.failed_calls += 1

    def summary(self) -> str:
        return (
            f"TOKEN_USAGE input={self.input_tokens} output={self.output_tokens} "
            f"total={self.total_tokens} successful_calls={self.calls} failed_calls={self.failed_calls}"
        )


class ConsoleAndFileHandler(logging.Handler):
    """Kept for compatibility if a caller wants one handler; normal setup uses two handlers."""
    def emit(self, record: logging.LogRecord) -> None:
        pass


def setup_logger(log_path: Path) -> logging.Logger:
    logger = logging.getLogger("zoom_processor_v5_1")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    logger.propagate = False

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    file_handler = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(console)
    logger.addHandler(file_handler)
    return logger


def parse_transcript(text: str) -> list[Utterance]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").splitlines()
    out: list[Utterance] = []
    start = end = speaker = None
    body: list[str] = []

    def flush() -> None:
        nonlocal start, end, speaker, body
        txt = " ".join(x.strip() for x in body if x.strip()).strip()
        if txt and start is not None:
            n = len(out) + 1
            out.append(Utterance(f"U{n:05d}", speaker or "Unknown", start or "", end or "", txt, n))
        start = end = speaker = None
        body = []

    for line0 in lines:
        line = line0.strip()
        if not line:
            continue
        if VTT_HEADER.match(line) or VTT_CUE_NUMBER.fullmatch(line):
            continue
        m = TS.match(line)
        if m:
            flush()
            start = m.group(1).replace(",", ".")
            end = m.group(2).replace(",", ".")
            continue
        if start is not None and speaker is None:
            m = SP.match(line)
            if m:
                speaker = m.group(1).strip()
                body.append(m.group(2).strip())
                continue
        if start is None:
            continue
        body.append(line)
    flush()
    if not out:
        raise ValueError("No transcript utterances could be parsed. Check the TXT format.")
    return out


def load_glossary(path: Path) -> list[dict[str, str]]:
    df = pd.read_csv(path)
    if "term" not in df.columns:
        raise ValueError("Glossary must contain a 'term' column.")
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for _, r in df.iterrows():
        term = str(r.get("term", "")).strip()
        if term and term.casefold() not in seen:
            seen.add(term.casefold())
            out.append({k: str(r.get(k, "") or "").strip() for k in ("term", "definition", "category", "context")})
    if not out:
        raise ValueError("Glossary contains no usable terms.")
    return out


def glossary_text(glossary: list[dict[str, str]]) -> str:
    return "\n".join(f"- {x['term']}" for x in glossary)


def call_gemma(
    prompt: str,
    model: str,
    url: str,
    schema: dict[str, Any],
    tracker: TokenTracker,
    logger: logging.Logger,
    timeout: int = OLLAMA_TIMEOUT,
) -> dict[str, Any]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a strict transcript analysis engine. Do not rewrite source transcript content. Return only the JSON object required by the supplied schema."},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "format": schema,
        "options": {"temperature": 0},
    }
    started = time.monotonic()
    try:
        r = requests.post(url, json=payload, timeout=timeout)
        r.raise_for_status()
    except requests.exceptions.HTTPError as e:
        tracker.add_failure()
        if r.status_code == 404:
            raise RuntimeError(f"Ollama returned HTTP 404 for {url}. Verify Ollama is running and this is the /api/chat endpoint.") from e
        raise RuntimeError(f"Ollama returned HTTP {r.status_code}: {r.text[:1500]}") from e
    except requests.exceptions.ConnectionError as e:
        tracker.add_failure()
        raise RuntimeError(f"Could not connect to Ollama at {url}. Start Ollama and verify localhost:11434.") from e
    except requests.exceptions.Timeout as e:
        tracker.add_failure()
        raise RuntimeError(f"Ollama timed out after {timeout} seconds.") from e

    elapsed = time.monotonic() - started
    try:
        response_json = r.json()
        tracker.add_response(response_json)
    except Exception as e:
        tracker.add_failure()
        raise RuntimeError(f"Unexpected Ollama response:\n{r.text[:4000]}") from e

    logger.info(
        "LLM_CALL elapsed=%.1fs input=%s output=%s cumulative_input=%s cumulative_output=%s",
        elapsed,
        response_json.get("prompt_eval_count", 0),
        response_json.get("eval_count", 0),
        tracker.input_tokens,
        tracker.output_tokens,
    )
    try:
        content = response_json["message"]["content"]
        parsed = json.loads(content)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Gemma returned text that was not valid JSON. Model output:\n{content[:5000]}") from e
    except Exception as e:
        raise RuntimeError(f"Unexpected Ollama response:\n{r.text[:4000]}") from e
    if not isinstance(parsed, dict):
        raise RuntimeError(f"Gemma returned JSON of type {type(parsed).__name__}; expected an object.")
    return parsed


def batch_by_chars(utterances: list[Utterance], max_chars: int) -> list[list[Utterance]]:
    out: list[list[Utterance]] = []
    cur: list[Utterance] = []
    n = 0
    for u in utterances:
        sz = len(u.raw_text) + 120
        if cur and n + sz > max_chars:
            out.append(cur)
            cur = []
            n = 0
        cur.append(u)
        n += sz
    if cur:
        out.append(cur)
    return out


def source_text(batch: list[Utterance]) -> str:
    return "\n\n".join(f"[{u.utterance_id}] {u.start} --> {u.end} | {u.speaker}\n{u.raw_text}" for u in batch)


def structure_prompt(batch: list[Utterance]) -> str:
    return f"""TASK: Identify the discussion sections in this transcript segment.

This is a STRUCTURE task, not a summarization or rewriting task. Python owns the source transcript and will reconstruct the final Markdown from original utterances.

Rules:
1. Cover utterances {batch[0].utterance_id} through {batch[-1].utterance_id} exactly once.
2. Sections must be contiguous and non-overlapping.
3. The first section starts at {batch[0].utterance_id}; the final section ends at {batch[-1].utterance_id}.
4. Create a new section when the main subject changes.
5. If the discussion returns to an earlier subject, create a new contiguous section.
6. Use only the exact supplied utterance IDs.
7. Each heading must be a concise topic-oriented description of the discussion.
8. Do not use the glossary or attempt controlled-vocabulary matching.
9. Do not output transcript text, speaker names, timestamps, or evidence IDs.
10. Avoid headings that describe only an isolated sentence or trivial detail.
11. Prefer useful sections containing several related utterances over many tiny sections.
12. If a meaningful title cannot be determined, use exactly "Unknown".
13. Return only the JSON object required by the schema.

UTTERANCES:
{source_text(batch)}
"""


def validate_structure(analysis: StructureAnalysis, batch: list[Utterance]) -> StructureAnalysis:
    if not analysis.sections:
        raise RuntimeError("Gemma returned no sections for a non-empty batch.")
    valid_ids = [u.utterance_id for u in batch]
    valid_set = set(valid_ids)
    position = {uid: i for i, uid in enumerate(valid_ids)}
    expected_start = 0
    cleaned: list[SectionRange] = []
    for i, section in enumerate(analysis.sections, 1):
        if section.start_utterance_id not in valid_set or section.end_utterance_id not in valid_set:
            raise RuntimeError(f"Section {i} contains an invalid utterance range.")
        start = position[section.start_utterance_id]
        end = position[section.end_utterance_id]
        if start > end or start != expected_start:
            raise RuntimeError(f"Section {i} is not contiguous or has a reversed range.")
        heading = section.heading.strip()[:MAX_SECTION_TITLE] or "Unknown"
        cleaned.append(SectionRange(heading=heading, start_utterance_id=section.start_utterance_id, end_utterance_id=section.end_utterance_id))
        expected_start = end + 1
    if expected_start != len(valid_ids):
        raise RuntimeError("Gemma did not cover the complete batch.")
    return StructureAnalysis(sections=cleaned)


def analyze_structure(batch: list[Utterance], model: str, url: str, tracker: TokenTracker, logger: logging.Logger) -> StructureAnalysis:
    schema = StructureAnalysis.model_json_schema()
    prompt = structure_prompt(batch)
    last_error: Exception | None = None
    for attempt in range(1, 3):
        try:
            raw = call_gemma(prompt, model, url, schema, tracker, logger)
            return validate_structure(StructureAnalysis.model_validate(raw), batch)
        except (ValidationError, RuntimeError) as e:
            last_error = e
            if attempt == 1:
                prompt += "\nRETRY: Return only JSON. Cover the entire supplied range contiguously and exactly once. Use Unknown if needed."
    logger.warning("Structure pass failed for %s -> %s; using one Unknown section. Last error: %s", batch[0].utterance_id, batch[-1].utterance_id, last_error)
    return StructureAnalysis(sections=[SectionRange(heading="Unknown", start_utterance_id=batch[0].utterance_id, end_utterance_id=batch[-1].utterance_id)])


def is_unknown_heading(heading: str) -> bool:
    normalized = re.sub(r"\s+", " ", heading.strip().casefold())
    return normalized in {"unknown", "unclassified discussion", "unclassified", "unknown discussion"}


def section_utterances(section: SectionRange, byid: dict[str, Utterance]) -> list[Utterance]:
    return [byid[f"U{i:05d}"] for i in range(byid[section.start_utterance_id].sequence, byid[section.end_utterance_id].sequence + 1)]


def bounded_section_context(utterances: list[Utterance], max_chars: int = MAX_UNKNOWN_TITLE_CHARS) -> str:
    text = source_text(utterances)
    if len(text) <= max_chars:
        return text
    # Beginning, middle and end provide more coverage than simply truncating.
    third = max_chars // 3
    middle_start = max(0, len(text) // 2 - third // 2)
    return text[:third] + "\n...[middle context abbreviated]...\n" + text[middle_start:middle_start + third] + "\n...[context abbreviated]...\n" + text[-third:]


def unknown_title_prompt(section: SectionRange, utterances: list[Utterance]) -> str:
    return f"""TASK: Give this transcript section a useful descriptive title.

The section is currently titled Unknown because the first structure pass did not produce a useful title. Infer the main subject from the discussion.

Rules:
- Return one concise topic-oriented title, not a sentence.
- Prefer the subject being taught/discussed over a description of the conversation.
- Do not invent information not supported by the transcript.
- Do not use a glossary or controlled vocabulary.
- Do not summarize the transcript.
- Do not include speaker names or utterance IDs.
- Avoid generic titles such as Discussion, Miscellaneous, or Unknown.
- Return only the JSON object required by the schema.

SECTION RANGE: {section.start_utterance_id} -> {section.end_utterance_id}

UTTERANCES (bounded representative context):
{bounded_section_context(utterances)}
"""


def load_semantic_checkpoint(path: Path, signature: str) -> dict[str, Any]:
    if not path.exists():
        return {"signature": signature, "unknown_titles": {}, "topics": None, "mappings": None}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("checkpoint_version") != CHECKPOINT_VERSION or data.get("signature") != signature:
        return {"signature": signature, "unknown_titles": {}, "topics": None, "mappings": None}
    return data


def save_semantic_checkpoint(path: Path, data: dict[str, Any]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def retitle_unknown_sections(
    analysis: StructureAnalysis,
    utterances: list[Utterance],
    model: str,
    url: str,
    tracker: TokenTracker,
    logger: logging.Logger,
    checkpoint_path: Path,
    semantic_state: dict[str, Any],
) -> StructureAnalysis:
    byid = {u.utterance_id: u for u in utterances}
    schema = TitleResult.model_json_schema()
    cached = semantic_state.setdefault("unknown_titles", {})
    unknowns = [s for s in analysis.sections if is_unknown_heading(s.heading)]
    logger.info("Unknown-title stage: %d section(s) require title generation.", len(unknowns))
    for idx, section in enumerate(unknowns, 1):
        key = f"{section.start_utterance_id}:{section.end_utterance_id}"
        if key in cached and cached[key]:
            section.heading = cached[key]
            logger.info("Unknown-title stage: reused checkpoint %d/%d: %s -> %s", idx, len(unknowns), key, cached[key])
            continue
        logger.info("Unknown-title stage: %d/%d: %s -> %s", idx, len(unknowns), section.start_utterance_id, section.end_utterance_id)
        prompt = unknown_title_prompt(section, section_utterances(section, byid))
        title = None
        last_error: Exception | None = None
        for attempt in range(1, 3):
            try:
                raw = call_gemma(prompt, model, url, schema, tracker, logger)
                candidate = TitleResult.model_validate(raw).heading.strip()[:MAX_SECTION_TITLE]
                if candidate and not is_unknown_heading(candidate):
                    title = candidate
                    break
                raise RuntimeError("Gemma returned a generic/unknown title.")
            except (ValidationError, RuntimeError) as e:
                last_error = e
                if attempt == 1:
                    prompt += "\nRETRY: Return one specific topic-oriented title, not Unknown."
        if title:
            section.heading = title
            cached[key] = title
        else:
            logger.warning("Could not retitle %s -> %s; keeping Unknown. Last error: %s", section.start_utterance_id, section.end_utterance_id, last_error)
            cached[key] = ""
        save_semantic_checkpoint(checkpoint_path, semantic_state)
    return analysis


def merge_structure(analyses: list[StructureAnalysis], byid: dict[str, Utterance]) -> StructureAnalysis:
    sections: list[SectionRange] = []
    for analysis in analyses:
        for s in analysis.sections:
            if sections and sections[-1].heading.casefold() == s.heading.casefold() and byid[sections[-1].end_utterance_id].sequence + 1 == byid[s.start_utterance_id].sequence:
                sections[-1].end_utterance_id = s.end_utterance_id
            else:
                sections.append(s)
    return StructureAnalysis(sections=sections)


def validate_final_coverage(analysis: StructureAnalysis, utterances: list[Utterance]) -> None:
    byid = {u.utterance_id: u for u in utterances}
    covered: list[str] = []
    for s in analysis.sections:
        covered.extend(f"U{i:05d}" for i in range(byid[s.start_utterance_id].sequence, byid[s.end_utterance_id].sequence + 1))
    expected = [u.utterance_id for u in utterances]
    if covered != expected:
        raise RuntimeError("Final section coverage does not exactly match the source transcript.")


def excerpt_for_section(section: SectionRange, byid: dict[str, Utterance], max_chars: int = MAX_SECTION_EXCERPT_CHARS) -> str:
    utts = section_utterances(section, byid)
    text = " ".join(u.raw_text for u in utts)
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rsplit(" ", 1)[0] + " ..."


def compact_document_representation(analysis: StructureAnalysis, utterances: list[Utterance]) -> str:
    byid = {u.utterance_id: u for u in utterances}
    blocks = []
    for i, s in enumerate(analysis.sections, 1):
        excerpt = excerpt_for_section(s, byid)
        blocks.append(f"SECTION {i}\nTITLE: {s.heading}\nEXCERPT: {excerpt}")
    return "\n\n".join(blocks)


def topic_discovery_prompt(analysis: StructureAnalysis, utterances: list[Utterance]) -> str:
    representation = compact_document_representation(analysis, utterances)
    return f"""TASK: Identify the major technical topics covered by the entire document.

This is a DOCUMENT-LEVEL topic discovery task. The supplied representation contains section titles and short excerpts selected from the transcript. Generate natural topic names; do not use a controlled glossary.

Rules:
- Return at most {MAX_DISCOVERED_TOPICS} major topics for the whole document.
- Prefer substantive technical concepts over incidental details.
- Merge synonymous or closely related topics.
- Use concise noun phrases.
- Do not invent topics not supported by the supplied sections/excerpts.
- Do not quote or reproduce transcript text.
- Return an empty list only if the document contains no substantive topics.
- Return only the JSON object required by the schema.

DOCUMENT REPRESENTATION:
{representation}
"""


def discover_topics(
    analysis: StructureAnalysis,
    utterances: list[Utterance],
    model: str,
    url: str,
    tracker: TokenTracker,
    logger: logging.Logger,
    checkpoint_path: Path,
    semantic_state: dict[str, Any],
) -> list[str]:
    if semantic_state.get("topics") is not None:
        logger.info("Topic discovery: reused checkpoint.")
        return list(semantic_state["topics"])
    schema = TopicDiscovery.model_json_schema()
    prompt = topic_discovery_prompt(analysis, utterances)
    last_error: Exception | None = None
    for attempt in range(1, 3):
        try:
            raw = call_gemma(prompt, model, url, schema, tracker, logger)
            result = TopicDiscovery.model_validate(raw)
            topics: list[str] = []
            for topic in result.topics:
                t = re.sub(r"\s+", " ", topic.strip())
                if t and t.casefold() not in {x.casefold() for x in topics}:
                    topics.append(t)
            semantic_state["topics"] = topics
            save_semantic_checkpoint(checkpoint_path, semantic_state)
            return topics
        except (ValidationError, RuntimeError) as e:
            last_error = e
            if attempt == 1:
                # Retry with section titles only. This is intentionally much smaller.
                titles = "\n".join(f"- {s.heading}" for s in analysis.sections)
                prompt = f"""TASK: Identify the major technical topics covered by this document from its section titles.
Return at most {MAX_DISCOVERED_TOPICS} concise, substantive technical topics. Do not use a controlled glossary. Merge synonymous topics. Return only JSON.

SECTION TITLES:
{titles}
"""
    logger.warning("Topic discovery failed after retries: %s", last_error)
    semantic_state["topics"] = []
    save_semantic_checkpoint(checkpoint_path, semantic_state)
    return []


def normalize_topics(
    discovered: list[str],
    glossary: list[dict[str, str]],
    model: str,
    url: str,
    tracker: TokenTracker,
    logger: logging.Logger,
    checkpoint_path: Path,
    semantic_state: dict[str, Any],
) -> tuple[list[str], dict[str, TopicMapping]]:
    if semantic_state.get("mappings") is not None:
        mappings = {k: TopicMapping.model_validate(v) for k, v in semantic_state["mappings"].items()}
        canonical = []
        for m in mappings.values():
            if m.glossary_term and m.glossary_term.casefold() not in {x.casefold() for x in canonical}:
                canonical.append(m.glossary_term)
        return canonical, mappings
    if not discovered:
        semantic_state["mappings"] = {}
        save_semantic_checkpoint(checkpoint_path, semantic_state)
        return [], {}
    schema = TopicNormalization.model_json_schema()
    prompt = f"""TASK: Normalize discovered transcript topics to the controlled glossary.

The topics were generated by a separate semantic discovery step. Map each topic to the glossary only where there is a genuine semantic match.

Rules:
1. Copy glossary terms EXACTLY.
2. Use null when no sufficiently close glossary equivalent exists.
3. Never invent a glossary term.
4. Do not force a match merely because words look similar.
5. Return one mapping for each discovered topic.
6. Return only the JSON object required by the schema.

DISCOVERED TOPICS:
{chr(10).join(f'- {x}' for x in discovered)}

CONTROLLED GLOSSARY:
{glossary_text(glossary)}
"""
    last_error: Exception | None = None
    for attempt in range(1, 3):
        try:
            raw = call_gemma(prompt, model, url, schema, tracker, logger)
            result = TopicNormalization.model_validate(raw)
            canonical_lookup = {x["term"].casefold(): x["term"] for x in glossary}
            mappings: dict[str, TopicMapping] = {}
            canonical: list[str] = []
            for m in result.mappings:
                key = m.generated_topic.casefold().strip()
                if not key:
                    continue
                if m.glossary_term:
                    m.glossary_term = canonical_lookup.get(m.glossary_term.casefold().strip())
                    if m.glossary_term and m.glossary_term.casefold() not in {x.casefold() for x in canonical}:
                        canonical.append(m.glossary_term)
                mappings[key] = m
            semantic_state["mappings"] = {k: v.model_dump() for k, v in mappings.items()}
            save_semantic_checkpoint(checkpoint_path, semantic_state)
            return canonical, mappings
        except (ValidationError, RuntimeError) as e:
            last_error = e
            if attempt == 1:
                prompt += "\nRETRY: Map each generated topic exactly once. Use null when no glossary match exists."
    logger.warning("Topic normalization failed: %s", last_error)
    semantic_state["mappings"] = {}
    save_semantic_checkpoint(checkpoint_path, semantic_state)
    return [], {}


def frontmatter(inp: Path, doc_id: str, title: str, date: str, topics: list[str], source_type: str) -> dict[str, Any]:
    return {
        "document_id": doc_id, "title": title, "document_version": 1, "source_type": source_type,
        "source_file": inp.name, "source": "personal_notes", "session_type": "practice", "course": DEFAULT_COURSE,
        "session_date": date, "additional_session_dates": [], "language": "en", "technical_depth": "low_to_medium",
        "topics": topics, "topic_discovery_completed": True, "topic_normalization_completed": True,
        "topic_review_required": True, "rag_ready": False, "source_url": "", "retrieved_at": "",
        "speaker_names_preserved": True, "transcript_cleaned": False, "transcript_structure_preserved": True,
    }


def render_section(s: SectionRange, byid: dict[str, Utterance]) -> str:
    lines = [f"## {s.heading}", "", "### Discussion", ""]
    for uid in (f"U{i:05d}" for i in range(byid[s.start_utterance_id].sequence, byid[s.end_utterance_id].sequence + 1)):
        u = byid[uid]
        lines += [f"<!-- {uid} -->", f"**{u.speaker}** — {u.start} → {u.end}", "", u.raw_text, ""]
    return "\n".join(lines).strip()


def topic_review(discovered: list[str], mappings: dict[str, TopicMapping], canonical_topics: list[str]) -> str:
    rows = ["## Topic Review", "", "Topics are discovered freely by the LLM and then normalized against the controlled glossary. Review these mappings before treating YAML `topics` as authoritative.", "", "| Discovered topic | Glossary term | Confidence | Rationale |", "|---|---|---|---|"]
    for topic in discovered:
        m = mappings.get(topic.casefold())
        term = m.glossary_term if m and m.glossary_term else "—"
        confidence = m.confidence if m else "—"
        rationale = (m.rationale if m else "No normalization result.").replace("|", "\\|").replace("\n", " ")
        rows.append(f"| {topic} | {term} | {confidence} | {rationale} |")
    if not discovered:
        rows.append("| None | — | — | No topics were discovered. |")
    rows += ["", f"**Canonical glossary topics:** {', '.join(canonical_topics) if canonical_topics else 'None'}"]
    return "\n".join(rows)


def write_md(path: Path, fm: dict[str, Any], analysis: StructureAnalysis, utterances: list[Utterance], discovered: list[str], mappings: dict[str, TopicMapping]) -> None:
    byid = {u.utterance_id: u for u in utterances}
    y = yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()
    parts = ["---", y, "---", "", "# Transcript", "", "This document preserves the source utterances and speaker/timestamp provenance. The LLM provides structural annotations and semantic topic discovery; it does not replace the source discussion.", ""]
    for s in analysis.sections:
        parts += [render_section(s, byid), ""]
    parts += [topic_review(discovered, mappings, fm["topics"]), ""]
    path.write_text("\n".join(parts), encoding="utf-8")


def structure_checkpoint_path(out: Path) -> Path:
    return out.with_suffix(out.suffix + ".checkpoint.json")


def semantic_checkpoint_path(out: Path) -> Path:
    return out.with_suffix(out.suffix + ".semantic.checkpoint.json")


def save_structure_checkpoint(path: Path, analyses: list[StructureAnalysis], completed: int, input_signature: str) -> None:
    path.write_text(json.dumps({"checkpoint_version": STRUCTURE_CHECKPOINT_VERSION, "completed_batches": completed, "input_signature": input_signature, "analyses": [a.model_dump() for a in analyses]}, indent=2, ensure_ascii=False), encoding="utf-8")


def load_structure_checkpoint(path: Path, input_signature: str) -> tuple[list[StructureAnalysis], int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("checkpoint_version") != STRUCTURE_CHECKPOINT_VERSION or data.get("input_signature") != input_signature:
        raise ValueError("checkpoint is not compatible with this input/configuration")
    analyses = [StructureAnalysis.model_validate(x) for x in data.get("analyses", [])]
    completed = int(data.get("completed_batches", 0))
    if completed != len(analyses):
        raise ValueError("checkpoint completed_batches does not match saved analyses")
    return analyses, completed


def make_signature(inp: Path, glossary: Path, batch_chars: int, model: str) -> str:
    h = hashlib.sha256()
    for p in (inp, glossary):
        h.update(str(p.resolve()).encode("utf-8")); h.update(p.read_bytes())
    h.update(str(batch_chars).encode("ascii")); h.update(model.encode("utf-8"))
    return h.hexdigest()


def main() -> int:
    p = argparse.ArgumentParser(description="v5.1 provenance-preserving Zoom transcript processor")
    p.add_argument("--input", required=True); p.add_argument("--glossary", required=True); p.add_argument("--output", required=True)
    p.add_argument("--model", default=DEFAULT_MODEL); p.add_argument("--ollama-url", default=DEFAULT_OLLAMA_URL)
    p.add_argument("--document-id", default=""); p.add_argument("--title", default=""); p.add_argument("--session-date", default="")
    p.add_argument("--source-type", default="practice_lab"); p.add_argument("--batch-chars", type=int, default=6000)
    p.add_argument("--log-file", default="", help="Log file. Default: <output>.log")
    p.add_argument("--no-resume", action="store_true", help="Ignore existing v5 structure/semantic checkpoints")
    args = p.parse_args()

    inp, glossary_path, out = Path(args.input), Path(args.glossary), Path(args.output)
    if not inp.exists(): raise FileNotFoundError(inp)
    if not glossary_path.exists(): raise FileNotFoundError(glossary_path)
    if args.batch_chars < 1000: raise ValueError("--batch-chars should be at least 1000.")

    log_path = Path(args.log_file) if args.log_file else out.with_suffix(out.suffix + ".log")
    logger = setup_logger(log_path)
    tracker = TokenTracker()
    final_status = "NOT_STARTED"
    structure_checkpoint = structure_checkpoint_path(out)
    semantic_checkpoint = semantic_checkpoint_path(out)
    semantic_signature = ""

    try:
        logger.info("START v5.1 model=%s input=%s output=%s", args.model, inp, out)
        utterances = parse_transcript(inp.read_text(encoding="utf-8"))
        glossary = load_glossary(glossary_path)
        batch_list = batch_by_chars(utterances, args.batch_chars)
        signature = make_signature(inp, glossary_path, args.batch_chars, args.model)
        semantic_signature = signature
        logger.info("Parsed %d utterances; %d structure batch(es); glossary_terms=%d", len(utterances), len(batch_list), len(glossary))

        analyses: list[StructureAnalysis] = []
        start_batch = 0
        if structure_checkpoint.exists() and not args.no_resume:
            try:
                analyses, completed = load_structure_checkpoint(structure_checkpoint, signature)
                start_batch = completed
                logger.info("Resuming structure checkpoint: %d/%d batches completed.", completed, len(batch_list))
            except Exception as e:
                logger.warning("Structure checkpoint ignored: %s", e)

        for i in range(start_batch, len(batch_list)):
            batch = batch_list[i]
            logger.info("Structure batch %d/%d: %s -> %s", i + 1, len(batch_list), batch[0].utterance_id, batch[-1].utterance_id)
            result = analyze_structure(batch, args.model, args.ollama_url, tracker, logger)
            analyses.append(result)
            save_structure_checkpoint(structure_checkpoint, analyses, i + 1, signature)

        byid = {u.utterance_id: u for u in utterances}
        final = merge_structure(analyses, byid)
        validate_final_coverage(final, utterances)
        logger.info("Structure complete: %d sections.", len(final.sections))

        semantic_state = load_semantic_checkpoint(semantic_checkpoint, semantic_signature)
        if semantic_state.get("signature") != semantic_signature:
            semantic_state = {"checkpoint_version": CHECKPOINT_VERSION, "signature": semantic_signature, "unknown_titles": {}, "topics": None, "mappings": None}
        semantic_state["checkpoint_version"] = CHECKPOINT_VERSION
        semantic_state["signature"] = semantic_signature
        save_semantic_checkpoint(semantic_checkpoint, semantic_state)

        logger.info("Running second-pass title generation for Unknown sections...")
        final = retitle_unknown_sections(final, utterances, args.model, args.ollama_url, tracker, logger, semantic_checkpoint, semantic_state)
        validate_final_coverage(final, utterances)
        unknown_remaining = sum(1 for s in final.sections if is_unknown_heading(s.heading))
        logger.info("Unknown-title stage complete: %d Unknown section(s) remaining.", unknown_remaining)

        logger.info("Running compact document-level free-form topic discovery...")
        discovered = discover_topics(final, utterances, args.model, args.ollama_url, tracker, logger, semantic_checkpoint, semantic_state)
        logger.info("Discovered %d unique free-form topic candidate(s).", len(discovered))

        logger.info("Normalizing discovered topics against the controlled glossary...")
        canonical_topics, mappings = normalize_topics(discovered, glossary, args.model, args.ollama_url, tracker, logger, semantic_checkpoint, semantic_state)
        logger.info("Normalized to %d canonical glossary topic(s).", len(canonical_topics))

        fm = frontmatter(inp, args.document_id or inp.stem, args.title or inp.stem, args.session_date, canonical_topics, args.source_type)
        write_md(out, fm, final, utterances, discovered, mappings)
        logger.info("Created: %s", out)
        final_status = "SUCCESS"
        return 0
    except KeyboardInterrupt:
        final_status = "CANCELLED"
        logger.warning("Job cancelled by user.")
        return 130
    except Exception as e:
        final_status = "ERROR"
        logger.exception("Job failed: %s", e)
        return 1
    finally:
        # MUST be the final application log event. No logging after this block.
        logger.info("FINAL_STATUS=%s | %s", final_status, tracker.summary())
        for handler in logger.handlers:
            handler.flush()


if __name__ == "__main__":
    sys.exit(main())
