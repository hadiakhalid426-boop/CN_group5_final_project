
import jwt

from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.database import SessionLocal
from app.models.user import User
from app.security import decode_access_token


PUBLIC_ROUTES = {
    ("GET", "/api/v1/health"),
    ("GET", "/api/v1/whoami"),
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/logout")
}


def error_response(status_code, message):
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "message": message,
            "data": None
        }
    )


def get_account_role(user_id):
    with SessionLocal() as db:
        user = db.get(User, user_id)

        if user is None or not user.active:
            return None

        return user.account_role


class AuthorizationMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request, call_next):

        path = request.url.path.rstrip("/")
        method = request.method

        # Non-API routes, including Swagger documentation
        if not path.startswith("/api/v1/"):
            return await call_next(request)

        # Public API endpoints
        if (method, path) in PUBLIC_ROUTES:
            return await call_next(request)

        # Read authentication cookie
        token = request.cookies.get("token")

        if not token:
            return error_response(
                401, "Authentication required"
            )

        # Verify JWT
        try:
            payload = decode_access_token(token)
            user_id = int(payload["sub"])

        except (jwt.InvalidTokenError,
                ValueError, KeyError, TypeError):
            return error_response(
                401, "Invalid or expired authentication token"
            )

        # Retrieve current account role from PostgreSQL
        account_role = await run_in_threadpool(
            get_account_role,
            user_id
        )

        if account_role is None:
            return error_response(
                401, "Account unavailable"
            )

        # Protect administrative routes
        admin_route = (
            path == "/api/v1/admin"
            or path.startswith("/api/v1/admin/")
            or path == "/api/v1/auth/register"
        )

        if admin_route and account_role != "admin":
            return error_response(
                403, "Administrator access required"
            )

        return await call_next(request)
