
import jwt

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.security import decode_access_token


def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
) -> User:

    token = request.cookies.get("token")

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token"
        )

    user = db.get(User, user_id)

    if user is None or not user.active:
        raise HTTPException(
            status_code=401,
            detail="Account unavailable"
        )

    return user


def require_admin(
    current_user: User = Depends(get_current_user)
) -> User:

    if current_user.account_role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator access required"
        )

    return current_user


def require_department(*roles: str):

    def check_department(
        current_user: User = Depends(get_current_user)
    ) -> User:

        if (
            current_user.account_role != "user"
            or current_user.department_role not in roles
        ):
            raise HTTPException(
                status_code=403,
                detail="Department access denied"
            )

        return current_user

    return check_department
