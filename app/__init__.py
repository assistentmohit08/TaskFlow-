"""
Application Factory Pattern.
Creates and configures the Flask app instance.
All extensions are initialized here.
"""
import os
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
from flask import send_from_directory

def create_app(config_class='app.config.DevelopmentConfig'):
    """
    Application factory function.
    Args:
        config_class: Path to config class (e.g., 'app.config.DevelopmentConfig')
    Returns:
        Flask app instance
    """
    app = Flask(__name__)
    @app.route('/')
    def index():
        return send_from_directory('static', 'index.html')

    
    # 1. Load configuration from the provided class
    app.config.from_object(config_class)
    
        # ---------- DEBUG BLOCK START ----------
    secret_from_config = app.config.get('JWT_SECRET_KEY')
    print("="*60)
    print("🔑 JWT_SECRET_KEY from config:")
    print(f"   Length: {len(secret_from_config)}")
    print(f"   repr:   {repr(secret_from_config)}")
    print("="*60)
    # ---------- DEBUG BLOCK END ----------


    # 2. Initialize extensions with the app
    from app.extensions import db, migrate, jwt, ma, cors, socketio, mail, celery
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    ma.init_app(app)
    cors.init_app(app, origins=app.config['CORS_ORIGINS'])

    # Inside create_app() after db.init_app(app)
    with app.app_context():
        # Import models so that Flask-Migrate can detect them
        from app import models  # This will register all models with SQLAlchemy
        db.create_all()  # Optional: creates tables if they don't exist (for dev)
    
    
    from app.api.v1.auth import auth_bp
    app.register_blueprint(auth_bp)

    from app.api.v1.projects import projects_bp
    app.register_blueprint(projects_bp)

    from app.api.v1.tasks import tasks_bp
    app.register_blueprint(tasks_bp)

    from app.api.v1.files import files_bp
    app.register_blueprint(files_bp)

    from app.api.v1.chat import chat_bp
    app.register_blueprint(chat_bp)


    from app import socket_events
    # SocketIO init
    socketio.init_app(
        app,
        cors_allowed_origins="*",
        async_mode='threading'
    )

    mail.init_app(app)

    # Configure Celery
    celery.conf.update(
        broker_url=app.config['CELERY_BROKER_URL'],
        result_backend=app.config['CELERY_RESULT_BACKEND'],
        task_serializer='json',
        result_serializer='json',
        accept_content=['json'],
        timezone='UTC',
        enable_utc=True,
    )
    # Tell Celery to use the Flask app context for tasks
    TaskBase = celery.Task
    class ContextTask(TaskBase):
        abstract = True
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return TaskBase.__call__(self, *args, **kwargs)
    celery.Task = ContextTask



    # For Phase 0, just a dummy route to test
    @app.route('/health')
    def health_check():
        return jsonify({"status": "TaskFlow API is running!"}), 200
    
    # 4. Global Error Handlers (return JSON instead of HTML)
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Resource not found"}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error(f"Server Error: {error}")
        return jsonify({"error": "Internal server error"}), 500
    
    # 5. Register CLI commands (optional, e.g., for creating admin)
    # We'll add later
    
    return app