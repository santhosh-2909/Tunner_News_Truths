#!/usr/bin/env python3
"""
Comprehensive test suite for the Fake News Detection MVP.
Run this after installing dependencies to verify everything works.
"""

import sys
import os
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).parent


def print_section(title):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def run_command(cmd, cwd=None):
    """Run a shell command and return exit code."""
    print(f"\n$ {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=cwd or BASE_DIR, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print("STDERR:", result.stderr)
    return result.returncode


def check_dependencies():
    """Check if Python dependencies are installed."""
    print_section("🔍 Checking Dependencies")

    required = ['fastapi', 'uvicorn', 'pymongo', 'sklearn', 'nltk', 'spacy', 'numpy', 'pandas']
    missing = []

    for pkg in required:
        try:
            __import__(pkg.replace('-', '_'))
            print(f"✅ {pkg}")
        except ImportError:
            print(f"❌ {pkg} - MISSING")
            missing.append(pkg)

    if missing:
        print(f"\n⚠️  Missing packages: {', '.join(missing)}")
        print("Run: pip install -r requirements.txt")
        return False
    else:
        print("\n✅ All dependencies installed")
        return True


def test_preprocessing():
    """Run preprocessing tests."""
    print_section("🧪 Testing Preprocessing")

    result = run_command("python3 -m pytest tests/test_preprocessing.py -q")
    return result == 0


def test_heuristics():
    """Run heuristic tests."""
    print_section("🧪 Testing Heuristic Engine")

    result = run_command("python3 -m pytest tests/test_heuristics.py -q")
    return result == 0


def test_risk_scorer():
    """Run risk scorer tests."""
    print_section("🧪 Testing Risk Scorer")

    result = run_command("python3 -m pytest tests/test_risk_scorer.py -q")
    return result == 0


def test_model_training():
    """Test model training (or check if trained model exists)."""
    print_section("🤖 Checking ML Model")

    model_path = BASE_DIR / 'model' / 'model.pkl'
    vectorizer_path = BASE_DIR / 'model' / 'vectorizer.pkl'

    if model_path.exists() and vectorizer_path.exists():
        print(f"✅ Model files exist:\n   - {model_path}\n   - {vectorizer_path}")
        # Try to load and do a quick prediction
        print("\n   Testing model prediction...")
        sys.path.insert(0, str(BASE_DIR / 'model'))
        try:
            from predict import predict
            result = predict("This is a test message")
            print(f"   ✅ Prediction works: {result}")
            return True
        except Exception as e:
            print(f"   ❌ Prediction failed: {e}")
            return False
    else:
        print(f"⚠️  Model not trained yet.")
        print("   Run: python3 model/train.py")
        return None  # Not a failure, just not trained


def start_backend_server():
    """Provide instructions to start the backend server."""
    print_section("🚀 Backend Server")
    print("To start the backend server:")
    print("  python3 -m uvicorn backend.main:app --reload")
    print("\nThen the API will be available at:")
    print("  - API docs: http://localhost:8000/docs")
    print("  - API endpoint: http://localhost:8000/api/v1/analyze")
    print("  - Frontend: http://localhost:8000/app (if frontend is mounted)")
    return True


def main():
    print("╔════════════════════════════════════════════════════════════╗")
    print("║   Behavior-Aware Fake News Detection MVP - Test Suite    ║")
    print("╚════════════════════════════════════════════════════════════╝")

    results = {
        'dependencies': False,
        'preprocessing': False,
        'heuristics': False,
        'risk_scorer': False,
        'model': None,
        'server_ready': False
    }

    # 1. Dependencies
    results['dependencies'] = check_dependencies()

    # 2. Preprocessing tests
    if results['dependencies']:
        results['preprocessing'] = test_preprocessing()
    else:
        print("\n⏭️  Skipping tests (dependencies missing)")

    # 3. Heuristic tests (only if dependencies ok)
    if results['dependencies']:
        results['heuristics'] = test_heuristics()

    # 4. Risk scorer tests
    if results['dependencies']:
        results['risk_scorer'] = test_risk_scorer()

    # 5. Model check
    results['model'] = test_model_training()

    # 6. Server instructions
    results['server_ready'] = start_backend_server()

    # Summary
    print_section("📊 Test Summary")
    print(f"Dependencies:  {'✅' if results['dependencies'] else '❌'}")
    print(f"Preprocessing: {'✅' if results['preprocessing'] else '❌'}")
    print(f"Heuristics:    {'✅' if results['heuristics'] else '❌'}")
    print(f"Risk Scorer:   {'✅' if results['risk_scorer'] else '❌'}")
    print(f"Model:         {'✅' if results['model'] else ('⚠️  NOT TRAINED' if results['model'] is None else '❌')}")
    print(f"Server:        {'✅' if results['server_ready'] else '❌'}")
    print_section("")

    # Final verdict
    all_core_pass = all([
        results['dependencies'],
        results['preprocessing'],
        results['heuristics'],
        results['risk_scorer']
    ])

    if all_core_pass and results['model'] and results['server_ready']:
        print("🎉 MVP is ready to run!")
        print("\nNext steps:")
        print("  1. Start MongoDB (localhost:27017)")
        print("  2. Start backend: python3 -m uvicorn backend.main:app --reload")
        print("  3. Open http://localhost:8000/app in browser")
        print("  4. Test with example messages")
    elif all_core_pass:
        print("✅ Core components ready")
        if results['model'] is None:
            print("   ⬇️  Train the model: python3 model/train.py")
    else:
        print("❌ Some components failed. See errors above.")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
