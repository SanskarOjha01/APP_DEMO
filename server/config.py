"""
Configuration module for Payment Reconciliation Demo
Reads environment variables and sets up application config
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Get the project root directory
PROJECT_ROOT = Path(__file__).parent.parent

class Config:
    """Application configuration from environment variables"""
    
    # MongoDB connection (default to MongoDB Compass local connection)
    MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
    
    # Database name
    DB_NAME = os.getenv('DB_NAME', 'payment_reconciliation')
    
    # Flask secret key for sessions
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # JWT configuration
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = False  # Tokens don't expire for demo
    
    # File storage directories
    UPLOAD_DIR = os.getenv('UPLOAD_DIR', str(PROJECT_ROOT / 'server' / 'uploads'))
    REPORT_DIR = os.getenv('REPORT_DIR', str(PROJECT_ROOT / 'server' / 'reports' / 'output'))
    
    # Server configuration
    HOST = '127.0.0.1'
    PORT = 5000
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    
    @classmethod
    def ensure_directories(cls):
        """Create necessary directories if they don't exist"""
        os.makedirs(cls.UPLOAD_DIR, exist_ok=True)
        os.makedirs(cls.REPORT_DIR, exist_ok=True)
