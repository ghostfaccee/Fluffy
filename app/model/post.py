import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, ForeignKey, func, CheckConstraint, UniqueConstraint, SmallInteger
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core import Base

class Post(Base):
    __tablename__ = 'posts'

    post_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid = True), primary_key = True, default = uuid.uuid4)
    author_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid = True), ForeignKey('users.user_id', ondelete = 'CASCADE'), index = True)
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(String(4096))
    # media_key: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone = True), server_default = func.now())

    attachments: Mapped[list['PostAttachment']] = relationship(
        order_by = 'PostAttachment.position',
        cascade = 'all, delete-orphan',
        passive_deletes = True
    )

    author: Mapped['User'] = relationship(
        foreign_keys = [author_id]
    )

class PostAttachment(Base):
    __tablename__ = 'post_attachment'
    __table_args__ = (
        CheckConstraint('position BETWEEN 0 AND 2', name = 'ck_attachment_position'),
        UniqueConstraint('post_id', 'position', name = 'ck_unique_posittion')
    )

    attachment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid = True), primary_key = True, default = uuid.uuid4)
    post_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid = True), ForeignKey('posts.post_id', ondelete = 'CASCADE'))
    position: Mapped[int] = mapped_column(SmallInteger)
    media_key: Mapped[str | None] = mapped_column(String(500))
