"""
MongoDB database operations.
Handles storing and retrieving messages and feedback.
"""

import os
from datetime import datetime
from typing import Optional, Dict, Any
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
import logging

logger = logging.getLogger(__name__)


class Database:
    """MongoDB database handler."""

    def __init__(self, uri: str = None, db_name: str = None):
        """
        Initialize database connection.

        Args:
            uri: MongoDB connection string (from env or default)
            db_name: Database name
        """
        self.uri = uri or os.getenv('MONGODB_URI', 'mongodb://localhost:27017')
        self.db_name = db_name or os.getenv('MONGODB_DB', 'fake_news_detection')
        self.client: Optional[MongoClient] = None
        self.db = None
        self.messages_collection = None
        self.feedback_collection = None

    def connect(self) -> bool:
        """Establish connection to MongoDB."""
        try:
            self.client = MongoClient(self.uri, serverSelectionTimeoutMS=5000)
            # Test connection
            self.client.admin.command('ping')
            self.db = self.client[self.db_name]
            self.messages_collection = self.db['messages']
            self.feedback_collection = self.db['feedback']
            logger.info(f"✅ Connected to MongoDB: {self.uri}, database: {self.db_name}")
            return True
        except ConnectionFailure as e:
            logger.error(f"❌ Failed to connect to MongoDB: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ MongoDB connection error: {e}")
            return False

    def save_message(self, data: Dict[str, Any]) -> Optional[str]:
        """
        Save analysis result to messages collection.

        Args:
            data: Dictionary containing message analysis data

        Returns:
            Inserted document ID as string, or None on failure
        """
        if self.messages_collection is None:
            logger.warning("⚠️ MongoDB messages collection unavailable; skipping message persistence")
            return None

        try:
            # Ensure timestamp exists
            if 'timestamp' not in data:
                data['timestamp'] = datetime.utcnow()

            result = self.messages_collection.insert_one(data)
            logger.info(f"💾 Saved message to DB: {result.inserted_id}")
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"❌ Failed to save message: {e}")
            return None

    def save_feedback(self, data: Dict[str, Any]) -> Optional[str]:
        """
        Save user feedback to feedback collection.

        Args:
            data: Dictionary with message_text, predicted_label, user_label

        Returns:
            Inserted document ID as string, or None on failure
        """
        if self.feedback_collection is None:
            logger.warning("⚠️ MongoDB feedback collection unavailable; skipping feedback persistence")
            return None

        try:
            data['timestamp'] = datetime.utcnow()
            result = self.feedback_collection.insert_one(data)
            logger.info(f"💾 Saved feedback to DB: {result.inserted_id}")
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"❌ Failed to save feedback: {e}")
            return None

    def get_message_by_id(self, message_id: str) -> Optional[Dict]:
        """Retrieve a message by its ID."""
        if self.messages_collection is None:
            logger.warning("⚠️ MongoDB messages collection unavailable; cannot fetch message")
            return None

        try:
            from bson import ObjectId
            return self.messages_collection.find_one({"_id": ObjectId(message_id)})
        except Exception as e:
            logger.error(f"❌ Failed to get message {message_id}: {e}")
            return None

    def get_feedback_stats(self) -> Dict[str, Any]:
        """Get basic statistics about feedback."""
        if self.feedback_collection is None:
            logger.warning("⚠️ MongoDB feedback collection unavailable; no feedback stats")
            return {}

        try:
            total = self.feedback_collection.count_documents({})
            pipeline = [
                {"$group": {
                    "_id": "$predicted_label",
                    "count": {"$sum": 1}
                }}
            ]
            counts = list(self.feedback_collection.aggregate(pipeline))
            return {
                "total_feedback": total,
                "by_prediction": {item['_id']: item['count'] for item in counts}
            }
        except Exception as e:
            logger.error(f"❌ Failed to get feedback stats: {e}")
            return {}

    def close(self):
        """Close database connection."""
        if self.client:
            self.client.close()
            logger.info("🔒 MongoDB connection closed")


# Global database instance (will be initialized in main.py)
db = Database()


def get_database() -> Database:
    """Get the global database instance."""
    return db
