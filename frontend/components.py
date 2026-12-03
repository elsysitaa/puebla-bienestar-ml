from pathlib import Path
import streamlit as st

# Banco de frases motivacionales mostradas en encabezado, resultados y pie de página
FRASES_ALIENTO = [
    "“La felicidad puede hallarse hasta en los más oscuros momentos, si somos capaces de usar bien la luz.”",
    "“Es importante luchar y luchar de nuevo, y seguir luchando, porque solo así se puede mantener a raya el mal, aunque nunca llegue a erradicarse del todo.”",
    "“Este dolor es parte del ser humano. El hecho de que puedas sentir un dolor como este es tu mayor fortaleza.”",
]

# Gráficos vectoriales (SVG) embebidos: cargan al instante sin depender de librerías de iconos externas
ICONOS_SVG = {
    "voz": '<svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="22"/></svg>',
    "mapa": '<svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>',
    "modelo": '<svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M12 2v4m0 12v4M4.93 4.93l2.83 2.83m8.48 8.48l2.83 2.83M2 12h4m12 0h4M4.93 19.07l2.83-2.83m8.48-8.48l2.83-2.83"/></svg>',
    "red": '<svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
    "historial": '<svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    "linea": '<svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"/></svg>',
}


# Inyección de hoja de estilos CSS externa para personalizar colores, bordes y tipografía de Streamlit
def inyectar_estilos(ruta_css: Path):
    if ruta_css.exists():
        st.markdown(f"<style>{ruta_css.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


# Renderizado del aviso legal/ético: aclara que es un sitio preventivo y da la Línea de la Vida
def render_modal_aviso():
    st.markdown(
        """
        <div class="modal-aviso-box">
            <div class="modal-aviso-icono">i</div>
            <div class="modal-aviso-subtitulo">
                Este sitio web es de carácter informativo y educativo.
            </div>
            <div class="modal-aviso-texto">
                Recuerda que NO SOMOS UN CENTRO DE AYUDA EN LÍNEA. Si tú o alguien cercano está atravesando una crisis emocional, te sugerimos llamar a la Línea de la Vida 800 911 2000 (o 800 900 8432), el servicio gratuito disponible las 24 horas.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# Cabecera principal (Hero Banner) con título, subtítulo dinámico y etiquetas de alcance
def render_hero_portal(frase: str):
    st.markdown(
        f"""
        <div class="hero-portal">
            <div class="hero-topbar">
                <div class="hero-brand">
                    <span>Espacio de Calma</span>
                    <span class="hero-brand-divider">|</span>
                    <span class="hero-brand-sub">Orientación y prevención · Puebla</span>
                </div>
                <div class="hero-contact">
                    Línea de la Vida gratuita 24/7: 800 911 2000
                </div>
            </div>
            <div class="hero-center">
                <h1 class="hero-title">¿Cómo te sientes hoy? Estamos aquí para acompañarte</h1>
                <p class="hero-subtitle">{frase}</p>
                <div class="hero-tags">
                    <span class="hero-tag-pill">Análisis de voz y texto</span>
                    <span class="hero-tag-pill">Espacios en municipios de Puebla</span>
                    <span class="hero-tag-pill">Proyecto educativo preventivo</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# Cuadrícula de 6 tarjetas (2 filas x 3 columnas) que explica la arquitectura en "¿Cómo funciona?"
def render_grid_pilares():
    pilares = [
        ("voz", "Escucha multimodal", "Combina el tono de tu nota de voz y tus palabras escritas sin cuestionarios invasivos."),
        ("mapa", "Espacios en tu municipio", "Encuentra parques, cafés y centros de atención cercanos en Puebla y Rafael Lara Grajales."),
        ("red", "Red presencial", "Evalúa el equilibrio entre tu actividad digital y tu convivencia cercana semanal."),
        ("modelo", "Ciencia de datos aplicada", "Modelo supervisado XGBoost contextualizado con indicadores territoriales del INEGI."),
        ("historial", "Seguimiento personal", "Consulta la evolución de tus orientaciones preventivas con folios confidenciales."),
        ("linea", "Atención gratuita 24/7", "Acceso inmediato a los números oficiales de la Línea de la Vida y centros estatales."),
    ]
    fila1 = st.columns(3, gap="medium")
    for col, (ico, tit, desc) in zip(fila1, pilares[:3]):
        with col:
            st.markdown(
                f"""
                <div class="feature-card">
                    <div class="feature-icon-wrap">{ICONOS_SVG[ico]}</div>
                    <div class="feature-title">{tit}</div>
                    <div class="feature-desc">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    fila2 = st.columns(3, gap="medium")
    for col, (ico, tit, desc) in zip(fila2, pilares[3:]):
        with col:
            st.markdown(
                f"""
                <div class="feature-card">
                    <div class="feature-icon-wrap">{ICONOS_SVG[ico]}</div>
                    <div class="feature-title">{tit}</div>
                    <div class="feature-desc">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


# Tarjeta principal de resultado: muestra la etiqueta de riesgo, folio y recomendación personalizada
def render_tarjeta_destacada(badge: str, titulo: str, mensaje: str):
    st.markdown(
        f"""
        <div class="bento-accent-card">
            <span class="badge-amber">{badge}</span>
            <div style="font-size:1.28rem; font-weight:600; margin-bottom:0.45rem; line-height:1.35;">
                {titulo}
            </div>
            <div style="font-size:0.93rem; opacity:0.92; line-height:1.55;">
                {mensaje}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# Contenedor tipo píldora para frases de acompañamiento emocional
def render_cita(frase: str):
    st.markdown(f'<div class="quote-pill-box">{frase}</div>', unsafe_allow_html=True)


# Tarjeta de directorio local: diferencia visualmente espacios de convivencia vs. atención psicológica
def render_tarjeta_lugar(item: dict, tipo: str = "convivencia"):
    dot_class = "dot-terracota" if tipo == "convivencia" else "dot-amber"
    st.markdown(
        f'<div class="place-pill-card"><span class="{dot_class}"></span>'
        f'<div><span style="font-weight:500;">{item["nombre"]}</span><br>'
        f'<span style="font-size:0.82rem; color:#466070;">{item["ubicacion"]} · {item["fuente"]}</span></div></div>',
        unsafe_allow_html=True,
    )


# Barras de progreso HTML para visualizar los 3 biomarcadores clave (NLP, pausas de voz y apoyo presencial)
def render_señales_detectadas(nlp_pct: int, pausa_pct: int, apoyo_pct: int):
    st.markdown(
        f"""
        <div style="padding: 0.25rem 0.2rem;">
            <div style="font-size:0.88rem; font-weight:600; color:#16587B; margin-bottom:0.7rem;">
                Señales detectadas
            </div>
            <div class="prog-row">
                <div class="prog-header"><span>Carga en texto</span><span>{nlp_pct}%</span></div>
                <div class="prog-track"><div class="prog-fill-terracota" style="width:{nlp_pct}%;"></div></div>
            </div>
            <div class="prog-row">
                <div class="prog-header"><span>Pausas en voz</span><span>{pausa_pct}%</span></div>
                <div class="prog-track"><div class="prog-fill-amber" style="width:{pausa_pct}%;"></div></div>
            </div>
            <div class="prog-row" style="margin-bottom:0;">
                <div class="prog-header"><span>Red presencial</span><span>{apoyo_pct}%</span></div>
                <div class="prog-track"><div class="prog-fill-terracota" style="width:{apoyo_pct}%;"></div></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# Tarjeta compacta de indicador clave (KPI estilo Bento Grid) para métricas del modelo y municipios
def render_kpi_bento(etiqueta: str, valor: str, subtitulo: str, amarillo: bool = False):
    clase = "bento-mini-yellow" if amarillo else "bento-mini"
    st.markdown(
        f"""
        <div class="{clase}">
            <div class="mini-label">{etiqueta}</div>
            <div class="mini-value">{valor}</div>
            <div class="mini-sub">{subtitulo}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# Pie de página institucional con banner de emergencia, créditos de fuentes oficiales (INEGI/DENUE/SSEP)
def render_footer_portal(frase: str):
    st.markdown(
        f"""
        <div class="cta-banner">
            <div style="display:flex; align-items:center; gap:1rem;">
                <div class="feature-icon-wrap" style="margin:0;">{ICONOS_SVG["linea"]}</div>
                <div>
                    <div style="font-size:1.05rem; font-weight:600; color:#16587B;">¿Necesitas hablar con alguien hoy?</div>
                    <div style="font-size:0.88rem; color:#466070;">La orientación profesional gratuita está disponible las 24 horas en todo México.</div>
                </div>
            </div>
            <div style="font-size:1.15rem; font-weight:600; color:#16587B;">
                800 911 2000
            </div>
        </div>
        <div class="portal-footer">
            <div class="footer-grid">
                <div>
                    <div class="footer-col-title">Espacio de Calma</div>
                    <ul class="footer-list">
                        <li>Proyecto educativo y preventivo</li>
                        <li>Enfoque multimodal (Voz + Texto)</li>
                        <li>Estado de Puebla, México</li>
                    </ul>
                </div>
                <div>
                    <div class="footer-col-title">Fuentes oficiales</div>
                    <ul class="footer-list">
                        <li>Censo de Población INEGI 2020</li>
                        <li>Directorio DENUE Puebla</li>
                        <li>SSEP y Sistemas DIF Municipales</li>
                    </ul>
                </div>
                <div>
                    <div class="footer-col-title">Líneas de apoyo 24/7</div>
                    <ul class="footer-list">
                        <li>Línea de la Vida: 800 911 2000</li>
                        <li>Atención en crisis: 800 900 8432</li>
                        <li>Emergencias nacionales: 911</li>
                    </ul>
                </div>
            </div>
            <div class="footer-bottom">
                <span>{frase}</span>
                <span>Sitio web de carácter informativo y educativo</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )