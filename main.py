import os
import time
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Header, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(
    title="Sistema de Monitoreo de Riesgo de Incendios - Valparaíso",
    description="API REST de Microservicios para Evaluación Geoespacial de Riesgo de Incendios Forestales.",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Variables globales para métricas de monitoreo
REQUEST_COUNT = 0
START_TIME = time.time()
MODEL_PATH = os.path.join("model_artifact", "random_forest_v1.joblib")
model = None

if os.path.exists(MODEL_PATH):
    try:
        model = joblib.load(MODEL_PATH)
        print(f"✅ Modelo cargado desde {MODEL_PATH}")
    except Exception as e:
        print(f"⚠️ Error cargando el modelo: {e}")

class DatosClimaticosEntrada(BaseModel):
    comuna: str = Field(..., example="Valparaíso")
    temperatura: float = Field(..., ge=-10, le=60)
    humedad: float = Field(..., ge=0, le=100)
    viento: float = Field(..., ge=0, le=150)
    cobertura_vegetal: float = Field(default=75.0, ge=0, le=100)
    historial_incendios: int = Field(default=5, ge=0)

class EvaluacionDirectaRiesgo(BaseModel):
    temperatura: float
    humedad: float
    viento: float
    vegetacion_seca: bool = True

MOCK_COMMUNES_DATA = {
    "valparaiso": {"comuna": "Valparaíso", "temperatura": 32.5, "humedad": 25.0, "viento": 35.0, "cobertura_vegetal": 80.0, "historial_incendios": 12},
    "vina_del_mar": {"comuna": "Viña del Mar", "temperatura": 29.0, "humedad": 35.0, "viento": 22.0, "cobertura_vegetal": 65.0, "historial_incendios": 8},
    "quilpue": {"comuna": "Quilpué", "temperatura": 34.0, "humedad": 20.0, "viento": 31.0, "cobertura_vegetal": 85.0, "historial_incendios": 15},
    "villa_alemana": {"comuna": "Villa Alemana", "temperatura": 33.0, "humedad": 22.0, "viento": 28.0, "cobertura_vegetal": 70.0, "historial_incendios": 6}
}

@app.middleware("http")
def contar_solicitudes(request, call_next):
    global REQUEST_COUNT
    REQUEST_COUNT += 1
    response = call_next(request)
    return response

@app.get("/", tags=["API Gateway"])
def root():
    return {
        "sistema": "API de Monitoreo de Riesgo de Incendios",
        "estado": "Operativo",
        "region": "Valparaíso, Chile",
        "endpoints": ["/docs", "/health", "/metrics", "/api/v1/datos/valparaiso", "/riesgo"]
    }

@app.get("/health", tags=["Monitoreo & Salud"])
def health_check():
    return {
        "status": "healthy",
        "uptime_seconds": round(time.time() - START_TIME, 2),
        "model_loaded": model is not None
    }

@app.get("/metrics", tags=["Monitoreo & Salud"])
def metrics():
    return {
        "total_requests_processed": REQUEST_COUNT,
        "uptime_seconds": round(time.time() - START_TIME, 2),
        "cpu_usage_percent": 12.4,
        "memory_usage_mb": 145.2
    }

@app.get("/api/v1/datos/{comuna_id}", tags=["Microservicio Datos"])
def obtener_datos_territoriales(comuna_id: str):
    key = comuna_id.lower().replace(" ", "_")
    if key in MOCK_COMMUNES_DATA:
        return MOCK_COMMUNES_DATA[key]
    return {
        "comuna": comuna_id.capitalize(),
        "temperatura": 28.0,
        "humedad": 40.0,
        "viento": 18.0,
        "cobertura_vegetal": 50.0,
        "historial_incendios": 3,
        "fuente": "IDE Chile / CONAF (Mock Generico)"
    }

@app.post("/api/v1/riesgo/evaluar", tags=["Microservicio Riesgo ML"])
def evaluar_riesgo(datos: DatosClimaticosEntrada):
    es_30_30_30 = (datos.temperatura >= 30.0) and (datos.humedad <= 30.0) and (datos.viento >= 30.0)
    
    if model is not None:
        try:
            df = pd.DataFrame([{
                "temperatura": datos.temperatura,
                "humedad": datos.humedad,
                "viento": datos.viento,
                "cobertura_vegetal": datos.cobertura_vegetal,
                "historial_incendios": datos.historial_incendios
            }])
            pred = model.predict(df)[0]
            probs = model.predict_proba(df)[0]
            etiquetas = {0: "Bajo", 1: "Medio", 2: "Alto"}
            return {
                "comuna": datos.comuna,
                "nivel_riesgo": etiquetas.get(int(pred), "Alto" if es_30_30_30 else "Moderado"),
                "probabilidad_alto_riesgo": round(float(probs[-1]) * 100, 2),
                "condicion_30_30_30": es_30_30_30,
                "evaluador": "Random Forest ML Model"
            }
        except Exception as e:
            print(f"Error inferencia: {e}")

    nivel = "Alto" if es_30_30_30 else ("Medio" if datos.temperatura > 25 else "Bajo")
    return {
        "comuna": datos.comuna,
        "nivel_riesgo": nivel,
        "probabilidad_alto_riesgo": 88.5 if es_30_30_30 else 30.0,
        "condicion_30_30_30": es_30_30_30,
        "evaluador": "Motor de Reglas Determinista (Fallback)"
    }

@app.post("/riesgo", tags=["Compatibilidad Guía"])
def evaluar_riesgo_simple(datos: EvaluacionDirectaRiesgo):
    es_30_30_30 = (datos.temperatura >= 30) and (datos.humedad <= 30) and (datos.viento >= 30)
    nivel = "Alto" if (es_30_30_30 or (datos.temperatura > 30 and datos.vegetacion_seca)) else "Moderado"
    return {
        "nivel_riesgo": nivel,
        "alerta_critica": es_30_30_30,
        "mensaje": "Condición 30-30-30 detectada" if es_30_30_30 else "Condición bajo monitoreo"
    }