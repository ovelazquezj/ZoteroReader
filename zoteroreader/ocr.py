"""OCR local de una página escaneada, con RapidOCR (ADR-0005, PA-023).

Corre en el equipo, sin red y sin coste: los modelos de reconocimiento vienen dentro del paquete
instalado. Es la segunda lectura de las cifras de una página escaneada; no decide si una cifra es
buena, solo permite levantar dudas (SUP-014: recupera alrededor del 95 % en páginas limpias).
"""

from __future__ import annotations

import threading

from zoteroreader.config import CONFIG
from zoteroreader.pdfdoc import DocumentoPdf


# FR-04-008, NFR-011
class LectorOcr:
    """Carga el motor la primera vez que se usa (tarda unos segundos) y lo reutiliza."""

    def __init__(self) -> None:
        self._motor = None
        self._candado = threading.Lock()

    def leer(self, png: bytes) -> str:
        """El texto de una imagen PNG, línea a línea, de arriba abajo. Cadena vacía si no lee nada."""
        with self._candado:
            if self._motor is None:
                from rapidocr_onnxruntime import RapidOCR   # carga perezosa: es pesado
                self._motor = RapidOCR()
            resultado, _tiempos = self._motor(png)
        if not resultado:
            return ""
        lineas = sorted(resultado, key=lambda r: (round(min(p[1] for p in r[0]) / 12), min(p[0] for p in r[0])))
        return "\n".join(str(r[1]) for r in lineas)

    # FR-04-008/CA2: solo se llama para las páginas escaneadas.
    def leer_pagina(self, documento: DocumentoPdf, numero: int) -> str:
        return self.leer(documento.pagina_como_imagen(numero, CONFIG["ocr_ppp"]))
