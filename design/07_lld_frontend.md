# LLD — Frontend (Streamlit)

```
frontend/
├── app.py            -- entry point, manual login/chat view switch
├── api_client.py      -- wraps backend calls (REST + SSE)
└── requirements.txt
```

## Session state
```python
st.session_state = {
    "token": None, "user_email": None,
    "conversations": [], "active_conversation_id": None,
    "messages": [], "is_streaming": False,
}
```

## Layout
- **Sidebar** — "+ New Chat", conversation list (title, updated_at), rename/delete
- **Main pane** — `st.chat_message()` history, `st.chat_input()` (disabled while streaming), Stop button, Regenerate under last assistant message

## Streaming consumption
```python
prompt = st.chat_input("Message...", disabled=st.session_state["is_streaming"])
if prompt:
    st.session_state["is_streaming"] = True
    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""
        for event in api_client.stream_message(conversation_id, prompt, token):
            if event["type"] == "token":
                full_response += event["text"]
                placeholder.markdown(full_response + "▌")
    st.session_state["is_streaming"] = False
    st.rerun()
```
Streamlit reruns top-to-bottom on interaction — the blocking `for event in ...` loop is what physically prevents a second submission while streaming (frontend half of the lock; Redis lock is the backend backstop for multi-tab cases).

## SSE consumption
```python
def stream_message(conversation_id, content, token):
    resp = requests.post(url, json={"content": content}, headers=auth_header, stream=True)
    for line in resp.iter_lines():
        if line.startswith(b"data:"):
            yield json.loads(line[5:])
```

## Known limitation
Stop button doesn't cancel instantly — Streamlit's synchronous rerun model isn't built for true concurrent-interaction UIs (unlike React). Effect lands on next rerun tick, not immediately. Accepted trade-off, not a bug.
