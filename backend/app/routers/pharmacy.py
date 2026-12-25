
from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.dependencies import require_department

from app.models.user import User
from app.models.visit import Visit
from app.models.medicine import Medicine
from app.models.prescription import Prescription
from app.models.dispense import Dispense
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from app.routers.notifications import create_and_send_notification



from app.schemas.medicine import (
    MedicineCreate,
    MedicineStockUpdate,
    MedicineResponse
)

from app.schemas.prescription import (
    PrescriptionCreate,
    PrescriptionResponse,
    DispenseResponse
)


router = APIRouter(
    prefix="/api/v1",
    tags=["Pharmacy"]
)


# Add medicine to inventory
@router.post("/medicines", status_code=201)
def create_medicine(
    data: MedicineCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("pharmacy")
    )
):

    name = data.name.strip().lower()

    existing = db.scalar(
        select(Medicine).where(Medicine.name == name)
    )

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Medicine already exists"
        )

    medicine = Medicine(
        name=name,
        stock_quantity=data.stock_quantity,
        active=True
    )

    try:
        db.add(medicine)
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to add medicine"
        )

    db.refresh(medicine)

    return {
        "success": True,
        "message": "Medicine added to inventory",
        "data": MedicineResponse.model_validate(medicine)
    }


# View medicine inventory
@router.get("/medicines")
def list_medicines(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("doctor", "pharmacy")
    )
):

    medicines = db.scalars(
        select(Medicine)
        .where(Medicine.active.is_(True))
        .order_by(Medicine.id)
    ).all()

    return {
        "success": True,
        "message": "Medicine inventory retrieved",
        "data": [
            MedicineResponse.model_validate(item)
            for item in medicines
        ]
    }


# Add stock to an existing medicine
@router.patch("/medicines/{medicine_id}/stock")
def update_medicine_stock(
    medicine_id: int,
    data: MedicineStockUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("pharmacy")
    )
):

    medicine = db.scalar(
        select(Medicine)
        .where(Medicine.id == medicine_id)
        .with_for_update()
    )

    if medicine is None or not medicine.active:
        raise HTTPException(
            status_code=404,
            detail="Medicine not found"
        )

    medicine.stock_quantity += data.quantity_to_add

    db.commit()
    db.refresh(medicine)

    return {
        "success": True,
        "message": "Medicine stock updated",
        "data": MedicineResponse.model_validate(medicine)
    }


# Doctor creates prescription
@router.post("/prescriptions", status_code=201)
def create_prescription(
    data: PrescriptionCreate,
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
            detail="Cannot prescribe for a closed visit"
        )

    medicine = db.get(Medicine, data.medicine_id)

    if medicine is None or not medicine.active:
        raise HTTPException(
            status_code=404,
            detail="Medicine not found"
        )

    prescription = Prescription(
        visit_id=visit.id,
        doctor_id=current_user.id,
        medicine_id=medicine.id,
        dosage=data.dosage,
        instructions=data.instructions,
        quantity=data.quantity,
        status="pending"
    )

    db.add(prescription)
    db.commit()
    db.refresh(prescription)

    return {
        "success": True,
        "message": "Prescription created successfully",
        "data": PrescriptionResponse.model_validate(
            prescription
        )
    }


# List prescriptions
@router.get("/prescriptions")
def list_prescriptions(
    status: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("doctor", "pharmacy")
    )
):

    query = select(Prescription)

    # Doctors only see prescriptions for assigned visits
    if current_user.department_role == "doctor":
        query = query.join(
            Visit,
            Visit.id == Prescription.visit_id
        ).where(
            Visit.doctor_id == current_user.id
        )

    if status is not None:

        if status not in ("pending", "dispensed"):
            raise HTTPException(
                status_code=400,
                detail="Invalid prescription status"
            )

        query = query.where(
            Prescription.status == status
        )

    prescriptions = db.scalars(
        query.order_by(Prescription.id.desc())
    ).all()

    return {
        "success": True,
        "message": "Prescriptions retrieved",
        "data": [
            PrescriptionResponse.model_validate(item)
            for item in prescriptions
        ]
    }


# Retrieve individual prescription
@router.get("/prescriptions/{prescription_id}")
def get_prescription(
    prescription_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("doctor", "pharmacy")
    )
):

    prescription = db.get(
        Prescription, prescription_id
    )

    if prescription is None:
        raise HTTPException(
            status_code=404,
            detail="Prescription not found"
        )

    if current_user.department_role == "doctor":

        visit = db.get(Visit, prescription.visit_id)

        if visit is None or visit.doctor_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Not your assigned visit"
            )

    return {
        "success": True,
        "message": "Prescription retrieved",
        "data": PrescriptionResponse.model_validate(
            prescription
        )
    }


# Dispense medicine and reduce stock
@router.post("/prescriptions/{prescription_id}/dispense")
def dispense_medicine(
    prescription_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("pharmacy")
    )
):

    prescription = db.scalar(
        select(Prescription)
        .where(Prescription.id == prescription_id)
        .with_for_update()
    )

    if prescription is None:
        raise HTTPException(
            status_code=404,
            detail="Prescription not found"
        )

    if prescription.status == "dispensed":
        raise HTTPException(
            status_code=400,
            detail="Prescription already dispensed"
        )

    visit = db.scalar(
        select(Visit)
        .where(Visit.id == prescription.visit_id)
        .with_for_update()
    )

    if visit is None or visit.status == "cancelled":
        raise HTTPException(
            status_code=400,
            detail="Prescription visit unavailable or cancelled"
        )

    medicine = db.scalar(
        select(Medicine)
        .where(Medicine.id == prescription.medicine_id)
        .with_for_update()
    )

    if medicine is None or not medicine.active:
        raise HTTPException(
            status_code=404,
            detail="Medicine unavailable"
        )

    if medicine.stock_quantity < prescription.quantity:
        raise HTTPException(
            status_code=400,
            detail="Insufficient medicine stock"
        )

    # Reduce inventory
    medicine.stock_quantity -= prescription.quantity

    # Mark prescription as dispensed
    prescription.status = "dispensed"

    # Create permanent dispensing record
    dispense = Dispense(
        prescription_id=prescription.id,
        dispensed_by=current_user.id,
        quantity=prescription.quantity
    )

    db.add(dispense)

    # All three operations succeed or fail together
    try:
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to dispense prescription"
        )

    db.refresh(dispense)
    db.refresh(medicine)
    background_tasks.add_task(
    create_and_send_notification,
    prescription.doctor_id,
    "prescription_dispensed",
    prescription.id
)
    return {
        "success": True,
        "message": "Medicine dispensed successfully",
        "data": {
            "dispense": DispenseResponse.model_validate(
                dispense
            ),
            "remaining_stock": medicine.stock_quantity,
            "prescription_status": prescription.status
        }
    }


# View dispensing history
@router.get("/dispenses")
def list_dispenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_department("pharmacy")
    )
):

    records = db.scalars(
        select(Dispense).order_by(Dispense.id.desc())
    ).all()

    return {
        "success": True,
        "message": "Dispensing records retrieved",
        "data": [
            DispenseResponse.model_validate(item)
            for item in records
        ]
    }
