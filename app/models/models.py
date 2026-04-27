from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base


# ── Enums ──────────────────────────────────────────────────────────────────────

class MedioPagoEnum(str, enum.Enum):
    efectivo = "efectivo"
    debito = "debito"
    credito = "credito"
    transferencia = "transferencia"

class EstadoFacturaEnum(str, enum.Enum):
    pagada = "pagada"
    pendiente = "pendiente"
    cuenta_corriente = "cuenta_corriente"
    anulada = "anulada"

class TipoMovimientoEnum(str, enum.Enum):
    ingreso = "ingreso"
    egreso = "egreso"
    ajuste = "ajuste"


# ── PuntoVenta ─────────────────────────────────────────────────────────────────

class PuntoVenta(Base):
    __tablename__ = "puntos_venta"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(20), unique=True, nullable=False)
    descripcion = Column(String(200), nullable=True)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    usuarios = relationship("Usuario", back_populates="punto_venta")
    facturas = relationship("Factura", back_populates="punto_venta")
    cajas = relationship("Caja", back_populates="punto_venta")


# ── Usuario ────────────────────────────────────────────────────────────────────

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    rol = Column(String(20), default="operador")  # admin | operador
    activo = Column(Boolean, default=True)
    punto_venta_id = Column(Integer, ForeignKey("puntos_venta.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    punto_venta = relationship("PuntoVenta", back_populates="usuarios")


# ── Categoria ──────────────────────────────────────────────────────────────────

class Categoria(Base):
    __tablename__ = "categorias"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), unique=True, nullable=False)
    productos = relationship("Producto", back_populates="categoria")


# ── Producto ───────────────────────────────────────────────────────────────────

class Producto(Base):
    __tablename__ = "productos"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(200), nullable=False, index=True)
    codigo_barras = Column(String(50), unique=True, nullable=True, index=True)
    descripcion = Column(Text, nullable=True)
    precio_costo = Column(Float, nullable=False, default=0)
    precio_venta = Column(Float, nullable=False, default=0)
    stock_actual = Column(Integer, nullable=False, default=0)
    stock_minimo = Column(Integer, nullable=False, default=0)
    activo = Column(Boolean, default=True)
    categoria_id = Column(Integer, ForeignKey("categorias.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    categoria = relationship("Categoria", back_populates="productos")
    movimientos = relationship("MovimientoStock", back_populates="producto")
    factura_items = relationship("FacturaItem", back_populates="producto")


# ── Cliente ────────────────────────────────────────────────────────────────────

class Cliente(Base):
    __tablename__ = "clientes"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(200), nullable=False, index=True)
    cuit_dni = Column(String(30), nullable=True, unique=True)
    telefono = Column(String(30), nullable=True)
    email = Column(String(150), nullable=True)
    direccion = Column(String(255), nullable=True)
    saldo_cuenta_corriente = Column(Float, default=0)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    facturas = relationship("Factura", back_populates="cliente")


# ── Factura ────────────────────────────────────────────────────────────────────

class Factura(Base):
    __tablename__ = "facturas"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(20), unique=True, nullable=False, index=True)
    fecha = Column(DateTime(timezone=True), server_default=func.now())
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=True)
    punto_venta_id = Column(Integer, ForeignKey("puntos_venta.id"), nullable=True)
    subtotal = Column(Float, nullable=False, default=0)
    descuento = Column(Float, nullable=False, default=0)
    total = Column(Float, nullable=False, default=0)
    estado = Column(Enum(EstadoFacturaEnum), default=EstadoFacturaEnum.pagada)
    medio_pago = Column(Enum(MedioPagoEnum), nullable=False)
    # Efectivo
    monto_recibido = Column(Float, nullable=True)
    vuelto = Column(Float, nullable=True)
    # Tarjeta
    tarjeta_red = Column(String(50), nullable=True)
    tarjeta_ultimos4 = Column(String(4), nullable=True)
    tarjeta_titular = Column(String(100), nullable=True)
    tarjeta_cuotas = Column(Integer, nullable=True)
    # Transferencia
    transf_billetera = Column(String(50), nullable=True)
    transf_titular = Column(String(100), nullable=True)

    notas = Column(Text, nullable=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    cliente = relationship("Cliente", back_populates="facturas")
    punto_venta = relationship("PuntoVenta", back_populates="facturas")
    items = relationship("FacturaItem", back_populates="factura", cascade="all, delete-orphan")
    usuario = relationship("Usuario")


# ── FacturaItem ────────────────────────────────────────────────────────────────

class FacturaItem(Base):
    __tablename__ = "factura_items"

    id = Column(Integer, primary_key=True, index=True)
    factura_id = Column(Integer, ForeignKey("facturas.id"), nullable=False)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    cantidad = Column(Integer, nullable=False)
    precio_unitario = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False)

    factura = relationship("Factura", back_populates="items")
    producto = relationship("Producto", back_populates="factura_items")


# ── MovimientoStock ────────────────────────────────────────────────────────────

class MovimientoStock(Base):
    __tablename__ = "movimientos_stock"

    id = Column(Integer, primary_key=True, index=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    tipo = Column(Enum(TipoMovimientoEnum), nullable=False)
    cantidad = Column(Integer, nullable=False)
    stock_anterior = Column(Integer, nullable=False)
    stock_posterior = Column(Integer, nullable=False)
    motivo = Column(String(200), nullable=True)
    factura_id = Column(Integer, ForeignKey("facturas.id"), nullable=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    fecha = Column(DateTime(timezone=True), server_default=func.now())

    producto = relationship("Producto", back_populates="movimientos")


# ── Caja ───────────────────────────────────────────────────────────────────────

class Caja(Base):
    __tablename__ = "cajas"

    id = Column(Integer, primary_key=True, index=True)
    punto_venta_id = Column(Integer, ForeignKey("puntos_venta.id"), nullable=True)
    fecha_apertura = Column(DateTime(timezone=True), server_default=func.now())
    fecha_cierre = Column(DateTime(timezone=True), nullable=True)
    monto_apertura = Column(Float, nullable=False, default=0)
    monto_cierre = Column(Float, nullable=True)
    total_efectivo = Column(Float, default=0)
    total_debito = Column(Float, default=0)
    total_credito = Column(Float, default=0)
    total_transferencia = Column(Float, default=0)
    abierta = Column(Boolean, default=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    notas = Column(Text, nullable=True)

    punto_venta = relationship("PuntoVenta", back_populates="cajas")
