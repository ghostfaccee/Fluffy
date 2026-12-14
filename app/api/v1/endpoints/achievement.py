from uuid import UUID

from fastapi import APIRouter, Depends, status, Request

from app.middleware import RateLimit
from app.services import UserAchievementService
from app.dependencies import get_current_user_uuid, get_user_achievement_service
from app.schemas import CreateUserAchievement, UserAchievementResponse
from app.utils.responses import build_achievement_response

router = APIRouter(prefix = '/achievement', tags = ['achievements'])
limiter = RateLimit.get_limiter()

@router.post('/underground', response_model = UserAchievementResponse, status_code = status.HTTP_201_CREATED)
@limiter.limit('10/minute')
async def grant_achievement_underground(request: Request, current_user_uuid: UUID = Depends(get_current_user_uuid), service: UserAchievementService = Depends(get_user_achievement_service)) -> UserAchievementResponse:
    achievement = await service.grant(current_user_uuid, CreateUserAchievement(code = 'underground'))
    return await build_achievement_response(achievement)

@router.post('/aboveground', response_model = UserAchievementResponse, status_code = status.HTTP_201_CREATED)
@limiter.limit('10/minute')
async def grant_achievement_aboveground(request: Request, current_user_uuid: UUID = Depends(get_current_user_uuid), service: UserAchievementService = Depends(get_user_achievement_service)) -> UserAchievementResponse:
    achievement = await service.grant(current_user_uuid, CreateUserAchievement(code = 'aboveground'))
    return  await build_achievement_response(achievement)

@router.get('', response_model = list[UserAchievementResponse], status_code = status.HTTP_200_OK)
@limiter.limit('20/minute')
async def get_user_achievements(request: Request, current_user_uuid: UUID = Depends(get_current_user_uuid), service: UserAchievementService = Depends(get_user_achievement_service)) -> list[UserAchievementResponse]:
    achievements = await service.get_user_achievements(current_user_uuid)
    return [await build_achievement_response(achievement) for achievement in achievements]

@router.get('/{user_id}', response_model = list[UserAchievementResponse], status_code = status.HTTP_200_OK)
@limiter.limit('20/minute')
async def get_another_user_achievements(request: Request, user_id: UUID, current_user_uuid: UUID = Depends(get_current_user_uuid), service: UserAchievementService = Depends(get_user_achievement_service)) -> list[UserAchievementResponse]:
    achievements = await service.get_another_user_achievements(current_user_uuid, user_id)
    return [await build_achievement_response(achievement) for achievement in achievements]

@router.post('/update', response_model = list[UserAchievementResponse], status_code = status.HTTP_200_OK)
@limiter.limit('20/minute')
async def update_user_achievements(request: Request, current_user_uuid: UUID = Depends(get_current_user_uuid), service: UserAchievementService = Depends(get_user_achievement_service)) -> list[UserAchievementResponse]:
    achievements = await service.update_user_achievements(current_user_uuid)
    return [await build_achievement_response(achievement) for achievement in achievements]
