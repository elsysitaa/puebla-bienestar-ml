import os
import io
import json
import boto3
import joblib
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix,
)
from xgboost import XGBClassifier

load_dotenv()

AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_SESSION_TOKEN = os.getenv("AWS_SESSION_TOKEN")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "utbis-puebla-bienestar-dw")

FEATURES = [
    "edad",
    "semanas_desde_ruptura",
    "es_divorcio_convivencia",
    "horas_redes_dia",
    "actividad_madrugada",
    "personas_apoyo_presencial",
    "tasa_terceros_espacios_10k",
    "tasa_salud_mental_10k",
    "tasa_divorcios_1k",
    "voz_pitch_std_hz",
    "voz_ratio_pausas",
    "voz_energia_rms",
    "nlp_score_desesperanza",
    "indice_aislamiento_digital",
    "indice_agudeza_ruptura",
]
TARGET = "nivel_riesgo"

s3_client = boto3.client(
    "s3",
    aws_access_key_id=AWS_ACCESS_KEY,
    aws_secret_access_key=AWS_SECRET_KEY,
    aws_session_token=AWS_SESSION_TOKEN if AWS_SESSION_TOKEN else None,
    region_name=AWS_REGION,
)


def leer_parquet_s3(s3_key: str) -> pd.DataFrame:
    obj = s3_client.get_object(Bucket=BUCKET_NAME, Key=s3_key)
    return pd.read_parquet(io.BytesIO(obj["Body"].read()))


def subir_archivo_s3(ruta_local: str, s3_key: str):
    s3_client.upload_file(ruta_local, BUCKET_NAME, s3_key)
    print(f"[S3 UPLOAD] {ruta_local} -> s3://{BUCKET_NAME}/{s3_key}")


def main():
    print("=== PASO 2: ENTRENAMIENTO SUPERVISADO Y OPTIMIZACIÓN (CRISP-DM) ===")
    os.makedirs("artefactos_ml", exist_ok=True)

    train_df = leer_parquet_s3("processed/train_riesgo_postruptura.parquet")
    test_df = leer_parquet_s3("processed/test_riesgo_postruptura.parquet")
    print(f"[S3 LOAD] Train: {train_df.shape} | Test: {test_df.shape}")

    X_train, y_train = train_df[FEATURES], train_df[TARGET]
    X_test, y_test = test_df[FEATURES], test_df[TARGET]

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    # 1. Candidato A: Random Forest
    rf_grid = GridSearchCV(
        estimator=RandomForestClassifier(random_state=42, class_weight="balanced"),
        param_grid={
            "n_estimators": [120, 200],
            "max_depth": [8, 14],
            "min_samples_split": [2, 5],
        },
        scoring="f1_macro",
        cv=cv,
        n_jobs=-1,
    )
    rf_grid.fit(X_train, y_train)
    rf_best = rf_grid.best_estimator_
    rf_f1 = f1_score(y_test, rf_best.predict(X_test), average="macro")

    # 2. Candidato B: XGBoost
    xgb_grid = GridSearchCV(
        estimator=XGBClassifier(
            random_state=42,
            eval_metric="mlogloss",
        ),
        param_grid={
            "n_estimators": [120, 200],
            "max_depth": [4, 6],
            "learning_rate": [0.05, 0.1],
        },
        scoring="f1_macro",
        cv=cv,
        n_jobs=-1,
    )
    xgb_grid.fit(X_train, y_train)
    xgb_best = xgb_grid.best_estimator_
    xgb_f1 = f1_score(y_test, xgb_best.predict(X_test), average="macro")

    print(f"\n[RESULTADOS CV + TEST] RandomForest F1-Macro: {rf_f1:.4f} | XGBoost F1-Macro: {xgb_f1:.4f}")

    if xgb_f1 >= rf_f1:
        modelo_ganador = xgb_best
        nombre_ganador = "XGBoostClassifier"
        mejores_params = xgb_grid.best_params_
    else:
        modelo_ganador = rf_best
        nombre_ganador = "RandomForestClassifier"
        mejores_params = rf_grid.best_params_

    y_pred = modelo_ganador.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    f1_macro = f1_score(y_test, y_pred, average="macro")
    matriz = confusion_matrix(y_test, y_pred).tolist()
    reporte = classification_report(
        y_test,
        y_pred,
        target_names=["Bajo (0)", "Moderado (1)", "Crítico (2)"],
        output_dict=True,
    )

    print(f"\n[MODELO GANADOR] {nombre_ganador} -> Accuracy: {acc:.4f} | F1-Macro: {f1_macro:.4f}")
    print(classification_report(y_test, y_pred, target_names=["Bajo (0)", "Moderado (1)", "Crítico (2)"]))

    # Importancia de variables
    importancias = dict(
        sorted(
            zip(FEATURES, [round(float(x), 4) for x in modelo_ganador.feature_importances_]),
            key=lambda item: item[1],
            reverse=True,
        )
    )

    # Serializar artefacto completo
    artefacto = {
        "modelo": modelo_ganador,
        "nombre_modelo": nombre_ganador,
        "features": FEATURES,
        "clases": {0: "Bajo", 1: "Moderado", 2: "Crítico"},
        "metricas": {
            "accuracy": round(float(acc), 4),
            "f1_macro": round(float(f1_macro), 4),
            "rf_f1_macro": round(float(rf_f1), 4),
            "xgb_f1_macro": round(float(xgb_f1), 4),
            "mejores_hiperparametros": mejores_params,
            "matriz_confusion": matriz,
            "reporte_clases": reporte,
            "importancia_variables": importancias,
        },
    }

    ruta_modelo = "artefactos_ml/modelo_riesgo_puebla.joblib"
    ruta_metricas = "artefactos_ml/metricas_evaluacion.json"

    joblib.dump(artefacto, ruta_modelo)
    with open(ruta_metricas, "w", encoding="utf-8") as f:
        json.dump(artefacto["metricas"], f, indent=2, ensure_ascii=False)

    subir_archivo_s3(ruta_modelo, "models/modelo_riesgo_puebla.joblib")
    subir_archivo_s3(ruta_metricas, "models/metricas_evaluacion.json")
    print("=== PASO 2 COMPLETADO CON ÉXITO ===")


if __name__ == "__main__":
    main()
