"""Verificación de cifras por código, sin modelo (FR-04-005, ADR-0005, DD-009).

Una cifra es un número escrito con dígitos, con su signo y sus decimales. Se comprueba que cada
cifra del original aparece en la traducción, tantas veces como en el original. Del original no se
cuentan (PA-020): encabezados y pies repetidos, números de página, citas `[n]`, índices en letra
pequeña (llamadas a notas, subíndices) ni las líneas que son una ecuación. En la traducción se
busca en todo el texto, ecuaciones incluidas.

`1,234`, `1234` y `1 234` son la misma cifra. `0.5` y `0.50` no: la precisión cuenta.
"""

from __future__ import annotations

import re
from collections import Counter

from zoteroreader.pdfdoc import ESCANEADA, DocumentoPdf, Linea

# Un número: miles con coma ("1,234"), o dígitos, con decimales opcionales tras punto o coma.
# No empieza pegado a una letra, a otro dígito ni a un punto o coma ("x1", "v1.2.3" → solo "1.2").
RE_NUMERO = re.compile(r"(?<![A-Za-z0-9_.,])(\d{1,3}(?:,\d{3})+(?!\d)|\d+)((?:[.,]\d+)?)")
RE_SIGNO = re.compile(r"(?:^|(?<=[\s(=\[{<>≤≥]))[-−]$")
RE_CITA = re.compile(r"\[\s*\d+(?:\s*[,;–—-]\s*\d+)*\s*\]")
# Datos de publicación en el margen de una página (DOI, ISBN, "pp. 269–284"): no son cifras del texto.
RE_DATOS_EDITORIALES = re.compile(r"doi\.org|doi|https?://|©|ISBN|ISSN|\(Eds?\.\)|pp\.\s*\d|LNCS", re.I)
RE_SOLO_NUMERO = re.compile(r"^[\s\-–—.|]*\d+[\s\-–—.|]*$")
RE_NUMERO_DE_ECUACION = re.compile(r"\(\d{1,3}[a-z]?\)\s*$")
RE_PALABRA_LARGA = re.compile(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]{4,}")
OPERADORES = set("=≤≥<>∑∏∫±×÷∈∉∀∃→←↔≈≠∝√∞∂∇⊂⊆∪∩·")
SEPARADORES_DE_MILES = "[   ,.]?"
ZONA_DE_MARGEN = 0.08           # fracción de la página, arriba y abajo
TAMANO_DE_FIGURA = 0.65         # una línea con letra menor que esta fracción del cuerpo es texto de una figura
RE_SELLO = re.compile(r"^arXiv:\d")   # el sello lateral de arXiv
TAMANO_DE_INDICE = 0.78         # un tramo con menos de esta fracción del tamaño de su línea es un índice


# FR-04-005/CA3
def _normalizar(entero: str, decimales: str, signo: bool) -> str:
    entero = entero.replace(",", "")
    if decimales:
        decimales = "." + decimales[1:]
    return ("-" if signo else "") + entero + decimales


# FR-04-004/CA1, FR-04-005
def extraer(texto: str) -> Counter:
    """Las cifras de un texto, normalizadas, con el número de veces que aparece cada una."""
    cifras: Counter = Counter()
    for m in RE_NUMERO.finditer(texto):
        entero, decimales = m.group(1), m.group(2)
        if "," in entero and decimales.startswith(","):
            decimales = ""                      # "1,234,5": no es un decimal
        signo = bool(RE_SIGNO.search(texto[max(0, m.start() - 2):m.start()]))
        cifras[_normalizar(entero, decimales, signo)] += 1
    return cifras


def _veces_con_separadores(cifra: str, texto: str) -> int:
    """Cuántas veces aparece una cifra de 4 o más dígitos enteros escrita con separadores de miles."""
    signo = cifra.startswith("-")
    entero, _, decimales = cifra.lstrip("-").partition(".")
    if len(entero) < 4:
        return 0
    grupos = []
    while entero:
        grupos.insert(0, entero[-3:])
        entero = entero[:-3]
    patron = r"(?<![\d.,])" + SEPARADORES_DE_MILES.join(grupos)
    patron += (r"[.,]" + decimales if decimales else "") + r"(?![\d])"
    if not decimales:
        patron += r"(?![.,]\d)"
    del signo
    return len(re.findall(patron, texto))


# FR-04-005/CA1 a CA4, NFR-001
def faltantes(original: Counter, traduccion: str) -> list[str]:
    """Las cifras del original que no están en la traducción, o que están menos veces."""
    presentes = extraer(traduccion)
    faltan = []
    for cifra, veces in original.items():
        if presentes[cifra] >= veces:
            continue
        if max(presentes[cifra], _veces_con_separadores(cifra, traduccion)) >= veces:
            continue
        faltan.append(cifra)
    return faltan


def _sin_indices(linea: Linea) -> str:
    mayor = max(t for _, t in linea.tramos)
    return "".join(texto for texto, tamano in linea.tramos if tamano >= mayor * TAMANO_DE_INDICE)


# DD-009
def es_ecuacion(texto: str) -> bool:
    """Una línea casi sin palabras que lleva operadores matemáticos o termina en un número de ecuación."""
    if len(RE_PALABRA_LARGA.findall(texto)) >= 3:
        return False
    return any(c in OPERADORES for c in texto) or bool(RE_NUMERO_DE_ECUACION.search(texto))


def _clave_de_margen(texto: str) -> str:
    return re.sub(r"\d+", "#", " ".join(texto.split())).casefold()


def _mismo_titulo(linea: str, titulo: str) -> bool:
    a, b = " ".join(linea.split()).casefold(), " ".join(titulo.split()).casefold()
    if not a or not b:
        return False
    return a == b or (a.startswith(b) and len(a) - len(b) <= 3) or (b in a and len(a) <= len(b) + 8)


# FR-04-005/CA6 y CA7, DD-009
class LectorCifras:
    """Las cifras verificables del original, página a página, con las exclusiones de DD-009."""

    def __init__(self, documento: DocumentoPdf):
        self._doc = documento
        self._lineas: dict[int, list[Linea]] = {}
        repetidas: Counter = Counter()
        tamanos: Counter = Counter()
        for p in documento.paginas:
            if p.tipo == ESCANEADA:
                continue
            self._lineas[p.numero] = documento.lineas(p.numero)
            for clave in {_clave_de_margen(l.texto) for l in self._lineas[p.numero] if self._en_margen(l)}:
                repetidas[clave] += 1
            for linea in self._lineas[p.numero]:
                for texto, tamano in linea.tramos:
                    tamanos[tamano] += len(texto)
        self._cuerpo = tamanos.most_common(1)[0][0] if tamanos else 0.0
        self._repetidas = {clave for clave, veces in repetidas.items() if veces >= 2}

    @staticmethod
    def _en_margen(linea: Linea) -> bool:
        return linea.abajo <= ZONA_DE_MARGEN or linea.arriba >= 1 - ZONA_DE_MARGEN

    def _excluida(self, linea: Linea) -> bool:
        if self._en_margen(linea) and (RE_SOLO_NUMERO.match(linea.texto) or RE_DATOS_EDITORIALES.search(linea.texto)
                                       or _clave_de_margen(linea.texto) in self._repetidas):
            return True
        # Texto de dentro de una figura (ejes, rótulos): letra mucho menor que la del cuerpo.
        # Medido con el piloto el 2026-11-26: de ahí salían todas las falsas alarmas restantes.
        if max(t for _, t in linea.tramos) < self._cuerpo * TAMANO_DE_FIGURA:
            return True
        if RE_SELLO.match(linea.texto):
            return True
        return es_ecuacion(linea.texto)

    def lineas_verificables(self, pagina: int, desde_titulo: str | None = None, hasta_titulo: str | None = None) -> list[str]:
        """El texto verificable de una página, opcionalmente solo entre dos encabezados."""
        lineas = self._lineas.get(pagina, [])
        inicio, fin = 0, len(lineas)
        if desde_titulo:
            inicio = next((i for i, l in enumerate(lineas) if _mismo_titulo(l.texto, desde_titulo)), 0)
        if hasta_titulo:
            fin = next((i for i, l in enumerate(lineas) if i >= (inicio + 1 if desde_titulo else 0) and _mismo_titulo(l.texto, hasta_titulo)), fin)
        return [RE_CITA.sub(" ", _sin_indices(l)) for l in lineas[inicio:fin] if not self._excluida(l)]

    def de_pagina(self, pagina: int) -> Counter:
        return extraer("\n".join(self.lineas_verificables(pagina)))

    def de_tramo(self, pagina_ini: int, pagina_fin: int, *, desde_titulo: str | None = None,
                 hasta_titulo: str | None = None) -> Counter:
        """Las cifras entre un encabezado de `pagina_ini` y otro de `pagina_fin`. Sin títulos, páginas enteras."""
        texto = []
        for n in range(pagina_ini, pagina_fin + 1):
            texto += self.lineas_verificables(n, desde_titulo if n == pagina_ini else None,
                                              hasta_titulo if n == pagina_fin else None)
        return extraer("\n".join(texto))


# FR-04-001/CA4, BR-003
def cifras_sin_respaldo(texto: str, marca: str = "Descripción para voz:") -> list[str]:
    """Cifras que la descripción resumida de una tabla menciona y que no están en esa tabla.

    La tabla de una descripción es el bloque de líneas Markdown con `|` que la precede.
    """
    sin_respaldo: list[str] = []
    tabla: list[str] = []
    for linea in texto.splitlines():
        if linea.lstrip().startswith("|"):
            tabla.append(linea)
        elif linea.strip().startswith(marca):
            if tabla:
                en_tabla = extraer("\n".join(tabla))
                titulo = extraer(linea.split(".")[0]) if re.match(rf"{re.escape(marca)}\s*(Tabla|Table)\s", linea.strip()) else Counter()
                sin_respaldo += [c for c in extraer(linea) if c not in en_tabla and c not in titulo and c not in sin_respaldo]
            tabla = []
        elif linea.strip() and not linea.strip().startswith(("**", "*", "Tabla", "Table")):
            tabla = [] if not linea.lstrip().startswith("|") and tabla and not linea.strip().startswith(marca) else tabla
    return sin_respaldo
