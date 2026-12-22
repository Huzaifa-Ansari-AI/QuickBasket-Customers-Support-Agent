# Plan: P2-M04 — Help Center Knowledge Base (Pinecone RAG)

- Spec: [spec.md](./spec.md) | Branch: `feature/04-knowledge-base`

## Approach
1. Write `tests/test_knowledge.py` (>= 8 tests) covering `K1`–`K8`, 800-char chunk limits, deterministic chunk IDs, stale-chunk cleanup, dim validation, `min_score` cutoff, and error handling.
2. Implement `copilot/knowledge.py` using `langchain-text-splitters` and `langchain-pinecone` (`PineconeVectorStore`) — zero `langchain-community`.
3. Add `rebuild-index` subcommand to `copilot/cli.py`.
4. Verify offline tests + optional live Pinecone rebuild when keys are configured.

## Files
- `tests/test_knowledge.py`, `copilot/knowledge.py`, `copilot/cli.py`
