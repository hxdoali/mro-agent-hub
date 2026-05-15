from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # LLM provider: "ollama" (free, default) or "openai" or "anthropic"
    llm_provider: str = "ollama"
    llm_model: str = "llama3.2:1b"

    # OpenAI/Anthropic keys (only needed if using those providers)
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # Ollama
    ollama_base_url: str = "http://localhost:11434"

    # Embeddings (always local and free)
    embedding_model: str = "all-MiniLM-L6-v2"

    # FAISS
    faiss_index_path: str = "data/faiss_index"
    products_path: str = "data/products.json"

    # PostgreSQL (Aurora-compatible)
    database_url: str = "postgresql+asyncpg://mro:mro@localhost:5432/mro_agent_hub"
    database_url_sync: str = "postgresql+psycopg2://mro:mro@localhost:5432/mro_agent_hub"

    # MCP server URLs
    mcp_product_url: str = "http://localhost:8001/mcp"
    mcp_knowledge_url: str = "http://localhost:8002/mcp"
    mcp_order_url: str = "http://localhost:8003/mcp"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_key: str = "dev-key"

    model_config = {"env_file": ".env", "env_prefix": "MRO_"}


settings = Settings()
