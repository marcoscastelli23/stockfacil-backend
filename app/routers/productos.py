from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Producto, Categoria
from app.schemas.schemas import ProductoCreate, ProductoUpdate, ProductoOut, CategoriaCreate, CategoriaOut

router = APIRouter(prefix="/api/productos", tags=["Productos"])

# ── Categorías ─────────────────────────────────────────────────────────────────

@router.get("/categorias", response_model=List[CategoriaOut])
def listar_categorias(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(Categoria).all()

@router.post("/categorias", response_model=CategoriaOut, status_code=201)
def crear_categoria(data: CategoriaCreate, db: Session = Depends(get_db), _=Depends(get_current_user)):
    cat = Categoria(nombre=data.nombre)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat

# ── Productos ──────────────────────────────────────────────────────────────────

@router.get("", response_model=List[ProductoOut])
def listar_productos(
    q: Optional[str] = Query(None, description="Buscar por nombre o código"),
    categoria_id: Optional[int] = None,
    solo_activos: bool = True,
    stock_bajo: bool = False,
    db: Session = Depends(get_db),
    _=Depends(get_current_user)
):
    query = db.query(Producto)
    if solo_activos:
        query = query.filter(Producto.activo == True)
    if q:
        query = query.filter(
            Producto.nombre.ilike(f"%{q}%") | Producto.codigo_barras.ilike(f"%{q}%")
        )
    if categoria_id:
        query = query.filter(Producto.categoria_id == categoria_id)
    if stock_bajo:
        query = query.filter(Producto.stock_actual <= Producto.stock_minimo)
    return query.order_by(Producto.nombre).all()

@router.get("/{producto_id}", response_model=ProductoOut)
def obtener_producto(producto_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    p = db.query(Producto).filter(Producto.id == producto_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return p

@router.post("", response_model=ProductoOut, status_code=201)
def crear_producto(data: ProductoCreate, db: Session = Depends(get_db), _=Depends(get_current_user)):
    if data.codigo_barras:
        existing = db.query(Producto).filter(Producto.codigo_barras == data.codigo_barras).first()
        if existing:
            raise HTTPException(status_code=400, detail="Ya existe un producto con ese código de barras")
    p = Producto(**data.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p

@router.patch("/{producto_id}", response_model=ProductoOut)
def actualizar_producto(producto_id: int, data: ProductoUpdate, db: Session = Depends(get_db), _=Depends(get_current_user)):
    p = db.query(Producto).filter(Producto.id == producto_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(p, field, value)
    db.commit()
    db.refresh(p)
    return p

@router.delete("/{producto_id}", status_code=204)
def eliminar_producto(producto_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    p = db.query(Producto).filter(Producto.id == producto_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    p.activo = False  # soft delete
    db.commit()
