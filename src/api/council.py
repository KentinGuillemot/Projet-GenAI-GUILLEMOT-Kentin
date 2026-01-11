"""
API endpoints for the LLM Council system.
"""

from fastapi import APIRouter, HTTPException
from src.models import (
    QueryRequest, 
    CouncilSession,
    HealthCheck, 
)
from src.services.council_service import council_service
from src.services import ollama_service
from src.config import get_council_members

router = APIRouter(prefix="/api", tags=["Council"])


@router.get("/health", response_model=HealthCheck)
async def health_check():
    """Check the health of the council service and all models."""
    models = []
    council_members = get_council_members()
    
    for member in council_members:
        model_info = await ollama_service.check_model_health(member.model_name)
        models.append(model_info)
    
    return HealthCheck(
        status="healthy",
        service="LLM Council",
        models=models
    )

@router.post("/council/query", response_model=CouncilSession)
async def submit_query(request: QueryRequest):
    """
    Submit a query to the LLM Council.
    Runs the complete 3-stage workflow and returns the session with all results.
    """
    try:
        session = await council_service.run_full_council(
            query=request.query,
            include_review=request.include_review
        )
        return session
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

