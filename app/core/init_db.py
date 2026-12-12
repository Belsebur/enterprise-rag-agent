
from app.models.document import Base
from app.core.database import engine

def initialize_database():
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")

if __name__ == "__main__":
    initialize_database()
