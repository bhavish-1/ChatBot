# LLD — API Design (FastAPI)

## Auth
```
POST /auth/signup   { email, password }        -> { user_id, token }
POST /auth/login    { email, password }        -> { token }
```

## Conversations
```
GET    /conversations                          -> [{ id, title, updated_at }]
POST   /conversations                          -> { id, title: "New Chat" }
PATCH  /conversations/{id} { title?, system_prompt? }
DELETE /conversations/{id}                     -> 204
GET    /conversations/{id}/messages            -> [{ id, role, content, created_at }]  (active only)
```

## Chat (core, streaming)
```
POST /conversations/{id}/messages/stream  { content }
  -> text/event-stream
     event: token  data: {"text": "..."}
     event: done   data: {"message_id": "...", "token_count": N}
     event: error  data: {"message": "..."}

POST /conversations/{id}/messages/stop         -> 204
POST /conversations/{id}/messages/{msg_id}/regenerate  -> same SSE contract
```

## Lock enforcement
Every stream/regenerate call checks Redis key `chat_lock:{conversation_id}`:
- Locked → `409 Conflict`
- Free → lock set (TTL 5 min safety net), released in `finally` block regardless of success/stop/error

## Title auto-generation
No dedicated endpoint. Triggered server-side after the **first** assistant message in a conversation is saved — one extra non-streamed LLM call, updates `conversations.title`.

##########################################################################################################################

┌────────┬─────────────────┬────────────────────┐
│ Letter │      Means      │   Plain English    │
├────────┼─────────────────┼────────────────────┤
│ Create │ make a new      │ "add a new         │
│        │ thing           │ conversation"      │
├────────┼─────────────────┼────────────────────┤
│ Read   │ look at         │ "show me my        │
│        │ existing things │ conversations"     │
├────────┼─────────────────┼────────────────────┤
│        │ change          │ "rename this       │
│ Update │ something that  │ conversation"      │
│        │ exists          │                    │
├────────┼─────────────────┼────────────────────┤
│ Delete │ remove          │ "delete this       │
│        │ something       │ conversation"      │
└────────┴─────────────────┴────────────────────┘


┌────────┬─────────┬────────────────────────────┐
│  CRUD  │  HTTP   │   Example in our project   │
│        │ Method  │                            │
├────────┼─────────┼────────────────────────────┤
│ Create │ POST    │ POST /conversations → make │
│        │         │  a new conversation        │
├────────┼─────────┼────────────────────────────┤
│ Read   │ GET     │ GET /conversations → list  │
│        │         │ my conversations           │
├────────┼─────────┼────────────────────────────┤
│ Update │ PATCH   │ PATCH /conversations/c1 →  │
│        │         │ rename conversation c1     │
├────────┼─────────┼────────────────────────────┤
│ Delete │ DELETE  │ DELETE /conversations/c1 → │
│        │         │  delete conversation c1    │
└────────┴─────────┴────────────────────────────┘


