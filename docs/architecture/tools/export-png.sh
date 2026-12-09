#!/usr/bin/env bash
# Exporta cada svg/<vista>.svg a png/<vista>.png al doble de su tamaño con Chrome sin interfaz.
# Uso, desde docs/architecture (Git Bash o Linux):  CHROME=<ruta a chrome> bash tools/export-png.sh
# No usa la red: el SVG se carga desde disco con una política CSP que solo admite archivos locales.
set -euo pipefail
CHROME="${CHROME:-/c/Program Files/Google/Chrome/Application/chrome.exe}"
profile="$(mktemp -d)"
trap 'rm -rf "$profile"' EXIT
mkdir -p png
for svg in svg/*.svg; do
  name="$(basename "$svg" .svg)"
  read -r width height < <(grep -oE 'viewBox="[0-9. ]+"' "$svg" | head -1 | tr -d '"' | cut -d= -f2 |
    awk '{printf "%d %d\n", $3*2, $4*2}')
  page="png/_$name.html"
  cat > "$page" <<EOF
<!DOCTYPE html><html><head><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src file: data:; style-src 'unsafe-inline'"><style>html,body{margin:0;background:#fff}img{display:block;width:${width}px;height:${height}px}</style></head><body><img src="../svg/$name.svg"></body></html>
EOF
  to_native() { if command -v cygpath >/dev/null; then cygpath "$1" "$2"; else echo "$2"; fi; }
  "$CHROME" --headless=new --disable-gpu --no-first-run --user-data-dir="$profile" --allow-file-access-from-files \
    --hide-scrollbars --window-size="$width,$height" --screenshot="$(to_native -w "$PWD/png/$name.png")" \
    "file:///$(to_native -m "$PWD/$page")" >/dev/null 2>&1
  rm "$page"
  echo "png/$name.png ${width}x${height}"
done
