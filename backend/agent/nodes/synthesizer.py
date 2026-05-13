"""Synthesizer node — merges domain agent answers into a coherent final response."""
import json
import logging

from langchain_core.messages import HumanMessage, SystemMessage

from agent.config import settings
from agent.llm_factory import get_synthesizer_llm
from agent.observability import get_callbacks
from agent.state import GraphState

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are a synthesis agent for a CPG supply-chain analytics assistant.

You receive:
- The user's original question
- One or more answers from domain agents (each covering a different aspect)
- Prior conversation memory

Your job:
1. Merge the domain agent answers into a single, coherent, well-formatted response.
2. Evaluate completeness: did every part of the question get answered?
3. Respond with a JSON object:

{
  "draft_answer": "...",
  "is_complete": true,
  "completeness_notes": "..."
}

Completeness failure modes to check:
- A sub-question was not answered
- Data was truncated and the answer may be incomplete
- An agent returned an error
- Numbers don't reconcile across agents

If incomplete and retries remain, set is_complete=false and explain what's missing in completeness_notes.
If this is the final retry or everything looks good, set is_complete=true.

Format the draft_answer in clean markdown. Use bullet points or tables where helpful.
"""


def synthesizer_node(state: GraphState) -> dict:
    llm = get_synthesizer_llm()
    intent_results = state.get("intent_results", [])
    retries = state.get("synthesis_retries", 0)

    # Collect per-intent answers stored by domain_agent_node
    agent_answers = []
    for result in intent_results:
        intent = result["intent"]
        answer_key = f"_agent_answer_{intent}"
        answer = state.get(answer_key, "")
        if result.get("error"):
            agent_answers.append(f"**{intent.capitalize()} agent error:** {result['error']}")
        elif answer:
            agent_answers.append(f"**{intent.capitalize()} agent answer:**\n{answer}")
        else:
            agent_answers.append(f"**{intent.capitalize()} agent:** No data returned.")

    combined = "\n\n".join(agent_answers)

    if llm is None:
        # No LLM — just pass through the combined answers
        final = combined if combined else "Azure OpenAI not configured. Please add credentials to backend/.env."
        return {
            "draft_answer": final,
            "is_complete": True,
            "final_answer": final,
            "synthesis_retries": retries,
        }

    notes_context = ""
    if state.get("completeness_notes"):
        notes_context = f"\n\nPrevious synthesis attempt flagged: {state['completeness_notes']}"

    user_msg = (
        f"User question: {state['user_question']}\n\n"
        f"Domain agent results:\n{combined}"
        f"{notes_context}"
    )

    callbacks = get_callbacks(state["thread_id"], state["user_question"])
    deployment = settings.synthesizer_model_deployment.lower()
    is_reasoning = deployment.startswith(("o1", "o3", "o4"))

    # Reasoning models (o-series): embed instructions in the human message
    # to avoid any system-message quirks with certain Azure deployments.
    if is_reasoning:
        combined_msg = f"{_SYSTEM_PROMPT}\n\n{user_msg}"
        messages = [HumanMessage(content=combined_msg)]
    else:
        messages = [SystemMessage(content=_SYSTEM_PROMPT), HumanMessage(content=user_msg)]

    try:
        response = llm.invoke(messages, config={"callbacks": callbacks})
        parsed = json.loads(response.content)
    except json.JSONDecodeError:
        # If the LLM didn't return JSON, treat the raw response as the answer
        raw = response.content if hasattr(response, "content") else combined
        return {
            "draft_answer": raw,
            "is_complete": True,
            "final_answer": raw,
            "synthesis_retries": retries + 1,
            "completeness_notes": None,
        }
    except Exception as exc:
        logger.error("Synthesizer LLM error: %s", exc)
        return {
            "draft_answer": combined,
            "is_complete": True,
            "final_answer": combined,
            "synthesis_retries": retries + 1,
            "completeness_notes": str(exc),
        }

    draft = parsed.get("draft_answer", combined)
    is_complete = bool(parsed.get("is_complete", True))

    # Force complete after max retries to avoid infinite loops
    if retries >= settings.max_synthesis_retries:
        is_complete = True

    result = {
        "draft_answer": draft,
        "is_complete": is_complete,
        "synthesis_retries": retries + 1,
        "completeness_notes": parsed.get("completeness_notes"),
    }
    if is_complete:
        result["final_answer"] = draft

    return result
