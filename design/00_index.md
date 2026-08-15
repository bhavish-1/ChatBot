# Chatbot — Design Docs

Read in order:

1. [HLD](01_hld.md) — components, data flow, key decisions
2. [DB Schema](02_lld_schema.md)
3. [API Design](03_lld_api.md)
4. [Streaming + LLM Provider](04_lld_streaming_llm.md)
5. [Deployment (Docker)](05_lld_deployment.md)
6. [Auth](06_lld_auth.md)
7. [Frontend](07_lld_frontend.md)
8. [Scaling & Failures](08_lld_scaling_failures.md)

Diagrams (open with [diagrams.net](https://app.diagrams.net), File > Open):
- `diagrams/hld.drawio` — system architecture
- `diagrams/er_diagram.drawio` — database entity relationships
- `diagrams/sequence_chat_flow.drawio` — one chat message, end to end

## Scope
**In:** multiple chat sessions, streaming responses, stop generation, regenerate, auto-titles, per-conversation system prompt, JWT auth, horizontal scaling.
**Out (for later):** RAG, guardrails/moderation, message branching, Alembic migrations.
