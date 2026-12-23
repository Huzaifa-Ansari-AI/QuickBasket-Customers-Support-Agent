# Spec: P2-M04 — Help Center Knowledge Base (Pinecone RAG)

- Milestone: `P2-M04` (`04-knowledge-base`)
- Branch: `feature/04-knowledge-base`
- Dependencies: `P2-M00`
- Status: DONE (offline unit & CLI tests passing; live Pinecone rebuild pending API key)

## 1. Rules (`K1`–`K8`, `ADR-01`, `ADR-05`)
- **K1:** Load 20 `.md` pages from `data/help/` (`file`, `title` from `# ` heading).
- **K2:** Split at `## ` headings, then `max_chars=800` with small overlap; metadata: `file`, `title`, `heading`, `source="Title › Heading"`, `chunk_index`, `content_hash`.
- **K3:** Embed with injected `embeddings` (`gemini-embedding-001`, `output_dimensionality=768`, no `task_type`); verify returned vector length matches index dimension.
- **K4:** Store/query in Pinecone Serverless index `quickbasket-help` using env-specific `PINECONE_NAMESPACE`. No PII or customer data in Pinecone.
- **K5:** Idempotent `build_index(...)` + `uv run python -m copilot.cli rebuild-index` using deterministic chunk IDs (`sha256` of `file::heading::chunk_index`), upsert new/changed chunks, remove stale chunks; rebuilding twice gives identical counts.
- **K6–K7:** `HelpSearch.search(query)` returns `{"found": bool, "results": [{"text", "source", "file", "score"}], "error": None}` (max 3, best first). Below `min_score` (`0.6` initial, tuned with E1) → `found=False, results=[]`.
- **K8:** On Pinecone/embedding errors, return `found=False, results=[], error="<safe message>"` without crashing.

## 2. Public Contracts (`copilot/knowledge.py`)
- `load_help_pages(folder="data/help")`
- `split_pages(pages, max_chars=800)`
- `build_index(index, embeddings, namespace="help-dev", folder="data/help")` → `{"pages": int, "chunks": int}`
- `HelpSearch(index, embeddings, namespace="help-dev", min_score=0.6)` with `.search(query)`

## 3. Acceptance Criteria
- >= 8 offline unit tests in `tests/test_knowledge.py` using `fake_embeddings()` and `FakeVectorIndex` (including `K1`–`K8`, 800-char boundary, dimension mismatch error, idempotent rebuild).
- `uv run python -m copilot.cli rebuild-index` registered and tested offline.
