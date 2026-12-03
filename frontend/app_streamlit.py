from pathlib import Path
import requests  # Cliente HTTP para comunicarse con el Backend (FastAPI)
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

# Importa componentes visuales reutilizables (tarjetas, estilos, encabezados)
from components import (
    FRASES_ALIENTO,
    inyectar_estilos,
    render_cita,
    render_footer_portal,
    render_grid_pilares,
    render_hero_portal,
    render_kpi_bento,
    render_modal_aviso,
    render_señales_detectadas,
    render_tarjeta_destacada,
    render_tarjeta_lugar,
)

# Dirección interna donde escucha el servidor FastAPI
API_URL = "http://127.0.0.1:8000"
CSS_PATH = Path(__file__).parent / "styles.css"

# Configuración inicial de la página web (ancho completo, menú lateral oculto)
st.set_page_config(
    page_title="Espacio de Calma · Puebla",
    layout="wide",
    initial_sidebar_state="collapsed",
)

inyectar_estilos(CSS_PATH)  # Aplica hoja de estilos CSS personalizada


# Ventana emergente (Modal) de aviso ético y líneas de ayuda 24/7
@st.dialog("¿Necesitas ayuda?", width="small")
def mostrar_aviso_informativo():
    render_modal_aviso()
    if st.button("Entendido, continuar al sitio educativo", type="primary", use_container_width=True):
        st.session_state["aviso_visto"] = True  # Guarda en sesión que ya aceptó el aviso
        st.rerun()


# Muestra el aviso solo la primera vez que el usuario entra
if "aviso_visto" not in st.session_state:
    mostrar_aviso_informativo()


# --- FUNCIONES DE CONSULTA CON CACHÉ (Evitan saturar el backend cada clic) ---
@st.cache_data(ttl=60)
def cargar_municipios():
    resp = requests.get(f"{API_URL}/api/municipios", timeout=10)
    resp.raise_for_status()
    return resp.json()


@st.cache_data(ttl=60)
def cargar_lugares_municipio(cve_mun: int):
    resp = requests.get(f"{API_URL}/api/municipios/{cve_mun}/lugares", timeout=10)
    resp.raise_for_status()
    return resp.json()


@st.cache_data(ttl=60)
def cargar_metricas_modelo():
    resp = requests.get(f"{API_URL}/api/metricas-modelo", timeout=10)
    resp.raise_for_status()
    return resp.json()


# Sanitización de entradas numéricas: evita errores si escriben letras o números fuera de rango
def parse_numero(texto: str, minimo: float, maximo: float, defecto: float) -> float:
    try:
        val = float(texto.strip().replace(",", "."))
        return max(minimo, min(maximo, val))
    except Exception:
        return defecto


# Healthcheck inicial: verifica que FastAPI esté encendido antes de pintar la app
try:
    health = requests.get(f"{API_URL}/api/health", timeout=10).json()
    municipios_data = cargar_municipios()
    df_municipios = pd.DataFrame(municipios_data)
except Exception as err:
    st.error(
        f"No se detectó conexión con el servidor interno en {API_URL}. "
        f"Verifica que el servicio backend esté encendido. ({err})"
    )
    st.stop()


# ================= ENCABEZADO Y NAVEGACIÓN =================
render_hero_portal(FRASES_ALIENTO[0])

c_nav1, c_nav2 = st.columns([4.2, 1.1])
with c_nav2:
    if st.button("Aviso y líneas 24/7", use_container_width=True):
        mostrar_aviso_informativo()

# Control de pestañas superiores (Single Page Application)
seccion = st.segmented_control(
    "Navegación",
    options=[
        "Mi bienestar hoy",
        "Lugares en mi municipio",
        "¿Cómo funciona?",
        "Historial",
    ],
    default="Mi bienestar hoy",
    label_visibility="collapsed",
)

# ---------------------------------------------------------
# SECCIÓN 1: EVALUACIÓN MULTIMODAL + CHAT CON CALMA (GEMINI)
# ---------------------------------------------------------
if seccion == "Mi bienestar hoy":
    col_form, col_res = st.columns([1.15, 1], gap="large")

    # COLUMNA IZQUIERDA: Captura de contexto, texto y voz
    with col_form:
        with st.container(border=True):
            st.markdown("#### Tu contexto y momento actual")
            st.caption("Selecciona tu municipio y escribe tus datos reales con calma.")

            # Mapea nombre legible -> clave INEGI (ej. "Puebla (Clave INEGI 114)" -> 114)
            opciones_mun = {f"{m['municipio']} (Clave INEGI {m['cve_mun']})": m["cve_mun"] for m in municipios_data}
            mun_seleccionado_full = st.selectbox("Municipio de Puebla:", options=list(opciones_mun.keys()), index=0)
            cve_mun = opciones_mun[mun_seleccionado_full]
            mun_seleccionado = mun_seleccionado_full.split(" (")[0]

            c_inp1, c_inp2 = st.columns(2)
            with c_inp1:
                edad_texto = st.text_input("Edad (años):", value="24", max_chars=2, placeholder="Ej. 24")
                edad = int(parse_numero(edad_texto, 15, 99, 24))
            with c_inp2:
                semanas_texto = st.text_input("Semanas desde la ruptura:", value="8", max_chars=3, placeholder="Ej. 6")
                semanas_ruptura = parse_numero(semanas_texto, 1, 200, 8.0)

            c_inp3, c_inp4 = st.columns(2)
            with c_inp3:
                apoyo_texto = st.text_input("Personas de confianza con convivencia semanal:", value="1", max_chars=2)
                personas_apoyo = int(parse_numero(apoyo_texto, 0, 20, 1))
            with c_inp4:
                redes_texto = st.text_input("Horas diarias en redes sociales o celular:", value="4.0", max_chars=4)
                horas_redes = parse_numero(redes_texto, 0.0, 24.0, 4.0)

            c_chk1, c_chk2 = st.columns(2)
            with c_chk1:
                es_divorcio = st.checkbox("Divorcio o fin de convivencia")
            with c_chk2:
                actividad_madrugada = st.checkbox("Uso de celular en madrugada")

            st.divider()
            st.markdown("#### Tu voz y tus palabras (obligatorios)")
            relato = st.text_area(
                "Escribe brevemente cómo te has sentido estos días:",
                placeholder="Ej. Últimamente me cuesta dormir pensando en lo que pasó y me siento algo aislado...",
                height=95,
            )

            # Captura de audio desde micrófono web (requiere HTTPS) o archivo local
            audio_grabado = st.audio_input("Graba una nota de voz de 5 a 15 segundos")
            with st.expander("O sube un archivo de audio (.wav, .ogg, .flac)"):
                audio_subido = st.file_uploader("Archivo de audio", type=["wav", "ogg", "flac"], label_visibility="collapsed")

            st.write("")
            analizar_btn = st.button("Recibir orientación preventiva", type="primary", use_container_width=True)

    # COLUMNA DERECHA: Resultados del modelo ML, directorio local y chat IA
    with col_res:
        lugares_bd = cargar_lugares_municipio(cve_mun)
        lugares_conv = [x for x in lugares_bd if x["tipo"] == "convivencia"]
        lugares_apoyo = [x for x in lugares_bd if x["tipo"] == "apoyo"]

        # Envío de petición POST multiparte (datos + bytes de audio) al backend FastAPI
        if analizar_btn:
            audio_final = audio_grabado if audio_grabado is not None else audio_subido

            if not relato or len(relato.strip()) < 10:
                with st.container(border=True):
                    st.warning("Escribe al menos una frase breve sobre cómo te sientes (mínimo 10 caracteres).")
            elif audio_final is None:
                with st.container(border=True):
                    st.warning("Graba una nota de voz corta (o sube un archivo de audio) para completar el análisis.")
            else:
                files = {"audio_voz": (getattr(audio_final, "name", "nota_voz.wav"), audio_final.getvalue(), "audio/wav")}
                payload = {
                    "cve_mun": cve_mun,
                    "edad": edad,
                    "semanas_desde_ruptura": semanas_ruptura,
                    "es_divorcio_convivencia": es_divorcio,
                    "horas_redes_dia": horas_redes,
                    "actividad_madrugada": actividad_madrugada,
                    "personas_apoyo_presencial": personas_apoyo,
                    "relato_usuario": relato,
                }

                try:
                    with st.spinner("Analizando voz, texto y generando orientación personalizada..."):
                        resp = requests.post(f"{API_URL}/api/evaluar-riesgo", data=payload, files=files, timeout=90)
                except requests.exceptions.Timeout:
                    st.warning("El servidor tardó más de lo esperado (reactivación de base de datos o saturación de IA). Haz clic de nuevo en 'Recibir orientación preventiva'.")
                    st.stop()

                if resp.status_code == 200:
                    res = resp.json()
                    # Persiste resultado en session_state para que no se borre al usar el chat
                    st.session_state["ultima_evaluacion"] = {
                        "res": res,
                        "municipio": mun_seleccionado,
                        "personas_apoyo": personas_apoyo,
                        "actividad_madrugada": actividad_madrugada,
                        "horas_redes": horas_redes,
                    }
                    st.session_state["ultimo_nivel_riesgo"] = res["nivel_riesgo_etiqueta"]
                else:
                    st.error("Hubo un inconveniente al procesar tu solicitud. Intenta de nuevo.")

        # Renderiza el diagnóstico preventivo y biomarcadores si ya existe una evaluación
        eval_guardada = st.session_state.get("ultima_evaluacion")
        if eval_guardada and eval_guardada["municipio"] == mun_seleccionado:
            res = eval_guardada["res"]
            riesgo_id = res["nivel_riesgo_id"]  # 0: Bajo, 1: Moderado, 2: Crítico
            probs = res["probabilidades"]
            recs_ia = res.get("recomendaciones_inmediatas") or []
            apoyo_eval = eval_guardada["personas_apoyo"]

            # Adapta mensajes empáticos y porcentaje de equilibrio según la clase predicha
            if riesgo_id == 2:
                titulo_amable = "Es buen momento para pedir acompañamiento cercano"
                mensaje_respaldo = (
                    "Tus palabras y tu tono de voz reflejan una carga emocional fuerte. "
                    "Acercarte a un centro de apoyo en tu municipio o llamar a la Línea de la Vida "
                    "puede darte mucho alivio hoy."
                )
                cita_elegida = FRASES_ALIENTO[2]
                bienestar_pct = max(18, int(probs["Bajo"] + probs["Moderado"] * 0.4))
            elif riesgo_id == 1:
                titulo_amable = "Estás en una etapa sensible de adaptación"
                sugerencia_habito = (
                    "y descansar lejos del celular por la noche"
                    if (eval_guardada["actividad_madrugada"] or eval_guardada["horas_redes"] > 4)
                    else "y apoyarte en tus personas cercanas"
                )
                mensaje_respaldo = (
                    f"Sentir altibajos tras una ruptura es humano. Salir a espacios abiertos en {mun_seleccionado} "
                    f"{sugerencia_habito} te ayudará a sentirte más ligero/a."
                )
                cita_elegida = FRASES_ALIENTO[1]
                bienestar_pct = max(45, int(probs["Bajo"] + probs["Moderado"] * 0.65))
            else:
                titulo_amable = "Cuentas con buenas bases de bienestar"
                mensaje_respaldo = "Tus hábitos actuales, tu voz y tu red de apoyo muestran un proceso de adaptación saludable."
                cita_elegida = FRASES_ALIENTO[0]
                bienestar_pct = min(96, max(78, int(probs["Bajo"])))

            mensaje_final = recs_ia[0] if (recs_ia and recs_ia[0].strip()) else mensaje_respaldo

            render_tarjeta_destacada(
                badge=f"Nivel {res['nivel_riesgo_etiqueta']} · Folio #{res['id_evaluacion']}",
                titulo=titulo_amable,
                mensaje=mensaje_final,
            )

            # Gráfica de velocímetro (Gauge) + Barras de señales detectadas (NLP, pausas, apoyo)
            g_col1, g_col2 = st.columns([1, 1.15], gap="medium")
            with g_col1:
                with st.container(border=True):
                    fig_gauge = go.Figure(
                        go.Indicator(
                            mode="gauge+number",
                            value=bienestar_pct,
                            number={"suffix": "%", "font": {"size": 28, "color": "#0F293A"}},
                            title={"text": "Índice de equilibrio", "font": {"size": 13, "color": "#466070"}},
                            gauge={
                                "axis": {"range": [0, 100], "visible": False},
                                "bar": {"color": "#16587B", "thickness": 0.75},
                                "bgcolor": "#E8EFF3",
                                "borderwidth": 0,
                            },
                        )
                    )
                    fig_gauge.update_layout(height=165, margin=dict(l=15, r=15, t=35, b=10), paper_bgcolor="rgba(0,0,0,0)")
                    st.plotly_chart(fig_gauge, use_container_width=True)

            with g_col2:
                with st.container(border=True):
                    bio = res["biomarcadores"]
                    render_señales_detectadas(
                        nlp_pct=int(min(100, bio["nlp_score_desesperanza"] * 100)),
                        pausa_pct=int(min(100, bio["voz_ratio_pausas"] * 100)),
                        apoyo_pct=int(min(100, (apoyo_eval / 4) * 100)),
                    )

            render_cita(cita_elegida)

            with st.container(border=True):
                st.markdown(f"#### Lugares registrados en {mun_seleccionado}")
                for item in lugares_conv[:2]:
                    render_tarjeta_lugar(item, "convivencia")
                for item in lugares_apoyo[:2]:
                    render_tarjeta_lugar(item, "apoyo")
        else:
            # Estado inicial antes de enviar el formulario
            render_tarjeta_destacada(
                badge="Acompañamiento confidencial",
                titulo="Tu bienestar importa en cada etapa",
                mensaje=(
                    f"Completa tus datos, escribe cómo te sientes y graba una nota de voz breve para conocer "
                    f"tu índice de equilibrio y espacios cercanos en {mun_seleccionado}."
                ),
            )
            render_cita(FRASES_ALIENTO[2])

            with st.container(border=True):
                st.markdown(f"#### Espacios oficiales en {mun_seleccionado}")
                for item in lugares_conv[:2]:
                    render_tarjeta_lugar(item, "convivencia")
                for item in lugares_apoyo[:1]:
                    render_tarjeta_lugar(item, "apoyo")

        # --- CHAT CONVERSACIONAL EN VIVO CON GEMINI ---
        st.write("")
        with st.container(border=True):
            c_chat1, c_chat2 = st.columns([3.2, 1.3])
            with c_chat1:
                st.markdown(f"#### Conversa con Calma · {mun_seleccionado}")
            with c_chat2:
                if st.button("Reiniciar chat", use_container_width=True):
                    st.session_state.pop("chat_mensajes", None)
                    st.session_state.pop("chat_municipio", None)
                    st.rerun()

            st.caption(
                f"Platica libremente sobre cómo te sientes o pide opciones de apoyo en {mun_seleccionado}."
            )

            # Inicializa memoria conversacional por municipio en session_state
            if (
                "chat_mensajes" not in st.session_state
                or st.session_state.get("chat_municipio") != mun_seleccionado
            ):
                st.session_state["chat_municipio"] = mun_seleccionado
                st.session_state["chat_mensajes"] = [
                    {
                        "role": "assistant",
                        "content": (
                            f"Hola, soy Calma. Estoy aquí para escucharte y acompañarte en {mun_seleccionado}. "
                            "¿Cómo te sientes hoy o qué te gustaría platicar?"
                        ),
                    }
                ]

            # Renderizado de burbujas de chat con desplazamiento interno
            chat_scroll = st.container(height=360, border=False)
            with chat_scroll:
                for msg in st.session_state["chat_mensajes"]:
                    if msg["role"] == "assistant":
                        st.markdown(
                            f"""
                            <div style="background-color:#F0F6FA; border-left:4px solid #16587B; padding:12px 15px; border-radius:14px; margin-bottom:10px; margin-right:18px; color:#0F293A; font-size:0.93rem; line-height:1.5;">
                                <div style="font-weight:700; font-size:0.75rem; color:#16587B; margin-bottom:4px; text-transform:uppercase; letter-spacing:0.04em;">Calma · Orientador IA</div>
                                {msg["content"]}
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f"""
                            <div style="background-color:#FAF6EE; border:1px solid #D6E3EC; padding:11px 15px; border-radius:14px; margin-bottom:10px; margin-left:28px; color:#0F293A; font-size:0.93rem; line-height:1.5;">
                                <div style="font-weight:700; font-size:0.75rem; color:#466070; margin-bottom:4px; text-align:right;">Tú</div>
                                <div style="text-align:right;">{msg["content"]}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                st.markdown('<div id="chat-final-ancla"></div>', unsafe_allow_html=True)

            # Inyección JS para hacer auto-scroll al mensaje más reciente
            components.html(
                """
                <script>
                    const ancla = window.parent.document.getElementById('chat-final-ancla');
                    if (ancla) {
                        ancla.scrollIntoView({ behavior: 'smooth', block: 'end' });
                    }
                </script>
                """,
                height=0,
            )

            # Formulario de envío de mensaje al endpoint de chat contextualizado
            with st.form("form_chat_calma", clear_on_submit=True):
                col_in, col_btn = st.columns([4, 1.2])
                with col_in:
                    prompt_usuario = st.text_input(
                        "Mensaje",
                        placeholder=f"Escribe aquí para platicar en {mun_seleccionado}...",
                        label_visibility="collapsed",
                    )
                with col_btn:
                    enviar_chat = st.form_submit_button("Enviar", type="primary", use_container_width=True)

            if enviar_chat and prompt_usuario.strip():
                texto_usr = prompt_usuario.strip()
                st.session_state["chat_mensajes"].append({"role": "user", "content": texto_usr})

                nivel_actual = st.session_state.get("ultimo_nivel_riesgo", "Aún no evaluado")
                nombres_lugares = [x["nombre"] for x in lugares_bd]

                with st.spinner("Calma está escribiendo..."):
                    try:
                        r_chat = requests.post(
                            f"{API_URL}/api/chat-acompanante",
                            json={
                                "mensaje": texto_usr,
                                "municipio": mun_seleccionado,
                                "nivel_riesgo": nivel_actual,
                                "lugares": nombres_lugares,
                                "historial": st.session_state["chat_mensajes"],
                            },
                            timeout=60,
                        )
                        if r_chat.status_code == 200:
                            texto_ia = r_chat.json().get("respuesta", "")
                        else:
                            detalle = r_chat.json().get("detail", "Error desconocido")
                            texto_ia = f"No se pudo conectar con el asistente ({detalle})."
                    except Exception as err_net:
                        texto_ia = f"No pude conectarme con el servidor backend ({err_net})."

                st.session_state["chat_mensajes"].append({"role": "assistant", "content": texto_ia})
                st.rerun()

# ---------------------------------------------------------
# SECCIÓN 2: DIRECTORIO Y COMPARATIVA TERRITORIAL EN PUEBLA
# ---------------------------------------------------------
elif seccion == "Lugares en mi municipio":
    # Calcula número estimado de espacios por municipio a partir de la tasa por 10k hab.
    df_municipios["espacios_estimados"] = (
        (df_municipios["tasa_terceros_espacios_10k"] * df_municipios["pobtot"]) / 10000
    ).round().astype(int)
    mun_mas = df_municipios.sort_values("tasa_terceros_espacios_10k", ascending=False).iloc[0]
    mun_menos = df_municipios.sort_values("tasa_terceros_espacios_10k", ascending=True).iloc[0]
    total_esp = int(df_municipios["espacios_estimados"].sum())

    # Tarjetas KPI resumen (Bento Grid)
    b1, b2, b3 = st.columns(3, gap="medium")
    with b1:
        render_kpi_bento("Mayor oferta comunitaria", mun_mas["municipio"], f"{mun_mas['espacios_estimados']} parques, cafés y centros")
    with b2:
        render_kpi_bento("Menor disponibilidad", mun_menos["municipio"], f"{mun_menos['espacios_estimados']} espacios registrados")
    with b3:
        render_kpi_bento("Red estatal analizada", f"{total_esp:,} espacios", "Datos oficiales DENUE · INEGI Puebla", amarillo=True)

    st.write("")
    with st.container(border=True):
        st.markdown("#### Directorio oficial de lugares y centros de apoyo (DENUE / SSEP / DIF)")
        opciones_tab2 = {f"{m['municipio']} (Clave INEGI {m['cve_mun']})": m["cve_mun"] for m in municipios_data}
        mun_dir_full = st.selectbox(
            "Selecciona un municipio (incluyendo Rafael Lara Grajales):",
            options=list(opciones_tab2.keys()),
            index=0,
            key="select_dir_tab2",
        )
        mun_dir = mun_dir_full.split(" (")[0]

        lugares_dir = cargar_lugares_municipio(opciones_tab2[mun_dir_full])
        conv_dir = [x for x in lugares_dir if x["tipo"] == "convivencia"]
        apoyo_dir = [x for x in lugares_dir if x["tipo"] == "apoyo"]

        col_l1, col_l2 = st.columns(2, gap="large")
        with col_l1:
            st.markdown(f"**Espacios públicos y convivencia en {mun_dir}**")
            for item in conv_dir:
                render_tarjeta_lugar(item, "convivencia")
        with col_l2:
            st.markdown(f"**Atención psicológica y orientación en {mun_dir}**")
            for item in apoyo_dir:
                render_tarjeta_lugar(item, "apoyo")

    # Gráfica comparativa horizontal de tasas territoriales (INEGI/DENUE)
    with st.container(border=True):
        st.markdown("#### Disponibilidad de espacios públicos por cada 10,000 habitantes")
        df_ord_esp = df_municipios.sort_values("tasa_terceros_espacios_10k", ascending=True)
        fig_esp = px.bar(
            df_ord_esp,
            x="tasa_terceros_espacios_10k",
            y="municipio",
            orientation="h",
            text="tasa_terceros_espacios_10k",
            labels={"tasa_terceros_espacios_10k": "Espacios / 10,000 hab.", "municipio": ""},
            color_discrete_sequence=["#16587B"],
        )
        fig_esp.update_traces(texttemplate="%{text:.1f}", textposition="outside")
        fig_esp.update_layout(
            template="plotly_white",
            height=380,
            xaxis=dict(range=[0, df_ord_esp["tasa_terceros_espacios_10k"].max() * 1.18]),
            margin=dict(l=10, r=25, t=15, b=10),
        )
        st.plotly_chart(fig_esp, use_container_width=True)

# ---------------------------------------------------------
# SECCIÓN 3: EXPLICABILIDAD DEL MODELO (XAI / FEATURE IMPORTANCE)
# ---------------------------------------------------------
elif seccion == "¿Cómo funciona?":
    st.markdown("#### Pilares de nuestra plataforma de orientación")
    render_grid_pilares()
    st.write("")

    metricas = cargar_metricas_modelo()
    m1, m2, m3 = st.columns(3, gap="medium")
    with m1:
        render_kpi_bento("Precisión en pruebas", f"{metricas.get('accuracy', 0)*100:.1f}%", "Evaluado en 700 casos de prueba")
    with m2:
        render_kpi_bento("Modelo supervisado", health.get("modelo_activo", "XGBoost"), f"Equilibrio F1-Macro: {metricas.get('f1_macro', 0):.3f}")
    with m3:
        render_kpi_bento("Enfoque multimodal", "Voz + Texto + INEGI", "Sin cuestionarios clínicos invasivos", amarillo=True)

    st.write("")
    # Visualización de importancia de variables del modelo XGBoost entrenado
    with st.container(border=True):
        st.markdown("#### ¿Qué analiza el sistema para orientarte?")
        imp = metricas.get("importancia_variables", {})
        nombres_amigables = {
            "nlp_score_desesperanza": "Carga emocional en el texto escrito",
            "voz_ratio_pausas": "Pausas y silencios en la nota de voz",
            "voz_pitch_std_hz": "Variación en el tono de voz",
            "indice_aislamiento_digital": "Tiempo en redes vs. compañía presencial",
            "actividad_madrugada": "Uso del celular durante la madrugada",
            "personas_apoyo_presencial": "Personas cercanas con contacto semanal",
            "indice_agudeza_ruptura": "Tiempo reciente desde la separación",
            "horas_redes_dia": "Horas diarias en redes sociales",
        }
        if imp:
            filas_imp = [
                {"Factor": nombres_amigables.get(k, k), "Peso (%)": round(v * 100, 1)}
                for k, v in imp.items()
                if k in nombres_amigables
            ]
            df_imp = pd.DataFrame(filas_imp).sort_values("Peso (%)", ascending=True)
            fig_imp = px.bar(
                df_imp,
                x="Peso (%)",
                y="Factor",
                orientation="h",
                text="Peso (%)",
                color_discrete_sequence=["#84B3CE"],
            )
            fig_imp.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            fig_imp.update_layout(
                template="plotly_white",
                height=340,
                xaxis=dict(range=[0, df_imp["Peso (%)"].max() * 1.2]),
                margin=dict(l=10, r=25, t=15, b=10),
            )
            st.plotly_chart(fig_imp, use_container_width=True)

# ---------------------------------------------------------
# SECCIÓN 4: HISTORIAL DE EVALUACIONES (AUDITORÍA)
# ---------------------------------------------------------
elif seccion == "Historial":
    with st.container(border=True):
        c_h1, c_h2 = st.columns([4, 1])
        with c_h1:
            st.markdown("#### Registro histórico de orientaciones")
        with c_h2:
            if st.button("Actualizar", use_container_width=True):
                st.rerun()

        # Consulta tabla de evaluaciones almacenadas en base de datos
        hist_resp = requests.get(f"{API_URL}/api/historial", timeout=10)
        if hist_resp.status_code == 200:
            datos_hist = hist_resp.json()
            if datos_hist:
                df_hist = pd.DataFrame(datos_hist).rename(
                    columns={
                        "id": "Folio",
                        "fecha": "Fecha y Hora",
                        "municipio": "Municipio",
                        "edad": "Edad",
                        "semanas_ruptura": "Semanas ruptura",
                        "nlp_desesperanza": "Índice Texto",
                        "nivel_riesgo": "Nivel Estimado",
                        "prob_critico_pct": "Prob. Riesgo Crítico (%)",
                    }
                )
                st.dataframe(df_hist, use_container_width=True, hide_index=True)
            else:
                st.info("Aún no hay evaluaciones registradas.")

render_footer_portal(FRASES_ALIENTO[1])