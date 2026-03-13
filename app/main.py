import logging

from fastapi import FastAPI, Depends, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import sys


from dotenv import load_dotenv
load_dotenv()

from app.core.config import settings
from app.core.observability import init_observability
from app.api import router as agent_router



# Setup logging
logging.basicConfig(stream=sys.stdout, level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.project_name,
    description="AWS AI Engineer Technical Test - AgentCore API",
    version="1.0.0"
)

# CORS Middleware (important for Web/Notebook interactions)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Initialize observability and other dependencies."""
    logger.info("Initializing AgentCore Backend...")
    init_observability()

@app.get("/health")
async def health_check():
    """Simple health check endpoint."""
    return {"status": "ok", "project": settings.project_name}

# Include API routers
app.include_router(agent_router, prefix="/api/v1")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
