"""
Pydantic models for the LLM Council system.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime
from enum import Enum


class WorkflowStage(str, Enum):
    """Stages of the council workflow."""
    FIRST_OPINIONS = "first_opinions"
    REVIEW_RANKING = "review_ranking"
    CHAIRMAN_SYNTHESIS = "chairman_synthesis"
    COMPLETED = "completed"


class ModelStatus(str, Enum):
    """Status of a model."""
    AVAILABLE = "available"
    BUSY = "busy"
    UNAVAILABLE = "unavailable"


class QueryRequest(BaseModel):
    """Request model for submitting a query to the council."""
    query: str = Field(..., description="The user's query to be answered by the council")
    include_review: bool = Field(default=True, description="Whether to include the review stage")


class LLMResponse(BaseModel):
    """Response from a single LLM."""
    model_id: str = Field(..., description="Identifier of the model")
    model_name: str = Field(..., description="Display name of the model")
    response: str = Field(..., description="The model's response")
    latency_ms: float = Field(..., description="Response time in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.now)
    token_count: Optional[int] = Field(default=None, description="Estimated token count")


class AnonymizedResponse(BaseModel):
    """Anonymized response for the review stage."""
    anonymous_id: str = Field(..., description="Anonymous identifier (ex : 'Response A')")
    response: str = Field(..., description="The response content")


class ReviewRanking(BaseModel):
    """Ranking provided by a reviewer."""
    reviewer_model: str = Field(..., description="The model that provided the ranking")
    rankings: Dict[str, int] = Field(..., description="Map of anonymous_id to rank (1 = best)")
    reasoning: str = Field(..., description="Explanation for the ranking")
    latency_ms: float = Field(..., description="Time taken for review")


class ChairmanRequest(BaseModel):
    """Request to the Chairman for final synthesis."""
    original_query: str = Field(..., description="The original user query")
    responses: List[LLMResponse] = Field(..., description="All council responses")
    reviews: List[ReviewRanking] = Field(default=[], description="All review rankings")


class ChairmanResponse(BaseModel):
    """Final synthesized response from the Chairman."""
    final_answer: str = Field(..., description="The synthesized final answer")
    summary: str = Field(..., description="Brief summary of the synthesis process")
    model_name: str = Field(..., description="Chairman model name")
    latency_ms: float = Field(..., description="Time taken for synthesis")
    timestamp: datetime = Field(default_factory=datetime.now)


class CouncilSession(BaseModel):
    """Complete session data for a council query."""
    session_id: str = Field(..., description="Unique session identifier")
    query: str = Field(..., description="The original query")
    stage: WorkflowStage = Field(default=WorkflowStage.FIRST_OPINIONS)
    responses: List[LLMResponse] = Field(default=[])
    anonymized_responses: List[AnonymizedResponse] = Field(default=[])
    reviews: List[ReviewRanking] = Field(default=[])
    chairman_response: Optional[ChairmanResponse] = None
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    total_latency_ms: float = Field(default=0.0)


class ModelInfo(BaseModel):
    """Information about an available model."""
    model_name: str
    status: ModelStatus = ModelStatus.AVAILABLE
    endpoint: Optional[str] = None


class HealthCheck(BaseModel):
    """Health check response."""
    status: str = "healthy"
    service: str
    models: List[ModelInfo] = []
    timestamp: datetime = Field(default_factory=datetime.now)
