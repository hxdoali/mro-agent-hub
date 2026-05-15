"""API request and response models."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., description="User message text")
    session_id: str = Field(default="default", description="Session ID for conversation isolation")
    customer_id: str | None = Field(default=None, description="Optional customer ID for order lookups")


class ChatResponse(BaseModel):
    response: str
    session_id: str
    agent_used: str | None = None


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"
    llm_provider: str
