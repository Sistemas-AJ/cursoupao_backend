from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import UploadFile
from sqlalchemy.orm import Session

from .auth import hash_password, verify_password
from .models import MaterialModel, SessionModel, TaskModel, UserModel
from .schemas import (
    MaterialCreate,
    MaterialUpdate,
    SessionCreate,
    SessionUpdate,
    TaskCreate,
    TaskUpdate,
    UserCreate,
)

BASE_DIR = Path(__file__).resolve().parent.parent
MATERIALS_DIR = BASE_DIR / "materiales"
MATERIALS_DIR.mkdir(parents=True, exist_ok=True)


def _slugify(value: str) -> str:
    cleaned = "".join(ch if ch.isalnum() else "_" for ch in value.lower())
    return "_".join(filter(None, cleaned.split("_"))) or "archivo"


def create_session(db: Session, payload: SessionCreate) -> SessionModel:
    session = SessionModel(**payload.model_dump())
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_sessions(db: Session) -> List[SessionModel]:
    return (
        db.query(SessionModel)
        .order_by(SessionModel.fecha.desc(), SessionModel.hora_inicio.asc())
        .all()
    )


def update_session(db: Session, session_id: int, payload: SessionUpdate) -> Optional[SessionModel]:
    session = db.get(SessionModel, session_id)
    if session is None:
        return None
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(session, field, value)
    session.updated_at = datetime.utcnow()
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def delete_session(db: Session, session_id: int) -> bool:
    session = db.get(SessionModel, session_id)
    if session is None:
        return False
    db.delete(session)
    db.commit()
    return True


def _remove_file(relative_path: Optional[str]) -> None:
    if not relative_path:
        return
    file_path = BASE_DIR / relative_path
    if file_path.exists():
        file_path.unlink()


def _store_file(
    display_name: str, session_id: int, upload: UploadFile, extension_hint: Optional[str]
) -> tuple[str, int]:
    slug = _slugify(display_name)
    ext = extension_hint or Path(upload.filename).suffix.lstrip(".") or "dat"
    filename = f"material_{slug}_session_{session_id}.{ext}"
    destination = MATERIALS_DIR / filename
    upload.file.seek(0)
    with destination.open("wb") as buffer:
        shutil.copyfileobj(upload.file, buffer)
    size = destination.stat().st_size
    return str(destination.relative_to(BASE_DIR)), size


def create_material(
    db: Session,
    payload: MaterialCreate,
    upload: Optional[UploadFile] = None,
) -> MaterialModel:
    session = db.get(SessionModel, payload.session_id)
    if session is None:
        raise ValueError("La sesion indicada no existe")
    if upload is None:
        raise ValueError("Se requiere archivo adjunto")
    extension = Path(upload.filename).suffix.lstrip(".") or "dat"
    file_path, file_size = _store_file(payload.display_name, session.id, upload, extension)
    material = MaterialModel(
        session_id=session.id,
        display_name=payload.display_name,
        extension=extension,
        content_type=upload.content_type,
        file_size=file_size,
        file_path=file_path,
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return material


def get_materials(
    db: Session,
    session_id: int,
    material_id: Optional[int] = None,
) -> List[MaterialModel]:
    query = db.query(MaterialModel).filter(MaterialModel.session_id == session_id)
    if material_id is not None:
        query = query.filter(MaterialModel.id == material_id)
    return query.order_by(MaterialModel.created_at.desc()).all()


def update_material(
    db: Session,
    material_id: int,
    payload: MaterialUpdate,
    upload: Optional[UploadFile] = None,
) -> Optional[MaterialModel]:
    material = db.get(MaterialModel, material_id)
    if material is None:
        return None
    data = payload.model_dump(exclude_unset=True)
    if "session_id" in data and data["session_id"] is not None:
        session = db.get(SessionModel, data["session_id"])
        if session is None:
            raise ValueError("La sesion indicada no existe")
        material.session_id = session.id
    if upload is not None:
        _remove_file(material.file_path)
        extension = Path(upload.filename).suffix.lstrip(".") or material.extension or "dat"
        file_path, file_size = _store_file(
            data.get("display_name") or material.display_name,
            material.session_id,
            upload,
            extension,
        )
        material.file_path = file_path
        material.extension = extension
        material.content_type = upload.content_type
        material.file_size = file_size
    if "display_name" in data and data["display_name"] is not None:
        material.display_name = data["display_name"]
    db.add(material)
    db.commit()
    db.refresh(material)
    return material


def delete_material(db: Session, session_id: int, material_id: int) -> bool:
    material = db.query(MaterialModel).filter(
        MaterialModel.id == material_id, MaterialModel.session_id == session_id
    ).first()
    if material is None:
        return False
    _remove_file(material.file_path)
    db.delete(material)
    db.commit()
    return True


def create_task(db: Session, payload: TaskCreate) -> TaskModel:
    session = db.get(SessionModel, payload.session_id)
    if session is None:
        raise ValueError("La sesion indicada no existe")
    task = TaskModel(**payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_tasks(
    db: Session,
    session_id: Optional[int] = None,
    task_id: Optional[int] = None,
) -> List[TaskModel]:
    query = db.query(TaskModel)
    if session_id is not None:
        query = query.filter(TaskModel.session_id == session_id)
    if task_id is not None:
        query = query.filter(TaskModel.id == task_id)
    return query.order_by(TaskModel.fecha_limite.asc(), TaskModel.hora_limite.asc()).all()


def update_task(db: Session, task_id: int, payload: TaskUpdate) -> Optional[TaskModel]:
    task = db.get(TaskModel, task_id)
    if task is None:
        return None
    data = payload.model_dump(exclude_unset=True)
    if "session_id" in data and data["session_id"] is not None:
        session = db.get(SessionModel, data["session_id"])
        if session is None:
            raise ValueError("La sesion indicada no existe")
        task.session_id = session.id
    for field, value in data.items():
        if field == "session_id":
            continue
        setattr(task, field, value)
    task.updated_at = datetime.utcnow()
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, task_id: int) -> bool:
    task = db.get(TaskModel, task_id)
    if task is None:
        return False
    db.delete(task)
    db.commit()
    return True


def get_user_by_username(db: Session, username: str) -> Optional[UserModel]:
    return db.query(UserModel).filter(UserModel.username == username).first()


def create_user(db: Session, payload: UserCreate) -> UserModel:
    existing = get_user_by_username(db, payload.username)
    if existing is not None:
        msg = "El usuario ya existe"
        raise ValueError(msg)
    user = UserModel(
        username=payload.username,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, username: str, password: str) -> Optional[UserModel]:
    user = get_user_by_username(db, username)
    if user is None or not user.is_active:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user
