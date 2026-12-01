from locust import HttpUser, task, between

class UsuarioSimulado(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(1)
    def consultar_salud(self):
        self.client.get("/health")

    @task(3)
    def evaluar_riesgo_incendio(self):
        self.client.post("/api/v1/riesgo/evaluar", json={
            "comuna": "Valparaíso",
            "temperatura": 33.0,
            "humedad": 22.0,
            "viento": 35.0,
            "cobertura_vegetal": 80.0,
            "historial_incendios": 12
        })