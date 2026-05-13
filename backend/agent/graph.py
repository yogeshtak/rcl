"""LangGraph StateGraph wiring."""
import logging
from typing import Literal, Union

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, StateGraph
from langgraph.types import Send

from agent.config import settings
from agent.nodes.clarifier import clarifier_node
from agent.nodes.domain_agent import domain_agent_node
from agent.nodes.memory_writer import memory_writer_node
from agent.nodes.router import router_node
from agent.nodes.synthesizer import synthesizer_node
from agent.state import GraphState

logger = logging.getLogger(__name__)


# ── Routing functions ─────────────────────────────────────────────────────────

def route_after_router(state: GraphState) -> Union[list[Send], Literal["clarifier", "reject", "__end__"]]:
    if not state.get("is_answerable", True):
        return "reject"

    if state.get("needs_clarification", False):
        rounds = state.get("clarification_rounds", 0)
        if rounds < settings.max_clarification_rounds:
            return "clarifier"

    intents = state.get("intents", [])
    if not intents:
        return "reject"

    # Parallel fan-out: one Send per intent
    return [Send("domain_agent", {**state, "current_intent": intent}) for intent in intents]


def route_after_synthesizer(state: GraphState) -> Literal["domain_agent_retry", "memory_writer"]:
    if state.get("is_complete", True):
        return "memory_writer"
    retries = state.get("synthesis_retries", 0)
    if retries >= settings.max_synthesis_retries:
        return "memory_writer"
    return "domain_agent_retry"


def reject_node(state: GraphState) -> dict:
    return {
        "final_answer": (
            "I'm sorry, I can't answer that question with the available shipment data. "
            "Please ask something about orders, inventory, allocation, or blocks."
        )
    }


def domain_agent_retry_node(state: GraphState) -> Union[list[Send], Literal["synthesizer"]]:
    """Re-run domain agents with completeness notes injected into the question."""
    intents = state.get("intents", [])
    notes = state.get("completeness_notes", "")
    enriched_question = state["user_question"]
    if notes:
        enriched_question = f"{state['user_question']} [retry note: {notes}]"

    enriched_state = {**state, "user_question": enriched_question, "intent_results": []}
    return [Send("domain_agent", {**enriched_state, "current_intent": intent}) for intent in intents]


# ── Graph builder ─────────────────────────────────────────────────────────────

def build_graph(checkpointer: SqliteSaver):
    builder = StateGraph(GraphState)

    builder.add_node("router", router_node)
    builder.add_node("clarifier", clarifier_node)
    builder.add_node("domain_agent", domain_agent_node)
    builder.add_node("synthesizer", synthesizer_node)
    builder.add_node("memory_writer", memory_writer_node)
    builder.add_node("reject", reject_node)
    builder.add_node("domain_agent_retry", domain_agent_retry_node)

    builder.set_entry_point("router")

    builder.add_conditional_edges("router", route_after_router, {
        "clarifier": "clarifier",
        "reject": "reject",
        "__end__": END,
    })
    builder.add_edge("clarifier", "router")
    builder.add_edge("domain_agent", "synthesizer")
    builder.add_conditional_edges("synthesizer", route_after_synthesizer, {
        "memory_writer": "memory_writer",
        "domain_agent_retry": "domain_agent_retry",
    })
    builder.add_edge("domain_agent_retry", "synthesizer")
    builder.add_edge("memory_writer", END)
    builder.add_edge("reject", END)

    return builder.compile(checkpointer=checkpointer, interrupt_before=["clarifier"])


# ── Singleton graph instance ──────────────────────────────────────────────────

_graph = None
_checkpointer = None


def get_graph():
    global _graph, _checkpointer
    if _graph is None:
        _checkpointer = SqliteSaver.from_conn_string(settings.checkpointer_sqlite_path)
        _graph = build_graph(_checkpointer)
        logger.info("LangGraph compiled with SQLite checkpointer at %s", settings.checkpointer_sqlite_path)
    return _graph
