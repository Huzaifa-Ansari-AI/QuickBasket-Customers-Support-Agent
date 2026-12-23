# Plan: P2-B03 — Vercel Online Deployment
- Spec: [spec.md](./spec.md) | Files: `vercel.json`, `.vercelignore`, `api/main.py`, `specs/phase-2/bonuses/03-vercel-deployment/deployment-notes.md`
1. Verify Preview/Production env var isolation (`PINECONE_NAMESPACE`, Neon branches).
2. Deploy Preview, verify `/`, `/customer/`, `/api/health`, `/api/login`, `/api/chat`, cross-request persistence & PostgresSaver resume.
3. Promote to Production and verify live URLs + runtime logs.
