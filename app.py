# app.py
# -------------------------------------------------------
# KidBrain AI — Gradio UI  (Dark Mode, fully inline-styled)
# Every rendered element carries its own inline style so
# Gradio theme injection cannot override colours.
# -------------------------------------------------------

import gradio as gr
from context_manager import SessionContext
from modes.explain import run_explain
from modes.summarise import run_summarise
from modes.quiz import QuizSession, start_quiz, submit_answer, get_score_text

# ── Colour Palette ───────────────────────────────────────
BG_PAGE    = "#0f1117"   # page background
BG_CARD    = "#1a1d27"   # card / panel background
BG_INPUT   = "#22263a"   # input / accordion background
BG_SIDEBAR = "#1a1d27"   # sidebar
BORDER     = "#2e3350"   # subtle border

TEXT_PRI   = "#e8eaf6"   # primary text  (near white)
TEXT_SEC   = "#9ca3c4"   # secondary text (muted lavender-grey)
TEXT_HINT  = "#6b7280"   # placeholder / hint

ACC_BLUE   = "#4f8ef7"   # understand phase
ACC_PURPLE = "#a78bfa"   # plan phase
ACC_GREEN  = "#34d399"   # execute phase
ACC_GOLD   = "#fbbf24"   # quiz / score
ACC_RED    = "#f87171"   # error / exit

GRAD_HEADER = "linear-gradient(135deg, #1e3a5f 0%, #2d1b69 100%)"


# ── CSS — forces dark background on Gradio shell ────────
# We inject this once to paint the container dark.
# All actual content colours are on inline HTML elements.
DARK_CSS = f"""
/* ── Page shell ── */
body,
.gradio-container,
.gradio-container > *,
footer,
.footer {{
    background-color: {BG_PAGE} !important;
    color: {TEXT_PRI} !important;
}}

/* ── Accordion header ── */
.gr-accordion > .label-wrap,
button.accordion-button,
.accordion > .label-wrap span,
.accordion-header {{
    background-color: {BG_INPUT} !important;
    color: {TEXT_PRI} !important;
    border-color: {BORDER} !important;
}}

/* ── Accordion arrow icon ── */
.accordion-header svg,
.label-wrap svg {{
    fill: {TEXT_PRI} !important;
    stroke: {TEXT_PRI} !important;
}}

/* ── Accordion body ── */
.accordion-content,
.gr-accordion .inner {{
    background-color: {BG_INPUT} !important;
}}

/* ── Textbox ── */
textarea, input[type=text] {{
    background-color: {BG_INPUT} !important;
    color: {TEXT_PRI} !important;
    border-color: {BORDER} !important;
    caret-color: {TEXT_PRI} !important;
}}
textarea::placeholder, input::placeholder {{
    color: {TEXT_HINT} !important;
}}

/* ── Textbox label ── */
label > span, .gr-textbox label span {{
    color: {TEXT_SEC} !important;
}}

/* ── All panels / blocks ── */
.gr-box, .gr-panel, .gr-group, .block, .gr-block {{
    background-color: {BG_CARD} !important;
    border-color: {BORDER} !important;
}}

/* ── Buttons — primary ── */
button.primary, .gr-button-primary {{
    background: linear-gradient(135deg, #1e40af, #6d28d9) !important;
    color: #ffffff !important;
    border: none !important;
    font-weight: 700 !important;
}}
button.primary:hover, .gr-button-primary:hover {{
    background: linear-gradient(135deg, #2563eb, #7c3aed) !important;
}}

/* ── Buttons — secondary ── */
button.secondary, .gr-button-secondary {{
    background-color: {BG_INPUT} !important;
    color: {TEXT_PRI} !important;
    border: 1px solid {BORDER} !important;
    font-weight: 600 !important;
}}
button.secondary:hover {{
    border-color: {ACC_BLUE} !important;
}}

/* ── Buttons — stop (exit) ── */
button.stop, .gr-button-stop {{
    background-color: #3b1111 !important;
    color: {ACC_RED} !important;
    border: 1px solid {ACC_RED} !important;
    font-weight: 600 !important;
}}

/* ── Radio buttons ── */
.gr-radio, .gr-radio label, .gr-radio span,
input[type=radio] + span {{
    color: {TEXT_PRI} !important;
    background-color: transparent !important;
}}
.gr-radio .wrap, .gr-radio .wrap-inner {{
    background-color: {BG_INPUT} !important;
    border-color: {BORDER} !important;
    border-radius: 8px !important;
}}
.gr-radio input[type=radio]:checked + span {{
    color: {ACC_BLUE} !important;
    font-weight: 700 !important;
}}

/* ── Markdown everywhere ── */
.prose, .prose *, .gr-markdown, .gr-markdown * {{
    color: {TEXT_PRI} !important;
}}

/* ── Rows / columns ── */
.gr-row, .gr-column {{
    background-color: transparent !important;
}}

/* ── Remove white flash on load ── */
html {{ background-color: {BG_PAGE} !important; }}
"""


# ── Inline-styled HTML builders ─────────────────────────

def _phase_card(icon: str, title: str, lines: list[str], left_color: str) -> str:
    rows = "".join(
        f'<div style="margin:4px 0 0 2px; font-size:0.86rem; '
        f'color:#c4cde8; line-height:1.55;">{l}</div>'
        for l in lines if l.strip()
    )
    return (
        f'<div style="background:#1e2235; border-left:3px solid {left_color}; '
        f'border-radius:7px; padding:11px 15px; margin-bottom:9px;">'
        f'<div style="font-weight:700; font-size:0.94rem; color:#e8eaf6;">'
        f'{icon}&nbsp;{title}</div>{rows}</div>'
    )


def _parse_phase(raw: str) -> tuple[str, str, list[str]]:
    import re
    lines = raw.strip().split("\n")
    header = lines[0] if lines else ""
    m = re.match(r'^(\S+)\s+\*\*(.*?)\*\*', header)
    icon  = m.group(1) if m else "▶"
    title = m.group(2) if m else re.sub(r'\*\*', '', header).strip()
    body  = []
    for l in lines[1:]:
        l = l.strip().lstrip("- ")
        l = re.sub(r'\*\*(.*?)\*\*', r'<strong style="color:#e8eaf6">\1</strong>', l)
        l = re.sub(r'_(.*?)_',       r'<em>\1</em>', l)
        if l:
            body.append(l)
    return icon, title, body


def build_phases_html(p_understand: str, p_plan: str, p_execute: str) -> str:
    u = _parse_phase(p_understand)
    p = _parse_phase(p_plan)
    e = _parse_phase(p_execute)
    return (
        f'<div style="padding:6px 2px;">'
        + _phase_card(*u, ACC_BLUE)
        + _phase_card(*p, ACC_PURPLE)
        + _phase_card(*e, ACC_GREEN)
        + '</div>'
    )


def _waiting_html() -> str:
    return (
        f'<div style="padding:14px 18px; background:#1e2235; border-radius:8px; '
        f'color:#6b7280; font-style:italic; border:1px dashed #2e3350; '
        f'font-size:0.92rem;">'
        f'🤖 Agent phases will appear here once you choose a mode...</div>'
    )


def _output_html(text: str) -> str:
    if not text:
        return ""
    import re
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong style="color:#a5b4fc">\1</strong>', text)
    text = re.sub(r'\*(.*?)\*',     r'<em style="color:#c4cde8">\1</em>',          text)
    # Bullet chars
    text = re.sub(
        r'(?m)^[•·]\s*',
        f'<span style="color:{ACC_GREEN}; font-weight:700; margin-right:6px;">•</span>',
        text
    )
    text = text.replace("\n\n", "<br><br>").replace("\n", "<br>")
    return (
        f'<div style="background:#1a1d27; border:1px solid #2e3350; '
        f'border-radius:10px; padding:20px 24px; font-size:1rem; '
        f'line-height:1.85; color:#e8eaf6; min-height:60px;">'
        f'{text}</div>'
    )


def _error_html(msg: str) -> str:
    return (
        f'<div style="background:#2a1010; border:1px solid #ef4444; '
        f'border-radius:10px; padding:16px 20px; color:#fca5a5; font-size:0.93rem;">'
        f'⚠️ <strong>Error:</strong> {msg}<br><br>'
        f'<small style="color:#9ca3c4;">Check your <code style="color:{ACC_GREEN}">'
        f'.env</code> file — make sure <code style="color:{ACC_GREEN}">HF_API_KEY</code> '
        f'and <code style="color:{ACC_GREEN}">HF_MODEL</code> are set correctly.</small>'
        f'</div>'
    )


def _quiz_q_html(q: dict, q_num: int) -> str:
    diff_col = {"Easy": "#34d399", "Medium": "#fbbf24", "Hard": "#f87171"}
    diff  = q.get("difficulty", "?")
    color = diff_col.get(diff, "#9ca3c4")
    qtext = q.get("question", "").replace("<", "&lt;").replace(">", "&gt;")
    return (
        f'<div style="background:#1e2235; border:1px solid #2e3350; '
        f'border-radius:10px; padding:16px 20px; margin-bottom:6px;">'
        f'<div style="margin-bottom:9px;">'
        f'<span style="background:{color}22; color:{color}; font-size:0.78rem; '
        f'font-weight:700; padding:3px 11px; border-radius:12px; '
        f'border:1px solid {color}; margin-right:8px;">{diff}</span>'
        f'<span style="color:#6b7280; font-size:0.83rem;">Question {q_num} of 3</span>'
        f'</div>'
        f'<div style="font-size:1.05rem; font-weight:600; color:#e8eaf6; line-height:1.55;">'
        f'{qtext}</div></div>'
    )


def _feedback_html(is_correct: bool, explanation: str) -> str:
    if not explanation:
        return ""
    explanation = explanation.replace("<", "&lt;").replace(">", "&gt;")
    bg    = "#0d2b1e" if is_correct else "#2a1010"
    color = "#34d399"  if is_correct else "#f87171"
    icon  = "✅ Correct!" if is_correct else "❌ Not quite!"
    return (
        f'<div style="background:{bg}; border-radius:8px; padding:12px 16px; '
        f'margin-top:8px; border:1px solid {color}33;">'
        f'<strong style="color:{color};">{icon}</strong><br>'
        f'<span style="color:#c4cde8; font-size:0.9rem; line-height:1.6;">'
        f'{explanation}</span></div>'
    )


def _score_html(text: str) -> str:
    if not text:
        return ""
    import re
    text = text.replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong style="color:#fbbf24">\1</strong>', text)
    text = text.replace("\n\n", "<br><br>").replace("\n", "<br>")
    return (
        f'<div style="background:#1e1a0a; border:2px solid #fbbf2488; '
        f'border-radius:12px; padding:20px 24px; font-size:1rem; '
        f'line-height:1.85; color:#e8eaf6; margin-top:14px;">'
        f'{text}</div>'
    )


def _sidebar_html(md_text: str) -> str:
    """Convert sidebar markdown to dark-styled HTML."""
    import re
    text = md_text.replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong style="color:#a5b4fc">\1</strong>', text)
    text = re.sub(r'\*(.*?)\*',     r'<em style="color:#c4cde8">\1</em>',          text)
    text = re.sub(r'`(.*?)`',       r'<code style="color:#34d399; background:#0d2b1e; '
                                    r'padding:1px 5px; border-radius:4px;">\1</code>', text)
    text = re.sub(r'_(.+?)_',       r'<span style="color:#9ca3c4; font-size:0.88rem;">\1</span>', text)
    text = text.replace("\n\n", "<br><br>").replace("\n", "<br>")
    return (
        f'<div style="color:#c4cde8; font-size:0.88rem; line-height:1.75;">'
        f'{text}</div>'
    )


# ── Event Handlers ───────────────────────────────────────

def handle_explain(topic: str, session: SessionContext):
    if not topic.strip():
        yield _waiting_html(), _output_html("💬 Please type a topic first!"), gr.update(), gr.update(visible=False)
        return
    result  = run_explain(topic, session)
    phases  = build_phases_html(result["phase_understand"], result["phase_plan"], result["phase_execute"])
    content = _error_html(result["error"]) if result["error"] else _output_html(result["output"])
    yield phases, content, _sidebar_html(session.as_sidebar_markdown()), gr.update(visible=False)


def handle_summarise(topic: str, session: SessionContext):
    if not topic.strip():
        yield _waiting_html(), _output_html("💬 Please type a topic first!"), gr.update(), gr.update(visible=False)
        return
    result  = run_summarise(topic, session)
    phases  = build_phases_html(result["phase_understand"], result["phase_plan"], result["phase_execute"])
    content = _error_html(result["error"]) if result["error"] else _output_html(result["output"])
    yield phases, content, _sidebar_html(session.as_sidebar_markdown()), gr.update(visible=False)


def handle_quiz_start(topic: str, session: SessionContext, quiz_state: QuizSession):
    if not topic.strip():
        yield _waiting_html(), _output_html("💬 Please type a topic first!"), gr.update(), gr.update(visible=False), gr.update(), "", "", "", quiz_state
        return
    qs, result = start_quiz(topic, session)
    phases = build_phases_html(result["phase_understand"], result["phase_plan"], result["phase_execute"])
    if result["error"]:
        yield phases, _error_html(result["error"]), _sidebar_html(session.as_sidebar_markdown()), gr.update(visible=False), gr.update(), "", "", "", qs
        return
    q = result["question_dict"]
    yield (
        phases,
        "",
        _sidebar_html(session.as_sidebar_markdown()),
        gr.update(visible=True),
        gr.update(choices=q["options"], value=None),
        _quiz_q_html(q, 1),
        "",
        "",
        qs,
    )


def handle_answer(chosen: str, quiz_state: QuizSession, session: SessionContext):
    if not chosen:
        yield gr.update(), gr.update(), gr.update(), gr.update(), quiz_state
        return
    letter    = chosen.strip()[0].upper()
    qs, result = submit_answer(quiz_state, letter)
    feedback  = _feedback_html(result["is_correct"], result["explanation"])
    if result["quiz_over"]:
        session.add_event(topic=qs.topic, mode="quiz", score=qs.score)
        yield (
            gr.update(value=feedback),
            gr.update(value=""),
            gr.update(choices=[], value=None),
            gr.update(value=_score_html(get_score_text(qs))),
            qs,
        )
    else:
        q     = result["next_question_dict"]
        q_num = qs.current_q_index + 1
        yield (
            gr.update(value=feedback),
            gr.update(value=_quiz_q_html(q, q_num)),
            gr.update(choices=q["options"], value=None),
            gr.update(value=""),
            qs,
        )


def handle_quiz_exit(quiz_state: QuizSession, session: SessionContext):
    if quiz_state.active and quiz_state.topic:
        session.add_event(topic=quiz_state.topic, mode="quiz", score=quiz_state.score)
        quiz_state.active = False
    return gr.update(visible=False), _sidebar_html(session.as_sidebar_markdown()), quiz_state


def handle_clear(session: SessionContext, quiz_state: QuizSession):
    session.clear()
    quiz_state.reset()
    return "", _waiting_html(), "", _sidebar_html(session.as_sidebar_markdown()), gr.update(visible=False), quiz_state


# ── UI ───────────────────────────────────────────────────

def build_ui():
    with gr.Blocks(css=DARK_CSS, title="🧠 KidBrain AI", theme=gr.themes.Base()) as demo:

        session_state = gr.State(SessionContext())
        quiz_state    = gr.State(QuizSession())

        # Header
        gr.HTML(
            f'<div style="background:{GRAD_HEADER}; border-radius:14px; '
            f'padding:22px 28px; margin-bottom:18px; '
            f'border:1px solid #2e3a5c;">'
            f'<h1 style="margin:0; font-size:2rem; color:#e8eaf6; font-weight:800; '
            f'letter-spacing:-0.5px;">🧠 KidBrain AI</h1>'
            f'<p style="margin:6px 0 0; font-size:1rem; color:#a5b4fc;">'
            f'Your friendly AI learning buddy — ask me about <em>anything</em> 🌍</p>'
            f'</div>'
        )

        with gr.Row(equal_height=False):

            # ── Sidebar ─────────────────────────────────
            with gr.Column(scale=1, min_width=230):
                gr.HTML(
                    f'<div style="font-weight:700; font-size:0.88rem; color:#6b7280; '
                    f'letter-spacing:0.08em; text-transform:uppercase; '
                    f'margin-bottom:10px; padding-bottom:6px; '
                    f'border-bottom:1px solid #2e3350;">📚 Today\'s Journey</div>'
                )
                sidebar_out = gr.HTML(
                    value=_sidebar_html("_Nothing explored yet. Pick a topic to get started! 🚀_")
                )
                gr.HTML('<div style="margin-top:14px;"></div>')
                clear_btn = gr.Button("🗑️ Clear Session", variant="secondary", size="sm")

            # ── Main ────────────────────────────────────
            with gr.Column(scale=3):

                topic_input = gr.Textbox(
                    placeholder="e.g. 'volcanoes', 'the water cycle', 'how planes fly'...",
                    label="📝 What do you want to learn about?",
                    lines=2,
                    max_lines=4,
                )

                with gr.Row():
                    explain_btn   = gr.Button("💡 Explain",   variant="primary",   scale=1)
                    summarise_btn = gr.Button("📋 Summarise", variant="primary",   scale=1)
                    quiz_btn      = gr.Button("🎯 Quiz Me!",  variant="secondary", scale=1)

                # Agent Thinking accordion
                with gr.Accordion(
                    label="🤖 Agent Thinking  ·  Understanding → Planning → Executing",
                    open=True,
                ):
                    agent_html = gr.HTML(value=_waiting_html())

                # Main output
                main_output = gr.HTML(value="")

                # Quiz panel
                with gr.Group(visible=False) as quiz_panel:
                    gr.HTML(
                        f'<div style="background:#0d1f17; border:1px solid #34d39944; '
                        f'border-radius:10px; padding:11px 18px; font-size:1.05rem; '
                        f'font-weight:700; color:#34d399; margin-bottom:12px;">🎯 Quiz Time!</div>'
                    )
                    quiz_q_html       = gr.HTML(value="")
                    quiz_radio        = gr.Radio(choices=[], label="Choose your answer:", interactive=True)
                    feedback_html_out = gr.HTML(value="")
                    with gr.Row():
                        submit_btn = gr.Button("✅ Submit Answer", variant="primary")
                        exit_btn   = gr.Button("🚪 Exit Quiz",    variant="stop")
                    score_html_out = gr.HTML(value="")

        # ── Events ──────────────────────────────────────

        explain_btn.click(
            fn=handle_explain,
            inputs=[topic_input, session_state],
            outputs=[agent_html, main_output, sidebar_out, quiz_panel],
        )
        summarise_btn.click(
            fn=handle_summarise,
            inputs=[topic_input, session_state],
            outputs=[agent_html, main_output, sidebar_out, quiz_panel],
        )
        quiz_btn.click(
            fn=handle_quiz_start,
            inputs=[topic_input, session_state, quiz_state],
            outputs=[agent_html, main_output, sidebar_out, quiz_panel,
                     quiz_radio, quiz_q_html, feedback_html_out, score_html_out, quiz_state],
        )
        submit_btn.click(
            fn=handle_answer,
            inputs=[quiz_radio, quiz_state, session_state],
            outputs=[feedback_html_out, quiz_q_html, quiz_radio, score_html_out, quiz_state],
        )
        exit_btn.click(
            fn=handle_quiz_exit,
            inputs=[quiz_state, session_state],
            outputs=[quiz_panel, sidebar_out, quiz_state],
        )
        clear_btn.click(
            fn=handle_clear,
            inputs=[session_state, quiz_state],
            outputs=[topic_input, agent_html, main_output, sidebar_out, quiz_panel, quiz_state],
        )

    return demo


if __name__ == "__main__":
    build_ui().launch( server_port=3000, share=False, show_error=True)