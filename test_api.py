import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_01_root_endpoint():
    res = client.get("/")
    assert res.status_code == 200
    assert res.json()["estado"] == "Operativo"

def test_02_health_check():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

def test_03_metrics_endpoint():
    res = client.get("/metrics")
    assert res.status_code == 200
    assert "latency_ms" in res.json()

def test_04_listar_comunas():
    res = client.get("/api/v1/comunas")
    assert res.status_code == 200
    assert len(res.json()) >= 4

def test_05_datos_comuna_valparaiso():
    res = client.get("/api/v1/datos/valparaiso")
    assert res.status_code == 200
    assert res.json()["comuna"] == "Valparaíso"

def test_06_datos_comuna_generica():
    res = client.get("/api/v1/datos/limache")
    assert res.status_code == 200
    assert res.json()["comuna"] == "Limache"

def test_07_riesgo_alto_regla_30_30_30():
    payload = {
        "comuna": "Quilpué",
        "temperatura": 35.0,
        "humedad": 18.0,
        "viento": 40.0,
        "cobertura_vegetal": 85.0,
        "historial_incendios": 15
    }
    res = client.post("/api/v1/riesgo/evaluar", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["nivel_riesgo"] == "Alto"
    assert data["condicion_30_30_30"] is True

def test_08_riesgo_bajo_condiciones_seguras():
    payload = {
        "comuna": "Concón",
        "temperatura": 16.0,
        "humedad": 80.0,
        "viento": 10.0,
        "cobertura_vegetal": 20.0,
        "historial_incendios": 0
    }
    res = client.post("/api/v1/riesgo/evaluar", json=payload)
    assert res.status_code == 200
    assert res.json()["condicion_30_30_30"] is False

def test_09_validacion_pydantic_fuera_rango():
    payload = {
        "comuna": "Valparaíso",
        "temperatura": 95.0,  # Inválido (> 60°C)
        "humedad": 20.0,
        "viento": 30.0
    }
    res = client.post("/api/v1/riesgo/evaluar", json=payload)
    assert res.status_code == 422

def test_10_seguridad_api_key_invalida():
    payload = {"comuna": "Valparaíso", "temperatura": 30.0, "humedad": 25.0, "viento": 30.0}
    res = client.post("/api/v1/riesgo/evaluar", json=payload, headers={"X-API-Key": "clave-falsa"})
    assert res.status_code == 401