from contextlib import asynccontextmanager
from typing import Annotated, List

from fastapi import FastAPI, Depends, HTTPException, status
from sqlmodel import Session, select
from starlette.middleware.cors import CORSMiddleware

# Importamos las configuraciones y modelos de nuestros archivos
from .database import create_db_and_tables, get_session, engine
from .models import (
    Cliente, ClienteCreate, ClienteRead, Empresa, EmpresaCreate, EmpresaRead,
    Compra, CompraCreate, CompraRead, CompraReadWithRelations
)


# ----------------------------------------------------------------------
# 1. Función de Contexto para la Aplicación (Lifespan)
# ----------------------------------------------------------------------

# Esta función se ejecuta al inicio y al final de la aplicación.
# Es ideal para inicializar recursos como la base de datos.
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Función que maneja los eventos de inicio y apagado de la aplicación.
    """
    print("--- 🚀 Iniciando la aplicación y creando tablas... ---")

    # Crea las tablas si no existen al iniciar el servidor
    # ¡Importante!: Esto debe hacerse *antes* de que la API esté lista para recibir peticiones.
    create_db_and_tables()

    yield  # Aquí la aplicación está corriendo y lista para servir peticiones

    print("--- 🌙 Apagando la aplicación... ---")
    # Código de limpieza si fuera necesario (ej: cerrar conexiones, etc.)


# ----------------------------------------------------------------------
# 2. Inicialización de la Aplicación FastAPI
# ----------------------------------------------------------------------

# Creamos la instancia de FastAPI.
app = FastAPI(
    title="API de Importaciones B2B (FastAPI + SQLModel)",
    description="API para el manejo de clientes, proveedores (Empresas) y órdenes de compra.",
    version="0.1.0",
    lifespan=lifespan  # Conectamos la función de ciclo de vida
)

# Configuración de CORS (Permite que el frontend acceda a la API)
# En producción, deberías restringir 'allow_origins' a la URL de tu frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permite todos los orígenes por ahora
    allow_credentials=True,
    allow_methods=["*"],  # Permite todos los métodos (GET, POST, PUT, DELETE)
    allow_headers=["*"],  # Permite todos los headers
)

# Definición de la dependencia de sesión para reutilizar en todas las rutas
SessionDep = Annotated[Session, Depends(get_session)]


# ----------------------------------------------------------------------
# 3. Endpoints (Rutas)
# ----------------------------------------------------------------------

## A. Rutas de Bienvenida
@app.get("/", tags=["General"])
def read_root():
    """Endpoint de bienvenida simple para verificar que la API está funcionando."""
    return {"message": "Bienvenido a la API de Importaciones. Visita /docs para ver la documentación."}


## B. Rutas para Clientes

@app.post("/clientes/", response_model=ClienteRead, status_code=status.HTTP_201_CREATED, tags=["Clientes"])
def create_cliente(cliente: ClienteCreate, session: SessionDep):
    """
    Registra un nuevo Cliente en la base de datos.
    - **NOTA**: En una app real, aquí se debería hashear `cliente.password_hash` antes de guardar.
    """
    # 1. Crea una instancia del modelo SQLModel a partir de los datos de entrada
    db_cliente = Cliente.model_validate(cliente)

    # 2. Agrega la instancia a la sesión
    session.add(db_cliente)

    # 3. Confirma la transacción para guardar en la base de datos
    session.commit()

    # 4. Refresca la instancia para obtener el ID y la fecha de creación
    session.refresh(db_cliente)

    # 5. Retorna la instancia creada
    return db_cliente


@app.get("/clientes/", response_model=List[ClienteRead], tags=["Clientes"])
def read_clientes(session: SessionDep, offset: int = 0, limit: int = 100):
    """
    Obtiene la lista de todos los clientes registrados.
    Permite paginación con `offset` y `limit`.
    """
    clientes = session.exec(
        select(Cliente).offset(offset).limit(limit)
    ).all()
    return clientes


@app.get("/clientes/{cliente_id}", response_model=ClienteRead, tags=["Clientes"])
def read_cliente(cliente_id: int, session: SessionDep):
    """
    Obtiene los detalles de un cliente específico por su ID.
    """
    cliente = session.get(Cliente, cliente_id)
    if not cliente:
        # Lanza un error 404 si el cliente no se encuentra
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cliente con ID {cliente_id} no encontrado"
        )
    return cliente

# (Faltaría agregar rutas para actualizar y eliminar, que haremos más adelante)

# ----------------------------------------------------------------------
# NOTA: Para probar esta aplicación, necesitas:
# 1. Instalar dependencias: pip install fastapi uvicorn sqlmodel psycopg2-binary
# 2. Correr el servidor: uvicorn main:app --reload
# Luego visita http://127.0.0.1:8000/docs
# ----------------------------------------------------------------------
