import os
from dotenv import load_dotenv  # Carga variables secretas desde el archivo .env
from sqlalchemy import create_engine  # Motor principal de conexión ORM
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

# Lectura limpia de la URL de conexión (elimina espacios o comillas accidentales)
DATABASE_URL = os.getenv("DATABASE_URL", "").strip().strip('"').strip("'")

# Estandarización del dialecto: fuerza el uso del driver moderno psycopg (v3) para PostgreSQL
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

# Selección dinámica de motor (Alta disponibilidad / Fallback automático):
# - Si no hay URL en la nube, usa SQLite local como respaldo.
# - Si hay PostgreSQL en la nube, activa 'pool_pre_ping' para reactivar conexiones dormidas.
if not DATABASE_URL or "tu_password" in DATABASE_URL:
    SQLALCHEMY_DATABASE_URL = "sqlite:///./bienestar_puebla_local.db"
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
    )
    MOTOR_DB = "SQLite (Respaldo Local)"
else:
    SQLALCHEMY_DATABASE_URL = DATABASE_URL
    engine = create_engine(SQLALCHEMY_DATABASE_URL, pool_pre_ping=True)
    MOTOR_DB = "PostgreSQL"

# Fábrica de sesiones transaccionales (autocommit=False exige confirmar cambios explícitamente)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Clase base de la que heredarán las tablas en backend/models.py
Base = declarative_base()


# Generador (Dependency Injection) para FastAPI: abre sesión por petición y la cierra siempre al finalizar
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()