from uuid import uuid4

from langgraph.types import Command

from src.graphs import build_graph
from src.schemas import CandidateProfile


def prompt_with_default(label: str, default: str) -> str:
    value = input(f"{label} [{default}]: ").strip()
    return value or default


def collect_profile() -> CandidateProfile:
    print("=== Project Discovery: Candidate Profile ===")
    target_company = prompt_with_default("Target company", "Google")
    designation = prompt_with_default("Target role / designation", "Software Engineer")
    experience = prompt_with_default("Experience level", "0-1 years / 2026 grad")

    while True:
        severity = prompt_with_default("Severity (low / medium / high)", "high").lower()
        if severity in {"low", "medium", "high"}:
            break
        print("Please enter 'low', 'medium', or 'high'.")

    skills_raw = prompt_with_default(
        "Current skills (comma-separated)",
        "Python, Java, Spring Boot, LangGraph",
    )
    current_skills = [s.strip() for s in skills_raw.split(",") if s.strip()]
    extra_notes = input("Extra notes (optional): ").strip() or None

    return CandidateProfile(
        experience=experience,
        designation=designation,
        target_company=target_company,
        severity=severity,
        current_skills=current_skills,
        extra_notes=extra_notes,
    )


def main() -> None:
    profile = collect_profile()
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid4())}}

    print(f"\nResearching {profile.target_company} and preparing clarifying questions...")
    first_result = graph.invoke(
        {"profile": profile.model_dump(), "revision_count": 0},
        config=config,
    )

    questions = first_result["__interrupt__"][0].value["questions"]
    print("\n--- Clarifying Questions ---")
    answers: list[str] = []
    for i, q in enumerate(questions, start=1):
        print(f"\n{i}. {q}")
        answers.append(input("Your answer: ").strip())

    print("\nDrafting and reviewing project blueprints...")
    final_result = graph.invoke(Command(resume=answers), config=config)

    print("\n--- Complete ---")
    print(f"Critic Status: {final_result.get('critic_feedback', 'N/A')}")
    print(f"Revisions: {final_result.get('revision_count', 0)}")
    print("Projects:")
    for i, bp in enumerate(final_result.get("draft_blueprints", []), start=1):
        print(f"  {i}. {bp['title']}")
    print(f"Saved to: {final_result.get('output_path')}")


if __name__ == "__main__":
    main()
