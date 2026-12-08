
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin
from app.models.user import User
from app.schemas.auth import UserResponse


router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Administration"]
)


@router.get("/users")
def list_users(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):

    users = db.scalars(
        select(User).order_by(User.id)
    ).all()

    return {
        "success": True,
        "message": "Staff accounts retrieved successfully",
        "data": [
            UserResponse.model_validate(user)
            for user in users
        ]
    }
