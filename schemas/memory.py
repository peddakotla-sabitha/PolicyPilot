from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MemoryResponse(BaseModel):
    id: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
