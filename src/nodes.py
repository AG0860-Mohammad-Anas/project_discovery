from datetime import datetime
from functools import lru_cache
import json
import os
from pathlib import Path
import re
from typing import TypeVar

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.types import interrupt
from pydantic import BaseModel

from src.schemas import (
    AnswerEvaluation,
    ClarifyingQuestions,
    CriticVerdict,
    ProfileValidation,
    ProjectBlueprintList,
)
from src.state import MatchmakerState

T = TypeVar("T", bound=BaseModel)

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
        max_tokens=9000,
    )


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return slug or "untitled"


def invoke_structured(schema: type[T], prompt_text: str) -> T:
    """Invoke the LLM in JSON mode to avoid Groq tool_choice failures."""
    schema_json = json.dumps(schema.model_json_schema(), indent=2)
    full_prompt = (
        f"{prompt_text}\n\n"
        f"Respond ONLY with a valid JSON object matching this schema:\n{schema_json}"
    )
    structured_llm = get_llm().with_structured_output(schema, method="json_mode")
    result = structured_llm.invoke(full_prompt)
    if isinstance(result, schema):
        return result
    return schema.model_validate(result)


def validate_profile(state: MatchmakerState) -> dict:
    """Validate and normalize candidate profile fields, catching swaps or gibberish."""
    profile = dict(state["profile"])
    prompt_text = f"""
    You are an input validation guardrail for a software engineering project mentor.
    Inspect this candidate profile for swapped fields, gibberish, or unusable ambiguity:

    - designation (Target Role): {profile.get('designation')!r}
    - target_company (Optional Company): {profile.get('target_company')!r}
    - experience: {profile.get('experience')!r}
    - current_skills: {profile.get('current_skills')!r}
    - extra_notes: {profile.get('extra_notes')!r}

    Rules:
    1. If `designation` and `target_company` appear swapped (e.g., company name in `designation` and role in `target_company`), set `is_valid=True`, provide `corrected_designation` and `corrected_target_company`, and explain the swap in `correction_notes`.
    2. If `designation` is shorthand (e.g., "backend", "ml", "fullstack"), expand it cleanly in `corrected_designation` and note it in `correction_notes`.
    3. Set `is_valid=False` ONLY if `designation` or `experience` is gibberish, nonsensical, or completely unintelligible (e.g., "asdf", "idk", "1234"), and list clear, friendly `issues` telling the user what to fix.
    4. Do NOT require `target_company` — `None` or empty is completely valid.
    """.strip()

    validation = invoke_structured(ProfileValidation, prompt_text)
    warnings: list[str] = []

    if not validation.is_valid:
        error_msg = "; ".join(validation.issues) if validation.issues else (
            "Please provide a valid target role and experience level."
        )
        return {
            "profile": profile,
            "profile_warnings": [],
            "profile_error": error_msg,
        }

    if validation.corrected_designation:
        profile["designation"] = validation.corrected_designation.strip()
    if validation.corrected_target_company is not None:
        profile["target_company"] = validation.corrected_target_company.strip() or None
    if validation.corrected_experience:
        profile["experience"] = validation.corrected_experience.strip()
    if validation.correction_notes:
        warnings.append(validation.correction_notes.strip())

    return {
        "profile": profile,
        "profile_warnings": warnings,
        "profile_error": "",
    }


def research_company(state: MatchmakerState) -> dict:
    """Gather target company (or role-level) engineering context to ground project proposals."""
    profile = state["profile"]
    company = (profile.get("target_company") or "").strip()
    target_label = f"{profile['designation']} candidate targeting {company}" if company else f"{profile['designation']} candidate"
    domain_line = (
        f"1. Core engineering domains, scale challenges, and typical tech stacks at {company}."
        if company
        else f"1. Core engineering domains, scale challenges, and in-demand tech stacks for a {profile['designation']}."
    )

    prompt_text = f"""
    You are a senior engineering recruiter and staff engineer.
    Summarize concise, practical engineering context for a {target_label} (severity: {profile['severity']}).

    Cover:
    {domain_line}
    2. What differentiates a high-signal portfolio project from a generic one for this role.
    3. Concrete technical bar expectations (reliability, latency, evals, testing, observability) appropriate for {profile['experience']} experience.

    Keep it concise and actionable (under 250 words).
    """.strip()

    response = get_llm().invoke(prompt_text)
    return {"company_research": str(response.content)}


def generate_questions(state: MatchmakerState) -> dict:
    """Generate 3 tailored clarifying questions before interrupting."""
    profile = state["profile"]
    company_research = state.get("company_research", "")

    prompt_text = f"""
    You are a senior engineering mentor helping a candidate plan portfolio projects.

    Candidate Profile: {profile}
    Company Context: {company_research}

    Generate exactly 3 sharp, non-redundant clarifying questions to narrow down:
    1. Preferred technical focus area aligned with their skills and target role.
    2. Realistic timeline / weekly bandwidth for building and polishing.
    3. The #1 engineering signal they want the project to prove to a recruiter.
    """.strip()

    result = invoke_structured(ClarifyingQuestions, prompt_text)
    return {"clarifying_questions": result.questions}


def ask_clarifying_questions(state: MatchmakerState) -> dict:
    """Pause for candidate answers without re-running any LLM calls on resume."""
    questions = state["clarifying_questions"]
    feedback = state.get("clarify_feedback", "")

    answer = interrupt({"questions": questions, "feedback": feedback})
    if isinstance(answer, list):
        formatted_round = "\n".join(
            f"Q{i}: {q}\nA{i}: {a}"
            for i, (q, a) in enumerate(zip(questions, answer), start=1)
        )
    else:
        formatted_round = str(answer)

    previous_answer = state.get("user_answer", "").strip()
    combined_answer = (
        f"{previous_answer}\n\nFollow-up:\n{formatted_round}"
        if previous_answer
        else formatted_round
    )

    return {
        "clarifying_questions": questions,
        "user_answer": combined_answer,
    }


def evaluate_answers(state: MatchmakerState) -> dict:
    """Check if user answers are clear enough or need a targeted follow-up."""
    profile = state["profile"]
    questions = state["clarifying_questions"]
    user_answer = state["user_answer"]
    attempts = state.get("clarify_attempts", 0) + 1

    prompt_text = f"""
    You are an engineering mentor evaluating a candidate's answers to clarifying questions.

    Candidate Profile: {profile}
    Questions Asked: {questions}
    Candidate Answers:
    {user_answer}

    Determine if the answers give enough signal (focus area, timeline, and engineering goal) to design 3 strong, tailored projects.
    - If the answers are clear (or mostly clear with minor gaps you can reasonably infer), set `is_clear=True` and write a concise `interpreted_summary` capturing their focus, timeline, and target signal.
    - If the answers are ambiguous, one-word non-answers (e.g., "idk", "anything", "yes", "whatever"), off-topic, or gibberish:
      - Set `is_clear=False`.
      - Write a brief, friendly `feedback_to_user` explaining what was unclear.
      - Provide 1 to 3 concrete `follow_up_questions` with simple example options in parentheses so the user can answer easily.
      - Still provide a best-effort `interpreted_summary` in case we proceed with defaults.
    """.strip()

    evaluation = invoke_structured(AnswerEvaluation, prompt_text)
    updates: dict = {
        "answer_summary": evaluation.interpreted_summary,
        "clarify_feedback": "" if evaluation.is_clear else evaluation.feedback_to_user,
        "clarify_attempts": attempts,
    }
    if not evaluation.is_clear and evaluation.follow_up_questions:
        updates["clarifying_questions"] = evaluation.follow_up_questions[:3]
    return updates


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

    company = (profile.get("target_company") or "").strip()
    target_phrase = f"target company ({company}), target role ({profile['designation']})," if company else f"target role ({profile['designation']})"

    return f"""
    You are a senior engineering mentor. Design 3 high-signal, resume-worthy project blueprints.

    Candidate Profile: {profile}
    Candidate Answers:
    {user_answer}
    {research_section}{feedback_section}
    Requirements:
    - Make each project specific, realistic for the timeline, and tailored to the {target_phrase} and severity level.
    - FREE-TIER ONLY: Every tool, framework, API, database, hosting platform, and CI/CD service in suggested_stack and mvp_checklist MUST be 100% doable on free tiers, open-source tools, or local environments with zero paid subscriptions or credit card charges.
    - If no target company is specified, set target_company to null and do not invent a company.
    - For each project, write `ai_mentor_prompt`: a complete, ready-to-paste prompt the candidate can give to ChatGPT, Claude, or Gemini so the AI understands the project's problem statement, stack, MVP checklist, high-severity scope, and free-tier constraint, and can guide the candidate step-by-step.
    """.strip()


def draft_projects(state: MatchmakerState) -> dict:
    """Draft or revise 3 structured project blueprints."""
    profile = state["profile"]
    user_answer = state.get("answer_summary") or state["user_answer"]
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
    result = invoke_structured(ProjectBlueprintList, prompt_text)

    return {
        "draft_blueprints": [bp.model_dump() for bp in result.projects],
    }


def critic_review(state: MatchmakerState) -> dict:
    """Evaluate the 3 drafted projects against a strict hiring bar."""
    profile = state["profile"]
    user_answer = state.get("answer_summary") or state["user_answer"]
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
    3. Strong enough for the target role (and target company, if specified) and severity level.
    4. Backed by concrete, measurable resume bullets and a detailed `ai_mentor_prompt` for ChatGPT/Claude/Gemini.
    5. 100% Free-Tier Feasible (reject any project that requires paid APIs, paid cloud hosting, or paid services).

    Set passed=True only if all 3 projects meet a high hiring bar. Otherwise set passed=False and give sharp, actionable feedback on what to fix.
    """.strip()

    verdict = invoke_structured(CriticVerdict, prompt_text)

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
    company = (profile.get("target_company") or "").strip()
    title_target = f"{company} ({profile['designation']})" if company else profile["designation"]

    lines = [
        f"# Project Blueprints for {title_target}",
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
            "### Prompt for ChatGPT / Claude / Gemini",
            "```text",
            bp.get("ai_mentor_prompt", ""),
            "```",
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
    role_slug = _slugify(profile["designation"])
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if company:
        company_slug = _slugify(company)
        filename = f"{company_slug}_{role_slug}_{timestamp}.md"
    else:
        filename = f"{role_slug}_{timestamp}.md"
    output_path = output_dir / filename
    output_path.write_text(markdown_text, encoding="utf-8")

    return {
        "final_markdown": markdown_text,
        "output_path": str(output_path),
    }
