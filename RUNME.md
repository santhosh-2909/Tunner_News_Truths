# Behavior-Aware Fake News Detection MVP - Quick Start Guide

## What You Have

A complete MVP that:
- ✅ **Trains** a Logistic Regression model on fake news datasets (ISOT, LIAR, WhatsApp samples)
- ✅ **Serves** a FastAPI backend with `/analyze` and `/feedback` endpoints
- ✅ **Applies** heuristic rules for urgent language, formatting, and source absence
- ✅ **Matches** patterns against known fake messages
- ✅ **Aggregates** signals into a risk score (0-1)
- ✅ **Explains** predictions in user-friendly terms
- ✅ **Provides** a simple web UI for pasting messages and viewing results
- ✅ **Logs** everything to MongoDB

---

## Option 1: Quick Setup (Using Setup Script)

```bash
# 1. Navigate to project
cd behavior-aware-fake-news

# 2. Make setup script executable (optional)
chmod +x setup.sh

# 3. Run setup (installs dependencies, downloads NLTK/spaCy data)
./setup.sh

# 4. Start MongoDB
# With Docker:
docker run -d -p 27017:27017 --name mongodb mongo:latest
# Or install locally: https://docs.mongodb.com/manual/installation/

# 5. Train the model
python3 model/train.py

# 6. Start the backend server
python3 -m uvicorn backend.main:app --reload

# 7. Open the web UI
# - API docs: http://localhost:8000/docs
# - Frontend: http://localhost:8000/app
#   (or open frontend/index.html directly in browser if not served)
```

---

## Option 2: Manual Setup

### 2.1 Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 2.2 Download NLTK and spaCy Data

```bash
python3 -m nltk.downloader stopwords wordnet
python3 -m spacy download en_core_web_sm
```

### 2.3 Train the Model

```bash
python3 model/train.py
```

Expected output:
```
✅ Model meets accuracy target (>75%)
💾 Saved model to: model/model.pkl
💾 Saved vectorizer to: model/vectorizer.pkl
```

### 2.4 Start MongoDB

```bash
# Docker (recommended)
docker run -d -p 27017:27017 --name mongodb mongo:latest

# Check it's running:
docker ps | grep mongodb
```

Or install MongoDB locally: https://www.mongodb.com/try/download/community

### 2.5 Start Backend Server

```bash
python3 -m uvicorn backend.main:app --reload
```

You should see:
```
🚀 Starting Behavior-Aware Fake News Detection API
✅ Database connected
✅ ML Model loaded successfully
✅ Frontend mounted at /app
...
🌐 API will be available at http://0.0.0.0:8000
```

### 2.6 Access the Web UI

Open your browser to:
- **Frontend**: http://localhost:8000/app
- **API Docs (Swagger)**: http://localhost:8000/docs
- **API ReDoc**: http://localhost:8000/redoc

---

## Testing the System

### Using the Web UI

1. Open http://localhost:8000/app
2. Paste a fake news message:
   ```
   URGENT: Forward this to 10 people or you'll have bad luck!
   ```
3. Click "Analyze Message"
4. Expected: HIGH risk, explanation mentions "urgent", "no source"

5. Try a real message:
   ```
   The meeting is scheduled for tomorrow at 3 PM in conference room A.
   ```
6. Expected: LOW risk

7. Use feedback buttons to send correction (optional)

### Using curl

```bash
# Analyze a fake message
curl -X POST "http://localhost:8000/api/v1/analyze" \
  -H "Content-Type: application/json" \
  -d '{"text": "URGENT: Forward this to 10 people or bad luck!"}'

# Sample response:
# {
#   "risk": 0.8498,
#   "label": "HIGH",
#   "explanation": [...],
#   "details": {...},
#   "message_id": "..."
# }

# Submit feedback
curl -X POST "http://localhost:8000/api/v1/feedback" \
  -H "Content-Type: application/json" \
  -d '{"text": "URGENT: Forward this!", "predicted": "FAKE", "correct": "FAKE"}'
```

---

## Running Tests

```bash
# Run all unit tests
python3 run_tests.py

# Or run individual tests
python3 -m pytest tests/test_preprocessing.py -q
python3 -m pytest tests/test_heuristics.py -q
python3 -m pytest tests/test_risk_scorer.py -q
```

---

## Expected Performance

**Model Accuracy**: 75-85% on test set (depends on dataset quality)

**Response Time**: < 500ms total (ML inference + DB logging)

**Risk Distribution** (test with provided examples):
- **LOW** (<0.4): Normal conversation, meeting times, verified facts
- **MEDIUM** (0.4-0.7): Some suspicious cues but not conclusive
- **HIGH** (≥0.7): Clear fake patterns: urgent language, no source, emotional wording

---

## Example Test Messages

**Fake (High Risk)**:
1. `URGENT: Forward this to 10 people or you'll have bad luck!`
2. `BREAKING: Scientists discover lemon water cures cancer! Share before deleted!`
3. `SHOCKING: This common household item is actually poisoning you. Must read!`
4. `Viral: McDonald's giving away free meals to everyone who shares this!`

**Real (Low Risk)**:
1. `The meeting has been rescheduled to 3 PM tomorrow.`
2. `According to the weather forecast, it will rain this afternoon.`
3. `Please submit your reports by Friday.`
4. `The library will be closed for maintenance on Monday.`

---

## Troubleshooting

### "Model not found"
Run `python3 model/train.py` to train and save the model.

### "ModuleNotFoundError: No module named 'nltk'"
Run `pip install -r requirements.txt` and `python3 -m nltk.downloader stopwords wordnet`

### "MongoDB connection failed"
Make sure MongoDB is running on `localhost:27017` or set `MONGODB_URI` in `.env`.

### "Cannot connect to backend"
Check the server is running: `curl http://localhost:8000/health`

---

## Real Deployment on Render

This project now includes a production-ready
[`render.yaml`](/Users/santhosh/Documents/DEMO_PROJECT/behavior-aware-fake-news/render.yaml).

### Steps

1. Push the project to GitHub.
2. Create a new Blueprint in Render from that repository.
3. Let Render build and deploy the web service.
4. Add `MONGODB_URI` in Render if you want persistent storage.

### Public URLs after deploy

- App UI: `https://your-service.onrender.com/app`
- Health: `https://your-service.onrender.com/health`
- Docs: `https://your-service.onrender.com/docs`

---

## Project Structure Recap

```
behavior-aware-fake-news/
├── backend/
│   ├── main.py              # FastAPI entry point
│   ├── api/
│   │   ├── routes.py        # API endpoints
│   │   └── models.py        # Pydantic schemas
│   ├── services/
│   │   ├── ml_predictor.py  # ML model wrapper
│   │   ├── heuristic.py     # Rule engine
│   │   ├── pattern_matcher.py  # Known fakes matching
│   │   ├── risk_scorer.py   # Risk aggregation
│   │   ├── explanation.py   # Explanation generator
│   │   └── database.py      # MongoDB ops
│   └── utils/
│       ├── preprocessing.py # Text cleaning
│       └── logger.py        # Logging setup
├── model/
│   ├── train.py             # Training script
│   ├── predict.py           # Inference
│   ├── vectorizer.pkl       # (generated)
│   ├── model.pkl            # (generated)
│   └── data/                # Training data CSVs
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── data/
│   ├── known_fakes.json
│   └── heuristics.json
├── tests/                   # Unit tests
├── requirements.txt
├── .env.example
├── .gitignore
├── run_tests.py            # Test runner script
├── setup.sh               # Quick setup script
└── README.md              # This file
```

---

## Next Steps (Future Enhancements)

- [ ] Replace Logistic Regression with BERT for better accuracy
- [ ] Add SHAP/LIME for advanced explainability
- [ ] Implement user feedback retraining loop
- [ ] Build mobile share extension (iOS/Android)
- [ ] Add rate limiting and user authentication
- [ ] Deploy to cloud (AWS/GCP/Azure)
- [ ] Set up monitoring (Prometheus + Grafana)
- [ ] Implement continuous training pipeline

---

## Support

For issues or questions, refer to the repository's issue tracker or contact the development team.

**MVP Version**: 1.0.0
**Last Updated**: 2025

---

**You're all set! 🚀 Go build and deploy this system to help combat misinformation!**
