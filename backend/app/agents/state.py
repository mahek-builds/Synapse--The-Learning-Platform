from typing import Annotated, TypedDict
import operator


class LearningState(TypedDict):
    # Inputs
    user_message: str
    user_id: str
    skill_level: str
    topic: str
    learning_history: list

    # Routing
    intent: str
    suggested_difficulty: int
    needs_research: bool

    # Agent outputs
    response: str
    explanation: str
    code_examples: str
    diagram: str
    questions: list[str]
    resources: list
    feedback: str
    xp_earned: int
    suggested_path: list

    # Streaming
    response_chunks: Annotated[list, operator.add]