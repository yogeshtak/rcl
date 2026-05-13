"""Domain agent node — ReAct agent for a single intent with SQL + Python tools."""
import logging
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent

from agent.llm_factory import get_domain_agent_llm
from agent.observability import get_callbacks
from agent.state import GraphState, IntentResult
from agent.tools.sql_tool import execute_sql
from agent.tools.python_tool import run_python

logger = logging.getLogger(__name__)

_KNOWLEDGE_DIR = Path(__file__).parent.parent / "knowledge"


def _load(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except Exception:
        return ""


def _build_system_prompt(intent: str) -> str:
    schema = _load(_KNOWLEDGE_DIR / "schema.md")
    business = _load(_KNOWLEDGE_DIR / "business.md")
    intent_doc = _load(_KNOWLEDGE_DIR / "intents" / f"{intent}.md")

    return f"""You are a data analyst agent specialised in CPG supply-chain **{intent}** analysis.

# Database Schema
{schema}

# Business Rules
{business}

# {intent.capitalize()} Domain Knowledge
{intent_doc}

# Instructions
- Query the database to answer the user's question.
- Use the execute_sql tool for data retrieval (SELECT only).
- Use the run_python tool for calculations on retrieved data.
- Always show the SQL you used.
- If a query returns no data, state that clearly.
- Be concise but complete.
- Format numbers with commas for readability.
- Column names with spaces must be quoted: "Sales Doc."
"""


def _no_llm_result(intent: str, question: str) -> dict:
    return {
        "intent_results": [
            IntentResult(
                intent=intent,
                sql="",
                row_count=0,
                rows=[],
                error="Azure OpenAI not configured. Add AZURE_OPENAI_API_KEY and AZURE_OPENAI_ENDPOINT to backend/.env",
            )
        ]
    }


def domain_agent_node(state: GraphState) -> dict:
    intent = state.get("current_intent") or (state["intents"][0] if state["intents"] else "order")
    question = state["user_question"]
    thread_id = state["thread_id"]

    llm = get_domain_agent_llm()
    if llm is None:
        return _no_llm_result(intent, question)

    tools = [execute_sql, run_python]
    system_prompt = _build_system_prompt(intent)
    callbacks = get_callbacks(thread_id, question)

    try:
        agent = create_react_agent(
            model=llm,
            tools=tools,
            prompt=system_prompt,
        )
        result = agent.invoke(
            {"messages": [HumanMessage(content=question)]},
            config={"callbacks": callbacks},
        )

        # Extract the final message content
        messages = result.get("messages", [])
        answer_text = ""
        last_sql = ""
        last_row_count = 0

        for msg in messages:
            if hasattr(msg, "content") and msg.content:
                answer_text = msg.content if isinstance(msg.content, str) else str(msg.content)
            # Try to extract SQL from tool calls
            if hasattr(msg, "tool_calls"):
                for tc in (msg.tool_calls or []):
                    if tc.get("name") == "execute_sql":
                        last_sql = tc.get("args", {}).get("query", "")

        return {
            "intent_results": [
                IntentResult(
                    intent=intent,
                    sql=last_sql,
                    row_count=last_row_count,
                    rows=[],
                    error=None,
                )
            ],
            # Store the raw agent answer keyed by intent for the synthesizer
            f"_agent_answer_{intent}": answer_text,
        }
    except Exception as exc:
        logger.error("Domain agent [%s] error: %s", intent, exc)
        return {
            "intent_results": [
                IntentResult(intent=intent, sql="", row_count=0, rows=[], error=str(exc))
            ]
        }
