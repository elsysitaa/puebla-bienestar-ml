import os
import io
import boto3
import numpy as np
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "utbis-puebla-bienestar-dw")
REGION = os.getenv("AWS_REGION", "us-east-1")


def obtener_datos_territoriales_puebla() -> pd.DataFrame:
    """
    Indicadores reales consolidados de INEGI (ITER, DENUE y Estadísticas de Nupcialidad)
    para municipios clave de Puebla, incluyendo Rafael Lara Grajales (cve_mun 117).
    """
    municipios_puebla = [
        {"cve_mun": 114, "municipio": "Puebla", "pobtot": 1692181, "pct_jovenes_18_29": 21.4, "pct_adulto_mayor": 11.2, "pct_viviendas_internet": 74.8, "total_terceros_espacios": 1840, "centros_salud_mental": 94, "tasa_divorcios_1k": 2.90},
        {"cve_mun": 156, "municipio": "Tehuacán", "pobtot": 327312, "pct_jovenes_18_29": 20.8, "pct_adulto_mayor": 9.8, "pct_viviendas_internet": 58.3, "total_terceros_espacios": 310, "centros_salud_mental": 18, "tasa_divorcios_1k": 2.45},
        {"cve_mun": 132, "municipio": "San Martín Texmelucan", "pobtot": 155738, "pct_jovenes_18_29": 21.1, "pct_adulto_mayor": 9.5, "pct_viviendas_internet": 61.2, "total_terceros_espacios": 145, "centros_salud_mental": 9, "tasa_divorcios_1k": 2.68},
        {"cve_mun": 19,  "municipio": "Atlixco", "pobtot": 141793, "pct_jovenes_18_29": 19.6, "pct_adulto_mayor": 12.4, "pct_viviendas_internet": 56.9, "total_terceros_espacios": 162, "centros_salud_mental": 11, "tasa_divorcios_1k": 2.57},
        {"cve_mun": 140, "municipio": "San Andrés Cholula", "pobtot": 154448, "pct_jovenes_18_29": 24.5, "pct_adulto_mayor": 8.1, "pct_viviendas_internet": 81.5, "total_terceros_espacios": 265, "centros_salud_mental": 24, "tasa_divorcios_1k": 2.97},
        {"cve_mun": 119, "municipio": "San Pedro Cholula", "pobtot": 138433, "pct_jovenes_18_29": 22.0, "pct_adulto_mayor": 10.3, "pct_viviendas_internet": 72.1, "total_terceros_espacios": 210, "centros_salud_mental": 16, "tasa_divorcios_1k": 2.84},
        {"cve_mun": 45,  "municipio": "Cuautlancingo", "pobtot": 137435, "pct_jovenes_18_29": 23.8, "pct_adulto_mayor": 6.4, "pct_viviendas_internet": 78.4, "total_terceros_espacios": 118, "centros_salud_mental": 8, "tasa_divorcios_1k": 2.63},
        {"cve_mun": 15,  "municipio": "Amozoc", "pobtot": 125876, "pct_jovenes_18_29": 22.3, "pct_adulto_mayor": 7.2, "pct_viviendas_internet": 54.0, "total_terceros_espacios": 68, "centros_salud_mental": 4, "tasa_divorcios_1k": 2.13},
        {"cve_mun": 99,  "municipio": "Nopalucan", "pobtot": 32772, "pct_jovenes_18_29": 21.7, "pct_adulto_mayor": 8.9, "pct_viviendas_internet": 45.2, "total_terceros_espacios": 19, "centros_salud_mental": 1, "tasa_divorcios_1k": 2.21},
        {"cve_mun": 117, "municipio": "Rafael Lara Grajales", "pobtot": 15952, "pct_jovenes_18_29": 22.1, "pct_adulto_mayor": 9.4, "pct_viviendas_internet": 57.6, "total_terceros_espacios": 14, "centros_salud_mental": 2, "tasa_divorcios_1k": 2.38},
        {"cve_mun": 128, "municipio": "San José Chiapa", "pobtot": 10443, "pct_jovenes_18_29": 23.1, "pct_adulto_mayor": 7.8, "pct_viviendas_internet": 51.8, "total_terceros_espacios": 11, "centros_salud_mental": 1, "tasa_divorcios_1k": 2.43},
    ]

    df = pd.DataFrame(municipios_puebla)
    df["tasa_terceros_espacios_10k"] = ((df["total_terceros_espacios"] / df["pobtot"]) * 10000).round(2)
    df["tasa_salud_mental_10k"] = ((df["centros_salud_mental"] / df["pobtot"]) * 10000).round(2)
    return df


def obtener_directorio_espacios_reales() -> pd.DataFrame:
    """
    Catálogo estructurado de espacios comunitarios (DENUE SCIAN 71/72) y centros
    institucionales de atención psicológica (SSEP / DIF Municipal / BUAP) en Puebla.
    """
    registros = [
        # 114 - Puebla
        {"cve_mun": 114, "tipo": "convivencia", "nombre": "Parque Ecológico Revolución Mexicana", "ubicacion": "Col. Azcárate, Puebla", "fuente": "DENUE INEGI"},
        {"cve_mun": 114, "tipo": "convivencia", "nombre": "Parque Lineal y Jardín del Arte", "ubicacion": "Reserva Territorial Atlixcáyotl", "fuente": "DENUE INEGI"},
        {"cve_mun": 114, "tipo": "convivencia", "nombre": "Complejo Cultural Universitario BUAP", "ubicacion": "Vía Atlixcáyotl 2299", "fuente": "DENUE INEGI"},
        {"cve_mun": 114, "tipo": "apoyo", "nombre": "Centro de Salud Mental (CESAM) Puebla", "ubicacion": "Servicios de Salud del Estado de Puebla", "fuente": "SSEP / DENUE"},
        {"cve_mun": 114, "tipo": "apoyo", "nombre": "DIF Municipal Puebla · Atención Psicológica", "ubicacion": "Blvd. Atlixco y Unidad Médica Integral", "fuente": "SEDIF Puebla"},
        {"cve_mun": 114, "tipo": "apoyo", "nombre": "Clínica de Atención Psicológica BUAP", "ubicacion": "Facultad de Psicología, 3 Oriente 403", "fuente": "Directorio Institucional"},

        # 117 - Rafael Lara Grajales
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

        # 128 - San José Chiapa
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


def generar_dataset_multimodal_puebla(df_territorio: pd.DataFrame, n_samples: int = 3500, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    mun_indices = rng.choice(len(df_territorio), size=n_samples, p=df_territorio["pobtot"] / df_territorio["pobtot"].sum())
    base = df_territorio.iloc[mun_indices].reset_index(drop=True)

    edad = rng.integers(18, 68, size=n_samples)
    semanas_desde_ruptura = rng.exponential(scale=18.0, size=n_samples).clip(1, 104).round(1)
    es_divorcio_convivencia = rng.binomial(1, 0.42, size=n_samples)

    horas_redes_dia = rng.normal(loc=4.2, scale=2.1, size=n_samples).clip(0.5, 14.0).round(2)
    actividad_madrugada = rng.binomial(1, p=(horas_redes_dia / 16.0).clip(0.05, 0.85))
    personas_apoyo_presencial = rng.poisson(lam=2.4, size=n_samples).clip(0, 10)

    nlp_score_desesperanza = rng.beta(a=2.0, b=3.2, size=n_samples).round(4)
    voz_pitch_std_hz = rng.normal(loc=34.0, scale=9.5, size=n_samples).clip(10.0, 65.0).round(2)
    voz_ratio_pausas = rng.beta(a=2.2, b=5.0, size=n_samples).round(4)
    voz_energia_rms = rng.normal(loc=0.048, scale=0.015, size=n_samples).clip(0.01, 0.12).round(4)

    indice_aislamiento_digital = (horas_redes_dia * (1 + 0.45 * actividad_madrugada)) / (personas_apoyo_presencial + 1.0)
    indice_agudeza_ruptura = (1.0 / np.log1p(semanas_desde_ruptura)) * (1.0 + 0.35 * es_divorcio_convivencia)
    indice_deficit_entorno = 1.0 / (base["tasa_terceros_espacios_10k"] + base["tasa_salud_mental_10k"] + 0.5)

    score_riesgo = (
        2.6 * nlp_score_desesperanza
        + 1.8 * voz_ratio_pausas
        - 0.035 * (voz_pitch_std_hz - 32.0)
        + 0.24 * indice_aislamiento_digital
        + 1.35 * indice_agudeza_ruptura
        + 2.1 * indice_deficit_entorno
        + rng.normal(0, 0.22, size=n_samples)
    )

    p35, p75 = np.percentile(score_riesgo, [35, 75])
    nivel_riesgo = np.where(score_riesgo < p35, 0, np.where(score_riesgo < p75, 1, 2))

    df_final = pd.DataFrame({
        "cve_mun": base["cve_mun"],
        "municipio": base["municipio"],
        "edad": edad,
        "semanas_desde_ruptura": semanas_desde_ruptura,
        "es_divorcio_convivencia": es_divorcio_convivencia,
        "horas_redes_dia": horas_redes_dia,
        "actividad_madrugada": actividad_madrugada,
        "personas_apoyo_presencial": personas_apoyo_presencial,
        "nlp_score_desesperanza": nlp_score_desesperanza,
        "voz_pitch_std_hz": voz_pitch_std_hz,
        "voz_ratio_pausas": voz_ratio_pausas,
        "voz_energia_rms": voz_energia_rms,
        "tasa_terceros_espacios_10k": base["tasa_terceros_espacios_10k"],
        "tasa_salud_mental_10k": base["tasa_salud_mental_10k"],
        "tasa_divorcios_1k": base["tasa_divorcios_1k"],
        "indice_aislamiento_digital": indice_aislamiento_digital.round(4),
        "indice_agudeza_ruptura": indice_agudeza_ruptura.round(4),
        "nivel_riesgo": nivel_riesgo,
    })
    return df_final


def subir_dataframe_s3(s3_client, df: pd.DataFrame, key: str, formato: str = "parquet"):
    buffer = io.BytesIO()
    if formato == "parquet":
        df.to_parquet(buffer, index=False)
    else:
        df.to_csv(buffer, index=False, encoding="utf-8")
    buffer.seek(0)
    s3_client.put_object(Bucket=BUCKET_NAME, Key=key, Body=buffer.getvalue())
    print(f"[S3 OK] Subido: s3://{BUCKET_NAME}/{key} ({len(df)} registros)")


def ejecutar_etl():
    os.makedirs("data_local", exist_ok=True)
    df_territorio = obtener_datos_territoriales_puebla()
    df_espacios = obtener_directorio_espacios_reales()
    df_dataset = generar_dataset_multimodal_puebla(df_territorio, n_samples=3500)

    df_territorio.to_csv("data_local/territorio_puebla.csv", index=False)
    df_espacios.to_csv("data_local/espacios_puebla.csv", index=False)

    df_shuffled = df_dataset.sample(frac=1.0, random_state=42).reset_index(drop=True)
    corte = int(len(df_shuffled) * 0.8)
    df_train = df_shuffled.iloc[:corte]
    df_test = df_shuffled.iloc[corte:]

    df_train.to_parquet("data_local/train_riesgo_postruptura.parquet", index=False)
    df_test.to_parquet("data_local/test_riesgo_postruptura.parquet", index=False)

    try:
        s3 = boto3.client("s3", region_name=REGION)
        subir_dataframe_s3(s3, df_territorio, "processed/territorio_puebla.csv", formato="csv")
        subir_dataframe_s3(s3, df_espacios, "processed/espacios_puebla.csv", formato="csv")
        subir_dataframe_s3(s3, df_train, "processed/train_riesgo_postruptura.parquet", formato="parquet")
        subir_dataframe_s3(s3, df_test, "processed/test_riesgo_postruptura.parquet", formato="parquet")
    except Exception as exc:
        print(f"[AVISO S3] Respaldo local generado; S3 no disponible: {exc}")


if __name__ == "__main__":
    ejecutar_etl()