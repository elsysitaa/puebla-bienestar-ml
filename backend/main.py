import os
import re  # Expresiones regulares para limpiar signos y detectar palabras clave
from datetime import datetime
from zoneinfo import ZoneInfo  # Zona horaria oficial (evita desfases UTC del servidor AWS)
import json
import tempfile  # Archivos temporales en disco para procesar audio de forma segura
from contextlib import asynccontextmanager  # Manejo de eventos de inicio/cierre de FastAPI
from typing import Dict, List, Optional  # Tipado estático para validación de datos

import joblib  # Deserializa el modelo XGBoost entrenado
import librosa  # Procesamiento digital de señales de audio (DSP)
import numpy as np
import pandas as pd
from dotenv import load_dotenv  # Carga secretos (.env) sin exponer credenciales en el código
from fastapi import FastAPI, Depends, UploadFile, File, Form, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware  # Permite peticiones entre distintos puertos/orígenes
from google import genai  # SDK oficial de Google Gemini
from sqlalchemy.orm import Session  # Sesión transaccional de base de datos

from backend.database import engine, get_db, Base
from backend.models import MunicipioPuebla, EspacioMunicipal, EvaluacionRiesgo
from backend.schemas import MunicipioOut, EspacioOut, PrediccionOut
from backend.catalogos import (
    obtener_datos_territoriales_puebla,
    obtener_directorio_espacios_reales,
)

load_dotenv()  # Lee GEMINI_API_KEY y DATABASE_URL desde .env

# Crea automáticamente las tablas en PostgreSQL o SQLite si aún no existen
Base.metadata.create_all(bind=engine)

MODELO_PATH = "artefactos_ml/modelo_riesgo_puebla.joblib"
METRICAS_PATH = "artefactos_ml/metricas_evaluacion.json"

# Carga única en RAM al iniciar la API (evita leer disco en cada petición de usuario)
bundle_ml = joblib.load(MODELO_PATH)
modelo_clasificador = bundle_ml["modelo"]      # Instancia XGBClassifier entrenada
columnas_features = bundle_ml["features"]      # Lista ordenada de las 15 variables
etiquetas_clases = bundle_ml["clases"]         # Diccionario {0: "Bajo", 1: "Moderado", 2: "Crítico"}

# Limpia comillas o espacios accidentales de la API Key antes de inicializar Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")
cliente_ia = (
    genai.Client(api_key=GEMINI_API_KEY, http_options={"api_version": "v1beta"})
    if GEMINI_API_KEY
    else None
)

_MODELOS_CACHED: List[str] = []  # Caché en memoria para no consultar la lista de modelos en cada turno


# Descubre automáticamente modelos Gemini vigentes y filtra versiones obsoletas o especializadas
def obtener_modelos_disponibles_api() -> List[str]:
    global _MODELOS_CACHED
    if _MODELOS_CACHED:  # Si ya se consultaron, devuelve la caché al instante
        return _MODELOS_CACHED

    modelos_api: List[str] = []
    if cliente_ia:
        try:
            for m in cliente_ia.models.list():
                nombre = getattr(m, "name", "") or ""
                nombre_limpio = nombre.replace("models/", "")
                acciones = getattr(m, "supported_actions", []) or []
                es_obsoleto = any(v in nombre_limpio for v in ("1.0", "1.5", "2.0", "2.5"))
                es_especializado = any(
                    x in nombre_limpio
                    for x in ("embedding", "imagen", "veo", "tts", "audio", "robotics", "computer-use", "deep-research")
                )
                # Filtra solo modelos conversacionales activos con soporte de generateContent
                if (
                    "generateContent" in acciones
                    and "gemini" in nombre_limpio
                    and not es_obsoleto
                    and not es_especializado
                    and nombre_limpio not in modelos_api
                ):
                    modelos_api.append(nombre_limpio)
        except Exception as e:
            print(f"[AVISO LISTAR MODELOS]: {e}")

    # Prioriza variantes 'flash' por su menor latencia de respuesta en tiempo real
    modelos_flash = [m for m in modelos_api if "flash" in m]
    otros_modelos = [m for m in modelos_api if "flash" not in m]
    ordenados = modelos_flash + otros_modelos

    _MODELOS_CACHED = ordenados[:3] if ordenados else ["gemini-3.8-flash", "gemini-flash-latest"]
    print(f"[MODELOS GEMINI ACTIVOS EN TU CUENTA]: {_MODELOS_CACHED}")
    return _MODELOS_CACHED


# Patrón Fallback: intenta con hasta 3 modelos en cascada si alguno falla o se satura
def llamar_gemini_con_respaldo(contents, config=None) -> str:
    ultimo_error = None
    for nombre_modelo in obtener_modelos_disponibles_api():
        try:
            kwargs = {"model": nombre_modelo, "contents": contents}
            if config:
                kwargs["config"] = config
            resp = cliente_ia.models.generate_content(**kwargs)
            texto = (resp.text or "").strip()
            if texto:
                return texto
        except Exception as e:
            ultimo_error = e
            print(f"[AVISO GEMINI {nombre_modelo}]: {e}")
            continue  # Pasa al siguiente modelo de respaldo
    raise ultimo_error if ultimo_error else RuntimeError("Ningún modelo respondió.")


# Redacta una recomendación breve y empática combinando el riesgo ML con lugares reales del municipio
def generar_orientacion_ia(
    municipio: str,
    nivel_riesgo: str,
    semanas_ruptura: float,
    horas_redes: float,
    madrugada: bool,
    apoyo_presencial: int,
    relato: str,
    lugares_nombres: List[str],
) -> str:
    # Plantillas deterministas de seguridad: garantizan respuesta útil si Gemini no está disponible
    if nivel_riesgo == "Bajo":
        respaldo = (
            f"Tus indicadores reflejan un buen equilibrio emocional y redes de apoyo activas en {municipio}. "
            "Mantener tus rutinas presenciales y espacios de convivencia fortalecerá tu bienestar."
        )
    elif nivel_riesgo == "Moderado":
        detalle_habito = (
            "reducir gradualmente el uso nocturno de pantalla"
            if (madrugada or horas_redes > 4)
            else "mantener contacto cercano con tus personas de confianza"
        )
        respaldo = (
            f"Es natural atravesar momentos de ajuste tras {int(semanas_ruptura)} semanas de una ruptura. "
            f"Te sugerimos {detalle_habito} y aprovechar los espacios comunitarios disponibles en {municipio}."
        )
    else:
        respaldo = (
            f"Lo que estás sintiendo importa mucho y no tienes que cargarlo en soledad. "
            f"Por favor comunícate ahora mismo de forma gratuita y confidencial a la Línea de la Vida (800 911 2000, disponible 24/7) "
            f"o acércate a los servicios de atención psicológica en {municipio} donde un especialista puede escucharte y acompañarte hoy."
        )

    if not cliente_ia:
        return respaldo

    lugares_txt = (
        ", ".join(lugares_nombres[:3])
        if lugares_nombres
        else f"centros comunitarios de {municipio}"
    )
    # Prompt acotado: evita diagnósticos clínicos y obliga a citar lugares reales de la BD
    prompt = f"""
    Eres un orientador empático y respetuoso de bienestar comunitario en {municipio}, Puebla, México.
    Un modelo predictivo estimó un nivel de riesgo de aislamiento post-ruptura: {nivel_riesgo}.
    Contexto del usuario:
- Tiempo desde la ruptura: {semanas_ruptura} semanas.
- Uso de redes sociales: {horas_redes} horas/día (actividad de madrugada: {"sí" if madrugada else "no"}).
- Personas de apoyo presencial: {apoyo_presencial}.
- Relato personal: "{relato or 'No proporcionó texto adicional'}".
- Espacios reales disponibles en su municipio: {lugares_txt}.

    Redacta un mensaje breve (máximo 3 oraciones, tono humano, cálido, sin diagnosticar clínicamente ni sonar robótico) que:
1. Valide cómo se siente según su relato o situación.
2. Le dé una recomendación práctica acorde a sus hábitos reales (solo menciona descanso nocturno si tiene actividad de madrugada o >4h en redes).
3. Le invite a acercarse a uno de los espacios reales de su municipio (y brinde explícitamente la Línea de la Vida 800 911 2000 gratuita 24/7 si el nivel es Crítico).
    """
    try:
        texto = llamar_gemini_con_respaldo(contents=prompt)
        return texto if texto else respaldo
    except Exception as e:
        print(f"[ERROR GEMINI ORIENTACION]: {e}")
        return respaldo


# Lista negra de frases de alarma inmediata (detección determinista en 0 milisegundos)
FRASES_CRISIS_CRITICA = (
    "quitarme la vida",
    "no quiero vivir",
    "ya no quiero vivir",
    "sin ganas de estar aqui",
    "sin ganas de estar aquí",
    "no vale la pena vivir",
    "hacerme dano",
    "hacerme daño",
    "suicid",
    "morirme",
    "desaparecer para siempre",
)


def detectar_crisis_explicita(texto: str) -> bool:
    if not texto:
        return False
    # Elimina puntuación conservando acentos y 'ñ' antes de buscar coincidencias
    t_norm = re.sub(r"[^\w\sáéíóúüñ]", " ", texto.lower())
    return any(frase in t_norm for frase in FRASES_CRISIS_CRITICA)


# Analizador léxico local (respaldo offline): pondera palabras de vulnerabilidad vs. factores protectores
def calcular_score_nlp(texto: str) -> float:
    if not texto or not texto.strip():
        return 0.35  # Valor neutro si no escribió texto
    if detectar_crisis_explicita(texto):
        return 0.98

    t = re.sub(r"[^\w\sáéíóúüñ]", " ", texto.lower())
    palabras_riesgo = {
        "solo": 0.16, "sola": 0.16, "vacio": 0.18, "vacío": 0.18,
        "dormir": 0.14, "insomnio": 0.18, "madrugada": 0.15, "cansado": 0.14,
        "cansada": 0.14, "llorar": 0.17, "llorando": 0.17, "extraño": 0.14,
        "culpa": 0.16, "nadie": 0.18, "aislado": 0.18, "aislada": 0.18,
        "triste": 0.15, "dolor": 0.15, "angustia": 0.18, "ansiedad": 0.16,
        "ganas": 0.14, "agotado": 0.16, "agotada": 0.16, "desesperado": 0.20,
        "desesperada": 0.20, "morir": 0.35, "acabarlo": 0.30,
    }
    palabras_protectoras = {
        "caminar": -0.10, "amigos": -0.12, "familia": -0.12, "terapia": -0.14,
        "tranquilo": -0.12, "tranquila": -0.12, "apoyo": -0.11, "avanzar": -0.11,
        "mejor": -0.10, "bien": -0.09, "calma": -0.10, "ejercicio": -0.10,
    }
    score = 0.25  # Línea base emocional
    for palabra, peso in palabras_riesgo.items():
        if palabra in t:
            score += peso
    for palabra, peso in palabras_protectoras.items():
        if palabra in t:
            score += peso
    # Acota el puntaje estrictamente entre 0.05 y 0.99 (rango esperado por XGBoost)
    return round(float(np.clip(score, 0.05, 0.99)), 4)


# Pipeline NLP híbrido: 1) Regla crítica -> 2) Comprensión contextual con Gemini -> 3) Léxico local
def analizar_relato_con_ia(texto: str) -> Dict[str, object]:
    if detectar_crisis_explicita(texto):
        return {"score": 0.98, "crisis": True}

    if not texto or not texto.strip():
        return {"score": 0.35, "crisis": False}

    if cliente_ia:
        # Pide salida estructurada en JSON (temperature=0.1 para respuestas consistentes y deterministas)
        prompt_eval = f"""
        Analiza el contexto emocional del siguiente relato de una persona tras una ruptura amorosa en México.
        Evalúa el sentido completo de las oraciones (incluyendo negaciones, metáforas, aislamiento o ideación de daño)
        y responde ÚNICAMENTE con un objeto JSON válido con estas dos claves:
        {{"score_desesperanza": <float entre 0.05 y 0.99>, "crisis_suicida": <true o false>}}

        Escala de referencia para score_desesperanza:
- 0.05 a 0.30: calma, aceptación, redes de apoyo activas o negación de tristeza ("ya no me siento triste").
- 0.31 a 0.65: nostalgia o tristeza normal de duelo, cansancio moderado pero con estabilidad.
- 0.66 a 0.89: aislamiento marcado, insomnio, falta de apetito/energía, vacío intenso o desesperanza.
- 0.90 a 0.99 y crisis_suicida=true: cualquier señal directa o indirecta de no querer vivir o hacerse daño.

        Relato del usuario: "{texto}"
        """
        try:
            raw = llamar_gemini_con_respaldo(
                contents=prompt_eval,
                config={"response_mime_type": "application/json", "temperature": 0.1},
            )
            # Limpia posibles bloques markdown ```json antes de parsear
            raw_limpio = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
            data = json.loads(raw_limpio)
            score_ia = float(np.clip(float(data.get("score_desesperanza", 0.5)), 0.05, 0.99))
            crisis_ia = bool(data.get("crisis_suicida", False))
            if crisis_ia:
                score_ia = max(score_ia, 0.95)  # Garantiza coherencia entre bandera de crisis y score
            return {"score": round(score_ia, 4), "crisis": crisis_ia}
        except Exception as e:
            print(f"[AVISO NLP IA -> Respaldo léxico]: {e}")

    return {"score": calcular_score_nlp(texto), "crisis": False}


# Extracción de 3 biomarcadores acústicos en vivo usando Librosa
def extraer_biomarcadores_acusticos(ruta_audio: str) -> Dict[str, float]:
    try:
        # Carga audio mono a 16 kHz (estándar de voz) limitado a los primeros 10 segundos
        y, sr = librosa.load(ruta_audio, sr=16000, mono=True, duration=10.0)
        # Recorta silencios iniciales y finales por debajo de 28 dB
        y_trim, _ = librosa.effects.trim(y, top_db=28)
        # Si el audio efectivo dura menos de 0.4s, retorna valores neutros para no sesgar
        if len(y_trim) < sr * 0.4:
            return {"voz_pitch_std_hz": 32.0, "voz_ratio_pausas": 0.22, "voz_energia_rms": 0.045}

        # 1. Algoritmo YIN: estima frecuencia fundamental (F0) en el rango vocal humano (70-350 Hz)
        f0 = librosa.yin(y_trim, fmin=70, fmax=350, sr=sr)
        f0_valid = f0[(f0 > 75) & (f0 < 340)]  # Filtra errores de estimación fuera de rango
        pitch_std = float(np.std(f0_valid)) if len(f0_valid) > 5 else 30.0  # Desviación estándar = expresividad

        # 2. Detección de actividad de voz (VAD): mide proporción de pausas internas al hablar
        intervalos = librosa.effects.split(y_trim, top_db=26)
        muestras_activas = sum(end - start for start, end in intervalos)
        ratio_pausas = 1.0 - (muestras_activas / max(len(y_trim), 1))

        # 3. Energía RMS (Root Mean Square): mide intensidad o volumen promedio de la voz
        rms = librosa.feature.rms(y=y_trim)[0]
        energia_rms = float(np.mean(rms))

        return {
            "voz_pitch_std_hz": round(float(np.clip(pitch_std, 10.0, 65.0)), 2),
            "voz_ratio_pausas": round(float(np.clip(ratio_pausas, 0.05, 0.75)), 4),
            "voz_energia_rms": round(float(np.clip(energia_rms, 0.01, 0.15)), 4),
        }
    except Exception:
        return {"voz_pitch_std_hz": 32.0, "voz_ratio_pausas": 0.22, "voz_energia_rms": 0.045}


# Siembra inicial idempotente: inserta municipios y lugares solo si no existen en la BD
def poblar_catalogos_iniciales(db: Session):
    df_terr = obtener_datos_territoriales_puebla()
    for _, row in df_terr.iterrows():
        existe = db.query(MunicipioPuebla).filter_by(cve_mun=int(row["cve_mun"])).first()
        if not existe:
            db.add(MunicipioPuebla(
                cve_mun=int(row["cve_mun"]),
                municipio=row["municipio"],
                pobtot=int(row["pobtot"]),
                tasa_terceros_espacios_10k=float(row["tasa_terceros_espacios_10k"]),
                tasa_salud_mental_10k=float(row["tasa_salud_mental_10k"]),
                tasa_divorcios_1k=float(row["tasa_divorcios_1k"]),
            ))
    db.commit()

    if db.query(EspacioMunicipal).count() == 0:
        df_esp = obtener_directorio_espacios_reales()
        for _, row in df_esp.iterrows():
            db.add(EspacioMunicipal(
                cve_mun=int(row["cve_mun"]),
                tipo=row["tipo"],
                nombre=row["nombre"],
                ubicacion=row["ubicacion"],
                fuente=row["fuente"],
            ))
        db.commit()


# Lifespan: reemplaza los antiguos eventos @app.on_event("startup") para poblar catálogos al arrancar
@asynccontextmanager
async def lifespan(app: FastAPI):
    db = next(get_db())
    try:
        poblar_catalogos_iniciales(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="API Puebla Conecta · Prevención de Aislamiento Post-Ruptura",
    description="Backend multimodal (Voz + NLP Semántico IA + Contexto INEGI Puebla + IA Generativa) con XGBoost.",
    version="2.1.0",
    lifespan=lifespan,
)

# Habilita CORS para aceptar peticiones del frontend sin bloqueo de navegador
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {
        "estado": "activo",
        "modelo_activo": bundle_ml.get("nombre_modelo"),
        "motor_base_datos": engine.dialect.name,
        "ia_generativa_activa": bool(cliente_ia),
    }


@app.get("/api/municipios", response_model=List[MunicipioOut])
def listar_municipios(db: Session = Depends(get_db)):
    return db.query(MunicipioPuebla).order_by(MunicipioPuebla.municipio.asc()).all()


@app.get("/api/municipios/{cve_mun}/lugares", response_model=List[EspacioOut])
def listar_lugares_municipio(cve_mun: int, db: Session = Depends(get_db)):
    return db.query(EspacioMunicipal).filter(EspacioMunicipal.cve_mun == cve_mun).all()


@app.get("/api/metricas-modelo")
def obtener_metricas():
    if not os.path.exists(METRICAS_PATH):
        raise HTTPException(status_code=404, detail="Métricas no encontradas.")
    with open(METRICAS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# Endpoint principal: recibe formulario multiparte (campos + archivo binario de audio)
@app.post("/api/evaluar-riesgo", response_model=PrediccionOut)
async def evaluar_riesgo_postruptura(
    cve_mun: int = Form(...),
    edad: int = Form(...),
    semanas_desde_ruptura: float = Form(...),
    es_divorcio_convivencia: bool = Form(False),
    horas_redes_dia: float = Form(...),
    actividad_madrugada: bool = Form(False),
    personas_apoyo_presencial: int = Form(...),
    relato_usuario: Optional[str] = Form(""),
    audio_voz: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    # Consulta indicadores territoriales (INEGI/DENUE) del municipio seleccionado
    mun_obj = db.query(MunicipioPuebla).filter(MunicipioPuebla.cve_mun == cve_mun).first()
    if not mun_obj:
        raise HTTPException(status_code=404, detail="Municipio no encontrado en catálogo de Puebla.")

    analisis_nlp = analizar_relato_con_ia(relato_usuario or "")
    nlp_score = float(analisis_nlp["score"])
    es_crisis_detectada = bool(analisis_nlp["crisis"])

    # Guarda el audio en un archivo temporal, extrae métricas y lo borra en el bloque 'finally'
    audio_procesado = 0.0
    if audio_voz is not None and audio_voz.filename:
        sufijo = os.path.splitext(audio_voz.filename)[1] or ".wav"
        with tempfile.NamedTemporaryFile(delete=False, suffix=sufijo) as tmp:
            contenido = await audio_voz.read()
            tmp.write(contenido)
            tmp_path = tmp.name
        try:
            bio_voz = extraer_biomarcadores_acusticos(tmp_path)
            audio_procesado = 1.0
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)  # Garantiza que no queden audios privados almacenados en el servidor
    else:
        bio_voz = {"voz_pitch_std_hz": 32.0, "voz_ratio_pausas": 0.22, "voz_energia_rms": 0.045}

    # Feature Engineering en tiempo real: replica exactamente las fórmulas usadas en el entrenamiento
    div_int = 1 if es_divorcio_convivencia else 0
    mad_int = 1 if actividad_madrugada else 0
    indice_aislamiento_digital = (horas_redes_dia * (1 + 0.45 * mad_int)) / (personas_apoyo_presencial + 1.0)
    indice_agudeza_ruptura = (1.0 / float(np.log1p(semanas_desde_ruptura))) * (1.0 + 0.35 * div_int)

    # Reordena las columnas con [columnas_features] para evitar desalineación con XGBoost
    fila_modelo = pd.DataFrame([{
        "edad": edad,
        "semanas_desde_ruptura": semanas_desde_ruptura,
        "es_divorcio_convivencia": div_int,
        "horas_redes_dia": horas_redes_dia,
        "actividad_madrugada": mad_int,
        "personas_apoyo_presencial": personas_apoyo_presencial,
        "nlp_score_desesperanza": nlp_score,
        "voz_pitch_std_hz": bio_voz["voz_pitch_std_hz"],
        "voz_ratio_pausas": bio_voz["voz_ratio_pausas"],
        "voz_energia_rms": bio_voz["voz_energia_rms"],
        "tasa_terceros_espacios_10k": mun_obj.tasa_terceros_espacios_10k,
        "tasa_salud_mental_10k": mun_obj.tasa_salud_mental_10k,
        "tasa_divorcios_1k": mun_obj.tasa_divorcios_1k,
        "indice_aislamiento_digital": round(indice_aislamiento_digital, 4),
        "indice_agudeza_ruptura": round(indice_agudeza_ruptura, 4),
    }])[columnas_features]

    # Inferencia: obtiene clase ganadora (0, 1 o 2) y distribución de probabilidades
    clase_pred = int(modelo_clasificador.predict(fila_modelo)[0])
    probs = modelo_clasificador.predict_proba(fila_modelo)[0]

    # Guardrail clínico: sobrepone reglas de seguridad humana si hay ideación de crisis o aislamiento extremo
    if es_crisis_detectada or (nlp_score >= 0.85 and personas_apoyo_presencial == 0):
        clase_pred = 2
        probs = np.array([0.02, 0.08, 0.90])
    elif nlp_score >= 0.72 and clase_pred == 0:
        clase_pred = 1
        probs = np.array([0.20, 0.65, 0.15])

    etiqueta = etiquetas_clases.get(str(clase_pred), etiquetas_clases.get(clase_pred, "Moderado"))

    lugares_mun = [
        e.nombre for e in db.query(EspacioMunicipal).filter(EspacioMunicipal.cve_mun == cve_mun).all()
    ]
    mensaje_ia = generar_orientacion_ia(
        municipio=mun_obj.municipio,
        nivel_riesgo=etiqueta,
        semanas_ruptura=semanas_desde_ruptura,
        horas_redes=horas_redes_dia,
        madrugada=actividad_madrugada,
        apoyo_presencial=personas_apoyo_presencial,
        relato=relato_usuario or "",
        lugares_nombres=lugares_mun,
    )

    # Obtiene la hora local de Puebla/CDMX sin zona horaria (naive) para compatibilidad con SQLAlchemy
    hora_mexico = datetime.now(ZoneInfo("America/Mexico_City")).replace(tzinfo=None)

    # Crea el registro ORM, confirma la transacción (commit) y recupera el ID autoincremental (refresh)
    registro = EvaluacionRiesgo(
        fecha_registro=hora_mexico,
        cve_mun=cve_mun,
        municipio=mun_obj.municipio,
        edad=edad,
        semanas_desde_ruptura=semanas_desde_ruptura,
        es_divorcio_convivencia=es_divorcio_convivencia,
        horas_redes_dia=horas_redes_dia,
        actividad_madrugada=actividad_madrugada,
        personas_apoyo_presencial=personas_apoyo_presencial,
        relato_usuario=relato_usuario,
        nlp_score_desesperanza=nlp_score,
        voz_pitch_std_hz=bio_voz["voz_pitch_std_hz"],
        voz_ratio_pausas=bio_voz["voz_ratio_pausas"],
        voz_energia_rms=bio_voz["voz_energia_rms"],
        nivel_riesgo_predicho=clase_pred,
        etiqueta_riesgo=etiqueta,
        probabilidad_bajo=round(float(probs[0]) * 100, 2),
        probabilidad_moderado=round(float(probs[1]) * 100, 2),
        probabilidad_critico=round(float(probs[2]) * 100, 2),
    )
    db.add(registro)
    db.commit()
    db.refresh(registro)

    # Devuelve respuesta validada automáticamente por el esquema Pydantic PrediccionOut
    return PrediccionOut(
        id_evaluacion=registro.id,
        municipio=mun_obj.municipio,
        nivel_riesgo_id=clase_pred,
        nivel_riesgo_etiqueta=etiqueta,
        probabilidades={
            "Bajo": registro.probabilidad_bajo,
            "Moderado": registro.probabilidad_moderado,
            "Crítico": registro.probabilidad_critico,
        },
        biomarcadores={
            "nlp_score_desesperanza": nlp_score,
            "voz_pitch_std_hz": bio_voz["voz_pitch_std_hz"],
            "voz_ratio_pausas": bio_voz["voz_ratio_pausas"],
            "voz_energia_rms": bio_voz["voz_energia_rms"],
            "audio_procesado": audio_procesado,
        },
        recomendaciones_inmediatas=[mensaje_ia],
    )


# Endpoint conversacional: mantiene contexto municipal y de riesgo durante el chat
@app.post("/api/chat-acompanante")
def chat_acompanante_ia(datos: Dict = Body(...)):
    mensaje_usuario = str(datos.get("mensaje", "")).strip()
    municipio = str(datos.get("municipio", "Puebla"))
    nivel_riesgo = str(datos.get("nivel_riesgo", "Aún no evaluado"))
    lugares = datos.get("lugares", [])
    historial = datos.get("historial", [])

    if not mensaje_usuario:
        raise HTTPException(status_code=400, detail="El mensaje está vacío.")

    if not cliente_ia:
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY no configurada en el archivo .env del servidor.",
        )

    lugares_txt = ", ".join(lugares[:4]) if lugares else f"espacios comunitarios y DIF de {municipio}"

    instruccion_sistema = (
        f"Eres 'Calma', un orientador conversacional empático, cercano y genuino en {municipio}, Puebla, México. "
        f"Contexto de la persona: nivel de riesgo estimado por el modelo predictivo = '{nivel_riesgo}'; "
        f"espacios reales disponibles en su municipio = {lugares_txt}. "
        "Conversa de forma natural, cálida y humana (máximo 3 a 4 oraciones), respondiendo directamente a lo que te dice, "
        "haciendo preguntas abiertas suaves para entender cómo está y sugiriendo actividades o lugares reales solo cuando venga al caso. "
        "No uses frases repetitivas ni suenes como un formulario. Si expresa ideas de hacerse daño, "
        "brinda de inmediato la Línea de la Vida (800 911 2000, gratuita 24/7)."
    )

    # Limita el historial a los últimos 8 mensajes para controlar consumo de tokens y latencia
    conversacion = []
    for m in historial[-8:]:
        rol = "user" if m.get("role") == "user" else "model"
        texto = str(m.get("content", "")).strip()
        if texto:
            conversacion.append({"role": rol, "parts": [{"text": texto}]})

    if not conversacion or conversacion[-1]["role"] != "user":
        conversacion.append({"role": "user", "parts": [{"text": mensaje_usuario}]})

    try:
        texto_respuesta = llamar_gemini_con_respaldo(
            contents=conversacion,
            config={
                "system_instruction": instruccion_sistema,
                "temperature": 0.75,  # Mayor creatividad/calidez conversacional que en el JSON
            },
        )
        return {"respuesta": texto_respuesta}
    except Exception as e:
        print(f"[ERROR GEMINI CHAT]: {e}")
        raise HTTPException(status_code=502, detail=f"Error al consultar Gemini: {str(e)}")


# Consulta los últimos registros ordenados del más reciente al más antiguo
@app.get("/api/historial")
def historial_evaluaciones(limite: int = 25, db: Session = Depends(get_db)):
    filas = db.query(EvaluacionRiesgo).order_by(EvaluacionRiesgo.id.desc()).limit(limite).all()
    return [
        {
            "id": r.id,
            "fecha": r.fecha_registro.strftime("%Y-%m-%d %H:%M"),
            "municipio": r.municipio,
            "edad": r.edad,
            "semanas_ruptura": r.semanas_desde_ruptura,
            "nlp_desesperanza": r.nlp_score_desesperanza,
            "nivel_riesgo": r.etiqueta_riesgo,
            "prob_critico_pct": r.probabilidad_critico,
        }
        for r in filas
    ]