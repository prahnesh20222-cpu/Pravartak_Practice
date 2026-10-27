#!/usr/bin/env python3
"""Version 5: provenance-preserving transcript structuring with separated semantics.

v5 separates three jobs that were previously combined in one LLM call:

1. STRUCTURE PASS
   - Uses Gemma to identify contiguous discussion sections and generate titles.
   - No glossary is supplied.
   - The LLM never rewrites transcript text.
   - Python owns source preservation and coverage validation.

2. UNKNOWN-TITLE PASS
   - Only sections whose first-pass title is "Unknown" / "Unclassified Discussion"
     are sent back to Gemma.
   - Gemma generates a descriptive title from the actual section discussion.

3. FILE-TOPIC PASS
   - Gemma discovers topics freely, without the glossary.
   - A final normalization pass maps those discovered topics to the controlled
     glossary terms.
   - The glossary is therefore used for normalization/authority, not discovery.

This design deliberately does NOT extract concepts, decisions, or action items yet.
Those can be added as separate later stages without coupling them to source parsing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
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
CHECKPOINT_VERSION = 5
MAX_SECTION_TITLE = 120
MAX_DISCOVERED_TOPICS_PER_BATCH = 8
MAX_FINAL_TOPICS = 15
MAX_UNKNOWN_TITLE_CHARS = 12000
MAX_TOPIC_DISCOVERY_CHARS = 10000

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
    topics: list[str] = Field(default_factory=list, max_length=MAX_DISCOVERED_TOPICS_PER_BATCH)


class TopicMapping(BaseModel):
    generated_topic: str
    glossary_term: str | None = None
    confidence: str = "medium"
    rationale: str = ""


class TopicNormalization(BaseModel):
    """Map free-form discovered topics to exact glossary terms."""

    mappings: list[TopicMapping] = Field(default_factory=list)


def parse_transcript(text: str) -> list[Utterance]:
    """Parse WebVTT-like Zoom transcript while ignoring VTT metadata/cue numbers."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").splitlines()
    out: list[Utterance] = []
    start = end = speaker = None
    body: list[str] = []

    def flush() -> None:
        nonlocal start, end, speaker, body
        txt = " ".join(x.strip() for x in body if x.strip()).strip()
        if txt and start is not None:
            n = len(out) + 1
            out.append(
                Utterance(
                    f"U{n:05d}",
                    speaker or "Unknown",
                    start or "",
                    end or "",
                    txt,
                    n,
                )
            )
        start = end = speaker = None
        body = []

    for line0 in lines:
        line = line0.strip()

        if not line:
            continue

        # WebVTT header and cue sequence numbers are metadata, not transcript text.
        if VTT_HEADER.match(line):
            continue
        if VTT_CUE_NUMBER.fullmatch(line):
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
            # Ignore non-cue WebVTT metadata such as NOTE/STYLE/REGION blocks.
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
            out.append(
                {
                    k: str(r.get(k, "") or "").strip()
                    for k in ("term", "definition", "category", "context")
                }
            )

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
    timeout: int = 600,
) -> dict[str, Any]:
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a strict transcript analysis engine. "
                    "Do not rewrite source transcript content. "
                    "Return only the JSON object required by the supplied schema."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "format": schema,
        "options": {"temperature": 0},
    }

    try:
        r = requests.post(url, json=payload, timeout=timeout)
        r.raise_for_status()
    except requests.exceptions.HTTPError as e:
        if r.status_code == 404:
            raise RuntimeError(
                f"Ollama returned HTTP 404 for {url}. Verify Ollama is running "
                "and this is the /api/chat endpoint."
            ) from e
        raise RuntimeError(f"Ollama returned HTTP {r.status_code}: {r.text[:1500]}") from e
    except requests.exceptions.ConnectionError as e:
        raise RuntimeError(
            f"Could not connect to Ollama at {url}. Start Ollama and verify localhost:11434."
        ) from e
    except requests.exceptions.Timeout as e:
        raise RuntimeError(f"Ollama timed out after {timeout} seconds.") from e

    try:
        content = r.json()["message"]["content"]
    except Exception as e:
        raise RuntimeError(f"Unexpected Ollama response:\n{r.text[:4000]}") from e

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as e:
        raise RuntimeError(
            "Gemma returned text that was not valid JSON.\n"
            f"Model output:\n{content[:5000]}"
        ) from e

    if not isinstance(parsed, dict):
        raise RuntimeError(
            f"Gemma returned JSON of type {type(parsed).__name__}; expected an object."
        )
    return parsed


def source_text(batch: list[Utterance]) -> str:
    return "\n\n".join(
        f"[{u.utterance_id}] {u.start} --> {u.end} | {u.speaker}\n{u.raw_text}"
        for u in batch
    )


def structure_prompt(batch: list[Utterance]) -> str:
    first_id, last_id = batch[0].utterance_id, batch[-1].utterance_id
    return f"""TASK: Identify the discussion sections in this transcript segment.

This is a STRUCTURE task, not a summarization or rewriting task.
Python owns the source transcript and will reconstruct the final Markdown from
original utterances. Never rewrite, combine, paraphrase, or reproduce transcript text.

Rules:
1. Cover utterances {first_id} through {last_id} exactly once.
2. Sections must be contiguous and non-overlapping.
3. The first section starts at {first_id}; the final section ends at {last_id}.
4. Create a new section when the main subject changes.
5. If the discussion returns to an earlier subject, create a new contiguous section.
6. Use only the exact supplied utterance IDs.
7. Each heading must be a concise topic-oriented description of the discussion.
8. Do not use the glossary or attempt controlled-vocabulary matching.
9. Do not output transcript text, speaker names, timestamps, or evidence IDs.
10. Avoid headings that describe only an isolated sentence or trivial detail.
11. Prefer a useful section containing several related utterances over many tiny sections.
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
        if start > end:
            raise RuntimeError(f"Section {i} has a reversed range.")
        if start != expected_start:
            raise RuntimeError(
                f"Section {i} is not contiguous. Expected {valid_ids[expected_start]}, "
                f"got {section.start_utterance_id}."
            )
        heading = section.heading.strip()[:MAX_SECTION_TITLE]
        if not heading:
            heading = "Unknown"
        cleaned.append(
            SectionRange(
                heading=heading,
                start_utterance_id=section.start_utterance_id,
                end_utterance_id=section.end_utterance_id,
            )
        )
        expected_start = end + 1

    if expected_start != len(valid_ids):
        raise RuntimeError("Gemma did not cover the complete batch.")
    return StructureAnalysis(sections=cleaned)


def analyze_structure(batch: list[Utterance], model: str, url: str) -> StructureAnalysis:
    schema = StructureAnalysis.model_json_schema()
    prompt = structure_prompt(batch)
    last_error: Exception | None = None
    for attempt in range(1, 3):
        try:
            raw = call_gemma(prompt, model, url, schema)
            return validate_structure(StructureAnalysis.model_validate(raw), batch)
        except (ValidationError, RuntimeError) as e:
            last_error = e
            if attempt == 1:
                prompt += """

RETRY: The previous response violated the structure contract. Return only JSON.
Cover the entire supplied range contiguously and exactly once. Use "Unknown" if
there is genuinely no useful section title. Do not include transcript text.
"""
    print(
        f"WARNING: structure pass failed for {batch[0].utterance_id} -> {batch[-1].utterance_id}. "
        f"Using one Unknown section. Last error: {last_error}",
        file=sys.stderr,
    )
    return StructureAnalysis(
        sections=[
            SectionRange(
                heading="Unknown",
                start_utterance_id=batch[0].utterance_id,
                end_utterance_id=batch[-1].utterance_id,
            )
        ]
    )


def is_unknown_heading(heading: str) -> bool:
    normalized = re.sub(r"\s+", " ", heading.strip().casefold())
    return normalized in {
        "unknown",
        "unclassified discussion",
        "unclassified",
        "unknown discussion",
    }


def section_utterances(section: SectionRange, byid: dict[str, Utterance]) -> list[Utterance]:
    start = byid[section.start_utterance_id].sequence
    end = byid[section.end_utterance_id].sequence
    return [byid[f"U{i:05d}"] for i in range(start, end + 1)]


def unknown_title_prompt(section: SectionRange, utterances: list[Utterance]) -> str:
    text = source_text(utterances)
    if len(text) > MAX_UNKNOWN_TITLE_CHARS:
        # Preserve both ends; they often contain the setup and conclusion of the discussion.
        half = MAX_UNKNOWN_TITLE_CHARS // 2
        text = text[:half] + "\n...[middle omitted for context limit]...\n" + text[-half:]
    return f"""TASK: Give this transcript section a useful descriptive title.

The section is currently titled "Unknown" because the first structure pass did not
produce a useful title. Infer the main subject from the discussion itself.

Rules:
- Return one concise topic-oriented title, not a sentence.
- Prefer the subject being taught/discussed over a description of the conversation.
- Do not invent information not supported by the transcript.
- Do not use a glossary or controlled vocabulary.
- Do not summarize the transcript.
- Do not include speaker names or utterance IDs.
- Avoid generic titles such as "Discussion", "Miscellaneous", or "Unknown".
- Return only the JSON object required by the schema.

SECTION RANGE: {section.start_utterance_id} -> {section.end_utterance_id}

UTTERANCES:
{text}
"""


def retitle_unknown_sections(
    analysis: StructureAnalysis,
    utterances: list[Utterance],
    model: str,
    url: str,
) -> StructureAnalysis:
    byid = {u.utterance_id: u for u in utterances}
    schema = TitleResult.model_json_schema()

    for section in analysis.sections:
        if not is_unknown_heading(section.heading):
            continue
        section_utts = section_utterances(section, byid)
        prompt = unknown_title_prompt(section, section_utts)
        title = None
        last_error: Exception | None = None
        for attempt in range(1, 3):
            try:
                raw = call_gemma(prompt, model, url, schema)
                result = TitleResult.model_validate(raw)
                candidate = result.heading.strip()[:MAX_SECTION_TITLE]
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
        else:
            print(
                f"WARNING: could not retitle {section.start_utterance_id} -> "
                f"{section.end_utterance_id}; keeping Unknown. Last error: {last_error}",
                file=sys.stderr,
            )
    return analysis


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


def topic_discovery_prompt(batch: list[Utterance]) -> str:
    return f"""TASK: Identify the major technical topics covered by this transcript segment.

This is TOPIC DISCOVERY. Do not use a controlled glossary. Generate natural,
meaningful topic names based on what is actually discussed.

Rules:
- Return at most {MAX_DISCOVERED_TOPICS_PER_BATCH} topics.
- Prefer substantive technical concepts over incidental details.
- Use concise noun phrases.
- Do not invent topics.
- Do not quote or reproduce transcript text.
- Avoid duplicate topics with minor wording differences.
- If the segment contains no substantive topic, return an empty list.
- Return only the JSON object required by the schema.

UTTERANCES:
{source_text(batch)}
"""


def discover_topics(
    utterances: list[Utterance],
    batch_chars: int,
    model: str,
    url: str,
) -> list[str]:
    schema = TopicDiscovery.model_json_schema()
    discovered: list[str] = []
    batches = batch_by_chars(utterances, batch_chars)

    for i, batch in enumerate(batches, 1):
        prompt = topic_discovery_prompt(batch)
        result: TopicDiscovery | None = None
        last_error: Exception | None = None
        for attempt in range(1, 3):
            try:
                raw = call_gemma(prompt, model, url, schema)
                result = TopicDiscovery.model_validate(raw)
                break
            except (ValidationError, RuntimeError) as e:
                last_error = e
                if attempt == 1:
                    prompt += "\nRETRY: Return only a compact JSON topic list."
        if result is None:
            print(
                f"WARNING: topic discovery failed for topic batch {i}/{len(batches)}: "
                f"{last_error}",
                file=sys.stderr,
            )
            continue
        for topic in result.topics:
            t = re.sub(r"\s+", " ", topic.strip())
            if t and t.casefold() not in {x.casefold() for x in discovered}:
                discovered.append(t)

    return discovered


def normalize_topics(
    discovered: list[str],
    glossary: list[dict[str, str]],
    model: str,
    url: str,
) -> tuple[list[str], dict[str, TopicMapping]]:
    if not discovered:
        return [], {}

    schema = TopicNormalization.model_json_schema()
    glossary_terms = glossary_text(glossary)
    topics_text = "\n".join(f"- {x}" for x in discovered)
    prompt = f"""TASK: Normalize discovered transcript topics to the controlled glossary.

The topics below were generated by a separate semantic discovery step. Your job is
ONLY to map them to the glossary where there is a genuine semantic match.

Rules:
1. The glossary term must be copied EXACTLY from the supplied glossary.
2. If a generated topic has no sufficiently close glossary equivalent, use null.
3. Do not invent glossary terms.
4. Do not force a match merely because the words look similar.
5. Preserve the meaning of the generated topic when choosing a glossary term.
6. Return one mapping for each generated topic.
7. Return only the JSON object required by the schema.

DISCOVERED TOPICS:
{topics_text}

CONTROLLED GLOSSARY:
{glossary_terms}
"""

    last_error: Exception | None = None
    for attempt in range(1, 3):
        try:
            raw = call_gemma(prompt, model, url, schema)
            result = TopicNormalization.model_validate(raw)
            canonical = {x["term"].casefold(): x["term"] for x in glossary}
            final: list[str] = []
            mapping: dict[str, TopicMapping] = {}
            for m in result.mappings:
                key = m.generated_topic.casefold().strip()
                if not key:
                    continue
                if m.glossary_term:
                    canon = canonical.get(m.glossary_term.casefold().strip())
                    if canon:
                        m.glossary_term = canon
                        if canon.casefold() not in {x.casefold() for x in final}:
                            final.append(canon)
                    else:
                        m.glossary_term = None
                mapping[key] = m
            return final[:MAX_FINAL_TOPICS], mapping
        except (ValidationError, RuntimeError) as e:
            last_error = e
            if attempt == 1:
                prompt += "\nRETRY: Map each generated topic exactly once; use null when no glossary match exists."

    print(f"WARNING: topic normalization failed: {last_error}", file=sys.stderr)
    return [], {}


def merge_structure(analyses: list[StructureAnalysis], byid: dict[str, Utterance]) -> StructureAnalysis:
    sections: list[SectionRange] = []
    for analysis in analyses:
        for s in analysis.sections:
            if (
                sections
                and sections[-1].heading.casefold() == s.heading.casefold()
                and byid[sections[-1].end_utterance_id].sequence + 1
                == byid[s.start_utterance_id].sequence
            ):
                sections[-1].end_utterance_id = s.end_utterance_id
            else:
                sections.append(s)
    return StructureAnalysis(sections=sections)


def expand_ids(section: SectionRange, byid: dict[str, Utterance]) -> list[str]:
    start = byid[section.start_utterance_id].sequence
    end = byid[section.end_utterance_id].sequence
    return [f"U{i:05d}" for i in range(start, end + 1)]


def validate_final_coverage(analysis: StructureAnalysis, utterances: list[Utterance]) -> None:
    byid = {u.utterance_id: u for u in utterances}
    covered: list[str] = []
    for s in analysis.sections:
        covered.extend(expand_ids(s, byid))
    expected = [u.utterance_id for u in utterances]
    if covered != expected:
        raise RuntimeError("Final section coverage does not exactly match the source transcript.")


def frontmatter(inp: Path, doc_id: str, title: str, date: str, topics: list[str], source_type: str) -> dict[str, Any]:
    return {
        "document_id": doc_id,
        "title": title,
        "document_version": 1,
        "source_type": source_type,
        "source_file": inp.name,
        "source": "personal_notes",
        "session_type": "practice",
        "course": DEFAULT_COURSE,
        "session_date": date,
        "additional_session_dates": [],
        "language": "en",
        "technical_depth": "low_to_medium",
        "topics": topics,
        "topic_discovery_completed": True,
        "topic_normalization_completed": True,
        "topic_review_required": True,
        "rag_ready": False,
        "source_url": "",
        "retrieved_at": "",
        "speaker_names_preserved": True,
        "transcript_cleaned": False,
        "transcript_structure_preserved": True,
    }


def render_section(s: SectionRange, byid: dict[str, Utterance]) -> str:
    lines = [f"## {s.heading}", "", "### Discussion", ""]
    for uid in expand_ids(s, byid):
        u = byid[uid]
        lines += [
            f"<!-- {uid} -->",
            f"**{u.speaker}**" + (f" — {u.start} → {u.end}" if u.start or u.end else ""),
            "",
            u.raw_text,
            "",
        ]
    return "\n".join(lines).strip()


def topic_review(discovered: list[str], mappings: dict[str, TopicMapping], canonical_topics: list[str]) -> str:
    rows = [
        "## Topic Review",
        "",
        "Topics are discovered freely by the LLM and then normalized against the controlled glossary. Review these mappings before treating YAML `topics` as authoritative.",
        "",
        "| Discovered topic | Glossary term | Confidence | Rationale |",
        "|---|---|---|---|",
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


def write_md(path: Path, fm: dict[str, Any], analysis: StructureAnalysis, utterances: list[Utterance], discovered: list[str], mappings: dict[str, TopicMapping]) -> None:
    byid = {u.utterance_id: u for u in utterances}
    y = yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()
    canonical_topics = fm["topics"]
    parts = [
        "---", y, "---", "", "# Transcript", "",
        "This document preserves the source utterances and speaker/timestamp provenance. "
        "The LLM provides structural annotations and semantic topic discovery; it does not replace the source discussion.",
        "",
    ]
    for s in analysis.sections:
        parts += [render_section(s, byid), ""]
    parts += [topic_review(discovered, mappings, canonical_topics), ""]
    path.write_text("\n".join(parts), encoding="utf-8")


def checkpoint_path(out: Path) -> Path:
    return out.with_suffix(out.suffix + ".checkpoint.json")


def save_checkpoint(path: Path, analyses: list[StructureAnalysis], completed: int, input_signature: str) -> None:
    path.write_text(
        json.dumps({
            "checkpoint_version": CHECKPOINT_VERSION,
            "completed_batches": completed,
            "input_signature": input_signature,
            "analyses": [a.model_dump() for a in analyses],
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def load_checkpoint(path: Path, input_signature: str) -> tuple[list[StructureAnalysis], int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("checkpoint_version") != CHECKPOINT_VERSION:
        raise ValueError(f"checkpoint version {data.get('checkpoint_version')} is not compatible with v{CHECKPOINT_VERSION}")
    if data.get("input_signature") != input_signature:
        raise ValueError("checkpoint belongs to a different transcript/batch configuration")
    analyses = [StructureAnalysis.model_validate(x) for x in data.get("analyses", [])]
    completed = int(data.get("completed_batches", 0))
    if completed != len(analyses):
        raise ValueError("checkpoint completed_batches does not match saved analyses")
    return analyses, completed


def make_signature(inp: Path, glossary: Path, batch_chars: int, model: str) -> str:
    h = hashlib.sha256()
    # Glossary is not used during the structure pass, but is included because it
    # affects the final normalization result.
    for p in (inp, glossary):
        h.update(str(p.resolve()).encode("utf-8"))
        h.update(p.read_bytes())
    h.update(str(batch_chars).encode("ascii"))
    h.update(model.encode("utf-8"))
    return h.hexdigest()


def main() -> None:
    p = argparse.ArgumentParser(description="v5 provenance-preserving Zoom transcript processor with separated semantic stages.")
    p.add_argument("--input", required=True)
    p.add_argument("--glossary", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--ollama-url", default=DEFAULT_OLLAMA_URL)
    p.add_argument("--document-id", default="")
    p.add_argument("--title", default="")
    p.add_argument("--session-date", default="")
    p.add_argument("--source-type", default="practice_lab")
    p.add_argument("--batch-chars", type=int, default=6000, help="Approximate maximum source characters per structure/topic batch.")
    p.add_argument("--no-resume", action="store_true", help="Ignore an existing v5 structure checkpoint and start from batch 1.")
    args = p.parse_args()

    inp, glossary_path, out = Path(args.input), Path(args.glossary), Path(args.output)
    if not inp.exists():
        raise FileNotFoundError(inp)
    if not glossary_path.exists():
        raise FileNotFoundError(glossary_path)
    if args.batch_chars < 1000:
        raise ValueError("--batch-chars should be at least 1000.")

    utterances = parse_transcript(inp.read_text(encoding="utf-8"))
    glossary = load_glossary(glossary_path)
    batch_list = batch_by_chars(utterances, args.batch_chars)
    checkpoint = checkpoint_path(out)
    signature = make_signature(inp, glossary_path, args.batch_chars, args.model)

    print(f"Parsed {len(utterances)} utterances; {len(batch_list)} structure batch(es). Model: {args.model}")

    analyses: list[StructureAnalysis] = []
    start_batch = 0
    if checkpoint.exists() and not args.no_resume:
        try:
            analyses, completed = load_checkpoint(checkpoint, signature)
            if 0 <= completed < len(batch_list):
                start_batch = completed
                print(f"Resuming from v5 structure checkpoint: {completed}/{len(batch_list)} batches completed.")
            elif completed == len(batch_list):
                start_batch = completed
                print("Checkpoint contains all structure batches. Continuing to post-processing without structure calls.")
            else:
                raise ValueError("checkpoint batch count is outside current batch range")
        except Exception as e:
            print(f"Checkpoint ignored; starting from batch 1: {e}")
            analyses, start_batch = [], 0

    for i in range(start_batch, len(batch_list)):
        batch = batch_list[i]
        print(f"Structure batch {i + 1}/{len(batch_list)}: {batch[0].utterance_id} -> {batch[-1].utterance_id}")
        try:
            result = analyze_structure(batch, args.model, args.ollama_url)
        except Exception as e:
            save_checkpoint(checkpoint, analyses, i, signature)
            print(f"ERROR IN STRUCTURE BATCH {i + 1}: {e}", file=sys.stderr)
            print(f"Checkpoint saved to: {checkpoint}", file=sys.stderr)
            raise
        analyses.append(result)
        save_checkpoint(checkpoint, analyses, i + 1, signature)

    byid = {u.utterance_id: u for u in utterances}
    final = merge_structure(analyses, byid)
    validate_final_coverage(final, utterances)

    print("Running second-pass title generation for Unknown sections...")
    final = retitle_unknown_sections(final, utterances, args.model, args.ollama_url)
    validate_final_coverage(final, utterances)

    print("Running free-form file topic discovery...")
    discovered = discover_topics(utterances, args.batch_chars, args.model, args.ollama_url)
    print(f"Discovered {len(discovered)} unique free-form topic candidate(s).")

    print("Normalizing discovered topics against the controlled glossary...")
    canonical_topics, mappings = normalize_topics(discovered, glossary, args.model, args.ollama_url)
    print(f"Normalized to {len(canonical_topics)} canonical glossary topic(s).")

    fm = frontmatter(
        inp,
        args.document_id or inp.stem,
        args.title or inp.stem,
        args.session_date,
        canonical_topics,
        args.source_type,
    )
    write_md(out, fm, final, utterances, discovered, mappings)

    if checkpoint.exists():
        checkpoint.unlink()

    unknown_remaining = sum(1 for s in final.sections if is_unknown_heading(s.heading))
    print(
        f"Created: {out}\n"
        f"Utterances preserved: {len(utterances)}\n"
        f"Sections: {len(final.sections)}\n"
        f"Unknown sections remaining: {unknown_remaining}\n"
        f"Free-form topics discovered: {len(discovered)}\n"
        f"Canonical glossary topics: {len(canonical_topics)}\n"
        f"Manual topic review: REQUIRED"
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as e:
        print(f"ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)
