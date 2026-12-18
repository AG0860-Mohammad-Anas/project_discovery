from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import InMemorySaver
from src.nodes import ask_clarifying_questions
from src.state import MatchmakerState

def build_graph():
    builder = StateGraph(MatchmakerState)
    builder.add_node("clarify", ask_clarifying_questions)
    builder.add_edge(START,"clarify")
    builder.add_edge("clarify",END)
    return builder.compile(checkpointer=InMemorySaver())