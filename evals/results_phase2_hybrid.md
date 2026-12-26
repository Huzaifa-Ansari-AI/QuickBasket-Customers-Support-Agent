# Phase 2 E1 Comparison: Dense-Only vs Hybrid Search (`P2-B04`)

- **Mode:** `offline`
- **Alpha (dense weight):** `0.5`
- **Dense-only E1:** `4/20`
- **Hybrid E1:** `7/20`
- **Delta (hybrid - dense):** `+3`
- **Verdict:** Hybrid outperformed dense-only.

> **Honesty Note:** Executed offline with `DeterministicFakeEmbedding(size=64)` and `FakeVectorIndex` over the real `data/help/` pages and `evals/help_cases.jsonl`. Re-run `uv run python -m evals.run_phase2 --compare-hybrid` with live `GOOGLE_API_KEY` + `PINECONE_API_KEY` to measure real Gemini semantic embedding vs hybrid performance.
