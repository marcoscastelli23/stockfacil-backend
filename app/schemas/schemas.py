from pydantic import BaseModel, field_validator
from typing import Optional, List
from datetime import datetime
from app.models.models import MedioPagoEnum, EstadoFacturaEnum, TipoMovimientoEnum


# ── Auth ───────────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario_nombre: str
    rol: str


# ── PuntoVenta ─────────────────────────────────────────────────────────────────

class PuntoVentaOut(BaseModel):
    id: int
    nombre: str
    descripcion: Optional[str] = None
    activo: bool
    model_config = {"from_attributes": True}


# ── Categoria ──────────────────────────────────────────────────────────────────

class CategoriaCreate(BaseModel):
    nombre: str

class CategoriaOut(BaseModel):
    id: int
    nombre: str
    model_config = {"from_attributes": True}


# ── Producto ───────────────────────────────────────────────────────────────────

class ProductoCreate(BaseModel):
    nombre: str
    codigo_barras: Optional[str] = None
    descripcion: Optional[str] = None
    precio_costo: float = 0
    precio_venta: float
    stock_actual: int = 0
    stock_minimo: int = 0
    categoria_id: Optional[int] = None

class ProductoUpdate(BaseModel):
    nombre: Optional[str] = None
    codigo_barras: Optional[str] = None
    descripcion: Optional[str] = None
    precio_costo: Optional[float] = None
    precio_venta: Optional[float] = None
    stock_minimo: Optional[int] = None
    categoria_id: Optional[int] = None
    activo: Optional[bool] = None

class ProductoOut(BaseModel):
    id: int
    nombre: str
    codigo_barras: Optional[str] = None
    descripcion: Optional[str] = None
    precio_costo: float
    precio_venta: float
    stock_actual: int
    stock_minimo: int
    activo: bool
    categoria: Optional[CategoriaOut] = None
    stock_bajo: bool = False

    @field_validator("stock_bajo", mode="before")
    @classmethod
    def calc_stock_bajo(cls, v, info):
        data = info.data
        return data.get("stock_actual", 0) <= data.get("stock_minimo", 0)

    model_config = {"from_attributes": True}


# ── Cliente ────────────────────────────────────────────────────────────────────

class ClienteCreate(BaseModel):
    nombre: str
    cuit_dni: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None

class ClienteUpdate(BaseModel):
    nombre: Optional[str] = None
    cuit_dni: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None
    activo: Optional[bool] = None

class ClienteOut(BaseModel):
    id: int
    nombre: str
    cuit_dni: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None
    saldo_cuenta_corriente: float
    activo: bool
    model_config = {"from_attributes": True}


# ── Factura ────────────────────────────────────────────────────────────────────

class FacturaItemCreate(BaseModel):
    producto_id: int
    cantidad: int
    precio_unitario: float

class FacturaCreate(BaseModel):
    cliente_id: Optional[int] = None
    punto_venta_id: Optional[int] = None
    items: List[FacturaItemCreate]
    descuento: float = 0
    medio_pago: MedioPagoEnum
    estado: EstadoFacturaEnum = EstadoFacturaEnum.pagada
    monto_recibido: Optional[float] = None
    tarjeta_red: Optional[str] = None
    tarjeta_ultimos4: Optional[str] = None
    tarjeta_titular: Optional[str] = None
    tarjeta_cuotas: Optional[int] = None
    transf_billetera: Optional[str] = None
    transf_titular: Optional[str] = None
    notas: Optional[str] = None

class FacturaItemOut(BaseModel):
    id: int
    producto_id: int
    producto: Optional[ProductoOut] = None
    cantidad: int
    precio_unitario: float
    subtotal: float
    model_config = {"from_attributes": True}

class FacturaOut(BaseModel):
    id: int
    numero: str
    fecha: datetime
    cliente: Optional[ClienteOut] = None
    punto_venta: Optional[PuntoVentaOut] = None
    subtotal: float
    descuento: float
    total: float
    estado: EstadoFacturaEnum
    medio_pago: MedioPagoEnum
    monto_recibido: Optional[float] = None
    vuelto: Optional[float] = None
    tarjeta_red: Optional[str] = None
    tarjeta_ultimos4: Optional[str] = None
    tarjeta_titular: Optional[str] = None
    tarjeta_cuotas: Optional[int] = None
    transf_billetera: Optional[str] = None
    transf_titular: Optional[str] = None
    notas: Optional[str] = None
    items: List[FacturaItemOut] = []
    model_config = {"from_attributes": True}

class FacturaListOut(BaseModel):
    id: int
    numero: str
    fecha: datetime
    cliente: Optional[ClienteOut] = None
    punto_venta: Optional[PuntoVentaOut] = None
    total: float
    estado: EstadoFacturaEnum
    medio_pago: MedioPagoEnum
    model_config = {"from_attributes": True}


# ── Movimiento Stock ───────────────────────────────────────────────────────────

class MovimientoCreate(BaseModel):
    producto_id: int
    tipo: TipoMovimientoEnum
    cantidad: int
    motivo: Optional[str] = None

class MovimientoOut(BaseModel):
    id: int
    producto_id: int
    tipo: TipoMovimientoEnum
    cantidad: int
    stock_anterior: int
    stock_posterior: int
    motivo: Optional[str] = None
    fecha: datetime
    model_config = {"from_attributes": True}


# ── Caja ───────────────────────────────────────────────────────────────────────

class AperturaCajaCreate(BaseModel):
    monto_apertura: float = 0
    punto_venta_id: Optional[int] = None
    notas: Optional[str] = None

class CierreCajaUpdate(BaseModel):
    monto_cierre: float
    notas: Optional[str] = None

class CajaOut(BaseModel):
    id: int
    punto_venta: Optional[PuntoVentaOut] = None
    fecha_apertura: datetime
    fecha_cierre: Optional[datetime] = None
    monto_apertura: float
    monto_cierre: Optional[float] = None
    total_efectivo: float
    total_debito: float
    total_credito: float
    total_transferencia: float
    abierta: bool
    notas: Optional[str] = None
    model_config = {"from_attributes": True}


# ── Dashboard ──────────────────────────────────────────────────────────────────

class DashboardOut(BaseModel):
    ventas_hoy: float
    tickets_hoy: int
    productos_activos: int
    productos_stock_bajo: int
    caja_actual: float
    ultimas_ventas: List[FacturaListOut]
    stock_critico: List[ProductoOut]
