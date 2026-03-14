from celery import Celery
from backend.config import settings

celery_app = Celery("codeeval", broker=settings.REDIS_URL, backend=settings.REDIS_URL)
celery_app.conf.imports = ["backend.tasks.generate_reviews"]
