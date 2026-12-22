# Tasks: P2-M04 — Help Center Knowledge Base (Pinecone RAG)

- Plan: [plan.md](./plan.md) | Status: TODO

| Task ID | Title | Rules | Dependencies | Files | Tests | Status |
|---|---|---|---|---|---|---|
| P2-M04-T01 | Write >= 8 knowledge base unit tests (Red Phase) | K1–K8 | P2-M00 | `tests/test_knowledge.py` | `test_K1*`..`test_K8*` | `TODO` |
| P2-M04-T02 | Implement `load_help_pages`, `split_pages`, `build_index`, `HelpSearch` | K1–K8, ADR-01 | P2-M04-T01 | `copilot/knowledge.py` | All `test_knowledge.py` | `TODO` |
| P2-M04-T03 | Add `rebuild-index` CLI command and verify idempotency | K5 | P2-M04-T02 | `copilot/cli.py` | `test_K5_rebuild_idempotent` | `TODO` |
