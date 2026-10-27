#!/usr/bin/env python3
"""Version 6: provenance-preserving transcript structuring with model-specialized semantic stages.

Architecture
------------
1. Python parses WebVTT and owns the source utterances.
2. Gemma 3 4B performs section-boundary detection only.
3. Python validates/merges structure and prevents micro-sections where possible.
4. Llama 3.2 3B generates concise titles for every final section, including sections
   that were previously Unknown. This is a short, bounded generation task.
5. Llama 3.2 3B discovers document topics hierarchically from section titles/excerpts:
      section batches -> candidate topics -> candidate aggregation -> final topics.
   No giant full-document prompt is used.
6. Llama 3.2 3B normalizes free-form topics to the controlled glossary.
7. Python reconstructs the Markdown from the original utterances; the LLM never
   rewrites transcript content.

This version intentionally does NOT require an embedding model. It isolates the
LLM-based topic-discovery experiment first. Embedding-based topic identification can
be added as a separate A/B experiment without changing source preservation.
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

DEFAULT_STRUCTURE_MODEL = "gemma3:4b"
DEFAULT_SEMANTIC_MODEL = "llama3.2:3b"
DEFAULT_OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_COURSE = "Advanced Certificate Programme in Agentic AI and RAG Engineering"
CHECKPOINT_VERSION = 60
STRUCTURE_CHECKPOINT_VERSION = 60
MAX_SECTION_TITLE = 120
MAX_DISCOVERED_TOPICS = 15
MAX_TITLE_CONTEXT_CHARS = 4200
MAX_SECTION_EXCERPT_CHARS = 450
MAX_TOPIC_BATCH_CHARS = 6000
MAX_TOPIC_CANDIDATES_PER_BATCH = 12
MAX_FINAL_TOPIC_INPUT_CHARS = 6000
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
    heading: str = Field(default="")
    start_utterance_id: str
    end_utterance_id: str


class StructureAnalysis(BaseModel):
    sections: list[SectionRange] = Field(default_factory=list, min_length=1)


class TitleResult(BaseModel):
    heading: str = Field(min_length=1, max_length=MAX_SECTION_TITLE)


class TopicDiscovery(BaseModel):
    topics: list[str] = Field(default_factory=list, max_length=MAX_TOPIC_CANDIDATES_PER_BATCH)


class TopicAggregation(BaseModel):
    topics: list[str] = Field(default_factory=list, max_length=MAX_DISCOVERED_TOPICS)


class TopicMapping(BaseModel):
    generated_topic: str
    glossary_term: str | None = None
    confidence: str = "medium"
    rationale: str = ""


class TopicNormalization(BaseModel):
    mappings: list[TopicMapping] = Field(default_factory=list)


class TokenTracker:
    def __init__(self) -> None:
        self.input_tokens = 0
        self.output_tokens = 0
        self.calls = 0
        self.failed_calls = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def add_response(self, response_json: dict[str, Any]) -> None:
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


def setup_logger(log_path: Path) -> logging.Logger:
    logger = logging.getLogger("zoom_processor_v6")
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
    return "\n".join(
        f"- {x['term']} | {x['definition']} | {x['context']}".strip(" |")
        for x in glossary
    )


def call_ollama(
    prompt: str,
    model: str,
    url: str,
    schema: dict[str, Any],
    tracker: TokenTracker,
    logger: logging.Logger,
    stage: str,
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
        raise RuntimeError(f"Ollama HTTP {r.status_code}: {r.text[:1500]}") from e
    except requests.exceptions.ConnectionError as e:
        tracker.add_failure()
        raise RuntimeError(f"Could not connect to Ollama at {url}.") from e
    except requests.exceptions.Timeout as e:
        tracker.add_failure()
        raise RuntimeError(f"Ollama timed out after {timeout} seconds.") from e

    elapsed = time.monotonic() - started
    try:
        response_json = r.json()
        tracker.add_response(response_json)
        content = response_json["message"]["content"]
        parsed = json.loads(content)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"{stage}: model returned invalid JSON: {content[:4000]}") from e
    except Exception as e:
        raise RuntimeError(f"{stage}: unexpected Ollama response: {r.text[:4000]}") from e

    logger.info(
        "LLM_CALL stage=%s model=%s elapsed=%.1fs input=%s output=%s cumulative_input=%s cumulative_output=%s",
        stage, model, elapsed, response_json.get("prompt_eval_count", 0), response_json.get("eval_count", 0),
        tracker.input_tokens, tracker.output_tokens,
    )
    if not isinstance(parsed, dict):
        raise RuntimeError(f"{stage}: model returned JSON type {type(parsed).__name__}; expected object.")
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
    return f"""TASK: Detect the meaningful discussion sections in this transcript segment.

This is a STRUCTURE task. Python owns the source transcript and will reconstruct the final Markdown from the original utterances.

Rules:
1. Cover utterances {batch[0].utterance_id} through {batch[-1].utterance_id} exactly once.
2. Sections must be contiguous and non-overlapping.
3. The first section starts at {batch[0].utterance_id}; the final section ends at {batch[-1].utterance_id}.
4. Start a new section only when the MAIN SUBJECT of the discussion changes.
5. Do NOT create a new section for a question, answer, example, confirmation, minor detail, correction, or continuation of the same subject.
6. Prefer fewer coherent sections over many small sections. A section should normally contain several related utterances.
7. A subject change should normally persist across multiple utterances before creating a boundary.
8. If the discussion returns to an earlier subject, create a new contiguous section.
9. Do not use the glossary.
10. Do not infer topics from isolated keywords.
11. The heading is provisional and should be a short description of the MAIN SUBJECT; it will be generated/refined separately later.
12. If uncertain about a heading, use exactly "Unknown".
13. Return only JSON required by the schema.

UTTERANCES:
{source_text(batch)}
"""


def validate_structure(analysis: StructureAnalysis, batch: list[Utterance]) -> StructureAnalysis:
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
            raw = call_ollama(prompt, model, url, schema, tracker, logger, "structure")
            return validate_structure(StructureAnalysis.model_validate(raw), batch)
        except (ValidationError, RuntimeError) as e:
            last_error = e
            if attempt == 1:
                prompt += "\nRETRY: Return contiguous complete coverage. Do not over-segment; use fewer coherent sections."
    logger.warning("Structure failed for %s -> %s; using one Unknown section. Last error: %s", batch[0].utterance_id, batch[-1].utterance_id, last_error)
    return StructureAnalysis(sections=[SectionRange(heading="Unknown", start_utterance_id=batch[0].utterance_id, end_utterance_id=batch[-1].utterance_id)])


def section_utterances(section: SectionRange, byid: dict[str, Utterance]) -> list[Utterance]:
    return [byid[f"U{i:05d}"] for i in range(byid[section.start_utterance_id].sequence, byid[section.end_utterance_id].sequence + 1)]


def bounded_context(utterances: list[Utterance], max_chars: int = MAX_TITLE_CONTEXT_CHARS) -> str:
    text = source_text(utterances)
    if len(text) <= max_chars:
        return text
    third = max_chars // 3
    middle_start = max(0, len(text) // 2 - third // 2)
    return text[:third] + "\n...[middle abbreviated]...\n" + text[middle_start:middle_start + third] + "\n...[end context]...\n" + text[-third:]


def title_prompt(section: SectionRange, utterances: list[Utterance]) -> str:
    return f"""TASK: Give this transcript section a concise, technically meaningful title.

Rules:
- Identify the MAIN SUBJECT of the whole section.
- Use 3-8 words where possible.
- Prefer a technical concept or subject over a conversational description.
- Do not merely copy one sentence.
- Do not invent information.
- Do not use a controlled glossary.
- Do not use generic titles such as Discussion, Miscellaneous, Unknown, or Topic.
- Return only JSON required by the schema.

SECTION RANGE: {section.start_utterance_id} -> {section.end_utterance_id}

TRANSCRIPT CONTEXT:
{bounded_context(utterances)}
"""


def is_generic_title(title: str) -> bool:
    t = re.sub(r"\s+", " ", title.strip().casefold())
    return t in {"unknown", "discussion", "miscellaneous", "topic", "general discussion", "unclassified discussion"}


def title_sections(
    analysis: StructureAnalysis,
    utterances: list[Utterance],
    model: str,
    url: str,
    tracker: TokenTracker,
    logger: logging.Logger,
    checkpoint_path: Path,
    state: dict[str, Any],
) -> StructureAnalysis:
    byid = {u.utterance_id: u for u in utterances}
    cached = state.setdefault("titles", {})
    schema = TitleResult.model_json_schema()
    sections = analysis.sections
    logger.info("Title stage: %d section(s). model=%s", len(sections), model)
    for idx, section in enumerate(sections, 1):
        key = f"{section.start_utterance_id}:{section.end_utterance_id}"
        if cached.get(key):
            section.heading = cached[key]
            continue
        prompt = title_prompt(section, section_utterances(section, byid))
        title = None
        for attempt in range(1, 3):
            try:
                raw = call_ollama(prompt, model, url, schema, tracker, logger, "title")
                candidate = TitleResult.model_validate(raw).heading.strip()[:MAX_SECTION_TITLE]
                if candidate and not is_generic_title(candidate):
                    title = candidate
                    break
                raise RuntimeError("Generic title returned.")
            except (ValidationError, RuntimeError) as e:
                if attempt == 1:
                    prompt += "\nRETRY: Give one specific 3-8 word subject title."
        if not title:
            title = section.heading.strip() or "Unknown"
        section.heading = title
        cached[key] = title
        state["titles"] = cached
        save_semantic_checkpoint(checkpoint_path, state)
        logger.info("Title %d/%d: %s -> %s", idx, len(sections), key, title)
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


def merge_micro_sections(analysis: StructureAnalysis, utterances: list[Utterance], min_utterances: int, logger: logging.Logger) -> StructureAnalysis:
    """Merge tiny sections deterministically. This is intentionally conservative.

    Only sections with <= min_utterances are merged into an adjacent section. This
    addresses pathological one/two-utterance fragments without asking another LLM to
    rewrite the transcript.
    """
    if min_utterances <= 0 or len(analysis.sections) <= 1:
        return analysis
    byid = {u.utterance_id: u for u in utterances}
    sections = [s.model_copy() for s in analysis.sections]
    changed = 0
    i = 0
    while i < len(sections):
        s = sections[i]
        count = byid[s.end_utterance_id].sequence - byid[s.start_utterance_id].sequence + 1
        if count <= min_utterances:
            if i > 0:
                sections[i - 1].end_utterance_id = s.end_utterance_id
                sections.pop(i)
                changed += 1
                continue
            if i + 1 < len(sections):
                sections[i + 1].start_utterance_id = s.start_utterance_id
                sections.pop(i)
                changed += 1
                continue
        i += 1
    if changed:
        logger.info("Micro-section postprocessing merged %d section(s) with <=%d utterance(s).", changed, min_utterances)
    return StructureAnalysis(sections=sections)


def validate_final_coverage(analysis: StructureAnalysis, utterances: list[Utterance]) -> None:
    byid = {u.utterance_id: u for u in utterances}
    covered: list[str] = []
    for s in analysis.sections:
        covered.extend(f"U{i:05d}" for i in range(byid[s.start_utterance_id].sequence, byid[s.end_utterance_id].sequence + 1))
    expected = [u.utterance_id for u in utterances]
    if covered != expected:
        raise RuntimeError("Final section coverage does not exactly match source transcript.")


def excerpt_for_section(section: SectionRange, byid: dict[str, Utterance], max_chars: int = MAX_SECTION_EXCERPT_CHARS) -> str:
    text = " ".join(u.raw_text for u in section_utterances(section, byid))
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rsplit(" ", 1)[0] + " ..."


def topic_units(analysis: StructureAnalysis, utterances: list[Utterance]) -> list[str]:
    byid = {u.utterance_id: u for u in utterances}
    return [f"SECTION {i}\nTITLE: {s.heading}\nEXCERPT: {excerpt_for_section(s, byid)}" for i, s in enumerate(analysis.sections, 1)]


def batch_text_units(units: list[str], max_chars: int) -> list[str]:
    batches: list[str] = []
    cur: list[str] = []
    n = 0
    for unit in units:
        if cur and n + len(unit) + 2 > max_chars:
            batches.append("\n\n".join(cur))
            cur, n = [], 0
        cur.append(unit)
        n += len(unit) + 2
    if cur:
        batches.append("\n\n".join(cur))
    return batches


def topic_batch_prompt(representation: str) -> str:
    return f"""TASK: Identify substantive technical topics represented by these transcript sections.

This is a LOCAL topic-discovery step. Topics may be free-form and do not need to match a glossary.

Rules:
- Return at most {MAX_TOPIC_CANDIDATES_PER_BATCH} topics.
- Prefer concepts that are central across the supplied sections.
- Ignore incidental names, greetings, trivial examples, and conversational filler.
- Merge obvious synonyms.
- Use concise noun phrases.
- Do not invent topics unsupported by the sections.
- Return only JSON required by the schema.

SECTIONS:
{representation}
"""


def aggregate_topic_prompt(candidates: list[str]) -> str:
    return f"""TASK: Consolidate candidate technical topics for an entire transcript.

Rules:
- Return at most {MAX_DISCOVERED_TOPICS} major topics.
- Merge synonyms and near-duplicates.
- Prefer substantive technical concepts over incidental details.
- Use concise noun phrases.
- Do not add topics not represented by the candidate list.
- Return only JSON required by the schema.

CANDIDATE TOPICS:
{chr(10).join(f'- {x}' for x in candidates)}
"""


def discover_topics_hierarchical(
    analysis: StructureAnalysis,
    utterances: list[Utterance],
    model: str,
    url: str,
    tracker: TokenTracker,
    logger: logging.Logger,
    checkpoint_path: Path,
    state: dict[str, Any],
) -> list[str]:
    if state.get("topics") is not None:
        logger.info("Topic discovery: reused checkpoint.")
        return list(state["topics"])

    schema_local = TopicDiscovery.model_json_schema()
    units = topic_units(analysis, utterances)
    batches = batch_text_units(units, MAX_TOPIC_BATCH_CHARS)
    cached_batches: dict[str, list[str]] = state.setdefault("topic_batch_candidates", {})
    all_candidates: list[str] = []
    logger.info("Topic discovery: %d bounded section batches.", len(batches))

    for idx, rep in enumerate(batches, 1):
        key = hashlib.sha256(rep.encode("utf-8")).hexdigest()[:16]
        if key in cached_batches:
            candidates = cached_batches[key]
            logger.info("Topic batch %d/%d: reused checkpoint (%d candidates).", idx, len(batches), len(candidates))
        else:
            prompt = topic_batch_prompt(rep)
            candidates = []
            for attempt in range(1, 3):
                try:
                    raw = call_ollama(prompt, model, url, schema_local, tracker, logger, "topic_batch")
                    result = TopicDiscovery.model_validate(raw)
                    candidates = [re.sub(r"\s+", " ", x.strip()) for x in result.topics if x.strip()]
                    deduped: list[str] = []
                    seen_local: set[str] = set()
                    for candidate in candidates:
                        key_candidate = candidate.casefold()
                        if key_candidate not in seen_local:
                            seen_local.add(key_candidate)
                            deduped.append(candidate)
                    candidates = deduped
                    break
                except (ValidationError, RuntimeError) as e:
                    if attempt == 1:
                        prompt += "\nRETRY: Return a short list of substantive technical topic phrases as JSON."
            cached_batches[key] = candidates
            state["topic_batch_candidates"] = cached_batches
            save_semantic_checkpoint(checkpoint_path, state)
        all_candidates.extend(candidates)

    dedup: list[str] = []
    seen: set[str] = set()
    for x in all_candidates:
        if x.casefold() not in seen:
            seen.add(x.casefold())
            dedup.append(x)
    logger.info("Topic discovery: %d unique local candidates before consolidation.", len(dedup))

    # Keep the consolidation prompt bounded even if local batches produce many candidates.
    consolidation_batches = batch_text_units([f"- {x}" for x in dedup], MAX_FINAL_TOPIC_INPUT_CHARS)
    partial: list[str] = []
    agg_schema = TopicAggregation.model_json_schema()
    for idx, rep in enumerate(consolidation_batches, 1):
        prompt = aggregate_topic_prompt([line[2:].strip() for line in rep.splitlines() if line.startswith("- ")])
        for attempt in range(1, 3):
            try:
                raw = call_ollama(prompt, model, url, agg_schema, tracker, logger, "topic_aggregate")
                result = TopicAggregation.model_validate(raw)
                partial.extend(x.strip() for x in result.topics if x.strip())
                break
            except (ValidationError, RuntimeError) as e:
                if attempt == 1:
                    prompt += "\nRETRY: Return only the JSON topic list."

    deduped_partial: list[str] = []
    seen_partial: set[str] = set()
    for candidate in partial:
        candidate = candidate.strip()
        if candidate and candidate.casefold() not in seen_partial:
            seen_partial.add(candidate.casefold())
            deduped_partial.append(candidate)
    partial = deduped_partial
    if len(partial) > MAX_DISCOVERED_TOPICS:
        prompt = aggregate_topic_prompt(partial)
        try:
            raw = call_ollama(prompt, model, url, TopicAggregation.model_json_schema(), tracker, logger, "topic_final")
            final_topics = [x.strip() for x in TopicAggregation.model_validate(raw).topics if x.strip()]
        except (ValidationError, RuntimeError) as e:
            logger.warning("Final topic consolidation failed: %s; using first %d consolidated candidates.", e, MAX_DISCOVERED_TOPICS)
            final_topics = partial[:MAX_DISCOVERED_TOPICS]
    else:
        final_topics = partial

    state["topics"] = final_topics
    save_semantic_checkpoint(checkpoint_path, state)
    return final_topics


def normalize_topics(
    discovered: list[str], glossary: list[dict[str, str]], model: str, url: str,
    tracker: TokenTracker, logger: logging.Logger, checkpoint_path: Path, state: dict[str, Any]
) -> tuple[list[str], dict[str, TopicMapping]]:
    if state.get("mappings") is not None:
        mappings = {k: TopicMapping.model_validate(v) for k, v in state["mappings"].items()}
        canonical: list[str] = []
        for m in mappings.values():
            if m.glossary_term and m.glossary_term.casefold() not in {x.casefold() for x in canonical}:
                canonical.append(m.glossary_term)
        return canonical, mappings
    if not discovered:
        state["mappings"] = {}
        save_semantic_checkpoint(checkpoint_path, state)
        return [], {}

    # The glossary is large enough to be useful but still bounded. Keep normalization separate from discovery.
    schema = TopicNormalization.model_json_schema()
    prompt = f"""TASK: Normalize discovered transcript topics to the controlled glossary.

Rules:
1. Copy glossary terms EXACTLY.
2. Use null when no sufficiently close glossary equivalent exists.
3. Never invent a glossary term.
4. Do not force a match based only on a shared word.
5. Return one mapping for each discovered topic.
6. Return only JSON required by the schema.

DISCOVERED TOPICS:
{chr(10).join(f'- {x}' for x in discovered)}

CONTROLLED GLOSSARY:
{glossary_text(glossary)}
"""
    last_error: Exception | None = None
    for attempt in range(1, 3):
        try:
            raw = call_ollama(prompt, model, url, schema, tracker, logger, "topic_normalization")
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
            state["mappings"] = {k: v.model_dump() for k, v in mappings.items()}
            save_semantic_checkpoint(checkpoint_path, state)
            return canonical, mappings
        except (ValidationError, RuntimeError) as e:
            last_error = e
            if attempt == 1:
                prompt += "\nRETRY: Map every discovered topic exactly once. Use null where there is no genuine glossary match."
    logger.warning("Topic normalization failed: %s", last_error)
    state["mappings"] = {}
    save_semantic_checkpoint(checkpoint_path, state)
    return [], {}


def frontmatter(inp: Path, doc_id: str, title: str, date: str, topics: list[str], source_type: str) -> dict[str, Any]:
    return {
        "document_id": doc_id, "title": title, "document_version": 1, "source_type": source_type,
        "source_file": inp.name, "source": "personal_notes", "session_type": "practice", "course": DEFAULT_COURSE,
        "session_date": date, "additional_session_dates": [], "language": "en", "technical_depth": "low_to_medium",
        "topics": topics, "topic_discovery_completed": True, "topic_normalization_completed": True,
        "topic_review_required": True, "rag_ready": False, "source_url": "", "retrieved_at": "",
        "speaker_names_preserved": True, "transcript_cleaned": False, "transcript_structure_preserved": True,
        "structure_model": DEFAULT_STRUCTURE_MODEL, "semantic_model": DEFAULT_SEMANTIC_MODEL,
    }


def render_section(s: SectionRange, byid: dict[str, Utterance]) -> str:
    lines = [f"## {s.heading}", "", "### Discussion", ""]
    for uid in (f"U{i:05d}" for i in range(byid[s.start_utterance_id].sequence, byid[s.end_utterance_id].sequence + 1)):
        u = byid[uid]
        lines += [f"<!-- {uid} -->", f"**{u.speaker}** — {u.start} → {u.end}", "", u.raw_text, ""]
    return "\n".join(lines).strip()


def topic_review(discovered: list[str], mappings: dict[str, TopicMapping], canonical_topics: list[str]) -> str:
    rows = [
        "## Topic Review", "",
        "Topics are discovered freely and then normalized against the controlled glossary. Review these mappings before treating YAML `topics` as authoritative.",
        "", "| Discovered topic | Glossary term | Confidence | Rationale |", "|---|---|---|---|"
    ]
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


def write_md(path: Path, fm: dict[str, Any], analysis: StructureAnalysis, utterances: list[Utterance], discovered: list[str], mappings: dict[str, TopicMapping], canonical: list[str]) -> None:
    byid = {u.utterance_id: u for u in utterances}
    y = yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()
    parts = ["---", y, "---", "", "# Transcript", "", "This document preserves the source utterances and speaker/timestamp provenance. LLMs provide structural and semantic annotations only; source discussion is not rewritten.", ""]
    for s in analysis.sections:
        parts += [render_section(s, byid), ""]
    parts += [topic_review(discovered, mappings, canonical), ""]
    path.write_text("\n".join(parts), encoding="utf-8")


def structure_checkpoint_path(out: Path) -> Path:
    return out.with_suffix(out.suffix + ".checkpoint.json")


def semantic_checkpoint_path(out: Path) -> Path:
    return out.with_suffix(out.suffix + ".semantic.checkpoint.json")


def save_structure_checkpoint(path: Path, analyses: list[StructureAnalysis], completed: int, signature: str) -> None:
    path.write_text(json.dumps({"checkpoint_version": STRUCTURE_CHECKPOINT_VERSION, "completed_batches": completed, "signature": signature, "analyses": [a.model_dump() for a in analyses]}, indent=2, ensure_ascii=False), encoding="utf-8")


def load_structure_checkpoint(path: Path, signature: str) -> tuple[list[StructureAnalysis], int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("checkpoint_version") != STRUCTURE_CHECKPOINT_VERSION or data.get("signature") != signature:
        raise ValueError("checkpoint is not compatible with this input/configuration")
    analyses = [StructureAnalysis.model_validate(x) for x in data.get("analyses", [])]
    completed = int(data.get("completed_batches", 0))
    if completed != len(analyses):
        raise ValueError("checkpoint completed_batches does not match saved analyses")
    return analyses, completed


def load_semantic_checkpoint(path: Path, signature: str) -> dict[str, Any]:
    if not path.exists():
        return {"checkpoint_version": CHECKPOINT_VERSION, "signature": signature, "titles": {}, "topic_batch_candidates": {}, "topics": None, "mappings": None}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("checkpoint_version") != CHECKPOINT_VERSION or data.get("signature") != signature:
        return {"checkpoint_version": CHECKPOINT_VERSION, "signature": signature, "titles": {}, "topic_batch_candidates": {}, "topics": None, "mappings": None}
    return data


def save_semantic_checkpoint(path: Path, state: dict[str, Any]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def make_signature(inp: Path, glossary: Path, batch_chars: int, structure_model: str, semantic_model: str, micro_min: int) -> str:
    h = hashlib.sha256()
    for p in (inp, glossary):
        h.update(str(p.resolve()).encode("utf-8")); h.update(p.read_bytes())
    for value in (batch_chars, structure_model, semantic_model, micro_min, CHECKPOINT_VERSION):
        h.update(str(value).encode("utf-8"))
    return h.hexdigest()


def main() -> int:
    p = argparse.ArgumentParser(description="v6 provenance-preserving Zoom transcript processor")
    p.add_argument("--input", required=True)
    p.add_argument("--glossary", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--structure-model", default=DEFAULT_STRUCTURE_MODEL)
    p.add_argument("--semantic-model", default=DEFAULT_SEMANTIC_MODEL)
    p.add_argument("--ollama-url", default=DEFAULT_OLLAMA_URL)
    p.add_argument("--document-id", default="")
    p.add_argument("--title", default="")
    p.add_argument("--session-date", default="")
    p.add_argument("--source-type", default="practice_lab")
    p.add_argument("--batch-chars", type=int, default=6000)
    p.add_argument("--micro-section-max", type=int, default=2, help="Merge sections containing at most this many utterances. Use 0 to disable.")
    p.add_argument("--log-file", default="", help="Log file. Default: <output>.log")
    p.add_argument("--no-resume", action="store_true")
    args = p.parse_args()

    inp, glossary_path, out = Path(args.input), Path(args.glossary), Path(args.output)
    if not inp.exists(): raise FileNotFoundError(inp)
    if not glossary_path.exists(): raise FileNotFoundError(glossary_path)
    if args.batch_chars < 1000: raise ValueError("--batch-chars should be at least 1000.")
    if args.micro_section_max < 0: raise ValueError("--micro-section-max cannot be negative.")

    log_path = Path(args.log_file) if args.log_file else out.with_suffix(out.suffix + ".log")
    logger = setup_logger(log_path)
    tracker = TokenTracker()
    final_status = "NOT_STARTED"
    structure_checkpoint = structure_checkpoint_path(out)
    semantic_checkpoint = semantic_checkpoint_path(out)

    try:
        logger.info("START v6 structure_model=%s semantic_model=%s input=%s output=%s", args.structure_model, args.semantic_model, inp, out)
        utterances = parse_transcript(inp.read_text(encoding="utf-8"))
        glossary = load_glossary(glossary_path)
        batches = batch_by_chars(utterances, args.batch_chars)
        signature = make_signature(inp, glossary_path, args.batch_chars, args.structure_model, args.semantic_model, args.micro_section_max)
        logger.info("Parsed %d utterances; %d structure batch(es); glossary_terms=%d", len(utterances), len(batches), len(glossary))

        analyses: list[StructureAnalysis] = []
        start_batch = 0
        if structure_checkpoint.exists() and not args.no_resume:
            try:
                analyses, completed = load_structure_checkpoint(structure_checkpoint, signature)
                start_batch = completed
                logger.info("Resuming structure checkpoint: %d/%d batches completed.", completed, len(batches))
            except Exception as e:
                logger.warning("Structure checkpoint ignored: %s", e)

        for i in range(start_batch, len(batches)):
            batch = batches[i]
            logger.info("Structure batch %d/%d: %s -> %s", i + 1, len(batches), batch[0].utterance_id, batch[-1].utterance_id)
            analyses.append(analyze_structure(batch, args.structure_model, args.ollama_url, tracker, logger))
            save_structure_checkpoint(structure_checkpoint, analyses, i + 1, signature)

        byid = {u.utterance_id: u for u in utterances}
        final = merge_structure(analyses, byid)
        validate_final_coverage(final, utterances)
        logger.info("Structure complete before micro-section postprocessing: %d sections.", len(final.sections))
        final = merge_micro_sections(final, utterances, args.micro_section_max, logger)
        validate_final_coverage(final, utterances)
        logger.info("Structure complete after micro-section postprocessing: %d sections.", len(final.sections))

        semantic_state = load_semantic_checkpoint(semantic_checkpoint, signature)
        semantic_state["checkpoint_version"] = CHECKPOINT_VERSION
        semantic_state["signature"] = signature
        save_semantic_checkpoint(semantic_checkpoint, semantic_state)

        final = title_sections(final, utterances, args.semantic_model, args.ollama_url, tracker, logger, semantic_checkpoint, semantic_state)
        validate_final_coverage(final, utterances)

        logger.info("Running hierarchical free-form topic discovery with %s...", args.semantic_model)
        discovered = discover_topics_hierarchical(final, utterances, args.semantic_model, args.ollama_url, tracker, logger, semantic_checkpoint, semantic_state)
        logger.info("Discovered %d document topic candidate(s).", len(discovered))

        logger.info("Normalizing discovered topics against controlled glossary...")
        canonical, mappings = normalize_topics(discovered, glossary, args.semantic_model, args.ollama_url, tracker, logger, semantic_checkpoint, semantic_state)
        logger.info("Normalized to %d canonical glossary topic(s).", len(canonical))

        fm = frontmatter(inp, args.document_id or inp.stem, args.title or inp.stem, args.session_date, canonical, args.source_type)
        write_md(out, fm, final, utterances, discovered, mappings, canonical)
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
        logger.info("FINAL_STATUS=%s | %s", final_status, tracker.summary())
        for handler in logger.handlers:
            handler.flush()


if __name__ == "__main__":
    sys.exit(main())
