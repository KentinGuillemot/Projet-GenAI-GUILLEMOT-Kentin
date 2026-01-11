"""
LLM Council - Main Application Entry Point
Runs the FastAPI server with the council API and frontend.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from contextlib import asynccontextmanager
import uvicorn, os

from src.api.council import router as council_router
from src.services import ollama_service
from src.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """

    print("🚀 Starting LLM Council...")
    print(f"Ollama URL: {settings.ollama_base_url}")
    print(f"Council Models: {', '.join(settings.council_models)}")
    print(f"Chairman Model: {settings.chairman_model}")
    
    if await ollama_service.health_check():
        print("✅ Ollama connection successful")
        
        models = await ollama_service.list_models()
        print(f"Available models: {', '.join(models) if models else 'None found'}")
        
        # Check if council models are available
        missing = [m for m in settings.council_models if m not in models]
        if missing:
            print(f"Missing models: {', '.join(missing)}")
            print("Run 'ollama pull <model>' to download them")
    else:
        print("Could not connect to Ollama")
        print("Make sure Ollama is running: ollama serve")
    
    yield
    
    print("Shutting down LLM Council...")


app = FastAPI(
    title="LLM Council",
    description="A distributed multi-LLM system for collaborative reasoning",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(council_router)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the frontend."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


def main():
    """Run the main application server."""

    print("""
    ============================================
                    LLM COUNCIL                        
        Local Multi-LLM Collaborative System          
    ============================================
    """)
    
    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )


if __name__ == "__main__":
    main()
