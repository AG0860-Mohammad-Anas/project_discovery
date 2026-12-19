from datetime import datetime
from functools import lru_cache
import os
from pathlib import Path
import re

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.types import interrupt

from src.schemas import ClarifyingQuestions, CriticVerdict, ProjectBlueprintList
from src.state import MatchmakerState

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@lru_cache(maxsize=1)
def get_llm() -> ChatGroq:
    """Lazily initialize and cache the Groq chat model."""
    load_dotenv()
    groq_api_key = os.environ.get("GROQ_API_KEY")
    if not groq_api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Add it to your .env file or environment variables."
        )
    return ChatGroq(
        model="openai/gpt-oss-120b",
        api_key=groq_api_key,
        temperature=0.4,
        max_retries=2,
    )


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return slug or "untitled"


def research_company(state: MatchmakerState) -> dict:
    """Gather target company engineering context to ground project proposals."""
    profile = state["profile"]
    prompt_text = f"""
    You are a senior engineering recruiter and staff engineer.
    Summarize concise, practical engineering context for a {profile['designation']} candidate targeting {profile['target_company']} (severity: {profile['severity']}).

    Cover:
    1. Core engineering domains, scale challenges, and typical tech stacks at {profile['target_company']}.
    2. What differentiates a high-signal portfolio project from a generic one for this role.
    3. Concrete technical bar expectations (reliability, latency, evals, testing, observability) appropriate for {profile['experience']} experience.

    Keep it concise and actionable (under 250 words).
    """.strip()

    response = get_llm().invoke(prompt_text)
    return {"company_research": str(response.content)}


def ask_clarifying_questions(state: MatchmakerState) -> dict:
    """Generate tailored clarifying questions and pause for candidate answers."""
    profile = state["profile"]
    company_research = state.get("company_research", "")

    prompt_text = f"""
    You are a senior engineering mentor helping a candidate plan portfolio projects.

    Candidate Profile: {profile}
    Company Context: {company_research}

    Generate exactly 3 sharp, non-redundant clarifying questions to narrow down:
    1. Preferred technical focus area aligned with their skills and target company.
    2. Realistic timeline / weekly bandwidth for building and polishing.
    3. The #1 engineering signal they want the project to prove to a recruiter.
    """.strip()

    questions_llm = get_llm().with_structured_output(ClarifyingQuestions)
    result = questions_llm.invoke(prompt_text)
    questions = result.questions

    answer = interrupt({"questions": questions})
    if isinstance(answer, list):
        formatted_answer = "\n".join(
            f"Q{i}: {q}\nA{i}: {a}"
            for i, (q, a) in enumerate(zip(questions, answer), start=1)
        )
    else:
        formatted_answer = str(answer)

    return {
        "clarifying_questions": questions,
        "user_answer": formatted_answer,
    }


def build_draft_prompt(
    profile: dict,
    user_answer: str,
    company_research: str = "",
    previous_blueprints: list[dict] | None = None,
    critic_feedback: str = "",
) -> str:
    """Build the prompt for drafting or revising 3 project blueprints."""
    research_section = (
        f"\n    Company & Role Research:\n    {company_research}\n"
        if company_research
        else ""
    )

    feedback_section = ""
    if critic_feedback and critic_feedback != "APPROVED":
        feedback_section = f"""
    Previous Drafts to Revise (keep what works, fix every issue noted below):
    {previous_blueprints}

    Previous Critic Feedback (Fix these issues in your revised drafts):
    {critic_feedback}
    """

    return f"""
    You are a senior engineering mentor. Design 3 high-signal, resume-worthy project blueprints.

    Candidate Profile: {profile}
    Candidate Answers:
    {user_answer}
    {research_section}{feedback_section}
    Make each project specific, realistic for the timeline, and tailored to the target company and severity level.
    """.strip()


def draft_projects(state: MatchmakerState) -> dict:
    """Draft or revise 3 structured project blueprints."""
    profile = state["profile"]
    user_answer = state["user_answer"]
    company_research = state.get("company_research", "")
    previous_blueprints = state.get("draft_blueprints")
    critic_feedback = state.get("critic_feedback", "")

    prompt_text = build_draft_prompt(
        profile=profile,
        user_answer=user_answer,
        company_research=company_research,
        previous_blueprints=previous_blueprints,
        critic_feedback=critic_feedback,
    )
    architect_llm = get_llm().with_structured_output(ProjectBlueprintList)
    result = architect_llm.invoke(prompt_text)

    return {
        "draft_blueprints": [bp.model_dump() for bp in result.projects],
    }


def critic_review(state: MatchmakerState) -> dict:
    """Evaluate the 3 drafted projects against a strict hiring bar."""
    profile = state["profile"]
    user_answer = state["user_answer"]
    company_research = state.get("company_research", "")
    blueprints = state["draft_blueprints"]

    prompt_text = f"""
    You are a tough hiring bar-raiser reviewing 3 proposed portfolio projects for a candidate.

    Candidate Profile: {profile}
    Company Context: {company_research}
    Candidate Answers:
    {user_answer}
    Proposed Projects: {blueprints}

    Evaluate whether ALL 3 projects are:
    1. Non-generic (reject cliché tutorial ideas like basic chatbots, todo apps, or simple CRUD wrappers).
    2. Realistic for the candidate's stated timeline.
    3. Strong enough for the target company and severity level.
    4. Backed by concrete, measurable resume bullets.

    Set passed=True only if all 3 projects meet a high hiring bar. Otherwise set passed=False and give sharp, actionable feedback on what to fix.
    """.strip()

    critic_llm = get_llm().with_structured_output(CriticVerdict)
    verdict = critic_llm.invoke(prompt_text)

    return {
        "critic_feedback": "APPROVED" if verdict.passed else verdict.feedback,
        "revision_count": state.get("revision_count", 0) + 1,
    }


def export_markdown(state: MatchmakerState) -> dict:
    """Render the final blueprints to Markdown and save under outputs/."""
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

    output_dir = PROJECT_ROOT / "outputs"
    output_dir.mkdir(exist_ok=True)
    company_slug = _slugify(profile["target_company"])
    role_slug = _slugify(profile["designation"])
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"{company_slug}_{role_slug}_{timestamp}.md"
    output_path.write_text(markdown_text, encoding="utf-8")

    return {
        "final_markdown": markdown_text,
        "output_path": str(output_path),
    }
