"""El resumen del documento activo (FR-02-001, BR-006).

Cinco apartados, en orden: Problema, Método, Resultados, Limitaciones, Por qué importa. Si el
documento no cabe en una petición, se resumen sus tramos y luego se resume el conjunto
(FR-06-002/CA3). La extensión nunca provoca otra petición (PA-024).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from zoteroreader import modelo as mod
from zoteroreader import textos
from zoteroreader.config import CONFIG
from zoteroreader.modelo import Modelo, ParteDocumento, ParteTexto
from zoteroreader.pdfdoc import DocumentoPdf

APARTADOS = ("Problema", "Método", "Resultados", "Limitaciones", "Por qué importa")   # BR-006

_FORMATO = ("Escribe exactamente cinco apartados, en este orden y con estos títulos, cada título en su propia línea "
            "precedido de `## `: " + ", ".join(APARTADOS) + ". "
            "Debajo de cada título, uno o dos párrafos en prosa, sin viñetas ni tablas. "
            f"Entre {CONFIG['resumen_palabras'][0]} y {CONFIG['resumen_palabras'][1]} palabras en total. "
            "En Resultados cita las cifras principales exactamente como aparecen en el documento, con dígitos, con el "
            "mismo valor y los mismos decimales; no redondees ni conviertas unidades. "
            "No inventes nada que el documento no diga: si un apartado no tiene respaldo en el documento, dilo. "
            "No añadas saludo, introducción ni cierre: solo los cinco apartados.")

# FR-02-001
INSTRUCCION = ("Resume en español el documento adjunto para un investigador que lo va a escuchar, no a leer. "
               "El documento puede estar en cualquier idioma. Usa el documento completo. " + _FORMATO)

# FR-06-002/CA3
INSTRUCCION_PARCIAL = ("El documento adjunto es un tramo de un documento más largo. Escribe en español unas notas de "
                       "resumen de este tramo, en prosa y en menos de 400 palabras: qué problema trata, qué método usa, "
                       "qué resultados da (con sus cifras exactamente como aparecen), qué limitaciones reconoce y por "
                       "qué importa. No inventes nada que el tramo no diga.")
INSTRUCCION_FINAL = ("A continuación tienes, en orden, las notas de resumen de los tramos consecutivos de un mismo "
                     "documento. Escribe en español el resumen del documento completo para un investigador que lo va a "
                     "escuchar. " + _FORMATO)

RE_TITULO = re.compile(r"^\s{0,3}#{1,6}\s*(.+?)\s*#*\s*$")


@dataclass(frozen=True)
class Resumen:
    estado: str                         # mod.OK, mod.RECHAZADA, mod.CORTADA o mod.FALLIDA
    texto: str                          # solo es un resumen válido si estado == mod.OK
    palabras: int
    modelo: str
    tokens_entrada: int
    tokens_salida: int
    usd: float | None
    peticiones: int
    apartados_faltantes: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return self.estado == mod.OK

    # BR-005
    @property
    def marca(self) -> str:
        return textos.f03(self.modelo)

    # FR-02-001/CA4, BR-006: hasta 450 palabras no hay aviso; por encima se muestra el número.
    @property
    def aviso_extension(self) -> str:
        return f"{self.palabras} palabras" if self.palabras > CONFIG["resumen_tolerancia"] else ""


# BR-006
def apartados(texto: str) -> dict[str, str]:
    """Los apartados del resumen, por título, en el orden en que aparecen."""
    encontrados: dict[str, list[str]] = {}
    actual = None
    for linea in texto.splitlines():
        m = RE_TITULO.match(linea)
        if m:
            actual = m.group(1).strip(" :*")
            encontrados[actual] = []
        elif actual is not None:
            encontrados[actual].append(linea)
    return {titulo: "\n".join(lineas).strip() for titulo, lineas in encontrados.items()}


# BR-006: cuentan las palabras del contenido, no las de los títulos.
def contar_palabras(texto: str) -> int:
    partes = apartados(texto)
    return len((" ".join(partes.values()) if partes else texto).split())


def _suma(resultados: list[mod.Resultado]) -> tuple[int, int, float | None]:
    entrada = sum(r.tokens_entrada for r in resultados)
    salida = sum(r.tokens_salida for r in resultados)
    usd = None if any(r.usd is None for r in resultados) else sum(r.usd for r in resultados)
    return entrada, salida, usd


# FR-02-001, FR-06-002/CA3, BR-004 (quien llama ya tiene la estimación confirmada)
def resumir(modelo: Modelo, documento: DocumentoPdf) -> Resumen:
    """Pide el resumen del documento completo. Nunca repite una petición por la extensión."""
    lotes = mod.lotes_de_paginas([p.numero for p in documento.paginas])
    hechos: list[mod.Resultado] = []

    def terminar(estado: str, texto: str) -> Resumen:
        entrada, salida, usd = _suma(hechos)
        faltan = tuple(a for a in APARTADOS if a not in apartados(texto)) if estado == mod.OK else ()
        return Resumen(estado, texto.strip(), contar_palabras(texto), modelo.modelo, entrada, salida, usd,
                       len(hechos), faltan)

    if len(lotes) == 1:
        r = modelo.pedir(INSTRUCCION, [ParteDocumento(documento.paginas_como_pdf(lotes[0]), len(lotes[0]))])
        hechos.append(r)
        return terminar(r.estado, r.texto)

    notas = []
    for lote in lotes:
        r = modelo.pedir(INSTRUCCION_PARCIAL, [ParteDocumento(documento.paginas_como_pdf(lote), len(lote))])
        hechos.append(r)
        if not r.ok:
            return terminar(r.estado, "")
        notas.append(f"Tramo {len(notas) + 1} (páginas {lote[0]} a {lote[-1]}):\n{r.texto.strip()}")
    r = modelo.pedir(INSTRUCCION_FINAL, [ParteTexto("\n\n".join(notas))])
    hechos.append(r)
    return terminar(r.estado, r.texto)
