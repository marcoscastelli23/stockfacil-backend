from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, cast, Date
from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Caja, Factura, Producto, EstadoFacturaEnum, PuntoVenta
from app.schemas.schemas import AperturaCajaCreate, CierreCajaUpdate, CajaOut, DashboardOut, FacturaListOut, ProductoOut

router = APIRouter(tags=["Caja y Dashboard"])


# ── Caja ───────────────────────────────────────────────────────────────────────

@router.get("/api/caja/actual", response_model=CajaOut)
def caja_actual(db: Session = Depends(get_db), user=Depends(get_current_user)):
    pv_id = user.punto_venta_id if user.rol != "admin" else None
    query = db.query(Caja).filter(Caja.abierta == True)
    if pv_id:
        query = query.filter(Caja.punto_venta_id == pv_id)
    caja = query.first()
    if not caja:
        raise HTTPException(status_code=404, detail="No hay caja abierta")
    return caja

@router.post("/api/caja/abrir", response_model=CajaOut, status_code=201)
def abrir_caja(data: AperturaCajaCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    pv_id = user.punto_venta_id
    if not pv_id and user.rol != "admin":
        raise HTTPException(status_code=400, detail="El usuario no tiene punto de venta asignado")
    if user.rol == "admin" and data.punto_venta_id:
        pv_id = data.punto_venta_id

    if db.query(Caja).filter(Caja.punto_venta_id == pv_id, Caja.abierta == True).first():
        raise HTTPException(status_code=400, detail="Ya hay una caja abierta para este punto de venta")

    caja = Caja(
        punto_venta_id=pv_id,
        monto_apertura=data.monto_apertura,
        notas=data.notas,
        usuario_id=user.id
    )
    db.add(caja)
    db.commit()
    db.refresh(caja)
    return caja

@router.patch("/api/caja/cerrar", response_model=CajaOut)
def cerrar_caja(data: CierreCajaUpdate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    pv_id = user.punto_venta_id if user.rol != "admin" else None
    query = db.query(Caja).filter(Caja.abierta == True)
    if pv_id:
        query = query.filter(Caja.punto_venta_id == pv_id)
    caja = query.first()
    if not caja:
        raise HTTPException(status_code=404, detail="No hay caja abierta")
    caja.monto_cierre = data.monto_cierre
    caja.fecha_cierre = datetime.utcnow()
    caja.abierta = False
    caja.notas = data.notas
    db.commit()
    db.refresh(caja)
    return caja


# ── Dashboard ──────────────────────────────────────────────────────────────────

@router.get("/api/dashboard", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db), user=Depends(get_current_user)):
    from datetime import timezone, timedelta
    hoy = datetime.now(timezone(timedelta(hours=-3))).date()
    pv_id = user.punto_venta_id if user.rol != "admin" else None

    from datetime import timezone, timedelta
    tz_ar = timezone(timedelta(hours=-3))
    ahora_ar = datetime.now(tz_ar)
    inicio_dia = ahora_ar.replace(hour=0, minute=0, second=0, microsecond=0)
    fin_dia = ahora_ar.replace(hour=23, minute=59, second=59, microsecond=999999)

    query_facturas = db.query(Factura).filter(
    Factura.fecha >= inicio_dia,
    Factura.fecha <= fin_dia,
    Factura.estado != EstadoFacturaEnum.anulada
    )
    if pv_id:
        query_facturas = query_facturas.filter(Factura.punto_venta_id == pv_id)

    facturas_hoy = query_facturas.all()
    ventas_hoy = sum(f.total for f in facturas_hoy)
    tickets_hoy = len(facturas_hoy)

    productos_activos = db.query(func.count(Producto.id)).filter(Producto.activo == True).scalar()
    productos_stock_bajo = db.query(func.count(Producto.id)).filter(
        Producto.activo == True,
        Producto.stock_actual <= Producto.stock_minimo
    ).scalar()

    query_caja = db.query(Caja).filter(Caja.abierta == True)
    if pv_id:
        query_caja = query_caja.filter(Caja.punto_venta_id == pv_id)
    caja = query_caja.first()
    caja_actual = (caja.monto_apertura + caja.total_efectivo) if caja else 0

    query_ultimas = db.query(Factura)
    if pv_id:
        query_ultimas = query_ultimas.filter(Factura.punto_venta_id == pv_id)
    ultimas_ventas = query_ultimas.order_by(Factura.fecha.desc()).limit(5).all()

    stock_critico = db.query(Producto).filter(
        Producto.activo == True,
        Producto.stock_actual <= Producto.stock_minimo
    ).order_by(Producto.stock_actual.asc()).limit(8).all()

    return DashboardOut(
        ventas_hoy=ventas_hoy,
        tickets_hoy=tickets_hoy,
        productos_activos=productos_activos or 0,
        productos_stock_bajo=productos_stock_bajo or 0,
        caja_actual=caja_actual,
        ultimas_ventas=ultimas_ventas,
        stock_critico=stock_critico
    )
