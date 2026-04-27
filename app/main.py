from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, Base
from app.routers import auth, productos, stock, clientes, facturas, caja

# Crear tablas al iniciar (en producción usar Alembic)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "https://stockfacil-frontend.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(productos.router)
app.include_router(stock.router)
app.include_router(clientes.router)
app.include_router(facturas.router)
app.include_router(caja.router)

@app.get("/")
def root():
    return {"app": settings.APP_NAME, "version": settings.VERSION, "docs": "/docs"}

# Agregar este import junto a los otros routers
from app.routers import puntos_venta

# Agregar esta línea junto a los otros include_router
app.include_router(puntos_venta.router)