# agent.py
# -------------------------------------------------------
# The agentic core of KidBrain AI.
# Uses huggingface_hub.InferenceClient for LLM calls.
#
# Three visible phases:
#   1. understand() — parse & classify the user's input
#   2. plan()       — choose strategy and prepare prompt
#   3. execute()    — call the LLM and return the result
# -------------------------------------------------------

import json
import os
from huggingface_hub import InferenceClient
from dotenv import load_dotenv
from prompts import SYSTEM_UNDERSTAND, build_understand_prompt

load_dotenv()


# ── LLM Client ──────────────────────────────────────────

def get_client() -> InferenceClient:
    """Return an InferenceClient authenticated with the HF token."""
    return InferenceClient(api_key=os.getenv("HF_API_KEY"))


def get_model() -> str:
    return os.getenv("HF_MODEL", "meta-llama/Llama-3.1-8B-Instruct")


def llm_call(
    system: str,
    user: str,
    temperature: float = 0.7,
    max_tokens: int = 1024,
) -> str:
    """
    Generic LLM call via InferenceClient chat completions.
    Returns the assistant's text response.
    """
    client = get_client()
    response = client.chat.completions.create(
        model=get_model(),
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content.strip()


# ── Phase 1: UNDERSTAND ──────────────────────────────────

class UnderstandResult:
    def __init__(self, topic: str, input_type: str, restatement: str, raw_input: str):
        self.topic       = topic
        self.input_type  = input_type
        self.restatement = restatement
        self.raw_input   = raw_input


def understand(user_input: str) -> tuple[str, UnderstandResult]:
    """
    Phase 1 — Parse the user input.
    Returns (phase_text, UnderstandResult).
    """
    try:
        raw = llm_call(
            system=SYSTEM_UNDERSTAND,
            user=build_understand_prompt(user_input),
            temperature=0.2,
            max_tokens=200,
        )
        cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data    = json.loads(cleaned)

        result = UnderstandResult(
            topic=data.get("topic", user_input),
            input_type=data.get("input_type", "topic"),
            restatement=data.get(
                "child_friendly_restatement",
                f"You want to learn about {user_input}!"
            ),
            raw_input=user_input,
        )
        phase_text = (
            f"🔍 **Understanding**\n"
            f"- Detected topic: **{result.topic}**\n"
            f"- Input type: {result.input_type}\n"
            f"- _{result.restatement}_"
        )
        return phase_text, result

    except Exception as e:
        fallback = UnderstandResult(
            topic=user_input.strip()[:80],
            input_type="topic",
            restatement=f"You want to learn about {user_input.strip()[:80]}!",
            raw_input=user_input,
        )
        phase_text = (
            f"🔍 **Understanding**\n"
            f"- Detected topic: **{fallback.topic}**\n"
            f"- _(fallback — parser error: {str(e)[:80]})_"
        )
        return phase_text, fallback


# ── Phase 2: PLAN ────────────────────────────────────────

class PlanResult:
    def __init__(self, mode: str, topic: str, strategy_note: str, session_context: str):
        self.mode            = mode
        self.topic           = topic
        self.strategy_note   = strategy_note
        self.session_context = session_context


def plan(
    mode: str,
    understand_result: UnderstandResult,
    session_context: str,
) -> tuple[str, PlanResult]:
    """
    Phase 2 — Choose strategy based on mode and context.
    Returns (phase_text, PlanResult).
    """
    strategies = {
        "explain":   "Will explain using simple language, short paragraphs, and a real-world analogy. Ends with a fun 'Did you know?' fact.",
        "summarise": "Will extract the 5 most important ideas and present them as emoji bullet points.",
        "quiz":      "Will generate 3 MCQs with increasing difficulty (Easy → Medium → Hard). Child answers one at a time.",
    }
    strategy = strategies.get(mode, "Will process the request.")
    has_ctx  = bool(session_context)

    result = PlanResult(
        mode=mode,
        topic=understand_result.topic,
        strategy_note=strategy,
        session_context=session_context,
    )
    phase_text = (
        f"📋 **Planning**\n"
        f"- Mode: **{mode.upper()}**\n"
        f"- Strategy: {strategy}\n"
        f"- Session memory: {'✅ injecting prior context' if has_ctx else '🆕 first topic this session'}"
    )
    return phase_text, result


# ── Phase 3: EXECUTE ─────────────────────────────────────

def execute_explain(plan_result: PlanResult) -> tuple[str, str]:
    from prompts import SYSTEM_EXPLAIN, build_explain_prompt
    output = llm_call(
        system=SYSTEM_EXPLAIN,
        user=build_explain_prompt(plan_result.topic, plan_result.session_context),
        temperature=0.75,
        max_tokens=700,
    )
    return "⚙️ **Executing** — Explanation generated successfully!", output


def execute_summarise(plan_result: PlanResult) -> tuple[str, str]:
    from prompts import SYSTEM_SUMMARISE, build_summarise_prompt
    output = llm_call(
        system=SYSTEM_SUMMARISE,
        user=build_summarise_prompt(plan_result.topic, plan_result.session_context),
        temperature=0.5,
        max_tokens=400,
    )
    return "⚙️ **Executing** — Summary generated successfully!", output


def execute_quiz_question(
    plan_result: PlanResult,
    difficulty: str,
    previous_questions: list[str],
) -> tuple[str, dict]:
    from prompts import SYSTEM_QUIZ, build_quiz_prompt
    raw = llm_call(
        system=SYSTEM_QUIZ,
        user=build_quiz_prompt(plan_result.topic, difficulty, previous_questions),
        temperature=0.6,
        max_tokens=400,
    )
    cleaned       = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    question_dict = json.loads(cleaned)
    return f"⚙️ **Executing** — {difficulty} question generated!", question_dict