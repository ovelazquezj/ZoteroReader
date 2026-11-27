"""Autoprueba del programa instalado: `ZoteroReader --autoprueba [archivo]`.

Comprueba, sin abrir ventanas, sin usar la red y sin tocar los datos del usuario, que el ejecutable
trae todo lo que necesita: lectura de PDF, división en secciones, verificación de cifras, OCR local,
almacén, pantalla y las librerías del modelo y de la voz. Sirve para validar un ejecutable recién
empaquetado en Windows o en Linux (NFR-012).
"""

from __future__ import annotations

import os
import platform
import sys
import tempfile
import traceback
from pathlib import Path


# NFR-012
def ejecutar(destino: str | None = None) -> int:
    """Corre las comprobaciones y devuelve 0 si todas pasan. Escribe el informe en `destino` o en pantalla."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    lineas: list[str] = []
    fallos = 0

    def comprobar(nombre: str, funcion) -> None:
        nonlocal fallos
        try:
            detalle = funcion()
            lineas.append(f"[ok]    {nombre}" + (f": {detalle}" if detalle else ""))
        except Exception as error:
            fallos += 1
            lineas.append(f"[FALLA] {nombre}: {type(error).__name__}: {error}")
            lineas.append("        " + traceback.format_exc().strip().splitlines()[-2].strip())

    with tempfile.TemporaryDirectory() as temporal:
        carpeta = Path(temporal)

        def version():
            from zoteroreader import __version__
            from zoteroreader.config import DIR_DATOS
            empaquetado = "ejecutable" if getattr(sys, "frozen", False) else "código fuente"
            return f"{__version__} · {empaquetado} · {platform.system()} {platform.machine()} · datos en {DIR_DATOS}"

        def pdf_y_secciones():
            import pymupdf
            from zoteroreader.pdfdoc import DocumentoPdf
            doc = pymupdf.open()
            relleno = "Texto corrido del documento de prueba, con caracteres suficientes para contar como página con texto. " * 4
            for titulo in ("1 Introduction", "2 Method", "References"):
                pagina = doc.new_page()
                pagina.insert_text((72, 80), titulo, fontsize=14, fontname="hebo")
                pagina.insert_textbox(pymupdf.Rect(72, 100, 520, 400), relleno + " The gain is 94.3.", fontsize=10)
            doc.save(carpeta / "prueba.pdf")
            with DocumentoPdf(carpeta / "prueba.pdf") as d:
                division = d.dividir()
                assert [s.titulo for s in division.secciones] == ["1 Introduction", "2 Method"], division
                assert len(d.pagina_como_pdf(1)) > 100 and d.pagina_como_imagen(1, 50)[:4] == b"\x89PNG"
            return f"PyMuPDF {pymupdf.__doc__.split(':')[0]}, {len(division.secciones)} secciones"

        def cifras():
            from zoteroreader import cifras as c
            assert c.faltantes(c.extraer("accuracy of 94.3 and 1,234 users"), "exactitud de 93.4 y 1234 usuarios") == ["94.3"]

        def almacen():
            from zoteroreader.almacen import Almacen
            with Almacen(carpeta / "prueba.db") as a:
                a.guardar_resumen("h" * 64, texto="Resumen de prueba", modelo="modelo")
            with Almacen(carpeta / "prueba.db") as a:
                assert a.resumen("h" * 64)["texto"] == "Resumen de prueba"

        def voz_texto():
            from zoteroreader import voz_texto as v
            assert v.texto_para_voz("**3.07 ms** [12]") == "3.07 milisegundos"

        def ocr():
            import pymupdf
            from zoteroreader.ocr import LectorOcr
            doc = pymupdf.open()
            doc.new_page().insert_text((60, 120), "The accuracy reached 94.3 percent", fontsize=22)
            texto = LectorOcr().leer(doc[0].get_pixmap(dpi=150).tobytes("png"))
            assert "94.3" in texto, texto
            return "RapidOCR leyó 94.3 de una página generada"

        def librerias():
            import anthropic
            import edge_tts
            import httpx2
            import pyttsx3
            del edge_tts, pyttsx3
            return f"anthropic {anthropic.__version__}, httpx2 {httpx2.__version__}, edge-tts y pyttsx3"

        def secretos():
            from zoteroreader import config
            if config.win32crypt is not None:
                assert config._descifrar(config._cifrar("secreto-de-prueba", "autoprueba"), "autoprueba") == "secreto-de-prueba"
                return "DPAPI de Windows"
            import keyring
            return f"llavero del sistema ({type(keyring.get_keyring()).__name__}); sin llavero, variable ANTHROPIC_API_KEY"

        def pantalla():
            from PySide6.QtWidgets import QApplication
            from zoteroreader.almacen import Almacen
            from zoteroreader.config import Preferencias
            from zoteroreader.ui.sesion import Sesion
            from zoteroreader.ui.ventana import Ventana
            from zoteroreader.zotero_local import ZoteroLocal
            aplicacion = QApplication.instance() or QApplication([])
            with Almacen(carpeta / "pantalla.db") as a:
                ventana = Ventana(Sesion(Preferencias.cargar(carpeta / "config.json"), a, ZoteroLocal()))
                botones = sum(1 for nombre in vars(ventana) if nombre.startswith("boton_"))
                ventana.close()
            aplicacion.processEvents()
            return f"ventana creada con {botones} botones (Qt sin pantalla)"

        for nombre, funcion in (("Versión y plataforma", version), ("PDF y secciones", pdf_y_secciones),
                                ("Verificación de cifras", cifras), ("Almacén SQLite", almacen),
                                ("Texto para voz", voz_texto), ("OCR local", ocr), ("Librerías del modelo y de la voz", librerias),
                                ("Guardado de secretos", secretos), ("Pantalla", pantalla)):
            comprobar(nombre, funcion)

    lineas.append(f"RESULTADO: {'todo en orden' if not fallos else str(fallos) + ' comprobaciones fallaron'}")
    informe = "\n".join(lineas) + "\n"
    if destino:
        Path(destino).write_text(informe, encoding="utf-8")
    else:
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stdout.write(informe)
        except Exception:               # un ejecutable de ventana puede no tener salida estándar
            pass
    return 1 if fallos else 0
