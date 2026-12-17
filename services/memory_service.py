import json
import logging

from google.genai import types
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import AsyncSessionLocal
from models.user_memory import UserMemory
from services.llm_service import MODEL_NAME, client


logger = logging.getLogger(__name__)
MAX_MEMORIES = 30


async def extract_facts(text: str) -> list[str]:
    try:
        response = await client.aio.models.generate_content(
            model=MODEL_NAME,
            contents=text,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "Extract only lasting personal facts about the user, such as "
                    "name, job, location, preferences, or goals. Ignore questions, "
                    "small talk, and general knowledge. Write each fact as a short "
                    'sentence starting with "User". Return JSON in the form '
                    '{"facts": [...]}; return {"facts": []} if there are no facts.'
                ),
                response_mime_type="application/json",
            ),
        )
        result = json.loads(response.text or "")
        if not isinstance(result, dict) or not isinstance(result.get("facts"), list):
            return []
        return [
            fact.strip()
            for fact in result["facts"]
            if isinstance(fact, str) and fact.strip()
        ]
    except Exception:
        logger.exception("Could not extract user memories")
        return []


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


async def extract_and_save_memories(user_id: str, text: str) -> None:
    facts = await extract_facts(text)
    if not facts:
        return

    async with AsyncSessionLocal() as db:
        await save_memories(db, user_id, facts)
