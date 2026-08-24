# RAG Architecture Flow

This project implements a lightweight production-style Retrieval-Augmented Generation (RAG) system for enterprise knowledge QA. The architecture is designed to be modular, role-aware, and easy to extend with caching, evaluation, and guardrails.

## 1. High-level flow

```mermaid
flowchart LR
    U[User / Browser] --> FE[React Frontend]
    FE --> API[FastAPI App\napp/api/main.py]
    API --> AUTH[Auth + RBAC\napp/api/auth.py\napp/services/rbac_service.py]
    API --> ORCH[Orchestrator / Router\napp/agents/router_agent.py]
    ORCH --> RET[Hybrid Retriever\napp/retrievers/hybrid_retriever.py]
    RET --> VS[Vector Store\nChromaDB]
    RET --> DOCS[Knowledge Base\ndata/sample_documents/knowledge_base.md]
    ORCH --> LLM[OpenAI LLM / Embeddings\napp/llm/openai_client.py]
    LLM --> ANS[AnswerAgent\napp/agents/answer_agent.py]
    ANS --> G[GuardrailAgent\napp/agents/guardrail_agent.py]
    G --> CACHE[CacheService\napp/services/cache_service.py]
    G --> RESP[Response to UI]

    FE -->|login + session token| AUTH
    API -->|role validation| AUTH
    API -->|streaming events| FE
    DOCS -->|documents| VS
    VS -->|semantic + keyword retrieval| RET
    RET -->|top-k context| ORCH
    ORCH -->|route decision| ANS
    ANS -->|final answer| API
    API -->|usage / logs / trace| OBS[Observability\napp/services/observability.py]
    API -->|store history| AUTH
```

## 2. Component interactions

### Frontend

- The React app provides the user interface for login, chat, session state, and role-based access.
- It sends authenticated requests to the FastAPI backend with the bearer token and role header.
- It supports streaming answer generation for a more chat-like experience.

### API layer

- The FastAPI app acts as the request entry point.
- It validates the session, checks the user role, and decides whether the request is allowed.
- It exposes routes such as:
  - `/auth/login`
  - `/auth/me`
  - `/auth/history`
  - `/query`
  - `/query/stream`

### Auth + RBAC layer

- User authentication is handled using SQLite-backed roles.
- Session tokens are issued after login and validated on each request.
- Role model:
  - employee → read
  - manager → read + answer
  - admin → read + answer + admin
- This prevents unauthorized users from accessing certain workflows.

### Graph orchestration

- The app builds a LangGraph-style workflow in `app/graph/rag_graph.py`.
- The orchestrator decides how the request should be handled, whether retrieval is necessary, and how to route the answer flow.
- The graph coordinates:
  1. question routing
  2. retrieval
  3. answer composition
  4. validation

### Retriever layer

- The retriever uses a hybrid approach combining:
  - semantic search from the vector store
  - keyword/BM25-style matching
- This helps the system retrieve both conceptually similar and explicitly keyword-matched content.
- The hybrid retrieval improves recall and ranking quality for enterprise knowledge docs.

### Vector store and knowledge base

- Documents are loaded from the markdown knowledge base.
- They are embedded and stored in ChromaDB.
- The system retrieves only the relevant top-k chunks for each question.

### Generation layer

- The LLM generates the final response based on the retrieved context.
- The answer agent is responsible for composing a grounded, policy-aware answer.
- It works with the retrieved context and the user question instead of hallucinating from general knowledge alone.

### Guardrails

- GuardrailAgent validates whether the answer is safe, grounded, and within allowed policy boundaries.
- It prevents sensitive leakage, unsupported claims, and unsafe outputs.
- If the answer is invalid, the system returns a safer fallback answer instead of exposing unverified content.

### Cache and observability

- CacheService stores repeated queries to reduce latency and cost.
- Observability middleware tracks request traces, logs, and usage data.
- This makes the service easier to monitor in a production environment.

## 3. Execution sequence for a single user query

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant RBAC
    participant Graph
    participant Retriever
    participant LLM
    participant Guardrail
    participant Cache

    User->>Frontend: Ask a question
    Frontend->>API: POST /query or /query/stream with token
    API->>RBAC: Validate session and role
    RBAC-->>API: Session valid / user role
    API->>Cache: Check if query already cached
    alt cache hit
        Cache-->>API: Return cached answer
        API-->>Frontend: Response
    else cache miss
        API->>Graph: Invoke question workflow
        Graph->>Retriever: Retrieve relevant docs
        Retriever->>Graph: Top-k context chunks
        Graph->>LLM: Generate answer with retrieved context
        LLM-->>Graph: Candidate answer
        Graph->>Guardrail: Validate answer safety and grounding
        Guardrail-->>Graph: Allowed / fallback response
        Graph-->>API: Final answer + metadata
        API->>Cache: Save response
        API-->>Frontend: Answer, usage, trace_id
    end
```

## 4. Why this architecture works well

This design keeps the system simple but realistic:

- modular components are separated by responsibility
- retrieval is grounded in enterprise knowledge
- role-based permission checks keep access controlled
- caching reduces repeated AI cost and latency
- guardrails reduce unsafe or hallucinated output
- evaluation allows quality measurement before deployment

## 5. Production-ready extension ideas

The current project is intentionally lightweight; the next production upgrades could include:

- JWT-based auth instead of session token storage
- database-backed multi-user conversation history
- fine-grained authorization rules per document or department
- stronger audit logging and admin dashboards
- deployment pipeline with CI/CD and environment-specific configs
