# Estado de implementación

- **Última actualización** 2026-12-09 (America/Bogota).
- **Proyecto** Sensor Service, Actividad 3 de Arquitectura de Software de la Universidad de La Sabana. API de mediciones IoT simuladas con Java, Spring Boot, JDBC y PostgreSQL.
- **Fase actual** Kubernetes, Helm y ArgoCD. Etapas 1 a 4 integradas (PR #10 a #17). **Etapa 4 validada** y **terminación ordenada validada**: 0 solicitudes fallidas en tres actualizaciones entre versiones con `preStop`, incluido un rollback. Antes hubo 2,57 s y 3,16 s sin respuesta. Pendiente: confirmación del cambio de la contraseña de ArgoCD. **Fase 5 (documentación visual)** iniciada el 2026-12-09: MkDocs retirado por decisión del usuario ([ADR-020](docs/adr/ADR-020.md)). PR #19 integrado (`1000876`) sin disparar CI ni promoción. Archify v3.3.5 instalado y verificado ([ADR-014](docs/adr/ADR-014.md)); 13 vistas generadas, validadas y aprobadas por el usuario; revisión visual definitiva aprobada el 2026-12-09; integradas en `main` con el PR #20 (`af2cbf5`). Portal estático implementado, integrado y verificado en GitHub Pages. La evidencia está en el cierre de la Fase 5.
- **Estado general** El usuario validó el cierre de CI, DevSecOps y *Build Once* ([ADR-019](docs/adr/ADR-019.md)), integrado en `main` con el PR #9 (`9f972f0`). Línea base aprobada: [run 48191451452](https://github.com/jefer10/sensor-service/actions/runs/48191451452) sobre `59eed72`, 25 pruebas Java, 70 pruebas Python, PIT aprobado, SonarQube con 99,6 % de cobertura global, 0 vulnerabilidades y seguridad A, Trivy sin hallazgos bloqueantes. Imagen `ghcr.io/jefer10/sensor-service@sha256:f09021d0630fb06b228c9a7fe66a7d58df8d5f6517293b5f7332c42b06e0eb41`. `RELEASE_ENABLED=true`.
- **Agentes** Codex y Claude Code comparten `AGENTS.md`. `CLAUDE.md` solo lo importa.
- **Línea base** `941ff15`, `chore: registra la línea base funcional`. Consultar el último commit de implementación con `git log -1 --oneline`.

## Estado por componente

| Componente | Estado | Evidencia o siguiente comprobación |
| --- | --- | --- |
| Java y Maven | COMPLETADO Y VALIDADO | JDK 21.0.11 local, Maven 3.9.16 y bytecode del artefacto versión 61 (Java 17). Spring Boot 4.0.10 conforme al POM |
| Git y licencia | COMPLETADO Y VALIDADO | [Repositorio público](https://github.com/jefer10/sensor-service) e Issues habilitados. Primer push con 10 commits, desde `941ff15` hasta `3f6758b`. GitHub reconoce Apache 2.0 y `AGENTS.md` se versiona saneado |
| Protección de `main` | COMPLETADO Y VALIDADO | Pull requests obligatorios, `Validate` y `Build and scan` requeridos, rama actualizada y conversaciones resueltas. Aplica a administradores. Bloquea force push y eliminación, con cero aprobaciones mínimas para el flujo individual |
| GitHub Projects | PENDIENTE | GitHub CLI está autenticado. El token actual carece del permiso `project` para crear o vincular un proyecto |
| Pruebas unitarias y REST | COMPLETADO Y VALIDADO | 21 pruebas aprobadas con Surefire (25 en total con Failsafe en el run 48191451452), incluidas 14 con MockMvc. Gates de dominio y cobertura global de JaCoCo aprobados, PIT 3/3 en dominio |
| Integración con PostgreSQL | COMPLETADO Y VALIDADO | 4 pruebas con Failsafe y Testcontainers 2.0.5, PostgreSQL 16.16 por digest. Base efímera en loopback, separada de Compose. Se comprobó su eliminación automática |
| Docker y Docker Compose | COMPLETADO Y VALIDADO | Motor 29.6.1, Compose 5.3.0 y Temurin 17.0.21.1. Configuración, construcción y actualización local de la API verificadas. Puerto `127.0.0.1:8080`. El SHA de `/api/version` coincide con la etiqueta OCI de la imagen |
| PostgreSQL 16 | COMPLETADO Y VALIDADO | Contenedor `healthy`. Las tres mediciones de `smoke-1716db3709` se recuperaron después de reiniciar la API y la base y se volvieron a consultar durante esta fase. Volumen `sensor-service_sensor_data` |
| Swagger, REST y Actuator | COMPLETADO Y VALIDADO | Swagger y OpenAPI HTTP 200. En Swagger, POST HTTP 201 y GET de historial y versión HTTP 200. Readiness interna `UP` en 8081 |
| Herramientas auxiliares | COMPLETADO Y VALIDADO | kubectl cliente 1.36.1, Helm 4.3.3, Python 3.13.3, pip 25.0.1, Node.js 24.14.0 y npm 11.9.0. Helm está instalado por WinGet y no figura en el PATH: se invoca con la ruta completa |
| Helm | COMPLETADO Y VALIDADO | Release `sensor-service` revisión 2 `deployed` en `dev`, con la imagen por digest `f09021d0…` y `/api/version` = `59eed72`. Prod solo se valida por render ([ADR-005](docs/adr/ADR-005.md)) |
| Kubernetes local | COMPLETADO Y VALIDADO | Docker Desktop kubeadm, 1 nodo `docker-desktop` `Ready`, v1.36.1. Componentes del sistema en `Running`, `/readyz` aprobado y StorageClass `hostpath (default)`. Detalle en la sección *Fase Kubernetes, Helm y ArgoCD* |
| ArgoCD | COMPLETADO Y VALIDADO | v3.6.4 en `argocd`. `sensor-service-dev` en `Synced` y `Healthy` sobre `gitops` `8e68645` (imagen `65e0f5e`), adopción sin recrear recursos y `selfHeal` demostrado. Promoción automática desde CI y rollback por Git validados. AppProject `default` restringido ([guía](docs/argocd.md)). Pendiente: cambio de la contraseña inicial |
| GitHub Actions | COMPLETADO Y VALIDADO | [run 48191451452](https://github.com/jefer10/sensor-service/actions/runs/48191451452) de `main`, SHA `59eed72` (PR #8): `Validate`, `Build and scan`, `Publish to GHCR` y `Prepare Helm patch` en `success`, con *Build Once*. `RELEASE_ENABLED=true` |
| GHCR | COMPLETADO Y VALIDADO | Imagen aprobada: `ghcr.io/jefer10/sensor-service:59eed72eb3b722c421bdda5ab8620f10e1a3461b`, digest `sha256:f09021d0630fb06b228c9a7fe66a7d58df8d5f6517293b5f7332c42b06e0eb41`, con la etiqueta del SHA-256 del JAR `56dc79bb…`. Imágenes anteriores: `9bf8082` (`sha256:39b47df9…bdc8278`) y `fcdbbff` (`sha256:3b02a953…491ba2`) |
| Pruebas Python de CI | COMPLETADO Y VALIDADO | 70 pruebas en Actions y en local, con 100 % de cobertura de `.github/scripts`. XML importado por SonarQube Cloud |
| Gate global de SonarQube | COMPLETADO Y VALIDADO | Bloqueó la publicación en los runs 48174765054, 48188977661 y 48190260666 y aprobó en el [run 48191451452](https://github.com/jefer10/sensor-service/actions/runs/48191451452) (análisis `e39cae87`: 0 vulnerabilidades, seguridad A, cobertura 99,6 %) ([ADR-018](docs/adr/ADR-018.md)) |
| Trivy | COMPLETADO Y VALIDADO | v0.77.0 verificado por SHA-256 y ejecutado localmente y en Actions. Fuente y Helm renderizado: 81 hallazgos de configuración. Imagen: 148 vulnerabilidades de gravedad media o baja. Cero críticos y cero secretos detectados en ambos reportes. Se conservan todos los hallazgos |
| SonarQube Cloud | COMPLETADO Y VALIDADO | Análisis `e39cae87-33f1-46a5-aa97-2b1424502615` sobre `59eed72`: Quality Gate OK, cobertura global 99,6 %, 0 vulnerabilidades, seguridad A, duplicación 0 %. Los 7 hallazgos de la fase de calidad figuran como FIXED |
| MkDocs local | RETIRADO | Validado antes con `mkdocs build --strict`. Retirado el 2026-12-09 por decisión del usuario ([ADR-020](docs/adr/ADR-020.md)). Se conservan los Markdown y los ADR |
| GitHub Pages | PENDIENTE | Pages no está habilitado y `PAGES_ENABLED` no existe (verificado el 2026-12-09). El workflow `Documentation` bloquea la publicación hasta que exista el portal estático |
| Archify | IMPLEMENTADO SIN VALIDAR | v3.3.5 verificado e instalado ([ADR-014](docs/adr/ADR-014.md)). 13 vistas desde el commit `1000876`, con gates de Archify y referencias al repositorio aprobados, organización y validaciones aprobadas por el usuario y estructura definitiva preparada en [`docs/architecture/`](docs/architecture/README.md). Revisión visual definitiva aprobada. Falta la integración del PR |
| Observabilidad | EN PROGRESO | Readiness de Actuator validada. Endpoint de métricas configurado, pendiente comprobar su consumo. Prometheus, Grafana, Metrics Server, HPA y k6 pendientes |
| ngrok y video | PENDIENTE | Se requieren autorización para el túnel, protección de la API, URL verificable y evidencia del despliegue |

Los estados **COMPLETADO Y VALIDADO**, **IMPLEMENTADO SIN VALIDAR**, **EN PROGRESO**, **PENDIENTE**, **BLOQUEADO** y **RETIRADO** aplican al alcance indicado en cada fila.

## Resultados de las pruebas

`mvn --offline -B -ntp clean verify` aprobó 21 pruebas de Surefire (5 de la política de temperatura, 2 de aplicación y 14 de la API con MockMvc) y 4 de Failsafe, con 0 fallos, 0 errores y 0 omitidas. JaCoCo aprobó los dos gates de Maven: mínimo 80 % de líneas en `TemperaturePolicy` y mínimo 80 % de instrucciones globales. La integración verifica POST y GET contra PostgreSQL real, orden e aislamiento por sensor, precisión del timestamp almacenado, rechazo HTTP sin escritura y restricciones de integridad de PostgreSQL.

| JaCoCo 0.8.14, instrucciones | Línea base antes de ajustar `recordedAt` | Medición vigente |
| --- | ---: | ---: |
| Global | 52/197 (26 % en el HTML) | 196/201 (97,5 %) |
| Dominio | 8/8 (100 %) | 8/8 (100 %) |
| Aplicación | 89 % en el HTML | 53/53 (100 %) |
| API | 0 % | 44/44 (100 %) |
| Infraestructura | 0 % | 88/88 (100 %) |
| Paquete raíz | 0 % | 3/8 (37,5 %) |

La línea base posterior al ajuste de `recordedAt` cubrió 56/201 instrucciones globales (27,9 %) y 48/53 en aplicación (90,6 %). La suite con MockMvc cubrió 108/201 instrucciones (53,7 %) antes de incorporar PostgreSQL de prueba.

`mvn --offline -B pitest:mutationCoverage` aprobó el umbral de 80 % con 100 % de Mutation Coverage y 100 % de Test Strength en `TemperaturePolicy`. Eliminó los 3 mutantes y no hubo supervivientes. PIT registró cobertura de líneas 1/2 en la clase mutada. Ese indicador es distinto de la cobertura de instrucciones de JaCoCo. Reportes locales en `target/site/jacoco/` y `target/pit-reports/`.

En la prueba local de HTTP, 39,9 y 40 °C devolvieron `alert=false` y 40,1 °C devolvió `alert=true`. Humedad 101 y humedad ausente devolvieron HTTP 400. POST y GET devolvieron la misma marca temporal con precisión de microsegundos tras la corrección.

La validación final de Compose reconstruyó la API con `COMMIT_SHA=5a51a9bd0656334d961ebe39e47aefa1fa64a9df`. `/api/version` devolvió ese SHA y la versión `0.1.0`. Se comprobó la misma revisión en la etiqueta OCI, Swagger y OpenAPI HTTP 200, readiness `UP` y los casos POST 201, GET 200 y POST 400 con `smoke-sha-29be72a7`. Compose conservó PostgreSQL, el volumen `sensor-service_sensor_data` y los tres registros de la prueba anterior.

## Problemas, soluciones y controles

- [x] Alinear el POM a Java 17, como ya lo exigían el Dockerfile y el runner de CI. JDK 21 permanece disponible en Windows.
- [x] Normalizar los timestamps a microsegundos antes del INSERT. El valor de POST y el leído de PostgreSQL conservan la misma precisión.
- [x] Proteger la configuración local. `.env` existe y `git check-ignore` confirma su exclusión junto con `target`, credenciales de ejemplo, claves y temporales. `.env.example` mantiene el valor vacío. Se excluyeron los archivos auxiliares de la herramienta local `.github/modernize/`.
- [x] Validar el chart con Helm sin aplicar recursos. El ejecutable existe aunque no figure en el PATH de esta terminal.
- [x] Registrar la línea base en Git con la identidad del perfil de GitHub configurada solo en este repositorio y su dirección `noreply`.
- [x] Agregar regresiones de aplicación para la precisión de `recordedAt` y la consulta por sensor.
- [x] Verificar con MockMvc el JSON, los códigos HTTP y el rechazo de campos, identificadores y JSON inválidos. Spring MVC aplica `HandlerMethodValidationException` al validar la ruta junto con el cuerpo.
- [x] Incorporar Testcontainers y Failsafe con PostgreSQL propio de las pruebas. `RestTestClient` usa una referencia de tipo parametrizada para deserializar el historial.
- [x] Activar y verificar el gate del 80 % global. Última medición 97,5 % (196/201 instrucciones).
- [x] Comprobar la versión desplegada en Compose por SHA y verificar la persistencia durante la actualización de la API.
- [x] Relacionar los criterios de la Actividad 3 con la [evidencia actual y pendiente](docs/evaluation.md), a partir de la guía académica adjunta. La compilación del portal local pasó.
- [ ] Preparar licencia con el usuario, configurar CI y dependencias externas después de la autorización de publicación.
- [ ] Completar despliegue, GitOps, documentación, Archify, Pages, observabilidad, túnel y video según el orden acordado.

**Riesgos y deuda:** la API local carece de autenticación, la cadena CI/GitOps aún no tiene una ejecución externa, PostgreSQL requiere estrategia de migraciones y réplica/backup según el objetivo futuro. El clúster y ngrok dependen del PC. La revisión de versiones, digests y hallazgos de Trivy corresponde a la fase de publicación. El esquema SQL inicial y los dos modelos de almacenamiento (Compose y StatefulSet) requieren validaciones propias.

## Auditoría y CI/DevSecOps

- `mvn --offline -B -ntp clean verify` y `mvn --offline -B -ntp pitest:mutationCoverage` volvieron a confirmar 25 pruebas aprobadas, 196/201 instrucciones globales y 8/8 en dominio, con tres mutantes eliminados. Se conservaron los umbrales del 80 %.
- La revisión final previa al push inspeccionó 10 commits y 99 blobs distintos. Gitleaks 8.30.1, con salida redactada, analizó el historial y los 62 archivos publicados sin detectar secretos. Se verificó la exclusión de `.env`, temporales, binarios y configuraciones locales. Helm toma las credenciales de PostgreSQL por `secretKeyRef`.
- `actionlint` 1.7.12 validó los dos workflows. Helm 4.3.3 validó valores por defecto, dev, prod y el render por digest. Se mantiene la etiqueta para valores de desarrollo. Los hallazgos no bloqueantes de Trivy se conservan en el reporte para su revisión.
- El Dockerfile con imágenes base fijadas por digest compiló localmente. Se comprobó Temurin 17 y usuario `10001:10001` en la imagen candidata, con cero hallazgos bloqueantes de Trivy. Los volúmenes de Compose se mantuvieron.
- MkDocs pasó `build --strict` y renderizó el ADR-017 y la página de evaluación. GitHub Pages se conserva como publicación posterior junto con los diagramas revisados de Archify.
- El [run 48159794668](https://github.com/jefer10/sensor-service/actions/runs/48159794668) confirmó por artefactos 21 pruebas de Surefire y 4 de Failsafe, 196/201 instrucciones cubiertas globalmente y 8/8 en dominio, y 3 mutantes eliminados. Los artefactos de calidad y Trivy conservan 14 días de retención. El repositorio aplica permisos predeterminados de lectura para Actions.

## Fase de calidad y seguridad (2026-12-08)

Ramas `fix/sonar-vulnerabilidades` (PR #3, integrado como `b6e1823`) y `fix/sonar-path-allowlist` (segunda iteración de S8707). Los hallazgos se consultaron en la API pública de SonarQube Cloud (`api/issues/search?types=VULNERABILITY`) sobre el análisis `3d1ffd98`. No había security hotspots, bugs ni code smells abiertos.

| # | Archivo y línea | Regla | Severidad | Causa | Riesgo | Corrección | Resultado |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1-2 | `.github/scripts/prepare-helm-preview.py` L15 y L24 | `pythonsecurity:S8707` path injection | MAJOR, seguridad alta | Lee y escribe la ruta recibida en `sys.argv` sin validarla | Un argumento manipulado, por una persona o un agente, podría leer o sobrescribir archivos fuera del checkout | Iteración 1: `ci_paths.confined_path` (`realpath` + `commonpath`). Iteración 2: ruta constante del chart, sin argumento | Iteración 1 **no cerró** el hallazgo (análisis `1dd7ccb0`). Iteración 2 probada localmente, pendiente del análisis en `main` |
| 3-4 | `.github/scripts/trivy-report.py` L11 y L14 | `pythonsecurity:S8707` | MAJOR, seguridad alta | Escribe el reporte y lee los escaneos desde rutas de `sys.argv` | Escritura o lectura fuera de las carpetas del runner | Iteración 1: confinamiento al checkout y `RUNNER_TEMP`. Iteración 2: nombres de una lista cerrada, se abre la constante y el workflow ejecuta el script desde `RUNNER_TEMP` | Igual que 1-2 |
| 5 | `.github/workflows/pages.yml` L29 | `githubactions:S8541` | MAJOR, seguridad media | `pip install` sin `--only-binary :all:` | Una distribución sin wheel ejecutaría su `setup.py` en el runner con permisos de Pages | Instalación solo con wheels; comprobado con `pip download --only-binary :all:` para Linux y Python 3.12 | **Cerrado** (FIXED) en el análisis `1dd7ccb0` |
| 6 | `.github/workflows/pages.yml` L29 | `githubactions:S8544` | MAJOR, seguridad media | Solo `mkdocs-material` estaba fijado; las 28 dependencias transitivas no | Una versión comprometida o alterada se instalaría sin detección | Lockfile `requirements-docs.txt` con hashes generado con `uv` y `--require-hashes` | **Cerrado** (FIXED) en `1dd7ccb0` |
| 7 | `.github/scripts/install-trivy.sh` L11 | `shell:S6506` | MAJOR, seguridad media | `curl --location` sin restringir el protocolo de las redirecciones | Degradación a HTTP en una redirección. La suma SHA-256 ya impedía usar un binario alterado | `--proto '=https' --proto-redir '=https' --tlsv1.2` | **Cerrado** (FIXED) en `1dd7ccb0` |

Ningún hallazgo se marcó como falso positivo ni se desactivaron reglas. La página pública de reglas de Sonar ya no está disponible: las correcciones siguen el patrón estándar de cada regla y se dan por cerradas solo cuando SonarQube las cierre.

**Por qué falló la iteración 1 de S8707:** el flujo de taint del análisis `1dd7ccb0` muestra `sys.argv` → `confined_path` (`ci_paths.py` L27-L36) → `open`. SonarQube no reconoce esa función como sanitizador, porque devuelve el mismo valor recibido. La iteración 2 elimina la ruta controlable: `prepare-helm-preview.py` usa la constante `helm/sensor-service/values.yaml`, y `trivy-report.py` compara el argumento con una lista cerrada y abre el elemento constante. `ci_paths.py` se eliminó.

**Run de `main` tras el PR #3:** [run 48174765054](https://github.com/jefer10/sensor-service/actions/runs/48174765054) sobre `b6e1823`, con `RELEASE_ENABLED=false` por decisión del usuario. Maven, PIT, pytest, Helm, Trivy y Quality Gate *Sonar way* aprobados (cobertura de código nuevo 100 %). El gate global **falló como se esperaba**: 4 vulnerabilidades y seguridad C. Cobertura global 32,1 % → 99,5 % (153 líneas a cubrir, 1 sin cubrir), con el XML Python importado. No se publicó ninguna imagen.

**Run del PR #3:** [run 48173333608](https://github.com/jefer10/sensor-service/actions/runs/48173333608). El primer intento falló por HTTP 429 de Maven Central al descargar el POM padre, porque el cambio de `pom.xml` invalidó la caché de Maven. El segundo intento aprobó con 53 pruebas Python en Linux.

**Otros hallazgos de la revisión:** el SHA de `actions/configure-pages` en `pages.yml` estaba truncado (36 caracteres) y no existía, así que Pages habría fallado al habilitarse. Se corrigió con el commit del tag v6.0.0. Las otras ocho acciones coinciden con su tag. Al pasar la instalación a `--only-binary :all:` apareció un error de YAML (`: ` en un escalar plano), detectado al parsear los workflows y corregido con `run: |`.

**Revisión del pipeline:** se conservan el evento `pull_request` (sin `pull_request_target`), los permisos de lectura por defecto, `packages: write` solo en `Publish to GHCR`, `persist-credentials: false`, `SONAR_TOKEN` solo en los pasos de `main` y la publicación solo desde `main` con `RELEASE_ENABLED`. Los PR de forks no reciben secretos. El token de Sonar llega al gate global por variable de entorno y no se imprime.

**Análisis automático de SonarQube:** desactivado. El usuario lo confirmó con una captura de **Administration → Analysis Method** el 2026-12-08: el interruptor *Automatic analysis* está apagado y la página indica que el análisis se realiza desde CI.

**Validaciones locales:** `mvn -B -ntp clean verify` con 21 Surefire y 4 Failsafe aprobadas, JaCoCo 196/201 instrucciones (97,5 %) y 23/24 líneas; `mvn -B -ntp pitest:mutationCoverage` con 3/3 mutantes eliminados; `python -m pytest` con 52 aprobadas, 1 omitida y 100 % de cobertura (51 aprobadas tras la segunda corrección); `mkdocs build --strict` aprobado; YAML de ambos workflows parseado; búsqueda de patrones de secretos en los cambios sin resultados.

**Resultado final:** el análisis `23cfeb19` cerró los 4 `S8707` restantes el 2026-12-08 a las 22:35 UTC. Los 7 hallazgos figuran como FIXED.

**Deuda del HTTP 429 de Maven Central (mitigada por el ADR-019):** Maven Central devolvió HTTP 429 en 4 ejecuciones. Con *Build Once*, `docker build` ya no accede a Maven. El riesgo restante está en `Validate` cuando la caché de `setup-java` no existe, porque solo se guarda si el job termina en verde.

**Bloqueos y deuda:** Gitleaks no está instalado localmente; Trivy cubre los secretos en CI. La ejecución de actionlint mediante Docker fue denegada por la política de permisos de la sesión, así que la sintaxis de los workflows se valida en GitHub. El análisis Sonar solo corre en `main`, por lo que la configuración de `sonar.tests` y del XML Python se comprueba tras integrar el PR. El paquete GHCR no se puede listar con el token actual de `gh` (falta `read:packages`).

## Fase Build Once (2026-12-08)

Rama `feature/build-once-jar`. Implementación del [ADR-019](docs/adr/ADR-019.md), elegida por el usuario frente a la caché de BuildKit.

| Aspecto | Antes | Después |
| --- | --- | --- |
| Compilaciones por commit | 2: `mvn verify` y `mvn package -DskipTests` dentro de Docker | 1: `mvn verify` |
| Binario publicado | Recompilado sin pruebas | El JAR probado, con SHA-256 verificado en Validate, en el build y en Publish |
| Maven Central en `docker build` | Descarga completa en cada imagen; HTTP 429 en 2 ejecuciones | Sin acceso |
| Contexto de `docker build` | Lista de exclusión | Lista de permitidos. CI: solo el JAR (34,46 MB). Desarrollo: `pom.xml` y código Java (29,47 kB) |
| Prueba de la imagen | Ninguna antes de Trivy | `smoke-test-image.sh` contra PostgreSQL 16 efímero |
| Paso de construcción en CI | `Build the image` de 27 a 31 s en 5 ejecuciones exitosas; job `Build and scan` de 68 a 83 s | Descarga del JAR 2 s + verificación 0 s + `Package` 8 s; prueba funcional 15 s (control nuevo); job `Build and scan` 59 s |

**Validación local:**

- `mvn -B -ntp clean verify` aprobado. JAR `sensor-service-0.1.0.jar` de 34.447.227 bytes, SHA-256 `59678bcb3c2d4c5fe4e0ef0c3cd880e63cc42260fb5f80a43f2f4398da51d3d4`.
- `docker build -f Dockerfile.ci` en 11 s. El contexto transferido fue de 34,46 MB, el tamaño del JAR. El checksum se verificó dentro del build (`app.jar: OK`). La imagen usa el usuario `10001:10001` y lleva las etiquetas de revisión y de checksum.
- Casos negativos: con un checksum erróneo o ausente el build falla y no se crea ninguna imagen.
- `smoke-test-image.sh` aprobó en 28 s. `/api/version` devolvió el SHA esperado, 40,0 °C no generó alerta y 40,1 °C sí, el historial devolvió 2 mediciones y OpenAPI respondió 200. Con un SHA esperado incorrecto la prueba falla. En ambos casos se eliminaron los contenedores, la red y los volúmenes anónimos de la prueba.
- El `Dockerfile` de desarrollo construyó con su nueva lista de permitidos (`sensor-service:dev-context-check`, 95 s).
- pytest: 69 pruebas, 100 % de cobertura (193 sentencias y 68 ramas), incluido `check-running-service.py`.
- Compose, sus contenedores, la imagen `sensor-service-app:latest` y el volumen `sensor-service_sensor_data` no se modificaron. Las imágenes locales de prueba `sensor-service:build-once-local` y `sensor-service:dev-context-check` se conservan.

**Validación en GitHub Actions ([run 48185210497](https://github.com/jefer10/sensor-service/actions/runs/48185210497), PR #6, primer intento, sin HTTP 429):**

- `Validate` (73 s): 21 Surefire + 4 Failsafe, PIT 3/3 y pytest 69 pruebas con 100 % de cobertura. JAR `sensor-service-0.1.0.jar` con SHA-256 `56dc79bbc5b3c9082f8e26315a4f27ed3ab192c31aec7d023c1b14e5694d5a2f`, artefacto `app-jar-<sha>` de 31 MB comprimido y 14 días de retención.
- `Build and scan` (59 s): checksum verificado contra la salida de Validate y contra el `.sha256`. Contexto de 34,46 MB y `app.jar: OK` dentro del build. Sin acceso a Maven Central.
- Prueba funcional: `/api/version` devolvió el commit del run (`0210ae2`, el merge del PR), 40,0 °C sin alerta, 40,1 °C con alerta, 2 mediciones en el historial y OpenAPI HTTP 200.
- Trivy de imagen: 148 hallazgos, 0 bloqueantes. Trivy de código: 82 hallazgos, 0 bloqueantes. El nuevo es `DS-0026` (LOW, sin `HEALTHCHECK`) en `Dockerfile.ci`, igual al existente en `Dockerfile`; Kubernetes usa las probes de readiness y liveness.
- El SHA-256 del JAR difiere del local (`59678bcb…`). El JAR local tiene marcas de tiempo de la compilación y se generó con el JDK 21; en CI el mismo checksum se repitió en este run y en el de `main` (`59eed72`), con el mismo código Java. La reproducibilidad entre entornos queda por confirmar; fijar `project.build.outputTimestamp` es una mejora opcional. Dentro de cada run, el checksum coincidió en Validate, en la descarga, en el build y en la etiqueta de la imagen.
- `Publish to GHCR` se omite en los PR por diseño. La comprobación de la etiqueta de checksum y el digest se hará en el run de `main`.

**Job condicional `Dev image build` (opción 2 elegida por el usuario):** construye el `Dockerfile` de desarrollo y le aplica `smoke-test-image.sh` solo si cambian `Dockerfile`, `.dockerignore` o `pom.xml` respecto de la base del PR o del push anterior; en `workflow_dispatch`, ramas nuevas o base desconocida siempre construye. Es independiente y no condiciona `Publish to GHCR`. La lógica de detección se probó localmente: PR contra `main` con cambio de `.dockerignore` → `true`; push solo de documentación → `false`; `before` con ceros, ejecución manual y base inexistente → `true`.

En el [run 48187591090](https://github.com/jefer10/sensor-service/actions/runs/48187591090) (PR #6, commit `baf182a`) todo terminó en verde: `Validate` 66 s, `Build and scan` 53 s y `Dev image build` 51 s en paralelo con `Validate`. El job detectó el cambio de `.dockerignore`, construyó la imagen de desarrollo en 29 s con un contexto de 29,39 kB y la prueba funcional aprobó en 16 s: `/api/version` con el commit del run, 40,0 °C sin alerta, 40,1 °C con alerta y OpenAPI HTTP 200. La duración total del workflow no aumentó, porque el job corre en paralelo.

**Integración del PR #6 y hallazgo de Sonar en `main`:** el usuario aprobó integrar el PR #6 (squash `89289da`). El [run 48188977661](https://github.com/jefer10/sensor-service/actions/runs/48188977661) de `main` falló en el Quality Gate de SonarQube Cloud por `new_security_rating` B: dos `python:S5332` (HTTP en lugar de HTTPS) en `check-running-service.py`. `Build and scan` y `Publish to GHCR` se omitieron, así que no se publicó ninguna imagen. `Dev image build` terminó en verde.

- **Causa.** La URL se armaba como `f"http://{HOST}:..."` y Sonar no puede deducir que `HOST` es loopback, dirección que la regla exime. Los PR no ejecutan Sonar porque no reciben `SONAR_TOKEN`, por diseño, así que el hallazgo solo aparece tras integrar.
- **Corrección** (rama `fix/sonar-loopback-http`): `loopback_url(port)` construye la URL con `127.0.0.1` literal. No se desactiva la regla ni se marca falso positivo. pytest: 70 pruebas, 100 % de cobertura.
- **Segundo hallazgo.** Tras integrar el PR #7 (squash `18b4387`), el [run 48190260666](https://github.com/jefer10/sensor-service/actions/runs/48190260666) volvió a fallar, ahora por `new_security_rating` C: `pythonsecurity:S8703` (SSRF). Con el host literal, el análisis de taint siguió `--http-port` desde la línea de comandos hasta `urlopen` sin reconocer el validador `port()`, igual que pasó con S8707 en la fase 1. Tampoco se publicó ninguna imagen.
- **Corrección definitiva** (rama `fix/sonar-smoke-fixed-ports`): `HTTP_URL` y `MANAGEMENT_URL` son constantes (`127.0.0.1:18080` y `:18081`) y se eliminan los argumentos de puerto y las variables `SMOKE_*_PORT`; el script solo recibe el commit esperado, que nunca forma parte de una URL. pytest: 70 pruebas, 100 % de cobertura. Prueba funcional real local contra `sensor-service:build-once-local` aprobada, con limpieza verificada.
- **Cierre.** El usuario autorizó integrar las correcciones sin revisión adicional hasta que `main` funcionara. Se integró el PR #8 (squash `59eed72`) y el [run 48191451452](https://github.com/jefer10/sensor-service/actions/runs/48191451452) terminó en verde:
  - `Validate` (107 s): 21 Surefire + 4 Failsafe sin fallos, PIT aprobado, pytest 70 pruebas con 100 %. Análisis SonarQube `e39cae87-33f1-46a5-aa97-2b1424502615` de la revisión `59eed72`: Quality Gate OK, cobertura global 99,6 %, 0 vulnerabilidades, seguridad A, duplicación 0 %. Trivy de código: 82 hallazgos, 0 bloqueantes.
  - `Build and scan` (82 s): JAR `sensor-service-0.1.0.jar` con SHA-256 `56dc79bbc5b3c9082f8e26315a4f27ed3ab192c31aec7d023c1b14e5694d5a2f` verificado tras la descarga y dentro del build (`app.jar: OK`). Prueba funcional aprobada con `/api/version` = `59eed72eb3b722c421bdda5ab8620f10e1a3461b`. Trivy de imagen: 148 hallazgos, 0 bloqueantes.
  - `Publish to GHCR` (23 s): `ghcr.io/jefer10/sensor-service:59eed72eb3b722c421bdda5ab8620f10e1a3461b`, digest `sha256:f09021d0630fb06b228c9a7fe66a7d58df8d5f6517293b5f7332c42b06e0eb41`. `docker buildx imagetools inspect` sobre el digest confirma las etiquetas `co.edu.demo.sensor.jar.sha256` = `56dc79bb…`, `org.opencontainers.image.revision` = `59eed72…`, licencia Apache-2.0 y usuario `10001:10001`.
  - `Prepare Helm patch` generó el parche de valores con el digest. `Dev image build` omitió la construcción porque el cambio no tocaba sus entradas.
- **Lección.** Un script nuevo de CI puede pasar los PR y fallar en el análisis de `main`. Antes de integrar, revisar las reglas de seguridad de Sonar aplicables al código Python nuevo.

## Fase Kubernetes, Helm y ArgoCD

El usuario validó el cierre de *Build Once* (PR #9, `9f972f0`) y aprobó avanzar por etapas, con presentación de resultados antes de cada una.

### Etapa 1. Kubernetes local (2026-12-08): COMPLETADA Y VALIDADA

El usuario habilitó Kubernetes en Docker Desktop: modo **kubeadm**, 1 nodo, v1.36.1 y *Show system containers* desactivado. Docker Desktop reportó 3,52 GB de memoria, 7,17 % de CPU y 7,71 GB de disco. No se creó un segundo clúster ([ADR-004](docs/adr/ADR-004.md)).

| Verificación | Comando | Resultado |
| --- | --- | --- |
| 1. Contexto | `kubectl config get-contexts`, `current-context`, `cluster-info` | `docker-desktop`, el único contexto. Plano de control en `https://kubernetes.docker.internal:6443` y CoreDNS activo |
| 2. Nodo | `kubectl get nodes -o wide` | `docker-desktop` `Ready`, `control-plane`, v1.36.1, IP interna 192.168.65.3, runtime `docker://29.6.1` |
| 3. Componentes | `kubectl get pods -A`, `kubectl get --raw /readyz` | 9 pods de `kube-system` en `Running` sin reinicios. `readyz check passed`. Solo hubo dos fallos de readiness de CoreDNS durante el arranque, ya resueltos |
| 4. Almacenamiento | `kubectl get storageclass` | `hostpath (default)`, `docker.io/hostpath`, `Immediate`, reclaim `Delete` |
| 5. Capacidad | `kubectl describe node docker-desktop` | Asignable: 8 CPU, 6.907.544 Ki y 110 pods. Ya reservado: 850m de CPU (10 %) y 240 Mi de memoria (3 %). Sin taints ni presiones |
| 6. Compose | `docker compose ps -a`, `docker volume ls` | `sensor-service-app-1` (código 143) y `sensor-service-db-1` (código 0) se detuvieron a las 00:22 UTC por el reinicio de Docker Desktop. Los contenedores y los volúmenes `sensor-service_sensor_data` y `n8n_data` se conservan. No se reiniciaron para ahorrar RAM |
| 7. Puertos | `netstat -ano` | Solo `127.0.0.1:6443` (API de Kubernetes). 8080, 8081 y 5432 libres con Compose detenido |
| 8. Helm | `helm version`, `kubectl version` | Helm v4.3.3 (client-go v1.37), compatible con el servidor v1.36.1. kubectl cliente y servidor en v1.36.1 |
| Namespaces | `kubectl get namespaces` | `default`, `kube-node-lease`, `kube-public` y `kube-system`. Todavía no existen `dev` ni `argocd` |

**Memoria medida con el clúster activo.** En Windows quedan libres 0,6 GB de 13,8 GB. Antes de habilitar Kubernetes quedaban 0,8 GB. `vmmemWSL` pasó de 828 MB a unos 2.994 MB. Dentro de la VM, `free -m` reporta 6.846 MB en total, 1.407 MB usados y 5.261 MB disponibles, sin uso de swap. La medición usó un contenedor temporal `busybox:1.37` con `--rm`. Alcanza para la API, PostgreSQL y luego ArgoCD. El límite está en el host: Chrome, VS Code y ChatGPT suman unos 5,6 GB.

**Riesgos registrados:** `hostpath` usa reclaim `Delete` (borrar el PVC borra los datos); un `LoadBalancer` de Docker Desktop publica en `localhost` y `values-dev.yaml` lo define en el puerto 8080, el mismo de Compose; Helm no figura en el PATH.

### Etapa 2. Despliegue con Helm en `dev` (2026-12-08): COMPLETADA Y VALIDADA

Rama `feature/helm-dev-deploy`, creada desde `main` (`ace7f50`) después de integrar el PR #10. Solo se usó el contexto `docker-desktop`. Compose permaneció detenido.

**Cambios del chart** ([ADR-005](docs/adr/ADR-005.md) y [ADR-009](docs/adr/ADR-009.md)):

- **Imágenes.** API `ghcr.io/jefer10/sensor-service` con tag `59eed72…` y digest `sha256:f09021d0…0eb41`. PostgreSQL 16.16 por digest `sha256:ce811508…dc37a`.
- **Configuración.** ConfigMap `sensor-service-config` con `DB_URL` y `DB_USER`. El Secret `sensor-db` queda fuera de Git.
- **Exposición.** Dev usa `ClusterIP` y StorageClass `hostpath`. Prod queda como configuración propuesta, sin desplegar.
- **Disponibilidad.** `RollingUpdate` con `maxSurge: 1` y `maxUnavailable: 0`. Probes con `timeoutSeconds: 3`.
- **Seguridad.** API como `10001` y PostgreSQL como `10002`, sin root ni escalada de privilegios, con `drop ALL`, seccomp `RuntimeDefault` y raíz de solo lectura. Solo son escribibles `/tmp`, `/var/run/postgresql` y el volumen de datos.
- **Datos.** `PGDATA` en un subdirectorio. El StatefulSet retiene su PVC (`Retain`).
- **ArgoCD.** La Application usa la URL real del repositorio.

**Validaciones previas al despliegue:**

| Control | Resultado |
| --- | --- |
| `helm lint` default, dev y prod | 0 charts fallidos. Solo aparece `[INFO]` porque falta un ícono |
| `helm template` default, dev y prod | Imagen por digest en los tres. Réplicas de la API: 1, 1 y 2. PostgreSQL: 1. `ClusterIP` en todos |
| `kubectl apply --dry-run=server -n dev` | Los tres renders se aceptan |
| Digests | `docker buildx imagetools inspect`: la API tiene revisión `59eed72…`, JAR `56dc79bb…` y licencia Apache-2.0. PostgreSQL existe como índice OCI |
| Trivy 0.77.0, configuración del render de dev | De 20 fallos (5 HIGH, 5 MEDIUM, 10 LOW) a 1: `KSV-0125` MEDIUM, por el registro `ghcr.io` no listado como confiable. Se acepta |
| Trivy `fs` de `helm` y `argocd` | Sin secretos. Misconfig: el mismo `KSV-0125` |
| pytest (venv temporal desde `requirements-ci.txt` con hashes) | 70 aprobadas, 100 % de cobertura, incluido el parche sobre el `values.yaml` real |

**Despliegue.**

El Secret se creó con 32 bytes aleatorios (`RandomNumberGenerator`), enviados a `kubectl apply -f -` por stdin, sin imprimirlos.

```powershell
helm upgrade --install sensor-service helm/sensor-service --kube-context docker-desktop -n dev -f helm/sensor-service/values-dev.yaml --wait --timeout 6m
```

| Revisión | Contenido | Duración |
| --- | --- | --- |
| 1 | Instalación inicial | 66 s |
| 2 | Probes con timeout de 3 s, aplicada por rolling update | 49 s |

En la revisión 2, el ReplicaSet `6bd8fb6bd9` escaló a 1 a las 00:48:25 UTC y el `594bdf6d67` bajó a 0 a las 00:49:13 UTC, cuando el nuevo ya estaba Ready. Durante 48 s hubo dos Pods de la API.

| Recurso | Estado |
| --- | --- |
| Release | `sensor-service`, revisión 2, `deployed`, chart 0.1.0 |
| Deployment / ReplicaSet / Pod | `1/1`. Pod `sensor-service-6bd8fb6bd9-rbmh4` Ready, 0 reinicios |
| StatefulSet / Pod | `sensor-service-db` `1/1`. `sensor-service-db-0` Ready |
| Services | `sensor-service` ClusterIP 8080 y `sensor-service-db` headless 5432 |
| ConfigMaps / Secret | `sensor-service-config` (2 claves) y `sensor-service-db-init`. `sensor-db` Opaque con 1 clave, sin mostrar su valor |
| PVC / PV | `data-sensor-service-db-0` `Bound`, 1 Gi, RWO, `hostpath`. PV `pvc-df50a29b-…`, reclaim `Delete` |
| Imagen ejecutada | `imageID` `ghcr.io/jefer10/sensor-service@sha256:f09021d0630fb06b228c9a7fe66a7d58df8d5f6517293b5f7332c42b06e0eb41` y `postgres@sha256:ce811508…` (16.16) |
| Usuarios y sistema de archivos | API `uid=10001` y PostgreSQL `uid=10002`, `PGDATA` `0700`. Raíz de solo lectura en ambos |
| Eventos | `FailedScheduling` mientras se aprovisionaba el PVC. Fallos de startup y readiness durante el arranque de la JVM: unos 38 s, con `timeoutSeconds` de 1 s. Corregido en la revisión 2 |

**Pruebas funcionales** por `kubectl port-forward --address 127.0.0.1 svc/sensor-service 8090:8080`, con el sensor `k8s-dev-20261208194607`. Las 10 aprobaron:

| Prueba | Resultado |
| --- | --- |
| Swagger UI | HTTP 200 |
| OpenAPI | HTTP 200 |
| `/api/version` | `commit` = `59eed72eb3b722c421bdda5ab8620f10e1a3461b`, `version` 0.1.0 |
| POST 39,9 °C | 201, `alert=false` |
| POST 40 °C | 201, `alert=false` |
| POST 40,1 °C | 201, `alert=true` |
| Humedad 101 | HTTP 400 |
| Humedad ausente | HTTP 400 |
| JSON mal formado | HTTP 400 |
| Historial | 3 mediciones con `recordedAt` en microsegundos |

**Persistencia y recuperación:**

- **Recreación del Pod de la API:** volvió a estar Ready en 56 s. Las 3 mediciones conservaron ids, valores y marcas de tiempo.
- **Recreación de `sensor-service-db-0`:** volvió a estar Ready en 4 s, con el mismo UID de PVC (`df50a29b-926c-46ff-8961-d570c475d349`) y los datos idénticos. No se volvieron a ejecutar `initdb` ni el esquema.
- **Backup y restauración:** `pg_dump --format=custom` generó 2.658 bytes. La restauración en un PostgreSQL efímero, sin red y con el mismo digest, recuperó las 3 filas. El contenedor y el archivo temporales se eliminaron.
- **Independencia de Compose:** el PV está en `/var/lib/k8s-pvs/...` y el volumen de Compose en `/var/lib/docker/volumes/sensor-service_sensor_data`. Los datos de Compose no se tocaron.

No se eliminaron el PVC, el StatefulSet ni el namespace, y no se ejecutó `helm uninstall`.

**Consumo con el release activo:**

| Medición | Valor |
| --- | --- |
| API | 174 MiB de 512 MiB |
| PostgreSQL | 34 MiB de 512 MiB |
| Requests del nodo | 1050m de CPU (13 %) y 624 Mi de memoria (9 %). Durante el rollout se suman 256 Mi más |
| VM | 1.742 MB usados y 4.907 MB disponibles, sin swap |
| `vmmemWSL` | 1.877 MB |
| Windows | 1,2 GB libres de 13,8 GB |

**Limitaciones y riesgos:**

- **`kubectl exec` no funciona** (`server gave HTTP response to HTTPS client`). Las inspecciones y el backup se hicieron con `docker exec` sobre el contenedor de Kubernetes, como explica la [guía](docs/kubernetes.md).
- **Pod de sondeo descartado.** El Pod temporal para medir la disponibilidad durante el rollout no se creó, porque PowerShell 5.1 alteró las comillas del JSON de `--overrides`. La continuidad se dedujo de los eventos del ReplicaSet. La medición continua queda para la Etapa 4.
- **Helm fuera del PATH.** La corrección permanente está documentada en la guía.
- **Pérdida de datos posible.** `hostpath` con reclaim `Delete`: si se borra el PVC o el namespace, se pierden los datos.
- **Rotación del Secret.** Rotarlo exige cambiar también la contraseña en PostgreSQL.
- **Sin alta disponibilidad.** Un nodo y una réplica de PostgreSQL, sin backups automáticos.
- **Hallazgos no bloqueantes de Trivy** que siguen como deuda: los de la imagen (148 de gravedad media o baja), el de código (`DS-0026`, sin `HEALTHCHECK`) y `KSV-0125`.

**Commits:**

| Commit | Contenido |
| --- | --- |
| `6055166` | `feat(helm)` |
| `e8fb2f4` | `chore(argocd)` |
| `5d4c972` | `fix(helm)`: timeout de las probes |
| Documentación | Commit de esta sección |

**Archivos modificados:**

- `helm/sensor-service/values*.yaml`
- `helm/sensor-service/templates/{deployment,postgres,service,configmap}.yaml`
- `argocd/application-dev.yaml`
- `docs/kubernetes.md`
- ADR-005, ADR-006 y ADR-009
- README, CHANGELOG, evaluation, AGENTS, `mkdocs.yml` y PROGRESS

### Etapa 3. ArgoCD y adopción GitOps (2026-12-08): COMPLETADA Y VALIDADA

El usuario integró el PR #11 (`1c3a8cb`) y aprobó la instalación completa de ArgoCD. Rama `feature/argocd-dev`. Evidencias detalladas en la [guía de ArgoCD](docs/argocd.md).

**Rama `gitops`:**
- Se creó desde `main` (`1c3a8cb`) con la imagen `59eed72` y el digest `sha256:f09021d0…0eb41`.
- La protección se aplicó con `gh api -X PUT .../branches/gitops/protection`: `allow_force_pushes=false`, `allow_deletions=false`, `required_linear_history=true` y `enforce_admins=true`. No exige PR.
- `ci.yml` y `pages.yml` solo reaccionan a `main`, así que un push a `gitops` no dispara workflows.

**Instalación:**

| Aspecto | Valor |
| --- | --- |
| Versión | ArgoCD v3.6.4, elegida tras consultar la tabla oficial de versiones probadas (3.6 con Kubernetes v1.34–v1.37) y los avisos de seguridad de `argoproj/argo-cd` |
| Manifiesto | Descargado por HTTPS, SHA-256 `e26d1a14…f88d` verificado antes de aplicarlo |
| Aplicación | `kubectl apply -n argocd --server-side --force-conflicts`: 60 objetos |
| Pods | 7 Running en 80 s, sin reinicios |
| Imágenes | Registradas por digest en la guía |
| Services | Todos `ClusterIP` |
| Seguimiento | Por anotación, el valor por defecto |

**Memoria:**

| Momento | VM disponible | Windows libre | `vmmemWSL` |
| --- | --- | --- | --- |
| Antes de instalar | 4.962 MB | 1,5 GB | 1.617 MB |
| Después de instalar | 4.575 MB | 0,5 GB | 3.235 MB |

ArgoCD usa unos 162 MiB en reposo. Compose siguió detenido.

**AppProject y Application:**
- AppProject `sensor-service`: un repositorio, destino `dev`, sin recursos de clúster y solo Deployment, StatefulSet, Service y ConfigMap.
- Application primero sin `automated` (`bd102e6`) y después con `automated`, `selfHeal: true` y `prune: false` (`b8feca5`). Opciones `PruneLast` y `FailOnSharedResource`. Sin finalizer.

**Adopción:**

1. **Backup.** `pg_dump` en `%USERPROFILE%\backups\sensor-service\`, 2.658 bytes, SHA-256 `81211b48…`. Restaurado en un PostgreSQL efímero sin red: 3 filas idénticas.
2. **Instantánea previa.** UID de Deployment `dabd91bf…`, StatefulSet `7909adba…`, PVC `df50a29b…`, PV `c1f3ddd8…` y Secret `273f5991…` (solo la clave `password`). Pods `9afc69ed…` y `489e251e…` con 0 reinicios. Digest `f09021d0…`.
3. **Diff con `kubectl diff`.** El render desde un worktree CRLF cambiaba `checksum/config` (`aa180dc7…` frente a `6e0f0f31…`) y habría provocado un rollout. Con LF, como renderiza ArgoCD, el diff quedó vacío. Se agregó `.gitattributes` (`5f0ca3c`).
4. **Application sin sincronizar.** Los 6 recursos quedaron `OutOfSync`, porque no tenían anotación de seguimiento.
5. **Sincronización manual** con `prune: false` y revisión `1c3a8cb`: `Succeeded`, `Synced` y `Healthy` en 5 s. Cada recurso dejó el aviso esperado por la falta de `last-applied-configuration`.
6. **Instantánea posterior.**
   - Los UID de todos los recursos y Pods son idénticos y no hubo reinicios.
   - El Deployment pasó de la generación 2 a la 3, sin un ReplicaSet nuevo.
   - El StatefulSet siguió en la generación 1.
   - Las etiquetas y selectores no cambiaron. Se agregó `argocd.argoproj.io/tracking-id`.
7. **Funcional.** `/api/version` = `59eed72…`, Swagger y OpenAPI responden 200, las 3 mediciones son idénticas a las de la Etapa 2 y el PVC sigue `Bound`.

**selfHeal.** Se ejecutó `kubectl scale --replicas=2` a las 01:18:41 UTC. ArgoCD inició una sincronización automática, el ReplicaSet volvió de 2 a 1 a las 01:18:42 y el estado era `Healthy` a las 01:18:43. El Pod adicional `sensor-service-6bd8fb6bd9-v6tt9` se creó y se terminó antes de estar Ready. El Pod original no se reinició.

**Cambios del chart en la rama, todavía no promovidos a `gitops`:**
- StatefulSet con `Prune=false,Delete=false`.
- Probes de PostgreSQL con `timeoutSeconds: 3`. Se agregaron porque la readiness falló una vez por el timeout de 1 s durante el `pg_dump`.

Al promoverlos, el cambio de probes reiniciará el Pod de PostgreSQL una vez. Los datos quedan en el PVC.

**`kubectl exec`.** Causa identificada sin hacer cambios: el kubelet v1.36 con `cri-dockerd` recibe una URL de streaming sin esquema. Es el defecto [cri-dockerd #569](https://github.com/Mirantis/cri-dockerd/issues/569), corregido en el PR #576. Docker Desktop 4.82.0 todavía lo presenta. Se mantiene `docker exec` como alternativa. Actualizar Docker Desktop requiere autorización.

**Validaciones:**
- `helm lint` dev y prod.
- `kubectl apply --dry-run=server`.
- Trivy `config` sobre `argocd/` sin hallazgos.
- pytest con 70 pruebas.
- `mkdocs build --strict`.

**Pendientes y deuda:**
- El usuario debe cambiar la contraseña de `admin` y, después de verificarla, eliminar `argocd-initial-admin-secret`.
- ArgoCD no tiene requests ni limits.
- El proyecto `default` sigue sin restricciones.
- `prune` sigue desactivado.
- La medición continua de disponibilidad durante el rollout queda para la Etapa 4.
- **Hallazgos no bloqueantes de Trivy:**
  - Imagen: 148 de gravedad media o baja.
  - `DS-0026`: el Dockerfile no define `HEALTHCHECK`; lo cubren las probes de Kubernetes.
  - `KSV-0125` (MEDIUM): la política de Trivy no reconoce `ghcr.io` como registro confiable. Se acepta porque es el registro donde CI publica las imágenes aprobadas.

**Commits:**

| Commit | Contenido |
| --- | --- |
| `bd102e6` | `feat(argocd)`: AppProject y Application manual |
| `5f0ca3c` | `fix(helm)`: protecciones, probes y `.gitattributes` |
| `b8feca5` | `feat(argocd)`: `automated` y `selfHeal` |
| Documentación | Commit de esta sección |

### Etapa 4. GitOps automatizado (2026-12-09): VALIDADA

El usuario integró el PR #12 (`ae72dc6`) y aprobó la Etapa 4. Rama `feature/gitops-automation`.

**Diagnóstico inicial:**

| Elemento | Estado |
| --- | --- |
| `main` | `ae72dc6` |
| `gitops` | `1c3a8cb` |
| Último run exitoso de `main` | [48205273687](https://github.com/jefer10/sensor-service/actions/runs/48205273687) |
| Imágenes publicadas | `1c3a8cb` (`sha256:493b99cc…`, run 48202583528) y `ae72dc6` (`sha256:9ecc9005…`, run 48205273687). Ninguna desplegada |
| Imagen desplegada | `59eed72` (`sha256:f09021d0…`) |
| ArgoCD | `Synced` y `Healthy` |
| Datos | UID del StatefulSet `7909adba…` y del PVC `df50a29b…`. 3 mediciones |
| Memoria | Windows con 1,0 GB libres, `vmmemWSL` en 1.710 MB y 4.442 MB disponibles en la VM |

**Seguridad de ArgoCD:**

- **Contraseña de `admin`:** pendiente. `admin.passwordMtime` coincide con la creación de `argocd-initial-admin-secret` (01:12:31Z), así que el usuario todavía no la ha cambiado. El Secret inicial se conserva hasta su confirmación.
- **AppProject `default`:** restringido de forma declarativa (`argocd/project-default.yaml`). Antes permitía cualquier repositorio, destino y recurso. `sensor-service-dev` siguió `Synced` y `Healthy`.
- **Requests y limits:** se revisaron con el consumo real, unos 180 MiB en total. No se aplican límites hasta contar con métricas de picos (ver la [guía](docs/argocd.md#recursos-de-argocd)).

**Promoción manual del chart a `gitops` (`5654462`):**

1. **Backup verificado.** `sensors-dev-pre-chart-promotion-202612082118.dump`, SHA-256 `8f2d05de…`. Restauración efímera con 3 filas idénticas.
2. **Diff revisado.** Solo cambian la anotación `Prune=false,Delete=false`, los dos `timeoutSeconds: 3` de PostgreSQL y `.gitattributes`. `values.yaml` no cambia.
3. **Push sin force.** `1c3a8cb..5654462` a las 02:19:02 UTC.
4. **Sincronización.** ArgoCD detectó la revisión unos 270 s después: no hay webhook y consulta Git por polling. Sincronizó de forma automática, sin intervención manual, a las 02:23:30.
5. **Reinicio previsto de PostgreSQL.** El Pod pasó del UID `489e251e…` a `ce23bb24…`, con 0 reinicios, y estaba Ready a las 02:23:47. El Pod de la API no cambió.
6. **Resultado.** El StatefulSet y el PVC conservaron sus UID, las 3 mediciones son idénticas y la aplicación está `Synced` y `Healthy` en `5654462`.
7. **Disponibilidad medida con la sonda:**

   | Medida | Resultado |
   | --- | --- |
   | Solicitudes | 1.112, con 98,65 % de éxito |
   | Fallos | 15 `connection refused` y 0 timeouts |
   | Indisponibilidad | **9,48 s** |
   | Latencia | p50 de 8 ms, p99 de 127 ms y máximo de 1.251 ms |

   **Causa.** La readiness de la API incluye la base, y con una réplica el Service se queda sin endpoints.

**Automatización implementada:**

| Commit | Contenido |
| --- | --- |
| `ecfc111` | Script `promote-gitops.py` y 33 pruebas |
| `4d2ae7b` | Job `Promote to GitOps` |
| `7d45fb3` | Sonda de disponibilidad |
| `f672248` | AppProject `default` |

**Validaciones locales:**

| Validación | Resultado |
| --- | --- |
| pytest | 103 pruebas, 99,57 % de cobertura total, 99 % en `promote-gitops.py` |
| actionlint 1.7.12 | Sin errores en ambos workflows |
| Trivy sobre la sonda | Solo `KSV-0125` (MEDIUM), por la imagen `curlimages/curl` de `docker.io` fijada por digest. Se acepta como en GHCR |

Las pruebas cubren:

- Digest válido e inválido, repositorio inesperado y SHA incorrecto o desconocido.
- Imagen no publicada o de otro commit.
- Gates de Quality Gate, validación, build y publicación rechazados.
- GitOps y publicación deshabilitados.
- Ejecución repetida, ejecución antigua y commit divergente.
- Mismo commit con otro digest y pausa de rollback.
- Reanudación tras `git revert`.
- Conflicto resuelto con reintento, conflicto persistente y rutas no autorizadas.
- Promoción exitosa con evidencia.

**Integración y activación:**

- PR #13 integrado como `fa2bcaf`. Su run de `main` ([48220208195](https://github.com/jefer10/sensor-service/actions/runs/48220208195)) aprobó todos los gates, incluidos SonarQube y el gate global, y publicó la imagen. `Promote to GitOps` quedó **omitido** porque `GITOPS_ENABLED` no existía (caso «GitOps deshabilitado»).
- Variable de repositorio `GITOPS_ENABLED=true` creada a las 03:30:06 UTC.

**Demostración de extremo a extremo (PR #14, `65e0f5e`):**

Cambio identificable: `GET /api/version` responde con `Cache-Control: no-store`, sin cambiar el cuerpo del contrato. La sonda corrió dentro del clúster durante toda la prueba.

| Paso | Evidencia | Hora UTC |
| --- | --- | --- |
| Merge en `main` | `65e0f5e84ef0c2ed588dac252d74cf45208de221` | 03:30:23 |
| Run de CI | [48221387259](https://github.com/jefer10/sensor-service/actions/runs/48221387259): Validate 2 min 8 s, Build and scan 1 min 12 s, Publish 37 s | 03:30:26 → 03:34:57 |
| Imagen en GHCR | `ghcr.io/jefer10/sensor-service@sha256:b03cbf62f5b336f5c7a174f91e6f0ee4e52bf5d9198078c6a22dcb78683746e4` | 03:34:31 |
| Commit en `gitops` | `87b428e`, autor `github-actions[bot]`, con los trailers `Source-Commit`, `Image-Digest`, `Run` y `Evidence` y `deploy/promotion.json` | 03:34:53 |
| Sync de ArgoCD | `87b428e`, `initiatedBy: automated`, sin intervención manual | 03:37:32 |
| Pod listo | `sensor-service-6699999756-d8wdp` con el digest `b03cbf62…` | 03:38:54 |
| `/api/version` | `commit` = `65e0f5e…` y cabecera `Cache-Control: no-store` | 03:38:54.27 |

**Tiempo del commit al Pod listo: 8 min 31 s.** CI tarda 4 min 30 s, el polling de ArgoCD unos 2 min 40 s y el arranque del Pod 1 min 20 s.

**Disponibilidad del rolling update de la API (sonda, 03:30:10 → 03:39:26):** 1.753 solicitudes, 1.753 respuestas 200 (100 %), 0 fallos y 0 timeouts. Latencia p50 de 5,9 ms, p95 de 72 ms, p99 de 151 ms y máximo de 686 ms. Cambio de versión limpio: la última respuesta de `59eed72` llegó a las 03:38:53.95 y la primera de `65e0f5e` a las 03:38:54.27. PostgreSQL no se reinició (UID `ce23bb24…`).

**Rollback por Git con pausa:**

1. En un clon temporal de `gitops`: `git revert` de `87b428e` (`71ecbfb`) y `deploy/promotion.json` con `"paused": true`, `"mode": "rollback"`, la imagen `59eed72` y su marca de agua (`1ac8da9`). Push sin force a las 03:40:12.
2. **La promoción pendiente no sobrescribe el rollback.** Se volvió a ejecutar el job del run 48221387259 (intento 2). Terminó en verde con *Promoción omitida: Promociones suspendidas en gitops*, y `gitops` siguió en `1ac8da9`.
3. ArgoCD sincronizó `1ac8da9` de forma automática a las 03:40:59. El Pod con `59eed72` estaba listo a las 03:42:06, **1 min 54 s** después del push.
4. **Reanudación.** `7a2e1af` con `"paused": false` a las 03:42:28. El intento 3 del job promovió de nuevo `65e0f5e` (`8e68645`) con historial lineal. ArgoCD sincronizó a las 03:44:49 y el Pod estaba listo a las 03:45:48.

**Disponibilidad durante los dos cambios del rollback** (ventana completa 03:30:10 → 03:46:10): 3.080 solicitudes, 99,805 % de éxito, 6 fallos (4 `connection refused` y 2 timeouts de 2 s). Hubo 2,57 s sin respuesta en el rollback (03:42:06.16 → 03:42:08.73) y 3,16 s en la reanudación (03:45:48.25 → 03:45:51.41). En los tres casos se cerró el Pod antiguo en cuanto el nuevo estuvo listo. Los fallos aparecen cuando el Pod saliente deja de aceptar conexiones antes de que el Service retire su endpoint. Depende del instante y por eso la primera promoción no los mostró. **Mitigación propuesta, no aplicada:** un `preStop` con la acción nativa `sleep` de unos 5 s y un `terminationGracePeriodSeconds` acorde. Con una réplica en `dev` no se afirma alta disponibilidad.

**Datos y recursos:** el PVC `df50a29b…`, el StatefulSet `7909adba…` y el Pod de PostgreSQL `ce23bb24…` conservaron sus UID tras los tres rollouts, y también las 3 mediciones previas. Sobre la versión final: `POST` HTTP 201 con 40,1 °C y `alert: true`, y `GET` del historial con el registro (`sensorId` `etapa4-e2e`). El namespace temporal de la sonda se eliminó.

**Pendiente de esta etapa:** confirmación del usuario del cambio de la contraseña de `admin` de ArgoCD, y después la eliminación de `argocd-initial-admin-secret`.

### Mejora de disponibilidad: terminación ordenada de la API (2026-12-09): VALIDADA

**Problema.** En la Etapa 4, el rollback y la reanudación dejaron la API sin respuesta durante 2,57 s y 3,16 s. El Pod saliente dejaba de aceptar conexiones antes de que el Service retirara su endpoint.

**Cambio (PR #16, `a6916f8`).** En el chart:

- `preStop` con la acción nativa `sleep` de 5 s.
- `terminationGracePeriodSeconds` de 40 s.
- Cierre ordenado de Spring Boot explícito, con un plazo de 20 s.

Los tres tiempos se configuran en el bloque `shutdown` de los valores. Se mantienen `maxSurge: 1`, `maxUnavailable: 0` y una réplica en `dev`, y PostgreSQL y el PVC no cambian. Antes del cambio se verificó en Spring Boot 4.0.10 que `server.shutdown=graceful` ya era el valor por defecto, con 30 s por fase.

**Validaciones previas al merge:**

- `helm lint` y `helm template` con los tres conjuntos de valores.
- Regla de tiempos inconsistentes comprobada.
- `kubectl apply --dry-run=server` en `dev`.
- Diff del render: solo cambian el ConfigMap y el Deployment.
- Trivy sin hallazgos nuevos.
- `mvn clean verify` aprobado, con 21 pruebas unitarias y 4 de integración.

**Segunda revisión (PR #17, `08969b5`).** El analizador de la sonda quedó versionado en `src/test/k8s/analyze-probe.py`, con 19 pruebas pytest. También se registró en AGENTS.md la regla de aprobación explícita de cada PR. Con este PR se pudo probar entre dos versiones que ya tienen `preStop`.

**Pruebas con la sonda dentro del clúster** (una ventana por actualización, sin reintentos):

| Actualización | Pod saliente | Solicitudes | Éxito | Errores HTTP | Timeouts | Conexión | p50 / p95 / p99 (ms) | Sin respuesta | Rollout |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| U1 transición `65e0f5e` → `a6916f8` | sin `preStop` | 1.770 | 99,831 % | 0 | 3 | 0 | 7,8 / 80,1 / 111,9 | 6,82 s (ajena al cambio de Pod) | 90 s |
| U2 promoción `a6916f8` → `08969b5` | con `preStop` | 1.681 | 100 % | 0 | 0 | 0 | 8,8 / 86,8 / 118,5 | 0 s | 105 s |
| U3 rollback `08969b5` → `a6916f8` | con `preStop` | 414 | 100 % | 0 | 0 | 0 | 9,8 / 84,5 / 111,0 | 0 s | 77 s |
| U4 reanudación `a6916f8` → `08969b5` | con `preStop` | 529 | 100 % | 0 | 0 | 0 | 9,6 / 88,5 / 119,9 | 0 s | 81 s |

**Cómo se ejecutó cada actualización:**

- **U1.** Promoción automática del run [48225814535](https://github.com/jefer10/sensor-service/actions/runs/48225814535). ArgoCD la sincronizó a las 04:13:08 (`initiatedBy: automated`).
  - El Pod saliente aún no tenía `preStop` y Spring empezó a cerrar 0,1 s después de `Killing`. El cambio de Pod no tuvo fallos, como ya pasó en la primera promoción de la Etapa 4: depende del instante, así que no se toma como evidencia.
  - La ventana de 6,82 s ocurrió a las 04:10:20, unos 3 minutos *antes* de la sincronización. Coincide con un `Readiness probe failed` por timeout y un pico de CPU del Pod anterior (53 %). La JVM dejó de responder por falta de recursos en el nodo, no por el rollout.
- **U2.** Merge del PR #17 y run [48227489846](https://github.com/jefer10/sensor-service/actions/runs/48227489846). El job escribió `b210fdf` en `gitops`. Para no esperar el sondeo de unos 3 minutos se pidió a ArgoCD que releyera Git (`argocd.argoproj.io/refresh=normal`). La sincronización siguió siendo automática (`initiatedBy: automated`, 04:22:53). Del merge al Pod listo pasaron 5 min 49 s.
- **U3.** Rollback con `git revert` (`17ec6bd`) y pausa (`3c5cda1`). Se volvió a ejecutar el job pendiente (intento 2), que terminó con *Promociones suspendidas* sin escribir en `gitops`. Hubo sync automático y el Pod estaba listo 1 min 17 s después del push.
- **U4.** Reanudación (`0f9406e`) y reejecución del job (intento 3), que escribió `b1f708b`. El Pod estaba listo 2 min 3 s después del push.

**Eventos de terminación.** Con `preStop`, la secuencia fue la misma en U2, U3 y U4:

1. El EndpointSlice marcó el Pod saliente como `ready=false, terminating=true` en el mismo segundo de `Killing`.
2. El Pod siguió atendiendo durante el `sleep`.
3. Spring registró *Commencing graceful shutdown* → *Graceful shutdown complete* y cerró el pool de Hikari.

| Actualización | De `Killing` al inicio del cierre de Spring |
| --- | --- |
| U1 (sin `preStop`) | 0,1 s |
| U2 | 9,7 s |
| U3 | 4,6 s |
| U4 | 4,4 s |

En U2 el `sleep` tardó más que los 5 s configurados, coherente con la carga del nodo. En todos los casos el Pod saliente terminó en fase `Failed`. Es una observación pendiente de revisar: se registra la fase, no el código de salida.

**Memoria (`docker stats`, máximo por contenedor).** La API usó entre 176 y 205 MiB por Pod, con un límite de 512 MiB, y cerca de 380 MiB entre los dos Pods durante el `maxSurge`. PostgreSQL usó entre 46 y 53 MiB.

**Datos.** El PVC `df50a29b…`, el StatefulSet `7909adba…` y el Pod de PostgreSQL `ce23bb24…` (0 reinicios) conservaron sus UID. Las 4 mediciones se conservaron tras las cuatro actualizaciones.

**Resultado.** Ninguna solicitud falló en las tres actualizaciones entre versiones con `preStop`: 2.624 solicitudes. Antes de la mejora hubo 2,57 s y 3,16 s sin respuesta. Esto es disponibilidad durante actualizaciones controladas en un solo nodo, **no** alta disponibilidad (ver la [guía de Kubernetes](docs/kubernetes.md#persistencia-disponibilidad-y-alta-disponibilidad)).

**Operación.** Cada `port-forward` y cada recolector se cierra por su PID registrado, sin terminar otros procesos `kubectl`.

## Fase 5. Documentación visual: retiro de MkDocs (2026-12-09)

El usuario aprobó el cierre técnico de CI/CD (PR #16, #17 y #18 integrados; `gitops` con la imagen de `08969b5`) y decidió retirar MkDocs y MkDocs Material ([ADR-020](docs/adr/ADR-020.md)).

- **Rama** `chore/remove-mkdocs`.
- **Eliminado** `mkdocs.yml`, `requirements-docs.in` y `requirements-docs.txt`. Se verificó antes que ambos requisitos solo contenían `mkdocs-material` y sus 28 dependencias transitivas, y que `requirements-ci.*`, `pom.xml` (SonarQube) y `pyproject.toml` no los usan.
- **Workflow `Documentation`** sin Python ni `mkdocs build`. Conserva permisos mínimos, acciones por SHA, solo `main` y `PAGES_ENABLED`, más un paso que bloquea la publicación hasta que exista el portal.
- **Sin promoción innecesaria.** El PR solo modifica rutas incluidas en `paths-ignore` del push de `ci.yml` (`docs/**`, Markdown de la raíz, `mkdocs.yml`, `requirements-docs.*` y `pages.yml`). Por eso no se tocan `ci.yml` ni `.gitignore`, cuyas entradas de MkDocs quedan sin efecto: cambiarlas dispararía CI, una imagen nueva y su promoción a `gitops`. El PR sí ejecuta `Validate` y `Build and scan` sin publicar, porque los PR no filtran rutas.
- **Conservado** todos los Markdown, ADR, guías, evidencias y el registro histórico de la validación de MkDocs.

## Fase 5. Archify y diagramas interactivos (2026-12-09)

**PR #19.** Integrado con squash en `main` como `1000876` tras la aprobación del usuario. `Validate`, `Build and scan` y `Dev image build` aprobados en el [run 48231499815](https://github.com/jefer10/sensor-service/actions/runs/48231499815). Tras el merge no hubo run de CI sobre `1000876`, `Documentation` quedó `skipped` y `gitops` siguió en `b1f708b`. La rama `chore/remove-mkdocs` se conserva.

**Instalación de Archify** ([ADR-014](docs/adr/ADR-014.md)):

| Paso | Resultado |
| --- | --- |
| Versión | v3.3.5, commit `9045d28`, firmado y verificado por GitHub |
| Descarga | `archify.zip`, SHA-256 `9bd02384…3277`, igual al digest publicado |
| Inspección | 511 entradas, una raíz `archify/`, sin rutas peligrosas ni enlaces simbólicos |
| Comparación con el commit | 510 archivos idénticos. `package.json` reducido (sin `scripts` ni `devDependencies`). 160 archivos de desarrollo omitidos |
| Instalación | `~/.claude/skills/archify`, fuera del repositorio. Sin `archify-pr`, sin `npm install`. Codex no instalado |
| `doctor` | 28 componentes `[ok]`, sin red y sin archivos de estado |

**Generación.** 13 vistas en `target/archify/` (ignorado por Git), desde el commit `10008760b8a73530084fdd9b8f8d47b96cef67b2`. Cada vista tiene fuente JSON en `src/`, HTML autocontenido, exportación SVG en tema claro en `svg/` y PNG a doble resolución en `png/` (Chrome sin interfaz, sin red), y el índice local `target/archify/index.html` las reúne.

- **Gates.** `finalize --repo-root . --quality showcase` aprobó validate, deliver, check y browser-check en las 13 vistas, con 143 referencias de código verificadas contra el commit.
- **Correcciones.** Por los gates: las vistas 8 y 9 necesitaron más espacio entre mensajes y notas, y la vista 4 medía 1506 px y se recompuso a mano a 1240 px. Por la revisión visual de las capturas: la vista 13 tenía un cruce de líneas y se reubicó; la 3 se reordenó de arriba abajo (api, application, domain e infrastructure); en la 5, Prod simulado quedó fuera del nodo y sin flecha, porque no está desplegado; la 11 se recompuso con PostgreSQL al centro; en la 8 y la 9 la leyenda renombró el trazo discontinuo, que Archify rotula como traza asíncrona, para no presentar SIGKILL ni la comprobación manual como asíncronos. Ninguna corrección eliminó nodos ni fuentes; la vista 5 movió el vínculo del operador con ArgoCD a una ficha.
- **Estados.** Verde validado, azul implementado, naranja propuesto y gris pendiente. Prometheus, Grafana, Metrics Server, HPA, k6 y ngrok figuran como propuestos. La autenticación previa a ngrok y el portal de Pages figuran como pendientes. La fase `Failed` del Pod saliente figura como pendiente, sin causa atribuida.
- **Revisión visual.** Capturas 1440×900 de las 13 vistas revisadas, con `visual-check` sin diagnósticos.
- **Seguridad de los HTML.** Barrido de los 13 HTML, el índice y los 13 SVG sin hallazgos: sin credenciales, tokens, correos, nombre de usuario ni rutas locales. No cargan recursos externos: solo contienen el enlace de atribución de Archify, enlaces a GitHub fijados al commit y textos de licencia.

**Aprobación.** El usuario aprobó la organización y las validaciones técnicas de las 13 vistas el 2026-12-09 y pidió un ZIP para la revisión visual definitiva y la estructura en `docs/architecture/`.

**Estructura definitiva** ([catálogo](docs/architecture/README.md)), sin commit en la rama `docs/archify-diagramas`:

| Carpeta | Contenido | Tamaño |
| --- | --- | --- |
| `html/` | `index.html` y las 13 vistas, en la misma carpeta para conservar la navegación relativa | 12,4 MB |
| `src/` | 13 fuentes JSON y `validation.json` (gates, referencias, commit y SHA-256, sin rutas locales) | 98 KB |
| `svg/` | 13 exportaciones en tema claro | 2,6 MB |
| `png/` | 13 imágenes al doble de resolución, sin metadatos de texto | 1,8 MB |
| `tools/` | `build-index.py` (índice y comprobación de SHA-256) y `export-png.sh` | 13 KB |

- **Integridad.** Las 13 fuentes y los 13 HTML coinciden con el SHA-256 de su último recibo de `finalize`. Un `.gitattributes` propio de la carpeta (`* -text`) evita que Git convierta los finales de línea y cambie esos bytes.
- **Enlaces.** 76 enlaces relativos de los HTML, sin rotos. Los enlaces de `README.md`, `docs/architecture/README.md` e `index.md` tampoco tienen rotos.
- **Sin conexión.** Los 14 HTML se abrieron en Chrome sin interfaz con la red bloqueada: todas las vistas se dibujaron y las capturas del índice y de las vistas 4, 12 y 13 se revisaron.
- **Seguridad.** Barrido de los 46 archivos de texto sin hallazgos. Los PNG no tienen metadatos de texto.
- **Tamaño.** 16,9 MB en disco, y 2,0 MiB en un repositorio de prueba tras `git gc`, porque los 13 HTML comparten el visor de Archify y Git los comprime por deltas. El repositorio ocupa hoy 0,9 MiB en objetos. SonarQube Cloud solo analiza `pom.xml`, `src/` y `.github/` (consulta a su API el 2026-12-09), así que los HTML no afectan la duplicación ni la cobertura.
- **ZIP de revisión.** `target/revision/sensor-service-arquitectura-1000876.zip`, fuera de Git: 55 archivos (README, índice, 13 HTML, 13 JSON más `validation.json`, 13 SVG y 13 PNG), 6.038.868 bytes (16.898.193 sin comprimir). SHA-256 `c091c0cd5e3a6690310ca75aa4fb785892dd349e2da8a92b2853c134c29b738c`.

**Revisión visual definitiva.** Aprobada por el usuario el 2026-12-09 tras revisar el ZIP.

**Integración.** [PR #20](https://github.com/jefer10/sensor-service/pull/20), integrado como `af2cbf5117931966a6c39842d83769d3ce761dce`. GitHub confirmó `Validate`, `Build and scan` y `Dev image build` aprobados en el [run 48237877955](https://github.com/jefer10/sensor-service/actions/runs/48237877955). El commit de integración solo tuvo el check de Documentation omitido. `gitops` siguió en `b1f708b319710984432b05e0b2e3a9937ed0895f`.

## Fase 5. Portal estático y GitHub Pages (2026-12-09)

- **Rama** `docs/static-portal`, desde el merge del PR #20. Se confirmaron con `git ls-remote` los SHA remotos de `main` y `gitops`; el run histórico [48227489846](https://github.com/jefer10/sensor-service/actions/runs/48227489846) y los valores de Helm en la referencia GitOps coinciden con la imagen de `08969b5` y el digest de U4.
- **Implementación** Secciones estáticas, navegación común, modo oscuro y claro, catálogo de Archify, guías y ADR renderizados a partir de sus Markdown, historial de calidad y pruebas de disponibilidad y mapa de rúbrica. El [procedimiento del portal](docs/portal/README.md) registra los comandos y el directorio temporal `target/portal-site/`.
- **Validación local** Seis pruebas unitarias con unittest. La preparación validó 108 archivos permitidos, 63 páginas, 1.242 enlaces y los 13 pares HTML/JSON por SHA-256. Chrome y Edge sin interfaz cargaron todas las páginas, los 13 visores y sus recursos bajo el prefijo /sensor-service/ por HTTP en loopback. Se comprobó el selector persistente, el foco por teclado, el ancho móvil y la ausencia de errores JS, 404 en los recursos propios y peticiones externas. Capturas revisadas de inicio claro, inicio móvil, calidad oscura y una vista de Archify en target/portal-browser/.
- **Seguridad y correcciones** actionlint 1.7.12, node --check, Gitleaks 8.30.1 redactado y git diff --check aprobados. La validación detectó tres anclas antiguas sin las tildes del título y un comando con dos puntos sin bloque YAML. Las guías conservan las direcciones de loopback como código. Sin secretos detectados en el artefacto.
- **Integración** [PR #21](https://github.com/jefer10/sensor-service/pull/21), commit de rama `b870afd2c53ab76695b09fab893232c13750b5e7`, integrado con squash como `9625af88959255fc4e1f2ae398536b7d58ef9715`. Aprobaron [Documentation 48242631874](https://github.com/jefer10/sensor-service/actions/runs/48242631874) y [CI 48242631898](https://github.com/jefer10/sensor-service/actions/runs/48242631898), con Validate, Build and scan y Dev image build aprobados. La rama se conserva.
- **Publicación** GitHub Pages recibió el artefacto en [Documentation 48243224287](https://github.com/jefer10/sensor-service/actions/runs/48243224287), el 2026-12-09 a las 01:23 de Bogotá. La [URL pública](https://jefer10.github.io/sensor-service/) devolvió HTTP 200. Se cotejaron los archivos publicables con la preparación local y se verificaron las 63 páginas y las 13 vistas desde la URL, con navegación móvil y de teclado. El favicon de las páginas propias se sirve bajo /sensor-service/. Chrome también solicitó /favicon.ico en la raíz del dominio al abrir un HTML original de Archify. Ese recurso ajeno al sitio respondió 404 y los HTML conservan su SHA-256.
- **Configuración** La consulta inicial devolvió HTTP 404. Se configuró la fuente de Pages como GitHub Actions con el entorno github-pages, limitado a main, y se activó PAGES_ENABLED=true. El job de preparación tiene lectura de contenidos. El job de publicación usa Pages y OIDC. No se crearon credenciales nuevas.
- **Seguimiento** El enlace definitivo y las evidencias iniciales se registran tras verificar la publicación. El [workflow Documentation](https://github.com/jefer10/sensor-service/actions/workflows/pages.yml) muestra la ejecución del último commit documental.
- **Alcance** Cambios documentales y `pages.yml`; el presupuesto adicional es 0 COP.


## Orden restante

1. Confirmar el cambio de la contraseña de ArgoCD y eliminar `argocd-initial-admin-secret` (pendiente de confirmación del usuario).
2. Investigar la fase `Failed` del Pod saliente durante los rolling updates con eventos, logs y códigos de terminación, sin cambiar infraestructura antes de demostrar la causa.
3. Incorporar observabilidad y pruebas de carga como ampliaciones. Proteger y autorizar ngrok, validar CI/CD de extremo a extremo y preparar las evidencias y el video.

## Comandos para continuar

```powershell
git status --short --branch
git diff --cached --stat
git diff --cached --check
mvn -B test
mvn -B clean verify
mvn -B pitest:mutationCoverage
.venv\Scripts\python -m pip install --only-binary :all: --require-hashes -r requirements-ci.txt
.venv\Scripts\python -m pytest
gh run list --limit 5
Invoke-RestMethod "https://sonarcloud.io/api/qualitygates/project_status?projectKey=jefer10_sensor-service"
Invoke-RestMethod "https://sonarcloud.io/api/issues/search?componentKeys=jefer10_sensor-service&types=VULNERABILITY&resolved=false"
kubectl config current-context
kubectl get pods,svc,pvc -n dev
kubectl get application sensor-service-dev -n argocd -o jsonpath='{.status.sync.status} {.status.health.status} {.status.sync.revision}'
kubectl port-forward --address 127.0.0.1 -n dev svc/sensor-service 8090:8080
Invoke-RestMethod http://127.0.0.1:8090/api/version
docker compose ps
docker compose exec -T app curl -fsS http://127.0.0.1:8081/actuator/health/readiness
Invoke-RestMethod http://127.0.0.1:8080/api/version
```

Para continuar desde otra conversación, consultar `AGENTS.md` si está disponible localmente, además de [CHANGELOG.md](CHANGELOG.md), [README.md](README.md) y los [ADR](docs/adr/index.md). Verificar primero los resultados y el commit reales.
