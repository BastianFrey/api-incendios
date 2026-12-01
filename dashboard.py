import os
import requests
import pandas as pd
import plotly.express as px
import streamlit as st

# Configuración de página
st.set_page_config(
    page_title="Sistema IA - Riesgo de Incendios Valparaíso",
    page_icon="🔥",
    layout="wide"
)

API_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

st.title("🔥 IGNUS - Sistema Inteligente de Prevención de Incendios Forestales")
st.markdown("**Región de Valparaíso | Plataforma Analítica Empresarial (AWS Cloud + Machine Learning)**")

# Verificar salud de la API
try:
    health = requests.get(f"{API_URL}/health", timeout=5).json()
    st.sidebar.success(f"🟢 API Conectada (Uptime: {health.get('uptime_seconds', 0)}s)")
except Exception:
    st.sidebar.error("🔴 API Desconectada. Ejecuta: uvicorn main:app --reload")

st.sidebar.header("🎛️ Parámetros de Simulación")

# Cargar datos base por comuna
comunas_opciones = ["Valparaíso", "Viña del Mar", "Quilpué", "Villa Alemana", "Concón", "Casablanca"]
comuna_sel = st.sidebar.selectbox("Seleccionar Comuna / Zona", comunas_opciones)

# Obtener datos iniciales de la comuna desde la API
datos_base = {"temperatura": 32.0, "humedad": 25.0, "viento": 35.0, "cobertura_vegetal": 80.0, "historial_incendios": 10}
try:
    resp_datos = requests.get(f"{API_URL}/api/v1/datos/{comuna_sel.lower().replace(' ', '_')}", timeout=4)
    if resp_datos.status_code == 200:
        datos_base = resp_datos.json()
except Exception:
    pass

temperatura = st.sidebar.slider("🌡️ Temperatura (°C)", min_value=-5.0, max_value=50.0, value=float(datos_base["temperatura"]), step=0.5)
humedad = st.sidebar.slider("💧 Humedad Relativa (%)", min_value=0.0, max_value=100.0, value=float(datos_base["humedad"]), step=1.0)
viento = st.sidebar.slider("💨 Velocidad del Viento (km/h)", min_value=0.0, max_value=120.0, value=float(datos_base["viento"]), step=1.0)
cobertura = st.sidebar.slider("🌲 Cobertura Vegetal (%)", min_value=0.0, max_value=100.0, value=float(datos_base["cobertura_vegetal"]), step=1.0)
historial = st.sidebar.number_input("📊 Historial de Incendios (últimos 5 años)", min_value=0, max_value=100, value=int(datos_base["historial_incendios"]))
usar_sm = st.sidebar.checkbox("☁️ Forzar AWS SageMaker Endpoint", value=False)

# Ejecutar predicción contra la API REST
payload = {
    "comuna": comuna_sel,
    "temperatura": temperatura,
    "humedad": humedad,
    "viento": viento,
    "cobertura_vegetal": cobertura,
    "historial_incendios": historial,
    "usar_sagemaker": usar_sm
}

resultado = None
try:
    res = requests.post(f"{API_URL}/api/v1/riesgo/evaluar", json=payload, timeout=8)
    if res.status_code == 200:
        resultado = res.json()
except Exception as e:
    st.error(f"Error consultando el microservicio de inferencia: {e}")

if resultado:
    nivel = resultado["nivel_riesgo"]
    prob = resultado["probabilidad_alto_riesgo"]
    regla_30 = resultado["condicion_30_30_30"]
    
    # KPIs Principales
    col1, col2, col3, col4 = st.columns(4)
    color_emoji = "🔴" if nivel == "Alto" else ("🟡" if nivel == "Medio" else "🟢")
    col1.metric("Nivel de Riesgo", f"{color_emoji} {nivel.upper()}")
    col2.metric("Probabilidad Riesgo Crítico", f"{prob}%")
    col3.metric("Regla 30-30-30", "⚠️ ACTIVA" if regla_30 else "✅ Inactiva")
    col4.metric("Motor de Inferencia", "Random Forest ML")

    # Alerta ejecutiva para toma de decisiones
    if nivel == "Alto":
        st.error(f"**{resultado['recomendacion_operativa']}**")
    elif nivel == "Medio":
        st.warning(f"**{resultado['recomendacion_operativa']}**")
    else:
        st.success(f"**{resultado['recomendacion_operativa']}**")

    st.divider()

    # Gráficos de Interpretabilidad y Mapa Geoespacial
    c_izq, c_der = st.columns([1.2, 1])

    with c_izq:
        st.subheader("📊 Interpretabilidad del Modelo (Impacto por Variable)")
        factores = resultado.get("interpretabilidad_factores", {})
        df_factores = pd.DataFrame({
            "Factor": list(factores.keys()),
            "Índice de Riesgo (%)": list(factores.values())
        }).sort_values(by="Índice de Riesgo (%)", ascending=True)

        fig_bar = px.bar(
            df_factores,
            x="Índice de Riesgo (%)",
            y="Factor",
            orientation="h",
            color="Índice de Riesgo (%)",
            color_continuous_scale=["#2ecc71", "#f1c40f", "#e74c3c"],
            range_x=[0, 100]
        )
        fig_bar.update_layout(height=350, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_bar, use_container_width=True)

    with c_der:
        st.subheader("🗺️ Monitoreo Geoespacial Regional")
        # Datos geoespaciales base con respaldo local garantizado
        datos_regionales = [
            {"comuna": "Valparaíso", "lat": -33.0472, "lon": -71.6127, "temperatura": 31.0, "humedad": 28.0, "viento": 34.0, "cobertura_vegetal": 75.0},
            {"comuna": "Viña del Mar", "lat": -33.0153, "lon": -71.5500, "temperatura": 28.5, "humedad": 42.0, "viento": 25.0, "cobertura_vegetal": 60.0},
            {"comuna": "Quilpué", "lat": -33.0475, "lon": -71.4425, "temperatura": 33.5, "humedad": 22.0, "viento": 38.0, "cobertura_vegetal": 85.0},
            {"comuna": "Villa Alemana", "lat": -33.0422, "lon": -71.3733, "temperatura": 32.0, "humedad": 26.0, "viento": 31.0, "cobertura_vegetal": 80.0},
            {"comuna": "Concón", "lat": -32.9250, "lon": -71.5167, "temperatura": 24.0, "humedad": 58.0, "viento": 22.0, "cobertura_vegetal": 45.0},
            {"comuna": "Casablanca", "lat": -33.3167, "lon": -71.4167, "temperatura": 30.5, "humedad": 29.0, "viento": 32.0, "cobertura_vegetal": 88.0},
        ]
        try:
            resp_comunas = requests.get(f"{API_URL}/api/v1/comunas", timeout=4)
            if resp_comunas.status_code == 200 and isinstance(resp_comunas.json(), list):
                datos_regionales = resp_comunas.json()
        except Exception:
            pass

        df_mapa = pd.DataFrame(datos_regionales)
        df_mapa["Riesgo_Estimado"] = df_mapa.apply(
            lambda r: "Alto" if (r.get("temperatura", 0) >= 30 and r.get("humedad", 100) <= 30)
            else ("Bajo" if r.get("temperatura", 0) < 25 and r.get("humedad", 0) > 50 else "Medio"),
            axis=1
        )

        # Sincronizar en tiempo real la comuna seleccionada con el resultado de la simulación
        mask = df_mapa["comuna"] == comuna_sel
        if mask.any():
            df_mapa.loc[mask, "temperatura"] = temperatura
            df_mapa.loc[mask, "humedad"] = humedad
            df_mapa.loc[mask, "viento"] = viento
            df_mapa.loc[mask, "cobertura_vegetal"] = cobertura
            df_mapa.loc[mask, "Riesgo_Estimado"] = nivel

        fig_map = px.scatter_map(
            df_mapa,
            lat="lat",
            lon="lon",
            hover_name="comuna",
            hover_data={"temperatura": True, "humedad": True, "viento": True, "lat": False, "lon": False},
            color="Riesgo_Estimado",
            color_discrete_map={"Alto": "#e74c3c", "Medio": "#f1c40f", "Bajo": "#2ecc71"},
            size="cobertura_vegetal",
            size_max=22,
            center={"lat": -33.05, "lon": -71.45},
            zoom=8.5,
            map_style="open-street-map"
        )
        fig_map.update_layout(height=360, margin=dict(l=0, r=0, t=0, b=0))
        st.plotly_chart(fig_map, use_container_width=True)

    # Sección de Telemetría y Métricas Operativas (IE10)
    with st.expander("📈 Ver Telemetría Operativa y Métricas de Rendimiento (API /metrics)"):
        try:
            m = requests.get(f"{API_URL}/metrics", timeout=4).json()
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Peticiones Procesadas", m["total_requests_processed"])
            m2.metric("Latencia p50", f"{m['latency_ms']['p50']} ms")
            m3.metric("Latencia p95", f"{m['latency_ms']['p95']} ms")
            m4.metric("Tasa de Errores", f"{m['error_rate_percent']}%")
            st.json(resultado)
        except Exception:
            pass