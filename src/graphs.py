from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from src.nodes import (
    ask_clarifying_questions,
    critic_review,
    draft_projects,
    export_markdown,
)
from src.state import MatchmakerState


def should_revise(state: MatchmakerState) -> str:
    if state.get("critic_feedback") == "APPROVED" or state["revision_count"] >= 2:
        return "export"
    return "draft_projects"


def build_graph():
    builder = StateGraph(MatchmakerState)

    builder.add_node("clarify", ask_clarifying_questions)
    builder.add_node("draft_projects", draft_projects)
    builder.add_node("critic", critic_review)
    builder.add_node("export", export_markdown)

    builder.add_edge(START, "clarify")
    builder.add_edge("clarify", "draft_projects")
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