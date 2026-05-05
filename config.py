import os
from datetime import timedelta

class Config:
    """Application configuration class"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'mysql+pymysql://root:arjun2230@localhost/hospital_db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }
    PERMANENT_SESSION_LIFETIME = timedelta(hours=1)
    UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'static/uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max upload

    # Pagination settings
    PATIENTS_PER_PAGE = 20
    QUEUE_ITEMS_PER_PAGE = 50

    # Priority scoring weights
    PRIORITY_WEIGHTS = {
        'emergency': 1.0,
        'severe': 0.8,
        'moderate': 0.5,
        'normal': 0.2,
        'waiting_time_factor': 0.1  # Increase priority by 0.1 per hour waited
    }