from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from src.nodes import (
    ask_clarifying_questions,
    critic_review,
    draft_projects,
    export_markdown,
    research_company,
)
from src.state import MatchmakerState


def should_revise(state: MatchmakerState) -> str:
    if state.get("critic_feedback") == "APPROVED" or state.get("revision_count", 0) >= 2:
        return "export"
    return "draft_projects"


def build_graph():
    builder = StateGraph(MatchmakerState)

    builder.add_node("research_company", research_company)
    builder.add_node("clarify", ask_clarifying_questions)
    builder.add_node("draft_projects", draft_projects)
    builder.add_node("critic", critic_review)
    builder.add_node("export", export_markdown)

    builder.add_edge(START, "research_company")
    builder.add_edge("research_company", "clarify")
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