# Portal estático de Sensor Service

La interfaz está en `pages/`, con los estilos y el selector de tema en `assets/`. La plantilla común aloja la navegación. El catálogo reutiliza los HTML, SVG, PNG y JSON versionados de Archify. Las guías y decisiones se convierten desde los Markdown originales cada vez que se prepara el sitio.

## Preparación local

Desde la raíz del repositorio, en PowerShell, crea un entorno virtual en `target/` e instala el conversor desde ruedas con versiones y hashes fijados. La preparación verifica la lista de archivos publicables, los patrones de datos sensibles, enlaces y anclas y los SHA-256 de las fuentes y los HTML de Archify. El resultado queda en `target/portal-site/`, que Git ignora.

```powershell
python -m venv target/portal-venv
target/portal-venv/Scripts/python -m pip install --disable-pip-version-check --only-binary :all: --require-hashes -r docs/portal/tools/requirements.txt
target/portal-venv/Scripts/python -B -m unittest discover -s docs/portal/tools
target/portal-venv/Scripts/python -B docs/portal/tools/prepare_site.py
target/portal-venv/Scripts/python -m http.server 8079 --bind 127.0.0.1 --directory target/portal-site
```

Abre `http://127.0.0.1:8079/` y termina el servidor con Ctrl+C. Los enlaces son relativos para funcionar también bajo `/sensor-service/`. Los enlaces a evidencias externas requieren conexión. La generación de los diagramas originales se describe en la [guía de Archify](../architecture/README.md#regeneración).

## Conversión y seguridad

[markdown-it-py](https://pypi.org/project/markdown-it-py/4.3.0/) usa CommonMark con HTML crudo desactivado y soporte de tablas. Su única dependencia de ejecución es [mdurl](https://pypi.org/project/mdurl/0.1.2/). Ambas se usan durante la preparación. Para actualizarlas, revisa sus avisos y la metadata del wheel en PyPI, actualiza las versiones y hashes en `tools/requirements.txt`, repite las pruebas y revisa el contenido renderizado.

El script enumera los ADR desde el índice versionado, permite únicamente las guías revisadas y copia los archivos Archify listados en su comprobante. El artefacto contiene la licencia Apache 2.0 del proyecto y conserva la atribución original de Archify. Las páginas propias tienen una política de seguridad de contenido y el visor integrado se aísla en un iframe. Los HTML originales se pueden abrir directamente a pantalla completa.

Para incorporar una guía, revisa primero si contiene datos sensibles y luego añade su fuente al mapa `GUIDES`. El artefacto excluye .env, backups, logs, los archivos de trabajo de agentes y el PROGRESS completo. Las guías referencian repositorio y ejecuciones de forma explícita. La revisión automatizada cubre patrones conocidos y se complementa con la revisión del diff.

## Publicación

[Portal público](https://jefer10.github.io/sensor-service/) · [Primera publicación verificada](https://github.com/jefer10/sensor-service/actions/runs/48243224287).

El workflow [Documentation](https://github.com/jefer10/sensor-service/actions/workflows/pages.yml) valida las rutas documentales en PR. Con GitHub Pages configurado con la fuente **GitHub Actions**, `PAGES_ENABLED=true` y el entorno `github-pages`, una actualización documental en `main` prepara y publica el artefacto. También se puede ejecutar manualmente desde **Actions → Documentation → Run workflow**, seleccionando `main`. El job de publicación registra la URL y el SHA. La publicación documental es independiente del pipeline de imágenes.

**Costo adicional autorizado y previsto** 0 COP. GitHub Pages aloja el portal. El clúster, las consolas administrativas y la API local conservan su propio esquema de acceso.
