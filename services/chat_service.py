from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.conversations import Conversation
from models.messages import Message
from services import llm_service


async def get_history(db: AsyncSession, conversation_id: str) -> list[dict]:
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    messages = result.scalars().all()
    # Gemini calls the assistant role "model"
    return [
        {
            "role": "model" if m.role == "assistant" else "user",
            "parts": [{"text": m.content}],
        }
        for m in messages
    ]


async def save_message(
    db: AsyncSession, conversation_id: str, role: str, content: str
) -> Message:
    message = Message(conversation_id=conversation_id, role=role, content=content)
    db.add(message)
    await db.commit()
    return message


async def handle_question(
    db: AsyncSession, text: str, conversation_id: str | None
) -> dict:
    # Steps 2: new chat or existing chat
    if conversation_id is None:
        conversation = Conversation()
        db.add(conversation)
        await db.commit()
        conversation_id = conversation.id
    else:
        conversation = await db.get(Conversation, conversation_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")

    # Step 3-4: load history BEFORE saving the new question,
    # because generate_reply adds the new question itself
    history = await get_history(db, conversation_id)

    # Save the user message first so it isn't lost if Gemini fails
    await save_message(db, conversation_id, "user", text)

    # Step 5: call Gemini
    try:
        answer = await llm_service.generate_reply(history, text)
    except Exception:
        raise HTTPException(status_code=502, detail="The AI service failed. Try again.")

    # Step 6: save the reply
    await save_message(db, conversation_id, "assistant", answer)

    # Step 7: return the id so the client can continue the chat
    return {"conversation_id": conversation_id, "answer": answer}