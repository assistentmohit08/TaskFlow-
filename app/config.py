"""
Configuration management for TaskFlow.
Loads settings from .env file using python-dotenv.
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Base configuration (common to all environments)."""
    # Flask core
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')
    
    # Database - SQLAlchemy
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False  # Disable overhead
    
    # JWT
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-dev-key').strip()
    JWT_ACCESS_TOKEN_EXPIRES = 3600  # 1 hour (in seconds)
    JWT_REFRESH_TOKEN_EXPIRES = 2592000  # 30 days
    JWT_VERIFY_SUB = False
    
    # File Upload
    UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads')
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB limit
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}
    
    # CORS - allow local React dev server
    CORS_ORIGINS = ['http://localhost:3000', 'http://localhost:5173']

    # Mail settings (use your email provider, for testing we'll use console output)
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.getenv('MAIL_USERNAME')      # set in .env
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD')      # set in .env
    MAIL_DEFAULT_SENDER = os.getenv('MAIL_DEFAULT_SENDER', 'noreply@taskflow.com')

    # Celery Broker URL (Redis)
    CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')

    CORS_ORIGINS = ['*']  # for development
class DevelopmentConfig(Config):
    """Development specific settings."""
    DEBUG = True
    # SQLAlchemy echo = log all SQL queries (helpful for debugging)
    SQLALCHEMY_ECHO = True

class ProductionConfig(Config):
    """Production specific settings."""
    DEBUG = False
    SQLALCHEMY_ECHO = False
    # In production, ensure these are set in .env
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True