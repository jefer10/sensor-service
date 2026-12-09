"""Genera html/index.html y src/validation.json para los diagramas de Archify.

Uso, desde docs/architecture:
  python -I tools/build-index.py .                       # índice desde src/validation.json
  python -I tools/build-index.py . --receipts <carpeta>  # además, renueva validation.json

<carpeta> es la carpeta de trabajo de Archify (por ejemplo target/archify), con los
recibos <vista>.finalize-summary.json y review/*/<vista>.finalize-summary.json.
De cada recibo solo se conservan los gates, el número de referencias verificadas,
el commit y los SHA-256: nunca sus rutas absolutas. El índice comprueba que cada HTML
de html/ tiene el mismo SHA-256 que el artefacto validado.
"""
import hashlib
import html
import json
import sys
from pathlib import Path

GROUPS = [
    ("Arquitectura de software", ["01-c4-contexto", "02-c4-contenedores", "03-c4-componentes", "04-arquitectura-solucion"]),
    ("Infraestructura", ["05-despliegue-kubernetes", "11-persistencia-backup"]),
    ("DevSecOps", ["06-pipeline-cicd-devsecops", "07-build-once-gitops", "08-secuencia-despliegue",
                   "09-rolling-update-graceful", "10-rollback-git"]),
    ("Evolución arquitectónica", ["12-observabilidad-propuesta", "13-acceso-remoto-ngrok"]),
]
# Archify colorea por tipo de componente; el proyecto asigna a cada color un estado (ADR-014).
STATUS = {"backend": ("validado", "Validado"), "frontend": ("implementado", "Implementado"),
          "messagebus": ("propuesto", "Propuesto"), "external": ("pendiente", "Pendiente")}
TYPE_ES = {"architecture": "Arquitectura", "workflow": "Workflow", "sequence": "Secuencia", "dataflow": "Flujo de datos"}
ARCHIFY_VERSION = "3.3.5"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def newest_receipt(receipts, name):
    found = [p for p in [receipts / f"{name}.finalize-summary.json", *receipts.glob(f"review/*/{name}.finalize-summary.json")]
             if p.exists()]
    if not found:
        sys.exit(f"Sin recibo de finalize para {name}")
    return json.loads(max(found, key=lambda p: p.stat().st_mtime).read_text(encoding="utf-8"))


def refresh_validation(root, receipts):
    views = {}
    for _, names in GROUPS:
        for name in names:
            rec = newest_receipt(receipts, name)
            views[name] = {
                "type": rec["type"],
                "quality": rec["quality"],
                "gates": rec["gates"],
                "repositoryReferences": {k: rec["repositoryReferences"][k] for k in ("status", "revision", "count")},
                "specificationSha256": rec["specification"]["sha256"],
                "artifactSha256": rec["artifact"]["sha256"],
                "artifactBytes": rec["artifact"]["bytes"],
            }
    data = {"archifyVersion": ARCHIFY_VERSION, "views": views}
    (root / "src" / "validation.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8", newline="\n")


def elements(doc):
    for key in ("components", "nodes", "participants"):
        yield from doc.get(key, [])


def main():
    root = Path(sys.argv[1])
    if "--receipts" in sys.argv:
        refresh_validation(root, Path(sys.argv[sys.argv.index("--receipts") + 1]))
    validation = json.loads((root / "src" / "validation.json").read_text(encoding="utf-8"))
    esc = html.escape
    rows, problems = [], []
    for group, names in GROUPS:
        for name in names:
            doc = json.loads((root / "src" / f"{name}.json").read_text(encoding="utf-8"))
            v = validation["views"][name]
            if sha256(root / "src" / f"{name}.json") != v["specificationSha256"]:
                problems.append(f"{name}: la fuente JSON no es la validada")
            if sha256(root / "html" / f"{name}.html") != v["artifactSha256"]:
                problems.append(f"{name}: el HTML no es el validado")
            counts, paths = {}, []
            for el in elements(doc):
                counts[el["type"]] = counts.get(el["type"], 0) + 1
                for src in el.get("sources", []):
                    if src["path"] not in paths:
                        paths.append(src["path"])
            ok = all(g == "pass" for g in v["gates"].values()) and v["repositoryReferences"]["status"] == "verified"
            rows.append((group, name, doc, counts, paths, ok, v["repositoryReferences"]["count"]))
    if problems:
        sys.exit("\n".join(problems))

    out = []
    for group, name, doc, counts, paths, ok, refs in rows:
        chips = "".join(f'<span class="chip {STATUS[t][0]}">{STATUS[t][1]} · {counts[t]}</span>'
                        for t in ("backend", "frontend", "messagebus", "external") if t in counts)
        src_list = "".join(f"<li><code>{esc(p)}</code></li>" for p in paths)
        gate = (f'<span class="ok">✔ validate · deliver · check · browser-check</span><br><small>{refs} referencias verificadas</small>'
                if ok else '<span class="ko">✘ revisar validación</span>')
        out.append(f"""<tr data-group="{esc(group)}">
<td><a href="{name}.html"><strong>{esc(doc['meta']['title'])}</strong></a><br><small>{esc(group)} · {TYPE_ES[doc['diagram_type']]}</small></td>
<td><a href="{name}.html">html/{name}.html</a><br><a href="../png/{name}.png">png/{name}.png</a><br><a href="../svg/{name}.svg">svg/{name}.svg</a><br><a href="../src/{name}.json">src/{name}.json</a></td>
<td><details><summary>{len(paths)} archivos</summary><ul>{src_list}</ul></details></td>
<td>{chips}</td>
<td>{gate}</td>
</tr>""")

    revisions = {v["repositoryReferences"]["revision"] for v in validation["views"].values()}
    revision = revisions.pop() if len(revisions) == 1 else sys.exit("Las vistas no comparten el mismo commit")
    page = TEMPLATE.format(rows="".join(out), revision=revision, short=revision[:7], version=validation["archifyVersion"],
                           filters="".join(f'<button type="button" data-filter="{esc(g)}" aria-pressed="false">{esc(g)}</button>'
                                           for g, _ in GROUPS))
    (root / "html" / "index.html").write_text(page, encoding="utf-8", newline="\n")
    print("html/index.html", len(page.encode()), "bytes,", len(rows), "diagramas, commit", revision[:7])


TEMPLATE = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self' data:">
<title>Sensor Service · Diagramas de arquitectura (Archify)</title>
<style>
:root {{ --bg:#f8fafc; --fg:#0f172a; --muted:#475569; --card:#ffffff; --line:#e2e8f0;
  --green:#059669; --blue:#0891b2; --orange:#ea580c; --gray:#64748b; }}
:root[data-theme="dark"] {{ --bg:#0b1120; --fg:#e2e8f0; --muted:#94a3b8; --card:#111827; --line:#1f2937;
  --green:#34d399; --blue:#22d3ee; --orange:#fb923c; --gray:#94a3b8; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#0b1120; --fg:#e2e8f0; --muted:#94a3b8;
  --card:#111827; --line:#1f2937; --green:#34d399; --blue:#22d3ee; --orange:#fb923c; --gray:#94a3b8; }} }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font:15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; background:var(--bg); color:var(--fg); }}
header, main {{ max-width:1200px; margin:0 auto; padding:16px 20px; }}
header {{ display:flex; gap:16px; align-items:flex-start; justify-content:space-between; flex-wrap:wrap; }}
h1 {{ margin:8px 0 4px; font-size:1.5rem; }}
p {{ color:var(--muted); margin:4px 0; }}
a {{ color:var(--blue); }}
button {{ font:inherit; padding:6px 12px; border:1px solid var(--line); border-radius:8px; background:var(--card); color:var(--fg); cursor:pointer; }}
.legend {{ display:flex; flex-wrap:wrap; gap:8px; margin:12px 0; }}
.chip {{ display:inline-block; padding:2px 8px; margin:2px 4px 2px 0; border-radius:999px; font-size:.8rem; border:1.5px solid; white-space:nowrap; }}
.validado {{ color:var(--green); border-color:var(--green); }}
.implementado {{ color:var(--blue); border-color:var(--blue); }}
.propuesto {{ color:var(--orange); border-color:var(--orange); }}
.pendiente {{ color:var(--gray); border-color:var(--gray); }}
.filters {{ display:flex; flex-wrap:wrap; gap:8px; margin:8px 0 12px; }}
.filters button[aria-pressed="true"] {{ border-color:var(--blue); color:var(--blue); }}
.table-wrap {{ overflow-x:auto; background:var(--card); border:1px solid var(--line); border-radius:12px; }}
table {{ width:100%; border-collapse:collapse; min-width:820px; }}
th, td {{ text-align:left; vertical-align:top; padding:10px 12px; border-bottom:1px solid var(--line); }}
th {{ font-size:.8rem; text-transform:uppercase; letter-spacing:.04em; color:var(--muted); }}
td small {{ color:var(--muted); }}
code {{ font-size:.8rem; }}
ul {{ margin:6px 0 0; padding-left:18px; }}
.ok {{ color:var(--green); font-size:.85rem; }} .ko {{ color:#e11d48; }}
footer {{ max-width:1200px; margin:0 auto; padding:8px 20px 32px; color:var(--muted); font-size:.85rem; }}
</style>
</head>
<body>
<header>
<div>
<h1>Sensor Service · Diagramas de arquitectura</h1>
<p>13 vistas interactivas generadas con Archify v{version} desde el commit <code title="{revision}">{short}</code>, fuente de verdad de las referencias al código.</p>
<div class="legend" aria-label="Convención de estado">
<span class="chip validado">Verde · Validado</span><span class="chip implementado">Azul · Implementado</span>
<span class="chip propuesto">Naranja · Propuesto</span><span class="chip pendiente">Gris · Pendiente</span>
</div>
</div>
<button id="theme" type="button" aria-label="Cambiar entre modo claro y oscuro">Modo claro / oscuro</button>
</header>
<main>
<div class="filters" role="group" aria-label="Filtrar por grupo">
<button type="button" data-filter="" aria-pressed="true">Todas</button>
{filters}
</div>
<div class="table-wrap">
<table>
<thead><tr><th>Diagrama</th><th>Archivos</th><th>Fuentes del repositorio</th><th>Elementos por estado</th><th>Validación automática</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
</div>
</main>
<footer>
<p>Cada HTML funciona sin conexión. Los enlaces al código apuntan a GitHub y están fijados al commit.
"Validación automática" significa que pasaron los gates de Archify y que las referencias se verificaron contra el commit; no sustituye la revisión humana.</p>
<p>Diagramas generados con <a href="https://github.com/tt-a1i/archify">Archify</a> (Apache-2.0).</p>
</footer>
<script>
(function () {{
  var root = document.documentElement, key = 'sensor-archify-theme';
  try {{ var saved = localStorage.getItem(key); if (saved) root.setAttribute('data-theme', saved); }} catch (e) {{}}
  document.getElementById('theme').addEventListener('click', function () {{
    var dark = root.getAttribute('data-theme') ? root.getAttribute('data-theme') === 'dark'
      : window.matchMedia('(prefers-color-scheme: dark)').matches;
    var next = dark ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    try {{ localStorage.setItem(key, next); }} catch (e) {{}}
  }});
  var buttons = document.querySelectorAll('[data-filter]');
  buttons.forEach(function (b) {{
    b.addEventListener('click', function () {{
      buttons.forEach(function (x) {{ x.setAttribute('aria-pressed', String(x === b)); }});
      document.querySelectorAll('tbody tr').forEach(function (row) {{
        row.hidden = b.dataset.filter !== '' && row.dataset.group !== b.dataset.filter;
      }});
    }});
  }});
}})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
