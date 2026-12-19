import json
import logging

from google import genai
from google.genai import types
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from database import DATABASE_URL
from models.user_memory import UserMemory
from services.llm_service import MODEL_NAME

logger = logging.getLogger(__name__)
MAX_MEMORIES = 30

EXTRACT_INSTRUCTION = (
    "Extract only lasting personal facts about the user, such as "
    "name, job, location, preferences, or goals. Ignore questions, "
    "small talk, and general knowledge. Write each fact as a short "
    'sentence starting with "User". Return JSON in the form '
    '{"facts": [...]}; return {"facts": []} if there are no facts.'
)


async def extract_facts(text: str) -> list[str]:
    # A fresh client per call: each Celery task runs in a new event loop,
    # and a shared async client can stay tied to the old, closed loop.
    gemini = genai.Client()

    # No try/except around the API call on purpose: if Gemini fails,
    # the error must reach Celery so the task is retried.
    response = await gemini.aio.models.generate_content(
        model=MODEL_NAME,
        contents=text,
        config=types.GenerateContentConfig(
            system_instruction=EXTRACT_INSTRUCTION,
            response_mime_type="application/json",
        ),
    )

    # Bad output from the model is not worth retrying, so return [] here.
    try:
        result = json.loads(response.text or "")
    except json.JSONDecodeError:
        logger.warning("Gemini returned invalid JSON for memory extraction")
        return []

    if not isinstance(result, dict) or not isinstance(result.get("facts"), list):
        return []
    return [
        fact.strip()
        for fact in result["facts"]
        if isinstance(fact, str) and fact.strip()
    ]


async def get_memory_records(
    db: AsyncSession, user_id: str, limit: int | None = None
) -> list[UserMemory]:
    statement = (
        select(UserMemory)
        .where(UserMemory.user_id == user_id)
        .order_by(UserMemory.created_at.desc(), UserMemory.id.desc())
    )
    if limit is not None:
        statement = statement.limit(limit)
    result = await db.execute(statement)
    return list(result.scalars().all())


async def get_memories(db: AsyncSession, user_id: str) -> list[str]:
    records = await get_memory_records(db, user_id, limit=MAX_MEMORIES)
    return [memory.content for memory in records]


async def save_memories(
    db: AsyncSession, user_id: str, facts: list[str]
) -> None:
    result = await db.execute(
        select(UserMemory.content).where(UserMemory.user_id == user_id)
    )
    existing = {content.strip().casefold() for content in result.scalars().all()}
    added: set[str] = set()

    # Skipping duplicates keeps this safe to run twice (Celery may retry).
    for fact in facts:
        content = fact.strip()
        normalized = content.casefold()
        if content and normalized not in existing and normalized not in added:
            db.add(UserMemory(user_id=user_id, content=content))
            added.add(normalized)

    await db.commit()


async def delete_all_memories(db: AsyncSession, user_id: str) -> None:
    await db.execute(delete(UserMemory).where(UserMemory.user_id == user_id))
    await db.commit()


async def extract_and_save_memories(user_id: str, text: str) -> int:
    logger.info("Memory task started for user %s", user_id)
    facts = await extract_facts(text)
    logger.info("Extracted facts: %s", facts)
    if not facts:
        return 0

    # A short-lived engine per task: each asyncio.run() in a Celery task
    # creates a new event loop, and the app's global engine is tied to its own.
    engine = create_async_engine(DATABASE_URL, poolclass=NullPool)
    try:
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        async with session_factory() as db:
            await save_memories(db, user_id, facts)
    finally:
        await engine.dispose()

    logger.info("Memory task finished, saved up to %d fact(s)", len(facts))
    return len(facts)