# Implementing clone of chatgpt

Design docs and diagrams: [`design/00_index.md`](design/00_index.md)

## Run it

1. Make sure Ollama is running locally with a model pulled (`ollama pull gemma3:4b`).
2. Copy the env template and fill in `SECRET_KEY`:
   ```
   cp backend/.env.example backend/.env
   ```
3. Start everything:
   ```
   docker compose up --build
   ```
4. Open the app: http://localhost:8501
   Backend API docs (Swagger): http://localhost:8000/docs

## Switching LLM provider

Edit `backend/.env`:
```
LLM_PROVIDER=anthropic
LLM_MODEL=claude-...
ANTHROPIC_API_KEY=sk-...
```
No code changes needed — see `design/04_lld_streaming_llm.md`.
