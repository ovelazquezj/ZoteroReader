"""Del texto guardado al texto que se pronuncia (FR-05-004, DD-011).

Quita lo que no se debe decir (citas `[n]`, URL, notas al pie, marcas de formato, la tabla valor por
valor, la notación de una ecuación), deja las descripciones para voz en su sitio y dice completas
las unidades y las notaciones abreviadas. Nunca cambia el valor de una cifra.

Se apoya en las marcas fijas de la traducción (DD-006). Todo es código: no usa el modelo.
"""

from __future__ import annotations

import re

from zoteroreader import almacen as alm
from zoteroreader import cifras
from zoteroreader.resumen import apartados
from zoteroreader.traduccion import MARCA_ECUACION, MARCA_FIGURA, MARCA_NOTA, MARCA_TABLA, VistaSeccion

AVISO_SECCION_MARCADA = "Atención: esta sección tiene cifras por revisar."      # FR-04-006/CA2

# DD-011: (singular, plural). Solo se aplican pegadas a una cifra.
UNIDADES = {
    "ms": ("milisegundo", "milisegundos"), "µs": ("microsegundo", "microsegundos"), "μs": ("microsegundo", "microsegundos"),
    "ns": ("nanosegundo", "nanosegundos"), "s": ("segundo", "segundos"), "min": ("minuto", "minutos"), "h": ("hora", "horas"),
    "Hz": ("hercio", "hercios"), "kHz": ("kilohercio", "kilohercios"), "MHz": ("megahercio", "megahercios"),
    "GHz": ("gigahercio", "gigahercios"), "kB": ("kilobyte", "kilobytes"), "KB": ("kilobyte", "kilobytes"),
    "MB": ("megabyte", "megabytes"), "GB": ("gigabyte", "gigabytes"), "TB": ("terabyte", "terabytes"),
    "kbps": ("kilobit por segundo", "kilobits por segundo"), "Mbps": ("megabit por segundo", "megabits por segundo"),
    "Gbps": ("gigabit por segundo", "gigabits por segundo"), "fps": ("cuadro por segundo", "cuadros por segundo"),
    "km": ("kilómetro", "kilómetros"), "m": ("metro", "metros"), "cm": ("centímetro", "centímetros"),
    "mm": ("milímetro", "milímetros"), "nm": ("nanómetro", "nanómetros"), "kg": ("kilogramo", "kilogramos"),
    "g": ("gramo", "gramos"), "mg": ("miligramo", "miligramos"), "dB": ("decibelio", "decibelios"),
    "dBm": ("decibelio milivatio", "decibelios milivatio"), "W": ("vatio", "vatios"), "mW": ("milivatio", "milivatios"),
    "kW": ("kilovatio", "kilovatios"), "V": ("voltio", "voltios"), "mA": ("miliamperio", "miliamperios"),
    "mAh": ("miliamperio hora", "miliamperios hora"), "J": ("julio", "julios"), "°C": ("grado Celsius", "grados Celsius"),
    "K": ("kelvin", "kelvin"), "%": ("por ciento", "por ciento"),
}
_UNIDADES_ORDENADAS = sorted(UNIDADES, key=len, reverse=True)
RE_UNIDAD = re.compile(r"(?<![\w.,])(?<![A-Za-z]-)(\d+(?:[.,]\d+)?)\s?(" + "|".join(re.escape(u) for u in _UNIDADES_ORDENADAS)
                       + r")(?![\w/°%])")

NUMEROS = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce",
           "trece", "catorce", "quince", "dieciséis", "diecisiete", "dieciocho", "diecinueve", "veinte"]
SUPERINDICES = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
RE_CIENTIFICA = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)[eE]([-+−]?\d+)(?!\w)")
RE_POTENCIA_DE_DIEZ = re.compile(r"(?<![\w.])(?:(\d+(?:\.\d+)?)\s?[×x·*]\s?)?10(?:\^\{?([-+−]?\d+)\}?|([⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+))")

RE_URL = re.compile(r"(?:https?://|www\.)\S+?(?=[\s)\]>,;]|\.(?:\s|$)|$)")
RE_LLAMADA_A_NOTA = re.compile(r"(?<=[^\s\d⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺^])[⁰¹²³⁴⁵⁶⁷⁸⁹]+(?![⁰¹²³⁴⁵⁶⁷⁸⁹])|\[\^\w+\]")
RE_CITAS_SEGUIDAS = re.compile(cifras.RE_CITA.pattern + r"(?:\s*[–—-]\s*" + cifras.RE_CITA.pattern + ")*")
RE_ENLACE_MD = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
RE_TITULO_MD = re.compile(r"^\s{0,3}#{1,6}\s*(.*?)\s*#*\s*$")
RE_VINETA = re.compile(r"^\s*(?:[-*+•]|\d+[.)])\s+")
RE_MATE_EN_LINEA = re.compile(r"\$([^$\n]+)\$|\\\((.+?)\\\)")


def _exponente(texto: str) -> str:
    valor = int(texto.replace("−", "-").translate(SUPERINDICES))
    nombre = NUMEROS[abs(valor)] if abs(valor) < len(NUMEROS) else str(abs(valor))
    return f"menos {nombre}" if valor < 0 else nombre


# FR-04-004/CA3
def _decir_potencia(mantisa: str | None, exponente: str) -> str:
    base = f"diez a la {_exponente(exponente)}"
    return base if not mantisa or mantisa in ("1", "1.0") else f"{mantisa} por {base}"


# FR-04-004/CA2 y CA3, DD-011
def decir_unidades_y_notaciones(texto: str) -> str:
    """Dice completas las unidades y las notaciones abreviadas, sin cambiar ninguna cifra."""
    texto = RE_CIENTIFICA.sub(lambda m: _decir_potencia(m.group(1), m.group(2)), texto)
    texto = RE_POTENCIA_DE_DIEZ.sub(lambda m: _decir_potencia(m.group(1), m.group(2) or m.group(3)), texto)

    def unidad(m: re.Match) -> str:
        singular, plural = UNIDADES[m.group(2)]
        return f"{m.group(1)} {singular if m.group(1) in ('1', '1.0') else plural}"

    return RE_UNIDAD.sub(unidad, texto)


def _sin_formato(linea: str) -> str:
    linea = RE_ENLACE_MD.sub(r"\1", linea)
    linea = RE_URL.sub("", linea)                           # FR-05-004/CA1
    linea = RE_CITAS_SEGUIDAS.sub("", linea)                # FR-05-004/CA1
    linea = RE_LLAMADA_A_NOTA.sub("", linea)                # FR-05-004/CA4
    linea = RE_MATE_EN_LINEA.sub(lambda m: re.sub(r"[\\{}]", " ", m.group(1) or m.group(2)), linea)
    linea = RE_VINETA.sub("", linea)                        # FR-05-004/CA3
    linea = re.sub(r"\*\*|__|`|~~|^\s*>\s?", "", linea)
    linea = re.sub(r"(?<!\w)[*_](?=\S)|(?<=\S)[*_](?!\w)", "", linea)
    linea = re.sub(r"\(\s*\)|\[\s*\]", "", linea)           # paréntesis que quedaron vacíos
    linea = re.sub(r"\s+([,.;:)])", r"\1", linea)
    return re.sub(r"[ \t]{2,}", " ", linea).strip()


def _es_notacion(linea: str) -> bool:
    limpia = linea.strip()
    return limpia.startswith(("$$", "\\[", "\\begin")) or limpia.endswith(("$$", "\\]")) or cifras.es_ecuacion(limpia)


# FR-05-004, FR-05-002/CA2, FR-04-001/CA2, FR-04-002/CA3, FR-04-003/CA1
def texto_para_voz(texto: str) -> str:
    """El texto que se pronuncia de un texto guardado en Markdown."""
    lineas = texto.splitlines()
    salida: list[str] = []
    en_bloque_mate = False
    for i, cruda in enumerate(lineas):
        linea = cruda.strip()
        if linea.startswith("$$") or linea.startswith("\\[") or linea.startswith("```"):
            cerrado = len(linea) > 2 and linea.endswith(("$$", "\\]", "```")) and not en_bloque_mate
            en_bloque_mate = not en_bloque_mate and not cerrado
            continue
        if en_bloque_mate:
            en_bloque_mate = not linea.endswith(("$$", "\\]"))
            continue
        if not linea:
            salida.append("")
            continue
        if linea.startswith(MARCA_NOTA):                    # FR-05-004/CA4: la nota no se lee
            continue
        if linea.startswith("|") or re.fullmatch(r"[\s|:\-]+", linea):
            continue                                        # la tabla se ve; la voz dice su descripción
        if linea.startswith(MARCA_TABLA):
            salida.append(_sin_formato(linea[len(MARCA_TABLA):]))
            continue
        if linea.startswith(MARCA_ECUACION):
            salida.append(_sin_formato(linea[len(MARCA_ECUACION):]))
            continue
        siguiente = next((l.strip() for l in lineas[i + 1:] if l.strip()), "")
        if siguiente.startswith(MARCA_ECUACION) and _es_notacion(linea):
            continue                                        # la notación se ve; la voz dice la versión con palabras
        titulo = RE_TITULO_MD.match(cruda)
        if titulo:
            limpio = _sin_formato(titulo.group(1))
            salida.append(limpio if limpio.endswith((".", ":", "?", "!")) else limpio + ".")
            continue
        salida.append(_sin_formato(linea))                  # incluye "Descripción de la figura: …", con su prefijo
    unido = "\n".join(salida)
    unido = re.sub(r"\n{3,}", "\n\n", unido).strip()
    return decir_unidades_y_notaciones(unido)


# FR-05-002/CA1, FR-04-006/CA2 y CA3
def seccion_para_voz(vista: VistaSeccion) -> str:
    """Una sección: su título, el aviso si está marcada, y su contenido."""
    cuerpo = texto_para_voz(vista.texto)
    if not cuerpo:
        return ""
    titulo = texto_para_voz(vista.titulo).rstrip(".")
    partes = []
    if titulo and not cuerpo.casefold().startswith(titulo.casefold()):
        partes.append(titulo + ".")
    else:
        primera, _, resto = cuerpo.partition("\n")
        partes.append(primera)
        cuerpo = resto.strip()
    if vista.estado == alm.MARCADA:
        partes.append(AVISO_SECCION_MARCADA)
    if cuerpo:
        partes.append(cuerpo)
    return "\n\n".join(partes)


# FR-05-002
def documento_para_voz(vistas: list[VistaSeccion]) -> list[tuple[int, str]]:
    """(orden, texto para voz) de cada sección que ya tiene texto, en orden."""
    return [(v.orden, texto) for v in vistas if v.texto and (texto := seccion_para_voz(v))]


# FR-05-001/CA3: los apartados en orden y nada más (ni F-03 ni marcas de formato).
def resumen_para_voz(texto: str) -> str:
    partes = apartados(texto)
    if not partes:
        return texto_para_voz(texto)
    return "\n\n".join(f"{titulo}.\n{texto_para_voz(contenido)}" for titulo, contenido in partes.items())
