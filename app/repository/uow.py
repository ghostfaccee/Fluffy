from sqlalchemy.ext.asyncio import AsyncSession
from app.repository import UserRepository, MessageRepository
from app.repository import GroupMemberRepository, GroupMessageRepository, GroupRepository
from app.repository import PostRepository
from app.repository import StoryRepository
from app.repository.friendship import FriendshipRepository # circular import
from app.repository.achievement import UserAchievementRepository

class UnitOfWork:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user = UserRepository(session)
        self.post = PostRepository(session)
        self.message = MessageRepository(session)
        self.group = GroupRepository(session)
        self.group_member = GroupMemberRepository(session)
        self.group_message = GroupMessageRepository(session)
        self.story = StoryRepository(session)
        self.friendship = FriendshipRepository(session)
        self.user_achievement = UserAchievementRepository(session)
    
    async def commit(self) -> None:
        await self.session.commit()
    
    async def rollback(self) -> None:
        await self.session.rollback()
