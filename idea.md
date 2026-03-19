# 🧠 KidBrain AI — Agentic Learning Assistant for Children

> **Project Path:** `C:\Users\PIXCEL INDIA\Desktop\code\Ai bronze`

---

## 💡 Concept Overview

A simple agentic AI tutor for children that takes any topic as input and lets the child choose *how* they want to learn it — through explanation, summarisation, or a quiz. The system visibly demonstrates agentic behaviour by showing its internal thought process: **Understanding → Planning → Execution**.

---

## 🎯 Core Features

### 1. Input
- Child types any topic or pastes a paragraph (e.g. *"black holes"*, *"the water cycle"*)
- Session context is maintained throughout — previous topics and answers inform future responses

### 2. Three Learning Modes

| Mode | Behaviour |
|------|-----------|
| **Explain** | Explains the topic in plain English a 10-year-old can understand — no jargon, short sentences, fun analogies |
| **Summarise** | Returns exactly 5 bullet points covering the key ideas |
| **Quiz** | Starts a 3-question MCQ session with increasing difficulty (Easy → Medium → Hard), loops until the child clicks **Exit** |

### 3. Agentic Phase Display
Every response is preceded by a visible agent thought panel:
- 🔍 **Understanding** — what the AI thinks the child is asking
- 📋 **Planning** — which mode was chosen and how it will respond
- ⚙️ **Execution** — the actual output

This makes the "agentic" nature transparent and educational in itself.

### 4. Session Context
- The app remembers all topics explored, quiz scores, and chosen modes in the current session
- Context is passed into each prompt so the AI can say things like *"You already learned about black holes — this connects to that!"*

---

## 🛠️ Tech Stack

| Layer | Tool |
|-------|------|
| **Package manager** | `uv` |
| **UI / Interface** | `Gradio` |
| **LLM API** | `OpenAI` (ChatCompletion class) |
| **Model** | Hugging Face hosted model via OpenAI-compatible endpoint |
| **Language** | Python 3.11+ |

---

## 🗂️ Planned Project Structure

```
Ai bronze/
│
├── app.py                  # Gradio UI + session state management
├── agent.py                # Agentic loop: understand → plan → execute
├── modes/
│   ├── explain.py          # Explain mode prompt logic
│   ├── summarise.py        # Summarise mode prompt logic
│   └── quiz.py             # Quiz mode — MCQ generation + loop
├── context_manager.py      # Session history tracker
├── prompts.py              # All system/user prompt templates
├── pyproject.toml          # uv project config
└── idea.md                 # This file
└── .env
└── .env.example
```

---

## 🔄 Step-by-Step Execution Plan

### Step 1 — Project Scaffolding
- Initialise project with `uv init`
- Add dependencies: `gradio`, `openai`, `python-dotenv`
- Set up `.env` for the Hugging Face API key + model endpoint

### Step 2 — OpenAI Client Setup (HF Backend)
- Configure the `openai.OpenAI` client to point to the Hugging Face Inference API endpoint
- Pick a suitable instruction-following model (e.g. `mistralai/Mixtral-8x7B-Instruct` or `HuggingFaceH4/zephyr-7b-beta`)
- Test a basic ChatCompletion call

### Step 3 — Prompt Templates (`prompts.py`)
- Write system + user prompt templates for each mode
- Explain prompt: instructs the model to speak like a friendly teacher to a 10-year-old
- Summarise prompt: strictly returns 5 bullet points, no extra text
- Quiz prompt: generates 3 MCQs with clearly labelled difficulty, structured as parseable JSON

### Step 4 — Agentic Core (`agent.py`)
- `understand(input)` — classifies the input, extracts the topic, notes session history
- `plan(mode, topic)` — selects the right prompt template, prepares context
- `execute(plan)` — calls the LLM, returns structured output
- Each phase returns a human-readable string shown in the UI

### Step 5 — Mode Logic (`modes/`)
- **explain.py** — single LLM call, returns plain text
- **summarise.py** — single LLM call, parses and returns 5 bullets
- **quiz.py** — stateful loop: generates Q1 (easy), waits for answer, generates Q2 (medium), waits, generates Q3 (hard), shows score; **Exit** button breaks the loop at any point

### Step 6 — Session Context (`context_manager.py`)
- A simple in-memory list of `{topic, mode, timestamp, score}` dicts
- Injected as a short summary string into every prompt so the model has continuity
- Displayed as a sidebar "What you've explored today" panel in the UI

### Step 7 — Gradio UI (`app.py`)
- Text input box for topic entry
- Three buttons: **Explain** | **Summarise** | **Quiz**
- Collapsible "Agent Thinking" panel showing the 3 phases
- Main output area for the response
- Quiz sub-panel with MCQ options (radio buttons) + **Next** / **Exit** buttons
- Session history sidebar

### Step 8 — Polish & Testing
- Test with a range of topics a child might actually ask
- Ensure quiz loop exits cleanly
- Validate that session context improves subsequent responses
- Check that difficulty actually increases across the 3 quiz questions

---

## 🚀 How It Will Feel to Use

1. Child types: *"Tell me about volcanoes"*
2. Agent panel flashes:
   - 🔍 *Understanding: Child wants to learn about volcanoes. No prior context on this topic.*
   - 📋 *Planning: User selected Explain. Will use child-friendly tone with analogies.*
   - ⚙️ *Executing: Calling model...*
3. Output appears in friendly, simple language
4. Child clicks **Quiz** → 3 MCQs appear one by one, score shown at the end
5. Everything is remembered for the session

---

## ✅ Ready to Review

Let me know once you've gone through this and I'll begin implementation!
