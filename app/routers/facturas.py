from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, cast, Date
from typing import List, Optional
from datetime import date
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    Factura, FacturaItem, Producto, Cliente, Caja, PuntoVenta,
    MovimientoStock, TipoMovimientoEnum, EstadoFacturaEnum, MedioPagoEnum
)
from app.schemas.schemas import FacturaCreate, FacturaOut, FacturaListOut

router = APIRouter(prefix="/api/facturas", tags=["Facturas"])


def _generar_numero(db: Session) -> str:
    total = db.query(func.count(Factura.id)).scalar() or 0
    return f"{total + 1:06d}"


@router.get("", response_model=List[FacturaListOut])
def listar_facturas(
    fecha_desde: Optional[date] = None,
    fecha_hasta: Optional[date] = None,
    estado: Optional[EstadoFacturaEnum] = None,
    cliente_id: Optional[int] = None,
    punto_venta_id: Optional[int] = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    query = db.query(Factura).options(joinedload(Factura.cliente), joinedload(Factura.punto_venta))

    # Operador solo ve su PV
    if user.rol != "admin" and user.punto_venta_id:
        query = query.filter(Factura.punto_venta_id == user.punto_venta_id)
    elif punto_venta_id:
        query = query.filter(Factura.punto_venta_id == punto_venta_id)

    if fecha_desde:
        query = query.filter(cast(Factura.fecha, Date) >= fecha_desde)
    if fecha_hasta:
        query = query.filter(cast(Factura.fecha, Date) <= fecha_hasta)
    if estado:
        query = query.filter(Factura.estado == estado)
    if cliente_id:
        query = query.filter(Factura.cliente_id == cliente_id)

    return query.order_by(Factura.fecha.desc()).limit(limit).all()


@router.get("/{factura_id}", response_model=FacturaOut)
def obtener_factura(factura_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    f = db.query(Factura).options(
        joinedload(Factura.items).joinedload(FacturaItem.producto),
        joinedload(Factura.cliente),
        joinedload(Factura.punto_venta)
    ).filter(Factura.id == factura_id).first()
    if not f:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    # Operador solo ve su PV
    if user.rol != "admin" and user.punto_venta_id and f.punto_venta_id != user.punto_venta_id:
        raise HTTPException(status_code=403, detail="No tenés acceso a esta factura")
    return f


@router.post("", response_model=FacturaOut, status_code=201)
def crear_factura(data: FacturaCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    if not data.items:
        raise HTTPException(status_code=400, detail="La factura debe tener al menos un item")

    # Punto de venta: usa el del usuario o el enviado (solo admin puede forzar otro)
    pv_id = user.punto_venta_id
    if user.rol == "admin" and data.punto_venta_id:
        pv_id = data.punto_venta_id

    # Validar stock
    for item in data.items:
        p = db.query(Producto).filter(Producto.id == item.producto_id, Producto.activo == True).first()
        if not p:
            raise HTTPException(status_code=404, detail=f"Producto {item.producto_id} no encontrado")
        if p.stock_actual < item.cantidad:
            raise HTTPException(status_code=400, detail=f"Stock insuficiente para '{p.nombre}' (disponible: {p.stock_actual})")

    subtotal = sum(i.cantidad * i.precio_unitario for i in data.items)
    total = subtotal - data.descuento
    vuelto = None
    if data.medio_pago == MedioPagoEnum.efectivo and data.monto_recibido is not None:
        vuelto = data.monto_recibido - total

    factura = Factura(
        numero=_generar_numero(db),
        cliente_id=data.cliente_id,
        punto_venta_id=pv_id,
        subtotal=subtotal,
        descuento=data.descuento,
        total=total,
        estado=data.estado,
        medio_pago=data.medio_pago,
        monto_recibido=data.monto_recibido,
        vuelto=vuelto,
        tarjeta_red=data.tarjeta_red,
        tarjeta_ultimos4=data.tarjeta_ultimos4,
        tarjeta_titular=data.tarjeta_titular,
        tarjeta_cuotas=data.tarjeta_cuotas,
        transf_billetera=data.transf_billetera,
        transf_titular=data.transf_titular,
        notas=data.notas,
        usuario_id=user.id
    )
    db.add(factura)
    db.flush()

    for item_data in data.items:
        p = db.query(Producto).filter(Producto.id == item_data.producto_id).first()
        stock_ant = p.stock_actual
        p.stock_actual -= item_data.cantidad

        item = FacturaItem(
            factura_id=factura.id,
            producto_id=item_data.producto_id,
            cantidad=item_data.cantidad,
            precio_unitario=item_data.precio_unitario,
            subtotal=item_data.cantidad * item_data.precio_unitario
        )
        db.add(item)

        mov = MovimientoStock(
            producto_id=p.id,
            tipo=TipoMovimientoEnum.egreso,
            cantidad=-item_data.cantidad,
            stock_anterior=stock_ant,
            stock_posterior=p.stock_actual,
            motivo=f"Venta #{factura.numero} ({factura.punto_venta.nombre if pv_id else 'sin PV'})",
            factura_id=factura.id,
            usuario_id=user.id
        )
        db.add(mov)

    # Actualizar caja del PV
    caja = db.query(Caja).filter(Caja.punto_venta_id == pv_id, Caja.abierta == True).first()
    if caja:
        if data.medio_pago == MedioPagoEnum.efectivo:
            caja.total_efectivo += total
        elif data.medio_pago == MedioPagoEnum.debito:
            caja.total_debito += total
        elif data.medio_pago == MedioPagoEnum.credito:
            caja.total_credito += total
        elif data.medio_pago == MedioPagoEnum.transferencia:
            caja.total_transferencia += total

    # Cuenta corriente
    if data.estado == EstadoFacturaEnum.cuenta_corriente and data.cliente_id:
        cliente = db.query(Cliente).filter(Cliente.id == data.cliente_id).first()
        if cliente:
            cliente.saldo_cuenta_corriente -= total

    db.commit()
    db.refresh(factura)
    return db.query(Factura).options(
        joinedload(Factura.items).joinedload(FacturaItem.producto),
        joinedload(Factura.cliente),
        joinedload(Factura.punto_venta)
    ).filter(Factura.id == factura.id).first()


@router.patch("/{factura_id}/anular", response_model=FacturaOut)
def anular_factura(factura_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    f = db.query(Factura).filter(Factura.id == factura_id).first()
    if not f:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    if f.estado == EstadoFacturaEnum.anulada:
        raise HTTPException(status_code=400, detail="La factura ya esta anulada")
    if user.rol != "admin" and user.punto_venta_id and f.punto_venta_id != user.punto_venta_id:
        raise HTTPException(status_code=403, detail="No tenés acceso a esta factura")

    f.estado = EstadoFacturaEnum.anulada
    for item in f.items:
        p = db.query(Producto).filter(Producto.id == item.producto_id).first()
        if p:
            stock_ant = p.stock_actual
            p.stock_actual += item.cantidad
            mov = MovimientoStock(
                producto_id=p.id,
                tipo=TipoMovimientoEnum.ingreso,
                cantidad=item.cantidad,
                stock_anterior=stock_ant,
                stock_posterior=p.stock_actual,
                motivo=f"Anulacion factura #{f.numero}",
                factura_id=f.id,
                usuario_id=user.id
            )
            db.add(mov)

    db.commit()
    db.refresh(f)
    return f
