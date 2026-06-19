"""
Celery application factory.
"""
from app import create_app
from app.extensions import celery

app = create_app('app.config.DevelopmentConfig')
app.app_context().push()

# Configure Celery with the Flask app's config
celery.conf.update(
    broker_url=app.config.get('CELERY_BROKER_URL', 'redis://localhost:6379/0'),
    result_backend=app.config.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0'),
    task_serializer='json',
    result_serializer='json',
    accept_content=['json'],
    timezone='UTC',
    enable_utc=True,
)