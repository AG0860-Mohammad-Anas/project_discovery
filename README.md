# Project Discovery

An AI-powered **engineering portfolio project mentor** built with **LangGraph**, **Groq**, and **FastAPI** (deployable on **Vercel**).

Instead of spitting out generic tutorial ideas ("chat with a PDF", "todo app"), Project Discovery validates your profile, asks targeted clarifying questions, runs a strict hiring bar-raiser critic loop, and generates **3 free-tier, resume-worthy project blueprints**—complete with MVP checklists, high-severity engineering goals, resume bullets, and ready-to-paste prompts for ChatGPT, Claude, or Gemini.

---

## Features

- **Input Guardrails & Auto-Normalization:** Detects swapped fields (e.g., company name in the role field), shorthand roles, or gibberish before running expensive LLM calls.
- **Role-First (Optional Company):** Target a specific company (e.g., Google, Stripe) or leave it blank to focus purely on your target role.
- **Ambiguous-Answer Follow-Ups:** Evaluates your answers to clarifying questions and asks concrete follow-ups if responses are too vague.
- **Critic Revision Loop:** A hiring bar-raiser critic reviews all 3 blueprints against non-generic quality, timeline realism, and measurable impact—revising up to 2 passes if needed.
- **100% Free-Tier Constraint:** Every suggested stack, database, API, and hosting option must be achievable on free tiers or open-source/local tools with zero paid plans.
- **AI Mentor Prompts + Markdown Export:** Every project includes a tailored prompt to paste into ChatGPT, Claude, or Gemini for step-by-step build guidance, with one-click Markdown download.

---

## Workflow

```text
START
  │
  ▼
validate_profile ──(invalid)──► END
  │
  ▼
research_company (or target role)
  │
  ▼
generate_questions ──► clarify (interrupt) ──► evaluate_answers
                          ▲                         │
                          └──(ambiguous, < 2 tries)─┘
                                                    │
                                                    ▼
                                             draft_projects ◄──┐
                                                    │          │
                                                    ▼          │ (needs revision,
                                                 critic ───────┘  < 2 passes)
                                                    │
                                                    ▼
                                             export_markdown ──► END
```

---

## Local Setup

### 1. Clone & Install
Using `uv` (recommended):
```bash
uv sync
```

Or using `pip`:
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment
Create a `.env` file in the project root:
```env
GROQ_API_KEY=your_groq_api_key_here
```

### 3. Run the App
**Web UI (FastAPI):**
```bash
uv run uvicorn main:app --reload
```
Then open [http://127.0.0.1:8000](http://127.0.0.1:8000).

**CLI:**
```bash
uv run python -m src.cli
```

---

## Deploy on Vercel (Free)

1. Push this repository to GitHub (make sure `.env` is not committed).
2. Go to [vercel.com](https://vercel.com) → **Add New Project** → import your repository.
3. Under **Environment Variables**, add:
   - `GROQ_API_KEY` = `your_groq_api_key_here`
4. Click **Deploy** (Vercel automatically detects `app` in `main.py` and installs `requirements.txt`).

---

## Project Structure

- `main.py` — FastAPI entrypoint exporting `app` for Vercel (`/`, `/api/start`, `/api/answer`)
- `src/index.html` — Single-page HTML/CSS/JS frontend
- `src/cli.py` — Interactive CLI runner
- `src/graphs.py` — LangGraph `StateGraph` definition and conditional routing
- `src/nodes.py` — Validation, research, question generation, drafting, critic, and Markdown export nodes
- `src/schemas.py` — Pydantic models and field validators
- `src/state.py` — `MatchmakerState` definition
