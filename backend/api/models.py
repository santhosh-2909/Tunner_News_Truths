"""
Pydantic models for API request/response schemas.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class AnalyzeRequest(BaseModel):
    """Request model for /analyze endpoint."""
    text: str = Field(..., min_length=1, max_length=5000, description="Message text to analyze")

    class Config:
        json_schema_extra = {
            "example": {
                "text": "URGENT: Forward this to 10 people or you'll have bad luck!"
            }
        }


class FeedbackRequest(BaseModel):
    """Request model for /feedback endpoint."""
    text: str = Field(..., description="Original message text")
    predicted: str = Field(..., description="Our prediction: FAKE or REAL")
    correct: str = Field(..., description="User's correct label: FAKE or REAL")

    class Config:
        json_schema_extra = {
            "example": {
                "text": "URGENT: Forward this to 10 people!",
                "predicted": "FAKE",
                "correct": "FAKE"
            }
        }


class HealthResponse(BaseModel):
    """Response model for /health endpoint."""
    status: str = "ok"
    timestamp: Optional[str] = None


class PredictionDetail(BaseModel):
    """Detailed prediction breakdown."""
    ml_probability: float = Field(..., ge=0.0, le=1.0)
    heuristic_triggered: bool
    pattern_match_score: float = Field(..., ge=0.0, le=1.0)


class AnalyzeResponse(BaseModel):
    """Response model for /analyze endpoint."""
    risk: float = Field(..., ge=0.0, le=1.0, description="Final risk score (0-1)")
    label: str = Field(..., description="Risk level: LOW, MEDIUM, or HIGH")
    explanation: List[str] = Field(..., description="List of reasons explaining the risk")
    details: PredictionDetail = Field(..., description="Detailed breakdown of contributing factors")
    message_id: Optional[str] = Field(None, description="Database ID of stored message")

    class Config:
        json_schema_extra = {
            "example": {
                "risk": 0.85,
                "label": "HIGH",
                "explanation": [
                    "Machine learning model predicts this is likely fake (confidence: 87%).",
                    "Contains urgent/emotional language: 'URGENT'.",
                    "No verifiable source found (no URL or citation)."
                ],
                "details": {
                    "ml_probability": 0.87,
                    "heuristic_triggered": True,
                    "pattern_match_score": 0.0
                },
                "message_id": "64a1b2c3d4e5f67890123456"
            }
        }


class FeedbackResponse(BaseModel):
    """Response model for /feedback endpoint."""
    success: bool
    message: str
    feedback_id: Optional[str] = None


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str
    detail: Optional[str] = None
