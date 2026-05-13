# Agentic SQL Q&A System — Execution Plan

A LangGraph-based multi-agent system that answers user questions over a SQL database, with intent-based routing, clarification loops, conversation memory, Langfuse observability, and per-step model configuration via `.env`.

---

## 1. Design decisions to confirm before coding

A few things in the original flow are worth pinning down up front, because they shape the entire graph. Read this section first.

1. **Step 2 (answerability check) and Step 3 (intent classification) should be one LLM call, not two.** Both need the same context (question + schema + memory) and they produce complementary outputs (`is_answerable`, `needs_clarification`, `intents[]`, `clarification_question`). Splitting them doubles latency and cost without adding signal. The plan below calls this the **Router** node.
2. **"Each intent has its own agent" can mean two things.** Either (a) one agent runs per intent sequentially/in parallel and each produces its own SQL + data, or (b) one agent is dynamically loaded with the right domain context. Option (a) is more accurate for multi-intent questions ("show me orders blocked by inventory") because each domain agent owns its own tables. The plan uses (a) with parallel fan-out.
3. **The synthesizer's "is the answer complete?" check needs a bounded loop.** Otherwise an unhappy synthesizer can ping-pong forever. Cap it at N retries (default 2) and surface a partial answer with a note if it still fails.
4. **Memory is per-session, append-only, compacted.** Store `(question, final_answer, intents, tables_touched)` tuples. Don't store raw SQL results — they can be huge. Use LangGraph's built-in checkpointer (SQLite for dev, Postgres for prod) keyed by `thread_id`.
5. **Clarification is a graph interrupt, not a tool call.** LangGraph's `interrupt()` is the right primitive — it pauses the graph, surfaces options to the UI, and resumes from the same state when the user answers. Don't try to model this as a normal node.
6. **Knowledge files (schema, business rules, per-intent docs) are loaded at startup, not per request.** Cache them in memory. Re-read only when a file watcher signals a change, or on a `/reload` admin endpoint.

---

## 2. High-level architecture

```
                                    ┌─────────────────────┐
User question  ──────────────────►  │  Router (LLM)       │
                                    │  - answerable?      │
                                    │  - needs clarify?   │
                                    │  - intents[]        │
                                    └─────────┬───────────┘
                                              │
                  ┌───────────────────────────┼───────────────────────────┐
                  │                           │                           │
                  ▼                           ▼                           ▼
        ┌──────────────────┐       ┌──────────────────┐       ┌──────────────────┐
        │ Clarify (interrupt)│     │ Reject (out of   │       │ Domain agents     │
        │ surface 2-3 options│     │ scope politely)  │       │ (parallel fan-out)│
        └────────┬───────────┘     └──────────────────┘       └─────────┬─────────┘
                 │                                                       │
                 └──► (loop back to Router with answer)                   ▼
                                                              ┌────────────────────┐
                                                              │ Synthesizer (LLM)  │
                                                              │ - merge results    │
                                                              │ - completeness check│
                                                              └─────────┬──────────┘
                                                                        │
                                                          completeness fail (≤ N)
                                                          ┌─────────────┤
                                                          ▼             │
                                              ┌──────────────────┐     │
                                              │ Re-query / refine│─────┘
                                              └────────┬─────────┘
                                                       │
                                                       ▼ pass
                                              ┌──────────────────┐
                                              │ Memory writer    │
                                              │ compact + persist│
                                              └────────┬─────────┘
                                                       │
                                                       ▼
                                                   Final answer
```

Every node is wrapped with a Langfuse `@observe` decorator so the full trace appears in the Langfuse UI.

---

## 3. Repository layout

```
agentic-sql/
├── .env.example
├── .gitignore
├── README.md
├── pyproject.toml          # or requirements.txt
├── src/
│   ├── __init__.py
│   ├── config.py           # loads .env, exposes typed settings
│   ├── llm_factory.py      # builds AzureChatOpenAI per role
│   ├── observability.py    # Langfuse setup + helpers
│   ├── graph.py            # LangGraph wiring (the StateGraph)
│   ├── state.py            # TypedDict for graph state
│   ├── memory.py           # session memory: read, compact, write
│   ├── nodes/
│   │   ├── __init__.py
│   │   ├── router.py       # answerable? + intent classification
│   │   ├── clarifier.py    # builds clarification options, interrupts
│   │   ├── domain_agent.py # generic factory; one per intent at runtime
│   │   ├── synthesizer.py  # merges + completeness check
│   │   └── memory_writer.py
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── sql_tool.py     # SQLAlchemy-backed, read-only, row-capped
│   │   └── python_tool.py  # sandboxed exec (pandas etc.)
│   └── knowledge/
│       ├── schema.md       # table DDL + column descriptions
│       ├── business.md     # global business rules / data dictionary
│       └── intents/
│           ├── order.md
│           ├── inventory.md
│           ├── allocation.md
│           └── block.md
├── tests/
│   ├── test_router.py
│   ├── test_clarifier.py
│   ├── test_synthesizer.py
│   └── test_end_to_end.py
└── app/
    └── api.py              # FastAPI thin wrapper (chat endpoint)
```

---

## 4. Environment configuration (`.env`)

Per-step model selection is the key requirement. Use one block per role so deployment names can vary.

```bash
# ── Azure OpenAI (shared) ─────────────────────────────────────────────
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_ENDPOINT=
AZURE_OPENAI_API_VERSION=2024-08-01-preview

# ── Per-role deployment names ─────────────────────────────────────────
# Each role can point at a different deployment (e.g. gpt-4o for router,
# gpt-4o-mini for memory writer to save cost).
ROUTER_MODEL_DEPLOYMENT=gpt-4o
ROUTER_TEMPERATURE=0.0

CLARIFIER_MODEL_DEPLOYMENT=gpt-4o-mini
CLARIFIER_TEMPERATURE=0.2

DOMAIN_AGENT_MODEL_DEPLOYMENT=gpt-4o
DOMAIN_AGENT_TEMPERATURE=0.0

SYNTHESIZER_MODEL_DEPLOYMENT=gpt-4o
SYNTHESIZER_TEMPERATURE=0.1

MEMORY_WRITER_MODEL_DEPLOYMENT=gpt-4o-mini
MEMORY_WRITER_TEMPERATURE=0.0

# ── Loop / safety controls ────────────────────────────────────────────
MAX_SYNTHESIS_RETRIES=2
MAX_SQL_ROWS_RETURNED=1000
SQL_TIMEOUT_SECONDS=30
MAX_CLARIFICATION_ROUNDS=2

# ── Database ──────────────────────────────────────────────────────────
DATABASE_URL=                 # SQLAlchemy URL, read-only user strongly recommended
DATABASE_READONLY=true        # enforced in sql_tool

# ── LangGraph checkpointer ────────────────────────────────────────────
CHECKPOINTER_BACKEND=sqlite   # sqlite | postgres
CHECKPOINTER_SQLITE_PATH=./checkpoints.sqlite
CHECKPOINTER_POSTGRES_URL=

# ── Langfuse ──────────────────────────────────────────────────────────
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_HOST=https://cloud.langfuse.com
LANGFUSE_ENABLED=true
LANGFUSE_ENVIRONMENT=dev      # dev | staging | prod — appears as a tag

# ── App ───────────────────────────────────────────────────────────────
LOG_LEVEL=INFO
```

`src/config.py` should use `pydantic-settings` so missing required keys fail loudly at startup, not at first request.

---

## 5. Graph state (`src/state.py`)

LangGraph state is what flows between nodes. Keep it minimal — don't put logs or raw rows in it unless a later node reads them.

```python
from typing import TypedDict, Annotated, Literal
from langgraph.graph.message import add_messages

class IntentResult(TypedDict):
    intent: str                  # e.g. "order"
    sql: str                     # final query that ran
    row_count: int
    rows: list[dict]             # capped by MAX_SQL_ROWS_RETURNED
    error: str | None

class GraphState(TypedDict):
    # input
    thread_id: str
    user_question: str

    # router output
    is_answerable: bool
    needs_clarification: bool
    clarification_question: str | None
    clarification_options: list[str] | None
    intents: list[str]
    router_reasoning: str        # for Langfuse / debugging

    # per-intent results (filled by domain agents in parallel)
    intent_results: list[IntentResult]

    # synthesizer
    draft_answer: str | None
    is_complete: bool
    synthesis_retries: int
    completeness_notes: str | None

    # final
    final_answer: str | None

    # memory (loaded at entry, written at exit)
    session_memory: list[dict]   # compact past turns
    clarification_rounds: int
```

---

## 6. Node-by-node specification

### 6.1 Router (`src/nodes/router.py`)

**Inputs:** `user_question`, `session_memory`, schema summary, business knowledge, list of known intents.

**Output (structured JSON, enforced via `with_structured_output`):**
```json
{
  "is_answerable": true,
  "needs_clarification": false,
  "clarification_question": null,
  "clarification_options": [],
  "intents": ["order", "inventory"],
  "reasoning": "User asks about orders blocked by inventory shortages..."
}
```

**Rules to put in the system prompt:**
- The closed list of valid intents (so the LLM can't invent new ones).
- "If the question has no time frame and the data spans years, set `needs_clarification=true`."
- "If you have ≥80% confidence the intent is unambiguous, do not ask for clarification."
- "Prefer answering with assumptions stated, over asking, when the assumption is obvious." — this matches the "autonomous unless ambiguous" requirement.

**Branching:** A conditional edge after this node routes to `clarifier`, `reject`, or fan-out to domain agents.

### 6.2 Clarifier (`src/nodes/clarifier.py`)

When the router asks for clarification, this node:
1. Increments `clarification_rounds`. If it exceeds `MAX_CLARIFICATION_ROUNDS`, it gives up and proceeds with a best-effort assumption (logged to Langfuse).
2. Calls `interrupt()` with payload:
   ```python
   interrupt({
       "type": "clarification",
       "question": state["clarification_question"],
       "options": state["clarification_options"],  # 2–3 short options
       "allow_custom": True                        # user can type their own
   })
   ```
3. On resume, the user's reply is appended to `user_question` (e.g. `"<original> [clarification: last 30 days]"`) and the graph re-enters the Router. This is what gives the Copilot-like UX.

Important: the UI must be wired to render these options as buttons and send the selection back as the resume value. Document this contract for the frontend team.

### 6.3 Domain agents (`src/nodes/domain_agent.py`)

One factory function `make_domain_agent(intent: str)` returns a node that:
1. Loads `knowledge/intents/{intent}.md` (cached at startup).
2. Builds a ReAct-style agent with two tools: `sql_tool` and `python_tool`.
3. Runs it with system prompt = global rules + intent-specific knowledge + relevant schema slice.
4. Returns an `IntentResult`.

LangGraph supports parallel fan-out via `Send`. Use it: emit one `Send("domain_agent", {"intent": i, ...})` per intent from the router's conditional edge, and the engine runs them concurrently. Results merge back into `intent_results` via a reducer.

**SQL tool guardrails** (non-negotiable):
- Read-only DB user. Verify at startup with a `SELECT current_user` style check, refuse to start if the user has write grants.
- Reject any statement that isn't `SELECT` or `WITH ... SELECT` (sqlparse to detect).
- Hard timeout (`SQL_TIMEOUT_SECONDS`).
- Row cap (`MAX_SQL_ROWS_RETURNED`); if exceeded, return a truncated result plus a flag the synthesizer can mention.
- Log the final SQL string to Langfuse as a span attribute.

**Python tool guardrails:**
- Use a restricted exec with a whitelist (pandas, numpy, datetime). No `os`, `subprocess`, `open`, network.
- Time-limited, memory-limited (`resource.setrlimit` on Linux).
- Only operates on the rows already returned by the SQL tool — never lets the LLM read arbitrary files.

### 6.4 Synthesizer (`src/nodes/synthesizer.py`)

Takes `user_question`, all `intent_results`, and `session_memory`. Produces:

```json
{
  "draft_answer": "...",
  "is_complete": true,
  "completeness_notes": "All asked metrics covered; one caveat about row cap."
}
```

If `is_complete=false` and `synthesis_retries < MAX_SYNTHESIS_RETRIES`, the graph routes back to the domain agents with `completeness_notes` injected as additional context (so they know what was missing). Otherwise it accepts the draft and moves on.

The completeness prompt should explicitly enumerate failure modes to look for: "did every sub-question get answered? was data truncated? did any agent error?".

### 6.5 Memory writer (`src/nodes/memory_writer.py`)

Last node before returning to the user. Uses the cheap model. Produces a compact entry:

```json
{
  "turn_id": "...",
  "question": "...",
  "answer_summary": "Short paraphrase, ≤2 sentences.",
  "intents": ["order"],
  "tables_touched": ["orders", "order_items"],
  "timestamp": "..."
}
```

Appended to the checkpointer's state for this `thread_id`. The Router reads the last ~10 entries on the next turn. Older entries are kept but summarized further by a "memory compactor" that runs when the list exceeds 20 entries.

---

## 7. Memory & sessions

- **Primitive:** LangGraph's checkpointer (`SqliteSaver` for dev, `PostgresSaver` for prod) handles persistence by `thread_id`.
- **What's in the checkpoint:** the full `GraphState` at each super-step. This is how interrupts resume cleanly.
- **What's in long-term session memory** (separate field, also checkpointed): the compact `(question, answer, intents)` log.
- **Thread ID = chat session ID**, provided by the caller. Same session ID → same memory.
- **PII / retention:** decide and document a retention policy. At minimum, expose a `delete_thread(thread_id)` admin call.

---

## 8. Langfuse integration

```python
# src/observability.py
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler

langfuse = Langfuse(
    public_key=settings.langfuse_public_key,
    secret_key=settings.langfuse_secret_key,
    host=settings.langfuse_host,
    enabled=settings.langfuse_enabled,
)

def get_callbacks(thread_id: str, user_question: str):
    return [CallbackHandler(
        session_id=thread_id,
        tags=[settings.langfuse_environment],
        metadata={"question": user_question},
    )]
```

Pass these callbacks into every LLM call's `config={"callbacks": ...}`. LangGraph will propagate them. You'll get one trace per user turn, with nested spans for Router → Domain agents → Synthesizer → Memory writer, plus a span per tool call (SQL, Python) and per LLM call.

Things to track as custom span attributes:
- `intents.predicted` (list)
- `sql.statement`, `sql.row_count`, `sql.truncated` (bool)
- `synthesis.retries`
- `clarification.rounds`

Set up Langfuse **score** evals later for: answer correctness (LLM-judge), SQL validity (parse), completeness (LLM-judge). Hook them up via Langfuse's eval feature once the system is running.

---

## 9. The API surface (`app/api.py`)

A thin FastAPI app exposing:

```
POST /chat
  body: { thread_id: str, message: str }
  resp: {
    type: "answer" | "clarification",
    content: str,
    options?: [str],          # present when type=clarification
    allow_custom?: bool,
    trace_id: str             # langfuse trace id for support
  }

POST /chat/resume
  body: { thread_id: str, choice: str }   # used after a clarification
  resp: same shape as /chat

DELETE /chat/{thread_id}     # forget a session
```

Internally `/chat` calls `graph.invoke(state, config={"configurable": {"thread_id": ...}, "callbacks": [...]})`. When the graph hits an `interrupt`, the invoke returns the interrupt payload — surface that as `type: "clarification"`.

---

## 10. Adding a new intent (the test of a good design)

To add e.g. a `pricing` intent, a developer should only need to:

1. Add `knowledge/intents/pricing.md`.
2. Add `"pricing"` to the closed intent list in the Router prompt (one constant in `router.py`).
3. (Optional) add intent-specific table allowlist for the SQL tool.
4. Restart.

No new node, no new graph edge. If you find yourself editing the graph to add an intent, the abstraction has leaked.

---

## 11. Build order (sprint plan)

This is the order I'd execute in. Each step is independently testable.

**Phase 1 — Skeleton (1–2 days)**
1. Repo scaffold, `.env.example`, `config.py` with pydantic-settings, CI lint.
2. `llm_factory.py` returning `AzureChatOpenAI` per role. Smoke test each deployment.
3. Langfuse wired with a hello-world trace.

**Phase 2 — Single-intent happy path (2–3 days)**
4. SQL tool with all guardrails + unit tests on a SQLite fixture.
5. One domain agent (`order`) end-to-end, called directly (no graph yet).
6. Synthesizer that takes its output and produces an answer.

**Phase 3 — Graph + routing (2–3 days)**
7. Build the LangGraph `StateGraph` with Router → single agent → Synthesizer → Memory writer.
8. Add SQLite checkpointer. Verify a two-turn conversation reuses memory.
9. Add multi-intent fan-out via `Send`. Test with a combined question.

**Phase 4 — Clarification + completeness (1–2 days)**
10. Router emits clarification structure; add the `interrupt`-based clarifier node.
11. Synthesizer completeness loop with `MAX_SYNTHESIS_RETRIES`.
12. End-to-end test: ambiguous question → clarification → answer → follow-up that uses memory.

**Phase 5 — Production hardening (2–3 days)**
13. Python tool with sandbox + tests.
14. FastAPI wrapper, auth (even a simple header token), thread-ID validation.
15. Switch checkpointer to Postgres; load-test concurrency.
16. Langfuse evals + dashboards.
17. Admin endpoints (`/reload` for knowledge files, `/delete` for threads).

**Phase 6 — Onboarding new intents**
18. Document the "add an intent" recipe. Have someone other than the author add one as the acceptance test for the abstraction.

---

## 12. Risks and how to handle them

| Risk | Mitigation |
|---|---|
| LLM hallucinating table or column names | Inject schema slice into every domain-agent prompt; SQL tool validates against `information_schema` before executing and returns a structured error the agent can recover from. |
| Multi-intent fan-out producing inconsistent joins (each agent queries independently and they don't line up) | Synthesizer prompt explicitly checks for join-ability; if it can't reconcile, it asks for a single combined query as the retry. Long-term, consider a "planner" node that decides whether intents are independent or joined. |
| Runaway clarification loops | Hard cap `MAX_CLARIFICATION_ROUNDS`; after that, proceed with best-guess and state the assumption in the answer. |
| Cost blowup from re-running domain agents on completeness retry | `MAX_SYNTHESIS_RETRIES=2`. Domain agents should also cache by `(intent, sql_hash)` within a single turn so retries reuse data when only the answer prose was the problem. |
| Sensitive data leaking to Langfuse | Langfuse supports masking. Configure a mask function that drops/redacts known PII columns from logged rows. |
| `.env` model deployment names drift between dev and prod | `config.py` validates each deployment exists at startup with a 1-token probe call. Fail fast. |
| Read-only enforcement bypass | Belt and braces: DB-level read-only user **and** statement parser **and** Langfuse log of every SQL string for audit. |

---

## 13. Open questions to resolve with stakeholders before coding

1. What's the database? (Postgres? SQL Server? Snowflake?) — affects the SQL dialect prompt and the read-only user setup.
2. Roughly how many tables, and how big is the full schema in tokens? If it's >50k tokens, you need a retrieval step over schema chunks, not "inject everything." Worth knowing on day one.
3. Is there a notion of user/row-level permissions? If so, the SQL tool needs to inject a tenant filter — design that in now, not later.
4. Latency target per question? Drives whether domain agents should run in parallel (yes if <10s) and how aggressive the completeness retry budget is.
5. Where does the chat UI live? It must support rendering clarification options as tappable buttons plus a free-text fallback — confirm the frontend can do this before committing to the interrupt-based design.

---

## 14. Definition of done

- A new chat session can answer a single-intent question in <10s with a trace visible in Langfuse.
- A multi-intent question fans out, both agents run in parallel, and the synthesizer produces a coherent merged answer.
- An ambiguous question triggers a clarification with 2–3 options; selecting one resumes cleanly.
- A follow-up question in the same session uses the prior turn's context without re-asking.
- All five model roles can be pointed at different Azure deployments via `.env` and a restart, with no code changes.
- Read-only DB enforcement is verified by an attempted `DELETE` in tests being rejected at three layers (DB user, parser, audit log).
- A new intent can be added by a developer in <30 minutes following the documented recipe.
