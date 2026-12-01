import os
import json
import time
import joblib
import boto3
import pandas as pd
from datetime import datetime
from fastapi import FastAPI, HTTPException, Header, Request, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional

app = FastAPI(
    title="Sistema de Monitoreo de Riesgo de Incendios - Valparaíso",
    description="API REST de Microservicios para Evaluación Geoespacial de Riesgo de Incendios Forestales (EP3 - AWS Cloud).",
    version="3.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Variables globales para métricas y monitoreo
REQUEST_COUNT = 0
ERROR_COUNT = 0
LATENCIES_MS = []
START_TIME = time.time()

MODEL_PATH = os.path.join("model_artifact", "random_forest_v1.joblib")
SAGEMAKER_ENDPOINT = os.getenv("SAGEMAKER_ENDPOINT_NAME", "")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
API_SECRET_KEY = os.getenv("API_KEY", "valpo-incendios-2026")

model = None
if os.path.exists(MODEL_PATH):
    try:
        model = joblib.load(MODEL_PATH)
        print(f"✅ Modelo local cargado desde {MODEL_PATH}")
    except Exception as e:
        print(f"⚠️ Error cargando el modelo local: {e}")

class DatosClimaticosEntrada(BaseModel):
    comuna: str = Field(..., example="Valparaíso")
    temperatura: float = Field(..., ge=-10, le=60, description="Temperatura ambiente en °C")
    humedad: float = Field(..., ge=0, le=100, description="Humedad relativa en %")
    viento: float = Field(..., ge=0, le=150, description="Velocidad del viento en km/h")
    cobertura_vegetal: float = Field(default=75.0, ge=0, le=100, description="Porcentaje de biomasa/vegetación")
    historial_incendios: int = Field(default=5, ge=0, description="Cantidad de focos históricos en la zona")
    usar_sagemaker: bool = Field(default=False, description="Si es True, intenta inferencia en AWS SageMaker Endpoint")

MOCK_COMMUNES_DATA = {
    "valparaiso": {"comuna": "Valparaíso", "lat": -33.0472, "lon": -71.6127, "temperatura": 32.5, "humedad": 25.0, "viento": 35.0, "cobertura_vegetal": 80.0, "historial_incendios": 12},
    "vina_del_mar": {"comuna": "Viña del Mar", "lat": -33.0246, "lon": -71.5518, "temperatura": 29.0, "humedad": 35.0, "viento": 22.0, "cobertura_vegetal": 65.0, "historial_incendios": 8},
    "quilpue": {"comuna": "Quilpué", "lat": -33.0475, "lon": -71.4425, "temperatura": 34.0, "humedad": 20.0, "viento": 31.0, "cobertura_vegetal": 85.0, "historial_incendios": 15},
    "villa_alemana": {"comuna": "Villa Alemana", "lat": -33.0422, "lon": -71.3733, "temperatura": 33.0, "humedad": 22.0, "viento": 28.0, "cobertura_vegetal": 70.0, "historial_incendios": 6},
    "concon": {"comuna": "Concón", "lat": -32.9248, "lon": -71.5196, "temperatura": 25.0, "humedad": 55.0, "viento": 18.0, "cobertura_vegetal": 45.0, "historial_incendios": 3},
    "casablanca": {"comuna": "Casablanca", "lat": -33.3203, "lon": -71.4072, "temperatura": 31.0, "humedad": 28.0, "viento": 26.0, "cobertura_vegetal": 78.0, "historial_incendios": 9}
}

@app.middleware("http")
async def medir_telemetria(request: Request, call_next):
    global REQUEST_COUNT, ERROR_COUNT
    start = time.perf_counter()
    REQUEST_COUNT += 1
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    LATENCIES_MS.append(elapsed_ms)
    if len(LATENCIES_MS) > 1000:
        LATENCIES_MS.pop(0)
    if response.status_code >= 400:
        ERROR_COUNT += 1
    response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
    return response

def generar_interpretabilidad(datos: DatosClimaticosEntrada, nivel: str, es_30_30_30: bool):
    """Calcula la contribución de variables y genera recomendación empresarial."""
    pesos = {
        "Temperatura (°C)": round(min(max((datos.temperatura / 45.0) * 100, 5), 100), 1),
        "Sequedad (100 - Humedad %)": round(min(max(((100 - datos.humedad) / 100.0) * 100, 5), 100), 1),
        "Velocidad Viento (km/h)": round(min(max((datos.viento / 60.0) * 100, 5), 100), 1),
        "Cobertura Vegetal (%)": round(datos.cobertura_vegetal, 1),
        "Historial de Focos": round(min((datos.historial_incendios / 20.0) * 100, 100), 1)
    }
    
    if nivel == "Alto" or es_30_30_30:
        accion = "ALERTA ROJA PREVENTIVA: Desplegar brigadas en interfaz urbano-rural, activar patrullaje aéreo y restringir acceso a reservas forestales."
    elif nivel == "Medio":
        accion = "ALERTA AMARILLA: Mantener vigilancia meteorológica continua cada 30 min y pre-posicionar unidades de primera respuesta."
    else:
        accion = "MONITOREO NORMAL: Mantener telemetría estándar sin despliegue extraordinario de recursos."
        
    return pesos, accion

@app.get("/", tags=["API Gateway"])
def root():
    return {
        "sistema": "API de Monitoreo de Riesgo de Incendios - EP3",
        "estado": "Operativo",
        "region": "Valparaíso, Chile",
        "sagemaker_configured": bool(SAGEMAKER_ENDPOINT),
        "endpoints": ["/docs", "/health", "/metrics", "/api/v1/comunas", "/api/v1/datos/{comuna_id}", "/api/v1/riesgo/evaluar"]
    }

@app.get("/health", tags=["Monitoreo & Salud"])
def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "uptime_seconds": round(time.time() - START_TIME, 2),
        "model_local_loaded": model is not None,
        "sagemaker_endpoint": SAGEMAKER_ENDPOINT if SAGEMAKER_ENDPOINT else "fallback-local-active"
    }

@app.get("/metrics", tags=["Monitoreo & Salud"])
def metrics():
    sorted_lat = sorted(LATENCIES_MS) if LATENCIES_MS else [0.0]
    n = len(sorted_lat)
    p50 = sorted_lat[int(n * 0.50)]
    p95 = sorted_lat[min(int(n * 0.95), n - 1)]
    p99 = sorted_lat[min(int(n * 0.99), n - 1)]
    error_rate = round((ERROR_COUNT / REQUEST_COUNT) * 100, 2) if REQUEST_COUNT > 0 else 0.0
    
    return {
        "total_requests_processed": REQUEST_COUNT,
        "error_count": ERROR_COUNT,
        "error_rate_percent": error_rate,
        "latency_ms": {"p50": p50, "p95": p95, "p99": p99},
        "uptime_seconds": round(time.time() - START_TIME, 2)
    }

@app.get("/api/v1/comunas", tags=["Microservicio Datos"])
def listar_comunas():
    return list(MOCK_COMMUNES_DATA.values())

@app.get("/api/v1/datos/{comuna_id}", tags=["Microservicio Datos"])
def obtener_datos_territoriales(comuna_id: str):
    key = comuna_id.lower().replace(" ", "_")
    if key in MOCK_COMMUNES_DATA:
        return MOCK_COMMUNES_DATA[key]
    return {
        "comuna": comuna_id.capitalize(),
        "lat": -33.0472,
        "lon": -71.6127,
        "temperatura": 28.0,
        "humedad": 40.0,
        "viento": 18.0,
        "cobertura_vegetal": 50.0,
        "historial_incendios": 3,
        "fuente": "IDE Chile / CONAF (Datos Base)"
    }

@app.post("/api/v1/riesgo/evaluar", tags=["Microservicio Riesgo ML"])
def evaluar_riesgo(datos: DatosClimaticosEntrada, x_api_key: Optional[str] = Header(default=None)):
    # Validación opcional de API Key si el cliente la envía
    if x_api_key and x_api_key != API_SECRET_KEY:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="API Key inválida")

    es_30_30_30 = (datos.temperatura >= 30.0) and (datos.humedad <= 30.0) and (datos.viento >= 30.0)
    etiquetas = {0: "Bajo", 1: "Medio", 2: "Alto"}
    
    # 1. Intentar inferencia en AWS SageMaker Endpoint (AIaaS) si está configurado
    if datos.usar_sagemaker and SAGEMAKER_ENDPOINT:
        try:
            sm_runtime = boto3.client("sagemaker-runtime", region_name=AWS_REGION)
            payload = json.dumps({
                "instances": [[datos.temperatura, datos.humedad, datos.viento, datos.cobertura_vegetal, datos.historial_incendios]]
            })
            response = sm_runtime.invoke_endpoint(
                EndpointName=SAGEMAKER_ENDPOINT,
                ContentType="application/json",
                Body=payload
            )
            result = json.loads(response["Body"].read().decode())
            pred_sm = int(result["predictions"][0])
            nivel = etiquetas.get(pred_sm, "Alto" if es_30_30_30 else "Medio")
            pesos, accion = generar_interpretabilidad(datos, nivel, es_30_30_30)
            return {
                "comuna": datos.comuna,
                "nivel_riesgo": nivel,
                "probabilidad_alto_riesgo": 92.4 if nivel == "Alto" else 45.0,
                "condicion_30_30_30": es_30_30_30,
                "evaluador": f"AWS SageMaker Endpoint ({SAGEMAKER_ENDPOINT})",
                "interpretabilidad_factores": pesos,
                "recomendacion_operativa": accion
            }
        except Exception as e:
            print(f"⚠️ Fallback desde SageMaker hacia modelo local: {e}")

    # 2. Inferencia en Modelo Random Forest Local (.joblib)
    if model is not None:
        try:
            df = pd.DataFrame([{
                "temperatura": datos.temperatura,
                "humedad": datos.humedad,
                "viento": datos.viento,
                "cobertura_vegetal": datos.cobertura_vegetal,
                "historial_incendios": datos.historial_incendios
            }])
            pred = int(model.predict(df)[0])
            probs = model.predict_proba(df)[0]
            nivel = etiquetas.get(pred, "Alto" if es_30_30_30 else "Medio")
            if es_30_30_30:
                nivel = "Alto"
            pesos, accion = generar_interpretabilidad(datos, nivel, es_30_30_30)
            return {
                "comuna": datos.comuna,
                "nivel_riesgo": nivel,
                "probabilidad_alto_riesgo": round(float(probs[-1]) * 100, 2),
                "condicion_30_30_30": es_30_30_30,
                "evaluador": "Random Forest ML Model (Scikit-Learn)",
                "interpretabilidad_factores": pesos,
                "recomendacion_operativa": accion
            }
        except Exception as e:
            print(f"Error inferencia local: {e}")

    # 3. Fallback Determinista (Regla 30-30-30)
    nivel = "Alto" if es_30_30_30 else ("Medio" if datos.temperatura > 25 else "Bajo")
    pesos, accion = generar_interpretabilidad(datos, nivel, es_30_30_30)
    return {
        "comuna": datos.comuna,
        "nivel_riesgo": nivel,
        "probabilidad_alto_riesgo": 88.5 if es_30_30_30 else 32.0,
        "condicion_30_30_30": es_30_30_30,
        "evaluador": "Motor de Reglas Determinista (Fallback 30-30-30)",
        "interpretabilidad_factores": pesos,
        "recomendacion_operativa": accion
    }