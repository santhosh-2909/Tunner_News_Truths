"""
Train Logistic Regression model with TF-IDF for fake news detection.
Combines multiple datasets for training.
"""

import os
import sys
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report
from sklearn.pipeline import Pipeline
import joblib

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.utils.preprocessing import preprocess_for_training

# Configuration
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
MODEL_DIR = os.path.dirname(__file__)
MAX_FEATURES = 5000
NGRAM_RANGE = (1, 2)
TEST_SIZE = 0.2
RANDOM_STATE = 42


def load_datasets():
    """
    Load and combine all training datasets.
    Returns combined DataFrame with 'text' and 'label' columns.
    """
    datasets = []

    # ISOT fake news
    isot_fake = os.path.join(DATA_DIR, 'isot_fake.csv')
    isot_real = os.path.join(DATA_DIR, 'isot_real.csv')

    if os.path.exists(isot_fake) and os.path.exists(isot_real):
        df_fake = pd.read_csv(isot_fake)
        df_real = pd.read_csv(isot_real)
        df_fake['label'] = 'FAKE'
        df_real['label'] = 'REAL'
        datasets.append(pd.concat([df_fake, df_real], ignore_index=True))
        print(f"✅ Loaded ISOT: {len(df_fake)} fake + {len(df_real)} real")

    # LIAR dataset
    liar_path = os.path.join(DATA_DIR, 'liar_train.csv')
    if os.path.exists(liar_path):
        df_liar = pd.read_csv(liar_path)
        # Map LIAR labels: convert 'MIXED', 'PARTIALLY TRUE' to FAKE for binary classification
        # Keep only clear TRUE/FALSE examples
        df_liar['label'] = df_liar['label'].map({
            'REAL': 'REAL',
            'MIXED': 'FAKE',
            'FALSE': 'FAKE'
        }).fillna('FAKE')  # Anything else treat as fake
        df_liar = df_liar[['text', 'label']]
        datasets.append(df_liar)
        print(f"✅ Loaded LIAR: {len(df_liar)} samples")

    # WhatsApp messages
    whatsapp_path = os.path.join(DATA_DIR, 'whatsapp_messages.csv')
    if os.path.exists(whatsapp_path):
        df_wa = pd.read_csv(whatsapp_path)
        # Ensure FAKE/REAL labels match
        df_wa['label'] = df_wa['label'].map({'FAKE': 'FAKE', 'REAL': 'REAL'})
        datasets.append(df_wa)
        print(f"✅ Loaded WhatsApp: {len(df_wa)} samples")

    # Combine all
    if not datasets:
        raise ValueError("No dataset files found in model/data/")

    combined = pd.concat(datasets, ignore_index=True)

    # Binary encoding: FAKE=1, REAL=0
    combined['label_binary'] = combined['label'].map({'FAKE': 1, 'REAL': 0})

    print(f"\n📊 Total dataset: {len(combined)} samples")
    print(f"   Fake (1): {combined['label_binary'].sum()}")
    print(f"   Real (0): {len(combined) - combined['label_binary'].sum()}")

    return combined


def train_model(df):
    """
    Train TF-IDF + Logistic Regression model.
    """
    print("\n🔄 Preprocessing text...")
    X_clean = preprocess_for_training(df['text'].tolist())
    y = df['label_binary'].values

    print("🔀 Splitting train/test...")
    X_train, X_test, y_train, y_test = train_test_split(
        X_clean, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )

    print("📈 Training TF-IDF vectorizer...")
    vectorizer = TfidfVectorizer(
        max_features=MAX_FEATURES,
        ngram_range=NGRAM_RANGE,
        stop_words='english'
    )

    print("🤖 Training Logistic Regression...")
    model = LogisticRegression(
        C=1.0,
        max_iter=1000,
        class_weight='balanced',
        random_state=RANDOM_STATE
    )

    # Combined pipeline: TF-IDF then Logistic Regression
    pipeline = Pipeline([
        ('tfidf', vectorizer),
        ('clf', model)
    ])

    print("   Fitting pipeline...")
    pipeline.fit(X_train, y_train)

    print("\n📊 Evaluating model...")
    y_pred = pipeline.predict(X_test)
    y_pred_proba = pipeline.predict_proba(X_test)[:, 1]

    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred)
    recall = recall_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred)

    print(f"   Accuracy:  {accuracy:.4f}")
    print(f"   Precision: {precision:.4f}")
    print(f"   Recall:    {recall:.4f}")
    print(f"   F1-Score:  {f1:.4f}")

    print("\n   Detailed Classification Report:")
    print(classification_report(y_test, y_pred, target_names=['REAL', 'FAKE']))

    # Check success criteria
    if accuracy < 0.75:
        print("\n⚠️  WARNING: Accuracy below 75%. Consider adding more data or features.")
    else:
        print("\n✅ Model meets accuracy target (>75%)")

    return pipeline, accuracy


def save_artifacts(pipeline, accuracy):
    """
    Save trained model and vectorizer to disk.
    """
    print("\n💾 Saving model artifacts...")

    # Save entire pipeline (contains both vectorizer and classifier)
    model_path = os.path.join(MODEL_DIR, 'model.pkl')
    joblib.dump(pipeline, model_path)
    print(f"   Saved pipeline to: {model_path}")

    # Also save separately for clarity
    vectorizer = pipeline.named_steps['tfidf']
    classifier = pipeline.named_steps['clf']

    vectorizer_path = os.path.join(MODEL_DIR, 'vectorizer.pkl')
    joblib.dump(vectorizer, vectorizer_path)
    print(f"   Saved vectorizer to: {vectorizer_path}")

    classifier_path = os.path.join(MODEL_DIR, 'classifier.pkl')
    joblib.dump(classifier, classifier_path)
    print(f"   Saved classifier to: {classifier_path}")

    # Save metadata
    metadata = {
        'accuracy': float(accuracy),
        'max_features': MAX_FEATURES,
        'ngram_range': NGRAM_RANGE,
        'training_samples': len(pd.concat([pd.read_csv(os.path.join(DATA_DIR, f)) for f in os.listdir(DATA_DIR) if f.endswith('.csv')]))
    }
    metadata_path = os.path.join(MODEL_DIR, 'metadata.joblib')
    joblib.dump(metadata, metadata_path)
    print(f"   Saved metadata to: {metadata_path}")

    print("\n✅ Model training complete!")


def main():
    print("=" * 60)
    print("🚀 Starting Fake News Detection Model Training")
    print("=" * 60)

    try:
        # Load data
        df = load_datasets()

        # Train model
        pipeline, accuracy = train_model(df)

        # Save artifacts
        save_artifacts(pipeline, accuracy)

        print("\n🎉 Training pipeline complete!")
        print("\nNext steps:")
        print("  1. Test the model: python model/predict.py")
        print("  2. Start the backend: python -m uvicorn backend.main:app --reload")

    except Exception as e:
        print(f"\n❌ Training failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
