from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, Text
from sqlalchemy.orm import relationship
from database import Base

# Table des utilisateurs
class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String, unique=True, nullable=False)
    password = Column(String, nullable=False)  # Mot de passe haché
    revisions = relationship("Revision", back_populates="user")  # Relation avec la table Revision
    google_token = Column(Text, nullable=True)  # Token OAuth pour l'utilisateur
    google_refresh_token = Column(Text, nullable=True) 
    is_premium = Column(Boolean, default=False)
    stripe_subscription_id = Column(String, nullable=True)  # ID de l'abonnement Stripe
    isMailChecked = Column(Boolean, default=True)  # Email vérifié (true par défaut pour les tests)
    nbCurves = Column(Integer, default=0)  # Compteur de révisions

# Table des révisions
class Revision(Base):
    __tablename__ = 'revisions'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    name = Column(String, nullable=False)
    time_points = Column(Text, nullable=False)  # Stocke les points de temps en JSON ou CSV
    future_time_points = Column(Text, nullable=False) 
    K = Column(Float, nullable=False)
    C1 = Column(Float, nullable=False)
    C2 = Column(Float, nullable=False)
    step = Column(Integer, nullable=False)
    notifications_enabled = Column(Boolean, default=False)  # Notifications activées ou non
    timer = Column(Float, default=0)
    synchroGoogleCalendar = Column(Boolean, default=False)
    user = relationship("User", back_populates="revisions")
    vue = Column(String, nullable=False, default="linear")
    mail_sended = Column(Boolean, default=False)
    nbRevision = Column(Integer, default=0)  # Nombre de révisions pour cette courbe
