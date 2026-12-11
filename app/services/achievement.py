from uuid import UUID

from app.repository import UnitOfWork
from app.schemas import CreateUserAchievement
from app.model import UserAchievement
from app.exceptions import user as user_exc
from app.exceptions import achievement as achievement_exc

class UserAchievementService:
    def __init__(self, uow: UnitOfWork) -> UserAchievement | None:
        self.uow = uow
    
    async def grant(self, user_id: UUID, data: CreateUserAchievement) -> UserAchievement:
        user = await self.uow.user.get(user_id)
        if user is None:
            raise user_exc.UserDoesNotExists()
        achievement = await self.uow.user_achievement.grant(user_id, data.code)
        if achievement is None:
            raise achievement_exc.AchievementAlreadyGranted()
        return achievement
        # In the case of `on_conflict` (i.e., if the achievement has already been granted, `None` will be returned)
    
    async def get_user_achievements(self, user_id: UUID) -> list[UserAchievement]:
        user = await self.uow.user.get(user_id)
        if user is None:
            raise user_exc.UserDoesNotExists()
        achievements = await self.uow.user_achievement.get_user_achievements(user_id)
        return achievements
