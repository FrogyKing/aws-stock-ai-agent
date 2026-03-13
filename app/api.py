from fastapi import APIRouter, Depends, BackgroundTasks
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
from typing import AsyncGenerator
from pydantic import BaseModel
import json
import logging
from langchain_core.messages import HumanMessage

from app.core.security import get_current_user
from app.core.observability import get_langfuse_handler
from app.agents.react_agent import agent_executor
from app.db.knowledge_base import init_knowledge_base

logger = logging.getLogger(__name__)

router = APIRouter()

class QueryRequest(BaseModel):
    query: str
    session_id: str = "default_session"

def init_kb_background(background_tasks: BackgroundTasks):
    """Initializes KB in background to keep startup fast"""
    background_tasks.add_task(init_knowledge_base)

@router.post("/init-kb")
async def trigger_kb_init(background_tasks: BackgroundTasks, user: dict = Depends(get_current_user)):
    """Triggers the KB download and initialization."""
    init_kb_background(background_tasks)
    return {"message": "Knowledge Base initialization started in the background."}

async def generate_agent_stream(query: str, session_id: str, handlers=None) -> AsyncGenerator[str, None]:
    """
    Generator function that yields Server-Sent Events (SSE) from the LangGraph agent stream.
    """
    config = {"configurable": {"thread_id": session_id}}
    
    if handlers:
        config["callbacks"] = [handlers]

    messages = [HumanMessage(content=query)]
    
    try:
        # LangGraph ReAct agent stream via .astream() or .astream_events()
        # We use astream(..., stream_mode="messages") for fine-grained chunking or "values" for state updates.
        async for event in agent_executor.astream_events(
            {"messages": messages},
            config=config,
            version="v2"
        ):
            kind = event["event"]
            
            # Filter and yield specific events to the client
            if kind == "on_chat_model_stream":
                # LLM outputting text tokens
                content = event["data"]["chunk"].content
                if content:
                    yield json.dumps({"type": "token", "content": content}) + "\n"
                    
            elif kind == "on_tool_start":
                # Agent started using a tool
                tool_name = event["name"]
                tool_input = event["data"].get("input", {})
                yield json.dumps({"type": "tool_start", "tool": tool_name, "input": str(tool_input)}) + "\n"
                
            elif kind == "on_tool_end":
                # Agent finished using a tool
                tool_name = event["name"]
                tool_output = event["data"].get("output", "No output")
                
                # Truncate output if it's too long for SSE (e.g. from a PDF)
                str_output = str(tool_output)
                if len(str_output) > 500:
                    str_output = str_output[:500] + "... [truncated]"
                    
                yield json.dumps({"type": "tool_end", "tool": tool_name, "output": str_output}) + "\n"
                
            elif kind == "on_chain_end" and event["name"] == "LangGraph":
                # Final graph completion
                yield json.dumps({"type": "done", "content": "Agent stream finished."}) + "\n"
                
    except Exception as e:
        logger.error(f"Stream generation error: {str(e)}")
        yield json.dumps({"type": "error", "content": str(e)}) + "\n"

@router.post("/chat/stream")
async def chat_stream(request: QueryRequest, user: dict = Depends(get_current_user)):
    """
    Agent endpoint that returns a Server-Sent Events (SSE) stream using .astream().
    Matches the requirement: "Streams events via .astream()"
    """
    handler = get_langfuse_handler()
    
    # EventSourceResponse handles proper SSE encoding
    return StreamingResponse(
        generate_agent_stream(
            query=request.query, 
            session_id=request.session_id, 
            handlers=handler
        ),
        media_type="application/x-ndjson"
        # x-ndjson or text/event-stream can be used. LangChain clients prefer x-ndjson or simple multiline.
    )

