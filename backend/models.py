from datetime import datetime, timezone  # Manejo de marcas de tiempo (timestamps)
from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime, Text  # Tipos de datos SQL
from backend.database import Base  # Clase declarativa base para mapear clases a tablas


# Tabla 1: Catálogo sociodemográfico y territorial de los 11 municipios (INEGI / DENUE)
class MunicipioPuebla(Base):
    __tablename__ = "municipios_puebla"  # Nombre físico de la tabla en PostgreSQL/SQLite

    # Clave geoestadística INEGI como llave primaria (ej. 114 = Puebla, 117 = Rafael Lara Grajales)
    cve_mun = Column(Integer, primary_key=True, index=True)
    municipio = Column(String(100), nullable=False)  # Nombre oficial del municipio
    pobtot = Column(Integer, nullable=False)  # Población total (Censo INEGI)
    tasa_terceros_espacios_10k = Column(Float, nullable=False)  # Espacios públicos por cada 10k hab.
    tasa_salud_mental_10k = Column(Float, nullable=False)  # Centros de atención psicológica por 10k hab.
    tasa_divorcios_1k = Column(Float, nullable=False)  # Tasa de divorcios por cada 1,000 hab.


# Tabla 2: Directorio geolocalizado de espacios comunitarios y módulos psicológicos
class EspacioMunicipal(Base):
    __tablename__ = "espacios_municipales"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)  # Folio único autoincremental
    cve_mun = Column(Integer, nullable=False, index=True)  # Índice para filtrar rápido por municipio
    tipo = Column(String(30), nullable=False)  # Segmentación: "convivencia" (parques) o "apoyo" (DIF/SSEP)
    nombre = Column(String(180), nullable=False)  # Nombre oficial del establecimiento
    ubicacion = Column(String(180), nullable=False)  # Dirección o referencia territorial
    fuente = Column(String(80), nullable=False)  # Trazabilidad institucional (DENUE INEGI, SEDIF, SSEP)


# Tabla 3: Bitácora histórica de evaluaciones multimodales y predicciones del modelo ML
class EvaluacionRiesgo(Base):
    __tablename__ = "evaluaciones_riesgo"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)  # Folio de evaluación
    # Fecha/hora por defecto si no se envía explícitamente desde main.py
    fecha_registro = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    cve_mun = Column(Integer, nullable=False)  # Clave INEGI del municipio evaluado
    municipio = Column(String(100), nullable=False)  # Nombre desnormalizado para consulta rápida en historial
    edad = Column(Integer, nullable=False)  # Edad del usuario en años
    semanas_desde_ruptura = Column(Float, nullable=False)  # Tiempo transcurrido desde la separación
    es_divorcio_convivencia = Column(Boolean, default=False)  # Bandera de ruptura formal/convivencia
    horas_redes_dia = Column(Float, nullable=False)  # Exposición digital diaria
    actividad_madrugada = Column(Boolean, default=False)  # Indicador de alteración de sueño/uso nocturno
    personas_apoyo_presencial = Column(Integer, nullable=False)  # Red de soporte humano cercano
    relato_usuario = Column(Text, nullable=True)  # Texto libre sin límite fijo de caracteres (tipo TEXT)

    # Biomarcadores extraídos en tiempo real (NLP + Librosa)
    nlp_score_desesperanza = Column(Float, nullable=False)  # Puntaje semántico (0.05 a 0.99)
    voz_pitch_std_hz = Column(Float, nullable=False)  # Variabilidad tonal (desviación estándar F0)
    voz_ratio_pausas = Column(Float, nullable=False)  # Proporción de silencios al hablar
    voz_energia_rms = Column(Float, nullable=False)  # Intensidad acústica promedio

    # Salidas del clasificador XGBoost (y reglas de seguridad clínica)
    nivel_riesgo_predicho = Column(Integer, nullable=False)  # Clase numérica: 0, 1 o 2
    etiqueta_riesgo = Column(String(30), nullable=False)  # Etiqueta legible: "Bajo", "Moderado" o "Crítico"
    probabilidad_bajo = Column(Float, nullable=False)  # Confianza porcentual clase 0
    probabilidad_moderado = Column(Float, nullable=False)  # Confianza porcentual clase 1
    probabilidad_critico = Column(Float, nullable=False)  # Confianza porcentual clase 2