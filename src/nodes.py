import os
from dotenv import load_dotenv
from pathlib import Path
from langchain_groq import ChatGroq
from langgraph.types import interrupt
from src.schemas import CriticVerdict, ProjectBlueprintList
from src.state import MatchmakerState

load_dotenv()
groq_api_key = os.environ.get("GROQ_API_KEY")

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=groq_api_key,
    temperature=0.4,
    max_retries=2,
)

architect_llm = llm.with_structured_output(ProjectBlueprintList)
critic_llm = llm.with_structured_output(CriticVerdict)


def ask_clarifying_questions(state: MatchmakerState) -> dict:
    profile = state["profile"]
    questions = [
        f"For your {profile['designation']} goal at {profile['target_company']}, do you want to focus more on backend/distributed systems or AI/agentic workflows?",
        "How many weeks can you realistically spend building and polishing this project?",
        "What is the #1 skill you want this project to prove to a recruiter (e.g., system design, reliability/evals, AI Agents Orchestration or full-stack execution)?",
    ]
    answer = interrupt({"questions": questions})
    return {
        "clarifying_questions": questions,
        "user_answer": str(answer),
    }


def build_draft_prompt(profile: dict, user_answer: str, critic_feedback: str = "") -> str:
    feedback_section = ""
    if critic_feedback and critic_feedback != "APPROVED":
        feedback_section = f"""
    Previous Critic Feedback (Fix these issues in your new drafts):
    {critic_feedback}
    """

    return f"""
    You are a senior engineering mentor. Design 3 high-signal, resume-worthy project blueprints.

    Candidate Profile: {profile}
    Candidate Answers: {user_answer}
    {feedback_section}
    Make each project specific, realistic for the timeline, and tailored to the target company and severity level.
    """.strip()


def draft_projects(state: MatchmakerState) -> dict:
    profile = state["profile"]
    user_answer = state["user_answer"]
    critic_feedback = state.get("critic_feedback", "")

    prompt_text = build_draft_prompt(profile, user_answer, critic_feedback)
    result = architect_llm.invoke(prompt_text)

    return {
        "draft_blueprints": [bp.model_dump() for bp in result.projects],
    }


def critic_review(state: MatchmakerState) -> dict:
    profile = state["profile"]
    user_answer = state["user_answer"]
    blueprints = state["draft_blueprints"]

    prompt_text = f"""
    You are a tough hiring bar-raiser reviewing 3 proposed portfolio projects for a candidate.

    Candidate Profile: {profile}
    Candidate Answers: {user_answer}
    Proposed Projects: {blueprints}

    Evaluate whether ALL 3 projects are:
    1. Non-generic (reject cliché tutorial ideas like basic chatbots, todo apps, or simple CRUD wrappers).
    2. Realistic for the candidate's stated timeline.
    3. Strong enough for the target company and severity level.
    4. Backed by concrete, measurable resume bullets.

    Set passed=True only if all 3 projects meet a high hiring bar. Otherwise set passed=False and give sharp, actionable feedback on what to fix.
    """.strip()

    verdict = critic_llm.invoke(prompt_text)

    return {
        "critic_feedback": "APPROVED" if verdict.passed else verdict.feedback,
        "revision_count": state.get("revision_count", 0) + 1,
    }


def export_markdown(state: MatchmakerState) -> dict:
    profile = state["profile"]
    blueprints = state["draft_blueprints"]
    feedback = state.get("critic_feedback", "")
    revisions = state.get("revision_count", 0)

    lines = [
        f"# Project Blueprints for {profile['target_company']} ({profile['designation']})",
        "",
        f"**Severity:** `{profile['severity']}` | **Revisions:** `{revisions}` | **Critic Status:** {'APPROVED' if feedback == 'APPROVED' else 'NEEDS POLISH'}",
        "",
        "---",
        "",
    ]

    for i, bp in enumerate(blueprints, start=1):
        lines.extend([
            f"## {i}. {bp['title']}",
            "",
            f"**Problem Statement:** {bp['problem_statement']}",
            "",
            f"**Suggested Stack:** {', '.join(bp['suggested_stack'])}",
            "",
            "### MVP Checklist",
            *[f"- [ ] {item}" for item in bp["mvp_checklist"]],
            "",
            "### High-Severity Scope",
            *[f"- {item}" for item in bp["high_severity_scope"]],
            "",
            f"> **Resume Bullet:** {bp['resume_bullet']}",
            "",
            "---",
            "",
        ])

    if feedback and feedback != "APPROVED":
        lines.extend([
            "## Critic Notes (Final Pass)",
            "",
            feedback,
            "",
        ])

    markdown_text = "\n".join(lines)

    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)
    safe_company = profile["target_company"].lower().replace(" ", "_")
    output_path = output_dir / f"{safe_company}_blueprints.md"
    output_path.write_text(markdown_text, encoding="utf-8")

    return {"final_markdown": markdown_text}