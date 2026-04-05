"""
API Routes definitions.
Handles /analyze, /feedback, /health endpoints.
"""

import time
from datetime import datetime
from fastapi import APIRouter, HTTPException, Request
from pydantic import ValidationError

from .models import (
    AnalyzeRequest, FeedbackRequest, HealthResponse,
    AnalyzeResponse, FeedbackResponse, ErrorResponse
)
from backend.services import database, ml_predictor, heuristic, pattern_matcher, risk_scorer, explanation
from backend.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    Returns OK if the service is running.
    """
    return HealthResponse(
        status="ok",
        timestamp=datetime.utcnow().isoformat()
    )


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_message(request: AnalyzeRequest):
    """
    Analyze a message for fake news risk.

    Process:
    1. ML prediction
    2. Heuristic checks
    3. Pattern matching
    4. Risk aggregation
    5. Explanation generation
    6. Log to database
    """
    start_time = time.time()
    text = request.text.strip()

    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    logger.info(f"🔍 Analyzing message: {text[:100]}...")

    try:
        # 1. ML Prediction
        ml_result = ml_predictor.get_ml_predictor().predict(text)
        ml_prob = ml_result.get('probability', 0.5)
        ml_label = ml_result.get('label', 'REAL')
        ml_confidence = ml_result.get('confidence', 0.5)

        # 2. Heuristic Check
        heuristic_result = heuristic.get_heuristic_engine().evaluate(text)
        heuristic_triggered = heuristic_result['triggered']
        heuristic_reasons = heuristic_result['reasons']

        # 3. Pattern Matching
        pattern_result = pattern_matcher.get_pattern_matcher().find_best_match(text)
        pattern_score = pattern_result['similarity'] if pattern_result['matched'] else 0.0
        pattern_matched = pattern_result['matched']
        pattern_match_text = pattern_result.get('match_text')

        # 4. Risk Aggregation
        risk_result = risk_scorer.get_risk_scorer().compute_risk(
            ml_probability=ml_prob,
            heuristic_triggered=heuristic_triggered,
            pattern_score=pattern_score
        )
        risk_score = risk_result['score']
        risk_level = risk_result['level']

        # 5. Explanation Generation
        explanation_list = explanation.get_explanation_generator().generate_explanation(
            ml_label=ml_label,
            ml_confidence=ml_confidence,
            heuristic_triggered=heuristic_triggered,
            heuristic_reasons=heuristic_reasons,
            pattern_matched=pattern_matched,
            pattern_similarity=pattern_score,
            pattern_match_text=pattern_match_text
        )

        # 6. Save to Database
        message_data = {
            'text': text,
            'timestamp': datetime.utcnow(),
            'prediction': {
                'ml_probability': ml_prob,
                'ml_label': ml_label,
                'confidence': ml_confidence
            },
            'heuristic_triggered': heuristic_triggered,
            'heuristic_reasons': heuristic_reasons,
            'pattern_match': {
                'matched': pattern_matched,
                'score': pattern_score,
                'match_text': pattern_match_text
            },
            'risk_score': risk_score,
            'risk_level': risk_level,
            'explanation': explanation_list,
            'processing_time_sec': time.time() - start_time
        }

        message_id = database.get_database().save_message(message_data)

        # Prepare response
        response = AnalyzeResponse(
            risk=risk_score,
            label=risk_level,
            explanation=explanation_list,
            details={
                'ml_probability': round(ml_prob, 4),
                'heuristic_triggered': heuristic_triggered,
                'pattern_match_score': round(pattern_score, 4)
            },
            message_id=message_id
        )

        elapsed = time.time() - start_time
        logger.info(f"✅ Analysis complete: risk={risk_score:.3f}, level={risk_level}, time={elapsed:.3f}s")

        return response

    except Exception as e:
        logger.error(f"❌ Analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/feedback", response_model=FeedbackResponse)
async def submit_feedback(request: FeedbackRequest):
    """
    Submit user feedback about a prediction.

    This allows the system to learn and improve over time.
    """
    try:
        text = request.text.strip()
        predicted = request.predicted.strip().upper()
        correct = request.correct.strip().upper()

        # Validate labels
        if predicted not in ['FAKE', 'REAL']:
            raise HTTPException(status_code=400, detail="predicted must be 'FAKE' or 'REAL'")
        if correct not in ['FAKE', 'REAL']:
            raise HTTPException(status_code=400, detail="correct must be 'FAKE' or 'REAL'")

        feedback_data = {
            'message_text': text,
            'predicted_label': predicted,
            'user_label': correct,
            'timestamp': datetime.utcnow()
        }

        feedback_id = database.get_database().save_feedback(feedback_data)

        logger.info(f"📝 Feedback received: predicted={predicted}, correct={correct}")

        return FeedbackResponse(
            success=True,
            message="Thank you for your feedback!",
            feedback_id=feedback_id
        )

    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"❌ Feedback save failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save feedback: {str(e)}")


@router.get("/stats")
async def get_stats():
    """
    Optional endpoint: Get usage statistics.
    Can be extended to provide more analytics.
    """
    try:
        db = database.get_database()
        total_messages = db.messages_collection.count_documents({}) if db.messages_collection else 0
        feedback_stats = db.get_feedback_stats() if db.messages_collection else {}

        return {
            'total_messages_analyzed': total_messages,
            'feedback_stats': feedback_stats,
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"❌ Stats retrieval failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve stats")
