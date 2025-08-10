# database.py
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import Session as SQLAlchemySession
from typing import Generator
import os

# Utilisation de la variable d'environnement ou valeur par défaut
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///memory_app.db")

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}  # si tu utilises SQLite
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db()-> Generator[SQLAlchemySession, None, None]:
    """
    Renvoie une session SQLAlchemy pour interagir avec la base de données.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """
    Crée toutes les tables (si elles n'existent pas) en important les modèles.
    """
    # Import de tous les modèles pour que la métadonnée les connaisse:
    from models import User, Revision  
    Base.metadata.create_all(bind=engine)