import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.types import interrupt
from src.schemas import ProjectBlueprintList
from src.state import MatchmakerState

load_dotenv()
groq_api_key = os.environ.get("GROQ_API_KEY")

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=groq_api_key,
    temperature=0.4,
    max_retries=2,
)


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


def build_draft_prompt(profile: dict, user_answer: str) -> str:
    return f"""
    You are a senior engineering mentor. Design 3 high-signal, resume-worthy project blueprints.

    Candidate Profile: {profile}
    Candidate Answers: {user_answer}

    Make each project specific, realistic for the timeline, and tailored to the target company and severity level.
    """.strip()


def draft_projects(state: MatchmakerState) -> dict:
    profile = state["profile"]
    user_answer = state["user_answer"]

    structured_llm = llm.with_structured_output(ProjectBlueprintList)
    prompt_text = build_draft_prompt(profile, user_answer)

    result = structured_llm.invoke(prompt_text)
    return {
        "draft_blueprints": [bp.model_dump() for bp in result.projects],
    }