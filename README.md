# Behavior-Aware Fake News Detection MVP

A minimum viable product that uses Logistic Regression with TF-IDF to detect fake news and intervene at the moment of sharing.

## Project Structure

```
behavior-aware-fake-news/
├── backend/          # FastAPI application
├── model/           # ML model training & inference
├── frontend/        # Simple HTML/CSS/JS web UI
├── data/            # Configuration files (heuristics, known fakes)
├── tests/           # Unit and integration tests
└── requirements.txt # Python dependencies
```

## Quick Start

### 1. Install Dependencies

```bash
cd behavior-aware-fake-news
pip install -r requirements.txt
python -m nltk.downloader stopwords wordnet
python -m spacy download en_core_web_sm
```

### 2. Train the Model

```bash
cd model
python train.py
```

Expected output: `model.pkl` and `vectorizer.pkl` files created.

### 3. Set Up MongoDB

Install MongoDB locally or use Docker:

```bash
docker run -d -p 27017:27017 --name mongodb mongo:latest
```

### 4. Run the Backend

```bash
python -m uvicorn backend.main:app --reload
```

API will be available at http://localhost:8000

### 5. Open the Frontend

Open `frontend/index.html` in your browser, or serve it:

```bash
cd frontend
python -m http.server 8080
```

Visit http://localhost:8080

You can also use the backend-mounted UI at http://localhost:8000/app when the API is running.

## API Endpoints

- `POST /analyze` - Analyze a message for fake news risk
- `POST /feedback` - Submit user feedback
- `GET /health` - Health check endpoint

## How It Works

1. User inputs a message via web UI
2. System preprocesses text (cleaning, tokenization, lemmatization)
3. ML model predicts probability of being fake
4. Heuristic rules check for suspicious patterns
5. Pattern matching compares against known fake messages
6. Risk score combines all signals with weighted aggregation
7. Explanation generated to inform user
8. All results logged to MongoDB

## Configuration

Copy `.env.example` to `.env` and adjust values.

## Real Deployment

This repo is prepared for deployment on Render using the included
[`render.yaml`](/Users/santhosh/Documents/DEMO_PROJECT/behavior-aware-fake-news/render.yaml).

### Recommended Production Setup

- App hosting: Render web service
- Database: MongoDB Atlas

### Deploy Steps

1. Push this project to a GitHub repository.
2. In Render, create a new Blueprint and select that repository.
3. Render will detect [`render.yaml`](/Users/santhosh/Documents/DEMO_PROJECT/behavior-aware-fake-news/render.yaml).
4. Deploy the web service.
5. Optional: create a MongoDB Atlas cluster and set `MONGODB_URI` in Render.

### Production Start Command

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT
```

### Production Notes

- The app works without MongoDB, but feedback/history persistence is disabled.
- Render health checks should use `/health`.
- The frontend is served from `/app` by the FastAPI backend.

## Example Messages to Test

**Fake/High Risk:**
- "URGENT: Forward this to 10 people or you'll have bad luck!"
- "BREAKING: Scientists discover lemon water cures cancer!"
- "Viral: McDonald's giving away free meals! Share now!"

**Real/Low Risk:**
- "The meeting is scheduled for tomorrow at 3 PM."
- "Scientists published research on sleep and cognitive performance."
- "Weather forecast: temperatures dropping below freezing tonight."

## Next Steps

- [ ] Train model with larger datasets (ISOT, LIAR)
- [ ] Improve heuristic rules
- [ ] Add user feedback to retrain model
- [ ] Implement Docker deployment
- [ ] Build mobile share extension

---

**Status:** MVP in development
