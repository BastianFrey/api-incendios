# Sistema de Monitoreo y Evaluación de Riesgo de Incendios Forestales - Región de Valparaíso

Servicio REST multimodular desarrollado con **FastAPI**, **Scikit-Learn** y **Docker**, diseñado para la evaluación geoespacial y predicción de riesgo de incendios forestales en la Región de Valparaíso.

## 🚀 Despliegue en Producción

- **URL Pública (Render):** `https://api-incendios-0yg9.onrender.com`
- **Documentación Interactive (Swagger UI):** `https://api-incendios-0yg9.onrender.com/docs`

---

## 🛠️ Arquitectura y Microservicios

1. **API Gateway & Balanceador:** Nginx / Render Web Service.
2. **Servicio de Datos Territoriales (`GET /api/v1/datos/{comuna_id}`):** Ingesta simulada de variables atmosféricas y cobertura vegetal desde IDE Chile / CONAF.
3. **Servicio de Inferencia ML (`POST /api/v1/riesgo/evaluar`):** Motor de inferencia basado en `Random Forest` (`random_forest_v1.joblib`) con motor de respaldo para la regla 30-30-30.
4. **Monitoreo & Salud (`GET /health` y `GET /metrics`):** Métricas para supervisión de rendimiento y disponibilidad.

---

## 💻 Ejecución Local

### 1. Clonar e Instalar Dependencias

```bash
git clone [https://github.com/BastianFrey/api-incendios.git](https://github.com/BastianFrey/api-incendios.git)
cd api-incendios

# Crear y activar entorno virtual
python -m venv venv
source venv/bin/activate  # En Windows: .\venv\Scripts\Activate.ps1

# Instalar librerías
pip install -r requirements.txt
```

### 2. Iniciar la Aplicación

```bash
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Acceder a la documentación interactiva en: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 🐳 Ejecución con Docker

### Construir e Iniciar Contenedor Único

```bash
docker build -t api-incendios .
docker run -d -p 8000:8000 --name api-incendios-app api-incendios
```

### Iniciar Cluster con Balanceador Nginx (Docker Compose)

```bash
docker-compose up --build -d
```
