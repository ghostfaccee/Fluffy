from uuid import UUID
from typing import Literal
from datetime import datetime

from pydantic import BaseModel

from app.schemas import UserResponse

class UserAchievementResponse(BaseModel):
    code: str
    title: str
    description: str
    rarity: str
    icon_key: str
    owner_id: UUID
    owner: UserResponse | None
    unlocked_at: datetime

class CreateUserAchievement(BaseModel):
    code: Literal[
        'aboveground',
        'underground',
        'storyteller',
        'blogger',
        'first_friend',
        'aesthetic',
        'logout',
        'early_adopter',
    ]
