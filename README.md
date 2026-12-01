Espacio de Calma · Puebla
Plataforma Multimodal de Prevención de Aislamiento y Riesgo Emocional Post-Ruptura

Aplicación desplegada en la nube (AWS EC2): http://44.219.88.249:8501

Espacio de Calma · Puebla es una aplicación web educativa y preventiva diseñada para orientar a personas que atraviesan procesos de duelo o separación afectiva en municipios del estado de Puebla, México. El sistema combina Machine Learning supervisado (`XGBoost`), procesamiento acústico de voz (`Librosa`), análisis semántico contextual con IA Generativa (`Gemini`) y datos territoriales oficiales (`INEGI / DENUE / SSEP / DIF`), conectando a cada persona con espacios reales de convivencia y atención psicológica en su municipio.

Aviso de alcance: Esta herramienta tiene fines exclusivamente educativos, comunitarios y de orientación preventiva. No sustituye una valoración médica ni psicológica profesional. En caso de emergencia emocional en México, comunícate de forma gratuita y confidencial las 24 horas a la Línea de la Vida: 800 911 2000.

---
Arquitectura Híbrida del Sistema

El proyecto implementa una arquitectura desacoplada cliente-servidor con enfoque multimodal y guardrails de seguridad clínica:

```text
┌──────────────────────────────────────────────────────────────────────┐
│                  FRONTEND (Streamlit + Plotly + CSS)                 │
│  · Formulario contextual · Grabación de voz · Chat con "Calma"       │
│  · Dashboard de equilibrio · Directorio municipal · Historial        │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │ HTTP / REST (multipart & JSON)
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│                    BACKEND (FastAPI + SQLAlchemy)                    │
│                                                                      │
│  1. Extracción Acústica (Librosa):                                   │
│     · Variación de tono (pitch std Hz), ratio de pausas, energía RMS │
│                                                                      │
│  2. Comprensión Semántica Híbrida (NLP + Guardrail Clínico):         │
│     · Filtro determinista inmediato (0 ms) para ideación de crisis   │
│     · Análisis contextual con Gemini (JSON estructurado)             │
│     · Respaldo léxico local ante indisponibilidad de red             │
│                                                                      │
│  3. Contexto Territorial Puebla (Catálogos INEGI / DENUE):           │
│     · Tasas municipales de terceros espacios, salud mental y divorcio│
│                                                                      │
│  4. Inferencia Supervisada (XGBoost Classifier):                     │
│     · Predicción multiclase: Bajo (0), Moderado (1), Crítico (2)     │
│     · Regla de seguridad clínica para escalamiento inmediato         │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│               PERSISTENCIA (SQLite / Base de Datos SQL)              │
│  · Catálogo de municipios de Puebla y espacios comunitarios          │
│  · Registro histórico de evaluaciones y probabilidades               │
└──────────────────────────────────────────────────────────────────────┘
