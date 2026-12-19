from fastapi import APIRouter, Depends

from app.models.user import User
from app.schemas.user import UserOut
from app.utils.security import get_current_user

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/me",
    response_model=UserOut,
    summary="Get the current user",
    description="Returns the profile of the user that owns the Bearer token. "
                "The frontend calls this after login to show the user's name and email.",
    responses={
        200: {"description": "Current user"},
        401: {"description": "Missing or invalid token"},
    },
)
def read_me(current_user: User = Depends(get_current_user)):
    return current_user
