import os
from sqlmodel import create_engine

# --- CONFIGURACIÓN DE BASE DE DATOS ---

# Intenta obtener la URL de PostgreSQL desde las variables de entorno (para Render/Producción).
# Si no existe, usa la URL de SQLite local (para desarrollo).
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "sqlite:///./database.db"
)

# Argumentos de conexión
connect_args = {}
# Si estamos en SQLite, necesitamos esto para evitar errores de hilos
if DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False
# Si estamos en PostgreSQL, a menudo se requiere SSL
elif DATABASE_URL.startswith("postgresql"):
    connect_args["sslmode"] = "require"

# Crea el motor de la base de datos
engine = create_engine(
    DATABASE_URL,
    echo=False, # Pon True para ver las consultas SQL en la terminal
    connect_args=connect_args
)