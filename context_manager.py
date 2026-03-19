# context_manager.py
# -------------------------------------------------------
# Manages in-session memory so KidBrain can reference
# what the child has already learned during this session.
# -------------------------------------------------------

from datetime import datetime


class SessionContext:
    """
    Stores all learning events for the current session.
    Each event is a dict: {topic, mode, timestamp, score (optional)}

    This object is held in Gradio's gr.State so it persists
    across interactions within a single browser session.
    """

    def __init__(self):
        self.events: list[dict] = []

    # ── Write ────────────────────────────────────────────

    def add_event(self, topic: str, mode: str, score: int | None = None):
        """Log a new learning event."""
        self.events.append({
            "topic": topic,
            "mode": mode,
            "timestamp": datetime.now().strftime("%H:%M"),
            "score": score,
        })

    # ── Read ─────────────────────────────────────────────

    def get_topics_explored(self) -> list[str]:
        """Return a deduplicated list of topics seen this session."""
        seen = []
        for e in self.events:
            if e["topic"] not in seen:
                seen.append(e["topic"])
        return seen

    def as_prompt_string(self) -> str:
        """
        Return a compact string to inject into prompts so the
        LLM knows what the child has already covered.
        """
        if not self.events:
            return ""
        lines = []
        for e in self.events:
            score_part = f" (quiz score: {e['score']}/3)" if e["score"] is not None else ""
            lines.append(f"[{e['timestamp']}] {e['mode'].upper()} — {e['topic']}{score_part}")
        return "Child's learning so far this session:\n" + "\n".join(lines)

    def as_sidebar_markdown(self) -> str:
        """
        Returns a Markdown string for the Gradio sidebar panel.
        """
        if not self.events:
            return "_Nothing explored yet. Pick a topic to get started! 🚀_"

        lines = ["### 📚 Today's Learning Journey\n"]
        mode_icons = {"explain": "💡", "summarise": "📋", "quiz": "🎯"}

        for e in self.events:
            icon = mode_icons.get(e["mode"], "📖")
            score_part = f" — **{e['score']}/3** ⭐" if e["score"] is not None else ""
            lines.append(f"{icon} **{e['topic'].title()}** _{e['mode']}_{score_part}  `{e['timestamp']}`")

        topics = self.get_topics_explored()
        lines.append(f"\n---\n_Topics explored: **{len(topics)}**_")
        return "\n\n".join(lines)

    def clear(self):
        """Reset the session."""
        self.events = []
