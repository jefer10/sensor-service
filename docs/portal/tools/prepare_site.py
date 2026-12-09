from __future__ import annotations

import hashlib
import json
import posixpath
import re
import shutil
import subprocess
from collections import Counter
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory
from urllib.parse import quote, unquote, urlsplit, urlunsplit

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[3]
PORTAL = ROOT / "docs/portal"
ARCHITECTURE = ROOT / "docs/architecture"
OUTPUT = ROOT / "target/portal-site"
SNAPSHOT = "10008760b8a73530084fdd9b8f8d47b96cef67b2"
PAGES = {
    "index": "Inicio",
    "arquitectura": "Arquitectura",
    "pipeline": "CI/CD",
    "decisiones": "Decisiones",
    "calidad": "Calidad",
    "disponibilidad": "Disponibilidad",
    "infraestructura": "Infraestructura",
    "documentacion": "Guías",
    "evaluacion": "Evaluación",
}
GUIDES = {
    "README.md": "guias/readme.html",
    "CHANGELOG.md": "guias/changelog.html",
    "docs/kubernetes.md": "guias/kubernetes.html",
    "docs/argocd.md": "guias/argocd.html",
    "docs/evaluation.md": "guias/evaluation.html",
    "docs/architecture/README.md": "guias/archify.html",
    "docs/portal/README.md": "guias/portal.html",
    "docs/adr/index.md": "decisiones.html",
}
GROUPS = {
    "Arquitectura de software": ("01", "02", "03", "04"),
    "Infraestructura": ("05", "11"),
    "DevSecOps": ("06", "07", "08", "09", "10"),
    "Evolución arquitectónica": ("12", "13"),
}
STATIC = {
    "assets/css/portal.css": PORTAL / "assets/css/portal.css",
    "assets/js/tema.js": PORTAL / "assets/js/tema.js",
    "assets/images/favicon.png": PORTAL / "assets/images/favicon.png",
    "LICENSE.txt": ROOT / "LICENSE",
}
PATTERNS = {
    "ruta local de usuario": r"(?i)\b[a-z]:[\\/]+(?:users|documents and settings|windows|program files)[\\/]",
    "directorio personal": r"(?i)(?<![a-z0-9])(?:/Users/|/home/)[\w.-]+/",
    "dirección personal": r"(?i)[a-z0-9._%+-]+@[a-z0-9.-]+\.(?:com|net|org|edu|co|io|dev)\b",
    "token de acceso": r"\b(?:gh[pousr]_[A-Za-z0-9]{24,}|github_pat_[A-Za-z0-9_]{24,}|AKIA[A-Z0-9]{16}|xox[baprs]-[A-Za-z0-9-]{12,})\b",
    "clave privada": r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
    "credenciales en una URL": r"(?i)\b(?:https?|postgres(?:ql)?)://[^\s<>/:@]+:[^\s<>/@]+@",
    "contraseña o token literal": r"(?im)^\s*(?:DB_PASSWORD|POSTGRES_PASSWORD|SONAR_TOKEN|GITHUB_TOKEN|GH_TOKEN)\s*[:=]\s*['\"]?[a-z0-9_!%+./-]{8,}",
}

MD = MarkdownIt("commonmark", {"html": False}).enable("table")


def checked_file(path: Path) -> Path:
    if not path.is_file() or path.resolve() != path:
        raise ValueError(f"Archivo ausente o enlazado: {path.relative_to(ROOT)}")
    return path


def portal_page(destination, title, body, active, layout=""):
    root = "../" * destination.count("/")
    links = []
    for page, label in PAGES.items():
        current = ' aria-current="page"' if page == active else ""
        links.append(f'<a href="{root}{page}.html"{current}>{label}</a>')
    return Template((PORTAL / "template.html").read_text(encoding="utf-8")).substitute(
        title=escape(title), root=root, navigation="\n".join(links), body=body, layout=layout
    )


def write_html(site, destination, title, body, active, layout=""):
    output = site / destination
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(portal_page(destination, title, body, active, layout), encoding="utf-8", newline="\n")


def diagram_files():
    receipt = json.loads(checked_file(ARCHITECTURE / "src/validation.json").read_text(encoding="utf-8"))
    views = receipt["views"]
    expected = sorted(prefix for prefixes in GROUPS.values() for prefix in prefixes)
    if sorted(slug[:2] for slug in views) != expected:
        raise ValueError("El inventario de vistas no coincide con el catálogo del portal.")
    if sorted(path.stem for path in (ARCHITECTURE / "html").glob("*.html") if path.stem != "index") != sorted(views):
        raise ValueError("Hay vistas HTML sin su comprobante en validation.json.")

    assets = {}
    titles = {}
    for slug, review in sorted(views.items()):
        if not re.fullmatch(r"[0-9]{2}-[a-z0-9-]+", slug):
            raise ValueError(f"Identificador de vista inválido: {slug}")
        if review["repositoryReferences"]["revision"] != SNAPSHOT:
            raise ValueError(f"Revisión de Archify inesperada: {slug}")
        for directory, extension, hash_key in (
            ("html", "html", "artifactSha256"), ("src", "json", "specificationSha256"),
            ("svg", "svg", None), ("png", "png", None),
        ):
            relative = f"{directory}/{slug}.{extension}"
            source = checked_file(ARCHITECTURE / relative)
            if hash_key and hashlib.sha256(source.read_bytes()).hexdigest() != review[hash_key]:
                raise ValueError(f"SHA-256 de Archify no coincide: {relative}")
            assets[f"architecture/{relative}"] = source
        specification = json.loads(assets[f"architecture/src/{slug}.json"].read_text(encoding="utf-8"))
        titles[slug] = specification["meta"]["title"].split(" · ", 1)[-1].removesuffix(" — Sensor Service")

    for relative in ("html/index.html", "src/validation.json"):
        assets[f"architecture/{relative}"] = checked_file(ARCHITECTURE / relative)
    return assets, titles


def diagram_catalog(site, titles):
    groups = []
    for group, prefixes in GROUPS.items():
        cards = []
        for slug, title in titles.items():
            if slug[:2] not in prefixes:
                continue
            label = escape(title)
            status = (
                '<span class="status proposed">Propuesto</span>' if slug[:2] in ("12", "13")
                else '<span class="status valid">Validado</span>'
            )
            cards.append(f"""
              <article class="card diagram">
                <a href="vistas/{slug}.html" aria-label="Abrir {label}">
                  <img src="architecture/png/{slug}.png" alt="" loading="lazy">
                </a>
                <h3><a href="vistas/{slug}.html">{label}</a></h3>
                <p>{status}</p>
                <ul class="mini-links">
                  <li><a href="architecture/svg/{slug}.svg" aria-label="SVG de {label}">SVG</a></li>
                  <li><a href="architecture/png/{slug}.png" download aria-label="Descargar PNG de {label}">PNG</a></li>
                  <li><a href="architecture/src/{slug}.json" aria-label="Fuente JSON de {label}">JSON</a></li>
                </ul>
              </article>""")
            body = f"""
              <p><a href="../arquitectura.html">Volver al catálogo</a></p>
              <h1>{label}</h1>
              <p class="actions">
                <a class="button" href="../architecture/html/{slug}.html">Abrir en pantalla completa</a>
                <a href="../architecture/svg/{slug}.svg">Ver SVG</a>
                <a href="../architecture/png/{slug}.png" download>Descargar PNG</a>
                <a href="../architecture/src/{slug}.json">Consultar JSON</a>
              </p>
              <iframe class="diagram-frame" title="{label}" sandbox="allow-scripts allow-downloads allow-popups allow-popups-to-escape-sandbox" src="../architecture/html/{slug}.html"></iframe>
              <p>Selecciona un elemento del diagrama para consultar sus referencias al código y a los ADR.</p>"""
            write_html(site, f"vistas/{slug}.html", title, body, "arquitectura")
        groups.append(f'<section><h2>{group}</h2><div class="grid">{"".join(cards)}</div></section>')
    return "".join(groups)


def heading_id(text, counts):
    slug = re.sub(r"[^\w\s-]", "", text.strip().lower()).replace(" ", "-") or "seccion"
    count = counts[slug]
    counts[slug] += 1
    return f"{slug}-{count}" if count else slug


def markdown_link(value, source, destination, published, tracked):
    url = urlsplit(value)
    if url.scheme or url.netloc or not url.path:
        return value
    if url.path.startswith("/"):
        raise ValueError(f"Ruta absoluta en Markdown: {source}")
    path = posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(url.path)))
    if path in published:
        relative = posixpath.relpath(published[path], posixpath.dirname(destination) or ".")
        return urlunsplit(("", "", relative, url.query, url.fragment))
    if path in tracked or any(candidate.startswith(path + "/") for candidate in tracked):
        mode = "blob" if path in tracked else "tree"
        return urlunsplit(("https", "github.com", f"/jefer10/sensor-service/{mode}/main/{quote(path)}", url.query, url.fragment))
    raise ValueError(f"Enlace Markdown sin destino: {source} → {path}")


def render_markdown(source, destination, published, tracked):
    markdown = checked_file(ROOT / source).read_text(encoding="utf-8")
    env = {}
    tokens = MD.parse(markdown, env)
    counts = Counter()
    title = None
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            children = tokens[index + 1].children
            text = "".join(child.content for child in children if child.type in ("text", "code_inline"))
            token.attrSet("id", heading_id(text, counts))
            if title is None:
                title = text
        elif token.type == "table_open":
            token.attrSet("class", "document-table")
        elif token.type in ("th_open", "td_open") and token.attrGet("style"):
            alignment = token.attrs.pop("style").removeprefix("text-align:")
            token.attrSet("class", f"align-{alignment}")
        for child in token.children or ():
            if child.type == "image":
                raise ValueError(f"Imagen Markdown requiere revisión para publicación: {source}")
            if child.type == "link_open":
                child.attrSet("href", markdown_link(child.attrGet("href"), source, destination, published, tracked))

    if not title:
        raise ValueError(f"Documento sin encabezado: {source}")
    body = MD.renderer.render(tokens, MD.options, env)
    body = body.replace('<table class="document-table">', '<div class="table-scroll" tabindex="0" role="region" aria-label="Tabla desplazable"><table>')
    return title, body.replace("</table>", "</table></div>")


class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if value and name in ("href", "src"):
                self.links.append((tag, name, value))
            elif value and name == "id":
                self.ids.add(value)


def validate_links(site, files):
    pages = {}
    for path in sorted(files):
        if path.endswith(".html"):
            parser = PageLinks()
            parser.feed((site / path).read_text(encoding="utf-8"))
            pages[path] = parser

    link_count = 0
    broken = []
    for page, parser in pages.items():
        for tag, attr, link in parser.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                if tag == "a" and attr == "href" and url.scheme == "https":
                    continue
                raise ValueError(f"Recurso externo o protocolo no permitido: {page} → {tag}[{attr}]")
            if "\\" in url.path or url.path.startswith("/"):
                raise ValueError(f"URL incompatible con el prefijo del sitio: {page} → {link}")
            target = posixpath.normpath(posixpath.join(posixpath.dirname(page), unquote(url.path))) if url.path else page
            if target not in files:
                broken.append(f"Enlace roto: {page} → {link}")
            if url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
                broken.append(f"Ancla rota: {page} → {link}")
            link_count += 1
    if broken:
        raise ValueError("\n".join(broken))
    return len(pages), link_count


def validate_publication(site, expected):
    files = {path.relative_to(site).as_posix() for path in site.rglob("*") if path.is_file()}
    if files != expected:
        raise ValueError(f"Inventario distinto de la lista permitida: {sorted(files ^ expected)}")
    for name in sorted(files):
        file = site / name
        if file.resolve() != file:
            raise ValueError(f"Enlace simbólico en el artefacto: {name}")
        if file.suffix == ".png":
            continue
        content = file.read_text(encoding="utf-8")
        for label, pattern in PATTERNS.items():
            if re.search(pattern, content):
                raise ValueError(f"Revisión de publicación: {label} en {name}.")
    return validate_links(site, files)


def prepare(site):
    assets, views = diagram_files()
    assets.update(STATIC)
    for destination, source in assets.items():
        output = site / destination
        output.parent.mkdir(parents=True, exist_ok=True)
        source = checked_file(source)
        if destination in STATIC and source.suffix != ".png":
            output.write_text(source.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        else:
            shutil.copyfile(source, output)
    (site / ".nojekyll").touch()

    adr_sources = sorted(path.relative_to(ROOT).as_posix() for path in (ROOT / "docs/adr").glob("ADR-*.md"))
    decisions = {source: f"adr/{Path(source).stem}.html" for source in adr_sources}
    adr_index = (ROOT / "docs/adr/index.md").read_text(encoding="utf-8")
    if set(re.findall(r"\]\((ADR-[0-9]+\.md)\)", adr_index)) != {Path(source).name for source in adr_sources}:
        raise ValueError("El índice de ADR debe incluir todas las decisiones versionadas.")
    documents = GUIDES | decisions
    published = documents | {source.relative_to(ROOT).as_posix(): destination for destination, source in assets.items()}
    tracked = set(subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode("utf-8").split("\0"))
    catalog = diagram_catalog(site, views)

    for page in PAGES:
        if page == "decisiones":
            continue
        body = (PORTAL / "pages" / f"{page}.html").read_text(encoding="utf-8")
        body = body.replace("<!-- diagramas -->", catalog)
        write_html(site, f"{page}.html", PAGES[page], body, page)

    for source, destination in documents.items():
        title, body = render_markdown(source, destination, published, tracked)
        active = "decisiones" if destination == "decisiones.html" or source in decisions else "documentacion"
        if source in decisions:
            siblings = list(decisions.values())
            index = siblings.index(destination)
            links = ['<a href="../decisiones.html">Índice de ADR</a>']
            for offset, label in ((-1, "Anterior"), (1, "Siguiente")):
                if 0 <= index + offset < len(siblings):
                    sibling = Path(siblings[index + offset])
                    links.append(f'<a href="{sibling.name}">{label} · {sibling.stem}</a>')
            body = f'<nav class="document-nav" aria-label="Decisiones">{"".join(links)}</nav>' + body
        write_html(site, destination, title, body, active, "reading")

    expected = set(assets) | set(documents.values()) | {f"{page}.html" for page in PAGES}
    expected |= {f"vistas/{slug}.html" for slug in views} | {".nojekyll"}
    pages, links = validate_publication(site, expected)
    print(f"{len(expected)} archivos permitidos, {pages} páginas y {links} enlaces internos comprobados.")
    print(f"{len(views)} HTML y fuentes Archify verificados por SHA-256. {len(decisions)} ADR renderizados.")
    for name in sorted(expected):
        print(f"  {name}")


def main():
    try:
        if OUTPUT.resolve() != OUTPUT:
            raise ValueError("La salida del portal debe quedar dentro de target sin enlaces.")
        OUTPUT.parent.mkdir(exist_ok=True)
        if OUTPUT.exists() and not (OUTPUT / ".nojekyll").is_file():
            raise ValueError("target/portal-site existe y no contiene una preparación previa del portal.")
        with TemporaryDirectory(prefix="portal-", dir=OUTPUT.parent) as temporary:
            staging = Path(temporary) / "site"
            staging.mkdir()
            prepare(staging)
            previous = Path(temporary) / "previous"
            if OUTPUT.exists():
                OUTPUT.rename(previous)
            try:
                staging.rename(OUTPUT)
            except OSError:
                if previous.exists():
                    previous.rename(OUTPUT)
                raise
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Error al preparar el portal: {error}") from error


if __name__ == "__main__":
    main()
