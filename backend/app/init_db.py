
from app.database import Base, engine
from app.models.user import User
from app.models.patient import Patient
from app.models.visit import Visit


def init_db():
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")


if __name__ == "__main__":
    init_db()
