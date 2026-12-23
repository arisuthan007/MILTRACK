
import os
from datetime import timedelta

from flask import Flask, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt
from dotenv import load_dotenv

load_dotenv()

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
bcrypt = Bcrypt()


def create_app(test_config=None):
    app = Flask(__name__)

    # ==========================================
    # DATABASE CONFIGURATION
    # ==========================================

    database_url = os.getenv(
        'DATABASE_URL',
        'sqlite:///miltrack.db'
    )

    # Convert Render PostgreSQL URLs to Psycopg 3 format
    if database_url.startswith('postgres://'):
        database_url = database_url.replace(
            'postgres://',
            'postgresql+psycopg://',
            1
        )

    elif database_url.startswith('postgresql://'):
        database_url = database_url.replace(
            'postgresql://',
            'postgresql+psycopg://',
            1
        )

    # ==========================================
    # APPLICATION CONFIGURATION
    # ==========================================

    app.config.update(
        SECRET_KEY=os.getenv(
            'SECRET_KEY',
            'development-only-change-me'
        ),

        JWT_SECRET_KEY=os.getenv(
            'JWT_SECRET_KEY',
            'development-jwt-change-me'
        ),

        JWT_ACCESS_TOKEN_EXPIRES=timedelta(minutes=30),

        SQLALCHEMY_DATABASE_URI=database_url,

        SQLALCHEMY_TRACK_MODIFICATIONS=False,

        JSON_SORT_KEYS=False,
    )

    if test_config:
        app.config.update(test_config)

    # ==========================================
    # CORS CONFIGURATION
    # ==========================================

    origins = [
        origin.strip()
        for origin in os.getenv(
            'CORS_ORIGINS',
            'http://localhost:5173'
        ).split(',')
        if origin.strip()
    ]

    CORS(
        app,
        resources={
            r'/api/*': {
                'origins': origins
            }
        },
        supports_credentials=False
    )

    # ==========================================
    # INITIALIZE EXTENSIONS
    # ==========================================

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    bcrypt.init_app(app)

    # ==========================================
    # IMPORT MODELS AND ROUTES
    # ==========================================

    from . import models
    from .routes import api

    app.register_blueprint(
        api,
        url_prefix='/api'
    )

    # ==========================================
    # HEALTH CHECK
    # ==========================================

    @app.get('/health')
    def health():
        try:
            db.session.execute(db.text('SELECT 1'))

            return jsonify({
                'status': 'ok',
                'database': 'connected'
            }), 200

        except Exception:
            db.session.rollback()

            return jsonify({
                'status': 'degraded',
                'database': 'unavailable'
            }), 503

    # ==========================================
    # ERROR HANDLERS
    # ==========================================

    @app.errorhandler(404)
    def not_found(_):
        return jsonify({
            'error': 'Resource not found'
        }), 404

    @app.errorhandler(500)
    def server_error(_):
        db.session.rollback()

        return jsonify({
            'error': 'An unexpected server error occurred'
        }), 500

    return app
