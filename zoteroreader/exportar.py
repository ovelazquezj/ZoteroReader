"""Copia legible en Markdown de una traducción terminada (FR-03-007, CR-002).

Es un derivado: la base manda (ADR-0002). Se escribe en `data/exportado/`, que no sale del equipo
ni se versiona, y solo cuando todas las secciones del documento están terminadas.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from zoteroreader import almacen as alm
from zoteroreader import textos, traduccion as tr
from zoteroreader.almacen import Almacen
from zoteroreader.config import DIR_EXPORTADO

MAX_NOMBRE = 80
NOMBRES_RESERVADOS = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}


# FR-03-007/CA5, NFR-004
def nombre_de_archivo(titulo: str, huella: str) -> str:
    """Un nombre de archivo seguro: sin separadores de ruta, sin `..` y sin caracteres no válidos."""
    limpio = unicodedata.normalize("NFKC", titulo or "")
    limpio = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", limpio)
    limpio = re.sub(r"\.{2,}", ".", limpio)
    limpio = re.sub(r"\s+", " ", limpio).strip(" .")[:MAX_NOMBRE].strip(" .")
    if not limpio or limpio.casefold() in NOMBRES_RESERVADOS:
        limpio = "documento"
    return f"{limpio} [{huella[:8]}].md"


def ruta_de_exportacion(titulo: str, huella: str, carpeta: Path | None = None) -> Path:
    carpeta = Path(carpeta) if carpeta else DIR_EXPORTADO
    ruta = (carpeta / nombre_de_archivo(titulo, huella)).resolve()
    if ruta.parent != carpeta.resolve():                # nunca fuera de la carpeta de exportación
        raise ValueError("El nombre del archivo exportado se sale de la carpeta de exportación")
    return ruta


# FR-03-007/CA1 a CA6
def exportar(almacen: Almacen, huella: str, titulo: str, carpeta: Path | None = None) -> Path | None:
    """Escribe la copia legible si la traducción está completa; si no, no escribe nada y devuelve `None`."""
    vistas = tr.vista_de_secciones(almacen, huella)
    if not vistas or any(v.estado not in (alm.LISTA, alm.MARCADA) for v in vistas):
        return None                                     # CA2: incompleta o con secciones fallidas
    marcas = list(dict.fromkeys(v.marca for v in vistas if v.marca))
    partes = [f"# {titulo.strip() or 'Documento sin título'}", *marcas]
    resumen = almacen.resumen(huella)
    if resumen:                                         # CA6: el resumen, antes de la primera sección
        partes += ["## Resumen", textos.f03(resumen["modelo"]), re.sub(r"^## ", "### ", resumen["texto"], flags=re.M)]
    partes.append("## Traducción")
    for v in vistas:
        texto = v.texto
        if not tr.RE_ENCABEZADO.match(texto.lstrip().split("\n", 1)[0]):
            texto = f"## {v.titulo}\n\n{texto}"
        if v.aviso:                                     # CA3: M-09 con sus cifras faltantes
            primera, _, resto = texto.lstrip().partition("\n")
            texto = f"{primera}\n\n> {v.aviso}\n{resto}"
        partes.append(texto.strip())
    ruta = ruta_de_exportacion(titulo, huella, carpeta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text("\n\n".join(partes) + "\n", encoding="utf-8")
    temporal.replace(ruta)
    return ruta
