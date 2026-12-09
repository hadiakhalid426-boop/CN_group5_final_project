
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.patient import Patient
from app.models.visit import Visit
from app.models.clinical_note import ClinicalNote
from app.schemas.patient import PatientCreate, PatientUpdate
from app.security import encrypt_field, decrypt_field
from app.dependencies import require_department


router = APIRouter(
    prefix="/api/v1/patients",
    tags=["Patients"]
)


# Convert patient database object into API response data
def patient_data(patient):

    return {
        "id": patient.id,
        "full_name": patient.full_name,
        "age": patient.age,
        "gender": patient.gender,
        "phone": decrypt_field(patient.phone),
        "address": patient.address,
        "created_at": patient.created_at
    }


# 1. Create a patient
@router.post("/", status_code=201)
def create_patient(
    patient: PatientCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_department("receptionist"))
):

    new_patient = Patient(
        full_name=patient.full_name,
        age=patient.age,
        gender=patient.gender,
        phone=encrypt_field(patient.phone),
        address=patient.address
    )

    db.add(new_patient)
    db.commit()
    db.refresh(new_patient)

    return {
        "success": True,
        "message": "Patient created successfully",
        "data": patient_data(new_patient)
    }


# 2. Get all patients or search by name
# Doctors can only see their assigned patients
@router.get("/")
def get_patients(
    q: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_department("receptionist", "doctor")
    )
):

    query = db.query(Patient)

    if current_user.department_role == "doctor":

        query = query.join(
            Visit,
            Visit.patient_id == Patient.id
        ).filter(
            Visit.doctor_id == current_user.id
        ).distinct()

    if q:
        query = query.filter(
            Patient.full_name.ilike(f"%{q}%")
        )

    patients = query.order_by(
        Patient.id.desc()
    ).limit(100).all()

    return {
        "success": True,
        "message": "Patients retrieved successfully",
        "data": [patient_data(p) for p in patients]
    }


# 3. Get one patient by ID
@router.get("/{patient_id}")
def get_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_department("receptionist", "doctor")
    )
):

    patient = db.get(Patient, patient_id)

    if patient is None:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    # Doctors can only access patients assigned to them
    if current_user.department_role == "doctor":

        assigned_visit = db.query(Visit).filter(
            Visit.patient_id == patient_id,
            Visit.doctor_id == current_user.id
        ).first()

        if assigned_visit is None:
            raise HTTPException(
                status_code=403,
                detail="You are not assigned to this patient"
            )

    return {
        "success": True,
        "message": "Patient retrieved successfully",
        "data": patient_data(patient)
    }


# 4. Patient History
@router.get("/{patient_id}/history")
def get_patient_history(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_department("receptionist", "doctor")
    )
):

    patient = db.get(Patient, patient_id)

    if patient is None:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    visits_query = db.query(Visit).filter(
        Visit.patient_id == patient_id
    )

    # Doctors can only view visits assigned to them
    if current_user.department_role == "doctor":

        visits_query = visits_query.filter(
            Visit.doctor_id == current_user.id
        )

        if not visits_query.first():
            raise HTTPException(
                status_code=403,
                detail="You are not assigned to this patient"
            )

    visits = visits_query.order_by(
        Visit.id.desc()
    ).all()

    history_visits = []

    for visit in visits:

        notes = db.query(ClinicalNote).filter(
            ClinicalNote.visit_id == visit.id
        ).order_by(
            ClinicalNote.id.desc()
        ).all()

        history_visits.append({
            "visit_id": visit.id,
            "doctor_id": visit.doctor_id,
            "reason": visit.reason,
            "status": visit.status,
            "created_at": visit.created_at,
            "clinical_notes": [
                {
                    "id": note.id,
                    "doctor_id": note.doctor_id,
                    "note_text": note.note_text,
                    "created_at": note.created_at,
                    "updated_at": note.updated_at
                }
                for note in notes
            ]
        })

    return {
        "success": True,
        "message": "Patient history retrieved successfully",
        "data": {
            "patient": patient_data(patient),
            "visits": history_visits
        }
    }


# 5. Update patient information
@router.put("/{patient_id}")
def update_patient(
    patient_id: int,
    patient_data_input: PatientUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_department("receptionist"))
):

    patient = db.get(Patient, patient_id)

    if patient is None:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    update_data = patient_data_input.model_dump(
        exclude_unset=True
    )

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No update information provided"
        )

    for field, value in update_data.items():

        if field != "address" and value is None:
            raise HTTPException(
                status_code=400,
                detail=f"{field} cannot be empty"
            )

        if field == "phone":
            value = encrypt_field(value)

        setattr(patient, field, value)

    db.commit()
    db.refresh(patient)

    return {
        "success": True,
        "message": "Patient updated successfully",
        "data": patient_data(patient)
    }


# 6. Delete patient
@router.delete("/{patient_id}")
def delete_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_department("receptionist"))
):

    patient = db.get(Patient, patient_id)

    if patient is None:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    db.delete(patient)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Patient cannot be deleted because related records exist"
        )

    return {
        "success": True,
        "message": "Patient deleted successfully",
        "data": None
    }
