from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ChatSessionOut(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str


class MessageOut(BaseModel):
    id: str
    chat_id: str
    role: str
    content: str
    created_at: str
    # Clarification fields — only set when the assistant is asking for clarification
    clarification_options: list[str] | None = None
    is_clarification: bool = False


class SendMessageRequest(BaseModel):
    content: str


class SendMessageResponse(BaseModel):
    user_message: MessageOut
    assistant_message: MessageOut
