# MRO Agent Hub

Multi-agent MRO (Maintenance, Repair & Operations) digital assistant powered by LangGraph, MCP tools, and RAG.

A production-ready chatbot that uses a **supervisor multi-agent pattern** to route customer queries to specialized agents — each with domain-specific tools served via the **Model Context Protocol (MCP)**.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        User / Client                        │
│                    (curl, UI, or SDK)                        │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP / SSE
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Server (:8000)                    │
│              POST /chat  •  POST /chat/stream                │
│              Session management  •  API key auth             │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│               LangGraph Supervisor Agent                     │
│         Classifies intent → routes to specialist             │
├──────────────┬──────────────────┬───────────────────────────┤
│              │                  │                            │
▼              ▼                  ▼                            ▼
┌──────────┐ ┌──────────────┐ ┌──────────┐          ┌────────────┐
│ Product  │ │  Knowledge   │ │  Order   │          │   Direct   │
│ Search   │ │    Agent     │ │  Agent   │          │  Response  │
│  Agent   │ │              │ │          │          │            │
└────┬─────┘ └──────┬───────┘ └────┬─────┘          └────────────┘
     │ MCP          │ MCP          │ MCP
     ▼              ▼              ▼
┌──────────┐ ┌──────────────┐ ┌──────────┐
│ Product  │ │  Knowledge   │ │  Order   │
│  Search  │ │    Base      │ │  Tools   │
│  Server  │ │   Server     │ │  Server  │
│  :8001   │ │   :8002      │ │  :8003   │
└────┬─────┘ └──────┬───────┘ └──────────┘
     │              │
     ▼              ▼
┌──────────┐ ┌──────────────┐
│  FAISS   │ │ Safety Data  │
│  Vector  │ │   Sheets     │
│  Store   │ │  (Markdown)  │
└──────────┘ └──────────────┘

         ┌──────────────┐
         │  PostgreSQL   │
         │   (Aurora)    │
         │  :5432        │
         └──────────────┘
```

## Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Agent Orchestration | LangGraph | Supervisor multi-agent graph with state management |
| Tool Protocol | MCP (Model Context Protocol) | Modular, hot-swappable tool servers |
| LLM | Ollama (free) / OpenAI / Anthropic | Configurable provider — defaults to free local inference |
| Embeddings | sentence-transformers | Local embeddings (all-MiniLM-L6-v2) — free |
| Vector Store | FAISS | Semantic search over 200+ MRO products |
| API Framework | FastAPI | SSE streaming, session management, API key auth |
| Database | PostgreSQL | Conversation persistence, LangGraph checkpointing (Aurora-compatible) |
| Containerization | Docker + Docker Compose | Local dev environment |
| Orchestration | Kubernetes | Production deployment manifests |

## Quick Start

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.ai) installed (for free local LLM)
- Docker + Docker Compose (for PostgreSQL)

### 1. Install

```bash
cd mro-agent-hub
pip install -e .
```

### 2. Pull a free LLM via Ollama

```bash
ollama pull llama3
```

### 3. Ingest the product catalog

```bash
python -m mro_agent_hub.rag.ingest
```

### 4. Start services

```bash
# Start PostgreSQL
docker compose up postgres -d

# Start MCP tool servers (in separate terminals)
python -m mro_agent_hub.mcp_servers.product_search_server
python -m mro_agent_hub.mcp_servers.knowledge_server
python -m mro_agent_hub.mcp_servers.order_server

# Start the API server
python -m mro_agent_hub.api.main
```

Or run everything at once:

```bash
docker compose up
```

### 5. Chat

```bash
# Simple request
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-key" \
  -d '{"message": "Find me safety glasses for chemical protection", "session_id": "demo"}'

# SSE streaming
curl -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-key" \
  -d '{"message": "What PPE do I need for handling refrigerant?", "session_id": "demo"}'
```

## Configuration

All settings are configurable via environment variables (prefix: `MRO_`):

```bash
# LLM Provider: ollama (free), openai, anthropic
MRO_LLM_PROVIDER=ollama
MRO_LLM_MODEL=llama3

# Only needed for paid providers
MRO_OPENAI_API_KEY=sk-...
MRO_ANTHROPIC_API_KEY=sk-ant-...
```

See `.env.example` for the full list.

## Agent Capabilities

| Agent | Tools | Handles |
|-------|-------|---------|
| **Product Search** | `search_products`, `get_product_details`, `compare_products`, `browse_category` | Product recommendations, specs, comparisons |
| **Knowledge** | `get_safety_sheet`, `search_safety_docs`, `get_ppe_requirements` | Safety data sheets, compliance, PPE guidance |
| **Order** | `get_order_history`, `suggest_reorder`, `check_availability` | Order tracking, reorder suggestions, stock checks |

## Testing

```bash
# Unit tests
pytest tests/ -v

# Agent quality evaluation (requires running server)
python -m tests.eval.eval_agent_quality
```

## Docker Deployment

```bash
# Build and run all services
docker compose up --build

# Or deploy to Kubernetes
kubectl apply -f k8s/
```

## Project Structure

```
mro-agent-hub/
├── src/mro_agent_hub/
│   ├── api/              # FastAPI server with SSE streaming
│   ├── agents/           # LangGraph supervisor + specialist agents
│   ├── mcp_servers/      # 3 MCP tool servers (product, knowledge, order)
│   ├── rag/              # FAISS ingestion and retrieval
│   ├── db/               # PostgreSQL models (Aurora-compatible)
│   └── config.py         # Pydantic settings (env-driven)
├── data/
│   ├── products.json     # 200+ MRO product catalog
│   └── safety_sheets/    # Safety Data Sheet documents
├── tests/
│   ├── test_*.py         # Unit tests
│   └── eval/             # LLM-as-judge quality evaluation
├── k8s/                  # Kubernetes deployment manifests
├── docker-compose.yml    # Local dev with PostgreSQL + all services
└── Dockerfile
```
