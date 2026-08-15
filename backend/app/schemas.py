from datetime import datetime
from pydantic import BaseModel, EmailStr

# Pydantic request/response shapes — the API contract from design/03_lld_api.md.


class SignupRequest(BaseModel):
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    token: str


class ConversationCreate(BaseModel):
    title: str | None = "New Chat"


class ConversationUpdate(BaseModel):
    title: str | None = None
    system_prompt: str | None = None


class ConversationOut(BaseModel):
    id: str
    title: str
    system_prompt: str | None
    updated_at: datetime

    class Config:
        from_attributes = True


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    token_count: int | None
    created_at: datetime

    class Config:
        from_attributes = True


class SendMessageRequest(BaseModel):
    content: str
