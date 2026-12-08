# Sensor Service — DevSecOps & GitOps

Proyecto académico de arquitectura de software: API de mediciones IoT simuladas.

El código original del proyecto se distribuye bajo [Apache License 2.0](LICENSE). La decisión está documentada en el [ADR-017](docs/adr/ADR-017.md).

**Portal de documentación:** [GitHub Pages](https://REPLACE_OWNER.github.io/sensor-service/) (URL prevista; reemplazar el usuario y publicar Pages).

[Estado del proyecto](PROGRESS.md) · [Historial de cambios](CHANGELOG.md) · [Decisiones de arquitectura](docs/adr/index.md)

## Inicio local (Windows PowerShell)

Requisitos: Git, Docker Desktop, JDK 17 o 21 y Maven 3.9. El artefacto se compila para Java 17. Para el despliegue se requieren kubectl, Helm y Kubernetes local.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Abrir .env si DB_PASSWORD todavía está vacío.
# Escribir una contraseña de desarrollo aleatoria en DB_PASSWORD (no subir .env).
docker compose up --build -d
docker compose ps
docker compose logs -f app
```

Cuando esté saludable, acceder a http://localhost:8080/swagger-ui/index.html y http://localhost:8080/api/version.

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8080/api/v1/sensors/sensor-01/measurements -ContentType 'application/json' -Body '{"temperature":41,"humidity":60}'
Invoke-RestMethod -Uri http://localhost:8080/api/v1/sensors/sensor-01/measurements
```

Se espera una alerta para 41 °C y no para 40 °C. Datos de demostración, sin sensores físicos. Historial limitado a las últimas 100 mediciones por identificador. No hay autenticación de la API todavía: **no publicar el túnel hasta protegerla**.

## Pruebas

```powershell
mvn -B test
mvn -B clean verify
mvn -B pitest:mutationCoverage
```

`test` ejecuta las pruebas de dominio, aplicación y HTTP con Surefire y MockMvc. `verify` también ejecuta las clases `*IT` con Failsafe. Docker debe estar iniciado para `verify`: Testcontainers levanta PostgreSQL 16 en un puerto efímero, usa credenciales propias y elimina el contenedor al finalizar. No requiere ejecutar Compose ni definir `DB_PASSWORD` en la terminal.

`verify` exige al menos 80 % de cobertura global de instrucciones y 80 % de cobertura de líneas en `TemperaturePolicy`. PIT exige al menos 80 % de mutación en el dominio.

Reportes locales: `target/surefire-reports/`, `target/failsafe-reports/`, `target/site/jacoco/index.html` y `target/pit-reports/index.html`. Consultar [PROGRESS.md](PROGRESS.md) para las métricas medidas y el estado de los gates.

## GitHub público y CI

1. Crear un repositorio público vacío llamado `sensor-service`. Sustituir `REPLACE_OWNER` en README y `argocd/application-dev.yaml`.
2. Configurar SonarQube Cloud (proyecto público, desactivar análisis automático si corresponde). En GitHub Settings → Secrets and variables → Actions crear `SONAR_TOKEN` como secret y `SONAR_ORGANIZATION`, `SONAR_PROJECT_KEY` como variables. Configurar el Quality Gate.
3. Habilitar Pages con fuente GitHub Actions. Proteger `main`: revisar cambios y requerir CI antes del merge. No otorgar escritura a personas no confiables; el runner de GitHub no recibe credenciales de Kubernetes. Restringir cambios a `gitops` a publicación autorizada; comprobar permisos del GITHUB_TOKEN.
4. Subir código a `main`; observar Actions. La CI valida, construye y publica GHCR, y crea/actualiza `gitops` con el SHA. Hacer público el paquete GHCR (Packages → Package settings → visibility) para permitir pull sin credenciales. No sobrescribir tags SHA.
5. Verificar que Pages esté publicado y corregir el enlace de README con su URL real.

Los PR se prueban sin secretos ni publicación; Sonar se exige en main antes de liberar. Si Sonar no está configurado, se detiene la publicación, deliberadamente. Reportes como artefactos (no se publican automáticamente en Pages aún).

## Kubernetes y ArgoCD

Primero detener Compose para liberar puerto y RAM: `docker compose stop`. Habilitar Kubernetes en Docker Desktop. Confirmar `kubectl config current-context`, `kubectl get nodes`, `kubectl get storageclass`. El chart espera una StorageClass predeterminada.

Instalar ArgoCD de una versión estable revisada conforme a su guía oficial: https://argo-cd.readthedocs.io/en/stable/getting_started/. Crear namespace `dev` y el Secret local (no en Git). Ejemplo PowerShell:

```powershell
kubectl create namespace dev
$pw = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
kubectl -n dev create secret generic sensor-db --from-literal="password=$pw"
Remove-Variable pw
```

Después de un CI exitoso y GHCR público, editar el URL del manifiesto y ejecutar:

```powershell
kubectl apply -f argocd/application-dev.yaml
kubectl get pods,pvc,svc -n dev
kubectl -n dev rollout status deployment/sensor-service
```

Probar `http://localhost:8080/api/version` si Docker Desktop provisiona LoadBalancer local. Alternativa: `kubectl -n dev port-forward svc/sensor-service 8080:8080` (no usar port-forward para demostrar balanceo real). Revisar sincronización y salud en ArgoCD. El endpoint devuelve el SHA de la imagen; comparar con el commit de CI y el tag desplegado.

`values-prod.yaml` es un override de ejemplo de producción simulada, no un ambiente real automatizado. No instalar ambos entornos simultáneamente sin comprobar RAM.

## Documentación

```powershell
python -m pip install -r requirements-docs.txt
mkdocs serve
```

ADR en `docs/adr/`, renderizados por MkDocs en Pages. Generar los diagramas Archify con Codex o agente compatible a partir del código/configuración real, revisar y enlazar HTML desde `docs/architecture/index.md`. No hay diagramas Archify generados en este paquete.

## Pendientes antes de la entrega

- Completar las pruebas automatizadas y validar Helm, CI y ArgoCD. Consultar las comprobaciones realizadas en [PROGRESS.md](PROGRESS.md).
- Definir la estrategia de migraciones para PostgreSQL. El SQL del MVP crea la estructura inicial si no existe.
- Seguridad de API de demostración y ngrok; no abrir consolas de administración ni métricas.
- Prometheus/Grafana, HPA con Metrics Server y k6 (ampliaciones opcionales).
- Publicar reportes revisados, portal, diagramas Archify y video. Reemplazar placeholders.
- Revisar versiones, dependencias y escaneo de imagen. Fijar digests de acciones/imágenes para endurecer cadena de suministro.

El entorno de desarrollo se ha validado con Docker Compose. La publicación del repositorio, el portal y el despliegue en Kubernetes están pendientes.
