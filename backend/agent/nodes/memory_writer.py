"""Memory writer node — compacts the turn and appends to session memory."""
import json
import logging
import uuid
from datetime import datetime, timezone

from langchain_core.messages import HumanMessage, SystemMessage

from agent.llm_factory import get_memory_writer_llm
from agent.observability import get_callbacks
from agent.state import GraphState

logger = logging.getLogger(__name__)

_COMPACT_PROMPT = """You are a memory compaction agent. Given a question and its answer, produce a compact JSON summary:

{
  "turn_id": "<provided>",
  "question": "<original question, verbatim>",
  "answer_summary": "<1–2 sentence paraphrase of the answer>",
  "intents": ["<list>"],
  "tables_touched": ["shipments"],
  "timestamp": "<provided>"
}

Respond with JSON only. No markdown, no extra text.
"""

_MAX_MEMORY_ENTRIES = 20
_COMPACT_AFTER = 15


def _simple_compact(question: str, answer: str, intents: list[str]) -> dict:
    """Fallback: store turn without LLM compression."""
    return {
        "turn_id": str(uuid.uuid4()),
        "question": question[:200],
        "answer_summary": answer[:300] + ("..." if len(answer) > 300 else ""),
        "intents": intents,
        "tables_touched": ["shipments"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def memory_writer_node(state: GraphState) -> dict:
    question = state["user_question"]
    answer = state.get("final_answer") or state.get("draft_answer") or ""
    intents = state.get("intents", [])
    session_memory: list[dict] = list(state.get("session_memory", []))

    turn_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()

    llm = get_memory_writer_llm()
    if llm is None:
        entry = _simple_compact(question, answer, intents)
    else:
        callbacks = get_callbacks(state["thread_id"], question)
        try:
            user_msg = (
                f"turn_id: {turn_id}\ntimestamp: {timestamp}\n\n"
                f"Question: {question}\n\nAnswer: {answer[:1000]}"
            )
            response = llm.invoke(
                [SystemMessage(content=_COMPACT_PROMPT), HumanMessage(content=user_msg)],
                config={"callbacks": callbacks},
            )
            entry = json.loads(response.content)
        except Exception as exc:
            logger.warning("Memory writer LLM error: %s — using simple compact", exc)
            entry = _simple_compact(question, answer, intents)

    session_memory.append(entry)

    # Trim to max entries
    if len(session_memory) > _MAX_MEMORY_ENTRIES:
        session_memory = session_memory[-_MAX_MEMORY_ENTRIES:]

    return {"session_memory": session_memory}
