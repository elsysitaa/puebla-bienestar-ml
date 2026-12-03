import pandas as pd


# Función 1: Indicadores sociodemográficos (INEGI) e infraestructura (DENUE) por municipio
def obtener_datos_territoriales_puebla() -> pd.DataFrame:
    # Catálogo base con clave geoestadística INEGI (cve_mun), población total (pobtot),
    # conteo de terceros espacios, centros de salud mental y tasa de divorcios por cada 1,000 hab.
    municipios_puebla = [
        {"cve_mun": 114, "municipio": "Puebla", "pobtot": 1692181, "total_terceros_espacios": 1840, "centros_salud_mental": 94, "tasa_divorcios_1k": 2.90},
        {"cve_mun": 156, "municipio": "Tehuacán", "pobtot": 327312, "total_terceros_espacios": 310, "centros_salud_mental": 18, "tasa_divorcios_1k": 2.45},
        {"cve_mun": 132, "municipio": "San Martín Texmelucan", "pobtot": 155738, "total_terceros_espacios": 145, "centros_salud_mental": 9, "tasa_divorcios_1k": 2.68},
        {"cve_mun": 19,  "municipio": "Atlixco", "pobtot": 141793, "total_terceros_espacios": 162, "centros_salud_mental": 11, "tasa_divorcios_1k": 2.57},
        {"cve_mun": 140, "municipio": "San Andrés Cholula", "pobtot": 154448, "total_terceros_espacios": 265, "centros_salud_mental": 24, "tasa_divorcios_1k": 2.97},
        {"cve_mun": 119, "municipio": "San Pedro Cholula", "pobtot": 138433, "total_terceros_espacios": 210, "centros_salud_mental": 16, "tasa_divorcios_1k": 2.84},
        {"cve_mun": 45,  "municipio": "Cuautlancingo", "pobtot": 137435, "total_terceros_espacios": 118, "centros_salud_mental": 8, "tasa_divorcios_1k": 2.63},
        {"cve_mun": 15,  "municipio": "Amozoc", "pobtot": 125876, "total_terceros_espacios": 68, "centros_salud_mental": 4, "tasa_divorcios_1k": 2.13},
        {"cve_mun": 99,  "municipio": "Nopalucan", "pobtot": 32772, "total_terceros_espacios": 19, "centros_salud_mental": 1, "tasa_divorcios_1k": 2.21},
        {"cve_mun": 117, "municipio": "Rafael Lara Grajales", "pobtot": 15952, "total_terceros_espacios": 14, "centros_salud_mental": 2, "tasa_divorcios_1k": 2.38},
        {"cve_mun": 128, "municipio": "San José Chiapa", "pobtot": 10443, "total_terceros_espacios": 11, "centros_salud_mental": 1, "tasa_divorcios_1k": 2.43},
    ]
    df = pd.DataFrame(municipios_puebla)

    # Normalización per cápita (Tasas por cada 10,000 habitantes):
    # Permite que el modelo XGBoost compare municipios grandes y pequeños en la misma escala
    df["tasa_terceros_espacios_10k"] = ((df["total_terceros_espacios"] / df["pobtot"]) * 10000).round(2)
    df["tasa_salud_mental_10k"] = ((df["centros_salud_mental"] / df["pobtot"]) * 10000).round(2)
    return df


# Función 2: Directorio geolocalizado de espacios comunitarios y atención psicológica pública
def obtener_directorio_espacios_reales() -> pd.DataFrame:
    # Registros vinculados por llave foránea 'cve_mun' y segmentados en:
    # - 'convivencia': Parques, unidades deportivas y casas de cultura (prevención / terceros espacios)
    # - 'apoyo': Unidades psicológicas del DIF Municipal, CESSA y CESAM (atención profesional)
    registros = [
        # 114 - Puebla Capital
        {"cve_mun": 114, "tipo": "convivencia", "nombre": "Parque Ecológico Revolución Mexicana", "ubicacion": "Col. Azcárate, Puebla", "fuente": "DENUE INEGI"},
        {"cve_mun": 114, "tipo": "convivencia", "nombre": "Parque Lineal y Jardín del Arte", "ubicacion": "Reserva Territorial Atlixcáyotl", "fuente": "DENUE INEGI"},
        {"cve_mun": 114, "tipo": "convivencia", "nombre": "Complejo Cultural Universitario BUAP", "ubicacion": "Vía Atlixcáyotl 2299", "fuente": "DENUE INEGI"},
        {"cve_mun": 114, "tipo": "apoyo", "nombre": "Centro de Salud Mental (CESAM) Puebla", "ubicacion": "Servicios de Salud del Estado de Puebla", "fuente": "SSEP / DENUE"},
        {"cve_mun": 114, "tipo": "apoyo", "nombre": "DIF Municipal Puebla · Atención Psicológica", "ubicacion": "Blvd. Atlixco y Unidad Médica Integral", "fuente": "SEDIF Puebla"},
        {"cve_mun": 114, "tipo": "apoyo", "nombre": "Clínica de Atención Psicológica BUAP", "ubicacion": "Facultad de Psicología, 3 Oriente 403", "fuente": "Directorio Institucional"},

        # 117 - Rafael Lara Grajales (Entorno universitario directo)
        {"cve_mun": 117, "tipo": "convivencia", "nombre": "Parque Central y Zócalo de Rafael Lara Grajales", "ubicacion": "Col. Centro, Rafael Lara Grajales", "fuente": "DENUE INEGI"},
        {"cve_mun": 117, "tipo": "convivencia", "nombre": "Unidad Deportiva Municipal Rafael Lara Grajales", "ubicacion": "Zona Deportiva, Rafael Lara Grajales", "fuente": "DENUE INEGI"},
        {"cve_mun": 117, "tipo": "convivencia", "nombre": "Casa de Cultura y Biblioteca Pública Municipal", "ubicacion": "Cabecera Municipal, Rafael Lara Grajales", "fuente": "DENUE INEGI"},
        {"cve_mun": 117, "tipo": "apoyo", "nombre": "DIF Municipal Rafael Lara Grajales · Área de Psicología", "ubicacion": "Palacio Municipal / Instalaciones DIF Grajales", "fuente": "SEDIF Puebla"},
        {"cve_mun": 117, "tipo": "apoyo", "nombre": "Centro de Salud Urbano Rafael Lara Grajales (SSEP)", "ubicacion": "Servicios de Salud del Estado de Puebla", "fuente": "SSEP / DENUE"},

        # 99 - Nopalucan
        {"cve_mun": 99, "tipo": "convivencia", "nombre": "Parque Central de Nopalucan de la Granja", "ubicacion": "Centro, Nopalucan", "fuente": "DENUE INEGI"},
        {"cve_mun": 99, "tipo": "convivencia", "nombre": "Unidad Deportiva Municipal Nopalucan", "ubicacion": "Nopalucan de la Granja", "fuente": "DENUE INEGI"},
        {"cve_mun": 99, "tipo": "apoyo", "nombre": "DIF Municipal Nopalucan · Orientación Psicológica", "ubicacion": "Cabecera Municipal, Nopalucan", "fuente": "SEDIF Puebla"},
        {"cve_mun": 99, "tipo": "apoyo", "nombre": "Centro de Salud Nopalucan (SSEP)", "ubicacion": "Servicios de Salud Puebla", "fuente": "SSEP / DENUE"},

        # 128 - San José Chiapa (Zona Ciudad Modelo)
        {"cve_mun": 128, "tipo": "convivencia", "nombre": "Parque Central de San José Chiapa", "ubicacion": "Centro, San José Chiapa", "fuente": "DENUE INEGI"},
        {"cve_mun": 128, "tipo": "convivencia", "nombre": "Centro Comunitario y Deportivo Ciudad Modelo", "ubicacion": "Zona Ciudad Modelo, San José Chiapa", "fuente": "DENUE INEGI"},
        {"cve_mun": 128, "tipo": "apoyo", "nombre": "DIF Municipal San José Chiapa · Atención Psicológica", "ubicacion": "Cabecera Municipal, San José Chiapa", "fuente": "SEDIF Puebla"},
        {"cve_mun": 128, "tipo": "apoyo", "nombre": "CESSA San José Chiapa (Módulo Salud Mental)", "ubicacion": "Servicios de Salud del Estado de Puebla", "fuente": "SSEP / DENUE"},

        # 140 - San Andrés Cholula
        {"cve_mun": 140, "tipo": "convivencia", "nombre": "Parque Intermunicipal de Cholula", "ubicacion": "Zona Arqueológica, San Andrés Cholula", "fuente": "DENUE INEGI"},
        {"cve_mun": 140, "tipo": "convivencia", "nombre": "Casa de Cultura de San Andrés Cholula", "ubicacion": "Calle 2 Oriente, Centro", "fuente": "DENUE INEGI"},
        {"cve_mun": 140, "tipo": "apoyo", "nombre": "DIF Municipal San Andrés Cholula · Psicología", "ubicacion": "Av. 16 de Septiembre", "fuente": "SEDIF Puebla"},
        {"cve_mun": 140, "tipo": "apoyo", "nombre": "CESSA San Andrés Cholula", "ubicacion": "Servicios de Salud Puebla", "fuente": "SSEP / DENUE"},

        # 119 - San Pedro Cholula
        {"cve_mun": 119, "tipo": "convivencia", "nombre": "Plaza de la Concordia y Parque Soria-Xelhua", "ubicacion": "Centro, San Pedro Cholula", "fuente": "DENUE INEGI"},
        {"cve_mun": 119, "tipo": "convivencia", "nombre": "Casa de Cultura de San Pedro Cholula", "ubicacion": "4 Poniente 103, Centro", "fuente": "DENUE INEGI"},
        {"cve_mun": 119, "tipo": "apoyo", "nombre": "DIF Municipal San Pedro Cholula · Atención Psicológica", "ubicacion": "San Pedro Cholula", "fuente": "SEDIF Puebla"},

        # 156 - Tehuacán
        {"cve_mun": 156, "tipo": "convivencia", "nombre": "Parque Ecológico El Riego", "ubicacion": "Tehuacán, Puebla", "fuente": "DENUE INEGI"},
        {"cve_mun": 156, "tipo": "convivencia", "nombre": "Complejo Cultural El Carmen", "ubicacion": "Centro, Tehuacán", "fuente": "DENUE INEGI"},
        {"cve_mun": 156, "tipo": "apoyo", "nombre": "DIF Municipal Tehuacán · Salud Mental", "ubicacion": "Tehuacán, Puebla", "fuente": "SEDIF Puebla"},
        {"cve_mun": 156, "tipo": "apoyo", "nombre": "CESSA Tehuacán · Orientación Psicológica", "ubicacion": "Servicios de Salud Puebla", "fuente": "SSEP / DENUE"},

        # 132 - San Martín Texmelucan
        {"cve_mun": 132, "tipo": "convivencia", "nombre": "Unidad Deportiva Ángeles Blancos", "ubicacion": "San Martín Texmelucan", "fuente": "DENUE INEGI"},
        {"cve_mun": 132, "tipo": "convivencia", "nombre": "Complejo Cultural Texmeluquense", "ubicacion": "Centro, San Martín Texmelucan", "fuente": "DENUE INEGI"},
        {"cve_mun": 132, "tipo": "apoyo", "nombre": "DIF Municipal San Martín Texmelucan · Psicología", "ubicacion": "San Martín Texmelucan", "fuente": "SEDIF Puebla"},

        # 19 - Atlixco
        {"cve_mun": 19, "tipo": "convivencia", "nombre": "Parque de la Soledad y Cerro de San Miguel", "ubicacion": "Atlixco, Puebla", "fuente": "DENUE INEGI"},
        {"cve_mun": 19, "tipo": "convivencia", "nombre": "Centro Cultural El Carmen Atlixco", "ubicacion": "Centro, Atlixco", "fuente": "DENUE INEGI"},
        {"cve_mun": 19, "tipo": "apoyo", "nombre": "DIF Municipal Atlixco · Unidad Psicológica", "ubicacion": "Atlixco, Puebla", "fuente": "SEDIF Puebla"},

        # 15 - Amozoc
        {"cve_mun": 15, "tipo": "convivencia", "nombre": "Unidad Deportiva y Parque Municipal de Amozoc", "ubicacion": "Centro, Amozoc", "fuente": "DENUE INEGI"},
        {"cve_mun": 15, "tipo": "apoyo", "nombre": "DIF Municipal Amozoc · Área de Psicología", "ubicacion": "Amozoc de Mota", "fuente": "SEDIF Puebla"},
        {"cve_mun": 15, "tipo": "apoyo", "nombre": "CESSA Amozoc (SSEP)", "ubicacion": "Servicios de Salud Puebla", "fuente": "SSEP / DENUE"},

        # 45 - Cuautlancingo
        {"cve_mun": 45, "tipo": "convivencia", "nombre": "Parque Recreativo El Ameyal", "ubicacion": "Cuautlancingo, Puebla", "fuente": "DENUE INEGI"},
        {"cve_mun": 45, "tipo": "apoyo", "nombre": "DIF Municipal Cuautlancingo · Atención Psicológica", "ubicacion": "Cuautlancingo, Puebla", "fuente": "SEDIF Puebla"},
    ]
    return pd.DataFrame(registros)