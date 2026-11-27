#!/usr/bin/env python3
"""Empaqueta ZoteroReader como un solo ejecutable con PyInstaller (NFR-012, CR-006).

    python herramientas/empaquetar.py            # deja dist/ZoteroReader.exe (Windows) o dist/ZoteroReader (Linux)

PyInstaller no compila de un sistema para otro: el ejecutable de Windows se genera en Windows y el
de Linux en Linux (ver `herramientas/empaquetar_linux.sh`, que lo hace dentro de un contenedor con
una versión antigua de la biblioteca del sistema, para que el resultado sirva en más distribuciones).
Al terminar, valida el resultado con `ZoteroReader --autoprueba`.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
NOMBRE = "ZoteroReader"
# Paquetes con datos o módulos que PyInstaller no descubre por sí solo.
CON_DATOS = ["rapidocr_onnxruntime", "pymupdf", "certifi", "edge_tts"]
SUBMODULOS = ["anthropic", "pyttsx3", "keyring"]
OCULTOS = {"win32": ["pyttsx3.drivers.sapi5", "win32crypt", "win32timezone", "comtypes.stream"],
           "linux": ["pyttsx3.drivers.espeak", "keyring.backends.SecretService", "keyring.backends.kwallet",
                     "secretstorage", "jeepney"]}
# Lo que la aplicación no usa y abulta el ejecutable.
EXCLUIDOS = ["tkinter", "matplotlib", "pytest", "IPython", "notebook", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
             "PySide6.QtQml", "PySide6.QtQuick", "PySide6.Qt3DCore", "PySide6.QtCharts", "PySide6.QtDataVisualization",
             "PySide6.QtPdf", "PySide6.QtSql", "PySide6.QtTest", "PySide6.QtDesigner"]


def main() -> int:
    plataforma = "win32" if sys.platform == "win32" else "linux"
    icono = RAIZ / "herramientas" / "zoteroreader.ico"
    orden = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed", "--name", NOMBRE,
             "--distpath", str(RAIZ / "dist"), "--workpath", str(RAIZ / "build"), "--specpath", str(RAIZ / "build")]
    if plataforma == "win32" and icono.exists():
        orden += ["--icon", str(icono)]
    for paquete in CON_DATOS:
        orden += ["--collect-data", paquete]
    for paquete in SUBMODULOS:
        orden += ["--collect-submodules", paquete]
    for modulo in OCULTOS[plataforma]:
        orden += ["--hidden-import", modulo]
    for modulo in EXCLUIDOS:
        orden += ["--exclude-module", modulo]
    orden.append(str(RAIZ / "lanzador.py"))
    subprocess.run(orden, check=True, cwd=RAIZ)

    ejecutable = RAIZ / "dist" / (NOMBRE + (".exe" if plataforma == "win32" else ""))
    print(f"\nejecutable: {ejecutable} ({ejecutable.stat().st_size / 1e6:.0f} MB)")
    with tempfile.TemporaryDirectory() as temporal:
        informe = Path(temporal) / "autoprueba.txt"
        resultado = subprocess.run([str(ejecutable), "--autoprueba", str(informe)], timeout=600)
        print(informe.read_text(encoding="utf-8") if informe.exists() else "la autoprueba no dejó informe")
        return resultado.returncode


if __name__ == "__main__":
    sys.exit(main())
