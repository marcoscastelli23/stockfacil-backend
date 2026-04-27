from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.core.security import verify_password, create_access_token, hash_password
from app.models.models import Usuario

router = APIRouter(prefix="/api/auth", tags=["Autenticacion"])


class LoginRequest(BaseModel):
    email: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario_id: int
    usuario_nombre: str
    rol: str
    punto_venta_id: Optional[int] = None
    punto_venta_nombre: Optional[str] = None


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(Usuario).filter(Usuario.email == data.email).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales incorrectas")
    if not user.activo:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Usuario inactivo")
    token = create_access_token({"sub": str(user.id)})
    return TokenResponse(
        access_token=token,
        usuario_id=user.id,
        usuario_nombre=user.nombre,
        rol=user.rol,
        punto_venta_id=user.punto_venta_id,
        punto_venta_nombre=user.punto_venta.nombre if user.punto_venta else None,
    )

@router.post("/registro", response_model=TokenResponse, status_code=201)
def registro(data: LoginRequest, nombre: str = "Admin", db: Session = Depends(get_db)):
    if db.query(Usuario).filter(Usuario.email == data.email).first():
        raise HTTPException(status_code=400, detail="El email ya esta registrado")
    user = Usuario(nombre=nombre, email=data.email, password_hash=hash_password(data.password), rol="admin")
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token({"sub": str(user.id)})
    return TokenResponse(access_token=token, usuario_id=user.id, usuario_nombre=user.nombre, rol=user.rol)
