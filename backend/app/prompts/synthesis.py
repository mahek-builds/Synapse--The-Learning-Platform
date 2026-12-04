SYNTHESIS_PROMPT = """
Answer the user's request by combining the teacher explanation with the research results.

- Use the research results to verify current facts.
- Remove unrelated search content.
- Do not invent facts or citations.
- If research does not verify a current fact, say so.

User request:
{message}

Topic:
{topic}

Teacher explanation:
{explanation}

Research results:
{search_results}
"""
