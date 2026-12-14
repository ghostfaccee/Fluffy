from fastapi import HTTPException, status

class AchievementAlreadyGranted(HTTPException):
    def __init__(self):
        super().__init__(status.HTTP_409_CONFLICT, 'Achievement already granted')
