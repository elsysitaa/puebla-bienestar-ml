from typing import Dict, List, Optional  # Estructuras de tipado estático para colecciones JSON
from pydantic import BaseModel, Field  # BaseModel valida y serializa datos en tiempo de ejecución


# Esquema de salida para el endpoint GET /api/municipios
class MunicipioOut(BaseModel):
    cve_mun: int  # Clave geoestadística INEGI
    municipio: str  # Nombre oficial del municipio
    pobtot: int  # Población total
    tasa_terceros_espacios_10k: float  # Espacios comunitarios por cada 10,000 hab.
    tasa_salud_mental_10k: float  # Centros psicológicos por cada 10,000 hab.
    tasa_divorcios_1k: float  # Tasa de divorcios por cada 1,000 hab.

    class Config:
        # Permite leer atributos directamente desde objetos ORM de SQLAlchemy (antes orm_mode = True)
        from_attributes = True


# Esquema de salida para el endpoint GET /api/municipios/{cve_mun}/lugares
class EspacioOut(BaseModel):
    id: int  # Identificador único del lugar en la base de datos
    cve_mun: int  # Clave del municipio al que pertenece
    tipo: str  # Categoría: "convivencia" o "apoyo"
    nombre: str  # Nombre del parque, centro cultural o unidad DIF/SSEP
    ubicacion: str  # Dirección o colonia
    fuente: str  # Fuente oficial (DENUE INEGI, SEDIF, SSEP)

    class Config:
        from_attributes = True  # Habilita conversión directa desde modelos SQLAlchemy


# Esquema de salida estructurado para la respuesta de POST /api/evaluar-riesgo
class PrediccionOut(BaseModel):
    id_evaluacion: int  # Folio generado en PostgreSQL/SQLite para seguimiento
    municipio: str  # Nombre del municipio evaluado
    nivel_riesgo_id: int  # Clase predicha: 0 (Bajo), 1 (Moderado) o 2 (Crítico)
    nivel_riesgo_etiqueta: str  # Etiqueta textual correspondiente al nivel de riesgo
    probabilidades: Dict[str, float]  # Distribución porcentual ej. {"Bajo": 12.5, "Moderado": 75.0, "Crítico": 12.5}
    biomarcadores: Dict[str, float]  # Métricas extraídas de texto (NLP) y audio (pitch, pausas, energía RMS)
    recomendaciones_inmediatas: List[str]  # Lista con la orientación personalizada generada por IA