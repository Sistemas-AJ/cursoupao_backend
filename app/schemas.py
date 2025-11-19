from datetime import date, time, datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class SessionBase(BaseModel):
    fecha: date = Field(..., description="Fecha de la sesion")
    hora_inicio: Optional[time] = Field(None, description="Hora de inicio")
    hora_fin: Optional[time] = Field(None, description="Hora de fin")
    horario: Optional[str] = Field(None, description="Descripcion del horario (texto libre)")
    link: Optional[str] = Field(None, description="Enlace de apoyo")
    lugar: Optional[str] = Field(None, description="Lugar o aula")
    tema: str = Field(..., min_length=1)
    docente: Optional[str] = None


class SessionCreate(SessionBase):
    pass


class SessionUpdate(BaseModel):
    fecha: Optional[date] = None
    hora_inicio: Optional[time] = None
    hora_fin: Optional[time] = None
    horario: Optional[str] = None
    link: Optional[str] = None
    lugar: Optional[str] = None
    tema: Optional[str] = None
    docente: Optional[str] = None


class MaterialBase(BaseModel):
    session_id: int
    display_name: str


class MaterialCreate(MaterialBase):
    pass


class MaterialUpdate(BaseModel):
    session_id: Optional[int] = None
    display_name: Optional[str] = None


class MaterialOut(MaterialBase):
    id: int
    created_at: datetime
    extension: Optional[str] = None
    content_type: Optional[str] = None
    file_size: Optional[int] = None

    class Config:
        from_attributes = True


class SessionOut(SessionBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SessionMaterialsResponse(BaseModel):
    session: SessionOut
    materiales: List[MaterialOut]


class TaskBase(BaseModel):
    session_id: int
    titulo: str = Field(..., min_length=3, max_length=200)
    detalle: Optional[str] = Field(None, max_length=500)
    fecha_limite: date
    hora_limite: Optional[time] = None


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    session_id: Optional[int] = None
    titulo: Optional[str] = Field(None, min_length=3, max_length=200)
    detalle: Optional[str] = Field(None, max_length=500)
    fecha_limite: Optional[date] = None
    hora_limite: Optional[time] = None


class TaskOut(TaskBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=120)
    full_name: Optional[str] = Field(None, max_length=120)


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=120)


class UserLogin(BaseModel):
    username: str
    password: str


class UserOut(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class TokenPayload(BaseModel):
    sub: str
    exp: int


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
