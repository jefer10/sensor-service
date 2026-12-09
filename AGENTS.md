# AGENTS.md — Sensor Service / Actividad 3 K8S

## Propósito y forma de trabajo

Continuar el proyecto académico de arquitectura de software de la Universidad de La Sabana. Responder en español, explicar el propósito de los comandos y guiar paso a paso. Trabajar sobre el proyecto existente, inspeccionar archivos y `git status` antes de editar y conservar cambios del usuario. Justificar y consultar cualquier cambio de arquitectura, tecnología importante, requisito o costo.

Priorizar un MVP funcional. Durante cada etapa explicar qué se modifica, por qué y qué objetivo cumple en el proceso para que el usuario pueda aprender. Validar cada etapa y registrar cambios, comandos, resultados, errores, decisiones, pendientes, commit y siguiente actividad. Mantener un presupuesto de 0 COP adicionales en cuotas gratuitas, sin incluir equipo, electricidad, internet ni suscripciones existentes.

## Requisitos de la Universidad

- Microservicio funcional e individualmente desplegable con Docker y Kubernetes.
- Chart Helm con valores por defecto y overrides de entornos.
- ArgoCD en Kubernetes con Application declarativa, repositorio Git y Helm.
- CI/CD automático ante commits en la rama configurada. Debe construir y desplegar.
- Entregar código fuente y video del resultado, con documentación clara y código organizado y comentado donde aporte valor.
- Rúbrica de 15 puntos: 5 por construcción/Docker/Helm/Kubernetes/ArgoCD, 5 por automatización/código/video y 5 por documentación/estructura/video. Tiempo académico previsto de 4 horas. Las ampliaciones no son requisitos de la guía.

## Dominio, código y estructura

`sensor-service` gestiona mediciones IoT simuladas. No comprar dispositivos. El artefacto apunta a Java 17 con Maven y Spring Boot. Consultar `pom.xml` para las versiones. Se puede compilar desde el JDK 21 local manteniendo el objetivo 17.

| Ruta | Responsabilidad |
| --- | --- |
| `src/main/java/co/edu/demo/sensor/api` | HTTP, contratos y validación, incluidos los controladores de mediciones y de versión |
| `src/main/java/co/edu/demo/sensor/application` | Casos de uso, modelo de medición y puerto `MeasurementRepository` |
| `src/main/java/co/edu/demo/sensor/domain` | Regla `TemperaturePolicy`, independiente de Spring y JDBC |
| `src/main/java/co/edu/demo/sensor/infrastructure` | Adaptador `JdbcMeasurementRepository` que implementa el puerto y accede a PostgreSQL |
| `src/main/resources` y `src/test/java` | Configuración, esquema y pruebas |
| `Dockerfile` y `compose.yaml` | Imagen y entorno de desarrollo con Docker Compose |
| `Dockerfile.ci` y `Dockerfile.ci.dockerignore` | Imagen de CI que empaqueta el JAR verificado, sin recompilar ([ADR-019](docs/adr/ADR-019.md)) |
| `helm/`, `argocd/`, `.github/workflows/` | Despliegue declarativo y automatización |
| `docs/` | Guías, arquitectura, evaluación y ADR, fuente del portal estático |
| `.github/scripts`, `src/test/python` y `pyproject.toml` | Scripts Python de CI, sus pruebas pytest y configuración de cobertura |
| `CLAUDE.md` | Importa este archivo para Claude Code sin duplicarlo |

El controlador delega en el servicio de aplicación, que usa la política de dominio y el puerto de persistencia. Mantener esta dirección de dependencias y el servicio stateless. Usar paquetes en minúsculas, clases en PascalCase, métodos y variables en camelCase y nombres de pruebas que describan el comportamiento. Aplicar validación en HTTP y restricciones de integridad en la base. Mantener los contratos, las consultas parametrizadas y la precisión de microsegundos de `recordedAt`. Evitar dependencias y abstracciones innecesarias.

- `POST /api/v1/sensors/{sensorId}/measurements` registra una medición.
- `GET /api/v1/sensors/{sensorId}/measurements` recupera el historial.
- `GET /api/version` informa versión y SHA de la imagen desplegada.
- `/swagger-ui/index.html` sirve Swagger UI y `/v3/api-docs` expone OpenAPI.
- Actuator usa el puerto interno 8081 con salud, readiness, liveness y métricas.
- Una temperatura estrictamente mayor a 40 °C genera alerta. Conservar las regresiones de 39,9, 40 y 40,1 °C.

## Arquitectura acordada

**Opción A.** CI en GitHub-hosted Runner, GitHub público, SonarQube Cloud, GHCR y GitHub Pages. Sin runner propio ni servidor SonarQube local. Docker Compose sirve para desarrollo con API y PostgreSQL. El despliegue académico se realiza en Kubernetes local mediante Docker Desktop, Helm y ArgoCD.

En Kubernetes, el Service enruta al Deployment de la API. Usar probes, recursos, configuración diferenciada por ambiente y ConfigMaps cuando haya configuración no sensible que separar. Dev usa una réplica y prod simulado dos. Usar rolling updates. PostgreSQL usa un StatefulSet de una réplica y almacenamiento persistente mediante PVC/PV, compartido por las réplicas de la API. Un volumen no equivale a un backup y el clúster depende del equipo que lo ejecuta.

Prometheus y Grafana son ampliaciones de observabilidad, con acceso local protegido. Metrics Server y los requests de CPU habilitan el HPA opcional de 2 a 4 réplicas. Evitar que réplicas fijas compitan con el HPA. Usar k6 para las pruebas de carga previstas tras el MVP y registrar el consumo real.

Operación del clúster local ([guía](docs/kubernetes.md)): verificar antes que el contexto sea `docker-desktop`. En `dev`, el Service es ClusterIP y el acceso de pruebas es `kubectl port-forward --address 127.0.0.1` en el puerto 8090. Crear el Secret `sensor-db` enviando la contraseña por stdin, nunca por argumentos ni salida, y no sobrescribirlo si ya existe. `kubectl exec` falla en este Docker Desktop: usar `docker exec` sobre el contenedor de Kubernetes. Antes de borrar el PVC o el namespace `dev`, o de ejecutar `helm uninstall`, pedir autorización y hacer un backup. ArgoCD v3.6.4 ([guía](docs/argocd.md)) es el único gestor de `dev` desde el 2026-12-08: no ejecutar `helm upgrade` ni `helm uninstall` sobre ese namespace. Los cambios llegan por la rama protegida `gitops`. Su consola solo se usa por `port-forward` en `127.0.0.1:8085`. Mantener `prune: false` hasta revisar los recursos que podría eliminar. Conservar `.gitattributes` con `eol=lf` en `helm/`, porque el checksum de configuración depende de los finales de línea. El job `Promote to GitOps` es el único escritor automático de `gitops`: usa `GITHUB_TOKEN` con `contents: write` solo en ese job y nunca force push, y depende de `GITOPS_ENABLED`. Un rollback es un `git revert` en `gitops` más `"paused": true` en `deploy/promotion.json`. No crear PAT ni relajar la protección de `gitops` sin autorización. Medir la disponibilidad con la sonda dentro del clúster, no con `port-forward`.

El acceso remoto de evaluación usa ngrok Agent en Windows y un dominio de desarrollo sujeto al plan gratuito. Proteger la API con autenticación o una política de acceso antes de abrir el túnel. El agente apunta al Service mediante LoadBalancer local o port-forward cuando corresponda. El profesor evalúa la API si el PC, el clúster y el túnel están disponibles.

## Pruebas y Quality Gates

- Usar JUnit y Mockito para dominio y aplicación, MockMvc para contratos, validación y errores HTTP, y Testcontainers para PostgreSQL real. Surefire ejecuta pruebas unitarias y de API aislada. Failsafe ejecuta `*IT` durante `verify`. Las pruebas de integración aprovisionan y limpian su propia base sin depender de Compose. Confirmar en el estado vigente cuáles de estas suites ya están implementadas.
- JaCoCo mide instrucciones a nivel global y de dominio. Mantener durante `verify` los gates de líneas de dominio ≥80 % e instrucciones globales ≥80 %, con objetivo de instrucciones de dominio de 100 %. Conservar el alcance y las clases para evitar inflar la métrica.
- PIT y el plugin JUnit5 mantienen el umbral de mutación de 80 % sobre la lógica de dominio. Analizar supervivientes y ampliar a aplicación solo si aporta valor. Informar el alcance medido. No se requiere Arcmutate Spring para la política independiente.
- Probar los scripts Python de `.github/scripts` con pytest y pytest-cov en `src/test/python`, con cobertura mínima de 80 % sin contar el código de pruebas. Usar mocks o archivos temporales y no depender de credenciales ni servicios reales. Todo script nuevo de CI incorpora sus pruebas. Instalar dependencias Python desde lockfiles con hashes, con `--only-binary :all: --require-hashes`, y regenerarlas con el comando documentado en cada `requirements-*.in`.
- *Sonar way* solo evalúa código nuevo y el plan gratuito no admite gates personalizados. `sonar-overall-gate.py` exige en `main`, antes de publicar, un análisis del mismo commit, cobertura global ≥80 %, cero vulnerabilidades abiertas y seguridad A ([ADR-018](docs/adr/ADR-018.md)).
- Exigir compilación exitosa, todas las pruebas unitarias y de integración aprobadas, Quality Gate de SonarQube Cloud en verde, duplicación de código nuevo ≤3 %, cero vulnerabilidades críticas detectadas y validaciones Helm y Docker exitosas. Trivy bloquea imágenes con hallazgos críticos según la configuración vigente. No reportar un gate externo como aprobado sin su resultado.
- Mantener organización, proyecto, scanner Maven fijado y ruta del XML combinado de JaCoCo en `pom.xml`. En `ci.yml`, usar `SONAR_TOKEN` desde GitHub Secrets únicamente en `main` y esperar el Quality Gate antes de habilitar la publicación. El proyecto usa análisis por CI.
- Publicar únicamente reportes revisados de JaCoCo, PIT y Trivy. Enlazar evidencias de Actions y SonarQube, registrando versión y retención.

## Git, CI/CD y seguridad

- Crear un primer commit local con una línea base real. Usar `main` y Conventional Commits. Hacer commits pequeños por responsabilidad, al finalizar una etapa validada. No reconstruir historia ni usar identidades inventadas. Revisar índice y secretos antes de cada commit. Validar el flujo de branches y PR antes de publicar.
- Solicitar la revisión y aprobación explícita del usuario antes de integrar cada PR. Una autorización anterior o puntual no es un permiso permanente. Otra modalidad requiere autorización expresa del usuario.
- Relacionar Issue → rama → PR revisado → SHA en `main` → run de GitHub Actions → pruebas/gates → imagen GHCR con SHA inmutable y/o digest → commit en `gitops` → revisión y sync de ArgoCD → rolling update en Kubernetes → salud y `/api/version`.
- Aplicar *Build Once*: la imagen publicada contiene el JAR que `mvn verify` probó en `Validate`, transferido como artefacto y verificado por SHA-256 en cada paso. `Dockerfile.ci` no compila. Antes de Trivy, la imagen pasa la prueba funcional `smoke-test-image.sh`. Mantener sincronizados la imagen base y el usuario de `Dockerfile` y `Dockerfile.ci`.
- Usar GitHub Actions para compilar, ejecutar Maven/JaCoCo/PIT, consultar SonarQube Cloud, validar Helm, construir y escanear con Trivy. Publicar solo tras los gates. En la fase CI/DevSecOps generar un parche Helm como artefacto, sin escribir en `gitops`. La automatización de esa rama requiere validar antes la estrategia, el token, los permisos, las protecciones y la prevención de bucles. Los PR validan con permisos de lectura y sin secretos privilegiados.
- ArgoCD consulta Git mediante conexión saliente. CI carece de acceso y credenciales del clúster. No ejecutar código sin revisión en el PC. Registrar SHA de código, run ID, digest/imagen, revisión GitOps, sync de ArgoCD y versión real. El éxito de CI y el de CD requieren evidencias propias. Si el PC está apagado, CI puede avanzar y la sincronización local queda pendiente.
- Usar GitHub Secrets y Kubernetes Secrets aprovisionados fuera de Git. Revisar logs y archivos candidatos. Excluir `.env`, credenciales, claves, artefactos y temporales. No revelar secretos ni exponer PostgreSQL, Kubernetes, ArgoCD, Docker Engine, métricas o consolas a Internet.
- No publicar, crear remotos, hacer push, activar túneles públicos, contratar recursos ni eliminar recursos o datos sin permiso. En particular, no usar `docker compose down -v`. Si Compose y Kubernetes necesitan el mismo puerto o RAM, detener Compose con `docker compose stop` y conservar el volumen. Diagnosticar conflictos de puerto antes de cambiar valores. Para datos locales, usar una contraseña de desarrollo exclusiva y conservar un `.env` existente. Nunca imprimirlo.
- Fijar versiones compatibles de dependencias, acciones e imágenes. Usar SHA completo para acciones y verificar las sumas de los binarios descargados para CI. Revisar cuotas, permisos, seguridad y disponibilidad antes de habilitar servicios. Evitar que Helm y ArgoCD gestionen a la vez los mismos recursos. Validar acceso, persistencia, recuperación y rollout con la imagen aprobada.

## ADR, Archify y portal

Conservar los [ADR numerados](docs/adr/index.md) sobre arquitectura, operación, trazabilidad y licencia. Cada ADR debe incluir identificador, título, fecha, estado, contexto, problema, alternativas, decisión, justificación, beneficios, desventajas, riesgos, consecuencias y referencias. Mantener identificadores y decisiones. Si se sustituye una decisión, documentar el ADR sucesor y el motivo. El repositorio y la documentación original del proyecto usan Apache-2.0 según el ADR-017.

Verificar Archify desde su fuente oficial antes de ejecutarlo. Generar diagramas HTML interactivos desde la implementación real y rotular los componentes propuestos. Cubrir solución, componentes, despliegue, CI/CD, GitOps, secuencias, persistencia, observabilidad y acceso remoto. Mantener como referencias la vista de despliegue objetivo y la vista de capas del microservicio aportadas por el usuario. No afirmar automatización por agente sin verificar configuración y cuota.

MkDocs se retiró ([ADR-020](docs/adr/ADR-020.md)). El portal estático en HTML, CSS y JavaScript, sin generador, framework ni backend, se publica en GitHub Pages y reúne arquitectura, ADR, guías, pipeline, reportes revisados, historial de despliegues, versiones, observabilidad, estado, changelog, código fuente, Swagger mediante ngrok y video. Usar los Markdown como fuente, verificar enlaces y navegación y evitar duplicados. El README destaca la URL de Pages, provisional hasta publicarse, y enlaza Swagger, Actions y SonarQube cuando estén disponibles. El workflow de documentación es independiente. No modificar `ci.yml` ni otros archivos fuera de su `paths-ignore` en cambios solo de documentación: un push a `main` que dispare CI publica una imagen y la promueve a `gitops`.

## Continuación y registro

1. Leer este archivo, [PROGRESS.md](PROGRESS.md), [CHANGELOG.md](CHANGELOG.md), [README.md](README.md) y los ADR relevantes.
2. Revisar `git status`, el código y las evidencias. Identificar la última etapa validada y la siguiente pendiente.
3. Implementar en el orden acordado, resolver fallos y verificar regresiones. Actualizar PROGRESS, CHANGELOG y las guías o ADR afectados. Registrar el commit.
4. El progreso diario y los comandos de la fase viven en PROGRESS. Las reglas y decisiones duraderas se mantienen aquí. El historial de producto se registra en CHANGELOG conforme a Keep a Changelog y SemVer.
