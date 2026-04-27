from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Cliente
from app.schemas.schemas import ClienteCreate, ClienteUpdate, ClienteOut

router = APIRouter(prefix="/api/clientes", tags=["Clientes"])

@router.get("", response_model=List[ClienteOut])
def listar_clientes(
    q: Optional[str] = Query(None),
    solo_activos: bool = True,
    db: Session = Depends(get_db),
    _=Depends(get_current_user)
):
    query = db.query(Cliente)
    if solo_activos:
        query = query.filter(Cliente.activo == True)
    if q:
        query = query.filter(Cliente.nombre.ilike(f"%{q}%") | Cliente.cuit_dni.ilike(f"%{q}%"))
    return query.order_by(Cliente.nombre).all()

@router.get("/{cliente_id}", response_model=ClienteOut)
def obtener_cliente(cliente_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    c = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return c

@router.post("", response_model=ClienteOut, status_code=201)
def crear_cliente(data: ClienteCreate, db: Session = Depends(get_db), _=Depends(get_current_user)):
    c = Cliente(**data.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return c

@router.patch("/{cliente_id}", response_model=ClienteOut)
def actualizar_cliente(cliente_id: int, data: ClienteUpdate, db: Session = Depends(get_db), _=Depends(get_current_user)):
    c = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(c, field, value)
    db.commit()
    db.refresh(c)
    return c
