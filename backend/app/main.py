
from fastapi import FastAPI
from app.routers import laboratory, pharmacy, notifications
from app.routers import system, auth, admin, patient, visit, clinical_note
from app.exceptions import register_exception_handlers
from app.middleware import AuthorizationMiddleware


app = FastAPI(
    title="MediConnect API",
    description="Hospital Management and Departmental Communication System",
    version="1.0.0"
)


# Register global exception handlers
register_exception_handlers(app)

# Register authorization middleware
app.add_middleware(AuthorizationMiddleware)


@app.get("/")
def root():
    return {
        "success": True,
        "message": "MediConnect backend is running",
        "data": None
    }


# Register API routers
app.include_router(system.router)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(patient.router)
app.include_router(visit.router)
app.include_router(clinical_note.router)

app.include_router(pharmacy.router)
app.include_router(laboratory.router)
app.include_router(notifications.router)