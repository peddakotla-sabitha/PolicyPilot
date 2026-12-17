from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import get_current_user
from models.users import User
from schemas.memory import MemoryResponse
from services import memory_service


router = APIRouter(prefix="/memories", tags=["memories"])


@router.get("", response_model=list[MemoryResponse])
async def list_memories(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await memory_service.get_memory_records(db, current_user.id)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_memories(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await memory_service.delete_all_memories(db, current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
