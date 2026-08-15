# High-Level Design

## Components
- **Frontend** — Streamlit, single container
- **Backend** — FastAPI, container, horizontally scalable (replicas)
- **Load Balancer** — Nginx/Traefik in front of backend replicas
- **Postgres** — users, conversations, messages
- **Redis** — per-conversation lock ("one message at a time"), stop-generation flag
- **LLM** — pluggable provider: Ollama (local, default) / Anthropic / OpenAI via LangChain

See `diagrams/hld.drawio`.

## Data flow (one message)
1. User sends message → Frontend → Load Balancer → any Backend replica
2. Backend checks Redis lock → saves user message to Postgres → calls LLM (streaming)
3. Tokens streamed back to Frontend via SSE as they arrive
4. On completion: assistant message saved to Postgres, Redis lock released

## Key decisions
| Decision | Choice | Why |
|---|---|---|
| Queue/lock | Redis (not RabbitMQ) | Simple lock + rate-limit store; full broker is overkill for request/response chat |
| DB | PostgreSQL | Relational fit for users/conversations/messages |
| Streaming transport | SSE (not WebSockets) | One-directional token stream, simpler on both ends |
| LLM integration | LangChain, thin usage | Swappable provider via one interface, not heavy agent chains |
| Auth | JWT | Stateless, works cleanly across horizontally-scaled backend replicas |
| "One message at a time" | Frontend disables input + Redis lock as backend backstop | Client-side alone isn't trustworthy (multiple tabs, race conditions) |

## Features in scope
- Multiple chat sessions per user (create/switch/rename/delete)
- Stop generation mid-stream
- Regenerate last response
- Auto-generated chat titles
- Custom system prompt per conversation (persona)

## Explicitly out of scope (for now)
- RAG / external knowledge
- Input/output guardrails & moderation
- Message branching, object storage for attachments, embeddings-based search, soft-delete/retention
