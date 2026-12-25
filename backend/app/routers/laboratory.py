
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_department

from app.models.user import User
from app.models.visit import Visit
from app.models.patient import Patient
from app.models.lab_request import LabRequest
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from app.routers.notifications import create_and_send_notification



from app.schemas.lab_request import (
    LabRequestCreate,
    LabResultUpdate,
    LabRequestResponse,
    LabSummaryResponse
)


router = APIRouter(
    prefix="/api/v1/lab-requests",
    tags=["Laboratory"]
)


# Build lab request response with patient, visit, and staff details
def build_lab_request_response(db, lab_request):

    visit = db.get(Visit, lab_request.visit_id)

    patient_name = None
    visit_reason = None
    visit_status = None

    if visit is not None:
        visit_reason = visit.reason
        visit_status = visit.status
        patient = db.get(Patient, visit.patient_id)

        if patient is not None:
            patient_name = patient.full_name

    requester = db.get(User, lab_request.requested_by)
    requested_by_name = requester.name if requester is not None else None

    completed_by_name = None
    if lab_request.completed_by is not None:
        completer = db.get(User, lab_request.completed_by)
        completed_by_name = completer.name if completer is not None else None

    response_data = LabRequestResponse.model_validate(
        lab_request
    ).model_dump()

    response_data["patient_name"] = patient_name
    response_data["requested_by_name"] = requested_by_name
    response_data["completed_by_name"] = completed_by_name
    response_data["visit_reason"] = visit_reason
    response_data["visit_status"] = visit_status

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


# 2. Get laboratory dashboard summary
@router.get("/summary")
def get_lab_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("doctor", "lab")
    )
):

    base_query = select(LabRequest)

    if current_user.department_role == "doctor":
        base_query = base_query.join(
            Visit,
            Visit.id == LabRequest.visit_id
        ).where(
            Visit.doctor_id == current_user.id
        )

    total_requests = db.scalar(
        select(func.count()).select_from(base_query.subquery())
    ) or 0

    pending_requests = db.scalar(
        select(func.count()).select_from(
            base_query.where(LabRequest.status == "pending").subquery()
        )
    ) or 0

    completed_requests = db.scalar(
        select(func.count()).select_from(
            base_query.where(LabRequest.status == "completed").subquery()
        )
    ) or 0

    recent_items = db.scalars(
        base_query.order_by(
            LabRequest.created_at.desc(),
            LabRequest.id.desc()
        ).limit(5)
    ).all()

    summary = LabSummaryResponse(
        total_requests=total_requests,
        pending_requests=pending_requests,
        completed_requests=completed_requests,
        recent_requests=[
            build_lab_request_response(db, item)
            for item in recent_items
        ]
    )

    return {
        "success": True,
        "message": "Laboratory summary retrieved",
        "data": summary
    }


# 3. Get laboratory requests
@router.get("/")
def list_lab_requests(
    status: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("doctor", "lab")
    )
):

    query = select(LabRequest)
    visit_joined = False

    if current_user.department_role == "doctor":

        query = query.join(
            Visit,
            Visit.id == LabRequest.visit_id
        ).where(
            Visit.doctor_id == current_user.id
        )
        visit_joined = True

    if status is not None:

        if status not in ("pending", "completed"):
            raise HTTPException(
                status_code=400,
                detail="Invalid laboratory status"
            )

        query = query.where(
            LabRequest.status == status
        )

    if search is not None and search.strip():

        term = f"%{search.strip()}%"

        if not visit_joined:
            query = query.join(
                Visit,
                Visit.id == LabRequest.visit_id
            )

        query = query.join(
            Patient,
            Patient.id == Visit.patient_id
        ).where(
            or_(
                Patient.full_name.ilike(term),
                LabRequest.test_name.ilike(term)
            )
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
    background_tasks: BackgroundTasks,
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

    background_tasks.add_task(
    create_and_send_notification,
    lab_request.requested_by,
    "lab_result_completed",
    lab_request.id
)
    return {
        "success": True,
        "message": "Laboratory result submitted",
        "data": build_lab_request_response(db, lab_request)
    }
