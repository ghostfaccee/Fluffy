from uuid import uuid4
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.model import User, Achievement, Post, Story, Friendship
from app.utils import hash_password
from app.repository import UnitOfWork, StoryRepository, PostRepository, FriendshipRepository, UserRepository
from app.services import achievement as achievement_module
from app.exceptions import user as user_exc
from app.exceptions import achievement as achievement_exc
from app.schemas import CreateUserAchievement

# === fixtures ===

@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    instance = User(
        username = 'test_user',
        name = 'testuser',
        email = 'test_user@mail.com',
        hashed_password = hash_password('testpass'),
        is_active = True
    )
    db_session.add(instance)
    await db_session.flush()
    return instance

@pytest.fixture
async def init_all_achievements(db_session) -> None:
    achievements_templates = [
        ('aboveground', 'Надполье', 'Найти тайную страницу', 'mythic'),
        ('underground', 'Подполье', 'Найти тайный эндпоинт', 'mythic'),
        ('storyteller', 'Сторителлер', 'Опубликовать историю', 'rare'),
        ('blogger', 'Блогер', 'Опубликовать пост', 'rare'),
        ('first_friend', 'Друг моего друга', 'Завести друга', 'rare'),
        ('aesthetic', 'Эстетик', 'Полностью оформленный профиль', 'epic'),
        ('logout', 'Я устал.. Я ухожу..', 'Выйти из аккаунта', 'epic'),
        ('early_adopter', 'А вот в наше время..', 'Стать одним из первых юзеров', 'legendary')
    ]
    achievements = []
    for ach_temp in achievements_templates:
        achievement = Achievement(code = ach_temp[0], title = ach_temp[1], description = ach_temp[2], rarity = ach_temp[3], icon_key = ach_temp[0])
        achievements.append(achievement)
        db_session.add(achievement)
    await db_session.flush()
    return achievements

# === grant ===

@pytest.mark.unit
@pytest.mark.asyncio
async def test_grant_but_user_doesnt_exists(
    db_session: AsyncSession
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    with pytest.raises(user_exc.UserDoesNotExists):
        await service.grant(uuid4(), CreateUserAchievement(code = 'underground'))

@pytest.mark.unit
@pytest.mark.asyncio
async def test_grant_but_achievement_already_granted(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    underground_achievement: Achievement = init_all_achievements[1]
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    await service.grant(test_user.user_id, CreateUserAchievement(code = underground_achievement.code))
    with pytest.raises(achievement_exc.AchievementAlreadyGranted):
        await service.grant(test_user.user_id, CreateUserAchievement(code = underground_achievement.code))

@pytest.mark.unit
@pytest.mark.asyncio
async def test_grant_success(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    for ach in init_all_achievements:
        await service.grant(test_user.user_id, CreateUserAchievement(code = ach.code))

# === get_user_achievements ===

@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_user_achievements_but_user_doesnt_exists(
    db_session: AsyncSession,
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    with pytest.raises(user_exc.UserDoesNotExists):
        await service.get_user_achievements(uuid4())

@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_user_achievements_success(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    for ach in init_all_achievements:
        await service.grant(test_user.user_id, CreateUserAchievement(code = ach.code))
    user_achievements = await service.get_user_achievements(test_user.user_id)
    assert len(init_all_achievements) == len(user_achievements)
    assert user_achievements[0].achievement_code == init_all_achievements[0].code

# === get_another_user_achievements ===

@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_another_user_achievements_but_from_user_doesnt_exists(
    db_session: AsyncSession,
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    with pytest.raises(user_exc.UserDoesNotExists):
        await service.get_another_user_achievements(uuid4(), uuid4())

@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_another_user_achievements_but_user_doesnt_exists(
    db_session: AsyncSession,
    test_user: User
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    with pytest.raises(user_exc.UserDoesNotExists):
        await service.get_another_user_achievements(test_user.user_id, uuid4())

@pytest.mark.unit
@pytest.mark.asyncio
async def test_get_another_user_achievements_success(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    user = User(
        username = 'user',
        name = 'user',
        email = 'user@mail.com',
        hashed_password = hash_password('testpass'),
        is_active = True
    )
    db_session.add(user)
    await db_session.flush()
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    for ach in init_all_achievements:
        await service.grant(user.user_id, CreateUserAchievement(code = ach.code))
    user_achievements = await service.get_another_user_achievements(test_user.user_id, user.user_id)
    assert len(init_all_achievements) == len(user_achievements)
    assert user_achievements[0].achievement_code == init_all_achievements[0].code

# === update_user_achievements ===

@pytest.mark.unit
@pytest.mark.asyncio
async def test_update_user_achievements_but_user_doesnt_exists(
    db_session: AsyncSession
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    with pytest.raises(user_exc.UserDoesNotExists):
        await service.update_user_achievements(uuid4())

@pytest.mark.unit
@pytest.mark.asyncio
async def test_update_user_achievements_but_user_complete_nothing(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement],
    monkeypatch: pytest.MonkeyPatch
) -> None:
    has_posts = AsyncMock(return_value = False)
    has_stories = AsyncMock(return_value = False)
    has_friends = AsyncMock(return_value = False)
    get_first_user_ids = AsyncMock(return_value = [])

    monkeypatch.setattr(PostRepository, 'has_posts', has_friends)
    monkeypatch.setattr(StoryRepository, 'has_stories', has_stories)
    monkeypatch.setattr(FriendshipRepository, 'has_friends', has_friends)
    monkeypatch.setattr(UserRepository, 'get_first_user_ids', get_first_user_ids)

    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    result = await service.update_user_achievements(test_user.user_id)

    assert result == []

@pytest.mark.unit
@pytest.mark.asyncio
async def test_update_user_achievements_but_user_complete_all(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement],
    monkeypatch: pytest.MonkeyPatch
) -> None:
    has_posts = AsyncMock(return_value = True)
    has_stories = AsyncMock(return_value = True)
    has_friends = AsyncMock(return_value = True)
    get_first_user_ids = AsyncMock(return_value = [test_user.user_id])

    monkeypatch.setattr(PostRepository, 'has_posts', has_friends)
    monkeypatch.setattr(StoryRepository, 'has_stories', has_stories)
    monkeypatch.setattr(FriendshipRepository, 'has_friends', has_friends)
    monkeypatch.setattr(UserRepository, 'get_first_user_ids', get_first_user_ids)

    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    result = await service.update_user_achievements(test_user.user_id)

    assert len(result) == 4

# === _update_blogger_achievement ===

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_blogger_achievement_success(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement],
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    instance = Post(
        title = 'title',
        author_id = test_user.user_id,
        content = 'content'
    )
    db_session.add(instance)
    await db_session.flush()
    achievement = await service._update_blogger_achievement(test_user.user_id)
    assert achievement.achievement_code == 'blogger'

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_blogger_achievement_but_achievement_is_granted(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    instance = Post(
        title = 'title',
        author_id = test_user.user_id,
        content = 'content'
    )
    db_session.add(instance)
    await db_session.flush()
    achievement = await service._update_blogger_achievement(test_user.user_id)
    await db_session.commit()
    achievement = await service._update_blogger_achievement(test_user.user_id)
    assert achievement is None

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_blogger_achievement_but_achievement_is_not_completed(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_blogger_achievement(test_user.user_id)
    assert achievement is None

# === _update_storyteller_achievement ===

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_storyteller_achievement_success(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    instance = Story(
        title = 'title',
        media_key = 'media_key',
        author_id = test_user.user_id
    )
    instance.author = test_user
    db_session.add(instance)
    await db_session.flush()
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_storyteller_achievement(test_user.user_id)
    assert achievement.achievement_code == 'storyteller'

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_storyteller_achievement_but_achievement_is_granted(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    instance = Story(
        title = 'title',
        media_key = 'media_key',
        author_id = test_user.user_id
    )
    instance.author = test_user
    db_session.add(instance)
    await db_session.flush()
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_storyteller_achievement(test_user.user_id)
    await db_session.commit()
    achievement = await service._update_storyteller_achievement(test_user.user_id)
    assert achievement is None

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_storyteller_achievement_but_achievement_is_not_completed(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_storyteller_achievement(test_user.user_id)
    assert achievement is None

# === _update_first_friend_achievement ===

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_first_friend_achievement_success(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    second_user = User(
        username = 'test_second_user',
        name = 'testuser',
        email = 'test_second_user@mail.com',
        hashed_password = hash_password('testpass'),
        is_active = True
    )
    db_session.add(second_user)
    await db_session.flush()
    low_user_id, high_user_id = sorted([test_user.user_id, second_user.user_id])
    instance = Friendship(
        user_low_id = low_user_id,
        user_high_id = high_user_id,
        requested_by = test_user.user_id,
        status = 'accepted'
    )
    db_session.add(instance)
    await db_session.flush()
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_first_friend_achievement(test_user.user_id)
    assert achievement.achievement_code == 'first_friend'

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_first_friend_achievement_but_achievements_is_granted(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    second_user = User(
        username = 'test_second_user',
        name = 'testuser',
        email = 'test_second_user@mail.com',
        hashed_password = hash_password('testpass'),
        is_active = True
    )
    db_session.add(second_user)
    await db_session.flush()
    low_user_id, high_user_id = sorted([test_user.user_id, second_user.user_id])
    instance = Friendship(
        user_low_id = low_user_id,
        user_high_id = high_user_id,
        requested_by = test_user.user_id,
        status = 'accepted'
    )
    db_session.add(instance)
    await db_session.flush()
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_first_friend_achievement(test_user.user_id)
    await db_session.commit()
    achievement = await service._update_first_friend_achievement(test_user.user_id)
    assert achievement is None

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_first_friend_achievement_but_achievement_is_not_completed(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_first_friend_achievement(test_user.user_id)
    assert achievement is None

# === _update_aesthetic_achievement ===

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_aesthetic_achievement_success(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    test_user.bio = 'bio'
    test_user.avatar_key = 'avatar_key'
    test_user.music_key = 'music_key'
    test_user.city = 'city'
    test_user.university = 'university'
    test_user.institute = 'institute'
    test_user.group = 'group'

    await db_session.flush()

    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_aesthetic_achievement(test_user)
    assert achievement.achievement_code == 'aesthetic'

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_aesthetic_achievement_but_achievement_is_granted(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    test_user.bio = 'bio'
    test_user.avatar_key = 'avatar_key'
    test_user.music_key = 'music_key'
    test_user.city = 'city'
    test_user.university = 'university'
    test_user.institute = 'institute'
    test_user.group = 'group'

    await db_session.flush()

    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_aesthetic_achievement(test_user)
    await db_session.commit()
    achievement = await service._update_aesthetic_achievement(test_user)
    assert achievement is None

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_aesthetic_achievement_but_achievement_is_not_completed(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_aesthetic_achievement(test_user)
    assert achievement is None

# === _update_early_adopter_achievement ===

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_early_adopter_achievement_success(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_early_adopter_achievement(test_user.user_id)
    assert achievement.achievement_code == 'early_adopter'

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_early_adopter_achievement_but_achievement_is_granted(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement]
) -> None:
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_early_adopter_achievement(test_user.user_id)
    await db_session.commit()
    achievement = await service._update_early_adopter_achievement(test_user.user_id)
    assert achievement is None

@pytest.mark.unit
@pytest.mark.asyncio
async def test__update_early_adopter_achievement_but_achievement_is_not_completed(
    db_session: AsyncSession,
    test_user: User,
    init_all_achievements: list[Achievement],
    monkeypatch: pytest.MonkeyPatch
) -> None:
    get_first_user_ids = AsyncMock(return_value = [])
    monkeypatch.setattr(UserRepository, 'get_first_user_ids', get_first_user_ids)
    service = achievement_module.UserAchievementService(UnitOfWork(db_session))
    achievement = await service._update_early_adopter_achievement(test_user.user_id)
    assert achievement is None
