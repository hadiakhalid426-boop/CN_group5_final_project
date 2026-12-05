
import socket

from fastapi import APIRouter, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import SERVER_IP
from app.database import engine


router = APIRouter(
    prefix="/api/v1",
    tags=["System"]
)


@router.get("/health")
def health():
    database_reachable = False

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        database_reachable = True

    except SQLAlchemyError:
        database_reachable = False

    return {
        "success": True,
        "message": "Server health information",
        "data": {
            "hostname": socket.gethostname(),
            "ip": SERVER_IP,
            "database": database_reachable
        }
    }


@router.get("/whoami")
def whoami(request: Request):
    client_ip = request.client.host

    if client_ip == "127.0.0.1" or client_ip == SERVER_IP:
        connection_type = "LOCAL"
    else:
        connection_type = "REMOTE"

    return {
        "success": True,
        "message": "Client connection information",
        "data": {
            "client_ip": client_ip,
            "server_ip": SERVER_IP,
            "connection_type": connection_type
        }
    }
