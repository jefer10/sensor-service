# Evaluación y trazabilidad

La actividad Trabajo K8S de la Universidad de La Sabana pide un microservicio desplegable de forma individual y dos entregables, el código fuente y un video que presente el resultado. La rúbrica otorga hasta 15 puntos.

| Criterio | Puntos | Evidencia disponible | Evidencia pendiente |
| --- | ---: | --- | --- |
| Construcción, Docker, Helm, Kubernetes y ArgoCD | 5 | API y PostgreSQL probados con Compose. El chart pasa `helm lint` y renderiza overrides para dev y prod | Instalar ArgoCD, aplicar la Application y comprobar el despliegue saludable de la imagen aprobada en Kubernetes |
| Automatización y entregables | 5 | [run 48177693856](https://github.com/jefer10/sensor-service/actions/runs/48177693856) en `main`: 25 pruebas Java, 51 pruebas Python, JaCoCo, PIT, Helm y Trivy aprobados. [SonarQube Cloud](https://sonarcloud.io/summary/overall?id=jefer10_sensor-service) con Quality Gate OK, 0 vulnerabilidades, seguridad A y 99,5 % de cobertura global, y gate global ([ADR-018](adr/ADR-018.md)) aprobado. Imagen en GHCR con digest `sha256:39b47df9…bdc8278`. Código en [GitHub](https://github.com/jefer10/sensor-service) | Demostrar el despliegue automático con ArgoCD y entregar el video |
| Documentación, estructura y presentación | 5 | Guías de uso, código organizado por responsabilidad y ADR versionados | Completar guías y evidencias del despliegue. Grabar un video que explique el flujo completo |

## Evidencia de extremo a extremo

1. Registrar la rama, el PR y el SHA del commit que inició GitHub Actions. Relacionar el run con los reportes de pruebas, JaCoCo, PIT, SonarQube Cloud y Trivy según la configuración del proyecto.
2. Registrar la referencia y el digest de la imagen aprobada en GHCR y el commit que actualizó Helm en la rama `gitops`.
3. Confirmar la revisión sincronizada y el estado en ArgoCD, el rollout en Kubernetes y el SHA reportado por `/api/version`. Usar la evidencia de cada etapa en el video.
4. Publicar evidencias revisadas sin tokens, credenciales ni datos personales. Añadir los enlaces a Actions, SonarQube Cloud, GHCR, Swagger protegido y video cuando existan.

El clúster, ngrok y la aplicación requieren que el PC permanezca encendido. GitHub Pages y CI no dependen del PC.
