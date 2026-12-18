from langgraph.types import Command
from src.schemas import CandidateProfile
from src.graphs import build_graph

graph = build_graph()
config = {"configurable":{"thread_id": "run-1"}}

profile = CandidateProfile(
    experience="0-1 years / 2026 grad",
    designation="Software Engineer",
    target_company="Google",
    severity="high",
    current_skills=["Python", "Java", "Spring Boot", "LangGraph"],
)

first_result = graph.invoke(
    {"profile":profile.model_dump(), "revision_count":0},
    config=config
)

questions = first_result["__interrupt__"][0].value["questions"]
print("\n--- Clarifying Questions ---")
for i, q in enumerate(questions, start=1):
    print(f"{i}. {q}")

user_reply = input("\nYour answers: ")

final_result = graph.invoke(Command(resume=user_reply), config=config)
print("\n--- Final State ---")
print(final_result)
