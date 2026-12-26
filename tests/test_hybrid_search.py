"""Offline unit tests for P2-B04: Pinecone hybrid (dense + sparse/keyword) search."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from copilot.knowledge import (
    HelpSearch,
    build_index,
    encode_sparse_vector,
    keyword_overlap_score,
)
from evals.run_phase2 import _load_jsonl, compare_dense_vs_hybrid
from tests.fakes import FakeVectorIndex, fake_embeddings


class _ScriptedEmbeddings:
    def embed_query(self, _text: str) -> list[float]:
        return [1.0, 0.0]


class _ScriptedIndex:
    """Returns fixed dense candidates with optional sparse_vector capture."""

    def __init__(self, matches: list[dict[str, Any]]) -> None:
        self._matches = matches
        self.last_query_kwargs: dict[str, Any] = {}

    def query(self, **kwargs: Any) -> dict[str, Any]:
        self.last_query_kwargs = dict(kwargs)
        top_k = int(kwargs.get("top_k", 3))
        return {"matches": self._matches[:top_k]}


def test_B04_encode_sparse_vector_deterministic_and_sorted() -> None:
    vec1 = encode_sparse_vector("Delivery fee for Karachi orders")
    vec2 = encode_sparse_vector("Delivery fee for Karachi orders")
    assert vec1 == vec2
    assert vec1["indices"] == sorted(set(vec1["indices"]))
    assert len(vec1["indices"]) == len(vec1["values"])
    assert all(v > 0 for v in vec1["values"])
    assert encode_sparse_vector("   ") == {"indices": [], "values": []}


def test_B04_keyword_overlap_score_rewards_exact_terms_and_headers() -> None:
    high = keyword_overlap_score(
        "QB-FREE2500 delivery fee",
        "Orders above Rs 2,500 qualify for free delivery using QB-FREE2500.",
        source="Delivery › Fees",
    )
    low = keyword_overlap_score(
        "QB-FREE2500 delivery fee",
        "Fresh tomatoes are sourced locally every morning.",
        source="Fresh Produce",
    )
    assert high > low
    assert 0.0 <= high <= 1.0
    assert low == 0.0


def test_B04_hybrid_search_promotes_exact_keyword_match() -> None:
    matches = [
        {
            "id": "c1",
            "score": 0.72,
            "metadata": {
                "text": "General shopping tips and app navigation.",
                "source": "General › Tips",
                "file": "01-about-quickbasket.md",
            },
        },
        {
            "id": "c2",
            "score": 0.68,
            "metadata": {
                "text": "Use promo code QB-SAVE20 for Rs 200 off orders above Rs 2,500.",
                "source": "Promotions › Promo Code QB-SAVE20",
                "file": "10-discounts.md",
            },
        },
    ]
    index = _ScriptedIndex(matches)
    dense = HelpSearch(index=index, embeddings=_ScriptedEmbeddings(), min_score=0.6, hybrid=False)
    hybrid = HelpSearch(index=index, embeddings=_ScriptedEmbeddings(), min_score=0.6, hybrid=True, alpha=0.65)

    dense_top = dense.search("QB-SAVE20 promo code")["results"][0]["file"]
    hybrid_top = hybrid.search("QB-SAVE20 promo code")["results"][0]["file"]
    assert dense_top == "01-about-quickbasket.md"
    assert hybrid_top == "10-discounts.md"


def test_B04_hybrid_search_honors_min_score_cutoff() -> None:
    matches = [
        {
            "id": "noise",
            "score": 0.15,
            "metadata": {
                "text": "Unrelated text with zero matching tokens.",
                "source": "Other",
                "file": "99-other.md",
            },
        },
        {
            "id": "weak_kw",
            "score": 0.25,
            "metadata": {
                "text": "Delivery fee information.",
                "source": "Delivery",
                "file": "02-delivery.md",
            },
        },
    ]
    hybrid = HelpSearch(
        index=_ScriptedIndex(matches),
        embeddings=_ScriptedEmbeddings(),
        min_score=0.6,
        hybrid=True,
        alpha=0.7,
    )
    res = hybrid.search("delivery fee")
    assert res["found"] is False
    assert res["results"] == []


def test_B04_hybrid_search_passes_sparse_vector_when_enabled() -> None:
    index = _ScriptedIndex(
        [
            {
                "id": "c1",
                "score": 0.9,
                "metadata": {"text": "Refund window is 7 days.", "source": "Refunds", "file": "05-refunds.md"},
            }
        ]
    )
    hybrid = HelpSearch(
        index=index,
        embeddings=_ScriptedEmbeddings(),
        min_score=0.5,
        hybrid=True,
        use_sparse_vector=True,
    )
    res = hybrid.search("refund window")
    assert res["found"] is True
    assert "sparse_vector" in index.last_query_kwargs
    assert len(index.last_query_kwargs["sparse_vector"]["indices"]) >= 1


def test_B04_hybrid_search_validates_alpha_and_handles_errors() -> None:
    with pytest.raises(ValueError, match="alpha"):
        HelpSearch(index=_ScriptedIndex([]), embeddings=_ScriptedEmbeddings(), hybrid=True, alpha=1.5)

    class BoomIndex:
        def query(self, **kwargs: Any) -> dict[str, Any]:
            raise RuntimeError("Pinecone timeout")

    hybrid = HelpSearch(index=BoomIndex(), embeddings=_ScriptedEmbeddings(), hybrid=True)
    res = hybrid.search("delivery")
    assert res["found"] is False
    assert res["results"] == []
    assert "unavailable" in (res["error"] or "").lower()


def test_B04_compare_dense_vs_hybrid_on_real_help_cases() -> None:
    index = FakeVectorIndex(dimension=64)
    emb = fake_embeddings(size=64)
    build_index(index=index, embeddings=emb, namespace="test-hybrid", folder=Path("data/help"))

    dense = HelpSearch(index=index, embeddings=emb, namespace="test-hybrid", min_score=0.0, hybrid=False)
    hybrid = HelpSearch(index=index, embeddings=emb, namespace="test-hybrid", min_score=0.0, hybrid=True, alpha=0.5)
    cases = _load_jsonl(Path("evals/help_cases.jsonl"))

    report = compare_dense_vs_hybrid(dense, hybrid, cases)
    assert report["total"] == len(cases)
    assert 0 <= report["dense_hits"] <= report["total"]
    assert 0 <= report["hybrid_hits"] <= report["total"]
    assert report["delta"] == report["hybrid_hits"] - report["dense_hits"]
    assert report["hybrid_better"] == (report["hybrid_hits"] > report["dense_hits"])
