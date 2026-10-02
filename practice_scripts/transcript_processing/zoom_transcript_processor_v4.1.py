#!/usr/bin/env python3
"""Provenance-preserving Zoom transcript processor using local Ollama Gemma.

v4 design:
- The LLM creates a compact structural/semantic map only.
- Sections are represented by contiguous utterance ID ranges, not long ID lists.
- Topic/decision/action evidence is capped to a small number of representative IDs.
- Python deterministically expands ranges and reconstructs the original transcript.
- The transcript is never summarized or replaced by the LLM.
- Checkpointing supports resume after a failed batch.
"""
from __future__ import annotations

import argparse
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
CHECKPOINT_VERSION = 4
MAX_EVIDENCE = 3
MAX_TOPICS_PER_SECTION = 5
MAX_CONCEPTS_PER_SECTION = 8
MAX_DECISIONS_PER_SECTION = 4
MAX_ACTIONS_PER_SECTION = 4

TS = re.compile(
    r"^\s*(\d{1,2}:\d{2}:\d{2}(?:[.,]\d{1,3})?)\s*(?:-->|->|–>|—>)\s*"
    r"(\d{1,2}:\d{2}:\d{2}(?:[.,]\d{1,3})?)\s*$"
)
SP = re.compile(r"^\s*([^:\n]{1,150}):\s*(.*)$")


@dataclass
class Utterance:
    utterance_id: str
    speaker: str
    start: str
    end: str
    raw_text: str
    sequence: int


class TopicCandidate(BaseModel):
    term: str
    evidence_utterance_ids: list[str] = Field(
        default_factory=list,
        max_length=MAX_EVIDENCE,
        description="At most 3 representative evidence utterance IDs."
    )
    confidence: str = "medium"
    rationale: str = ""


class Decision(BaseModel):
    description: str
    utterance_ids: list[str] = Field(
        default_factory=list,
        max_length=MAX_EVIDENCE,
        description="At most 3 representative evidence utterance IDs."
    )


class ActionItem(BaseModel):
    description: str
    owner: str = ""
    utterance_ids: list[str] = Field(
        default_factory=list,
        max_length=MAX_EVIDENCE,
        description="At most 3 representative evidence utterance IDs."
    )


class SectionRange(BaseModel):
    """Compact representation of a contiguous section in the source."""

    heading: str
    start_utterance_id: str
    end_utterance_id: str
    topic_candidates: list[TopicCandidate] = Field(
        default_factory=list,
        max_length=MAX_TOPICS_PER_SECTION,
    )
    concepts: list[str] = Field(
        default_factory=list,
        max_length=MAX_CONCEPTS_PER_SECTION,
    )
    decisions: list[Decision] = Field(
        default_factory=list,
        max_length=MAX_DECISIONS_PER_SECTION,
    )
    action_items: list[ActionItem] = Field(
        default_factory=list,
        max_length=MAX_ACTIONS_PER_SECTION,
    )


class Analysis(BaseModel):
    # Do not allow the model to satisfy the schema with {"sections": []}.
    # Empty sections were the cause of the batch-7 failure in Gemma 3 4B.
    sections: list[SectionRange] = Field(default_factory=list, min_length=1)


def parse_transcript(text: str) -> list[Utterance]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").splitlines()
    out: list[Utterance] = []
    start = end = speaker = None
    body: list[str] = []

    def flush() -> None:
        nonlocal start, end, speaker, body
        txt = " ".join(x.strip() for x in body if x.strip()).strip()
        if txt:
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
            m = SP.match(line)
            if m:
                flush()
                speaker = m.group(1).strip()
                body.append(m.group(2).strip())
                continue

        body.append(line)

    flush()

    if not out:
        raise ValueError(
            "No transcript utterances could be parsed. Check the TXT format."
        )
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
    # Only canonical values are supplied to keep the prompt compact.
    return "\n".join(f"- {x['term']}" for x in glossary)


def call_gemma(
    prompt: str,
    model: str,
    url: str,
    schema: dict[str, Any],
    timeout: int = 600,
) -> dict[str, Any]:
    """Call Ollama using the application JSON schema."""
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a strict transcript annotation engine. "
                    "You are not a summarizer and not a transcript converter. "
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
                f"Ollama returned HTTP 404 for {url}. "
                "Verify Ollama is running and this is the /api/chat endpoint."
            ) from e
        raise RuntimeError(
            f"Ollama returned HTTP {r.status_code}: {r.text[:1500]}"
        ) from e
    except requests.exceptions.ConnectionError as e:
        raise RuntimeError(
            f"Could not connect to Ollama at {url}. "
            "Start Ollama and verify localhost:11434."
        ) from e
    except requests.exceptions.Timeout as e:
        raise RuntimeError(
            f"Ollama timed out after {timeout} seconds."
        ) from e

    try:
        content = r.json()["message"]["content"]
    except Exception as e:
        raise RuntimeError(
            f"Unexpected Ollama response:\n{r.text[:4000]}"
        ) from e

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


def prompt_for(batch: list[Utterance], glossary: list[dict[str, str]]) -> str:
    src = "\n\n".join(
        f"[{u.utterance_id}] {u.start} --> {u.end} | {u.speaker}\n{u.raw_text}"
        for u in batch
    )

    first_id = batch[0].utterance_id
    last_id = batch[-1].utterance_id

    return f"""TASK: Create a compact structural annotation map for this transcript segment.

THIS IS NOT A SUMMARIZATION TASK.

The Python program owns the transcript text and will reconstruct the final
Markdown from the original utterances. You must NOT rewrite, summarize,
combine, or reproduce transcript text.

CRITICAL OUTPUT DESIGN:
- The supplied segment contains utterances {first_id} through {last_id}.
- Represent each section using ONLY a contiguous range:
  start_utterance_id + end_utterance_id.
- Do NOT return an utterance_ids list for a section.
- Do NOT return transcript text, timestamps, speakers, duration, or segments.
- Topic/decision/action evidence is limited to AT MOST 3 representative
  utterance IDs per item. Never list every utterance as evidence.

NON-NEGOTIABLE RULES:
1. Cover the supplied utterances from {first_id} through {last_id} exactly once.
2. Sections MUST be contiguous and non-overlapping within this batch.
3. The first section must start at {first_id}.
4. The final section must end at {last_id}.
5. If the subject changes, start a new section at the relevant utterance.
6. If the discussion returns to an earlier subject later, create a new section;
   do not create a non-contiguous section.
7. Use only the exact utterance IDs supplied below. Never invent IDs.
8. Do not output transcript text.
9. Do not create fields named utterance_ids, segments, transcript, text,
   start, end, duration, speaker, or raw_text.
10. A section heading should describe the subject actually discussed.
11. A topic candidate must exactly match a controlled glossary term.
12. Only propose a topic when the segment provides direct evidence for it.
13. Each topic candidate may cite at most 3 representative evidence IDs.
14. Concepts must be explicitly supported by the segment; prefer a small list.
15. Decisions must be actual decisions/agreements, not general statements.
16. Action items must be actual follow-up actions; include an owner only when
    the speaker explicitly identifies one.
17. Decisions and action items may cite at most 3 representative evidence IDs.
18. If there are no decisions or action items, return empty lists.
19. Keep the output compact. Do not repeat the same evidence ID unnecessarily.
20. Return exactly the JSON object required by the schema.

CONTROLLED GLOSSARY:
{glossary_text(glossary)}

UTTERANCES:
{src}
"""


def validate_and_expand(
    analysis: Analysis,
    batch: list[Utterance],
    glossary: list[dict[str, str]],
) -> Analysis:
    """Validate compact ranges and expand them into source utterance IDs."""
    if not analysis.sections:
        raise RuntimeError("Gemma returned no sections for a non-empty batch.")

    valid_ids = [u.utterance_id for u in batch]
    valid_set = set(valid_ids)
    position = {uid: i for i, uid in enumerate(valid_ids)}
    lookup = {x["term"].casefold(): x["term"] for x in glossary}

    expanded_sections: list[SectionRange] = []
    expected_start = 0

    for section_index, section in enumerate(analysis.sections, start=1):
        start = section.start_utterance_id
        end = section.end_utterance_id

        if start not in valid_set or end not in valid_set:
            raise RuntimeError(
                f"Section {section_index} has an invalid range: {start} -> {end}."
            )

        start_pos = position[start]
        end_pos = position[end]

        if start_pos > end_pos:
            raise RuntimeError(
                f"Section {section_index} has reversed range: {start} -> {end}."
            )

        if start_pos != expected_start:
            expected_id = valid_ids[expected_start]
            raise RuntimeError(
                f"Section {section_index} is not contiguous. "
                f"Expected start {expected_id}, got {start}."
            )

        evidence_items = [
            ("topic", c.evidence_utterance_ids)
            for c in section.topic_candidates
        ] + [
            ("decision", d.utterance_ids)
            for d in section.decisions
        ] + [
            ("action", x.utterance_ids)
            for x in section.action_items
        ]

        for item_type, evidence_ids in evidence_items:
            if len(evidence_ids) > MAX_EVIDENCE:
                raise RuntimeError(
                    f"Section {section_index} contains more than {MAX_EVIDENCE} "
                    f"evidence IDs for a {item_type}."
                )
            for uid in evidence_ids:
                if uid not in valid_set:
                    raise RuntimeError(
                        f"Section {section_index} contains invalid evidence ID {uid}."
                    )
                if not (start_pos <= position[uid] <= end_pos):
                    raise RuntimeError(
                        f"Section {section_index}: evidence ID {uid} is outside "
                        f"its section range {start} -> {end}."
                    )

        # Enforce controlled glossary terms. Unknown terms are discarded rather
        # than silently promoted into authoritative metadata.
        cleaned_topics: list[TopicCandidate] = []
        for c in section.topic_candidates:
            canon = lookup.get(c.term.casefold())
            ev = list(dict.fromkeys(c.evidence_utterance_ids))
            if canon and ev:
                c.term = canon
                c.evidence_utterance_ids = ev[:MAX_EVIDENCE]
                cleaned_topics.append(c)
        section.topic_candidates = cleaned_topics

        section.concepts = list(
            dict.fromkeys(x.strip() for x in section.concepts if x.strip())
        )[:MAX_CONCEPTS_PER_SECTION]

        # Keep the model's compact metadata, but strip duplicate evidence IDs.
        for d in section.decisions:
            d.utterance_ids = list(dict.fromkeys(d.utterance_ids))[:MAX_EVIDENCE]
        for x in section.action_items:
            x.utterance_ids = list(dict.fromkeys(x.utterance_ids))[:MAX_EVIDENCE]

        # Expand the compact range for deterministic Markdown rendering.
        expanded_ids = valid_ids[start_pos : end_pos + 1]
        expanded_sections.append(
            SectionRange(
                heading=section.heading.strip() or "Unclassified Discussion",
                start_utterance_id=expanded_ids[0],
                end_utterance_id=expanded_ids[-1],
                topic_candidates=section.topic_candidates,
                concepts=section.concepts,
                decisions=section.decisions,
                action_items=section.action_items,
            )
        )
        expected_start = end_pos + 1

    if expected_start != len(valid_ids):
        raise RuntimeError(
            f"Gemma did not cover the complete batch. "
            f"Expected final ID {valid_ids[-1]}, but coverage stopped at "
            f"{valid_ids[expected_start - 1] if expected_start else 'none'}."
        )

    return Analysis(sections=expanded_sections)


def analyze(
    batch: list[Utterance],
    glossary: list[dict[str, str]],
    model: str,
    url: str,
) -> Analysis:
    schema = Analysis.model_json_schema()
    prompt = prompt_for(batch, glossary)
    last_error: Exception | None = None

    for attempt in range(1, 3):
        try:
            raw = call_gemma(prompt, model, url, schema)
            parsed = Analysis.model_validate(raw)
            return validate_and_expand(parsed, batch, glossary)
        except (ValidationError, RuntimeError) as e:
            last_error = e
            if attempt == 1:
                prompt += f"""

IMPORTANT CORRECTION — RETRY:
Your previous response failed the application contract.
Return ONLY the required JSON object.

For this retry, remember:
- Do NOT output an utterance_ids array for sections.
- Each section has only start_utterance_id and end_utterance_id.
- Sections must cover {batch[0].utterance_id} through {batch[-1].utterance_id}
  contiguously and exactly once.
- Use at most {MAX_EVIDENCE} evidence IDs for each topic, decision, or action.
- Do not reproduce transcript text.
- Keep the response compact.
"""

    # Last-resort deterministic fallback. The transcript must never be lost just
    # because the local model cannot produce a structural annotation. Python owns
    # source preservation, so represent the whole batch as one unclassified
    # section and allow processing/checkpointing to continue.
    print(
        "WARNING: Gemma could not produce a valid structural map after 2 attempts. "
        f"Falling back to one unclassified section for {batch[0].utterance_id} "
        f"-> {batch[-1].utterance_id}. Last error: {last_error}",
        file=sys.stderr,
    )
    return Analysis(
        sections=[
            SectionRange(
                heading="Unclassified Discussion",
                start_utterance_id=batch[0].utterance_id,
                end_utterance_id=batch[-1].utterance_id,
            )
        ]
    )


def batches(utterances: list[Utterance], max_chars: int) -> list[list[Utterance]]:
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


def expand_section_ids(section: SectionRange, byid: dict[str, Utterance]) -> list[str]:
    start = byid[section.start_utterance_id].sequence
    end = byid[section.end_utterance_id].sequence
    return [f"U{i:05d}" for i in range(start, end + 1)]


def merge(analyses: list[Analysis], byid: dict[str, Utterance]) -> Analysis:
    """Merge adjacent sections with identical headings and retain contiguous ranges."""
    sections: list[SectionRange] = []

    for analysis in analyses:
        for s in analysis.sections:
            if not s.start_utterance_id or not s.end_utterance_id:
                continue

            if (
                sections
                and sections[-1].heading.casefold() == s.heading.casefold()
                and byid[sections[-1].end_utterance_id].sequence + 1
                == byid[s.start_utterance_id].sequence
            ):
                prev = sections[-1]
                prev.end_utterance_id = s.end_utterance_id
                prev.concepts += s.concepts
                prev.topic_candidates += s.topic_candidates
                prev.decisions += s.decisions
                prev.action_items += s.action_items
            else:
                sections.append(s)

    for s in sections:
        s.concepts = list(dict.fromkeys(x.strip() for x in s.concepts if x.strip()))
        topic_map: dict[str, TopicCandidate] = {}
        for c in s.topic_candidates:
            key = c.term.casefold()
            if key not in topic_map:
                topic_map[key] = c
            else:
                topic_map[key].evidence_utterance_ids = list(
                    dict.fromkeys(
                        topic_map[key].evidence_utterance_ids
                        + c.evidence_utterance_ids
                    )
                )[:MAX_EVIDENCE]
        s.topic_candidates = list(topic_map.values())

    return Analysis(sections=sections)


def frontmatter(
    inp: Path,
    doc_id: str,
    title: str,
    date: str,
    topics: list[str],
    source_type: str,
) -> dict[str, Any]:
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
        "topic_review_required": True,
        "rag_ready": False,
        "source_url": "",
        "retrieved_at": "",
        "speaker_names_preserved": True,
        "transcript_cleaned": False,
        "transcript_structure_preserved": True,
    }


def render_section(s: SectionRange, byid: dict[str, Utterance]) -> str:
    lines = [f"## {s.heading}", ""]

    if s.topic_candidates:
        lines += ["**Topic candidates:**", ""]
        for c in s.topic_candidates:
            evidence = ", ".join(c.evidence_utterance_ids)
            lines.append(
                f"- **{c.term}** ({c.confidence}; evidence: {evidence})"
            )
        lines.append("")

    if s.concepts:
        lines += ["### Key Concepts and Entities", ""]
        lines += [f"- {x}" for x in s.concepts]
        lines.append("")

    lines += ["### Discussion", ""]
    for uid in expand_section_ids(s, byid):
        u = byid.get(uid)
        if u:
            lines += [
                f"<!-- {uid} -->",
                f"**{u.speaker}**"
                + (f" — {u.start} → {u.end}" if u.start or u.end else ""),
                "",
                u.raw_text,
                "",
            ]

    if s.decisions:
        lines += ["### Decisions", ""]
        for d in s.decisions:
            evidence = ", ".join(d.utterance_ids)
            lines.append(f"- {d.description} (evidence: {evidence})")
        lines.append("")

    if s.action_items:
        lines += ["### Action Items", ""]
        for x in s.action_items:
            owner = f"; Owner: {x.owner}" if x.owner else ""
            evidence = ", ".join(x.utterance_ids)
            lines.append(
                f"- {x.description}{owner} (evidence: {evidence})"
            )
        lines.append("")

    return "\n".join(lines).strip()


def topic_review(a: Analysis) -> str:
    rows = [
        "## Topic Review",
        "",
        "Topics are LLM-generated candidates constrained to the controlled glossary. "
        "Review these before treating YAML `topics` as authoritative.",
        "",
        "| Topic | Confidence | Evidence | Rationale |",
        "|---|---|---|---|",
    ]
    seen: set[str] = set()
    for s in a.sections:
        for c in s.topic_candidates:
            key = c.term.casefold()
            if key in seen:
                continue
            seen.add(key)
            rationale = c.rationale.replace("|", "\\|").replace("\n", " ")
            rows.append(
                f"| {c.term} | {c.confidence} | "
                f"{', '.join(c.evidence_utterance_ids)} | {rationale} |"
            )
    if len(rows) == 6:
        rows.append(
            "| None | — | — | No supported glossary topic candidates found. |"
        )
    return "\n".join(rows)


def write_md(
    path: Path,
    fm: dict[str, Any],
    analysis: Analysis,
    utterances: list[Utterance],
) -> None:
    byid = {u.utterance_id: u for u in utterances}
    y = yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()
    parts = [
        "---",
        y,
        "---",
        "",
        "# Transcript",
        "",
        "This document preserves the source utterances and speaker/timestamp "
        "provenance. The LLM provides structural annotations and candidate "
        "metadata; it does not replace the source discussion.",
        "",
    ]

    for s in analysis.sections:
        parts += [render_section(s, byid), ""]

    parts += [topic_review(analysis), ""]
    path.write_text("\n".join(parts), encoding="utf-8")


def checkpoint_path(out: Path) -> Path:
    return out.with_suffix(out.suffix + ".checkpoint.json")


def save_checkpoint(
    path: Path,
    analyses: list[Analysis],
    completed: int,
    input_signature: str,
) -> None:
    path.write_text(
        json.dumps(
            {
                "checkpoint_version": CHECKPOINT_VERSION,
                "completed_batches": completed,
                "input_signature": input_signature,
                "analyses": [a.model_dump() for a in analyses],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def load_checkpoint(
    path: Path,
    input_signature: str,
) -> tuple[list[Analysis], int]:
    data = json.loads(path.read_text(encoding="utf-8"))

    if data.get("checkpoint_version") != CHECKPOINT_VERSION:
        raise ValueError(
            f"checkpoint version {data.get('checkpoint_version')} is not compatible "
            f"with v{CHECKPOINT_VERSION}"
        )

    if data.get("input_signature") != input_signature:
        raise ValueError("checkpoint belongs to a different transcript/glossary/batch configuration")

    analyses = [Analysis.model_validate(x) for x in data.get("analyses", [])]
    completed = int(data.get("completed_batches", 0))

    if completed != len(analyses):
        raise ValueError("checkpoint completed_batches does not match saved analyses")

    return analyses, completed


def make_signature(
    inp: Path,
    glossary: Path,
    batch_chars: int,
    model: str,
) -> str:
    import hashlib

    h = hashlib.sha256()
    for p in (inp, glossary):
        h.update(str(p.resolve()).encode("utf-8"))
        h.update(p.read_bytes())
    h.update(str(batch_chars).encode("ascii"))
    h.update(model.encode("utf-8"))
    return h.hexdigest()


def main() -> None:
    p = argparse.ArgumentParser(
        description="Preserve Zoom transcript source text while using Gemma for compact structural annotation."
    )
    p.add_argument("--input", required=True)
    p.add_argument("--glossary", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--ollama-url", default=DEFAULT_OLLAMA_URL)
    p.add_argument("--document-id", default="")
    p.add_argument("--title", default="")
    p.add_argument("--session-date", default="")
    p.add_argument("--source-type", default="practice_lab")
    p.add_argument(
        "--batch-chars",
        type=int,
        default=6000,
        help="Approximate maximum source characters per Gemma batch.",
    )
    p.add_argument(
        "--no-resume",
        action="store_true",
        help="Ignore an existing v4 checkpoint and start from batch 1.",
    )

    args = p.parse_args()
    inp, glossary_path, out = (
        Path(args.input),
        Path(args.glossary),
        Path(args.output),
    )

    if not inp.exists():
        raise FileNotFoundError(inp)
    if not glossary_path.exists():
        raise FileNotFoundError(glossary_path)
    if args.batch_chars < 1000:
        raise ValueError("--batch-chars should be at least 1000.")

    utterances = parse_transcript(inp.read_text(encoding="utf-8"))
    glossary = load_glossary(glossary_path)
    batch_list = batches(utterances, args.batch_chars)
    checkpoint = checkpoint_path(out)
    signature = make_signature(inp, glossary_path, args.batch_chars, args.model)

    print(
        f"Parsed {len(utterances)} utterances; {len(batch_list)} Gemma batch(es). "
        f"Model: {args.model}"
    )

    analyses: list[Analysis] = []
    start_batch = 0

    if checkpoint.exists() and not args.no_resume:
        try:
            analyses, completed = load_checkpoint(checkpoint, signature)
            if 0 <= completed < len(batch_list):
                start_batch = completed
                print(
                    f"Resuming from v4 checkpoint: {completed}/{len(batch_list)} "
                    "batches already completed."
                )
            elif completed == len(batch_list):
                # A completed checkpoint without a final Markdown file can be
                # safely finalized without another LLM call.
                start_batch = completed
                print(
                    "Checkpoint contains all batches. Finalizing Markdown without "
                    "calling Gemma again."
                )
            else:
                raise ValueError("checkpoint batch count is outside current batch range")
        except Exception as e:
            print(f"Checkpoint ignored; starting from batch 1: {e}")
            analyses, start_batch = [], 0

    for i in range(start_batch, len(batch_list)):
        batch = batch_list[i]
        print(
            f"Batch {i + 1}/{len(batch_list)}: "
            f"{batch[0].utterance_id} -> {batch[-1].utterance_id}"
        )

        try:
            result = analyze(batch, glossary, args.model, args.ollama_url)
        except Exception as e:
            save_checkpoint(checkpoint, analyses, i, signature)
            print()
            print("=" * 78)
            print(f"ERROR IN BATCH {i + 1}/{len(batch_list)}")
            print(f"Utterances: {batch[0].utterance_id} -> {batch[-1].utterance_id}")
            print(f"Model: {args.model}")
            print(f"Error type: {type(e).__name__}")
            print(f"Cause: {e}")
            print()
            print("No Markdown was written because processing is incomplete.")
            print(f"Checkpoint saved to: {checkpoint}")
            print("Re-run the same command to resume from this batch.")
            print("=" * 78)
            raise

        analyses.append(result)
        save_checkpoint(checkpoint, analyses, i + 1, signature)

    byid = {u.utterance_id: u for u in utterances}
    final = merge(analyses, byid)

    # Final deterministic coverage check across the entire document.
    covered: list[str] = []
    for s in final.sections:
        covered.extend(expand_section_ids(s, byid))

    expected = [u.utterance_id for u in utterances]
    if covered != expected:
        raise RuntimeError(
            "Final section coverage does not exactly match the source transcript. "
            "Markdown was not written."
        )

    topics = list(
        dict.fromkeys(
            c.term for s in final.sections for c in s.topic_candidates
        )
    )

    fm = frontmatter(
        inp,
        args.document_id or inp.stem,
        args.title or inp.stem,
        args.session_date,
        topics,
        args.source_type,
    )

    write_md(out, fm, final, utterances)

    if checkpoint.exists():
        checkpoint.unlink()

    print(
        f"Created: {out}\n"
        f"Utterances preserved: {len(utterances)}\n"
        f"Sections: {len(final.sections)}\n"
        f"Topic candidates: {len(topics)}\n"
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
