# modes/explain.py
# -------------------------------------------------------
# Explain mode — orchestrates understand → plan → execute
# for a single explanation response.
# Returns all three phase strings + the final output.
# -------------------------------------------------------

from agent import understand, plan, execute_explain
from context_manager import SessionContext


def run_explain(user_input: str, session: SessionContext) -> dict:
    """
    Full explain pipeline.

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
            mode="explain",
            understand_result=understand_result,
            session_context=session.as_prompt_string(),
        )

        # Phase 3 — Execute
        p3_text, output = execute_explain(plan_result)

        # Log to session
        session.add_event(topic=understand_result.topic, mode="explain")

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
