from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Producto, MovimientoStock, TipoMovimientoEnum
from app.schemas.schemas import MovimientoCreate, MovimientoOut

router = APIRouter(prefix="/api/stock", tags=["Stock"])

@router.get("/movimientos", response_model=List[MovimientoOut])
def listar_movimientos(
    producto_id: Optional[int] = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
    _=Depends(get_current_user)
):
    query = db.query(MovimientoStock)
    if producto_id:
        query = query.filter(MovimientoStock.producto_id == producto_id)
    return query.order_by(MovimientoStock.fecha.desc()).limit(limit).all()

@router.post("/movimientos", response_model=MovimientoOut, status_code=201)
def registrar_movimiento(data: MovimientoCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    producto = db.query(Producto).filter(Producto.id == data.producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    stock_anterior = producto.stock_actual

    if data.tipo == TipoMovimientoEnum.ingreso:
        nuevo_stock = stock_anterior + abs(data.cantidad)
    elif data.tipo == TipoMovimientoEnum.egreso:
        nuevo_stock = stock_anterior - abs(data.cantidad)
        if nuevo_stock < 0:
            raise HTTPException(status_code=400, detail="Stock insuficiente")
    else:  # ajuste
        nuevo_stock = data.cantidad  # en ajuste, cantidad = valor absoluto nuevo
        if nuevo_stock < 0:
            raise HTTPException(status_code=400, detail="El stock no puede ser negativo")

    producto.stock_actual = nuevo_stock

    mov = MovimientoStock(
        producto_id=data.producto_id,
        tipo=data.tipo,
        cantidad=data.cantidad,
        stock_anterior=stock_anterior,
        stock_posterior=nuevo_stock,
        motivo=data.motivo,
        usuario_id=user.id
    )
    db.add(mov)
    db.commit()
    db.refresh(mov)
    return mov
