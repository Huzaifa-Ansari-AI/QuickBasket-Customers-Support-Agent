"""Offline unit tests for P2-M04 Help Center Knowledge Base (K1-K8)."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from copilot.cli import main as cli_main
from copilot.knowledge import (
    HelpSearch,
    build_index,
    chunk_id,
    load_help_pages,
    split_pages,
)
from tests.fakes import FakeVectorIndex, fake_embeddings


def test_K1_loads_all_20_help_pages() -> None:
    pages = load_help_pages("data/help")
    assert len(pages) == 20
    files = [p["file"] for p in pages]
    assert "07-refund-policy.md" in files
    assert "20-customer-reviews.md" in files
    for page in pages:
        assert page["file"].endswith(".md")
        assert page["title"]
        assert not page["title"].startswith("#")
        assert page["text"].strip()


def test_K2_splits_by_heading_with_metadata_and_800_char_limit() -> None:
    pages = load_help_pages("data/help")
    chunks = split_pages(pages, max_chars=800)
    assert len(chunks) >= 20

    required_keys = {"id", "text", "file", "title", "heading", "source", "chunk_index", "content_hash"}
    for chunk in chunks:
        assert required_keys.issubset(chunk.keys())
        assert len(chunk["text"]) <= 800
        assert "›" in chunk["source"]
        assert chunk["source"] == f"{chunk['title']} › {chunk['heading']}"
        assert chunk["id"] == chunk_id(chunk["file"], chunk["heading"], chunk["chunk_index"])
        assert len(chunk["content_hash"]) == 64


def test_K2_long_section_splits_with_overlap() -> None:
    long_body = " ".join(f"sentence-{i} delivery policy details" for i in range(60))
    pages = [
        {
            "file": "99-long.md",
            "title": "Long Page",
            "text": f"# Long Page\n\n## Big Section\n{long_body}\n",
        }
    ]
    chunks = split_pages(pages, max_chars=800)
    assert len(chunks) >= 2
    for idx, ch in enumerate(chunks):
        assert len(ch["text"]) <= 800
        assert ch["chunk_index"] == idx
        assert ch["heading"] == "Big Section"
        assert ch["source"] == "Long Page › Big Section"
    # Verify deterministic overlap between consecutive chunks
    tail_words = set(chunks[0]["text"].split()[-10:])
    head_words = set(chunks[1]["text"].split()[:15])
    assert tail_words & head_words


def test_K3_dimension_mismatch_raises_clear_error() -> None:
    index = FakeVectorIndex(dimension=768)
    wrong_emb = fake_embeddings(size=64)
    with pytest.raises(ValueError, match="dimension"):
        build_index(index, wrong_emb, namespace="help-dev", folder="data/help")


def test_K4_namespace_isolation_no_cross_leak() -> None:
    emb = fake_embeddings(size=64)
    index = FakeVectorIndex(dimension=64)
    build_index(index, emb, namespace="help-dev", folder="data/help")

    prod_search = HelpSearch(index, emb, namespace="help-prod", min_score=0.0)
    result = prod_search.search("refund policy")
    assert result == {"found": False, "results": [], "error": None}

    dev_search = HelpSearch(index, emb, namespace="help-dev", min_score=-1.0)
    dev_result = dev_search.search("refund policy")
    assert dev_result["found"] is True
    assert 1 <= len(dev_result["results"]) <= 3


def test_K5_rebuild_idempotent_and_removes_stale_chunks(tmp_path: Path) -> None:
    emb = fake_embeddings(size=64)
    index = FakeVectorIndex(dimension=64)

    page_a = tmp_path / "01-alpha.md"
    page_b = tmp_path / "02-beta.md"
    page_a.write_text("# Alpha\n\n## One\nAlpha details here.\n", encoding="utf-8")
    page_b.write_text("# Beta\n\n## Two\nBeta details here.\n", encoding="utf-8")

    first = build_index(index, emb, namespace="help-test", folder=tmp_path)
    first_ids = index.list_ids(namespace="help-test")
    second = build_index(index, emb, namespace="help-test", folder=tmp_path)
    second_ids = index.list_ids(namespace="help-test")

    assert first == second == {"pages": 2, "chunks": 2}
    assert first_ids == second_ids

    # Remove page_b and rebuild: stale chunk must be deleted
    page_b.unlink()
    third = build_index(index, emb, namespace="help-test", folder=tmp_path)
    third_ids = index.list_ids(namespace="help-test")
    assert third == {"pages": 1, "chunks": 1}
    assert len(third_ids) == 1
    assert set(third_ids).issubset(set(first_ids))


def test_K6_search_returns_at_most_3_best_first() -> None:
    emb = fake_embeddings(size=64)
    index = FakeVectorIndex(dimension=64)
    build_index(index, emb, namespace="help-dev", folder="data/help")

    search = HelpSearch(index, emb, namespace="help-dev", min_score=-1.0)
    res = search.search("Who can get a refund")
    assert res["error"] is None
    assert res["found"] is True
    results = res["results"]
    assert 1 <= len(results) <= 3
    scores = [item["score"] for item in results]
    assert scores == sorted(scores, reverse=True)
    for item in results:
        assert set(item.keys()) == {"text", "source", "file", "score"}
        assert isinstance(item["score"], float)


def test_K7_low_score_is_not_found() -> None:
    emb = fake_embeddings(size=64)
    index = FakeVectorIndex(dimension=64)
    build_index(index, emb, namespace="help-dev", folder="data/help")

    strict_search = HelpSearch(index, emb, namespace="help-dev", min_score=1.1)
    assert strict_search.search("something unrelated") == {
        "found": False,
        "results": [],
        "error": None,
    }
    assert strict_search.search("   ") == {
        "found": False,
        "results": [],
        "error": None,
    }


def test_K8_search_error_returns_safe_message() -> None:
    emb = fake_embeddings(size=64)

    class BrokenIndex:
        def query(self, **_kwargs: Any) -> dict[str, Any]:
            raise RuntimeError("pcsk_secret_token_should_not_leak connection reset")

    search = HelpSearch(BrokenIndex(), emb, namespace="help-dev", min_score=0.6)
    res = search.search("delivery times")
    assert res["found"] is False
    assert res["results"] == []
    assert res["error"] is not None
    assert "pcsk_secret_token_should_not_leak" not in res["error"]


def test_K5_cli_rebuild_index_command(capsys: pytest.CaptureFixture[str]) -> None:
    fake_idx = FakeVectorIndex(dimension=64)
    fake_emb = fake_embeddings(size=64)
    with (
        patch("copilot.cli.get_pinecone_index", return_value=fake_idx),
        patch("copilot.cli.get_embeddings", return_value=fake_emb),
        patch("copilot.cli.get_pinecone_namespace", return_value="help-test"),
    ):
        exit_code = cli_main(["rebuild-index"])
    assert exit_code == 0
    out = capsys.readouterr().out
    assert "20" in out
    assert "help-test" in out
