<p align="center">
  <h1 align="center">MRO Agent Hub</h1>
  <p align="center">
    <strong>Multi-Agent Agentic RAG Digital Assistant for MRO Operations</strong>
  </p>
  <p align="center">
    A production-grade, multi-agent AI system built with LangGraph, Model Context Protocol (MCP), and Retrieval-Augmented Generation (RAG) — designed to power intelligent customer-facing workflows for Maintenance, Repair & Operations (MRO) supply chains.
  </p>
  <p align="center">
    <a href="#quick-start">Quick Start</a> &bull;
    <a href="#system-architecture">Architecture</a> &bull;
    <a href="#agent-capabilities">Agents</a> &bull;
    <a href="#api-reference">API</a> &bull;
    <a href="#deployment">Deployment</a> &bull;
    <a href="#evaluation--testing">Testing</a>
  </p>
</p>

---

## Motivation

Industrial MRO distributors manage massive product catalogs (hundreds of thousands of SKUs), complex safety/compliance documentation, and high-volume B2B ordering workflows. Traditional keyword search and rule-based chatbots fail to handle the nuance of real customer queries: "I need chemical-resistant gloves rated for sulfuric acid handling — what's in stock at my nearest warehouse?"

**MRO Agent Hub** demonstrates how a **supervisor multi-agent architecture** combined with **domain-specific RAG** and **decoupled tool servers** can deliver intelligent, context-aware responses across product discovery, safety compliance, and order management — the three pillars of MRO customer service.

This project is purpose-built to showcase applied ML engineering for **agentic AI**, **retrieval-augmented generation**, **workflow orchestration**, and **production deployment** in an industrial supply-chain context.

---

## Key Highlights

| Capability | Implementation |
|---|---|
| **Multi-Agent Orchestration** | LangGraph supervisor pattern with conditional routing to 3 specialist agents |
| **Retrieval-Augmented Generation** | FAISS vector store + sentence-transformers over 200+ MRO products |
| **Model Context Protocol (MCP)** | 3 decoupled MCP tool servers — hot-swappable without agent redeployment |
| **Real-Time Streaming** | Server-Sent Events (SSE) for token-by-token response streaming |
| **Multi-Provider LLM Support** | Groq (free, default), Ollama (local), OpenAI, Anthropic — switchable via env var |
| **Production Deployment** | Docker Compose for local dev, Kubernetes manifests with health probes for production |
| **Conversation Persistence** | PostgreSQL (Aurora-compatible) with SQLAlchemy async models |
| **Evaluation Framework** | Automated quality scoring with keyword-based and LLM-as-judge evaluation |

---

## System Architecture

```
                              ┌──────────────────────────┐
                              │      Client / User       │
                              │  (curl, React UI, SDK)   │
                              └────────────┬─────────────┘
                                           │
                                  HTTP / SSE (port 8000)
                                           │
                              ┌────────────▼─────────────┐
                              │      FastAPI Server       │
                              │                          │
                              │  POST /chat              │
                              │  POST /chat/stream (SSE) │
                              │  GET  /health            │
                              │                          │
                              │  • API key auth          │
                              │  • Session management    │
                              │  • CORS middleware       │
                              └────────────┬─────────────┘
                                           │
                              ┌────────────▼─────────────┐
                              │   LangGraph Supervisor    │
                              │                          │
                              │  Intent classification   │
                              │  via LLM-based routing   │
                              │                          │
                              │  Routes to 1 of 4 paths: │
                              └──┬────────┬────────┬──┬──┘
                                 │        │        │  │
              ┌──────────────────┘        │        │  └──────────────────┐
              │                           │        │                     │
   ┌──────────▼──────────┐   ┌───────────▼────┐  ┌▼───────────────┐   ┌▼──────────────┐
   │  Product Search     │   │   Knowledge    │  │    Order       │   │    Direct     │
   │  Agent              │   │   Agent        │  │    Agent       │   │    Response   │
   │                     │   │                │  │                │   │               │
   │  ReAct agent with   │   │  ReAct agent   │  │  ReAct agent   │   │  LLM answers  │
   │  4 MCP tools        │   │  with 3 tools  │  │  with 3 tools  │   │  directly     │
   └──────────┬──────────┘   └───────┬────────┘  └───────┬────────┘   └───────────────┘
              │ MCP                   │ MCP               │ MCP
              │ (Streamable HTTP)     │                   │
   ┌──────────▼──────────┐   ┌───────▼────────┐  ┌───────▼────────┐
   │  Product Search     │   │   Knowledge    │  │    Order       │
   │  MCP Server (:8001) │   │  MCP Server    │  │  MCP Server    │
   │                     │   │  (:8002)       │  │  (:8003)       │
   │  • search_products  │   │                │  │                │
   │  • get_product_     │   │  • get_safety_ │  │  • get_order_  │
   │    details          │   │    sheet       │  │    history     │
   │  • compare_products │   │  • search_     │  │  • suggest_    │
   │  • browse_category  │   │    safety_docs │  │    reorder     │
   │                     │   │  • get_ppe_    │  │  • check_      │
   │                     │   │    requirements│  │    availability│
   └──────────┬──────────┘   └───────┬────────┘  └───────────────┘
              │                      │
   ┌──────────▼──────────┐   ┌───────▼────────┐       ┌──────────────┐
   │    FAISS Vector     │   │  Safety Data   │       │  PostgreSQL  │
   │    Store            │   │  Sheets (SDS)  │       │  (Aurora)    │
   │                     │   │  10 Markdown   │       │              │
   │  200+ MRO products  │   │  documents     │       │  Sessions &  │
   │  all-MiniLM-L6-v2   │   │               │       │  messages    │
   └─────────────────────┘   └───────────────┘       └──────────────┘
```

### Design Decisions

| Decision | Rationale |
|---|---|
| **Supervisor pattern** over flat agent | Enables intent-based routing to domain specialists, reducing hallucination by constraining each agent's toolset and system prompt. Mirrors how real customer service teams work — a dispatcher routes to product experts, safety officers, or account managers. |
| **MCP tool servers** over direct function calls | Decouples tool implementations from agent logic. Tool servers can be updated, scaled, or replaced independently without redeploying the agent graph. Follows the [Model Context Protocol](https://modelcontextprotocol.io/) specification for interoperable AI tooling. |
| **FAISS + sentence-transformers** for RAG | Provides fast, zero-cost semantic search without external API dependencies. The `all-MiniLM-L6-v2` model produces high-quality 384-dim embeddings at 14,000+ sentences/sec, ideal for product catalog search. |
| **SSE streaming** over WebSocket | More compatible with standard HTTP infrastructure (load balancers, CDNs, proxies). Each token streams as it's generated, giving sub-100ms time-to-first-token UX. |
| **Multi-provider LLM** | Groq provides free, fast inference for Llama 4 Scout; Ollama enables fully offline operation; OpenAI/Anthropic for production-grade quality. Switch with a single environment variable. |

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Agent Orchestration** | [LangGraph](https://github.com/langchain-ai/langgraph) | Stateful multi-agent graph with conditional routing, state management, and checkpointing |
| **Tool Protocol** | [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) | Decoupled tool servers over Streamable HTTP — agents discover and invoke tools at runtime |
| **LLM Framework** | [LangChain](https://github.com/langchain-ai/langchain) | Unified interface for Groq, Ollama, OpenAI, and Anthropic LLM providers |
| **LLM Inference** | [Groq](https://groq.com/) (default, free) / Ollama / OpenAI / Anthropic | Configurable provider; defaults to Groq Llama 4 Scout for high-quality free inference |
| **Embeddings** | [sentence-transformers](https://sbert.net/) (`all-MiniLM-L6-v2`) | Local embedding generation — no API costs, 384-dim dense vectors |
| **Vector Store** | [FAISS](https://github.com/facebookresearch/faiss) | Facebook AI Similarity Search for sub-millisecond approximate nearest neighbor lookups |
| **API Framework** | [FastAPI](https://fastapi.tiangolo.com/) | Async REST API with SSE streaming, OpenAPI docs, and dependency injection |
| **Database** | [PostgreSQL](https://www.postgresql.org/) 16 (Aurora-compatible) | Conversation history, session management, LangGraph state checkpointing |
| **ORM** | [SQLAlchemy](https://www.sqlalchemy.org/) 2.0 (async) | Async database models via `asyncpg` driver, compatible with AWS Aurora PostgreSQL |
| **Containerization** | [Docker](https://www.docker.com/) + Docker Compose | Multi-service local development environment |
| **Orchestration** | [Kubernetes](https://kubernetes.io/) | Production manifests with health probes, resource limits, and secret management |
| **Configuration** | [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) | Type-safe, environment-driven configuration with `.env` file support |

---

## Agent Capabilities

### Supervisor Agent

The supervisor is the entry point for all user queries. It uses **LLM-based intent classification** to analyze the user's message and route to the optimal specialist agent. For ambiguous or general queries (greetings, meta-questions), it responds directly without routing.

**Routing logic:**
1. The supervisor constructs a classification prompt with the user's message
2. The LLM returns one of: `product_search`, `knowledge`, `order`, or `direct`
3. The graph transitions to the corresponding agent node
4. The specialist agent executes its tools and returns the response

### Product Search Agent

Handles product discovery, comparison, and catalog browsing using RAG-powered semantic search.

| Tool | Description | Example Query |
|---|---|---|
| `search_products` | Semantic search across 200+ MRO products using FAISS | "chemical-resistant nitrile gloves" |
| `get_product_details` | Full product spec sheet by SKU | "Tell me about MRO-00042" |
| `compare_products` | Side-by-side comparison of multiple SKUs | "Compare MRO-00001 vs MRO-00002" |
| `browse_category` | List products by category | "Show me all Power Tools" |

**Categories:** Safety & PPE, Power Tools, HVAC, Electrical, Plumbing, Fasteners & Hardware

### Knowledge Agent

Retrieves safety documentation, compliance requirements, and PPE guidelines from the Safety Data Sheet (SDS) corpus.

| Tool | Description | Example Query |
|---|---|---|
| `get_safety_sheet` | Retrieve a complete SDS document by ID | "Get me SDS-001" |
| `search_safety_docs` | Full-text search across all SDS documents | "chemical splash protection requirements" |
| `get_ppe_requirements` | Extract PPE requirements for a product/SDS | "What PPE for SDS-003?" |

**Corpus:** 10 Safety Data Sheets covering industrial chemicals, adhesives, lubricants, refrigerants, cutting fluids, degreasers, welding consumables, concrete sealants, electrical cleaners, and hydraulic fluids.

### Order Agent

Manages order history, purchase pattern analysis, reorder suggestions, and real-time stock availability.

| Tool | Description | Example Query |
|---|---|---|
| `get_order_history` | Retrieve customer's recent orders with line items | "Show orders for CUST-001" |
| `suggest_reorder` | Analyze purchase patterns and suggest reorders | "What should CUST-002 reorder?" |
| `check_availability` | Real-time stock and warehouse lookup by SKU | "Is MRO-00042 in stock?" |

**Demo Customers:** 4 simulated B2B accounts (Manufacturing, HVAC, Electrical, Construction) with realistic order histories.

---

## RAG Pipeline

### Ingestion

```
products.json (200+ products)
        │
        ▼
  Text serialization
  (name + description + category + brand + specs)
        │
        ▼
  sentence-transformers (all-MiniLM-L6-v2)
  384-dimensional embeddings
        │
        ▼
  L2 normalization → inner-product similarity
        │
        ▼
  FAISS IndexFlatIP
  Stored at data/faiss_index/products.index
```

### Retrieval

1. User query is embedded using the same `all-MiniLM-L6-v2` model
2. FAISS performs approximate nearest neighbor search (inner product)
3. Top-k results are returned with relevance scores
4. The Product Search Agent formats results into natural language responses

### Product Catalog

The catalog contains **200+ MRO products** across 6 categories with realistic attributes:

- **SKU**: Unique identifier (e.g., `MRO-00042`)
- **Name**: Product name with brand
- **Description**: Detailed description with specifications and use cases
- **Category**: Product category for faceted browsing
- **Brand**: Manufacturer (3M, DeWalt, Honeywell, Milwaukee, etc.)
- **Price**: Realistic pricing
- **Specifications**: Technical specs (voltage, material, dimensions, ratings, etc.)

---

## Quick Start

### Prerequisites

- Python 3.11+
- A free [Groq API key](https://console.groq.com/) (recommended) **or** [Ollama](https://ollama.ai) for local inference

### 1. Clone and Install

```bash
git clone https://github.com/hxdoali/mro-agent-hub.git
cd mro-agent-hub
pip install -e .
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env with your Groq API key (or switch to Ollama)
```

**Groq (recommended, free):**
```bash
MRO_LLM_PROVIDER=groq
MRO_LLM_MODEL=meta-llama/llama-4-scout-17b-16e-instruct
MRO_GROQ_API_KEY=gsk_your_key_here
```

**Ollama (fully offline):**
```bash
MRO_LLM_PROVIDER=ollama
MRO_LLM_MODEL=llama3.2:1b
ollama pull llama3.2:1b
```

### 3. Build the Vector Index

```bash
python -m mro_agent_hub.rag.ingest
```

This embeds all 200+ products using `all-MiniLM-L6-v2` and writes the FAISS index to `data/faiss_index/`.

### 4. Start MCP Tool Servers

Each MCP server runs as an independent process (in separate terminals or backgrounded):

```bash
python -m mro_agent_hub.mcp_servers.product_search_server  # :8001
python -m mro_agent_hub.mcp_servers.knowledge_server       # :8002
python -m mro_agent_hub.mcp_servers.order_server           # :8003
```

### 5. Start the API Server

```bash
python -m mro_agent_hub.api.main  # :8000
```

### 6. Chat

**Simple request:**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: dev-key" \
  -d '{"message": "I need safety gloves for handling chemicals", "session_id": "demo"}'
```

**SSE streaming:**
```bash
curl -N -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: dev-key" \
  -d '{"message": "What PPE do I need for handling refrigerant?", "session_id": "demo"}'
```

**Order history:**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: dev-key" \
  -d '{"message": "Show me recent orders for CUST-001", "session_id": "demo"}'
```

---

## API Reference

### `POST /chat`

Send a message and receive a complete JSON response.

**Headers:**
| Header | Required | Description |
|---|---|---|
| `X-Api-Key` | Yes | API key for authentication |
| `Content-Type` | Yes | `application/json` |

**Request Body:**
```json
{
  "message": "Find me chemical-resistant gloves",
  "session_id": "user-123",
  "customer_id": "CUST-001"
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `message` | string | Yes | User's natural language query |
| `session_id` | string | No | Session ID for conversation isolation (default: `"default"`) |
| `customer_id` | string | No | Customer ID for order lookups |

**Response:**
```json
{
  "response": "Based on your search, I recommend the Ansell AlphaTec 58-335 Chemical-Resistant Nitrile Gloves (MRO-10034)...",
  "session_id": "user-123",
  "agent_used": null
}
```

### `POST /chat/stream`

Send a message and receive a Server-Sent Events (SSE) stream.

Same request format as `/chat`. The response is a stream of SSE events:

```
event: token
data: {"token": "Based"}

event: token
data: {"token": " on"}

event: tool_call
data: {"tool": "search_products", "status": "started"}

event: tool_call
data: {"tool": "search_products", "status": "completed"}

event: token
data: {"token": "I recommend..."}

event: done
data: {"status": "complete"}
```

**Event Types:**
| Event | Description |
|---|---|
| `token` | A single response token for real-time display |
| `tool_call` | Agent is invoking an MCP tool (with `started`/`completed` status) |
| `done` | Stream is complete |
| `error` | An error occurred during processing |

### `GET /health`

Health check endpoint (no authentication required).

```json
{
  "status": "ok",
  "version": "0.1.0",
  "llm_provider": "groq"
}
```

---

## Configuration

All settings are managed through environment variables with the `MRO_` prefix, powered by Pydantic Settings.

| Variable | Default | Description |
|---|---|---|
| `MRO_LLM_PROVIDER` | `groq` | LLM provider: `groq`, `ollama`, `openai`, `anthropic` |
| `MRO_LLM_MODEL` | `meta-llama/llama-4-scout-17b-16e-instruct` | Model name for the selected provider |
| `MRO_GROQ_API_KEY` | — | Groq API key (free at [console.groq.com](https://console.groq.com/)) |
| `MRO_OPENAI_API_KEY` | — | OpenAI API key (if using OpenAI provider) |
| `MRO_ANTHROPIC_API_KEY` | — | Anthropic API key (if using Anthropic provider) |
| `MRO_OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL (if using Ollama provider) |
| `MRO_EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence-transformers model for embeddings |
| `MRO_DATABASE_URL` | `postgresql+asyncpg://...` | Async PostgreSQL connection string |
| `MRO_MCP_PRODUCT_URL` | `http://localhost:8001/mcp` | Product Search MCP server URL |
| `MRO_MCP_KNOWLEDGE_URL` | `http://localhost:8002/mcp` | Knowledge Base MCP server URL |
| `MRO_MCP_ORDER_URL` | `http://localhost:8003/mcp` | Order Tools MCP server URL |
| `MRO_API_KEY` | `dev-key` | API key for authenticating client requests |
| `MRO_API_HOST` | `0.0.0.0` | API server bind address |
| `MRO_API_PORT` | `8000` | API server port |

---

## Deployment

### Docker Compose (Local Development)

Starts PostgreSQL, all 3 MCP servers, and the API server:

```bash
docker compose up --build
```

Services:
| Service | Port | Description |
|---|---|---|
| `postgres` | 5432 | PostgreSQL 16 Alpine with health checks |
| `mcp-product` | 8001 | Product Search MCP server (mounts `data/` volume) |
| `mcp-knowledge` | 8002 | Knowledge Base MCP server |
| `mcp-order` | 8003 | Order Management MCP server |
| `api` | 8000 | FastAPI application server |

### Kubernetes (Production)

The `k8s/` directory contains production-ready manifests:

```bash
kubectl apply -f k8s/
```

**Included manifests:**
- **Deployment** — 4 deployments (API with 2 replicas, 3 MCP servers with 1 replica each)
- **Service** — ClusterIP services for internal communication
- **Health probes** — Readiness (10s initial delay, 5s interval) and liveness (30s initial delay, 10s interval) probes on the API
- **Resource limits** — CPU and memory requests/limits per container
- **Secrets** — Database URL and API key via Kubernetes Secrets

**Resource allocation:**
| Component | CPU Request | CPU Limit | Memory Request | Memory Limit |
|---|---|---|---|---|
| API Server | 250m | 500m | 512Mi | 1Gi |
| Product MCP | 500m | 1000m | 1Gi | 2Gi |
| Knowledge MCP | — | — | — | — |
| Order MCP | — | — | — | — |

The Product Search MCP server has higher resource allocation due to the FAISS index and embedding model loaded in memory.

---

## Evaluation & Testing

### Unit Tests

```bash
pytest tests/ -v
```

**Test suites:**

| Suite | Tests | What it validates |
|---|---|---|
| `test_supervisor_routing.py` | 18 | Intent classification routes product, knowledge, order, and general queries correctly |
| `test_rag_retrieval.py` | 5 | Product catalog loads, categories exist, prices are valid, SKUs are unique, SDS files exist |
| `test_api_streaming.py` | — | API model validation and SSE event structure |

### Agent Quality Evaluation

An automated evaluation harness scores agent responses against expected behavior:

```bash
python -m tests.eval.eval_agent_quality
```

**Evaluation cases:**
1. Product search — checks for specific SKUs, pricing, and protection specs
2. Knowledge retrieval — checks for PPE recommendations and SDS citations
3. Order management — checks for customer info, order IDs, and totals
4. General knowledge — checks for factual accuracy in domain answers

Each case is scored by verifying the presence of expected information in the response, producing a percentage quality score.

---

## Project Structure

```
mro-agent-hub/
├── src/mro_agent_hub/
│   ├── agents/
│   │   ├── llm.py              # Multi-provider LLM factory (Groq/Ollama/OpenAI/Anthropic)
│   │   ├── state.py            # Shared AgentState (TypedDict with message history)
│   │   └── supervisor.py       # LangGraph supervisor graph with 4 agent nodes
│   ├── api/
│   │   ├── main.py             # FastAPI app with /chat, /chat/stream, /health
│   │   └── models.py           # Pydantic request/response schemas
│   ├── mcp_servers/
│   │   ├── product_search_server.py   # FastMCP server: RAG-powered product search
│   │   ├── knowledge_server.py        # FastMCP server: SDS document retrieval
│   │   └── order_server.py            # FastMCP server: order history & availability
│   ├── rag/
│   │   ├── ingest.py           # Product embedding + FAISS index builder
│   │   └── retriever.py        # Semantic search retriever (singleton)
│   ├── db/
│   │   └── models.py           # SQLAlchemy async models (Conversation, Message)
│   └── config.py               # Pydantic Settings (env-driven configuration)
├── data/
│   ├── products.json           # 200+ MRO product catalog with specs
│   └── safety_sheets/          # 10 Safety Data Sheet markdown documents
│       ├── SDS-001.md          #   3M N95 Respirator
│       ├── SDS-002.md          #   Loctite Super Glue (Cyanoacrylate)
│       ├── SDS-003.md          #   WD-40 Multi-Use Product
│       ├── ...
│       └── SDS-010.md          #   Castrol Hyspin AWS 46 Hydraulic Fluid
├── tests/
│   ├── test_supervisor_routing.py     # 18 routing classification tests
│   ├── test_rag_retrieval.py          # 5 RAG pipeline validation tests
│   ├── test_api_streaming.py          # API schema tests
│   └── eval/
│       └── eval_agent_quality.py      # LLM-as-judge evaluation harness
├── k8s/
│   ├── deployment.yaml         # 4 Kubernetes Deployments with health probes
│   └── service.yaml            # ClusterIP Services for internal routing
├── scripts/
│   └── ingest_products.py      # Convenience script for FAISS index building
├── docker-compose.yml          # 5-service local dev environment
├── Dockerfile                  # Multi-stage Python container image
├── pyproject.toml              # Python project config with all dependencies
├── .env.example                # Environment variable template
└── .gitignore
```

---

## How It Works: End-to-End Flow

**Example:** A customer asks *"I need chemical-resistant gloves — what's in stock at my nearest warehouse?"*

```
1. Client sends POST /chat with the message

2. FastAPI server authenticates the API key and creates a session

3. LangGraph Supervisor receives the message
   → LLM classifies intent as "product_search"
   → Routes to Product Search Agent

4. Product Search Agent (ReAct loop):
   a. Calls search_products("chemical-resistant gloves") via MCP
   b. MCP Product Server runs FAISS semantic search
   c. Returns top-5 matching products with relevance scores
   d. Agent synthesizes results into natural language

5. Response streams back to client via SSE:
   → tool_call: search_products started
   → tool_call: search_products completed
   → token: "Based on your search..."
   → token: "I recommend the Ansell AlphaTec..."
   → done: complete
```

---

## Technologies & Frameworks Demonstrated

This project demonstrates proficiency with the following technologies, relevant to applied ML engineering roles in agentic AI:

- **Agentic AI & Multi-Agent Systems** — LangGraph supervisor pattern, ReAct agents, tool-augmented LLMs, conditional routing, state management
- **Retrieval-Augmented Generation (RAG)** — Document embedding, vector indexing, semantic search, context injection, relevance scoring
- **Model Context Protocol (MCP)** — Decoupled tool servers, runtime tool discovery, Streamable HTTP transport, FastMCP framework
- **LLM Integration** — Multi-provider support (Groq, Ollama, OpenAI, Anthropic), prompt engineering, intent classification, few-shot routing
- **Deep Learning & NLP** — Sentence-transformers, dense embeddings, cosine/inner-product similarity, text serialization for retrieval
- **API Design** — FastAPI with SSE streaming, Pydantic validation, OpenAPI specification, async request handling
- **Database** — PostgreSQL (Aurora-compatible), SQLAlchemy 2.0 async ORM, conversation persistence, session management
- **Containerization & Orchestration** — Docker multi-service builds, Docker Compose, Kubernetes Deployments with health probes and resource limits
- **Testing & Evaluation** — pytest unit tests, routing classification tests, RAG validation, LLM-as-judge quality evaluation
- **ML Lifecycle** — From prototyping to deployment, configuration management, monitoring endpoints, iterative improvement

---

## License

MIT

---

<p align="center">
  Built by <a href="https://github.com/hxdoali">Haider Ali</a>
</p>
