from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import noload

from app.model import UserAchievement

class UserAchievementRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
    
    async def grant(self, user_id: UUID, code: str) -> UserAchievement | None:
        stmt = (
            insert(UserAchievement)
            .values(user_id = user_id, achievement_code = code)
            .on_conflict_do_nothing(
                index_elements = [
                    UserAchievement.user_id,
                    UserAchievement.achievement_code
                ],
            )
            .returning(UserAchievement)
        )
        achievement = await self.session.execute(stmt)
        return achievement.scalar_one_or_none()
        # In the case of `on_conflict` (i.e., if the achievement has already been granted, `None` will be returned)

    async def get_user_achievements(self, user_id: UUID) -> list[UserAchievement]:
        stmt = (
            select(UserAchievement)
            .options(noload(UserAchievement.user))
            .where(UserAchievement.user_id == user_id)
            .order_by(
                UserAchievement.unlocked_at.desc(),
                UserAchievement.achievement_code
            )
        )
        achievements = await self.session.scalars(stmt)
        return list(achievements.all())
