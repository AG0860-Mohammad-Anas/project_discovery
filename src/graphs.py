from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from src.nodes import (
    ask_clarifying_questions,
    critic_review,
    draft_projects,
    evaluate_answers,
    export_markdown,
    generate_questions,
    research_company,
    validate_profile,
)
from src.state import MatchmakerState


def should_proceed_after_validation(state: MatchmakerState) -> str:
    if state.get("profile_error"):
        return "invalid"
    return "research_company"


def should_reclarify(state: MatchmakerState) -> str:
    if state.get("clarify_feedback") and state.get("clarify_attempts", 0) < 2:
        return "clarify"
    return "draft_projects"


def should_revise(state: MatchmakerState) -> str:
    if state.get("critic_feedback") == "APPROVED" or state.get("revision_count", 0) >= 2:
        return "export"
    return "draft_projects"


def build_graph():
    builder = StateGraph(MatchmakerState)

    builder.add_node("validate_profile", validate_profile)
    builder.add_node("research_company", research_company)
    builder.add_node("generate_questions", generate_questions)
    builder.add_node("clarify", ask_clarifying_questions)
    builder.add_node("evaluate_answers", evaluate_answers)
    builder.add_node("draft_projects", draft_projects)
    builder.add_node("critic", critic_review)
    builder.add_node("export", export_markdown)

    builder.add_edge(START, "validate_profile")
    builder.add_conditional_edges(
        "validate_profile",
        should_proceed_after_validation,
        {
            "invalid": END,
            "research_company": "research_company",
        },
    )
    builder.add_edge("research_company", "generate_questions")
    builder.add_edge("generate_questions", "clarify")
    builder.add_edge("clarify", "evaluate_answers")
    builder.add_conditional_edges(
        "evaluate_answers",
        should_reclarify,
        {
            "clarify": "clarify",
            "draft_projects": "draft_projects",
        },
    )
    builder.add_edge("draft_projects", "critic")
    builder.add_conditional_edges(
        "critic",
        should_revise,
        {
            "draft_projects": "draft_projects",
            "export": "export",
        },
    )
    builder.add_edge("export", END)

    return builder.compile(checkpointer=InMemorySaver())
