from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.user import router as user_router
from app.api.v1.endpoints.message import router as message_router
from app.api.v1.endpoints.websocket import router as ws_rotuer
from app.api.v1.endpoints.group import router as group_router
from app.api.v1.endpoints.post import router as post_router
from app.api.v1.endpoints.story import router as story_router
from app.api.v1.endpoints.friendship import router as friendship_router
from app.api.v1.endpoints.achievement import router as achievement_router

router = APIRouter()

@router.get('/')
async def main_page():
    return {'detail': 'Welcome to Fluffy'}

router.include_router(auth_router)
router.include_router(user_router)
router.include_router(message_router)
router.include_router(ws_rotuer)
router.include_router(group_router)
router.include_router(post_router)
router.include_router(story_router)
router.include_router(friendship_router)
router.include_router(achievement_router)