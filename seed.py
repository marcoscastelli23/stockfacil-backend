"""
Script de datos de prueba para StockFacil - version multipunto.
Crea: puntos de venta, usuarios por PV, categorias, productos y clientes.

Uso:
    cd backend
    python seed.py
"""

import sys
import os
sys.path.append(os.path.dirname(__file__))

from app.core.database import SessionLocal, engine
from app.core.database import Base
from passlib.context import CryptContext
from app.models.models import Usuario, Categoria, Producto, Cliente, Caja, PuntoVenta

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password[:72])

Base.metadata.create_all(bind=engine)
db = SessionLocal()

def log(msg): print(f"  ok {msg}")

try:
    print("\nLimpiando base de datos...")
    db.query(Cliente).delete()
    db.query(Producto).delete()
    db.query(Categoria).delete()
    db.query(Caja).delete()
    db.query(Usuario).delete()
    db.query(PuntoVenta).delete()
    db.commit()

    # ── Puntos de venta ────────────────────────────────────────────────────────
    print("\nCreando puntos de venta...")
    pvs = {}
    for nombre in ["PV1", "PV2", "PV3"]:
        pv = PuntoVenta(nombre=nombre, descripcion=f"Punto de venta {nombre}", activo=True)
        db.add(pv)
        db.flush()
        pvs[nombre] = pv
        log(nombre)
    db.commit()

    # ── Usuarios ───────────────────────────────────────────────────────────────
    print("\nCreando usuarios...")
    admin = Usuario(
        nombre="Administrador",
        email="admin@stockfacil.com",
        password_hash=hash_password("admin123"),
        rol="admin",
        punto_venta_id=None
    )
    db.add(admin)

    for nombre_pv, pv in pvs.items():
        num = nombre_pv.replace("PV", "")
        op = Usuario(
            nombre=f"Operador {nombre_pv}",
            email=f"operador{num}@stockfacil.com",
            password_hash=hash_password(f"oper{num}123"),
            rol="operador",
            punto_venta_id=pv.id
        )
        db.add(op)
        log(f"operador{num}@stockfacil.com / oper{num}123 -> {nombre_pv}")

    db.commit()
    log("admin@stockfacil.com / admin123 (sin PV asignado)")

    # ── Categorias ─────────────────────────────────────────────────────────────
    print("\nCreando categorias...")
    cats = {}
    for nombre in ["Bebidas", "Alimentos", "Golosinas", "Lacteos", "Limpieza", "Perfumeria", "Ferreteria", "Pintureria", "Insumos"]:
        c = Categoria(nombre=nombre)
        db.add(c)
        db.flush()
        cats[nombre] = c.id
        log(nombre)
    db.commit()

    # ── Productos ──────────────────────────────────────────────────────────────
    print("\nCreando productos...")
    productos_data = [
        ("Coca-Cola 500ml",           "7798070990513", "Bebidas",      480,  820, 24, 10),
        ("Coca-Cola 1.5L",            "7798070990520", "Bebidas",      680, 1100, 18,  6),
        ("Sprite 500ml",              "7798070990530", "Bebidas",      460,  790, 20,  8),
        ("Agua mineral 500ml",        "7798110990001", "Bebidas",      180,  350, 36, 12),
        ("Agua mineral 1.5L",         "7798110990002", "Bebidas",      320,  580, 18,  6),
        ("Fanta naranja 500ml",       "7798070990540", "Bebidas",      460,  790, 15,  6),
        ("Jugo Cepita 1L",            "7792222010001", "Bebidas",      420,  750, 12,  4),
        ("Cerveza Quilmes 1L",        "7790070000001", "Bebidas",      950, 1600, 10,  4),
        ("Galletitas Oreo 117g",      "7622300489076", "Alimentos",    580,  980, 24,  6),
        ("Galletitas Hogare 200g",    "7790040010001", "Alimentos",    320,  550, 30,  8),
        ("Arroz largo fino 1kg",      "7791025000001", "Alimentos",    480,  820, 20,  5),
        ("Fideos spaghetti 500g",     "7792700020001", "Alimentos",    280,  480, 25,  8),
        ("Aceite girasol 900ml",      "7793939000001", "Alimentos",    780, 1350, 12,  4),
        ("Sal fina 500g",             "7798076000001", "Alimentos",    140,  260, 20,  5),
        ("Azucar 1kg",                "7798001000001", "Alimentos",    430,  750, 15,  4),
        ("Yerba mate 500g",           "7790225000001", "Alimentos",    850, 1450, 20,  6),
        ("Chicles Beldent x20",       "7791234000001", "Golosinas",    280,  480, 50, 10),
        ("Caramelos Sugus x10",       "7791234000002", "Golosinas",    180,  320, 40, 10),
        ("Alfajor Havanna",           "7790045000001", "Golosinas",    350,  620, 20,  6),
        ("Alfajor Mantecol",          "7790045000002", "Golosinas",    280,  490, 25,  8),
        ("Chocolatin Jack",           "7798111000001", "Golosinas",    120,  220, 60, 15),
        ("Mani salado 100g",          "7792291000001", "Golosinas",    250,  430, 30,  8),
        ("Papas fritas Lays 52g",     "7793399000001", "Golosinas",    380,  680, 24,  8),
        ("Leche entera 1L",           "7793610000001", "Lacteos",      380,  650, 24,  8),
        ("Yogur natural 190g",        "7793610000002", "Lacteos",      280,  490, 20,  6),
        ("Queso cremoso 200g",        "7793610000003", "Lacteos",      680, 1200, 10,  4),
        ("Manteca 200g",              "7793610000004", "Lacteos",      580, 1050, 12,  4),
        ("Detergente 500ml",          "7793000001001", "Limpieza",     320,  580, 18,  5),
        ("Lavandina 1L",              "7793000001002", "Limpieza",     250,  450, 15,  5),
        ("Trapo de piso",             "7793000001003", "Limpieza",     380,  680,  8,  3),
        ("Esponja cocina x2",         "7793000001004", "Limpieza",     180,  320, 20,  6),
        ("Bolsas residuo 60x80 x10",  "9900112000001", "Insumos",      280,  490, 25,  6),
        ("Bolsas residuo 45x60 x10",  "9900112000002", "Insumos",      200,  350, 30,  8),
        ("Tornillos 4x40 x50u",       "8801234000001", "Ferreteria",   320,  620, 20,  5),
        ("Tarugo fischer 6mm x10u",   "8801234000002", "Ferreteria",   180,  380, 30,  8),
        ("Cinta aisladora negra",     "8801234000003", "Ferreteria",   180,  380, 15,  5),
        ("Foco LED 9W",               "8801234000004", "Ferreteria",   480,  950, 10,  4),
        ("Pila AA Duracell x2",       "8801234000005", "Ferreteria",   420,  820, 20,  6),
        ("Candado 40mm",              "8801234000006", "Ferreteria",   980, 1950,  8,  3),
        ("Esmalte blanco 4L",         "8805000000001", "Pintureria",  3800, 6800,  4,  2),
        ("Pintura latex blanca 4L",   "8805000000002", "Pintureria",  3200, 5800,  4,  2),
        ("Rodillo 23cm",              "8805000000003", "Pintureria",   680, 1350,  6,  2),
        ("Pincel Nro 4",              "8805000000004", "Pintureria",   280,  580, 10,  3),
        ("Thinner 1L",                "8805000000005", "Pintureria",   550, 1100,  6,  2),
        ("Lija al agua 120",          "8805000000006", "Pintureria",   120,  250, 20,  5),
        ("Shampoo Pantene 400ml",     "7501007408007", "Perfumeria",  1100, 1950,  8,  3),
        ("Jabon de tocador x3",       "7501007408008", "Perfumeria",   380,  720, 15,  4),
        ("Desodorante Rexona 150ml",  "7501007408009", "Perfumeria",  1200, 2100, 10,  3),
        ("Fosforos x10",              "7790001000001", "Insumos",       80,  150,  2,  5),
        ("Gaseosa diet 500ml",        "7798070990600", "Bebidas",      460,  790,  1,  6),
    ]

    for nombre, codigo, cat, costo, venta, stock, minimo in productos_data:
        p = Producto(nombre=nombre, codigo_barras=codigo, precio_costo=costo, precio_venta=venta,
                     stock_actual=stock, stock_minimo=minimo, categoria_id=cats[cat], activo=True)
        db.add(p)
    db.commit()
    log(f"{len(productos_data)} productos creados (stock centralizado)")

    # ── Clientes ───────────────────────────────────────────────────────────────
    print("\nCreando clientes...")
    clientes_data = [
        ("Ferreteria Lopez",      "30-12345678-9", "351-411-2233", "ferreteria@lopez.com",   "Av. Colon 1234",       -14500),
        ("Kiosco El Sol",         "27-33445566-0", "351-998-8776", "kiosco.elsol@gmail.com", "Bv. San Juan 456",      -8200),
        ("Martinez Roberto",      "20-28765432-1", "351-556-6778", "",                        "Dean Funes 789",            0),
        ("Pintureria Central",    "30-98765432-1", "351-422-1100", "pinturas@central.com",   "Av. Velez 200",        -22000),
        ("Minimarket La Esquina", "27-45678901-2", "351-666-3344", "",                        "Laprida 890",           -5500),
        ("Garcia Ana",            "27-30123456-5", "351-777-1122", "ana.garcia@hotmail.com", "",                          0),
        ("Distribuidora Norte",   "30-11223344-5", "351-555-9900", "norte@distrib.com",      "Ruta 9 km 5",               0),
    ]

    for nombre, cuit, tel, email, direccion, saldo in clientes_data:
        c = Cliente(nombre=nombre, cuit_dni=cuit, telefono=tel, email=email or None,
                    direccion=direccion or None, saldo_cuenta_corriente=saldo)
        db.add(c)
    db.commit()
    log(f"{len(clientes_data)} clientes creados")

    # ── Cajas por PV ───────────────────────────────────────────────────────────
    print("\nAbriendo cajas...")
    for nombre_pv, pv in pvs.items():
        caja = Caja(
            punto_venta_id=pv.id,
            monto_apertura=5000,
            total_efectivo=0,
            total_debito=0,
            total_credito=0,
            total_transferencia=0,
            abierta=True,
            usuario_id=admin.id
        )
        db.add(caja)
        log(f"Caja {nombre_pv} abierta con $5.000")
    db.commit()

    print("\nSeed completado!\n")
    print("=" * 45)
    print("  Admin:       admin@stockfacil.com / admin123")
    print("  Operador PV1: operador1@stockfacil.com / oper1123")
    print("  Operador PV2: operador2@stockfacil.com / oper2123")
    print("  Operador PV3: operador3@stockfacil.com / oper3123")
    print("=" * 45 + "\n")

except Exception as e:
    db.rollback()
    print(f"\nError: {e}")
    raise
finally:
    db.close()
