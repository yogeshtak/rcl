import operator
from typing import Annotated, TypedDict


class IntentResult(TypedDict):
    intent: str
    sql: str
    row_count: int
    rows: list[dict]
    error: str | None


class GraphState(TypedDict):
    # Input
    thread_id: str
    user_question: str

    # Router output
    is_answerable: bool
    needs_clarification: bool
    clarification_question: str | None
    clarification_options: list[str] | None
    intents: list[str]
    router_reasoning: str

    # Current intent being processed (set per Send fan-out)
    current_intent: str | None

    # Domain agent results — list reducer accumulates parallel results
    intent_results: Annotated[list[IntentResult], operator.add]

    # Synthesizer
    draft_answer: str | None
    is_complete: bool
    synthesis_retries: int
    completeness_notes: str | None

    # Final output
    final_answer: str | None

    # Session memory (compact history of prior turns)
    session_memory: list[dict]
    clarification_rounds: int
