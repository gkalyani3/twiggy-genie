import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# Local lo SQLite; deploy lo DATABASE_URL (Postgres) vadutundi
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///twiggy.db")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass
