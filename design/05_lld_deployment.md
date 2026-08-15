# LLD — Deployment (Docker)

```
chatbot/
├── frontend/   (Streamlit)   Dockerfile, requirements.txt, app.py, api_client.py
├── backend/    (FastAPI)     Dockerfile, requirements.txt, main.py, llm_provider.py,
│                              models.py, auth.py, routes/
├── docker-compose.yml
└── .env
```

## docker-compose (shape)
```yaml
services:
  frontend:
    build: ./frontend
    ports: ["8501:8501"]
    environment: [BACKEND_URL=http://backend:8000]
    depends_on: [backend]

  backend:
    build: ./backend
    deploy: { replicas: 3 }       # behind a load balancer, see 07
    environment:
      - DATABASE_URL=postgresql://user:pass@postgres:5432/chatbot
      - REDIS_URL=redis://redis:6379
      - LLM_PROVIDER=ollama
      - LLM_MODEL=gemma3:4b
      - OLLAMA_URL=http://host.docker.internal:11434
    depends_on: [postgres, redis]

  postgres:
    image: postgres:16
    volumes: ["pgdata:/var/lib/postgresql/data"]

  redis:
    image: redis:7

volumes: { pgdata: {} }
```

## Key decisions
- **Ollama runs on the host**, not in a container — avoids duplicating multi-GB model weights in Docker; backend reaches it via `host.docker.internal`. Disappears entirely if provider switched to Anthropic/OpenAI.
- **4 containers** (frontend, backend, postgres, redis) — Ollama is a host process, not counted as a service.
- **Secrets** in `.env` (gitignored), referenced via `env_file:` — compose file itself stays committable.
- **Migrations:** `create_all()` on backend startup (see 02_lld_schema.md) — no Alembic yet.
