from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from .auth import create_access_token, require_user
from .database import get_db
from .logicas import (
    authenticate_user,
    create_material,
    create_session,
    create_user,
    delete_material,
    delete_session,
    get_materials,
    get_sessions,
    update_material,
    update_session,
)
from .schemas import (
    MaterialCreate,
    MaterialOut,
    MaterialUpdate,
    SessionCreate,
    SessionOut,
    SessionUpdate,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserOut,
)

router = APIRouter(prefix="/api", tags=["curso"])
auth_router = APIRouter(prefix="/api/auth", tags=["auth"])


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


@router.get("/material", response_model=List[MaterialOut])
def list_materials(
    session_id: Optional[int] = None,
    material_id: Optional[int] = None,
    db: Session = Depends(get_db),
) -> List[MaterialOut]:
    return get_materials(db, material_id=material_id, session_id=session_id)


@router.post("/material", response_model=MaterialOut, status_code=status.HTTP_201_CREATED)
async def create_material_endpoint(
    session_id: int = Form(...),
    display_name: str = Form(...),
    extension: Optional[str] = Form(None),
    file_path: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    _: None = Depends(require_user),
    db: Session = Depends(get_db),
) -> MaterialOut:
    payload = MaterialCreate(
        session_id=session_id,
        display_name=display_name,
        extension=extension,
        file_path=file_path,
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
    extension: Optional[str] = Form(None),
    file_path: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    _: None = Depends(require_user),
    db: Session = Depends(get_db),
) -> MaterialOut:
    payload = MaterialUpdate(
        session_id=session_id,
        display_name=display_name,
        extension=extension,
        file_path=file_path,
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
    material_id: int,
    _: None = Depends(require_user),
    db: Session = Depends(get_db),
) -> None:
    deleted = delete_material(db, material_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material no encontrado")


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
