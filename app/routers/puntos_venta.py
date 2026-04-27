from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, cast, Date
from typing import List, Optional
from datetime import date
from pydantic import BaseModel
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import PuntoVenta, Factura, Caja, EstadoFacturaEnum

router = APIRouter(prefix="/api/puntos-venta", tags=["Puntos de venta"])


# ── Schemas ────────────────────────────────────────────────────────────────────

class PuntoVentaCreate(BaseModel):
    nombre: str
    descripcion: Optional[str] = None

class PuntoVentaOut(BaseModel):
    id: int
    nombre: str
    descripcion: Optional[str]
    activo: bool
    model_config = {"from_attributes": True}

class PuntoVentaResumen(BaseModel):
    id: int
    nombre: str
    activo: bool
    caja_abierta: bool
    ventas_hoy: float
    tickets_hoy: int
    total_efectivo: float
    total_debito: float
    total_credito: float
    total_transferencia: float


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.get("", response_model=List[PuntoVentaOut])
def listar_puntos_venta(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(PuntoVenta).filter(PuntoVenta.activo == True).order_by(PuntoVenta.nombre).all()

@router.post("", response_model=PuntoVentaOut, status_code=201)
def crear_punto_venta(data: PuntoVentaCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    if user.rol != "admin":
        raise HTTPException(status_code=403, detail="Solo el admin puede crear puntos de venta")
    if db.query(PuntoVenta).filter(PuntoVenta.nombre == data.nombre).first():
        raise HTTPException(status_code=400, detail="Ya existe un punto de venta con ese nombre")
    pv = PuntoVenta(nombre=data.nombre, descripcion=data.descripcion)
    db.add(pv)
    db.commit()
    db.refresh(pv)
    return pv

@router.get("/resumen", response_model=List[PuntoVentaResumen])
def resumen_puntos_venta(db: Session = Depends(get_db), user=Depends(get_current_user)):
    if user.rol != "admin":
        raise HTTPException(status_code=403, detail="Solo el admin puede ver el resumen global")

    pvs = db.query(PuntoVenta).filter(PuntoVenta.activo == True).order_by(PuntoVenta.nombre).all()
    hoy = date.today()
    resultado = []

    for pv in pvs:
        caja = db.query(Caja).filter(
            Caja.punto_venta_id == pv.id,
            Caja.abierta == True
        ).first()

        facturas_hoy = db.query(Factura).filter(
            Factura.punto_venta_id == pv.id,
            cast(Factura.fecha, Date) == hoy,
            Factura.estado != EstadoFacturaEnum.anulada
        ).all()

        resultado.append(PuntoVentaResumen(
            id=pv.id,
            nombre=pv.nombre,
            activo=pv.activo,
            caja_abierta=caja is not None,
            ventas_hoy=sum(f.total for f in facturas_hoy),
            tickets_hoy=len(facturas_hoy),
            total_efectivo=caja.total_efectivo if caja else 0,
            total_debito=caja.total_debito if caja else 0,
            total_credito=caja.total_credito if caja else 0,
            total_transferencia=caja.total_transferencia if caja else 0,
        ))

    return resultado
