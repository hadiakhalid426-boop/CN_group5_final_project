# CN_group5_final_project



# MediConnect — Phase 1

## Computer Networks Project

**Institution:** Information Technology University, Lahore  
**Group:** 5  
**Project:** Secure Hospital Management and Departmental Communication System  
**Phase:** Backend, Database and Sockets  
**Team:** Hadia and Mehwish

## Project Overview

MediConnect is a centralized hospital staff management system designed to facilitate communication between receptionists, doctors, laboratory staff, pharmacy staff and administrators.

Phase 1 implements the REST API, PostgreSQL database, authentication, authorization, departmental workflows and TCP socket communication.

## Technology Stack

- Python 3.12
- FastAPI and Uvicorn
- PostgreSQL 16
- SQLAlchemy ORM and psycopg2-binary
- PyJWT (HS256)
- bcrypt password hashing
- Fernet field encryption
- Pydantic input validation
- Python socket programming
- Git and GitHub

## Implemented Modules

- Staff registration, login, logout and password management
- JWT cookie-based authentication
- Role-based authorization middleware
- Patient management
- Visit management and doctor assignment
- Clinical notes and patient history
- Laboratory requests and results
- Prescriptions
- Medicine inventory
- Transactional pharmacy dispensing
- Health and client identification endpoints
- TCP socket client and server

## Project Structure

- `backend/app/models/` — SQLAlchemy database models
- `backend/app/schemas/` — Pydantic validation schemas
- `backend/app/routers/` — REST API endpoints
- `backend/app/security.py` — Password hashing, encryption and JWT utilities
- `backend/app/middleware.py` — Authorization middleware
- `backend/app/dependencies.py` — Authentication and departmental access checks
- `backend/app/exceptions.py` — API exception handling
- `backend/app/init_db.py` — Database initialization
- `backend/app/create_admin.py` — Administrator account setup
- `backend/tests/` — Security and validation tests
- `socket_tests/` — TCP socket programs
- `evidence/` — Captured testing screenshots

## Installation and Setup

### 1. Create a Python virtual environment

```bash
python3.12 -m venv .venv
```

Activate on macOS/Linux:

```bash
source .venv/bin/activate
```

Activate on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
pip install -r backend/requirements.txt
```

### 3. Configure PostgreSQL

Install and start PostgreSQL 16. Create a database named `mediconnect` and a dedicated database user named `mediconnect_user`.

Using an administrative PostgreSQL session:

```sql
CREATE USER mediconnect_user;
\password mediconnect_user
CREATE DATABASE mediconnect OWNER mediconnect_user;
ALTER SYSTEM SET listen_addresses = '127.0.0.1';
```

Restart PostgreSQL after changing its listening address. PostgreSQL must accept TCP connections only through the local loopback interface.

### 4. Configure environment variables

Copy `backend/.env.example` to `backend/.env`.

Configure the database connection URL, server LAN IP, JWT secret and Fernet key.

Generate a JWT secret:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Generate a Fernet key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Use the generated values in the local `.env` file. Keep `COOKIE_SECURE=false` during Phase 1 HTTP testing.

Environment secrets are intentionally excluded from the repository and submission archive.

### 5. Initialize the database

```bash
cd backend
python -m app.init_db
```

### 6. Create the initial administrator

```bash
python -m app.create_admin
```

Enter administrator details and a locally chosen password. Staff demonstration accounts can subsequently be created through the administrator-protected registration endpoint.

### 7. Start the backend

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --no-proxy-headers
```

Swagger documentation:

http://127.0.0.1:8000/docs

Health endpoint:

http://127.0.0.1:8000/api/v1/health

Client identification endpoint:

http://127.0.0.1:8000/api/v1/whoami

## TCP Socket Programs

From the project root, run:

```bash
python socket_tests/server.py
```

In another terminal or on the partner's computer:

```bash
python socket_tests/client.py
```

The socket server uses port 9000. Clients are classified as LOCAL or REMOTE based on their IP address.

## Security

Passwords are hashed using bcrypt. Patient phone information is encrypted at rest using Fernet. JWTs are signed using HS256 and expire after 30 minutes with the default configuration.

Authentication cookies use HttpOnly and SameSite=Strict. PostgreSQL is restricted to loopback connections. Authorization is enforced through middleware and endpoint-level permission checks.

This is an academic prototype intended for fictional demonstration data only. HTTPS deployment is reserved for a later phase. Logout clears the authentication cookie; previously issued JWTs are not immediately revoked server-side.

## Testing Status

Individual backend modules, authentication, authorization, laboratory workflows and pharmacy transactions have been tested during development.

Testing screenshots collected to date are available in the `evidence/` directory.

Final joint end-to-end testing, remaining networking evidence verification and the final security audit are pending at the time of this submission.

## Repository

https://github.com/hadiakhalid426-boop/CN_group5_final_project

## Phase 2 Documentation

MediConnect Phase 2 includes a Vue frontend, FastAPI
backend, PostgreSQL database and WebSocket notifications.

### Deployment Architecture

- Web server: 192.168.28.10
- API server: 192.168.28.20:8000
- PostgreSQL: 127.0.0.1:5432 on the API server
- Host-only subnet: 192.168.28.0/24

### Documentation and Configuration

- [Phase 2 Report](docs/phase2-report.md)
- [Network Architecture and Theory](docs/phase2-network.md)
- [Nginx Configuration](deployment/mediconnect.nginx.conf)
- [Systemd Service](deployment/mediconnect.service)
- [Deployment Dependencies](deployment/requirements.txt)

