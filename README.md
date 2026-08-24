# RAG with Ragas, OpenAI, ChromaDB, FastAPI, and RBAC

This project is a lightweight production-style RAG application built with:

- LangChain + LangGraph
- OpenAI embeddings and LLM
- ChromaDB vector store
- FastAPI backend
- React frontend
- RAGAS evaluation flow
- SQLite-backed RBAC model

The goal is to keep the architecture simple but realistic enough to evolve into a production-ready service.

## Current architecture

The application is organized in a simple layered flow:

1. User logs in through the React UI.
2. Frontend sends authenticated requests to FastAPI.
3. FastAPI validates role and permissions.
4. OrchestratorAgent routes the request.
5. Hybrid retriever fetches relevant documents.
6. AnswerAgent composes the final answer.
7. Guardrail checks validate safe output.
8. Cache and reranking improve retrieval quality.
9. RAGAS evaluation runs sample benchmark queries for quality checks.

## Agent naming convention

- OrchestratorAgent → coordinates the workflow
- PlannerAgent → decides strategy for the request
- RouterAgent → classifies the request route
- WorkerAgent → performs retrieval and reasoning steps
- AnswerAgent → final response generation
- GuardrailAgent → safety and policy validation
- EvaluatorAgent → optional evaluation and scoring

## Role model

The current RBAC is intentionally simple and suitable for a starter production baseline.

Roles:

- employee → read
- manager → read + answer
- admin → read + answer + admin

Demo users:

- admin / admin123
- manager / manager123
- employee / employee123

## Project structure

```text
rag-with-ragas-openai-chromadb/
├── app/
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── answer_agent.py
│   │   ├── guardrail_agent.py
│   │   └── router_agent.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   └── main.py
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py
│   ├── evals/
│   │   ├── __init__.py
│   │   ├── ragas_eval.py
│   │   └── sample_queries.py
│   ├── graph/
│   │   ├── __init__.py
│   │   └── rag_graph.py
│   ├── llm/
│   │   ├── __init__.py
│   │   └── openai_client.py
│   ├── prompts/
│   │   ├── __init__.py
│   │   └── prompt_manager.py
│   ├── retrievers/
│   │   ├── __init__.py
│   │   └── hybrid_retriever.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── cache_service.py
│   │   ├── document_loader.py
│   │   ├── observability.py
│   │   ├── rbac_service.py
│   │   ├── reranker.py
│   │   └── vector_store.py
│   ├── utils/
│   │   ├── __init__.py
│   │   └── logger.py
│   └── __init__.py
├── data/
│   └── sample_documents/
│       └── knowledge_base.md
├── frontend/
│   ├── src/
│   ├── package.json
│   ├── vite.config.js
│   └── index.html
├── tests/
│   ├── test_rbac.py
│   └── test_startup.py
├── .env.example
├── .gitignore
├── main.py
├── README.md
├── requirements.txt
├── rbac.db
└── .chroma/
```

## Setup steps

### 1. Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install backend dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure environment variables

Create `.env` from the example file if present:

```powershell
Copy-Item .env.example .env
```

Then set values such as:

```env
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
CHROMA_PERSIST_DIRECTORY=./.chroma
CHROMA_COLLECTION_NAME=rag_knowledge
```

### 4. Install frontend dependencies

```powershell
cd frontend
npm install
```

## Run the app

### Start the backend

```powershell
cd "E:\RAG\BASIC-RAG-OPENSEARCH-BEDROCK\rag-with-ragas-openai-chromadb"
uvicorn app.api.main:app --reload
```

### Start the frontend

```powershell
cd "E:\RAG\BASIC-RAG-OPENSEARCH-BEDROCK\rag-with-ragas-openai-chromadb\frontend"
npm run dev
```

Then open the frontend in the browser and log in with one of the demo credentials.

## RAGAS evaluation

Run the evaluation script with:

```powershell
python -m app.evals.ragas_eval
```

This uses the sample benchmark queries in:

- `app/evals/sample_queries.py`

## Notes

- The project is intentionally simple and modular.
- RBAC is implemented as a starter model with SQLite persistence and seeded users.
- Frontend login is included for demo and validation purposes.
- The project still expects a valid OpenAI API key before live inference runs.
- Chroma persists vector data in `./.chroma` by default.

## Future direction

The next upgrade path can be:

- JWT-based auth
- database-backed user and permission management
- per-resource authorization rules
- stronger audit logging
- deployment ready environment settings
