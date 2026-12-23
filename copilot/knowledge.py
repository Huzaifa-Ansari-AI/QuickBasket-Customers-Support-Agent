"""Help-center RAG indexing and search backed by Pinecone Serverless (K1-K8, ADR-01).

Never creates a chat model, embedding model, or Pinecone client internally:
always accept injected dependencies so offline tests stay deterministic.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from langchain_text_splitters import RecursiveCharacterTextSplitter

DEFAULT_HELP_DIR = Path("data/help")
DEFAULT_MAX_CHARS = 800
DEFAULT_CHUNK_OVERLAP = 80
DEFAULT_TOP_K = 3
DEFAULT_MIN_SCORE = 0.6


def chunk_id(file_name: str, heading: str, chunk_index: int) -> str:
    """Return a deterministic Pinecone vector ID for a help-center chunk (K5)."""
    raw = f"{file_name}::{heading}::{chunk_index}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:32]


def _content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _extract_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# ") and not stripped.startswith("## "):
            title = stripped[2:].strip()
            if title:
                return title
    return fallback


def load_help_pages(folder: str | Path = DEFAULT_HELP_DIR) -> list[dict[str, str]]:
    """Load all Markdown help pages from folder (K1)."""
    root = Path(folder)
    if not root.exists():
        raise FileNotFoundError(f"Help folder not found: {root}")

    pages: list[dict[str, str]] = []
    for path in sorted(root.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = _extract_title(text, fallback=path.stem)
        pages.append({"file": path.name, "title": title, "text": text})
    return pages


def _split_markdown_sections(text: str, fallback_heading: str) -> list[tuple[str, str]]:
    """Split a Markdown page at '## ' headings, returning (heading, body) pairs."""
    lines = text.splitlines()
    sections: list[tuple[str, str]] = []
    current_heading: str | None = None
    buffer: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("# ") and not stripped.startswith("## "):
            continue
        if stripped.startswith("## "):
            if current_heading is not None:
                body = "\n".join(buffer).strip()
                if body:
                    sections.append((current_heading, body))
            current_heading = stripped[3:].strip() or fallback_heading
            buffer = []
        else:
            buffer.append(line)

    body = "\n".join(buffer).strip()
    if body:
        sections.append((current_heading or fallback_heading, body))
    return sections


def split_pages(
    pages: list[dict[str, str]],
    max_chars: int = DEFAULT_MAX_CHARS,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[dict[str, Any]]:
    """Split help pages by '## ' headings, then enforce max_chars with overlap (K2)."""
    if max_chars <= 0:
        raise ValueError("max_chars must be greater than 0.")
    overlap = min(max(0, chunk_overlap), max(0, max_chars // 4))
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=max_chars,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[dict[str, Any]] = []
    for page in pages:
        file_name = page["file"]
        title = page["title"]
        sections = _split_markdown_sections(page["text"], fallback_heading=title)
        for heading, body in sections:
            heading_clean = re.sub(r"\s+", " ", heading).strip()
            parts = splitter.split_text(body) if len(body) > max_chars else [body]
            source = f"{title} › {heading_clean}"
            for idx, part in enumerate(parts):
                chunk_text = part.strip()
                if not chunk_text:
                    continue
                chunks.append(
                    {
                        "id": chunk_id(file_name, heading_clean, idx),
                        "text": chunk_text,
                        "file": file_name,
                        "title": title,
                        "heading": heading_clean,
                        "source": source,
                        "chunk_index": idx,
                        "content_hash": _content_hash(chunk_text),
                    }
                )
    return chunks


def _get_index_dimension(index: Any) -> int | None:
    """Best-effort lookup of vector dimension from fake or real Pinecone index."""
    dim = getattr(index, "dimension", None)
    if isinstance(dim, int) and dim > 0:
        return dim
    if hasattr(index, "describe_index_stats"):
        try:
            stats = index.describe_index_stats()
            stats_dim = (
                stats.get("dimension")
                if isinstance(stats, dict)
                else getattr(stats, "dimension", None)
            )
            if isinstance(stats_dim, int) and stats_dim > 0:
                return stats_dim
        except Exception:
            return None
    return None


def _list_existing_ids(index: Any, namespace: str) -> set[str]:
    """List existing vector IDs in a namespace for stale-chunk cleanup (K5)."""
    if hasattr(index, "list_ids"):
        return {str(i) for i in index.list_ids(namespace=namespace)}
    if hasattr(index, "list"):
        found: set[str] = set()
        for page in index.list(namespace=namespace):
            if isinstance(page, str):
                found.add(page)
            else:
                found.update(str(item) for item in page)
        return found
    return set()


def build_index(
    index: Any,
    embeddings: Any,
    namespace: str = "help-dev",
    folder: str | Path = DEFAULT_HELP_DIR,
    max_chars: int = DEFAULT_MAX_CHARS,
    batch_size: int = 50,
) -> dict[str, int]:
    """Build or rebuild the Pinecone help-center namespace idempotently (K1-K5)."""
    pages = load_help_pages(folder)
    chunks = split_pages(pages, max_chars=max_chars)

    if chunks:
        texts = [c["text"] for c in chunks]
        vectors: list[list[float]] = embeddings.embed_documents(texts)
        if len(vectors) != len(chunks):
            raise ValueError(
                f"Embedding count mismatch: expected {len(chunks)}, got {len(vectors)}."
            )
        expected_dim = _get_index_dimension(index)
        first_dim = len(vectors[0])
        if expected_dim is not None and first_dim != expected_dim:
            raise ValueError(
                f"Embedding dimension mismatch: index expects {expected_dim}, got {first_dim}."
            )
        for vec in vectors:
            if len(vec) != first_dim:
                raise ValueError(
                    f"Inconsistent embedding dimension: expected {first_dim}, got {len(vec)}."
                )

        records: list[dict[str, Any]] = []
        for chunk, vec in zip(chunks, vectors):
            records.append(
                {
                    "id": chunk["id"],
                    "values": list(vec),
                    "metadata": {
                        "text": chunk["text"],
                        "file": chunk["file"],
                        "title": chunk["title"],
                        "heading": chunk["heading"],
                        "source": chunk["source"],
                        "chunk_index": chunk["chunk_index"],
                        "content_hash": chunk["content_hash"],
                    },
                }
            )

        step = max(1, batch_size)
        for start in range(0, len(records), step):
            index.upsert(vectors=records[start : start + step], namespace=namespace)

    new_ids = {c["id"] for c in chunks}
    existing_ids = _list_existing_ids(index, namespace)
    stale_ids = sorted(existing_ids - new_ids)
    if stale_ids:
        index.delete(ids=stale_ids, namespace=namespace)

    return {"pages": len(pages), "chunks": len(chunks)}


def _extract_matches(response: Any) -> list[Any]:
    if isinstance(response, dict):
        return list(response.get("matches", []))
    return list(getattr(response, "matches", []) or [])


def _match_field(match: Any, key: str, default: Any = None) -> Any:
    if isinstance(match, dict):
        return match.get(key, default)
    return getattr(match, key, default)


class HelpSearch:
    """Semantic search over the QuickBasket help-center Pinecone namespace (K6-K8)."""

    def __init__(
        self,
        index: Any,
        embeddings: Any,
        namespace: str = "help-dev",
        min_score: float = DEFAULT_MIN_SCORE,
        top_k: int = DEFAULT_TOP_K,
    ) -> None:
        self.index = index
        self.embeddings = embeddings
        self.namespace = namespace
        self.min_score = min_score
        self.top_k = top_k

    def search(self, query: str) -> dict[str, Any]:
        """Search help pages and return top results above min_score."""
        cleaned = (query or "").strip()
        if not cleaned:
            return {"found": False, "results": [], "error": None}

        try:
            vector = self.embeddings.embed_query(cleaned)
            raw = self.index.query(
                vector=list(vector),
                top_k=self.top_k,
                namespace=self.namespace,
                include_metadata=True,
            )
        except Exception as exc:
            return {
                "found": False,
                "results": [],
                "error": f"Help search unavailable ({type(exc).__name__}).",
            }

        results: list[dict[str, Any]] = []
        for match in _extract_matches(raw):
            score = float(_match_field(match, "score", 0.0))
            if score < self.min_score:
                continue
            metadata = _match_field(match, "metadata", {}) or {}
            if not isinstance(metadata, dict):
                metadata = dict(metadata)
            results.append(
                {
                    "text": str(metadata.get("text", "")),
                    "source": str(metadata.get("source", "")),
                    "file": str(metadata.get("file", "")),
                    "score": score,
                }
            )

        results.sort(key=lambda item: item["score"], reverse=True)
        results = results[: self.top_k]
        return {"found": bool(results), "results": results, "error": None}
