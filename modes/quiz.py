# modes/quiz.py
# -------------------------------------------------------
# Quiz mode — stateful MCQ session manager.
#
# The QuizSession object is held in Gradio's gr.State.
# It tracks:
#   - which question we're on (0, 1, 2)
#   - previous questions (to avoid repeats)
#   - answers given and score
#   - the plan_result (topic + context) for the topic
#
# The UI calls:
#   start_quiz()      → sets up state, returns Q1
#   submit_answer()   → scores answer, returns next Q or final
#   get_score_text()  → formatted score summary
# -------------------------------------------------------

from agent import understand, plan, execute_quiz_question
from context_manager import SessionContext

DIFFICULTIES = ["Easy", "Medium", "Hard"]


class QuizSession:
    """Holds all state for one quiz run."""

    def __init__(self):
        self.active: bool = False
        self.topic: str = ""
        self.plan_result = None
        self.current_q_index: int = 0          # 0, 1, 2
        self.current_question: dict | None = None
        self.previous_questions: list[str] = []
        self.answers: list[dict] = []           # {given, correct, right}
        self.score: int = 0

        # Agentic phase texts (updated each question)
        self.phase_understand: str = ""
        self.phase_plan: str = ""
        self.phase_execute: str = ""

    def reset(self):
        self.__init__()


def start_quiz(user_input: str, session: SessionContext) -> tuple[QuizSession, dict]:
    """
    Initialise a new QuizSession.
    Returns (quiz_session, result_dict).

    result_dict:
      {
        "phase_understand", "phase_plan", "phase_execute",
        "question_dict": {...},   # the first question
        "topic": str,
        "error": str | None
      }
    """
    qs = QuizSession()

    try:
        # Phase 1
        p1, understand_result = understand(user_input)

        # Phase 2
        p2, plan_result = plan(
            mode="quiz",
            understand_result=understand_result,
            session_context=session.as_prompt_string(),
        )

        # Phase 3 — generate first question (Easy)
        p3, question_dict = execute_quiz_question(
            plan_result=plan_result,
            difficulty=DIFFICULTIES[0],
            previous_questions=[],
        )

        # Populate state
        qs.active = True
        qs.topic = understand_result.topic
        qs.plan_result = plan_result
        qs.current_q_index = 0
        qs.current_question = question_dict
        qs.previous_questions = [question_dict["question"]]
        qs.phase_understand = p1
        qs.phase_plan = p2
        qs.phase_execute = p3

        return qs, {
            "phase_understand": p1,
            "phase_plan":       p2,
            "phase_execute":    p3,
            "question_dict":    question_dict,
            "topic":            understand_result.topic,
            "error":            None,
        }

    except Exception as e:
        qs.active = False
        return qs, {
            "phase_understand": "🔍 Understanding...",
            "phase_plan":       "📋 Planning...",
            "phase_execute":    "⚙️ Executing...",
            "question_dict":    None,
            "topic":            user_input,
            "error":            str(e),
        }


def submit_answer(qs: QuizSession, chosen_option: str) -> tuple[QuizSession, dict]:
    """
    Score the current answer and advance to the next question (or finish).

    chosen_option: e.g. "A", "B", "C", or "D"

    Returns (updated_qs, result_dict):
      result_dict:
        {
          "is_correct": bool,
          "explanation": str,
          "next_question_dict": dict | None,   # None if quiz is over
          "quiz_over": bool,
          "score": int,
          "phase_execute": str,
          "error": str | None,
        }
    """
    if not qs.active or qs.current_question is None:
        return qs, {"error": "No active quiz.", "quiz_over": True, "score": 0}

    # Score this answer
    correct = qs.current_question.get("correct", "")
    # Normalise: accept "A" or "A) ..." formats
    given = chosen_option.strip().upper()[:1]
    is_correct = given == correct.strip().upper()[:1]

    if is_correct:
        qs.score += 1

    qs.answers.append({
        "given":   given,
        "correct": correct,
        "right":   is_correct,
    })

    explanation = qs.current_question.get("explanation", "")
    qs.current_q_index += 1

    # Are we done?
    if qs.current_q_index >= 3:
        qs.active = False
        return qs, {
            "is_correct":          is_correct,
            "explanation":         explanation,
            "next_question_dict":  None,
            "quiz_over":           True,
            "score":               qs.score,
            "phase_execute":       "⚙️ **Executing** — Quiz complete!",
            "error":               None,
        }

    # Generate next question
    try:
        difficulty = DIFFICULTIES[qs.current_q_index]
        p3, next_q = execute_quiz_question(
            plan_result=qs.plan_result,
            difficulty=difficulty,
            previous_questions=qs.previous_questions,
        )
        qs.current_question = next_q
        qs.previous_questions.append(next_q["question"])
        qs.phase_execute = p3

        return qs, {
            "is_correct":         is_correct,
            "explanation":        explanation,
            "next_question_dict": next_q,
            "quiz_over":          False,
            "score":              qs.score,
            "phase_execute":      p3,
            "error":              None,
        }

    except Exception as e:
        qs.active = False
        return qs, {
            "is_correct":         is_correct,
            "explanation":        explanation,
            "next_question_dict": None,
            "quiz_over":          True,
            "score":              qs.score,
            "phase_execute":      "⚙️ Error generating next question.",
            "error":              str(e),
        }


def get_score_text(qs: QuizSession) -> str:
    """Return a child-friendly score summary."""
    score = qs.score
    total = min(len(qs.answers), 3)

    medals = {3: "🥇 Amazing!", 2: "🥈 Great job!", 1: "🥉 Good try!", 0: "💪 Keep practising!"}
    medal = medals.get(score, "⭐ Well done!")

    lines = [f"## {medal}", f"You scored **{score} out of {total}**!\n"]

    for i, ans in enumerate(qs.answers):
        diff = DIFFICULTIES[i] if i < len(DIFFICULTIES) else "?"
        tick = "✅" if ans["right"] else "❌"
        lines.append(f"{tick} Question {i+1} ({diff}) — You chose **{ans['given']}**, correct was **{ans['correct']}**")

    if score == 3:
        lines.append("\n🌟 Perfect score! You're a superstar learner!")
    elif score >= 2:
        lines.append("\n👏 You really know your stuff!")
    else:
        lines.append("\n📖 Try the Explain or Summarise modes to review, then quiz again!")

    return "\n\n".join(lines)
