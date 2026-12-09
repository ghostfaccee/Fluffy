import uuid
from datetime import datetime

from sqlalchemy import String, CheckConstraint, UUID, ForeignKey, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core import Base
from app.model.user import User

class Achievement(Base):
    __tablename__ = 'achievements'
    __table_args__ = (
        CheckConstraint(
            "rarity IN ('rare', 'epic', 'mythic', 'legendary')",
            name = 'ck_achievements_rarity'
        ),
    )

    code: Mapped[str] = mapped_column(String(40), primary_key = True)
    title: Mapped[str] = mapped_column(String(20))
    description: Mapped[str] = mapped_column(String(30))
    rarity: Mapped[str] = mapped_column(String(15))
    icon_key: Mapped[str] = mapped_column(String(500))

class UserAchievement(Base):
    __tablename__ = 'user_achievements'

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid = True), ForeignKey('users.user_id', ondelete = 'CASCADE'), primary_key = True)
    achievement_code: Mapped[str] = mapped_column(String(40), ForeignKey('achievements.code', ondelete = 'RESTRICT'), primary_key = True)
    unlocked_at: Mapped[datetime] = mapped_column(DateTime(timezone = True), server_default = func.now())

    user: Mapped[User] = relationship(
        foreign_keys = [user_id],
        lazy = 'selectin'
    )
    achievement: Mapped[Achievement] = relationship(
        foreign_keys = [achievement_code],
        lazy = 'selectin'
    )
