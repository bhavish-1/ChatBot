from app.config import settings

# Pluggable LLM backend — design/04_lld_streaming_llm.md. One factory function, same LangChain
# chat-model interface (.astream / .ainvoke) regardless of which provider LLM_PROVIDER selects.


def get_chat_model():
    provider = settings.llm_provider

    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=settings.llm_model, base_url=settings.ollama_url)

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=settings.llm_model, api_key=settings.anthropic_api_key)

    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=settings.llm_model, api_key=settings.openai_api_key)

    raise ValueError(f"Unknown LLM_PROVIDER: {provider}")


def extract_token_count(chunk) -> int | None:
    # Usage metadata lands on the final streamed chunk; shape differs slightly per provider.
    usage = getattr(chunk, "usage_metadata", None)
    if usage:
        return usage.get("output_tokens")
    meta = getattr(chunk, "response_metadata", None) or {}
    return meta.get("eval_count")
