
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.patient import Patient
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
@router.get("/")
def get_patients(
    q: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_department("receptionist", "doctor")
    )
):

    query = db.query(Patient)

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

    return {
        "success": True,
        "message": "Patient retrieved successfully",
        "data": patient_data(patient)
    }


# 4. Update patient information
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


# 5. Delete patient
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
