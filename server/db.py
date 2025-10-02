"""
Database connection and utilities for Payment Reconciliation Demo
Uses PyMongo to connect to MongoDB Compass
"""
from pymongo import MongoClient, ASCENDING
from pymongo.database import Database
from config import Config
import logging

# Global client instance
_client = None
_db = None

def get_client():
    """Get MongoDB client instance (singleton)"""
    global _client
    if _client is None:
        try:
            _client = MongoClient(Config.MONGO_URI)
            # Test the connection
            _client.admin.command('ping')
            logging.info(f"✅ Connected to MongoDB at {Config.MONGO_URI}")
        except Exception as e:
            logging.error(f"❌ Could not connect to MongoDB: {e}")
            raise
    return _client

def get_db() -> Database:
    """Get database instance"""
    global _db
    if _db is None:
        client = get_client()
        _db = client[Config.DB_NAME]
        _ensure_indexes()
        logging.info(f"Using database: {Config.DB_NAME}")
    return _db

def _ensure_indexes():
    """Create necessary database indexes for performance"""
    db = _db
    
    # Transactions collection indexes (with _s suffix)
    transactions_s = db.transactions_s
    transactions_s.create_index([
        ('type', ASCENDING),
        ('date', ASCENDING),
        ('amount', ASCENDING),
        ('reference_norm', ASCENDING)
    ], name='type_date_amount_ref_norm')
    transactions_s.create_index('date', name='date_idx')
    
    # Matches collection indexes (with _s suffix)
    matches_s = db.matches_s
    matches_s.create_index('internal_id', name='internal_id_idx')
    matches_s.create_index('bank_id', name='bank_id_idx')
    matches_s.create_index('status', name='status_idx')
    
    # Audit logs collection indexes (with _s suffix)
    audit_logs_s = db.audit_logs_s
    audit_logs_s.create_index('timestamp', name='timestamp_idx')
    
    # Users collection indexes (with _s suffix)
    users_s = db.users_s
    users_s.create_index('email', unique=True, name='email_unique_idx')
    
    logging.info("Database indexes ensured")

def close_connection():
    """Close database connection"""
    global _client, _db
    if _client:
        _client.close()
        _client = None
        _db = None
        logging.info("Database connection closed")
