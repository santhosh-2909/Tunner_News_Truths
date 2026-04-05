"""
Inference module for fake news detection.
Provides predict() function for loading model and making predictions.
"""

import os
import sys
import joblib
from typing import Dict

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.utils.preprocessing import clean_text

MODEL_DIR = os.path.dirname(__file__)

# Global variables for lazy loading
_model = None
_vectorizer = None


def load_model():
    """
    Load the trained model pipeline from disk.
    Returns the loaded pipeline.
    """
    global _model
    if _model is None:
        model_path = os.path.join(MODEL_DIR, 'model.pkl')
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model not found at {model_path}. Please train the model first.")
        _model = joblib.load(model_path)
    return _model


def predict(text: str) -> Dict:
    """
    Predict whether a given text is fake or real.

    Args:
        text: Input message string

    Returns:
        Dictionary with:
        - 'probability': float (0-1, probability of being FAKE)
        - 'label': 'FAKE' or 'REAL'
        - 'confidence': float (max(prob, 1-prob))
    """
    if not isinstance(text, str) or not text.strip():
        return {
            'probability': 0.0,
            'label': 'REAL',
            'confidence': 0.0
        }

    # Preprocess
    cleaned = clean_text(text)

    # Load model and predict
    pipeline = load_model()
    proba = pipeline.predict_proba([cleaned])[0]
    prob_fake = proba[1]  # Class 1 is FAKE

    label = 'FAKE' if prob_fake >= 0.5 else 'REAL'
    confidence = max(prob_fake, 1 - prob_fake)

    return {
        'probability': float(prob_fake),
        'label': label,
        'confidence': float(confidence)
    }


def predict_batch(texts: list) -> list:
    """
    Predict on multiple texts.

    Args:
        texts: List of strings

    Returns:
        List of prediction dictionaries
    """
    return [predict(text) for text in texts]


if __name__ == "__main__":
    # Test the model with sample inputs
    print("🧪 Testing model predictions...")

    test_samples = [
        "URGENT: Forward this to 10 people or you'll have bad luck!",
        "The meeting is scheduled for tomorrow at 3 PM.",
        "BREAKING: Scientists discover lemon water cures cancer!",
        "Weather forecast: expecting rain this afternoon.",
        "SHOCKING: This common household item is actually poisoning you!"
    ]

    for text in test_samples:
        result = predict(text)
        print(f"\n📝 Text: {text[:60]}...")
        print(f"   Prediction: {result['label']} (probability: {result['probability']:.3f})")
