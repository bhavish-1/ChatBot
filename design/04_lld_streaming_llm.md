# LLD — Streaming + LLM Provider Abstraction

See `diagrams/sequence_chat_flow.drawio`.

## Provider factory (LangChain)
```python
def get_chat_model():
    provider = os.getenv("LLM_PROVIDER", "ollama")   # or "anthropic" / "openai"
    model = os.getenv("LLM_MODEL", "gemma3:4b")
    if provider == "ollama":
        return ChatOllama(model=model, streaming=True)
    elif provider == "anthropic":
        return ChatAnthropic(model=model, api_key=os.getenv("ANTHROPIC_API_KEY"), streaming=True)
    elif provider == "openai":
        return ChatOpenAI(model=model, api_key=os.getenv("OPENAI_API_KEY"), streaming=True)
```
Same LangChain interface regardless of provider — swapping providers is an env var change, not a code change.

## Message assembly per request
```
[SystemMessage(conversation.system_prompt or DEFAULT)]
+ [HumanMessage/AIMessage for each active message in history, ordered by created_at]
+ [HumanMessage(new user content)]
```

## Streaming loop (inside SSE endpoint)
```python
async def stream_response(conversation_id, messages):
    full_content = ""
    async for chunk in chat_model.astream(messages):
        if await redis.get(f"stop:{conversation_id}"):
            break
        full_content += chunk.content
        yield sse_event("token", {"text": chunk.content})
    save_message(conversation_id, "assistant", full_content)
    await redis.delete(f"chat_lock:{conversation_id}")
    yield sse_event("done", {...})
```
Lock held for full duration; released in `finally` regardless of outcome.

## Title generation (fires once, after first assistant reply saved)
```python
title = chat_model.ainvoke([
    SystemMessage("Summarize this in 4 words or fewer, no punctuation."),
    HumanMessage(first_user_message)
]).content
```

## Notes
- Token count: last streamed chunk carries usage metadata for all three providers (Ollama's `eval_count`, OpenAI/Anthropic usage field) — grabbed at the same point in code regardless of provider.
- Stop-check granularity is per-token, not instant — same behavior as ChatGPT's stop button.
