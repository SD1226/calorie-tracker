from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.config import CONFIG

DATABASE_URL = f"postgresql://{CONFIG.POSTGRES_USER}:{CONFIG.POSTGRES_PASSWORD}@db:5432/{CONFIG.POSTGRES_DB}"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Dependency to get a DB session in our routes
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()