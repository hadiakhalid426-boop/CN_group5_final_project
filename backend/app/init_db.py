from app.database import Base, engine

from app.models.user import User
from app.models.patient import Patient
from app.models.visit import Visit
from app.models.clinical_note import ClinicalNote
from app.models.lab_request import LabRequest
from app.models.medicine import Medicine
from app.models.prescription import Prescription
from app.models.dispense import Dispense
from app.models.notification import Notification
from app.models.audit_log import AuditLog

def init_db():

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully.")


if __name__ == "__main__":
    init_db()