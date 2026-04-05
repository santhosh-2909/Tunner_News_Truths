#!/bin/bash
# Setup script for Behavior-Aware Fake News Detection MVP

echo "🔧 Setting up environment..."

# Check Python
python3 --version || { echo "❌ Python 3 required"; exit 1; }

# Install dependencies
echo "📦 Installing Python dependencies..."
pip3 install --upgrade pip
pip3 install -r requirements.txt

# Download NLTK data
echo "⬇️  Downloading NLTK data..."
python3 -m nltk.downloader stopwords wordnet

# Download spaCy model
echo "⬇️  Downloading spaCy model..."
python3 -m spacy download en_core_web_sm

# Create logs directory
mkdir -p logs

# Check/Create .env file
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
fi

echo "✅ Setup complete!"
echo ""
echo "📝 Next steps:"
echo "   1. Start MongoDB: docker run -d -p 27017:27017 --name mongodb mongo:latest"
echo "   2. Train the model: python3 model/train.py"
echo "   3. Start the backend: cd backend && uvicorn main:app --reload"
echo "   4. Open the frontend: cd frontend && python3 -m http.server 8080"
