from uuid import UUID

from app.repository import UnitOfWork
from app.schemas import CreateUserAchievement
from app.model import UserAchievement, User
from app.exceptions import user as user_exc
from app.exceptions import achievement as achievement_exc

class UserAchievementService:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow
    
    async def grant(self, user_id: UUID, data: CreateUserAchievement) -> UserAchievement:
        user = await self.uow.user.get(user_id)
        if user is None:
            raise user_exc.UserDoesNotExists()
        achievement = await self.uow.user_achievement.grant(user_id, data.code)
        if achievement is None:
            raise achievement_exc.AchievementAlreadyGranted()
        await self.uow.commit()
        return achievement
        # In the case of `on_conflict` (i.e., if the achievement has already been granted, `None` will be returned)
    
    async def get_user_achievements(self, user_id: UUID) -> list[UserAchievement]:
        user = await self.uow.user.get(user_id)
        if user is None:
            raise user_exc.UserDoesNotExists()
        achievements = await self.uow.user_achievement.get_user_achievements(user_id)
        return achievements
    
    async def get_another_user_achievements(self, from_user_id: UUID, user_id: UUID) -> list[UserAchievement]:
        from_user = await self.uow.user.get(from_user_id)
        if from_user is None:
            raise user_exc.UserDoesNotExists()
        user = await self.uow.user.get(user_id)
        if user is None:
            raise user_exc.UserDoesNotExists()
        achievements = await self.uow.user_achievement.get_user_achievements(user_id)
        return achievements
    
    async def update_user_achievements(self, user_id: UUID) -> list[UserAchievement]:
        user = await self.uow.user.get(user_id)
        if user is None:
            raise user_exc.UserDoesNotExists()
        user_achievements: list[UserAchievement] = await self.uow.user_achievement.get_user_achievements(user_id)

        granted_codes = {achievement.achievement_code for achievement in user_achievements}

        if 'blogger' not in granted_codes:
            achievement = await self._update_blogger_achievement(user_id)
            if achievement is not None:
                user_achievements.append(achievement)
        
        if 'storyteller' not in granted_codes:
            achievement = await self._update_storyteller_achievement(user_id)
            if achievement is not None:
                user_achievements.append(achievement)
        
        if 'first_friend' not in granted_codes:
            achievement = await self._update_first_friend_achievement(user_id)
            if achievement is not None:
                user_achievements.append(achievement)
        
        if 'aesthetic' not in granted_codes:
            achievement = await self._update_aesthetic_achievement(user)
            if achievement is not None:
                user_achievements.append(achievement)
        
        if 'early_adopter' not in granted_codes:
            achievement = await self._update_early_adopter_achievement(user_id)
            if achievement is not None:
                user_achievements.append(achievement)

        await self.uow.commit()
        return user_achievements

    async def _update_blogger_achievement(self, user_id: UUID) -> UserAchievement | None:
        is_completed = await self.uow.post.has_posts(user_id)
        if is_completed:
            achievement = await self.uow.user_achievement.grant(user_id, 'blogger')
            return achievement
        return None
    
    async def _update_storyteller_achievement(self, user_id: UUID) -> UserAchievement | None:
        is_completed = await self.uow.story.has_stories(user_id)
        if is_completed:
            achievement = await self.uow.user_achievement.grant(user_id, 'storyteller')
            return achievement
        return None
    
    async def _update_first_friend_achievement(self, user_id: UUID) -> UserAchievement | None:
        is_completed = await self.uow.friendship.has_friends(user_id)
        if is_completed:
            achievement = await self.uow.user_achievement.grant(user_id, 'first_friend')
            return achievement
        return None
    
    async def _update_aesthetic_achievement(self, user: User) -> UserAchievement | None:
        fields = (
            user.name,
            user.bio,

            user.avatar_key,
            user.music_key,

            user.city,
            user.university,
            user.institute,
            user.group
        )
        is_completed = all(
            value is not None and bool(value.strip())
            for value in fields
        )
        if is_completed:
            achievement = await self.uow.user_achievement.grant(user.user_id, 'aesthetic')
            return achievement
        return None

    async def _update_early_adopter_achievement(self, user_id: UUID) -> UserAchievement | None:
        first_users_ids = await self.uow.user.get_first_user_ids()
        is_completed = user_id in first_users_ids
        if is_completed:
            achievement = await self.uow.user_achievement.grant(user_id, 'early_adopter')
            return achievement
        return None
