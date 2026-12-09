# Registro de cambios

Los cambios relevantes de Sensor Service se registran en este archivo. El formato sigue [Keep a Changelog][keep-a-changelog] y el versionamiento sigue [Semantic Versioning][semver]. El POM declara `0.1.0`. El contenido permanece en `Unreleased` hasta que exista una publicación.

## [Unreleased]

### Added

- Portal estático de arquitectura y DevSecOps en [docs/portal](docs/portal/README.md). Reúne las vistas de Archify, los ADR, las guías, la rúbrica y evidencias de calidad y despliegue. GitHub Actions valida y publica una lista revisada de archivos. [Portal verificado](https://jefer10.github.io/sensor-service/).

- Archify v3.3.5 verificado e instalado fuera del repositorio ([ADR-014](docs/adr/ADR-014.md)). Trece vistas interactivas (C4, solución, despliegue, CI/CD, Build Once, secuencias, rollback, persistencia, observabilidad y acceso remoto) generadas desde el código, con referencias verificadas contra el commit y estados validado, implementado, propuesto y pendiente. Se incorporan en [`docs/architecture/`](docs/architecture/README.md) como HTML autocontenidos que funcionan sin conexión, con su fuente JSON, exportaciones SVG y PNG, un índice interactivo, el registro de validación y el procedimiento de regeneración.
- [ADR-020](docs/adr/ADR-020.md): retiro de MkDocs y portal estático en HTML, CSS y JavaScript.
- Analizador `src/test/k8s/analyze-probe.py` del registro de la sonda de disponibilidad, con pruebas pytest. Separa errores HTTP, timeouts y errores de conexión sin reintentos y calcula los percentiles p50, p95 y p99 y las ventanas sin respuesta.
- Microservicio Spring Boot con API REST para registrar y consultar mediciones de sensores simulados, Swagger/OpenAPI, Actuator y endpoint de versión.
- Persistencia JDBC en PostgreSQL, esquema inicial y volumen con nombre en Docker Compose.
- Dockerfile multietapa con ejecución mediante usuario sin privilegios y entorno de desarrollo Docker Compose.
- Pruebas unitarias con JUnit y Mockito, cobertura de JaCoCo y mutación de la política de temperatura con PIT.
- Chart Helm inicial con valores por defecto y overrides dev y prod. Manifiesto inicial de ArgoCD y workflows de GitHub Actions para CI/GitOps y Pages. El despliegue y los workflows externos están pendientes de validación.
- ADR y estructura inicial de MkDocs. Archivos de seguimiento de implementación e historial de cambios.
- Comprobación local de Swagger, respuestas REST, regla de alerta y persistencia después de reiniciar PostgreSQL y la aplicación.
- Regresiones del servicio de aplicación para la precisión de `recordedAt` y la consulta del historial por sensor.
- Pruebas MockMvc de mediciones, historial, errores de validación y metadatos de versión.
- Pruebas de integración con Testcontainers, PostgreSQL y Failsafe. Verifican persistencia, restricciones y consistencia entre POST y GET. El workflow inicial recoge los resultados de Failsafe.
- Apache License 2.0 para el código original, con texto oficial, declaración en Maven y ADR de selección.
- Validación de dependencias, manifiestos, secretos e imagen con Trivy. Los reportes registran metadatos de hallazgos sin exponer los valores detectados.
- Pruebas pytest de los scripts de CI en `src/test/python`, con cobertura mínima de 80 % y reporte XML importado por SonarQube Cloud junto al de JaCoCo.
- Gate global de SonarQube en CI ([ADR-018](docs/adr/ADR-018.md)): la publicación exige análisis del mismo commit, cobertura global de al menos 80 %, cero vulnerabilidades y seguridad A.
- `CLAUDE.md` importa `AGENTS.md` como fuente única de instrucciones para Claude Code.
- *Build Once* ([ADR-019](docs/adr/ADR-019.md)): `Dockerfile.ci` empaqueta el JAR que `mvn verify` probó, transferido como artefacto y verificado por SHA-256 en `Validate`, en el build y en la publicación.
- Prueba funcional de la imagen en CI contra un PostgreSQL efímero: usuario no root, readiness, `/api/version` con el SHA del commit, regla de alerta de 40 y 40,1 °C, historial y OpenAPI.
- Job `Dev image build`: construye y prueba el `Dockerfile` de desarrollo solo cuando cambian `Dockerfile`, `.dockerignore` o `pom.xml`, sin condicionar la publicación.
- Despliegue en Kubernetes local (Docker Desktop, namespace `dev`) con Helm, validado con la imagen aprobada por digest, pruebas funcionales y persistencia tras recrear los Pods de la API y de PostgreSQL.
- ConfigMap `sensor-service-config` para `DB_URL` y `DB_USER`, con reinicio de los Pods cuando cambia.
- ArgoCD v3.6.4 en el namespace `argocd`, instalado desde el manifiesto oficial fijado y verificado por SHA-256. AppProject `sensor-service` restringido a un repositorio, al namespace `dev` y a cuatro tipos de recursos. Application `sensor-service-dev` sobre la rama protegida `gitops`, con sincronización automática y `selfHeal`, sin prune ni borrado en cascada. Guía [ArgoCD y GitOps](docs/argocd.md).
- Job `Promote to GitOps` y script `promote-gitops.py`. Promueven a la rama `gitops` el chart y la imagen aprobados por CI, con verificación en GHCR, protección contra ejecuciones antiguas, idempotencia, pausa de rollback, rutas autorizadas, reintentos sin force push y evidencia en `deploy/promotion.json`. Incluye 33 pruebas pytest.
- Sonda de disponibilidad `src/test/k8s/availability-probe.yaml` contra el Service ClusterIP.
- Guía [Kubernetes local](docs/kubernetes.md) con el Secret, la instalación, el acceso por `port-forward`, el backup y la restauración de PostgreSQL y el traspaso de Helm CLI a ArgoCD.

### Changed

- Terminación ordenada de la API en Kubernetes: `preStop` con la acción nativa `sleep` (5 s), `terminationGracePeriodSeconds` de 40 s y cierre ordenado de Spring Boot explícito con un plazo de 20 s, configurables en el bloque `shutdown` de los valores Helm. La plantilla rechaza tiempos inconsistentes. Objetivo: que el Pod saliente siga atendiendo mientras el Service retira su endpoint durante un rolling update.
- `GET /api/version` responde con `Cache-Control: no-store`, de modo que durante un rolling update cada respuesta refleja el Pod que la atendió. El cuerpo del contrato no cambia.
- `Build and scan` ya no compila con Maven dentro de Docker. Evita la segunda compilación y la dependencia de Maven Central, que había devuelto HTTP 429.
- El contexto de construcción de ambos Dockerfiles es ahora una lista de permitidos.
- Las instrucciones de trabajo de `AGENTS.md` se versionan después de retirar datos personales y detalles locales innecesarios. El estado de cada fase se registra en `PROGRESS.md`.
- Maven verifica un mínimo de 80 % de cobertura global de instrucciones, además del umbral de dominio existente.
- GitHub Actions prepara para revisión un parche de valores Helm con el digest verificado de GHCR. Se difiere la actualización automática de la rama GitOps a la fase de despliegue.
- El chart despliega `ghcr.io/jefer10/sensor-service` por digest (`59eed72`, `sha256:f09021d0…`) y PostgreSQL 16.16 por digest. Dev usa `ClusterIP` con acceso local en `127.0.0.1:8090` en lugar de `LoadBalancer` en 8080, que chocaba con Compose.
- `RollingUpdate` con `maxSurge: 1` y `maxUnavailable: 0`. `PGDATA` en un subdirectorio del volumen. `values-prod.yaml` se documenta como configuración propuesta, sin desplegar.
- La Application de ArgoCD apunta a la URL real del repositorio. Todavía no se aplica.

### Deprecated

### Removed

- MkDocs y MkDocs Material: `mkdocs.yml`, `requirements-docs.in` y `requirements-docs.txt` (29 paquetes fijados con hashes). El workflow `Documentation` dejó de ejecutar `mkdocs build` y mantuvo un bloqueo temporal hasta que existiera el portal estático ([ADR-020](docs/adr/ADR-020.md)). Se conservan los Markdown, los ADR y las evidencias.

### Fixed

- Probes de PostgreSQL con `timeoutSeconds: 3`: `pg_isready` superó el timeout de 1 s durante un `pg_dump`.
- `.gitattributes` fija `eol=lf` en `helm/` y `argocd/`: un checkout CRLF cambiaba `checksum/config` y habría reiniciado la API al sincronizar.
- Fallos transitorios de las probes de la API: con 0,5 CPU, Actuator superaba el timeout por defecto de 1 s. El timeout pasa a 3 s.
- SHA de `actions/configure-pages` v6.0.0 truncado e inexistente en el workflow de Pages.
- Objetivo de compilación Java 17, compatible con el Dockerfile y el JDK 21 de desarrollo.
- Normalización de `recordedAt` a microsegundos para conservar el mismo instante al consultar el registro en PostgreSQL.

### Security

- Exclusión de archivos de entorno, claves, credenciales y artefactos locales en Git y en el contexto de Docker. El ejemplo de entorno queda disponible con la contraseña vacía.
- Acciones fijadas por SHA, binario Trivy verificado mediante SHA-256, imágenes base fijadas por digest y permiso de escritura a GHCR limitado al trabajo de publicación.
- SonarScanner for Maven fijado a 5.8.0.7211, compatible con Maven 3.9. El análisis de `main` importa el XML combinado de JaCoCo y `Publish to GHCR` exige un Quality Gate exitoso.
- Los scripts de CI ya no abren rutas recibidas por argumento: el parche Helm usa la ruta constante del chart y el resumen de Trivy solo acepta nombres de una lista cerrada (SonarQube `pythonsecurity:S8707`).
- La descarga de Trivy solo acepta HTTPS, también en las redirecciones (`shell:S6506`).
- Las dependencias Python de CI y del portal se instalan solo como wheels desde lockfiles con hashes (`githubactions:S8541` y `S8544`).
- Pods de la API y de PostgreSQL sin root (UID 10001 y 10002), sin escalada de privilegios, sin capacidades, con seccomp `RuntimeDefault` y raíz de solo lectura. Trivy pasa de 20 a 1 hallazgos de configuración en el render de dev; queda `KSV-0125` (registro GHCR), aceptado.
- AppProject `default` de ArgoCD restringido: sin repositorios, destinos ni recursos permitidos.
- El StatefulSet de PostgreSQL lleva `Prune=false,Delete=false` para ArgoCD. La consola de ArgoCD solo es accesible por `port-forward` en loopback, y su contraseña inicial se reemplaza sin mostrarla.
- El StatefulSet retiene su PVC al eliminarse o reducirse. Actuator y PostgreSQL no se publican fuera del clúster, y la contraseña de la base se crea en un Secret fuera de Git sin pasar por argumentos ni salida.
- La prueba funcional de la imagen usa URL constantes en la dirección loopback `127.0.0.1` (puertos 18080 y 18081), que la regla `python:S5332` exime. Ningún argumento de línea de comandos llega a las peticiones (`pythonsecurity:S8703`). El tráfico no sale del runner.

[keep-a-changelog]: https://keepachangelog.com/es-ES/1.1.0/
[semver]: https://semver.org/lang/es/
