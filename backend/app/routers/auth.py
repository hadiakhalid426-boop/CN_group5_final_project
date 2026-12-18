
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response
)

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.user import User
from app.routers.admin import record_audit_event

from app.config import (
    COOKIE_SECURE,
    JWT_EXPIRY_MINUTES
)

from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    ChangePasswordRequest,
    UserResponse
)

from app.security import (
    hash_password,
    verify_password,
    create_access_token
)

from app.dependencies import (
    get_current_user,
    require_admin
)


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"]
)


# Register a new staff account
@router.post("/register", status_code=201)
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):

    email = str(data.email).lower()

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="An account with this email already exists"
        )

    user = User(
        name=data.name,
        email=email,
        password_hash=hash_password(data.password),
        account_role=data.account_role,
        department_role=data.department_role,
        active=True
    )

    try:
        db.add(user)
        db.flush()
        record_audit_event(
            db,
            actor_id=admin.id,
            action="staff_registered",
            target_type="user",
            target_id=user.id,
            details=(
                f"account_role={user.account_role}, "
                f"department_role={user.department_role}"
            ),
        )
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Unable to register account with these details"
        )

    db.refresh(user)

    return {
        "success": True,
        "message": "Staff account registered successfully",
        "data": UserResponse.model_validate(user)
    }


# Login
@router.post("/login")
def login(
    data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db)
):

    email = str(data.email).lower()

    user = db.scalar(
        select(User).where(User.email == email)
    )

    if (
        user is None
        or not user.active
        or not verify_password(
            data.password,
            user.password_hash
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token = create_access_token(user.id)

    response.set_cookie(
        key="token",
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="strict",
        max_age=JWT_EXPIRY_MINUTES * 60,
        path="/"
    )

    return {
        "success": True,
        "message": "Login successful",
        "data": UserResponse.model_validate(user)
    }


# Logout
@router.post("/logout")
def logout(response: Response):

    response.delete_cookie(
        key="token",
        path="/",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="strict"
    )

    return {
        "success": True,
        "message": "Logout successful",
        "data": None
    }


# Get currently authenticated user
@router.get("/me")
def me(
    current_user: User = Depends(get_current_user)
):

    return {
        "success": True,
        "message": "Current user information",
        "data": UserResponse.model_validate(current_user)
    }


# Change password
@router.post("/change-password")
def change_password(
    data: ChangePasswordRequest,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if not verify_password(
        data.current_password,
        current_user.password_hash
    ):
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect"
        )

    if verify_password(
        data.new_password,
        current_user.password_hash
    ):
        raise HTTPException(
            status_code=400,
            detail="New password must be different"
        )

    current_user.password_hash = hash_password(
        data.new_password
    )

    db.commit()

    response.delete_cookie(
        key="token",
        path="/",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="strict"
    )

    return {
        "success": True,
        "message": "Password changed successfully. Please login again.",
        "data": None
    }
