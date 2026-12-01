import io
import re
import numpy as np
import librosa
import soundfile as sf


LEXICO_DESESPERANZA = {
    "solo": 0.18, "sola": 0.18, "vacio": 0.24, "vacío": 0.24,
    "nadie": 0.22, "cansado": 0.15, "cansada": 0.15, "agotado": 0.18,
    "agotada": 0.18, "extraño": 0.16, "extranio": 0.16, "culpa": 0.20,
    "llorar": 0.20, "llorando": 0.22, "dormir": 0.14, "insomnio": 0.22,
    "madrugada": 0.18, "sentido": 0.20, "abandonado": 0.25, "abandonada": 0.25,
    "roto": 0.24, "rota": 0.24, "dolor": 0.19, "triste": 0.17,
    "tristeza": 0.19, "angustia": 0.23, "ansiedad": 0.21, "silencio": 0.16,
    "encerrado": 0.22, "encerrada": 0.22, "aislado": 0.24, "aislada": 0.24,
}

LEXICO_RESILIENCIA = {
    "apoyo": -0.16, "amigos": -0.15, "familia": -0.15, "terapia": -0.18,
    "mejor": -0.16, "tranquilo": -0.17, "tranquila": -0.17, "avanzando": -0.18,
    "ejercicio": -0.14, "caminar": -0.13, "parque": -0.13, "acompañado": -0.17,
    "acompañada": -0.17, "calma": -0.15, "esperanza": -0.20, "bien": -0.12,
}


def extraer_biomarcadores_voz(audio_bytes: bytes | None) -> dict:
    """
    Extrae marcadores acústicos asociados a fatiga emocional o aislamiento:
    - voz_pitch_std_hz: desviación estándar de frecuencia fundamental (monotonía vocal).
    - voz_ratio_pausas: proporción de silencios / latencia en el habla.
    - voz_energia_rms: energía promedio de la señal de voz.
    Si no se proporciona audio, retorna valores neutros de referencia.
    """
    if not audio_bytes:
        return {
            "voz_pitch_std_hz": 32.0,
            "voz_ratio_pausas": 0.22,
            "voz_energia_rms": 0.075,
            "audio_procesado": False,
        }

    try:
        y, sr = sf.read(io.BytesIO(audio_bytes))
        if y.ndim > 1:
            y = np.mean(y, axis=1)
        y = y.astype(np.float32)

        if len(y) < sr * 0.5:
            raise ValueError("Audio demasiado corto")

        # Energía RMS
        rms = librosa.feature.rms(y=y)[0]
        energia_rms = float(np.clip(np.mean(rms), 0.01, 0.15))

        # Proporción de pausas / silencios
        intervalos_activos = librosa.effects.split(y, top_db=28)
        muestras_activas = sum(fin - ini for ini, fin in intervalos_activos)
        ratio_pausas = float(np.clip(1.0 - (muestras_activas / len(y)), 0.05, 0.65))

        # Variabilidad de tono (Pitch F0)
        f0, _, _ = librosa.pyin(
            y,
            fmin=librosa.note_to_hz("C2"),
            fmax=librosa.note_to_hz("C6"),
            sr=sr,
        )
        f0_valido = f0[~np.isnan(f0)]
        pitch_std = float(np.clip(np.std(f0_valido), 8.0, 65.0)) if len(f0_valido) > 5 else 28.0

        return {
            "voz_pitch_std_hz": round(pitch_std, 2),
            "voz_ratio_pausas": round(ratio_pausas, 3),
            "voz_energia_rms": round(energia_rms, 4),
            "audio_procesado": True,
        }
    except Exception:
        return {
            "voz_pitch_std_hz": 30.0,
            "voz_ratio_pausas": 0.24,
            "voz_energia_rms": 0.070,
            "audio_procesado": False,
        }


def calcular_score_nlp(texto: str | None) -> float:
    """
    Calcula un puntaje continuo [0.01, 0.99] de vulnerabilidad/desesperanza
    a partir del relato libre del usuario sin usar encuestas cerradas.
    """
    if not texto or not texto.strip():
        return 0.35

    tokens = re.findall(r"[a-záéíóúñü]+", texto.lower())
    if not tokens:
        return 0.35

    score_base = 0.35
    negaciones = {"no", "nunca", "jamás", "jamas", "tampoco", "sin"}

    for idx, palabra in enumerate(tokens):
        invertir = idx > 0 and tokens[idx - 1] in negaciones
        if palabra in LEXICO_DESESPERANZA:
            delta = LEXICO_DESESPERANZA[palabra]
            score_base += -delta * 0.6 if invertir else delta
        elif palabra in LEXICO_RESILIENCIA:
            delta = LEXICO_RESILIENCIA[palabra]
            score_base += -delta * 0.8 if invertir else delta

    # Intensificadores emocionales (signos de exclamación o frases largas cargadas)
    if "!" in texto or "..." in texto:
        score_base += 0.05

    return round(float(np.clip(score_base, 0.01, 0.99)), 3)
