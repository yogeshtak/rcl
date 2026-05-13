"""Router node — determines answerability and classifies intents in one LLM call."""
import json
import logging
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from agent.llm_factory import get_router_llm
from agent.observability import get_callbacks
from agent.state import GraphState

logger = logging.getLogger(__name__)

KNOWN_INTENTS = ["order", "inventory", "allocation", "block"]

_KNOWLEDGE_DIR = Path(__file__).parent.parent / "knowledge"


def _load_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except Exception:
        return ""


def _build_system_prompt() -> str:
    schema = _load_text(_KNOWLEDGE_DIR / "schema.md")
    business = _load_text(_KNOWLEDGE_DIR / "business.md")
    intents_list = ", ".join(KNOWN_INTENTS)
    return f"""You are a routing agent for a CPG supply-chain analytics assistant.

# Database Schema
{schema}

# Business Rules
{business}

# Your job
Given the user's question and conversation memory, decide:
1. **is_answerable**: Can this question be answered using the shipment data described above? (true/false)
2. **needs_clarification**: Is the question ambiguous enough that you need to ask before querying? (true/false)
   - Only set true when a critical parameter is genuinely missing (e.g. no time frame and data spans months).
   - If you can make a reasonable assumption, do so and set false.
   - Prefer answering with stated assumptions over asking for clarification.
3. **clarification_question**: If needs_clarification is true, what is the single most important question to ask? (null otherwise)
4. **clarification_options**: If needs_clarification is true, provide 2–3 concise option strings the user can select. (empty list otherwise)
5. **intents**: Which intents does this question touch? Choose from: {intents_list}. Can be multiple.
6. **reasoning**: Brief explanation (1–2 sentences) of your decision.

Respond with a valid JSON object only — no markdown, no extra text:
{{
  "is_answerable": true,
  "needs_clarification": false,
  "clarification_question": null,
  "clarification_options": [],
  "intents": ["order"],
  "reasoning": "..."
}}"""


def router_node(state: GraphState) -> dict:
    llm = get_router_llm()

    if llm is None:
        logger.warning("Azure OpenAI not configured — routing to placeholder")
        return {
            "is_answerable": True,
            "needs_clarification": False,
            "clarification_question": None,
            "clarification_options": None,
            "intents": ["order"],
            "router_reasoning": "Azure OpenAI not configured — using fallback.",
        }

    memory_text = ""
    for entry in state.get("session_memory", [])[-10:]:
        memory_text += f"Q: {entry.get('question', '')}\nA: {entry.get('answer_summary', '')}\n\n"

    user_msg = state["user_question"]
    if memory_text:
        user_msg = f"[Conversation history]\n{memory_text}\n[Current question]\n{user_msg}"

    callbacks = get_callbacks(state["thread_id"], state["user_question"])
    try:
        response = llm.invoke(
            [SystemMessage(content=_build_system_prompt()), HumanMessage(content=user_msg)],
            config={"callbacks": callbacks},
        )
        parsed = json.loads(response.content)
    except json.JSONDecodeError:
        logger.warning("Router LLM returned non-JSON — using fallback routing")
        parsed = {
            "is_answerable": True,
            "needs_clarification": False,
            "clarification_question": None,
            "clarification_options": [],
            "intents": ["order"],
            "reasoning": "JSON parse failed — defaulted to order intent.",
        }
    except Exception as exc:
        logger.error("Router LLM error: %s", exc)
        return {
            "is_answerable": True,
            "needs_clarification": False,
            "clarification_question": None,
            "clarification_options": None,
            "intents": ["order"],
            "router_reasoning": f"LLM error: {exc}",
        }

    # Validate intents against known list
    intents = [i for i in parsed.get("intents", []) if i in KNOWN_INTENTS]
    if not intents:
        intents = ["order"]

    return {
        "is_answerable": bool(parsed.get("is_answerable", True)),
        "needs_clarification": bool(parsed.get("needs_clarification", False)),
        "clarification_question": parsed.get("clarification_question"),
        "clarification_options": parsed.get("clarification_options") or None,
        "intents": intents,
        "router_reasoning": parsed.get("reasoning", ""),
    }
