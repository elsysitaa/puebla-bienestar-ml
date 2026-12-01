from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class MunicipioOut(BaseModel):
    cve_mun: int
    municipio: str
    pobtot: int
    tasa_terceros_espacios_10k: float
    tasa_salud_mental_10k: float
    tasa_divorcios_1k: float

    class Config:
        from_attributes = True


class EspacioOut(BaseModel):
    id: int
    cve_mun: int
    tipo: str
    nombre: str
    ubicacion: str
    fuente: str

    class Config:
        from_attributes = True


class PrediccionOut(BaseModel):
    id_evaluacion: int
    municipio: str
    nivel_riesgo_id: int
    nivel_riesgo_etiqueta: str
    probabilidades: Dict[str, float]
    biomarcadores: Dict[str, float]
    recomendaciones_inmediatas: List[str]