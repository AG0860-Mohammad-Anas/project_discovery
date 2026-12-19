from uuid import uuid4

from langgraph.types import Command
from pydantic import ValidationError

from src.graphs import build_graph
from src.schemas import CandidateProfile


def prompt_with_default(label: str, default: str) -> str:
    value = input(f"{label} [{default}]: ").strip()
    return value or default


def collect_profile() -> CandidateProfile:
    print("=== Project Discovery: Candidate Profile ===")
    while True:
        target_company = input("Target company (optional, e.g., Google — press Enter to skip): ").strip() or None
        designation = prompt_with_default("Target role / designation (e.g., Backend Engineer)", "Software Engineer")
        experience = prompt_with_default("Experience level (e.g., 0-1 years / 2026 grad)", "0-1 years / 2026 grad")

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

        try:
            return CandidateProfile(
                experience=experience,
                designation=designation,
                target_company=target_company,
                severity=severity,
                current_skills=current_skills,
                extra_notes=extra_notes,
            )
        except ValidationError as exc:
            print(f"\nInvalid profile input: {exc.errors()[0]['msg']} Please try again.\n")


def main() -> None:
    profile = collect_profile()
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid4())}}

    target_label = profile.target_company or profile.designation
    print(f"\nValidating profile, researching {target_label}, and preparing questions...")
    result = graph.invoke(
        {"profile": profile.model_dump(), "revision_count": 0, "clarify_attempts": 0},
        config=config,
    )

    if result.get("profile_error"):
        print(f"\nProfile Error: {result['profile_error']}")
        return

    for warning in result.get("profile_warnings", []):
        print(f"\n[Note] {warning}")

    while "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        if payload.get("feedback"):
            print(f"\n[Clarification Needed] {payload['feedback']}")

        questions = payload["questions"]
        print("\n--- Clarifying Questions ---")
        answers: list[str] = []
        for i, q in enumerate(questions, start=1):
            print(f"\n{i}. {q}")
            ans = ""
            while not ans:
                ans = input("Your answer: ").strip()
                if not ans:
                    print("Please enter an answer (even a short preference helps).")
            answers.append(ans)

        print("\nEvaluating answers and drafting project blueprints...")
        result = graph.invoke(Command(resume=answers), config=config)

    print("\n--- Complete ---")
    print(f"Critic Status: {result.get('critic_feedback', 'N/A')}")
    print(f"Revisions: {result.get('revision_count', 0)}")
    print("Projects:")
    for i, bp in enumerate(result.get("draft_blueprints", []), start=1):
        print(f"  {i}. {bp['title']}")
    print(f"Suggested filename: {result.get('output_path')}")
    print("\n--- Markdown Output ---\n")
    print(result.get("final_markdown", ""))


if __name__ == "__main__":
    main()
