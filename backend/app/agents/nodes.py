from app.agents.state import LearningState
import json
import re
import asyncio
from ddgs import DDGS
from app.prompts.planner import PLANNER_PROMPT
from app.prompts.teacher import TEACHER_PROMPT
from app.prompts.research import RESEARCH_PROMPT
from app.prompts.synthesis import SYNTHESIS_PROMPT
from app.prompts.quiz import QUIZ_PROMPT
from app.prompts.roadmap import ROADMAP_PROMPT
from app.prompts.chat import CHAT_PROMPT
from app.services.cohere_service import llm, llm_fast


async def planner_node(state: LearningState):
    if state.get("questions"):
        try:
            submitted_answers = json.loads(state["user_message"])
        except (json.JSONDecodeError, TypeError):
            submitted_answers = None
        if isinstance(submitted_answers, list):
            return {
                "intent": "evaluate",
                "topic": state.get("topic", ""),
                "skill_level": state.get("skill_level", "beginner"),
                "suggested_difficulty": state.get("suggested_difficulty", 0),
                "needs_research": False,
            }

    context_str = state.get("questions", "")
    prompt = PLANNER_PROMPT.format(
        message=state["user_message"],
        context=f"Pending Quiz:\n{context_str}" if context_str else "No pending quiz."
    )

    response = await llm_fast.ainvoke(prompt) 
    
    try:
        content = response.content.strip()
        if content.startswith("```json"):
            content = content[len("```json"):]
        if content.startswith("```"):
            content = content[len("```"):]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        data = json.loads(content)
    except Exception:
        data = {
            "intent": "chat",
            "topic": "",
            "skill_level": "beginner",
            "suggested_difficulty": 0,
            "needs_research": False
        }

    return {
        "intent": data.get("intent", "chat"),
        "topic": data.get("topic", ""),
        "skill_level": data.get("skill_level", "beginner"),
        "suggested_difficulty": data.get("suggested_difficulty", 0),
        "needs_research": data.get("needs_research", False)
    }


async def teacher_node(state: LearningState):

    resources = state.get("resources", "")
    search_context = json.dumps(resources) if isinstance(resources, (list, dict)) else str(resources)

    prompt = TEACHER_PROMPT.format(
        message=state["user_message"],
        topic=state["topic"],
        skill_level=state["skill_level"],
        search_context=search_context
    )

    response = await llm.ainvoke(prompt)

    return {"explanation": response.content}


async def research_node(state: LearningState):
    query = state.get("user_message", "").strip() or state["topic"]
    search_error = ""

    try:
        raw_results = await asyncio.wait_for(
            asyncio.to_thread(
                lambda: DDGS().text(query, max_results=5, backend="google")
            ),
            timeout=15,
        )
        results = [
            {
                "title": item.get("title", ""),
                "url": item.get("href", ""),
                "snippet": item.get("body", ""),
            }
            for item in raw_results
            if isinstance(item, dict)
        ]
    except asyncio.TimeoutError:
        results = []
        search_error = "Live search timed out."
    except Exception as e:
        results = []
        search_error = f"Live search is unavailable: {e}"

    if state.get("intent") == "research":
        prompt = RESEARCH_PROMPT.format(
            message=state["user_message"],
            topic=state["topic"],
            search_results=json.dumps(results, ensure_ascii=False) or "[]",
            search_status=search_error or "Search completed.",
        )
        response = await llm.ainvoke(prompt)
        return {"resources": response.content}

    if search_error:
        return {"resources": f"{search_error} The explanation will be provided without live verification."}

    resources = results
    return {"resources": resources}


async def synthesis_node(state: LearningState):
    results = state.get("resources", "")
    if isinstance(results, (list, dict)):
        results = json.dumps(results)

    prompt = SYNTHESIS_PROMPT.format(
        message=state["user_message"],
        topic=state["topic"],
        explanation=state.get("explanation", ""),
        search_results=results,
    )
    response = await llm.ainvoke(prompt)
    return {"explanation": response.content}


async def quiz_node(state: LearningState):

    learning_material = "\n\n".join(
        str(value)
        for value in (state.get("explanation", ""), state.get("resources", ""))
        if value
    ) or "No additional learning material."

    prompt = QUIZ_PROMPT.format(
        topic=state["topic"],
        difficulty=state["suggested_difficulty"],
        learning_material=learning_material,
    )

    response = await llm.ainvoke(prompt)
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", response.content.strip(), flags=re.IGNORECASE)
    try:
        questions = json.loads(content)
        if not isinstance(questions, list):
            questions = [questions]
    except json.JSONDecodeError:
        questions = [q.strip() for q in content.split("\n\n") if q.strip()]

    return {"questions": questions}


def _parse_quiz(questions):
    if isinstance(questions, str):
        try:
            questions = json.loads(questions)
        except json.JSONDecodeError:
            return []
    return questions if isinstance(questions, list) else []


def _parse_answers(answer_text):
    try:
        answers = json.loads(answer_text)
    except (json.JSONDecodeError, TypeError):
        answers = [ord(a.upper()) - 65 for a in re.findall(r"\b[A-D]\b", str(answer_text))]
    return [ord(a.upper()) - 65 if isinstance(a, str) and a.upper() in "ABCD" else a for a in answers] if isinstance(answers, list) else []


async def evaluator_node(state: LearningState):
    questions = _parse_quiz(state.get("questions", []))
    answers = _parse_answers(state.get("user_message", ""))
    mcqs = [(i, q) for i, q in enumerate(questions) if isinstance(q, dict) and q.get("options")]
    total = len(mcqs)
    score = sum(
        question_index < len(answers)
        and answers[question_index] == question.get("correctAnswer")
        for question_index, question in mcqs
    )
    percentage = round((score / total) * 100) if total else 0

    return {
        "feedback": f"Score: {score}/{total} ({percentage}%)",
        "xp_earned": score * 10,
    }


async def roadmap_node(state: LearningState):

    prompt = ROADMAP_PROMPT.format(
        topic=state["topic"],
        skill_level=state["skill_level"]
    )

    response = await llm.ainvoke(prompt)

    return {"suggested_path": response.content}


async def chat_node(state: LearningState):

    prompt = CHAT_PROMPT.format(
        message=state["user_message"]
    )

    response = await llm.ainvoke(prompt)

    return {
        "response": response.content,
        "explanation": response.content
    }