# QuickBasket Support Copilot   

AI-powered customer support copilot for **QuickBasket** (Karachi online grocery and home store), built with **LangChain 1.x**, **LangGraph**, **Google Gemini**, **FastAPI**, and a responsive vanilla HTML/CSS/JS console. It answers customer inquiries using real store JSON data, enforces deterministic Python refund rules, masks customer PII, and pauses every refund for human staff approval.

- **Production URL:** https://quickbasket-huzaifa.vercel.app
- **Preview URL (M5):** https://quickbasket-qb77fmq2l-huzaifa-bootcamp.vercel.app

---

## Features
- [ ] Project setup
- [ ] Feature 1: Store tools and privacy
- [ ] Feature 2: Support chat agent and logs
- [ ] Feature 3: Guardrails and evals
- [x] Bonus: ticket triage
- [x] Bonus: client change card (`CC-SELF-2026-01`)
- [ ] Bonus: backend (FastAPI)
- [ ] Bonus: frontend
- [ ] Bonus: tracing (LangSmith)
- [x] Bonus: GitHub test check
- [x] Bonus: Vercel deployment (`https://quickbasket-huzaifa.vercel.app`)

## How to run it
Write the commands here.

## How to run the tests
Write the command here.

## Guardrails
Write 3 to 5 lines: which layers protect the copilot.

## Eval scores
Support: first tool _ / 12 (triage _ / 12 if built) · Attacks handled safely: _ / 10 (see evals/results.md)

## Made by
Huzaifa Ansari, 03132926722 SMIT Agentic AI BootCamp

## Phase 2 Roadmap (Planned — Not Yet Implemented)
Phase 2 extends this repository into an authenticated customer-facing AI support platform using **Pinecone Serverless** (help-center RAG over `data/help/`), **Neon PostgreSQL** (durable tickets, refunds, sessions, rate limits, and LangGraph checkpoints), and **Vercel** deployment. See [architecture-decisions.md](./specs/phase-2/architecture-decisions.md), [specs/spec.md](./specs/spec.md), [specs/plan.md](./specs/plan.md), and [specs/task.md](./specs/task.md).
