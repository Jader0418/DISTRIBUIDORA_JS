from sqlmodel import Session, SQLModel
from typing import Generator
# Importación corregida: de .config a config
from config import engine
# Importamos el módulo completo de modelos
import models


def create_db_and_tables():
    """
    Inicializa la base de datos:
    Crea las tablas si no existen, basándose en los modelos definidos.
    """
    print("--- 💡 Inicializando base de datos (SQLite/PostgreSQL)... ---")
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    """
    Dependencia de FastAPI para obtener una sesión de base de datos.
    Asegura que la sesión se cierre después de cada petición.
    """
    with Session(engine) as session:
        yield session