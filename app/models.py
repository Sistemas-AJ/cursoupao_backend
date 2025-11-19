from datetime import datetime

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Time
from sqlalchemy.orm import relationship

from .database import Base


class SessionModel(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(Date, nullable=False)
    hora_inicio = Column(Time, nullable=True)
    hora_fin = Column(Time, nullable=True)
    horario = Column(String(120), nullable=True)
    link = Column(String(255), nullable=True)
    lugar = Column(String(120), nullable=True)
    tema = Column(String(200), nullable=False)
    docente = Column(String(120), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    materials = relationship(
        "MaterialModel",
        back_populates="session",
        cascade="all, delete-orphan",
    )
    tasks = relationship(
        "TaskModel",
        back_populates="session",
        cascade="all, delete-orphan",
    )


class MaterialModel(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    display_name = Column(String(200), nullable=False)
    extension = Column(String(20), nullable=True)
    content_type = Column(String(120), nullable=True)
    file_size = Column(Integer, nullable=True)
    file_path = Column(String(300), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    session = relationship("SessionModel", back_populates="materials")


class TaskModel(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    titulo = Column(String(200), nullable=False)
    detalle = Column(String(500), nullable=True)
    fecha_limite = Column(Date, nullable=False)
    hora_limite = Column(Time, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    session = relationship("SessionModel", back_populates="tasks")


class UserModel(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    full_name = Column(String(120), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
