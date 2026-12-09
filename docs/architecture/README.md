# Diagramas de arquitectura (Archify)

Trece vistas interactivas de `sensor-service` generadas con [Archify](https://github.com/tt-a1i/archify) v3.3.5 a partir del código, la configuración y las evidencias del repositorio. Cada HTML es autocontenido, funciona sin conexión y no carga recursos externos.

**Punto de entrada:** [html/index.html](html/index.html). GitHub no ejecuta HTML: para navegar las vistas, descarga la carpeta o abre el archivo en local. Las imágenes PNG sí se ven en GitHub.

**Fuente de verdad.** Todas las referencias al código están fijadas al commit [`10008760b8a73530084fdd9b8f8d47b96cef67b2`](https://github.com/jefer10/sensor-service/tree/10008760b8a73530084fdd9b8f8d47b96cef67b2) (`1000876`), y Archify las verificó una por una contra ese commit (143 en total). Si el código cambia, los diagramas siguen describiendo ese commit hasta que se regeneren.

## Estructura

| Carpeta | Contenido |
| --- | --- |
| `html/` | `index.html` y las 13 vistas interactivas. Deben estar en la misma carpeta, porque la navegación entre vistas usa enlaces relativos |
| `src/` | Fuente JSON editable de cada vista y `validation.json`, con los gates superados, el número de referencias, el commit y el SHA-256 de cada fuente y cada HTML validados |
| `svg/` | Exportación estática en tema claro |
| `png/` | Imagen al doble de resolución generada desde el SVG, para presentaciones y para verla en GitHub |
| `tools/` | `build-index.py` regenera el índice; `export-png.sh` regenera los PNG |

## Convención de estados

| Color | Estado | Significado |
| --- | --- | --- |
| Verde | Validado | Implementado y con evidencia registrada en [PROGRESS](../../PROGRESS.md) |
| Azul | Implementado | Existe en el código o la configuración, sin evidencia de uso |
| Naranja | Propuesto | Ampliación prevista; no está instalada |
| Gris | Pendiente | Requisito o decisión sin completar |

Archify colorea por tipo de componente. El proyecto asigna a cada color un estado y lo rotula en la leyenda y en cada elemento ([ADR-014](../adr/ADR-014.md)). Prometheus, Grafana, Metrics Server, HPA, k6 y ngrok figuran como propuestos. La autenticación previa a ngrok sigue pendiente. La instantánea de los diagramas conserva el estado pendiente de Pages que tenía al generarse. El estado actual del portal está en [ADR-020](../adr/ADR-020.md).

## Catálogo

| # | Vista | Grupo | Tipo | Archivos | Referencias |
| --- | --- | --- | --- | --- | --- |
| 1 | C4 Contexto | Arquitectura de software | Arquitectura | [HTML](html/01-c4-contexto.html) · [PNG](png/01-c4-contexto.png) · [SVG](svg/01-c4-contexto.svg) · [JSON](src/01-c4-contexto.json) | 11 |
| 2 | C4 Contenedores, ambiente dev | Arquitectura de software | Arquitectura | [HTML](html/02-c4-contenedores.html) · [PNG](png/02-c4-contenedores.png) · [SVG](svg/02-c4-contenedores.svg) · [JSON](src/02-c4-contenedores.json) | 12 |
| 3 | C4 Componentes, API por capas | Arquitectura de software | Arquitectura | [HTML](html/03-c4-componentes.html) · [PNG](png/03-c4-componentes.png) · [SVG](svg/03-c4-componentes.svg) · [JSON](src/03-c4-componentes.json) | 12 |
| 4 | Arquitectura de solución: CI en GitHub, CD por GitOps local | Arquitectura de software | Arquitectura | [HTML](html/04-arquitectura-solucion.html) · [PNG](png/04-arquitectura-solucion.png) · [SVG](svg/04-arquitectura-solucion.svg) · [JSON](src/04-arquitectura-solucion.json) | 12 |
| 5 | Despliegue en Kubernetes local (Docker Desktop) | Infraestructura | Arquitectura | [HTML](html/05-despliegue-kubernetes.html) · [PNG](png/05-despliegue-kubernetes.png) · [SVG](svg/05-despliegue-kubernetes.svg) · [JSON](src/05-despliegue-kubernetes.json) | 16 |
| 6 | Pipeline CI/CD y DevSecOps | DevSecOps | Workflow | [HTML](html/06-pipeline-cicd-devsecops.html) · [PNG](png/06-pipeline-cicd-devsecops.png) · [SVG](svg/06-pipeline-cicd-devsecops.svg) · [JSON](src/06-pipeline-cicd-devsecops.json) | 14 |
| 7 | Build Once y promoción GitOps | DevSecOps | Flujo de datos | [HTML](html/07-build-once-gitops.html) · [PNG](png/07-build-once-gitops.png) · [SVG](svg/07-build-once-gitops.svg) · [JSON](src/07-build-once-gitops.json) | 11 |
| 8 | Secuencia del despliegue automático | DevSecOps | Secuencia | [HTML](html/08-secuencia-despliegue.html) · [PNG](png/08-secuencia-despliegue.png) · [SVG](svg/08-secuencia-despliegue.svg) · [JSON](src/08-secuencia-despliegue.json) | 6 |
| 9 | Rolling Update, preStop y cierre ordenado | DevSecOps | Secuencia | [HTML](html/09-rolling-update-graceful.html) · [PNG](png/09-rolling-update-graceful.png) · [SVG](svg/09-rolling-update-graceful.svg) · [JSON](src/09-rolling-update-graceful.json) | 7 |
| 10 | Rollback por Git | DevSecOps | Workflow | [HTML](html/10-rollback-git.html) · [PNG](png/10-rollback-git.png) · [SVG](svg/10-rollback-git.svg) · [JSON](src/10-rollback-git.json) | 8 |
| 11 | Persistencia de PostgreSQL, PVC y backup | Infraestructura | Arquitectura | [HTML](html/11-persistencia-backup.html) · [PNG](png/11-persistencia-backup.png) · [SVG](svg/11-persistencia-backup.svg) · [JSON](src/11-persistencia-backup.json) | 13 |
| 12 | Observabilidad: estado actual y ampliación propuesta | Evolución arquitectónica | Arquitectura | [HTML](html/12-observabilidad-propuesta.html) · [PNG](png/12-observabilidad-propuesta.png) · [SVG](svg/12-observabilidad-propuesta.svg) · [JSON](src/12-observabilidad-propuesta.json) | 13 |
| 13 | Acceso remoto con ngrok | Evolución arquitectónica | Arquitectura | [HTML](html/13-acceso-remoto-ngrok.html) · [PNG](png/13-acceso-remoto-ngrok.png) · [SVG](svg/13-acceso-remoto-ngrok.svg) · [JSON](src/13-acceso-remoto-ngrok.json) | 8 |

La vista 4 enlaza las vistas 5 a 8 y 10 a 13; la 2 enlaza la 3 y la 11; la 5 enlaza la 9. Cada vista vuelve a su vista superior o al índice.

## Validación

- **Archify.** `finalize --quality showcase` superó en las 13 vistas los gates `validate`, `deliver`, `check` y `browser-check`, con las referencias al repositorio verificadas. El resultado está en [src/validation.json](src/validation.json), sin rutas locales.
- **Revisión visual.** Se revisaron capturas de 1440×900 de las 13 vistas.
- **Integridad.** `tools/build-index.py` se niega a generar el índice si una fuente o un HTML no coincide con el SHA-256 validado.
- **Sin conexión y sin datos sensibles.** Se abrieron los HTML con la red bloqueada y se buscaron credenciales, tokens, correos, rutas locales y recursos externos, sin hallazgos. El único enlace externo de cada HTML, además de los enlaces al código fijados al commit, es la atribución de Archify.

## Regeneración

Archify v3.3.5 se instala fuera del repositorio, en `~/.claude/skills/archify`, desde el commit firmado `9045d28304f325409b5170198633bb653fc203b9`, después de comprobar el SHA-256 del paquete ([ADR-014](../adr/ADR-014.md)). Se necesita Node.js ≥18 y Chrome o Edge. Los comandos se ejecutan desde la raíz del repositorio, en Git Bash:

```bash
export ARCHIFY_UPDATE_CHECK_DISABLED=1 ARCHIFY_UPDATE_NOTICE_DISABLED=1
ARCHIFY=~/.claude/skills/archify/bin
mkdir -p target/archify/svg

# 1. Editar la fuente y actualizar meta.repository.revision al commit que se va a describir.
# 2. Generar y validar cada vista en target/archify, que Git ignora. <tipo> es architecture,
#    workflow, sequence o dataflow, según diagram_type en el JSON.
node $ARCHIFY/archify.mjs finalize <tipo> docs/architecture/src/<vista>.json target/archify/<vista>.html \
  --repo-root . --quality showcase --no-update-notice --json
# 3. Exportar el SVG en tema claro.
node $ARCHIFY/export-svg.mjs target/archify/<vista>.html target/archify/svg/<vista>.svg light
# 4. Revisar las vistas en el navegador. Después, copiar los HTML a html/ y los SVG a svg/.
# 5. En docs/architecture, regenerar los PNG, validation.json y el índice.
cd docs/architecture
bash tools/export-png.sh
python -I tools/build-index.py . --receipts ../../target/archify
```

Si una vista vuelve a ejecutarse con `--out-dir`, `build-index.py` toma su recibo más reciente. Una regeneración reemplaza los HTML completos, de unos 930 KB cada uno, así que conviene regenerar solo cuando cambie la arquitectura y en un único commit.

## Referencias arquitectónicas

- [ADR-001](../adr/ADR-001.md) Arquitectura por capas con puerto de persistencia: vista 3.
- [ADR-004](../adr/ADR-004.md), [ADR-005](../adr/ADR-005.md) y [ADR-006](../adr/ADR-006.md) Kubernetes local, Helm y ArgoCD con la rama `gitops`: vistas 2, 5, 8 y 10.
- [ADR-007](../adr/ADR-007.md), [ADR-008](../adr/ADR-008.md), [ADR-010](../adr/ADR-010.md), [ADR-011](../adr/ADR-011.md) y [ADR-018](../adr/ADR-018.md) Runner de GitHub, SonarQube Cloud, mutation testing, Trivy y gate global: vista 6.
- [ADR-009](../adr/ADR-009.md) PostgreSQL en StatefulSet con PVC: vista 11.
- [ADR-012](../adr/ADR-012.md) Observabilidad: vista 12.
- [ADR-013](../adr/ADR-013.md) ngrok: vista 13.
- [ADR-014](../adr/ADR-014.md) Archify para los diagramas interactivos.
- [ADR-016](../adr/ADR-016.md) y [ADR-019](../adr/ADR-019.md) Trazabilidad por SHA y Build Once: vistas 7 y 8.
- [ADR-020](../adr/ADR-020.md) Portal estático en lugar de MkDocs: vista 4.
- [Guía de Kubernetes](../kubernetes.md) y [guía de ArgoCD](../argocd.md).

Archify se distribuye con licencia Apache-2.0. Cada HTML incluye sus avisos de licencia.
