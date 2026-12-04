
from fastapi import FastAPI

app = FastAPI(
    title="MediConnect API",
    description="Hospital Management and Departmental Communication System",
    version="1.0.0"
)


@app.get("/")
def root():
    return {
        "success": True,
        "message": "MediConnect backend is running"
    }
