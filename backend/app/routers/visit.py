
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.patient import Patient
from app.models.user import User
from app.models.visit import Visit
from app.schemas.visit import VisitCreate, VisitUpdate, VisitResponse
from app.dependencies import require_department


router = APIRouter(
    prefix="/api/v1/visits",
    tags=["Visits"]
)


@router.post("/", response_model=VisitResponse, status_code=201)
def create_visit(
    data: VisitCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_department("receptionist"))
):
    patient = db.query(Patient).filter(
        Patient.id == data.patient_id
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    doctor = db.query(User).filter(
        User.id == data.doctor_id,
        User.account_role == "user",
        User.department_role == "doctor",
        User.active == True
    ).first()

    if not doctor:
        raise HTTPException(status_code=400, detail="Valid active doctor not found")

    visit = Visit(
        patient_id=data.patient_id,
        doctor_id=data.doctor_id,
        reason=data.reason,
        status="scheduled"
    )

    db.add(visit)
    db.commit()
    db.refresh(visit)

    return visit


@router.get("/", response_model=list[VisitResponse])
def get_visits(
    db: Session = Depends(get_db),
    current_user=Depends(require_department("receptionist", "doctor"))
):
    query = db.query(Visit)

    if current_user.department_role == "doctor":
        query = query.filter(Visit.doctor_id == current_user.id)

    return query.order_by(Visit.id.desc()).all()


@router.get("/{visit_id}", response_model=VisitResponse)
def get_visit(
    visit_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_department("receptionist", "doctor"))
):
    query = db.query(Visit).filter(Visit.id == visit_id)

    if current_user.department_role == "doctor":
        query = query.filter(Visit.doctor_id == current_user.id)

    visit = query.first()

    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    return visit


@router.put("/{visit_id}", response_model=VisitResponse)
def update_visit(
    visit_id: int,
    data: VisitUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_department("receptionist", "doctor"))
):
    visit = db.query(Visit).filter(Visit.id == visit_id).first()

    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    if current_user.department_role == "doctor":
        if visit.doctor_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not your assigned visit")

        if data.doctor_id is not None or data.reason is not None:
            raise HTTPException(status_code=403, detail="Doctor can only update visit status")

    updates = data.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(status_code=400, detail="No update data provided")

    if "status" in updates:
        allowed_statuses = [
            "scheduled", "in_progress", "completed", "cancelled"
        ]
        if updates["status"] not in allowed_statuses:
            raise HTTPException(status_code=400, detail="Invalid visit status")

    if "doctor_id" in updates:
        doctor = db.query(User).filter(
            User.id == updates["doctor_id"],
            User.account_role == "user",
            User.department_role == "doctor",
            User.active == True
        ).first()

        if not doctor:
            raise HTTPException(status_code=400, detail="Valid active doctor not found")

    for key, value in updates.items():
        setattr(visit, key, value)

    db.commit()
    db.refresh(visit)

    return visit


@router.delete("/{visit_id}")
def delete_visit(
    visit_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_department("receptionist"))
):
    visit = db.query(Visit).filter(Visit.id == visit_id).first()

    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    db.delete(visit)
    db.commit()

    return {
        "success": True,
        "message": "Visit deleted successfully",
        "data": {"id": visit_id}
    }
