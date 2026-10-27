#!/usr/bin/env python3
"""
Lightweight RAG over a small corpus of .txt and .md files.

Pipeline:
    corpus/*.txt, corpus/*.md
          -> source-specific loading/chunking
          -> embeddings
          -> Qdrant
          -> retrieval
          -> LLM answer + citations

Markdown files use the existing deterministic Markdown loader/parser/chunker
logic without modification. Plain-text files retain the Mini-RAG text loading
and heuristic section-aware paragraph chunking logic.

Run:
    python lightweight_rag_text_markdown.py ingest
    python lightweight_rag_text_markdown.py ask
    python lightweight_rag_text_markdown.py validate

The validation harness is retained for later evaluation using:
    data/predefined_questions.jsonl
    data/learner_questions.jsonl (optional)
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import sys
import time
import uuid
import hashlib
from abc import ABC, abstractmethod
from datetime import date, datetime
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from dotenv import load_dotenv
load_dotenv(r"C:\Users\prahn\OneDrive\Documents\IITM-Pravartak\Pravartak_Practice\practice_scripts\RAG_lite_sbx\.env")
# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

CORPUS_DIR = Path(__file__).parent / "corpus"
DATA_DIR = Path(__file__).parent / "data"
COLLECTION_NAME = "lightweight_rag"
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIM = 1536
CHAT_MODEL = "gpt-4o-mini"

# This is retained for the text-file implementation from the original RAG.
TARGET_CHUNK_SIZE = 500
CHUNK_OVERLAP = 80  # retained from the original Mini-RAG configuration


# ---------------------------------------------------------------------------
# Logging / clients
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

load_dotenv()

openai = OpenAI()
qdrant = QdrantClient(
    url=os.environ["QDRANT_URL"],
    api_key=os.environ.get("QDRANT_API_KEY"),
)


# ===========================================================================
# MARKDOWN CHUNKING
# ===========================================================================
# The classes in this section are intentionally retained from the supplied
# Markdown chunker. The chunking logic is not changed.


class DocumentMetadata(BaseModel):
    """
    Metadata extracted from the YAML front matter of a Markdown document.

    The corpus strategy deliberately allows different source types to carry
    different metadata. Therefore extra fields are preserved rather than
    rejected. Known fields are typed and validated by Pydantic.
    """

    model_config = ConfigDict(extra="allow")

    document_id: str | None = None
    source: str | None = None
    source_type: str | None = None
    document_type: str | None = None

    session_type: str | None = None
    session_date: str | None = None
    language: str | None = None
    technical_depth: str | None = None

    rag_ready: bool | None = None
    chunking_strategy: str | None = None

    topics: list[str] = Field(default_factory=list)
    glossary_terms: list[str] = Field(default_factory=list)

    source_url: str | None = None
    retrieved_at: str | None = None
    provenance: str | None = None

    speaker_names_preserved: bool | None = None
    transcript_cleaned: bool | None = None

    @field_validator("topics", "glossary_terms", mode="before")
    @classmethod
    def normalize_string_lists(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value]
        if isinstance(value, (list, tuple, set)):
            return [str(item) for item in value]
        raise TypeError("Expected a string or a list of strings.")

    @field_validator("session_date", "retrieved_at", mode="before")
    @classmethod
    def normalize_dates(cls, value: Any) -> str | None:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, date):
            return value.isoformat()
        return str(value)


class MarkdownDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    metadata: DocumentMetadata
    body: str


class MarkdownSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    level: int = Field(ge=1, le=6)
    title: str
    heading_path: list[str]
    content: str


class ChunkMetadata(BaseModel):
    model_config = ConfigDict(extra="allow")

    document_id: str
    document_type: str
    source: str
    file_name: str
    file_path: str

    section: str
    section_path: list[str]

    token_count: int = Field(ge=0)
    character_count: int = Field(ge=0)

    topic: str | None = None
    topics: list[str] = Field(default_factory=list)
    glossary_terms: list[str] = Field(default_factory=list)

    speaker: str | None = None
    timestamp: str | None = None

    source_url: str | None = None
    retrieved_at: str | None = None
    provenance: str | None = None


class DocumentChunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: str
    text: str = Field(min_length=1)
    metadata: ChunkMetadata


class ChunkingConfig(BaseModel):
    max_chunk_chars: int = Field(default=500, ge=1)


class BaseDocumentLoader(ABC):
    def __init__(self, path: str | Path):
        self.path = Path(path)

    @abstractmethod
    async def load(self) -> str:
        pass


class MarkdownLoader(BaseDocumentLoader):
    """Loads Markdown files (.md)."""

    async def load(self) -> str:
        logger.info("Loading markdown file: %s", self.path.name)

        if not self.path.exists():
            logger.error("File not found: %s", self.path)
            raise FileNotFoundError(f"File not found: {self.path}")

        if self.path.suffix.lower() != ".md":
            raise ValueError(f"Expected a Markdown file: {self.path}")

        loop = asyncio.get_running_loop()

        def _read_file() -> str:
            try:
                with self.path.open("r", encoding="utf-8") as file:
                    return file.read()
            except Exception:
                logger.exception("Error reading markdown file: %s", self.path)
                raise

        return await loop.run_in_executor(None, _read_file)


class MarkdownParser:
    FRONT_MATTER_START = "---"
    FRONT_MATTER_END_MARKERS = {"---", "..."}

    def parse(
        self,
        raw_markdown: str,
        path: str | Path,
    ) -> MarkdownDocument:
        metadata_dict, body = self._split_front_matter(raw_markdown)

        try:
            metadata = DocumentMetadata.model_validate(metadata_dict)
            return MarkdownDocument(
                path=str(path),
                metadata=metadata,
                body=body,
            )
        except ValidationError:
            logger.exception("Invalid document metadata: %s", path)
            raise

    def _split_front_matter(
        self,
        raw_markdown: str,
    ) -> tuple[dict[str, Any], str]:
        lines = raw_markdown.splitlines()

        if not lines or lines[0].strip() != self.FRONT_MATTER_START:
            logger.warning("No YAML front matter found")
            return {}, raw_markdown.strip()

        closing_index = None

        for index in range(1, len(lines)):
            if lines[index].strip() in self.FRONT_MATTER_END_MARKERS:
                closing_index = index
                break

        if closing_index is None:
            raise ValueError(
                "Markdown starts with YAML front matter marker '---', "
                "but no closing YAML marker was found."
            )

        yaml_text = "\n".join(lines[1:closing_index])

        try:
            metadata = yaml.safe_load(yaml_text) or {}
        except yaml.YAMLError as exc:
            raise ValueError(f"Invalid YAML front matter: {exc}") from exc

        if not isinstance(metadata, dict):
            raise ValueError(
                "YAML front matter must contain a mapping of metadata fields."
            )

        body = "\n".join(lines[closing_index + 1:]).strip()

        return metadata, body

    def parse_sections(
        self,
        document: MarkdownDocument,
    ) -> list[MarkdownSection]:
        lines = document.body.splitlines()
        sections: list[MarkdownSection] = []

        heading_path: list[str] = []
        current_level = 1
        current_title = "Document"
        current_lines: list[str] = []

        in_fenced_code = False
        fence_character: str | None = None

        def flush() -> None:
            nonlocal current_lines

            content = "\n".join(current_lines).strip()

            if content:
                sections.append(
                    MarkdownSection(
                        level=current_level,
                        title=current_title,
                        heading_path=heading_path.copy(),
                        content=content,
                    )
                )

            current_lines = []

        for line in lines:
            stripped = line.strip()
            fence_match = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)

            if fence_match:
                marker = fence_match.group(1)[0]

                if not in_fenced_code:
                    in_fenced_code = True
                    fence_character = marker
                elif marker == fence_character:
                    in_fenced_code = False
                    fence_character = None

                current_lines.append(line)
                continue

            if in_fenced_code:
                current_lines.append(line)
                continue

            match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)

            if match:
                flush()

                current_level = len(match.group(1))
                current_title = match.group(2).strip()

                heading_path[:] = heading_path[: current_level - 1]
                heading_path.append(current_title)
            else:
                current_lines.append(line)

        flush()
        return sections


class TokenCounter:
    """Retained utility from the Markdown chunker."""

    def __init__(self) -> None:
        self._encoder = None

        try:
            import tiktoken

            self._encoder = tiktoken.get_encoding("cl100k_base")
            logger.info("Using tiktoken cl100k_base for token estimates")
        except ImportError:
            logger.warning(
                "tiktoken is not installed; using whitespace token estimates"
            )
        except Exception:
            logger.exception("Could not initialize tiktoken")
            self._encoder = None

    def count(self, text: str) -> int:
        if self._encoder is not None:
            return len(self._encoder.encode(text))
        return len(re.findall(r"\S+", text))


class MarkdownChunker:
    """
    Section-aware, paragraph-preserving Markdown chunker.

    This is the supplied Markdown chunking implementation. Its logic is kept
    unchanged: Markdown headings define semantic boundaries, paragraphs are
    packed within a section up to max_chunk_chars, and paragraphs are never
    split.
    """

    def __init__(self, config: ChunkingConfig):
        self.config = config

    def chunk(
        self,
        document: MarkdownDocument,
        sections: list[MarkdownSection],
    ) -> list[DocumentChunk]:
        document_id = self._document_id(document)

        document_type = (
            document.metadata.source_type
            or document.metadata.document_type
            or "markdown"
        )

        chunks: list[DocumentChunk] = []

        for section in sections:
            if not section.content.strip():
                continue

            paragraphs = self._split_paragraphs(section.content)

            section_chunks = self._chunk_section(
                section=section,
                paragraphs=paragraphs,
            )

            for text in section_chunks:
                chunk_index = len(chunks)

                metadata = ChunkMetadata(
                    document_id=document_id,
                    document_type=document_type,
                    source=document.metadata.source or "",
                    file_name=Path(document.path).name,
                    file_path=str(Path(document.path).resolve()),
                    section=section.title,
                    section_path=section.heading_path,
                    token_count=self._estimate_token_count(text),
                    character_count=len(text),
                    topics=document.metadata.topics,
                    glossary_terms=document.metadata.glossary_terms,
                    source_url=document.metadata.source_url,
                    retrieved_at=document.metadata.retrieved_at,
                    provenance=document.metadata.provenance,
                )

                chunk_id = self._chunk_id(
                    document_id=document_id,
                    index=chunk_index,
                    text=text,
                )

                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        text=text,
                        metadata=metadata,
                    )
                )

        return chunks

    def _chunk_section(
        self,
        section: MarkdownSection,
        paragraphs: list[str],
    ) -> list[str]:
        chunks: list[str] = []
        current_paragraphs: list[str] = []
        current_size = 0

        for paragraph in paragraphs:
            paragraph_size = len(paragraph)

            if not current_paragraphs:
                current_paragraphs = [paragraph]
                current_size = paragraph_size
                continue

            candidate_size = (
                current_size
                + 2
                + paragraph_size
            )

            if candidate_size > self.config.max_chunk_chars:
                chunks.append("\n\n".join(current_paragraphs))

                current_paragraphs = [paragraph]
                current_size = paragraph_size
            else:
                current_paragraphs.append(paragraph)
                current_size = candidate_size

        if current_paragraphs:
            chunks.append("\n\n".join(current_paragraphs))

        return chunks

    @staticmethod
    def _split_paragraphs(text: str) -> list[str]:
        lines = text.splitlines()
        blocks: list[str] = []
        current: list[str] = []

        in_fenced_code = False
        fence_character: str | None = None

        def flush() -> None:
            if current:
                block = "\n".join(current).strip()
                if block:
                    blocks.append(block)
                current.clear()

        for line in lines:
            stripped = line.strip()
            fence_match = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)

            if fence_match:
                marker = fence_match.group(1)[0]

                if not in_fenced_code:
                    in_fenced_code = True
                    fence_character = marker
                elif marker == fence_character:
                    in_fenced_code = False
                    fence_character = None

                current.append(line)
                continue

            if not in_fenced_code and not stripped:
                flush()
                continue

            current.append(line)

        flush()
        return blocks

    @staticmethod
    def _estimate_token_count(text: str) -> int:
        return len(re.findall(r"\S+", text))

    @staticmethod
    def _document_id(document: MarkdownDocument) -> str:
        if document.metadata.document_id:
            return document.metadata.document_id

        path_bytes = str(Path(document.path).resolve()).encode("utf-8")
        return hashlib.sha1(path_bytes).hexdigest()[:16]

    @staticmethod
    def _chunk_id(
        document_id: str,
        index: int,
        text: str,
    ) -> str:
        digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]
        return f"{document_id}-chunk-{index:04d}-{digest}"


# ===========================================================================
# TEXT CHUNKING
# ===========================================================================
# This retains the original Mini-RAG text loading and section detection logic.


def load_text_corpus(corpus_dir: Path) -> list[dict[str, Any]]:
    """Read every .txt file in the corpus directory."""

    corpus = []
    for file_path in corpus_dir.glob("*.txt"):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                text = f.read()
                title = next(
                    (line for line in text.splitlines() if line.strip()),
                    "",
                )
                corpus.append({
                    "source": file_path.name,
                    "title": title,
                    "text": text,
                })
        except Exception as e:
            print(f"Error reading file {file_path}: {e}")

    return corpus


def find_section_headers(
    text: str,
    max_header_length: int = 60,
) -> dict[str, str]:
    """Return a mapping of each detected header to its section text."""

    terminal_punctuation = ".!?;:,"
    sections = {}
    current_header = None
    current_lines = []

    for line in text.splitlines():
        stripped = line.strip()
        is_header = (
            stripped
            and len(stripped) <= max_header_length
            and stripped[-1] not in terminal_punctuation
        )

        if is_header:
            if current_header is not None:
                sections[current_header] = "\n".join(current_lines).strip()

            current_header = stripped
            current_lines = []

        elif current_header is not None:
            current_lines.append(line)

    if current_header is not None:
        sections[current_header] = "\n".join(current_lines).strip()

    return sections


def chunk_text_document(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Original Mini-RAG text chunking logic."""

    chunks = []
    sections = find_section_headers(doc["text"])

    for section, section_text in sections.items():
        if not section_text.strip():
            continue

        paragraphs = [
            paragraph.strip()
            for paragraph in re.split(r"\n\s*\n", section_text.strip())
            if paragraph.strip()
        ]

        current_paragraphs = []

        for paragraph in paragraphs:
            candidate = "\n\n".join(current_paragraphs + [paragraph])

            if current_paragraphs and len(candidate) > TARGET_CHUNK_SIZE:
                chunks.append({
                    "source": doc["source"],
                    "title": doc["title"],
                    "section": section,
                    "text": "\n\n".join(current_paragraphs),
                })
                current_paragraphs = [paragraph]
            else:
                current_paragraphs.append(paragraph)

        if current_paragraphs:
            chunks.append({
                "source": doc["source"],
                "title": doc["title"],
                "section": section,
                "text": "\n\n".join(current_paragraphs),
            })

    return chunks


# ===========================================================================
# CORPUS ADAPTER
# ===========================================================================


def load_markdown_chunks(
    corpus_dir: Path,
    max_chunk_chars: int = TARGET_CHUNK_SIZE,
) -> list[DocumentChunk]:
    """Load and chunk every Markdown file using the supplied Markdown logic."""

    markdown_files = sorted(corpus_dir.rglob("*.md"))
    parser = MarkdownParser()
    chunker = MarkdownChunker(
        config=ChunkingConfig(max_chunk_chars=max_chunk_chars)
    )

    all_chunks: list[DocumentChunk] = []

    for path in markdown_files:
        try:
            chunks = asyncio.run(
                process_markdown_file(path, parser, chunker)
            )
            all_chunks.extend(chunks)
            print(f"  {path.name}: {len(chunks)} chunks")
        except (ValueError, ValidationError, FileNotFoundError):
            logger.exception("Skipping invalid Markdown document: %s", path)

    return all_chunks


async def process_markdown_file(
    path: Path,
    parser: MarkdownParser,
    chunker: MarkdownChunker,
) -> list[DocumentChunk]:
    loader = MarkdownLoader(path)
    raw_markdown = await loader.load()
    document = parser.parse(raw_markdown=raw_markdown, path=path)
    sections = parser.parse_sections(document)
    chunks = chunker.chunk(document=document, sections=sections)

    logger.info("Processed %s -> %d chunks", path.name, len(chunks))
    return chunks


def document_chunk_to_payload(chunk: DocumentChunk) -> dict[str, Any]:
    """
    Convert a validated Markdown chunk into the common RAG payload shape.

    The original Markdown metadata remains nested under `metadata`; the few
    top-level fields make retrieval/citation code compatible with the text
    corpus representation.
    """

    metadata = chunk.metadata.model_dump(mode="json")
    return {
        "chunk_id": chunk.chunk_id,
        "source": metadata["source"] or metadata["file_name"],
        "title": metadata["section"],
        "section": metadata["section"],
        "text": chunk.text,
        "document_type": metadata["document_type"],
        "metadata": metadata,
    }


def load_corpus(corpus_dir: Path) -> list[dict[str, Any]]:
    """
    Load and chunk both supported source types.

    .txt uses the original Mini-RAG loader and chunking logic.
    .md uses the supplied Markdown parser/chunker logic.
    """

    corpus: list[dict[str, Any]] = []

    # Preserve the original .txt pipeline: load the document, then apply
    # the original section-aware paragraph-preserving chunker.
    text_docs = load_text_corpus(corpus_dir)
    for doc in text_docs:
        corpus.extend(chunk_text_document(doc))

    # Markdown follows the supplied Markdown loader/parser/chunker path.
    markdown_chunks = load_markdown_chunks(corpus_dir)
    corpus.extend(document_chunk_to_payload(chunk) for chunk in markdown_chunks)

    return corpus


# ===========================================================================
# EMBEDDINGS / QDRANT
# ===========================================================================


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Batch-embed texts using OpenAI's embedding model."""

    response = openai.embeddings.create(
        model=EMBEDDING_MODEL,
        input=texts,
    )

    return [item.embedding for item in response.data]


def setup_collection() -> None:
    """Create or recreate the lightweight RAG Qdrant collection."""

    if qdrant.collection_exists(COLLECTION_NAME):
        qdrant.delete_collection(COLLECTION_NAME)

    qdrant.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(
            size=EMBEDDING_DIM,
            distance=Distance.COSINE,
        ),
    )


def ingest_chunks(chunks: list[dict[str, Any]]) -> None:
    """Embed every chunk and upsert it into Qdrant."""

    texts = [chunk["text"] for chunk in chunks]
    vectors = embed_texts(texts)

    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload=chunk,
        )
        for chunk, vector in zip(chunks, vectors)
    ]

    qdrant.upsert(
        collection_name=COLLECTION_NAME,
        points=points,
    )


# ===========================================================================
# RETRIEVAL / GENERATION
# ===========================================================================


def retrieve(query: str, k: int = 3) -> list[dict[str, Any]]:
    """Retrieve top-k chunks for a query."""

    query_vector = embed_texts([query])[0]

    results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=k,
        with_payload=True,
    ).points

    chunks = []
    for result in results:
        chunk = dict(result.payload)
        chunk["score"] = result.score
        chunks.append(chunk)

    return chunks


SYSTEM_PROMPT = """You are a helpful assistant answering questions about a small
collection of documents. You will be given the user's question and several
relevant excerpts. Use ONLY the provided excerpts to answer. If the excerpts
don't contain the answer, say so plainly. Cite the source and section in your
answer."""


def answer(question: str, k: int = 3) -> dict[str, Any]:
    """End-to-end retrieval + generation with citations and latency."""

    start = time.perf_counter()

    chunks = retrieve(question, k=k)

    context_parts = []

    for chunk in chunks:
        context_parts.append(
            f"[Source: {chunk.get('title', '')} — "
            f"{chunk.get('section', '')} — "
            f"{chunk.get('source', '')}]\n"
            f"{chunk['text']}"
        )

    context = "\n\n".join(context_parts)

    user_message = f"""Question:
{question}

Excerpts:
{context}
"""

    response = openai.chat.completions.create(
        model=CHAT_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
    )

    answer_text = response.choices[0].message.content

    citations = [
        {
            "source": chunk.get("source", ""),
            "title": chunk.get("title", ""),
            "section": chunk.get("section", ""),
            "score": chunk["score"],
        }
        for chunk in chunks
    ]

    latency_ms = (time.perf_counter() - start) * 1000

    return {
        "question": question,
        "answer": answer_text,
        "citations": citations,
        "latency_ms": latency_ms,
    }


# ===========================================================================
# VALIDATION HARNESS
# ===========================================================================
# Retained from the original Mini-RAG so evaluation can be added later.


def validate_against(jsonl_path: Path) -> None:
    questions = [
        json.loads(line)
        for line in jsonl_path.read_text().splitlines()
        if line.strip()
    ]
    print(f"\n  Validating {len(questions)} questions from {jsonl_path.name}…\n")

    hits = 0
    for q in questions:
        result = answer(q["question"], k=3)
        cited_sources = {cit["source"] for cit in result["citations"]}
        source_hit = q["expected_source"] in cited_sources

        ans_lower = result["answer"].lower()
        facts_hit = sum(
            1
            for fact in q.get("expected_facts", [])
            if fact.lower() in ans_lower
        )
        facts_total = len(q.get("expected_facts", []))

        verdict = "✓" if source_hit else "✗"
        print(f"  {verdict} {q['id']}")
        print(f"      Q: {q['question']}")
        print(f"      Cited: {', '.join(cited_sources)}")
        print(f"      Expected: {q['expected_source']}")
        print(f"      Facts matched: {facts_hit}/{facts_total}")
        print(f"      Latency: {result.get('latency_ms', '?')}ms")
        print()
        if source_hit:
            hits += 1

    print(f"  Source-match: {hits}/{len(questions)}")


# ===========================================================================
# CLI
# ===========================================================================


def cmd_ingest() -> None:
    print("→ Loading corpus (.txt + .md)…")

    # Report both supported corpus types explicitly.  .txt preserves the
    # original non-recursive discovery; Markdown supports nested folders.
    text_files = sorted(CORPUS_DIR.glob("*.txt"))
    markdown_files = sorted(CORPUS_DIR.rglob("*.md"))

    print(f"  {len(text_files)} text files found")
    print(f"  {len(markdown_files)} Markdown files found")

    print("→ Chunking…")
    chunks = load_corpus(CORPUS_DIR)

    print(f"→ Total chunks: {len(chunks)}")
    print("→ Setting up Qdrant collection…")
    setup_collection()

    print("→ Ingesting…")
    ingest_chunks(chunks)
    print("\n✓ Done. Try: python lightweight_rag_text_markdown.py ask")


def cmd_ask() -> None:
    print("Lightweight RAG over the text + Markdown corpus.")
    print("Type your question. Empty line or Ctrl-C to exit.\n")

    while True:
        try:
            q = input("? ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return

        if not q:
            return

        result = answer(q, k=3)
        print(f"\n{result['answer']}\n")
        print("  Sources:")
        for c in result["citations"]:
            print(
                f"    - {c['title']} — {c['section']} "
                f"({c['source']})"
            )
        print(f"  Latency: {result.get('latency_ms', '?')}ms\n")


def cmd_validate() -> None:
    validate_against(DATA_DIR / "predefined_questions.jsonl")

    learner_path = DATA_DIR / "learner_questions.jsonl"
    if learner_path.exists():
        first = json.loads(learner_path.read_text().splitlines()[0])
        if not first["question"].startswith("Replace this"):
            validate_against(learner_path)


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)

    cmd = sys.argv[1]

    if cmd == "ingest":
        cmd_ingest()
    elif cmd == "ask":
        cmd_ask()
    elif cmd == "validate":
        cmd_validate()
    else:
        print(f"Unknown command: {cmd}\n")
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
