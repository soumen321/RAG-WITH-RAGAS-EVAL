# RAGAS Evaluation for This Project

## What RAGAS is

RAGAS (Retrieval-Augmented Generation Assessment) is an evaluation framework for testing whether a RAG system is producing answers that are:

- factually grounded in the retrieved context
- relevant to the user's question
- supported by the right chunks of knowledge
- less likely to hallucinate or invent facts

In this project, RAGAS is used to measure the quality of the retrieval + answer pipeline before the application is considered production-ready.

## Why this matters in a RAG system

A RAG system can fail in three common ways:

1. Retrieval failure: it fetches irrelevant documents.
2. Generation failure: it answers from outside the retrieved context.
3. Hallucination: it gives a confident answer that is not supported by the knowledge base.

In enterprise use cases, those issues matter because they can produce unsafe, misleading, or policy-incorrect answers.

## Project use case

This project is built around internal knowledge answers such as:

- remote work policy
- password reset process
- incident escalation
- expense approval workflow
- security and compliance guidance

These are real business questions where wrong answers can have operational impact. RAGAS helps validate whether the solution is grounded in the company knowledge base.

## How it is used in this project

The evaluation script is implemented in:

- `app/evals/ragas_eval.py`
- `app/evals/sample_queries.py`

The flow is:

1. Load sample benchmark questions.
2. Run each question through the actual RAG graph.
3. Collect the generated answer, retrieved contexts, and ground-truth reference.
4. Evaluate using RAGAS metrics.
5. Print the results and identify weak areas.

```mermaid
flowchart LR
    Q[Sample questions\n50 business queries] --> GRAPH[RAG Graph\nRetriever + LLM + AnswerAgent]
    GRAPH --> A[Generated answer]
    GRAPH --> C[Retrieved context]
    Q --> REF[Reference answer / expected policy response]
    A --> EVAL[RAGAS Evaluation]
    C --> EVAL
    REF --> EVAL
    EVAL --> M[faithfulness\nanswer_relevancy\ncontext_precision]
    M --> REPORT[Quality report]
```

## Metrics used here

### 1. Faithfulness

Measures whether the answer stays grounded in the retrieved context.

Problem solved:

- catches hallucinatory or unsupported answer claims
- ensures the answer is not inventing details not present in the knowledge base

### 2. Answer Relevancy

Measures whether the response actually answers the question asked.

Problem solved:

- catches generic or off-topic answers
- ensures the answer addresses the user’s actual intent

### 3. Context Precision

Measures whether the retrieved context is focused and relevant to the question.

Problem solved:

- catches noisy retrieval and poor ranking
- ensures the system is pulling the right policy snippets instead of random context

## Example of the evaluation logic

The project creates a dataset shaped like this:

```python
Dataset.from_dict({
    "user_input": questions,
    "response": answers,
    "retrieved_contexts": contexts,
    "reference": references,
})
```

Then it calls:

```python
result = evaluate(
    dataset,
    metrics=[faithfulness, answer_relevancy, context_precision],
    llm=llm,
    embeddings=embeddings,
)
```

This is the main quality gate for the RAG pipeline.

## What problem does it solve?

RAGAS solves the practical problem of measuring whether the system is trustworthy before deployment.

For this project, that means:

- checking whether policy answers match internal knowledge
- reducing the chance of incorrect or unsafe recommendations
- improving confidence in the response generation path
- identifying when retrieval quality is weak or when prompts need tuning

## Why this is important for an enterprise RAG app

Without evaluation, a RAG model can look strong during demos but fail in production because:

- the wrong docs were retrieved
- the answer sounds confident but is not grounded
- the system ignores policy boundaries
- the retriever is weak for edge-case or uncommon questions

RAGAS gives a repeatable way to catch these issues early.

## Typical interpretation of results

- High faithfulness: the answer is well supported by the retrieved context
- High relevancy: the answer addresses the actual question
- High context precision: the retriever is choosing the right evidence

If any score is low, the likely fix is one of the following:

- improve chunking and retrieval quality
- increase the number of retrieved docs
- improve prompt formatting
- add better guardrails and policy checks
- refine the knowledge base content itself

## Production value

RAGAS is useful when moving from a prototype to a real business assistant because it creates a measurable quality bar for the system.

For this project, it helps answer a very important question:

> Can the system provide grounded, relevant, and trustworthy answers to internal knowledge questions?

If the answer is yes, the project becomes much more viable for pilot or production deployment.

## Run command

The project includes this command:

```powershell
python -m app.evals.ragas_eval
```

This is the evaluation entry point used to test the RAG quality across the benchmark sample queries.

## Summary

RAGAS is not a replacement for business review, but it is a strong quality signal for knowledge-grounded AI systems.

In this project, it solves the most important RAG challenge: confirming that answers are based on the right documents and are useful enough to trust in a real enterprise environment.
