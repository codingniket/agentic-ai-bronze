# modes/summarise.py
# -------------------------------------------------------
# Summarise mode — understand → plan → execute pipeline
# for a 5-bullet-point summary response.
# -------------------------------------------------------

from agent import understand, plan, execute_summarise
from context_manager import SessionContext


def run_summarise(user_input: str, session: SessionContext) -> dict:
    """
    Full summarise pipeline.

    Returns a dict:
      {
        "phase_understand": str,
        "phase_plan":       str,
        "phase_execute":    str,
        "output":           str,
        "topic":            str,
        "error":            str | None,
      }
    """
    try:
        # Phase 1 — Understand
        p1_text, understand_result = understand(user_input)

        # Phase 2 — Plan
        p2_text, plan_result = plan(
            mode="summarise",
            understand_result=understand_result,
            session_context=session.as_prompt_string(),
        )

        # Phase 3 — Execute
        p3_text, output = execute_summarise(plan_result)

        # Log to session
        session.add_event(topic=understand_result.topic, mode="summarise")

        return {
            "phase_understand": p1_text,
            "phase_plan":       p2_text,
            "phase_execute":    p3_text,
            "output":           output,
            "topic":            understand_result.topic,
            "error":            None,
        }

    except Exception as e:
        return {
            "phase_understand": "🔍 Understanding...",
            "phase_plan":       "📋 Planning...",
            "phase_execute":    "⚙️ Executing...",
            "output":           "",
            "topic":            user_input,
            "error":            str(e),
        }
