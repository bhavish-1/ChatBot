import json
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.deps import DbDep, UserDep
from app.llm_provider import get_chat_model, extract_token_count
from app.models import Conversation, Message
from app.redis_client import acquire_lock, release_lock, request_stop, is_stop_requested, clear_stop
from app.schemas import ConversationCreate, ConversationOut, ConversationUpdate, MessageOut, SendMessageRequest

# Conversation CRUD + the streaming chat endpoints — design/03_lld_api.md, 04_lld_streaming_llm.md.

router = APIRouter(prefix="/conversations", tags=["conversations"])


def _get_owned_conversation(db: Session, conversation_id: str, user_id: str) -> Conversation:
    conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == user_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _build_messages(system_prompt: str | None, history: list[tuple[str, str]], new_content: str) -> list:
    messages = [SystemMessage(content=system_prompt or settings.default_system_prompt)]
    for role, content in history:
        cls = HumanMessage if role == "user" else AIMessage
        messages.append(cls(content=content))
    messages.append(HumanMessage(content=new_content))
    return messages


@router.get("", response_model=list[ConversationOut])
def list_conversations(db: Session = DbDep, user_id: str = UserDep):
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )


@router.post("", response_model=ConversationOut)
def create_conversation(body: ConversationCreate, db: Session = DbDep, user_id: str = UserDep):
    conv = Conversation(user_id=user_id, title=body.title or "New Chat")
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


@router.patch("/{conversation_id}", response_model=ConversationOut)
def update_conversation(conversation_id: str, body: ConversationUpdate, db: Session = DbDep, user_id: str = UserDep):
    conv = _get_owned_conversation(db, conversation_id, user_id)
    if body.title is not None:
        conv.title = body.title
    if body.system_prompt is not None:
        conv.system_prompt = body.system_prompt
    # Deliberately not touching updated_at here — rename isn't a "new message" event.
    db.commit()
    db.refresh(conv)
    return conv


@router.delete("/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: str, db: Session = DbDep, user_id: str = UserDep):
    conv = _get_owned_conversation(db, conversation_id, user_id)
    db.delete(conv)  # ON DELETE CASCADE (FK) removes its messages too
    db.commit()


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
def get_messages(conversation_id: str, db: Session = DbDep, user_id: str = UserDep):
    _get_owned_conversation(db, conversation_id, user_id)
    return (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id, Message.is_active == True)  # noqa: E712
        .order_by(Message.created_at)
        .all()
    )


async def _stream_and_save(conversation_id: str, system_prompt: str | None, history: list[tuple[str, str]], new_content: str):
    """Shared by send-message and regenerate: runs the LLM, streams tokens, saves the result.

    Opens its OWN db session rather than reusing the request-scoped one — this generator's body
    keeps running after the route handler has already returned the StreamingResponse, by which
    point FastAPI has already closed the request's injected session (see get_db in deps.py).
    """
    messages = _build_messages(system_prompt, history, new_content)
    chat_model = get_chat_model()

    full_content = ""
    last_chunk = None
    try:
        async for chunk in chat_model.astream(messages):
            if await is_stop_requested(conversation_id):
                break
            full_content += chunk.content
            last_chunk = chunk
            yield _sse("token", {"text": chunk.content})
    except Exception as e:
        yield _sse("error", {"message": str(e)})
        full_content = full_content or "[generation failed]"

    db = SessionLocal()
    try:
        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()

        assistant_msg = Message(conversation_id=conversation_id, role="assistant", content=full_content,
                                 token_count=extract_token_count(last_chunk) if last_chunk else None)
        db.add(assistant_msg)
        conv.updated_at = datetime.now(timezone.utc)  # assistant_msg.created_at isn't populated until flush/commit
        db.commit()
        db.refresh(assistant_msg)

        is_first_exchange = len(history) == 0
        if is_first_exchange:
            title_prompt = [
                SystemMessage(content="Summarize the following message in 4 words or fewer, no punctuation."),
                HumanMessage(content=new_content),
            ]
            try:
                title_result = await chat_model.ainvoke(title_prompt)
                conv.title = title_result.content.strip()
                db.commit()
            except Exception as e:
                print(f"[title generation failed] {type(e).__name__}: {e}")  # TEMP debug logging

        message_id, token_count = assistant_msg.id, assistant_msg.token_count
    finally:
        db.close()

    await clear_stop(conversation_id)
    await release_lock(conversation_id)
    yield _sse("done", {"message_id": message_id, "token_count": token_count})


@router.post("/{conversation_id}/messages/stream")
async def send_message(conversation_id: str, body: SendMessageRequest, db: Session = DbDep, user_id: str = UserDep):
    conv = _get_owned_conversation(db, conversation_id, user_id)

    if not await acquire_lock(conversation_id):
        raise HTTPException(status_code=409, detail="A response is already being generated for this conversation")

    history_rows = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id, Message.is_active == True)  # noqa: E712
        .order_by(Message.created_at)
        .all()
    )
    history = [(m.role, m.content) for m in history_rows]
    system_prompt = conv.system_prompt

    user_msg = Message(conversation_id=conversation_id, role="user", content=body.content)
    db.add(user_msg)
    db.commit()

    async def generator():
        try:
            async for event in _stream_and_save(conversation_id, system_prompt, history, body.content):
                yield event
        finally:
            await release_lock(conversation_id)  # safety net if _stream_and_save raised before its own release

    return StreamingResponse(generator(), media_type="text/event-stream")


@router.post("/{conversation_id}/messages/stop", status_code=204)
async def stop_message(conversation_id: str, db: Session = DbDep, user_id: str = UserDep):
    _get_owned_conversation(db, conversation_id, user_id)
    await request_stop(conversation_id)


@router.post("/{conversation_id}/messages/{message_id}/regenerate")
async def regenerate_message(conversation_id: str, message_id: str, db: Session = DbDep, user_id: str = UserDep):
    conv = _get_owned_conversation(db, conversation_id, user_id)

    target = db.query(Message).filter(Message.id == message_id, Message.conversation_id == conversation_id).first()
    if not target or target.role != "assistant":
        raise HTTPException(status_code=404, detail="Assistant message not found")

    if not await acquire_lock(conversation_id):
        raise HTTPException(status_code=409, detail="A response is already being generated for this conversation")

    # History = every active message strictly before the one being regenerated, minus the target itself.
    history_rows = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id, Message.is_active == True, Message.created_at < target.created_at)  # noqa: E712
        .order_by(Message.created_at)
        .all()
    )
    preceding_user_msg = history_rows[-1] if history_rows and history_rows[-1].role == "user" else None
    trigger_content = preceding_user_msg.content if preceding_user_msg else ""
    history_without_trigger = [(m.role, m.content) for m in (history_rows[:-1] if preceding_user_msg else history_rows)]
    system_prompt = conv.system_prompt

    target.is_active = False
    db.commit()

    async def generator():
        try:
            async for event in _stream_and_save(conversation_id, system_prompt, history_without_trigger, trigger_content):
                yield event
        finally:
            await release_lock(conversation_id)

    return StreamingResponse(generator(), media_type="text/event-stream")
