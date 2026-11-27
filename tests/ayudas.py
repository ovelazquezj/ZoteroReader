"""Ayudas comunes de las pruebas: PDF de ejemplo y un modelo simulado que "traduce" en eco.

El eco devuelve el texto de la página que recibe, con los encabezados conocidos convertidos a
`## Título traducido`. Así conserva todas las cifras y casi todas las palabras, como haría una
traducción fiel, y permite provocar fallos poniendo una palabra clave en la página.
"""
import base64
from pathlib import Path

import pymupdf

from tests.modelo_simulado import ModeloSimulado, Respuesta, error_de_red

PARRAFO = ("This paragraph is ordinary body text of the article and it carries enough characters to count "
           "as a page with a real text layer, so the page is not treated as a scan by the reader. ") * 4
TITULOS = {"Abstract": "Resumen", "1 Introduction": "1 Introducción", "2 Method": "2 Método", "3 Results": "3 Resultados",
           "4 Conclusion": "4 Conclusión", "5 Discussion": "5 Discusión", "6 Outlook": "6 Perspectivas"}


def pdf_por_secciones(ruta: Path, titulos, *, extra=None, referencias=True) -> Path:
    """Un PDF con una sección por página. `extra`: {número de página: texto añadido al párrafo}."""
    doc = pymupdf.open()
    extra = extra or {}
    for i, titulo in enumerate(titulos, start=1):
        pagina = doc.new_page()
        pagina.insert_text((72, 80), titulo, fontsize=14, fontname="hebo")
        pagina.insert_textbox(pymupdf.Rect(72, 100, 520, 500), PARRAFO + f" Section value {i}0.{i}5 holds. " + extra.get(i, ""),
                              fontsize=10)
    if referencias:
        pagina = doc.new_page()
        pagina.insert_text((72, 80), "References", fontsize=14, fontname="hebo")
        pagina.insert_textbox(pymupdf.Rect(72, 100, 520, 300), "[1] A. Author, Some paper, vol. 77, 1999. " * 5, fontsize=10)
    doc.save(ruta)
    doc.close()
    return ruta


def pdf_plano(ruta: Path, paginas: int, *, extra=None) -> Path:
    doc = pymupdf.open()
    extra = extra or {}
    for n in range(1, paginas + 1):
        doc.new_page().insert_textbox(pymupdf.Rect(72, 80, 520, 500), f"Page marker {n}00. " + PARRAFO + extra.get(n, ""), fontsize=10)
    doc.save(ruta)
    doc.close()
    return ruta


def texto_de_la_peticion(argumentos: dict) -> str:
    """El texto de la página PDF que va en una petición (vacío si es una imagen)."""
    for bloque in argumentos["messages"][0]["content"]:
        if bloque["type"] == "document":
            with pymupdf.open(stream=base64.b64decode(bloque["source"]["data"]), filetype="pdf") as doc:
                return "\n".join(pagina.get_text() for pagina in doc)
    return ""


def eco(argumentos: dict) -> Respuesta:
    original = texto_de_la_peticion(argumentos)
    if "FALLA-RED" in original:
        return Respuesta(error=error_de_red())
    if "RECHAZA" in original:
        return Respuesta("", "refusal", salida=30)
    if "CORTA-SIEMPRE" in original:
        return Respuesta("mitad de la página ", "max_tokens")
    lineas = []
    for linea in original.splitlines():
        if linea.strip() == "References":
            break
        lineas.append(f"\n## {TITULOS[linea.strip()]}\n" if linea.strip() in TITULOS else linea)
    texto = " ".join(lineas).replace("ALTERA 94.3", "ALTERA 93.4")
    return Respuesta(texto)


def modelo_eco() -> ModeloSimulado:
    return ModeloSimulado(eco)
