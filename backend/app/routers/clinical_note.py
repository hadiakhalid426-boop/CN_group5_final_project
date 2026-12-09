
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.visit import Visit
from app.models.clinical_note import ClinicalNote
from app.schemas.clinical_note import (
    ClinicalNoteCreate,
    ClinicalNoteUpdate,
    ClinicalNoteResponse
)
from app.dependencies import require_department


router = APIRouter(
    prefix="/api/v1",
    tags=["Clinical Notes"]
)


@router.post(
    "/visits/{visit_id}/notes",
    response_model=ClinicalNoteResponse,
    status_code=201
)
def create_clinical_note(
    visit_id: int,
    data: ClinicalNoteCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_department("doctor"))
):
    visit = db.query(Visit).filter(
        Visit.id == visit_id
    ).first()

    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    if visit.doctor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only write notes for your assigned visits"
        )

    note = ClinicalNote(
        visit_id=visit_id,
        doctor_id=current_user.id,
        note_text=data.note_text
    )

    db.add(note)
    db.commit()
    db.refresh(note)

    return note


@router.get(
    "/visits/{visit_id}/notes",
    response_model=list[ClinicalNoteResponse]
)
def get_clinical_notes(
    visit_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_department("doctor"))
):
    visit = db.query(Visit).filter(
        Visit.id == visit_id
    ).first()

    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    if visit.doctor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot view notes for another doctor's visit"
        )

    return db.query(ClinicalNote).filter(
        ClinicalNote.visit_id == visit_id
    ).order_by(ClinicalNote.id.desc()).all()


@router.put(
    "/clinical-notes/{note_id}",
    response_model=ClinicalNoteResponse
)
def update_clinical_note(
    note_id: int,
    data: ClinicalNoteUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_department("doctor"))
):
    note = db.query(ClinicalNote).filter(
        ClinicalNote.id == note_id
    ).first()

    if not note:
        raise HTTPException(status_code=404, detail="Clinical note not found")

    if note.doctor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only update your own clinical notes"
        )

    note.note_text = data.note_text

    db.commit()
    db.refresh(note)

    return note
