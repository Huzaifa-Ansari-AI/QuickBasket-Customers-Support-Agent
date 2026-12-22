# Plan: P2-B04 — Pinecone Hybrid Search
- Spec: [spec.md](./spec.md) | Files: `copilot/knowledge.py`, `evals/run_phase2.py`, `tests/test_hybrid_search.py`
1. Write unit tests verifying hybrid scoring merges dense + keyword signals while honoring `min_score`.
2. Implement hybrid search mode and compare E1 results against dense-only baseline.
