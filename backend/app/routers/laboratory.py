
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_department

from app.models.user import User
from app.models.visit import Visit
from app.models.patient import Patient
from app.models.lab_request import LabRequest

from app.schemas.lab_request import (
    LabRequestCreate,
    LabResultUpdate,
    LabRequestResponse
)


router = APIRouter(
    prefix="/api/v1/lab-requests",
    tags=["Laboratory"]
)


# Build lab request response with patient name
def build_lab_request_response(db, lab_request):

    visit = db.get(Visit, lab_request.visit_id)

    patient_name = None

    if visit is not None:
        patient = db.get(Patient, visit.patient_id)

        if patient is not None:
            patient_name = patient.full_name

    response_data = LabRequestResponse.model_validate(
        lab_request
    ).model_dump()

    response_data["patient_name"] = patient_name

    return LabRequestResponse.model_validate(response_data)


# 1. Create laboratory request
@router.post("/", status_code=201)
def create_lab_request(
    data: LabRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("doctor")
    )
):

    visit = db.get(Visit, data.visit_id)

    if visit is None:
        raise HTTPException(
            status_code=404,
            detail="Visit not found"
        )

    if visit.doctor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not your assigned visit"
        )

    if visit.status in ("completed", "cancelled"):
        raise HTTPException(
            status_code=400,
            detail="Cannot request tests for a closed visit"
        )

    lab_request = LabRequest(
        visit_id=visit.id,
        requested_by=current_user.id,
        test_name=data.test_name,
        instructions=data.instructions,
        status="pending"
    )

    db.add(lab_request)
    db.commit()
    db.refresh(lab_request)

    return {
        "success": True,
        "message": "Laboratory request created",
        "data": build_lab_request_response(db, lab_request)
    }


# 2. Get laboratory requests
@router.get("/")
def list_lab_requests(
    status: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("doctor", "lab")
    )
):

    query = select(LabRequest)

    if current_user.department_role == "doctor":

        query = query.join(
            Visit,
            Visit.id == LabRequest.visit_id
        ).where(
            Visit.doctor_id == current_user.id
        )

    if status is not None:

        if status not in ("pending", "completed"):
            raise HTTPException(
                status_code=400,
                detail="Invalid laboratory status"
            )

        query = query.where(
            LabRequest.status == status
        )

    requests = db.scalars(
        query.order_by(LabRequest.id.desc())
    ).all()

    return {
        "success": True,
        "message": "Laboratory requests retrieved",
        "data": [
            build_lab_request_response(db, item)
            for item in requests
        ]
    }


# 3. Get one laboratory request
@router.get("/{request_id}")
def get_lab_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("doctor", "lab")
    )
):

    lab_request = db.get(LabRequest, request_id)

    if lab_request is None:
        raise HTTPException(
            status_code=404,
            detail="Laboratory request not found"
        )

    if current_user.department_role == "doctor":

        visit = db.get(Visit, lab_request.visit_id)

        if visit is None or visit.doctor_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Not your assigned visit"
            )

    return {
        "success": True,
        "message": "Laboratory request retrieved",
        "data": build_lab_request_response(db, lab_request)
    }


# 4. Submit laboratory result
@router.patch("/{request_id}/result")
def submit_lab_result(
    request_id: int,
    data: LabResultUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("lab")
    )
):

    lab_request = db.scalar(
        select(LabRequest)
        .where(LabRequest.id == request_id)
        .with_for_update()
    )

    if lab_request is None:
        raise HTTPException(
            status_code=404,
            detail="Laboratory request not found"
        )

    if lab_request.status == "completed":
        raise HTTPException(
            status_code=400,
            detail="Laboratory request already completed"
        )

    lab_request.result = data.result
    lab_request.status = "completed"
    lab_request.completed_by = current_user.id
    lab_request.completed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(lab_request)

    return {
        "success": True,
        "message": "Laboratory result submitted",
        "data": build_lab_request_response(db, lab_request)
    }
