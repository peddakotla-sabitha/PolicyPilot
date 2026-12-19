import os
from celery import Celery
from dotenv import load_dotenv

load_dotenv()

celery_app = Celery(
    "policypilot",
    broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    include=["tasks"],
)