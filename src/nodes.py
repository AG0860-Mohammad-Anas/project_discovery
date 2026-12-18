from langgraph.types import interrupt
from src.state import MatchmakerState

def ask_clarifying_questions(state:MatchmakerState) -> dict:
    profile = state['profile']
    questions = [
    f"For your {profile['designation']} goal at {profile['target_company']}, do you want to focus more on backend/distributed systems or AI/agentic workflows?",
    "How many weeks can you realistically spend building and polishing this project?",
    "What is the #1 skill you want this project to prove to a recruiter (e.g., system design, reliability/evals, AI Agents Orchestration or full-stack execution)?",
    ]
    answer = interrupt({"questions":questions})
    return{
        "clarifying_questions" : questions,
        "user_answer": str(answer),
    }