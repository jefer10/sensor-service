#!/usr/bin/env bash
set -euo pipefail

version=0.77.0
archive="trivy_${version}_Linux-64bit.tar.gz"
checksum=c9504e6ff8184b91e8e7266c84ad8538f76347f1e5488e07cb083855883cd9a6
install_dir="$RUNNER_TEMP/sensor-trivy-bin"
mkdir -p "$install_dir"
cd "$install_dir"

# Release downloads redirect to a CDN: allow HTTPS only, for the request and every redirect.
curl --proto '=https' --proto-redir '=https' --tlsv1.2 \
  --fail --silent --show-error --location --retry 3 \
  --output "$archive" "https://github.com/aquasecurity/trivy/releases/download/v${version}/${archive}"
printf '%s  %s\n' "$checksum" "$archive" | sha256sum --check --strict
tar -xzf "$archive" trivy
printf '%s\n' "$install_dir" >> "$GITHUB_PATH"
./trivy --version
