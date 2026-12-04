from langgraph.graph import StateGraph, START, END

from app.agents.state import LearningState
from app.agents.nodes import (
    planner_node,
    teacher_node,
    research_node,
    synthesis_node,
    quiz_node,
    evaluator_node,
    roadmap_node,
    chat_node,
)


# Create Graph
builder = StateGraph(LearningState)


# Register Nodes
builder.add_node("planner", planner_node)
builder.add_node("teacher", teacher_node)
builder.add_node("research", research_node)
builder.add_node("synthesis", synthesis_node)
builder.add_node("quiz", quiz_node)
builder.add_node("evaluator", evaluator_node)
builder.add_node("roadmap", roadmap_node)
builder.add_node("chat", chat_node)


# Entry Point
builder.add_edge(START, "planner")


# Router Function
def route(state: LearningState) -> list[str] | str:
    """
    Decide next node based on Planner output.
    """

    intent = state.get("intent", "").lower()
    needs_research = state.get("needs_research", False)

    if intent == "chat":
        return "chat"

    if intent == "evaluate":
        return "evaluate"

    if intent == "quiz" and needs_research:
        return ["teacher", "research", "roadmap"]

    if intent == "quiz":
        return ["quiz", "roadmap"]

    if intent == "teacher":
        if needs_research:
            return ["teacher", "research", "roadmap"]
        return ["teacher", "roadmap"]

    if intent == "research":
        return "research"

    if intent == "roadmap":
        return "roadmap"

    # Default fallbacks
    return "chat"


# Conditional Routing
builder.add_conditional_edges(
    "planner",
    route,
    {
        "teacher": "teacher",
        "research": "research",
        "quiz": "quiz",
        "chat": "chat",
        "roadmap": "roadmap",
        "evaluate": "evaluator",
    },
)


# Chat Flow
builder.add_edge("chat", END)


def route_after_teacher(state: LearningState) -> str:
    return "end" if state.get("needs_research") else "quiz"


builder.add_conditional_edges(
    "teacher",
    route_after_teacher,
    {"quiz": "quiz", "end": END},
)
builder.add_edge(["teacher", "research"], "synthesis")
builder.add_edge("synthesis", "quiz")
builder.add_edge("quiz", END)
builder.add_edge("roadmap", END)
builder.add_edge("evaluator", END)


builder.add_conditional_edges(
    "research",
    lambda state: "end",
    {"end": END},
)


# Compile Graph
graph = builder.compile()