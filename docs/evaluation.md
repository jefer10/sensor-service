# Evaluación y trazabilidad

La actividad Trabajo K8S de la Universidad de La Sabana pide un microservicio desplegable de forma individual y dos entregables, el código fuente y un video que presente el resultado. La rúbrica otorga hasta 15 puntos.

| Criterio | Puntos | Evidencia disponible | Evidencia pendiente |
| --- | ---: | --- | --- |
| Construcción, Docker, Helm, Kubernetes y ArgoCD | 5 | API y PostgreSQL probados con Compose. Kubernetes de Docker Desktop validado ([ADR-004](adr/ADR-004.md)). Release Helm `sensor-service` desplegado en `dev` con la imagen `ghcr.io/jefer10/sensor-service@sha256:f09021d0…0eb41`, `/api/version` = `59eed72`, regla de 40/40,1 °C, validaciones HTTP 400, rolling update sin indisponibilidad de réplicas y persistencia tras recrear los Pods ([guía](kubernetes.md)). ArgoCD v3.6.4 adoptó el release desde la rama `gitops` (revisión `1c3a8cb`) sin recrear recursos: `Synced` y `Healthy`, AppProject restringido y `selfHeal` demostrado ([guía](argocd.md)). Etapa 4: despliegue automático de `65e0f5e` desde CI mediante `gitops` y ArgoCD, 8 min 31 s del merge al Pod listo, con 100 % de éxito en la sonda durante el rolling update. Rollback por Git con pausa y reanudación validado, con PVC y datos conservados ([evidencia](argocd.md#evidencia-de-la-etapa-4-2026-12-09), [disponibilidad](kubernetes.md#disponibilidad-medida)) | Aplicar un `preStop` para cerrar la ventana de 2 a 3 s observada en el rollback |
| Automatización y entregables | 5 | [run 48191451452](https://github.com/jefer10/sensor-service/actions/runs/48191451452) en `main`: 25 pruebas Java, 70 pruebas Python, JaCoCo, PIT, Helm y Trivy aprobados, con *Build Once* ([ADR-019](adr/ADR-019.md)). [SonarQube Cloud](https://sonarcloud.io/summary/overall?id=jefer10_sensor-service) con Quality Gate OK, 0 vulnerabilidades, seguridad A y 99,6 % de cobertura global, y gate global ([ADR-018](adr/ADR-018.md)) aprobado. Imagen en GHCR con digest `sha256:f09021d0…0eb41`. Código en [GitHub](https://github.com/jefer10/sensor-service) Job `Promote to GitOps` con `GITHUB_TOKEN` de alcance mínimo, sin force push, idempotente y protegido contra ejecuciones antiguas: 103 pruebas Python con 99,57 % de cobertura ([ADR-006](adr/ADR-006.md)). Promoción automática demostrada en el run [48221387259](https://github.com/jefer10/sensor-service/actions/runs/48221387259) | Entregar el video |
| Documentación, estructura y presentación | 5 | Guías de uso, código organizado por responsabilidad y ADR versionados | Completar guías y evidencias del despliegue. Grabar un video que explique el flujo completo |

## Evidencia de extremo a extremo

1. Registrar la rama, el PR y el SHA del commit que inició GitHub Actions. Relacionar el run con los reportes de pruebas, JaCoCo, PIT, SonarQube Cloud y Trivy según la configuración del proyecto.
2. Registrar la referencia y el digest de la imagen aprobada en GHCR y el commit que actualizó Helm en la rama `gitops`.
3. Confirmar la revisión sincronizada y el estado en ArgoCD, el rollout en Kubernetes y el SHA reportado por `/api/version`. Usar la evidencia de cada etapa en el video.
4. Publicar evidencias revisadas sin tokens, credenciales ni datos personales. Añadir los enlaces a Actions, SonarQube Cloud, GHCR, Swagger protegido y video cuando existan.

El clúster, ngrok y la aplicación requieren que el PC permanezca encendido. GitHub Pages y CI no dependen del PC.
