from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class PuntoVenta(Base):
    __tablename__ = "puntos_venta"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(20), unique=True, nullable=False)  # PV1, PV2, PV3
    descripcion = Column(String(200), nullable=True)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    usuarios = relationship("Usuario", back_populates="punto_venta")
    facturas = relationship("Factura", back_populates="punto_venta")
    cajas = relationship("Caja", back_populates="punto_venta")
