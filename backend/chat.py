import json
import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from auth import get_current_user
from database import get_conn
from models import (
    ChatSessionOut,
    MessageOut,
    SendMessageRequest,
    SendMessageResponse,
)

router = APIRouter(prefix="/api/chats", tags=["chats"])
logger = logging.getLogger(__name__)


# ── Agent invocation ──────────────────────────────────────────────────────────

def _invoke_agent(chat_id: str, message: str) -> dict:
    """
    Invoke the LangGraph agent for a given chat session.

    Returns a dict with:
      - type: "answer" | "clarification"
      - content: str  (the answer text or clarification question)
      - options: list[str]  (populated when type == "clarification")
    """
    from agent.graph import get_graph
    from agent.state import GraphState

    graph = get_graph()
    config = {"configurable": {"thread_id": chat_id}}

    # Check if the graph is in an interrupted (awaiting clarification) state
    try:
        snapshot = graph.get_state(config)
        is_waiting = bool(snapshot.next)
        prev_memory = snapshot.values.get("session_memory", []) if snapshot.values else []
    except Exception:
        is_waiting = False
        prev_memory = []

    if is_waiting:
        # Resume the interrupted graph with the user's clarification choice
        from langgraph.types import Command
        try:
            result = graph.invoke(Command(resume=message), config=config)
            return {
                "type": "answer",
                "content": result.get("final_answer") or result.get("draft_answer") or "No answer generated.",
                "options": [],
            }
        except Exception as exc:
            logger.error("Graph resume error: %s", exc)
            return {"type": "answer", "content": f"Error resuming conversation: {exc}", "options": []}

    # Fresh invocation — build initial state
    initial_state: GraphState = {
        "thread_id": chat_id,
        "user_question": message,
        "is_answerable": True,
        "needs_clarification": False,
        "clarification_question": None,
        "clarification_options": None,
        "intents": [],
        "router_reasoning": "",
        "current_intent": None,
        "intent_results": [],
        "draft_answer": None,
        "is_complete": False,
        "synthesis_retries": 0,
        "completeness_notes": None,
        "final_answer": None,
        "session_memory": prev_memory,
        "clarification_rounds": 0,
    }

    try:
        result = graph.invoke(initial_state, config=config)

        # Check if the graph paused at the clarifier node (interrupt_before=["clarifier"])
        new_snapshot = graph.get_state(config)
        if new_snapshot.next and "clarifier" in new_snapshot.next:
            # The router decided clarification is needed — extract payload from state
            state_values = new_snapshot.values
            return {
                "type": "clarification",
                "content": state_values.get("clarification_question") or "Could you provide more details?",
                "options": state_values.get("clarification_options") or [],
            }

        return {
            "type": "answer",
            "content": result.get("final_answer") or result.get("draft_answer") or "No answer generated.",
            "options": [],
        }

    except Exception as exc:
        logger.error("Graph invocation error: %s", exc)
        return {
            "type": "answer",
            "content": (
                "I encountered an error processing your request. "
                "Please check that Azure OpenAI credentials are configured in backend/.env."
            ),
            "options": [],
        }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_session(row) -> ChatSessionOut:
    return ChatSessionOut(
        id=row["id"],
        title=row["title"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _row_to_message(row) -> MessageOut:
    options = None
    is_clarification = False
    try:
        meta = json.loads(row["meta"]) if row["meta"] else {}
        options = meta.get("clarification_options")
        is_clarification = bool(meta.get("is_clarification"))
    except Exception:
        pass
    return MessageOut(
        id=row["id"],
        chat_id=row["chat_id"],
        role=row["role"],
        content=row["content"],
        created_at=row["created_at"],
        clarification_options=options,
        is_clarification=is_clarification,
    )


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("", response_model=list[ChatSessionOut])
def list_chats(user: str = Depends(get_current_user)):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM chat_sessions WHERE user_id=? ORDER BY updated_at DESC",
            (user,),
        ).fetchall()
    return [_row_to_session(r) for r in rows]


@router.post("", response_model=ChatSessionOut, status_code=status.HTTP_201_CREATED)
def create_chat(user: str = Depends(get_current_user)):
    now = _now()
    chat_id = str(uuid.uuid4())
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO chat_sessions (id, user_id, title, created_at, updated_at) VALUES (?,?,?,?,?)",
            (chat_id, user, "New Chat", now, now),
        )
    return ChatSessionOut(id=chat_id, title="New Chat", created_at=now, updated_at=now)


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat(chat_id: str, user: str = Depends(get_current_user)):
    with get_conn() as conn:
        result = conn.execute(
            "DELETE FROM chat_sessions WHERE id=? AND user_id=?", (chat_id, user)
        )
        if result.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)


@router.get("/{chat_id}/messages", response_model=list[MessageOut])
def get_messages(chat_id: str, user: str = Depends(get_current_user)):
    with get_conn() as conn:
        session = conn.execute(
            "SELECT id FROM chat_sessions WHERE id=? AND user_id=?", (chat_id, user)
        ).fetchone()
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        rows = conn.execute(
            "SELECT * FROM messages WHERE chat_id=? ORDER BY created_at", (chat_id,)
        ).fetchall()
    return [_row_to_message(r) for r in rows]


@router.post("/{chat_id}/messages", response_model=SendMessageResponse)
def send_message(
    chat_id: str,
    body: SendMessageRequest,
    user: str = Depends(get_current_user),
):
    with get_conn() as conn:
        session = conn.execute(
            "SELECT id FROM chat_sessions WHERE id=? AND user_id=?", (chat_id, user)
        ).fetchone()
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    # Invoke agent (blocking — runs graph in same thread)
    agent_result = _invoke_agent(chat_id, body.content)

    is_clarification = agent_result["type"] == "clarification"
    ai_text = agent_result["content"]
    options = agent_result.get("options") or []

    # Metadata stored alongside the assistant message
    meta = {}
    if is_clarification:
        meta["is_clarification"] = True
        meta["clarification_options"] = options

    now_user = _now()
    user_msg_id = str(uuid.uuid4())
    asst_msg_id = str(uuid.uuid4())
    now_asst = _now()

    with get_conn() as conn:
        conn.execute(
            "INSERT INTO messages (id, chat_id, role, content, meta, created_at) VALUES (?,?,?,?,?,?)",
            (user_msg_id, chat_id, "user", body.content, None, now_user),
        )
        conn.execute(
            "INSERT INTO messages (id, chat_id, role, content, meta, created_at) VALUES (?,?,?,?,?,?)",
            (asst_msg_id, chat_id, "assistant", ai_text, json.dumps(meta) if meta else None, now_asst),
        )
        conn.execute(
            "UPDATE chat_sessions SET updated_at=?, title=CASE WHEN title='New Chat' THEN ? ELSE title END WHERE id=?",
            (now_asst, body.content[:60], chat_id),
        )

    return SendMessageResponse(
        user_message=MessageOut(
            id=user_msg_id, chat_id=chat_id, role="user",
            content=body.content, created_at=now_user,
        ),
        assistant_message=MessageOut(
            id=asst_msg_id, chat_id=chat_id, role="assistant",
            content=ai_text, created_at=now_asst,
            clarification_options=options if is_clarification else None,
            is_clarification=is_clarification,
        ),
    )
