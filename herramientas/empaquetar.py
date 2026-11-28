#!/usr/bin/env python3
"""Empaqueta ZoteroReader como un solo ejecutable con PyInstaller (NFR-012, CR-006).

    python herramientas/empaquetar.py            # deja dist/ZoteroReader.exe (Windows) o dist/ZoteroReader (Linux)

PyInstaller no compila de un sistema para otro: el ejecutable de Windows se genera en Windows y el
de Linux en Linux (ver `herramientas/empaquetar_linux.sh`, que lo hace dentro de un contenedor con
una versión antigua de la biblioteca del sistema, para que el resultado sirva en más distribuciones).
Al terminar, valida el resultado con `ZoteroReader --autoprueba`.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
NOMBRE = "ZoteroReader"
# Paquetes con datos o módulos que PyInstaller no descubre por sí solo.
CON_DATOS = ["pymupdf", "certifi", "edge_tts"]
# El OCR carga sus módulos por nombre al arrancar: hay que llevarlo entero (módulos, modelos y configuración).
ENTEROS = ["rapidocr_onnxruntime"]
SUBMODULOS = ["anthropic", "pyttsx3", "keyring"]
OCULTOS = {"win32": ["pyttsx3.drivers.sapi5", "win32crypt", "win32timezone", "comtypes.stream"],
           "linux": ["pyttsx3.drivers.espeak", "keyring.backends.SecretService", "keyring.backends.kwallet",
                     "secretstorage", "jeepney"]}
BIBLIOTECAS_DE_LINUX = ["libnsl.so.2", "libtirpc.so.3"]
DIRECTORIOS_DE_BIBLIOTECAS = [Path("/usr/lib/x86_64-linux-gnu"), Path("/lib/x86_64-linux-gnu"), Path("/usr/lib64"), Path("/lib64")]
# Lo que la aplicación no usa y abulta el ejecutable.
EXCLUIDOS = ["tkinter", "matplotlib", "pytest", "IPython", "notebook", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
             "PySide6.QtQml", "PySide6.QtQuick", "PySide6.Qt3DCore", "PySide6.QtCharts", "PySide6.QtDataVisualization",
             "PySide6.QtPdf", "PySide6.QtSql", "PySide6.QtTest", "PySide6.QtDesigner"]


# En Windows, PyInstaller busca las bibliotecas de las que depende cada módulo en toda la ruta del
# sistema. Si en ella hay otra distribución de Python u otras herramientas, se lleva sus versiones
# (más antiguas) del runtime de C++ o de OpenSSL, y el ejecutable falla al cargar Qt. Se compila con
# una ruta que solo contiene Windows y el entorno del proyecto.
def entorno_limpio(plataforma: str) -> dict:
    entorno = dict(os.environ)
    if plataforma == "win32":
        raiz_windows = os.environ.get("SystemRoot", r"C:\Windows")
        entorno["PATH"] = os.pathsep.join([str(Path(sys.executable).parent), str(Path(sys.base_prefix)),
                                           os.path.join(raiz_windows, "System32"), raiz_windows,
                                           os.path.join(raiz_windows, "System32", "Wbem")])
    return entorno


def main() -> int:
    plataforma = "win32" if sys.platform == "win32" else "linux"
    icono = RAIZ / "herramientas" / "zoteroreader.ico"
    orden = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed", "--name", NOMBRE,
             "--distpath", str(RAIZ / "dist"), "--workpath", str(RAIZ / "build"), "--specpath", str(RAIZ / "build")]
    if plataforma == "win32" and icono.exists():
        orden += ["--icon", str(icono)]
    for paquete in CON_DATOS:
        orden += ["--collect-data", paquete]
    for paquete in ENTEROS:
        orden += ["--collect-all", paquete]
    for paquete in SUBMODULOS:
        orden += ["--collect-submodules", paquete]
    for modulo in OCULTOS[plataforma]:
        orden += ["--hidden-import", modulo]
    for modulo in EXCLUIDOS:
        orden += ["--exclude-module", modulo]
    if plataforma == "linux":
        # Bibliotecas del sistema que el ejecutable necesita y que no todas las distribuciones traen
        # de fábrica (medido: a Arch le falta libnsl). Se llevan dentro.
        for nombre in BIBLIOTECAS_DE_LINUX:
            encontrada = next((d / nombre for d in DIRECTORIOS_DE_BIBLIOTECAS if (d / nombre).exists()), None)
            if encontrada:
                orden += ["--add-binary", f"{encontrada}:."]
            else:
                print(f"aviso: no se encontró {nombre}; no se incluye")
    orden.append(str(RAIZ / "lanzador.py"))
    subprocess.run(orden, check=True, cwd=RAIZ, env=entorno_limpio(plataforma))

    ejecutable = RAIZ / "dist" / (NOMBRE + (".exe" if plataforma == "win32" else ""))
    print(f"\nejecutable: {ejecutable} ({ejecutable.stat().st_size / 1e6:.0f} MB)")
    with tempfile.TemporaryDirectory() as temporal:
        informe = Path(temporal) / "autoprueba.txt"
        resultado = subprocess.run([str(ejecutable), "--autoprueba", str(informe)], timeout=600)
        print(informe.read_text(encoding="utf-8") if informe.exists() else "la autoprueba no dejó informe")
        return resultado.returncode


if __name__ == "__main__":
    sys.exit(main())
