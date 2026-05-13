"""Clarifier node — pauses the graph and asks the user for clarification."""
import logging

from langgraph.types import interrupt

from agent.config import settings
from agent.state import GraphState

logger = logging.getLogger(__name__)


def clarifier_node(state: GraphState) -> dict:
    rounds = state.get("clarification_rounds", 0) + 1

    if rounds > settings.max_clarification_rounds:
        # Give up asking — proceed with best-effort assumption
        logger.info("Max clarification rounds reached — proceeding with assumption")
        return {
            "needs_clarification": False,
            "clarification_rounds": rounds,
            "user_question": state["user_question"] + " [proceeding with best-effort assumption]",
        }

    question = state.get("clarification_question") or "Could you provide more details?"
    options = state.get("clarification_options") or []

    # Pause graph execution — frontend receives this payload
    user_response = interrupt(
        {
            "type": "clarification",
            "question": question,
            "options": options,
            "allow_custom": True,
        }
    )

    # Resume: append the user's chosen clarification to the question
    enriched_question = f"{state['user_question']} [clarification: {user_response}]"
    logger.info("Clarification received: %s", user_response)

    return {
        "user_question": enriched_question,
        "needs_clarification": False,
        "clarification_rounds": rounds,
    }
