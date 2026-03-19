# 🧠 KidBrain AI

> Agentic AI learning assistant for children — built with `uv`, `Gradio`, `OpenAI` client, and a Hugging Face hosted model.

---

## ⚡ Quick Start

### 1. Prerequisites
- Python 3.11+
- [`uv`](https://github.com/astral-sh/uv) installed globally
  ```bash
  pip install uv
  ```
- A free [Hugging Face account](https://huggingface.co) with an API token

---

### 2. Clone / Navigate to the project
```bash
cd "C:\Users\PIXCEL INDIA\Desktop\code\Ai bronze"
```

---

### 3. Initialise the project with uv
```bash
uv sync
```
This reads `pyproject.toml` and creates a `.venv` automatically.

---

### 4. Set up your environment variables
```bash
copy .env.example .env
```
Open `.env` and fill in:
```
HF_API_KEY=hf_your_actual_token_here
HF_BASE_URL=https://api-inference.huggingface.co/v1
HF_MODEL=mistralai/Mistral-7B-Instruct-v0.3
```

> **Getting your HF token:**
> 1. Go to https://huggingface.co/settings/tokens
> 2. Click **New token** → Role: **Read** (free tier is fine)
> 3. Copy the token into `.env`

---

### 5. Run the app
```bash
uv run python app.py
```
Open your browser at **http://localhost:7860**

---

## 🗂️ Project Structure

```
Ai bronze/
├── app.py               # Gradio UI + all event handlers
├── agent.py             # Agentic core: understand → plan → execute
├── prompts.py           # All LLM prompt templates
├── context_manager.py   # In-session memory tracker
├── modes/
│   ├── explain.py       # Explain pipeline
│   ├── summarise.py     # Summarise pipeline
│   └── quiz.py          # Stateful quiz session manager
├── pyproject.toml       # uv project config
├── .env.example         # Environment variable template
├── .env                 # Your actual keys (never commit this!)
└── idea.md              # Project blueprint
```

---

## 🤖 How the Agentic Loop Works

Every action goes through three visible phases shown in the **Agent Thinking** panel:

| Phase | What happens |
|-------|-------------|
| 🔍 **Understanding** | The agent parses your input, extracts the topic, and notes what you've already learned this session |
| 📋 **Planning** | The agent selects the right mode and prepares the prompt strategy |
| ⚙️ **Executing** | The LLM is called and the result is returned |

---

## 🔄 Recommended Models (HF)

| Model | Speed | Quality | Notes |
|-------|-------|---------|-------|
| `mistralai/Mistral-7B-Instruct-v0.3` | ⚡ Fast | ✅ Good | Best default |
| `HuggingFaceH4/zephyr-7b-beta` | ⚡ Fast | ✅ Good | Good instruction following |
| `Qwen/Qwen2.5-72B-Instruct` | 🐢 Slower | 🌟 Excellent | Best quality, may hit rate limits |

---

## 🛠️ Troubleshooting

| Issue | Fix |
|-------|-----|
| `401 Unauthorized` | Check your `HF_API_KEY` in `.env` |
| `Model not found` | Ensure the model name in `HF_MODEL` is exact |
| `JSONDecodeError` in quiz | The model didn't return clean JSON — try a stronger model |
| Gradio won't open | Try `http://127.0.0.1:7860` instead |
