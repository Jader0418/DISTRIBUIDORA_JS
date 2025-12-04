from typing import Optional, List
from sqlmodel import Field, SQLModel, Relationship
from datetime import datetime


# --- Modelo Base ---
# Un modelo base para atributos comunes como el ID y la fecha de creación.
class BaseModel(SQLModel):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)


# --- 1. Modelo Cliente ---
# Representa a los usuarios que se registran y realizan compras.
class ClienteBase(BaseModel):
    nombre: str = Field(index=True)
    email: str = Field(unique=True, index=True)
    password_hash: str  # Almacenaremos el hash de la contraseña (¡nunca la contraseña directamente!)
    pais: str
    ciudad: str
    direccion_envio: str
    telefono: Optional[str] = None


# Clase para la tabla en la base de datos
class Cliente(ClienteBase, table=True):
    # Relación con Compras
    compras: List["Compra"] = Relationship(back_populates="cliente")


# Clases de lectura/creación (útiles para FastAPI/Pydantic)
class ClienteCreate(ClienteBase):
    pass  # Usa los mismos campos que ClienteBase


class ClienteRead(ClienteBase):
    id: int  # El ID es obligatorio al leer


# --- 2. Modelo Empresa (Proveedor Chino) ---
# Representa a las empresas proveedoras de China.
class EmpresaBase(BaseModel):
    nombre_empresa: str = Field(unique=True, index=True)
    contacto_nombre: str
    contacto_email: str
    pais_origen: str = "China"  # Valor por defecto
    tipo_producto: str


class Empresa(EmpresaBase, table=True):
    # Relación con Compras
    compras: List["Compra"] = Relationship(back_populates="empresa")


class EmpresaCreate(EmpresaBase):
    pass


class EmpresaRead(EmpresaBase):
    id: int


# --- 3. Modelo Compra (Pedido/Importación) ---
# Representa el registro de una compra realizada por un cliente a un proveedor.
class CompraBase(BaseModel):
    # Relaciones (Foreign Keys)
    cliente_id: int = Field(foreign_key="cliente.id")
    empresa_id: int = Field(foreign_key="empresa.id")

    # Atributos específicos de la compra
    producto_nombre: str
    cantidad: int
    precio_unitario: float
    precio_total: float  # Se podría calcular, pero lo almacenamos para simplicidad.
    estado_pedido: str = Field(default="Pendiente", index=True)  # Ej: Pendiente, En proceso, Enviado, Entregado
    fecha_envio_estimada: Optional[datetime] = None
    tracking_number: Optional[str] = None


class Compra(CompraBase, table=True):
    # Definición de relaciones con las clases padres
    cliente: Cliente = Relationship(back_populates="compras")
    empresa: Empresa = Relationship(back_populates="compras")


class CompraCreate(CompraBase):
    pass


class CompraRead(CompraBase):
    id: int  # El ID es obligatorio al leer


# --- Relaciones de Lectura (Para retornar en la API) ---
# Permite anidar los detalles de los clientes y empresas en la respuesta de la compra
class CompraReadWithRelations(CompraRead):
    cliente: ClienteRead
    empresa: EmpresaRead