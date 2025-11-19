from typing import List, Optional

from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .auth import create_access_token, require_user
from .database import get_db
from .logicas import (
    authenticate_user,
    create_material,
    create_session,
    create_task,
    create_user,
    delete_material,
    delete_session,
    delete_task,
    get_materials,
    get_sessions,
    get_tasks,
    update_material,
    update_session,
    update_task,
)
from .models import MaterialModel, SessionModel
from .schemas import (
    MaterialCreate,
    MaterialOut,
    MaterialUpdate,
    SessionCreate,
    SessionOut,
    SessionUpdate,
    SessionMaterialsResponse,
    TaskCreate,
    TaskOut,
    TaskUpdate,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserOut,
)

router = APIRouter(prefix="/api", tags=["curso"])
auth_router = APIRouter(prefix="/api/auth", tags=["auth"])
BASE_DIR = Path(__file__).resolve().parent.parent


@router.get("/sesiones", response_model=List[SessionOut])
def list_sessions(
    db: Session = Depends(get_db),
) -> List[SessionOut]:
    return get_sessions(db)


@router.post(
    "/sesiones",
    response_model=SessionOut,
    status_code=status.HTTP_201_CREATED,
)
def create_session_endpoint(
    payload: SessionCreate,
    _: None = Depends(require_user),
    db: Session = Depends(get_db),
) -> SessionOut:
    return create_session(db, payload)


@router.put("/sesiones", response_model=SessionOut)
def update_session_endpoint(
    session_id: int,
    payload: SessionUpdate,
    _: None = Depends(require_user),
    db: Session = Depends(get_db),
) -> SessionOut:
    session = update_session(db, session_id, payload)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sesion no encontrada")
    return session


@router.delete("/sesiones", status_code=status.HTTP_204_NO_CONTENT)
def delete_session_endpoint(
    session_id: int,
    _: None = Depends(require_user),
    db: Session = Depends(get_db),
) -> None:
    deleted = delete_session(db, session_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sesion no encontrada")


@router.get("/material", response_model=SessionMaterialsResponse)
def list_materials(
    session_id: int,
    material_id: Optional[int] = None,
    db: Session = Depends(get_db),
) -> SessionMaterialsResponse:
    session = db.get(SessionModel, session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sesion no encontrada")
    materials = get_materials(
        db,
        session_id=session_id,
        material_id=material_id,
    )
    return {"session": session, "materiales": materials}


@router.post("/material", response_model=MaterialOut, status_code=status.HTTP_201_CREATED)
async def create_material_endpoint(
    session_id: int = Form(...),
    display_name: str = Form(...),
    file: UploadFile = File(...),
    _: None = Depends(require_user),
    db: Session = Depends(get_db),
) -> MaterialOut:
    payload = MaterialCreate(
        session_id=session_id,
        display_name=display_name,
    )
    try:
        material = create_material(db, payload, upload=file)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return material


@router.put("/material", response_model=MaterialOut)
async def update_material_endpoint(
    material_id: int = Form(...),
    session_id: Optional[int] = Form(None),
    display_name: Optional[str] = Form(None),
    file: UploadFile = File(...),
    _: None = Depends(require_user),
    db: Session = Depends(get_db),
) -> MaterialOut:
    payload = MaterialUpdate(
        session_id=session_id,
        display_name=display_name,
    )
    try:
        material = update_material(db, material_id, payload, upload=file)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if material is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material no encontrado")
    return material


@router.delete("/material", status_code=status.HTTP_204_NO_CONTENT)
async def delete_material_endpoint(
    session_id: int,
    material_id: int,
    _: None = Depends(require_user),
    db: Session = Depends(get_db),
) -> None:
    deleted = delete_material(db, session_id, material_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material no encontrado")


@router.get("/material/{material_id}/archivo")
async def get_material_file(
    material_id: int,
    db: Session = Depends(get_db),
):
    material = db.get(MaterialModel, material_id)
    if material is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material no encontrado")
    file_path = (BASE_DIR / material.file_path).resolve()
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Archivo no disponible")
    filename = material.display_name
    if material.extension:
        filename = f"{filename}.{material.extension}"
    response = FileResponse(
        path=file_path,
        media_type=material.content_type or "application/octet-stream",
    )
    response.headers["Content-Disposition"] = f'inline; filename="{filename}"'
    return response


@auth_router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserCreate, db: Session = Depends(get_db)) -> UserOut:
    try:
        return create_user(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@auth_router.post("/token", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:
    user = authenticate_user(db, payload.username, payload.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales invalidas")
    token = create_access_token(user.username)
    return TokenResponse(access_token=token)


@router.get("/tareas", response_model=List[TaskOut])
def list_tasks(
    db: Session = Depends(get_db),
) -> List[TaskOut]:
    return get_tasks(db)


@router.post("/tareas", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task_endpoint(
    payload: TaskCreate,
    _: None = Depends(require_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    try:
        return create_task(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.put("/tareas", response_model=TaskOut)
def update_task_endpoint(
    task_id: int,
    payload: TaskUpdate,
    _: None = Depends(require_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    try:
        task = update_task(db, task_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no encontrada")
    return task


@router.delete("/tareas", status_code=status.HTTP_204_NO_CONTENT)
def delete_task_endpoint(
    task_id: int,
    _: None = Depends(require_user),
    db: Session = Depends(get_db),
) -> None:
    deleted = delete_task(db, task_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no encontrada")
