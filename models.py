from typing import Optional, List
from sqlmodel import Field, SQLModel, Relationship
from datetime import datetime


# --- MODELO BASE ---
class BaseModel(SQLModel):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)


# --- 1. MODELO CLIENTE ---
class ClienteBase(BaseModel):
    nombre: str = Field(index=True)
    email: str = Field(unique=True, index=True)
    password_hash: str  # Almacenar hash de contraseña
    pais: str
    ciudad: str
    direccion_envio: str
    telefono: Optional[str] = None


# Tabla
class Cliente(ClienteBase, table=True):
    compras: List["Compra"] = Relationship(back_populates="cliente")


# Esquemas de lectura/creación/actualización
class ClienteCreate(ClienteBase):
    pass


class ClienteRead(ClienteBase):
    id: int


class ClienteUpdate(SQLModel):
    nombre: Optional[str] = None
    email: Optional[str] = None
    password_hash: Optional[str] = None
    pais: Optional[str] = None
    ciudad: Optional[str] = None
    direccion_envio: Optional[str] = None
    telefono: Optional[str] = None


# --- 2. MODELO EMPRESA (PROVEEDOR CHINO) ---
class EmpresaBase(BaseModel):
    nombre_empresa: str = Field(unique=True, index=True)
    contacto_nombre: str
    contacto_email: str
    pais_origen: str = "China"
    tipo_producto: str
    imagen_url: Optional[str] = None  # Campo para Multimedia (URL de la imagen)


# Tabla
class Empresa(EmpresaBase, table=True):
    compras: List["Compra"] = Relationship(back_populates="empresa")


# Esquemas de lectura/creación/actualización
class EmpresaCreate(EmpresaBase):
    pass


class EmpresaRead(EmpresaBase):
    id: int


class EmpresaUpdate(SQLModel):
    nombre_empresa: Optional[str] = None
    contacto_nombre: Optional[str] = None
    contacto_email: Optional[str] = None
    tipo_producto: Optional[str] = None
    imagen_url: Optional[str] = None


# --- 3. MODELO COMPRA (PEDIDO/IMPORTACIÓN) ---
class CompraBase(BaseModel):
    cliente_id: int = Field(foreign_key="cliente.id")
    empresa_id: int = Field(foreign_key="empresa.id")

    producto_nombre: str
    cantidad: int
    precio_unitario: float
    precio_total: float  # El costo total de importación
    estado_pedido: str = Field(default="Pendiente", index=True)

    # Campo de "Data Enriquecida" simulada
    margen_estimado: float = Field(default=0.0)  # Margen de ganancia calculado al crear.

    fecha_envio_estimada: Optional[datetime] = None
    tracking_number: Optional[str] = None


# Tabla
class Compra(CompraBase, table=True):
    cliente: Cliente = Relationship(back_populates="compras")
    empresa: Empresa = Relationship(back_populates="compras")


# Esquemas de lectura/creación/actualización
class CompraCreate(CompraBase):
    pass


class CompraRead(CompraBase):
    id: int


class CompraUpdate(SQLModel):
    estado_pedido: Optional[str] = None
    fecha_envio_estimada: Optional[datetime] = None
    tracking_number: Optional[str] = None


# Esquema para lectura con relaciones completas
class CompraReadWithRelations(CompraRead):
    cliente: ClienteRead
    empresa: EmpresaRead