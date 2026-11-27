#!/usr/bin/env bash
# Compila el ejecutable de Linux dentro de un contenedor y lo deja en dist/ZoteroReader (NFR-012, CR-006).
# Requiere Docker. Se puede ejecutar desde Linux, desde WSL o desde Git Bash en Windows.
set -euo pipefail
cd "$(dirname "$0")/.."
docker build -f herramientas/Dockerfile.linux -t zoteroreader-linux .
mkdir -p dist
contenedor=$(docker create zoteroreader-linux)
trap 'docker rm -f "$contenedor" >/dev/null' EXIT
docker start -a "$contenedor"
docker cp "$contenedor:/obra/dist/ZoteroReader" dist/ZoteroReader
ls -l dist/ZoteroReader
