# 🔥 Sistema Inteligente de Monitoreo de Riesgo de Incendios Forestales — Región de Valparaíso

Plataforma analítica empresarial basada en arquitectura de microservicios e Inteligencia Artificial para la evaluación geoespacial y preventiva del riesgo de incendios forestales en la Región de Valparaíso, Chile. Desarrollado para la **Evaluación Parcial 3 (ITY1102 - Arquitectura de Sistemas de Inteligencia Artificial, Duoc UC)**.

---

## 🌐 URLs del Sistema Desplegado (En Producción)

- **Dashboard Interactivo (Frontend Web - Streamlit Cloud):** `https://incendios-valparaiso.streamlit.app`
- **API REST & Documentación Swagger (Backend - Render):** `https://api-incendios-0yg9.onrender.com/docs`
- **Health Check & Telemetría:** `https://api-incendios-0yg9.onrender.com/health` | `https://api-incendios-0yg9.onrender.com/metrics`

---

## 🏗️ Arquitectura de la Solución

El sistema sigue un diseño desacoplado orientado a servicios (_Microservices Architecture_), preparado para escalar en **AWS ECS Fargate (Multi-AZ)** con inferencia en **AWS SageMaker** y despliegue continuo en entornos PaaS:

1. **Capa de Presentación (`dashboard.py`):** Interfaz ejecutiva desarrollada en **Streamlit** y **Plotly** para simulación climática por comuna, visualización geoespacial, detección de la **Regla 30-30-30** e interpretabilidad de variables en tiempo real.
2. **API Gateway & Microservicios (`main.py`):** Backend desarrollado en **FastAPI** con validación estricta mediante **Pydantic**, CORS habilitado, autenticación por `X-API-Key` y middleware de telemetría (`p50`, `p95`, `p99`, tasa de errores).
3. **Motor de Inteligencia Artificial (`model_artifact/random_forest_v1.joblib`):** Modelo clasificador **Random Forest (Scikit-Learn)** integrado con soporte nativo para **AWS SageMaker Endpoint (`boto3`)** y respaldo determinista automático.
4. **Contenerización (`dockerfile`, `docker-compose.yml`, `nginx.conf`):** Empaquetado reproducible con Docker y proxy inverso Nginx.

---

## 📁 Estructura del Repositorio

```text
api-incendios/
├── model_artifact/
│   └── random_forest_v1.joblib   # Modelo Random Forest entrenado
├── main.py                       # API REST FastAPI (Inferencia, Datos, Salud y Métricas)
├── dashboard.py                  # Dashboard Web Interactivo (Streamlit + Plotly)
├── train.py                      # Script de entrenamiento del modelo ML
├── test_api.py                   # Suite de 10 pruebas automatizadas (Pytest)
├── locustfile.py                 # Script de pruebas de carga y estrés (Locust)
├── dockerfile                    # Imagen Docker del microservicio
├── docker-compose.yml            # Orquestación local multi-contenedor
├── nginx.conf                    # Configuración de Reverse Proxy / API Gateway
└── requirements.txt              # Dependencias del proyecto
```
