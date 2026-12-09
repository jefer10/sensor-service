# Sensor Service — DevSecOps & GitOps

Proyecto académico de arquitectura de software: API de mediciones IoT simuladas.

El código original del proyecto se distribuye bajo [Apache License 2.0](LICENSE). La decisión está documentada en el [ADR-017](docs/adr/ADR-017.md).

**Portal de documentación:** [GitHub Pages](https://jefer10.github.io/sensor-service/) (URL prevista, publicación pendiente).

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

Los scripts Python del pipeline (`.github/scripts`) tienen sus propias pruebas en `src/test/python`. Se instalan desde un lockfile con hashes, en un entorno virtual que no se versiona:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install --only-binary :all: --require-hashes -r requirements-ci.txt
.venv\Scripts\python -m pytest
```

pytest exige al menos 80 % de cobertura de los scripts y escribe `target/coverage-python.xml`, que SonarQube Cloud importa junto con el XML de JaCoCo. Ejecutarlo después de `mvn clean verify`, porque `clean` borra `target/`.

Para reproducir localmente la imagen de CI con el JAR verificado (requiere Docker y Git Bash; no toca la imagen ni los volúmenes de Compose):

```bash
mvn -B clean verify
sha=$(sha256sum target/sensor-service-0.1.0.jar | cut -d ' ' -f 1)
docker build -f Dockerfile.ci --build-arg "COMMIT_SHA=$(git rev-parse HEAD)" --build-arg "JAR_SHA256=$sha" -t sensor-service:build-once-local .
IMAGE=sensor-service:build-once-local EXPECTED_COMMIT=$(git rev-parse HEAD) PYTHON=python bash .github/scripts/smoke-test-image.sh
```

Reportes locales: `target/surefire-reports/`, `target/failsafe-reports/`, `target/site/jacoco/index.html` y `target/pit-reports/index.html`. Consultar [PROGRESS.md](PROGRESS.md) para las métricas medidas y el estado de los gates.

## GitHub público y CI

Repositorio público: [jefer10/sensor-service](https://github.com/jefer10/sensor-service) · [GitHub Actions](https://github.com/jefer10/sensor-service/actions) · [SonarQube Cloud](https://sonarcloud.io/project/overview?id=jefer10_sensor-service). El estado de ejecución y los enlaces verificados se registran en [PROGRESS.md](PROGRESS.md).

`Validate` ejecuta Maven, JaCoCo, PIT, pytest, Helm y Trivy en un runner GitHub-hosted. `Build and scan` no vuelve a compilar ([ADR-019](docs/adr/ADR-019.md)). Descarga el JAR que `Validate` probó, verifica su SHA-256 y lo empaqueta con `Dockerfile.ci`. Luego arranca la imagen contra un PostgreSQL efímero para comprobar `/api/version`, la regla de alerta, el historial y OpenAPI, y por último la analiza con Trivy. El job `Dev image build` construye y prueba el `Dockerfile` de Compose solo cuando cambian `Dockerfile`, `.dockerignore` o `pom.xml`. Los PR se validan con permisos de lectura, sin credenciales de SonarQube Cloud ni publicación. Los reportes de calidad y Trivy quedan como artefactos del run.

1. El proyecto público usa análisis por CI de SonarQube Cloud. `pom.xml` fija el scanner Maven y contiene la organización, la clave y la ruta del XML de JaCoCo. La ejecución de `verify` reúne la cobertura de Surefire y Failsafe en ese XML.
2. GitHub Actions usa el secreto `SONAR_TOKEN` únicamente en los pasos de SonarQube de `main`. `Validate` espera el Quality Gate (*Sonar way*, código nuevo) y luego ejecuta el gate global del [ADR-018](docs/adr/ADR-018.md): análisis del mismo commit, cobertura global ≥80 %, cero vulnerabilidades y seguridad A. Su resultado habilita la publicación. `RELEASE_ENABLED=true` habilita la entrega a GHCR cuando el gate y el escaneo de imagen aprueban.
3. Ejecutar **CI and DevSecOps** en `main`. `Publish to GHCR` recibe la imagen ya analizada, verifica su identidad, publica con tag SHA y registra el digest. La imagen aprobada que se despliega ([run 48191451452](https://github.com/jefer10/sensor-service/actions/runs/48191451452), commit `59eed72`) es `ghcr.io/jefer10/sensor-service@sha256:f09021d0630fb06b228c9a7fe66a7d58df8d5f6517293b5f7332c42b06e0eb41` y el registro la sirve de forma anónima.
4. Exigir `Validate` y `Build and scan` en las revisiones de `main`. El workflow genera un parche de valores Helm y, con `GITOPS_ENABLED=true`, el job `Promote to GitOps` lo promueve a la rama `gitops`. ArgoCD lo despliega en `dev`. Rollback y pausa: [docs/argocd.md](docs/argocd.md#rollback-pausa-y-reanudacion).
5. En la fase del portal, y con autorización, habilitar Pages con fuente GitHub Actions y la variable `PAGES_ENABLED=true`. Verificar la URL y publicar ADR y diagramas interactivos de Archify revisados.

## Kubernetes y ArgoCD

El ambiente `dev` corre en el Kubernetes de Docker Desktop (kubeadm, un nodo). Desde el 2026-12-08 lo gestiona **ArgoCD v3.6.4** a partir de la rama protegida `gitops`, con sincronización automática y `selfHeal`. Guías:

- [docs/kubernetes.md](docs/kubernetes.md): clúster, Secret de PostgreSQL, chart, acceso, backup y restauración.
- [docs/argocd.md](docs/argocd.md): instalación fijada, AppProject, adopción del release y protecciones.

```powershell
kubectl config current-context    # docker-desktop
docker compose stop               # opcional: libera RAM y conserva los volúmenes; nunca usar down -v
kubectl get application sensor-service-dev -n argocd -o jsonpath='{.status.sync.status} {.status.health.status}'
kubectl port-forward --address 127.0.0.1 -n dev svc/sensor-service 8090:8080
kubectl port-forward --address 127.0.0.1 -n argocd svc/argocd-server 8085:443   # consola de ArgoCD
```

Con el `port-forward` activo: <http://127.0.0.1:8090/swagger-ui/index.html> y <http://127.0.0.1:8090/api/version>. Este último debe devolver el commit de la imagen desplegada (`59eed72…`). El Service es `ClusterIP`: ni la API, ni Actuator, ni PostgreSQL se publican fuera del equipo.

`values-prod.yaml` es una configuración propuesta de producción simulada, con dos réplicas: no está desplegada y no es un ambiente de alta disponibilidad. No se ejecuta `helm upgrade` sobre `dev`: los cambios se publican en la rama `gitops` y ArgoCD los aplica.

## Documentación

La documentación se mantiene en Markdown: guías en `docs/` y ADR en `docs/adr/`. MkDocs se retiró ([ADR-020](docs/adr/ADR-020.md)). El portal de GitHub Pages será un sitio estático en HTML, CSS y JavaScript, sin dependencias de compilación, y está pendiente de implementación. Hasta entonces el workflow `Documentation` no publica nada.

Los 13 diagramas interactivos de arquitectura, generados con Archify desde el código y la configuración reales, están en [`docs/architecture/`](docs/architecture/README.md): catálogo, estados, validación y procedimiento de regeneración. Su punto de entrada es [`docs/architecture/html/index.html`](docs/architecture/html/index.html), que funciona sin conexión.

## Pendientes antes de la entrega

- Definir la estrategia de migraciones para PostgreSQL. El SQL del MVP crea la estructura inicial si no existe.
- Seguridad de API de demostración y ngrok; no abrir consolas de administración ni métricas.
- Prometheus/Grafana, HPA con Metrics Server y k6 (ampliaciones opcionales).
- Publicar reportes revisados, portal con los diagramas Archify y video. Reemplazar placeholders.
- Revisar y actualizar periódicamente las versiones, los digests de las imágenes y los resultados de escaneo.

El entorno de desarrollo se ha validado con Docker Compose. Consultar el estado de la publicación, el portal y Kubernetes en [PROGRESS.md](PROGRESS.md).
