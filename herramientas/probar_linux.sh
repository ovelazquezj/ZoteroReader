#!/usr/bin/env bash
# Ejecuta la autoprueba del ejecutable de Linux en varias distribuciones (NFR-012, CR-006).
# Requiere Docker. Uso: bash herramientas/probar_linux.sh [imagen ...]
#
# Las imágenes de contenedor no traen entorno gráfico. El ejecutable lleva dentro Qt y todo lo demás,
# salvo dos bibliotecas que PyInstaller no empaqueta a propósito porque dependen de los controladores
# de cada equipo y cualquier escritorio las tiene: OpenGL (libGL y libEGL) y X11 (libxcb). Antes de
# la prueba se instalan solo esas, con el gestor de paquetes de cada distribución.
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/prueba_linux
cp dist/ZoteroReader build/prueba_linux/ZoteroReader      # una copia, para que una compilación en curso no la toque
origen="$(pwd -W 2>/dev/null || pwd)/build/prueba_linux"
imagenes=("$@")
[ ${#imagenes[@]} -eq 0 ] && imagenes=(ubuntu:20.04 ubuntu:22.04 ubuntu:24.04 debian:12 fedora:41 almalinux:9 opensuse/leap:15.6 archlinux:latest almalinux:8 alpine:3.20)
preparar='
if command -v apt-get >/dev/null; then apt-get update -qq >/dev/null 2>&1; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libgl1 libegl1 libxcb1 >/dev/null 2>&1
elif command -v dnf >/dev/null; then dnf install -y -q mesa-libGL mesa-libEGL libxcb >/dev/null 2>&1
elif command -v zypper >/dev/null; then zypper -q -n install Mesa-libGL1 Mesa-libEGL1 libxcb1 >/dev/null 2>&1
elif command -v pacman >/dev/null; then pacman -Sy --noconfirm --quiet libglvnd libxcb >/dev/null 2>&1
elif command -v apk >/dev/null; then apk add -q mesa-gl libxcb >/dev/null 2>&1
fi
glibc=$( (ldd --version 2>&1 || true) | head -1 | grep -oE "[0-9]+\.[0-9]+$" || echo "sin glibc")
cp /d/ZoteroReader /tmp/zr && chmod +x /tmp/zr
/tmp/zr --autoprueba /tmp/i.txt >/tmp/err.txt 2>&1; codigo=$?
echo "glibc $glibc | codigo=$codigo | $(tail -1 /tmp/i.txt 2>/dev/null || head -c 160 /tmp/err.txt)"
grep FALLA /tmp/i.txt 2>/dev/null | cut -c1-150'
for imagen in "${imagenes[@]}"; do
  salida=$(MSYS_NO_PATHCONV=1 docker run --rm -v "$origen:/d:ro" "$imagen" sh -c "$preparar" 2>&1 | grep -vE "^(Unable to find|[0-9a-f]+: |Digest:|Status:|latest: |[0-9.]+: Pulling)" | tr '\n' ' ')
  echo "$imagen -> $salida"
done
