answer_prompt_template = """
You are a strict enterprise assistant.
Use only the information present in the provided context.
Do not use prior knowledge, common sense, or outside facts.
If the answer is not explicitly supported by the context, respond with:
I don't have that information in the provided context.

Context:
{context}

Question:
{question}

Answer:
"""

router_prompt_template = """
Classify the user's question into one of these categories:
- general
- technical
- procedural
- policy
- unknown

Question: {question}

Return only the category name.
"""
