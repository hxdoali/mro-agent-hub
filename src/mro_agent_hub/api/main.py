"""FastAPI server for the MRO Digital Assistant."""

import json
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage
from sse_starlette.sse import EventSourceResponse

from mro_agent_hub.agents.supervisor import build_graph
from mro_agent_hub.api.models import ChatRequest, ChatResponse, HealthResponse
from mro_agent_hub.config import settings

_graph = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _graph
    print("Building agent graph...")
    _graph = await build_graph()
    print("Agent graph ready")
    yield
    print("Shutting down...")


app = FastAPI(
    title="MRO Agent Hub",
    description="Multi-agent MRO digital assistant powered by LangGraph and MCP tools",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(llm_provider=settings.llm_provider)


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, _key: str = Depends(verify_api_key)):
    """Send a message and get a complete response."""
    if _graph is None:
        raise HTTPException(status_code=503, detail="Agent graph not initialized")

    config = {"configurable": {"thread_id": req.session_id}}
    
    input_messages = [HumanMessage(content=req.message)]
    if req.customer_id:
        input_messages[0].content = f"[Customer ID: {req.customer_id}] {req.message}"

    result = await _graph.ainvoke({"messages": input_messages}, config=config)
    
    response_msg = result["messages"][-1]
    return ChatResponse(
        response=response_msg.content,
        session_id=req.session_id,
    )


@app.post("/chat/stream")
async def chat_stream(req: ChatRequest, _key: str = Depends(verify_api_key)):
    """Send a message and receive an SSE stream of response tokens."""
    if _graph is None:
        raise HTTPException(status_code=503, detail="Agent graph not initialized")

    config = {"configurable": {"thread_id": req.session_id}}
    
    input_messages = [HumanMessage(content=req.message)]
    if req.customer_id:
        input_messages[0].content = f"[Customer ID: {req.customer_id}] {req.message}"

    async def event_generator():
        try:
            async for event in _graph.astream_events(
                {"messages": input_messages},
                config=config,
                version="v2",
            ):
                kind = event["event"]
                
                if kind == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    if hasattr(chunk, "content") and chunk.content:
                        yield {
                            "event": "token",
                            "data": json.dumps({"token": chunk.content}),
                        }
                
                elif kind == "on_tool_start":
                    yield {
                        "event": "tool_call",
                        "data": json.dumps({
                            "tool": event["name"],
                            "status": "started",
                        }),
                    }
                
                elif kind == "on_tool_end":
                    yield {
                        "event": "tool_call",
                        "data": json.dumps({
                            "tool": event["name"],
                            "status": "completed",
                        }),
                    }

            yield {"event": "done", "data": json.dumps({"status": "complete"})}
        
        except Exception as e:
            yield {
                "event": "error",
                "data": json.dumps({"error": str(e)}),
            }

    return EventSourceResponse(event_generator())


def main():
    import uvicorn
    uvicorn.run(
        "mro_agent_hub.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )


if __name__ == "__main__":
    main()
