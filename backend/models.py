from datetime import datetime, timezone
from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime, Text
from backend.database import Base


class MunicipioPuebla(Base):
    __tablename__ = "municipios_puebla"

    cve_mun = Column(Integer, primary_key=True, index=True)
    municipio = Column(String(100), nullable=False)
    pobtot = Column(Integer, nullable=False)
    tasa_terceros_espacios_10k = Column(Float, nullable=False)
    tasa_salud_mental_10k = Column(Float, nullable=False)
    tasa_divorcios_1k = Column(Float, nullable=False)


class EspacioMunicipal(Base):
    __tablename__ = "espacios_municipales"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    cve_mun = Column(Integer, nullable=False, index=True)
    tipo = Column(String(30), nullable=False)  # "convivencia" o "apoyo"
    nombre = Column(String(180), nullable=False)
    ubicacion = Column(String(180), nullable=False)
    fuente = Column(String(80), nullable=False)


class EvaluacionRiesgo(Base):
    __tablename__ = "evaluaciones_riesgo"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    fecha_registro = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    cve_mun = Column(Integer, nullable=False)
    municipio = Column(String(100), nullable=False)
    edad = Column(Integer, nullable=False)
    semanas_desde_ruptura = Column(Float, nullable=False)
    es_divorcio_convivencia = Column(Boolean, default=False)
    horas_redes_dia = Column(Float, nullable=False)
    actividad_madrugada = Column(Boolean, default=False)
    personas_apoyo_presencial = Column(Integer, nullable=False)
    relato_usuario = Column(Text, nullable=True)

    nlp_score_desesperanza = Column(Float, nullable=False)
    voz_pitch_std_hz = Column(Float, nullable=False)
    voz_ratio_pausas = Column(Float, nullable=False)
    voz_energia_rms = Column(Float, nullable=False)

    nivel_riesgo_predicho = Column(Integer, nullable=False)
    etiqueta_riesgo = Column(String(30), nullable=False)
    probabilidad_bajo = Column(Float, nullable=False)
    probabilidad_moderado = Column(Float, nullable=False)
    probabilidad_critico = Column(Float, nullable=False)