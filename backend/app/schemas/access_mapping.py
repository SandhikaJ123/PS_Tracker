from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class AccessMappingCreate(BaseModel):
    user_id: UUID
    client_id: UUID


class AccessMappingBulkCreate(BaseModel):
    user_id: UUID
    client_ids: List[UUID]


class AccessMappingResponse(BaseModel):
    id: UUID
    user_id: UUID
    client_id: UUID
    user_name: Optional[str] = None
    client_name: Optional[str] = None

    class Config:
        from_attributes = True


class UserAccessView(BaseModel):
    user_id: UUID
    user_name: str
    user_role: str
    clients: List[AccessMappingResponse]


class CopyAccessRequest(BaseModel):
    source_user_id: UUID


class OffboardResponse(BaseModel):
    user_id: UUID
    mappings_revoked: int
    status: str
