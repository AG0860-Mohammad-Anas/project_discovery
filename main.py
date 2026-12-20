from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from src.graphs import should_revise
from src.nodes import (
    critic_review,
    draft_projects,
    evaluate_answers,
    export_markdown,
    generate_questions,
    research_company,
    validate_profile,
)
from src.schemas import CandidateProfile

app = FastAPI(title="Project Discovery", version="0.1.0")
INDEX_HTML_PATH = Path(__file__).resolve().parent / "src" / "index.html"


class StartRequest(BaseModel):
    target_company: str | None = None
    designation: str
    experience: str
    severity: str = "high"
    current_skills: list[str] = Field(default_factory=list)
    extra_notes: str | None = None


class AnswerRequest(BaseModel):
    state: dict[str, Any]
    answers: list[str]


@app.get("/", response_class=HTMLResponse)
def serve_home() -> HTMLResponse:
    if not INDEX_HTML_PATH.exists():
        raise HTTPException(status_code=404, detail="Frontend template not found.")
    return HTMLResponse(content=INDEX_HTML_PATH.read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/start")
def start_discovery(payload: StartRequest) -> dict[str, Any]:
    try:
        profile = CandidateProfile(
            target_company=payload.target_company,
            designation=payload.designation,
            experience=payload.experience,
            severity=payload.severity.lower(),  # type: ignore[arg-type]
            current_skills=payload.current_skills,
            extra_notes=payload.extra_notes.strip() if payload.extra_notes else None,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    state: dict[str, Any] = {
        "profile": profile.model_dump(),
        "revision_count": 0,
        "clarify_attempts": 0,
    }

    try:
        state.update(validate_profile(state))
        if state.get("profile_error"):
            return {"status": "error", "error": state["profile_error"]}

        state.update(research_company(state))
        state.update(generate_questions(state))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to start discovery: {exc}") from exc

    return {
        "status": "clarify",
        "state": state,
        "questions": state["clarifying_questions"],
        "feedback": "",
        "warnings": state.get("profile_warnings", []),
        "company_research": state.get("company_research", ""),
    }


@app.post("/api/answer")
def submit_answers(payload: AnswerRequest) -> dict[str, Any]:
    state = dict(payload.state)
    questions = state.get("clarifying_questions", [])
    answers = [a.strip() for a in payload.answers]

    if not answers or any(not a for a in answers):
        raise HTTPException(status_code=400, detail="Please answer all clarifying questions.")

    formatted_round = "\n".join(
        f"Q{i}: {q}\nA{i}: {a}"
        for i, (q, a) in enumerate(zip(questions, answers), start=1)
    )
    previous_answer = str(state.get("user_answer", "")).strip()
    state["user_answer"] = (
        f"{previous_answer}\n\nFollow-up:\n{formatted_round}"
        if previous_answer
        else formatted_round
    )

    try:
        state.update(evaluate_answers(state))
        if state.get("clarify_feedback") and state.get("clarify_attempts", 0) < 2:
            return {
                "status": "clarify",
                "state": state,
                "questions": state["clarifying_questions"],
                "feedback": state["clarify_feedback"],
            }

        while True:
            state.update(draft_projects(state))
            state.update(critic_review(state))
            if should_revise(state) == "export":
                break

        state.update(export_markdown(state))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to generate blueprints: {exc}") from exc

    return {
        "status": "complete",
        "state": state,
        "result": state,
    }
