from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas import UserResponse

class PostCreate(BaseModel):
    title: str = Field(..., min_length = 1, max_length = 200)
    content: str = Field(..., min_length = 1, max_length = 4096)
    media_keys: list[str] = Field(default_factory = list, max_length = 3)

class PostUpdate(BaseModel):
    title: str = Field(None, min_length = 1, max_length = 200)
    content: str = Field(None, min_length = 1, max_length = 4096)
    media_keys: list[str] = Field(default_factory = list, max_length = 3)

class PostAttachmentResponse(BaseModel):
    attachment_id: UUID
    position: int
    media_key: str | None
    media_url: str | None

class PostResponse(BaseModel):
    post_id: UUID
    title: str
    content: str
    post_attachments: list[PostAttachmentResponse]
    created_at: datetime
    author: UserResponse

class PostMediaUploadUrl(BaseModel):
    content_type: str = Field(..., pattern = '^(image/(jpeg|png)|video/(mp4|mpeg))$')

class PostMediaUploadResponse(BaseModel):
    upload_url: str
    key: str
