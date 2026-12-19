import asyncio

from celery_app import celery_app

# the worker is a separate process, so register every model for SQLAlchemy
import models.conversations
import models.messages
import models.user_memory
import models.users
from services import memory_service


@celery_app.task(
    bind=True,
    acks_late=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    max_retries=3,
)
def extract_memories_task(self, user_id: str, text: str) -> int:
    return asyncio.run(memory_service.extract_and_save_memories(user_id, text))