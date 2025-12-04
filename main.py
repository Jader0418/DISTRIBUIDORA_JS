from typing import Annotated, List, Optional
from contextlib import asynccontextmanager
import shutil
import os
from decimal import Decimal
from collections import defaultdict
import datetime

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    status,
    Request,
    File,
    UploadFile,
    BackgroundTasks  # <-- CORRECCIÓN: BackgroundTasks importado
)
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select

# Importaciones de módulos locales
from database import create_db_and_tables, get_session
import models

# ----------------------------------------------------------------------
# CONFIGURACIÓN INICIAL
# ----------------------------------------------------------------------

# Definición de la dependencia de sesión
SessionDep = Annotated[Session, Depends(get_session)]

# Rutas para plantillas HTML y archivos estáticos
templates = Jinja2Templates(directory="templates")
UPLOAD_DIR = "static/images"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Ciclo de vida que crea las tablas al iniciar el servidor.
    """
    create_db_and_tables()
    # Aseguramos que el directorio de subida de imágenes exista
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    yield


app = FastAPI(
    title="API de Importaciones B2B",
    description="Sistema CRUD y Dashboard para gestión de clientes, proveedores y pedidos.",
    version="1.0.0",
    lifespan=lifespan
)

# Servir archivos estáticos (imágenes)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Configuración de CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----------------------------------------------------------------------
# RUTAS DE MULTIMEDIA Y UTILIDAD
# ----------------------------------------------------------------------

@app.post("/upload-image/", tags=["Multimedia"])
async def upload_image(file: Annotated[UploadFile, File(...)], background_tasks: BackgroundTasks):
    """
    Sube una imagen al servidor y retorna su URL para ser asociada a un objeto.
    """
    # Evitar problemas si el nombre del archivo contiene caracteres especiales
    filename = file.filename.replace(" ", "_")
    file_location = os.path.join(UPLOAD_DIR, filename)

    # Escribir el archivo de manera asíncrona o en tareas de fondo
    try:
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al subir el archivo: {e}")
    finally:
        await file.close()

    # Retorna la URL pública
    return {"filename": filename, "url": f"/static/images/{filename}"}


# ----------------------------------------------------------------------
# RUTAS DE CLIENTES (CRUD y HTML)
# ----------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse, tags=["Clientes"])
@app.get("/clientes/", response_class=HTMLResponse, tags=["Clientes"])
def read_clientes_html(request: Request, session: SessionDep):
    """ Muestra la lista de clientes en HTML. """
    clientes = session.exec(select(models.Cliente)).all()
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"clientes": clientes, "titulo": "Listado de Clientes"}
    )


@app.get("/clientes/registro", response_class=HTMLResponse, tags=["Clientes"])
def get_cliente_registro_html(request: Request):
    """ Muestra el formulario HTML para registrar un nuevo cliente. """
    return templates.TemplateResponse(
        request=request,
        name="registro_cliente.html",
        context={"titulo": "Registro de Cliente"}
    )


@app.get("/clientes/{cliente_id}", response_class=HTMLResponse, tags=["Clientes"])
def read_cliente_html(request: Request, cliente_id: int, session: SessionDep):
    """ Muestra el detalle de un cliente en HTML. """
    cliente = session.get(models.Cliente, cliente_id)
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    return templates.TemplateResponse(
        request=request,
        name="detalle_cliente.html",
        context={"cliente": cliente, "titulo": f"Detalle de Cliente {cliente_id}"}
    )


@app.post("/clientes/", response_model=models.ClienteRead, status_code=status.HTTP_201_CREATED, tags=["Clientes"])
def create_cliente(cliente: models.ClienteCreate, session: SessionDep):
    """ Registra un nuevo cliente (Endpoint JSON). """
    db_cliente = models.Cliente.model_validate(cliente)
    session.add(db_cliente)
    session.commit()
    session.refresh(db_cliente)
    return db_cliente


@app.delete("/clientes/{cliente_id}", tags=["Clientes"])
def delete_cliente(cliente_id: int, session: SessionDep):
    """ Elimina un cliente. """
    db_cliente = session.get(models.Cliente, cliente_id)
    if not db_cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    session.delete(db_cliente)
    session.commit()
    return {"message": "Cliente eliminado."}


# ----------------------------------------------------------------------
# RUTAS DE EMPRESAS (CRUD y HTML)
# ----------------------------------------------------------------------

@app.get("/empresas/registro", response_class=HTMLResponse, tags=["Empresas"])
def get_empresa_registro_html(request: Request):
    """ Muestra el formulario HTML para registrar una nueva empresa. """
    return templates.TemplateResponse(
        request=request,
        name="registro_empresa.html",
        context={"titulo": "Registro de Proveedor"}
    )


@app.get("/empresas/", response_class=HTMLResponse, tags=["Empresas"])
def read_empresas_html(request: Request, session: SessionDep, query: Optional[str] = None):
    """ Muestra la lista de empresas en HTML con funcionalidad de búsqueda. """
    statement = select(models.Empresa)
    if query:
        # Búsqueda inmersa: busca por nombre o tipo de producto
        statement = statement.where(
            models.Empresa.nombre_empresa.contains(query) |
            models.Empresa.tipo_producto.contains(query)
        )
    empresas = session.exec(statement).all()
    return templates.TemplateResponse(
        request=request,
        name="empresas.html",
        context={"empresas": empresas, "titulo": "Listado de Proveedores", "query": query}
    )


@app.post("/empresas/", response_model=models.EmpresaRead, status_code=status.HTTP_201_CREATED, tags=["Empresas"])
def create_empresa(empresa: models.EmpresaCreate, session: SessionDep):
    """ Registra una nueva empresa (Endpoint JSON). """
    db_empresa = models.Empresa.model_validate(empresa)
    session.add(db_empresa)
    session.commit()
    session.refresh(db_empresa)
    return db_empresa


@app.patch("/empresas/{empresa_id}", response_model=models.EmpresaRead, tags=["Empresas"])
def update_empresa(empresa_id: int, empresa_update: models.EmpresaUpdate, session: SessionDep):
    """ Actualiza parcialmente una empresa. """
    db_empresa = session.get(models.Empresa, empresa_id)
    if not db_empresa:
        raise HTTPException(status_code=404, detail="Empresa no encontrada")

    update_data = empresa_update.model_dump(exclude_unset=True)
    db_empresa.model_validate(update_data, update=True)

    session.add(db_empresa)
    session.commit()
    session.refresh(db_empresa)
    return db_empresa


# ----------------------------------------------------------------------
# RUTAS DE COMPRAS (CRUD y HTML)
# ----------------------------------------------------------------------

@app.get("/compras/", response_class=HTMLResponse, tags=["Compras"])
def read_compras_html(request: Request, session: SessionDep):
    """ Muestra la lista de compras con relaciones en HTML. """
    compras = session.exec(select(models.Compra)).all()
    return templates.TemplateResponse(
        request=request,
        name="compras.html",
        context={"compras": compras, "titulo": "Listado de Compras (Pedidos)"}
    )


@app.post("/compras/", response_model=models.CompraRead, status_code=status.HTTP_201_CREATED, tags=["Compras"])
def create_compra(compra: models.CompraCreate, session: SessionDep):
    """
    Registra una nueva Compra (Endpoint JSON).
    Gestiona la regla de negocio de verificación de FK y cálculo de margen.
    """
    # 1. Validación de Claves Foráneas (Regla de negocio)
    if not session.get(models.Cliente, compra.cliente_id):
        raise HTTPException(status_code=404, detail=f"Cliente ID {compra.cliente_id} no encontrado.")
    if not session.get(models.Empresa, compra.empresa_id):
        raise HTTPException(status_code=404, detail=f"Empresa ID {compra.empresa_id} no encontrada.")

    # 2. Cálculo de Data Enriquecida (Margen Estimado)
    precio_total_float = float(compra.precio_total)
    # Suponemos un margen de ganancia del 35% sobre el costo de importación
    margen_estimado = precio_total_float * 0.35

    # 3. Creación y Guardado
    db_compra = models.Compra.model_validate(compra)
    db_compra.margen_estimado = margen_estimado  # Aplicar data enriquecida

    session.add(db_compra)
    session.commit()
    session.refresh(db_compra)
    return db_compra


# ----------------------------------------------------------------------
# RUTAS DE DASHBOARD Y REPORTES
# ----------------------------------------------------------------------

@app.get("/api/reportes/", tags=["Reportes"])
def get_report_data(session: SessionDep):
    """ Calcula y retorna los datos clave de negocio para el dashboard. """
    compras = session.exec(select(models.Compra)).all()

    # Métricas de Hallazgos
    total_costo_importacion = Decimal(0)
    total_margen = Decimal(0)
    compras_por_proveedor = defaultdict(lambda: {'nombre': '', 'total_costo': Decimal(0)})

    for compra in compras:
        costo = Decimal(compra.precio_total or 0)
        margen = Decimal(compra.margen_estimado or 0)

        total_costo_importacion += costo
        total_margen += margen

        empresa = session.get(models.Empresa, compra.empresa_id)
        nombre_proveedor = empresa.nombre_empresa if empresa else f"ID {compra.empresa_id}"

        compras_por_proveedor[compra.empresa_id]['total_costo'] += costo
        compras_por_proveedor[compra.empresa_id]['nombre'] = nombre_proveedor

    # Preparar datos para el gráfico
    proveedores_labels = [data['nombre'] for data in compras_por_proveedor.values()]
    costos_data = [float(data['total_costo']) for data in compras_por_proveedor.values()]

    return {
        "hallazgos": {
            "total_costo": float(total_costo_importacion),
            "total_margen_estimado": float(total_margen),
            "total_ventas_estimadas": float(total_costo_importacion + total_margen),
            "cantidad_pedidos": len(compras)
        },
        "grafico_proveedores": {
            "labels": proveedores_labels,
            "data": costos_data,
        }
    }


@app.get("/dashboard/", response_class=HTMLResponse, tags=["Dashboard"])
def get_dashboard_html(request: Request):
    """ Retorna la página principal del dashboard para visualizar los reportes. """
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"titulo": "Dashboard de Rendimiento B2B"}
    )