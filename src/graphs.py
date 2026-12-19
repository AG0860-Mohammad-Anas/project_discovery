from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from src.nodes import ask_clarifying_questions, draft_projects
from src.state import MatchmakerState


def build_graph():
    builder = StateGraph(MatchmakerState)
    builder.add_node("clarify", ask_clarifying_questions)
    builder.add_node("draft_projects", draft_projects)
    builder.add_edge(START, "clarify")
    builder.add_edge("clarify", "draft_projects")
    builder.add_edge("draft_projects", END)
    return builder.compile(checkpointer=InMemorySaver())