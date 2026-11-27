"""El PDF del documento activo: validarlo, clasificar sus páginas y dividirlo en secciones.

- `validar_ruta` decide si el archivo que Zotero señala se puede abrir (NFR-004).
- `DocumentoPdf` clasifica cada página como de texto o escaneada (DD-010) y da su texto por bloques.
- `dividir` propone las secciones: por el índice del PDF; si no hay, por encabezados; si no hay, en
  grupos de páginas. Lo que sigue al encabezado de referencias o de un apéndice queda fuera (BR-007).

Nada de este módulo usa la red ni el modelo.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from zoteroreader.almacen import huella_pdf
from zoteroreader.config import CONFIG

COBERTURA_IMAGEN_ESCANEO = 0.80     # DD-010
TEXTO, ESCANEADA = "texto", "escaneada"

# Encabezados que cierran el cuerpo del documento (BR-007).
RE_REFERENCIAS = re.compile(
    r"^(references?( and notes)?|bibliography|works cited|literature cited|referencias( bibliográficas)?|bibliografía)$", re.I)
RE_APENDICE = re.compile(r"^(appendix|appendices|apéndices?|anexos?|supplementary (material|materials|information))\b", re.I)
# Encabezados de primer nivel sin número que abren una sección.
RE_CONOCIDOS = re.compile(
    r"^(abstract|resumen|summary|introduction|introducción|related work|background|methods?|methodology|"
    r"results?|discussion|conclusions?|conclusiones|acknowledge?ments?|agradecimientos)$", re.I)
# "1 Introduction", "2. Method", "IV. RESULTS". No "2.1 Detalle": eso es una subsección.
RE_NUMERADO = re.compile(r"^(\d{1,2}|[IVX]{1,5})\.?\s+(\S.*)$")
RE_NUMERACION = re.compile(r"^((\d{1,2}|[IVX]{1,5})\.?|[A-Z]\.)\s+")
MAX_CARACTERES_ENCABEZADO = 70
MIN_PALABRAS_DE_CUERPO = 20     # menos que esto antes de las referencias no es cuerpo que traducir
# Un encabezado en mayúsculas seguido de la letra capitular del párrafo: "I. INTRODUCTION T".
RE_CAPITULAR = re.compile(r"(?<=[A-Z]{3})\s+[A-Z]$")
# El título de una sección empieza por una palabra, no por una fórmula como "R(D), (26)".
RE_PALABRA_INICIAL = re.compile(r"[A-ZÁÉÍÓÚÑ][A-Za-zÁÉÍÓÚÑáéíóúñ\-]+(\s|$)")


class PdfNoDisponible(Exception):
    """El PDF no existe, no es un PDF o no está donde Zotero guarda sus archivos (M-05)."""


@dataclass(frozen=True)
class Bloque:
    """Un bloque de texto de una página, con lo que hace falta para reconocer encabezados y márgenes."""
    texto: str
    x0: float
    y0: float
    x1: float
    y1: float
    tamano: float       # el mayor tamaño de letra del bloque
    negrita: bool       # todo el bloque en negrita
    lineas: int = 1
    primera_linea: str = ""         # un encabezado puede venir pegado al párrafo que le sigue
    primera_tamano: float = 0.0
    primera_negrita: bool = False


@dataclass(frozen=True)
class Linea:
    """Una línea de texto: sus tramos con tamaño de letra y su posición vertical (0 arriba, 1 abajo)."""
    texto: str
    tramos: tuple[tuple[str, float], ...]
    arriba: float
    abajo: float


@dataclass(frozen=True)
class InfoPagina:
    numero: int         # desde 1
    tipo: str           # "texto" o "escaneada"
    caracteres: int     # caracteres extraíbles, sin contar espacios


@dataclass(frozen=True)
class Seccion:
    titulo: str
    pagina_ini: int
    pagina_fin: int     # incluida; puede coincidir con la inicial de la sección siguiente


@dataclass(frozen=True)
class Division:
    secciones: tuple[Seccion, ...]
    metodo: str                         # "indice", "encabezados" o "grupos"
    paginas_cuerpo: tuple[int, ...]     # las páginas que se envían a traducir
    corte: tuple[int, str] | None       # (página, encabezado) donde termina el cuerpo, si lo hay


# NFR-004 (ASVS 2.2.1), FR-01-004/CA3
def validar_ruta(ruta: str | Path | None, *, carpeta_zotero: str | Path, enlazado: bool = False) -> Path:
    """Devuelve la ruta real del PDF si se puede abrir; si no, lanza `PdfNoDisponible`.

    Solo se acepta un archivo que existe, termina en `.pdf`, empieza como un PDF y está dentro de la
    carpeta de datos de Zotero. Un adjunto que Zotero declara como archivo enlazado puede estar en
    otra carpeta. La ruta se resuelve antes de comparar, así que `..` no sirve para salirse.
    """
    if not ruta:
        raise PdfNoDisponible("Zotero no dio la ubicación del archivo")
    try:
        real = Path(ruta).resolve(strict=True)
        base = Path(carpeta_zotero).resolve()
    except (OSError, ValueError, RuntimeError) as e:
        raise PdfNoDisponible("El archivo no existe") from e
    if not real.is_file():
        raise PdfNoDisponible("No es un archivo")
    if real.suffix.lower() != ".pdf":
        raise PdfNoDisponible("No es un archivo .pdf")
    if not enlazado and not real.is_relative_to(base):
        raise PdfNoDisponible("El archivo está fuera de la carpeta de datos de Zotero")
    try:
        with open(real, "rb") as f:
            cabecera = f.read(1024)
    except OSError as e:
        raise PdfNoDisponible("El archivo no se puede leer") from e
    if b"%PDF-" not in cabecera:
        raise PdfNoDisponible("El archivo no es un PDF")
    return real


# FR-01-004, FR-03-001, DD-010
class DocumentoPdf:
    """Un PDF ya validado, abierto para leerlo. No lo modifica."""

    def __init__(self, ruta: str | Path):
        self.ruta = Path(ruta)
        self.huella = huella_pdf(self.ruta)         # BR-010
        try:
            self._doc = pymupdf.open(self.ruta)
        except Exception as e:
            raise PdfNoDisponible("El archivo no se pudo abrir como PDF") from e
        if not self._doc.is_pdf or self._doc.needs_pass or self._doc.page_count == 0:
            self._doc.close()
            raise PdfNoDisponible("El archivo no es un PDF legible")
        self.paginas: tuple[InfoPagina, ...] = tuple(self._clasificar(n) for n in range(1, self._doc.page_count + 1))

    def cerrar(self) -> None:
        self._doc.close()

    def __enter__(self) -> "DocumentoPdf":
        return self

    def __exit__(self, *_exc) -> None:
        self.cerrar()

    @property
    def num_paginas(self) -> int:
        return len(self.paginas)

    # FR-01-004/CA2: con alguna página escaneada se muestra M-04.
    @property
    def tiene_paginas_escaneadas(self) -> bool:
        return any(p.tipo == ESCANEADA for p in self.paginas)

    def paginas_escaneadas(self) -> tuple[int, ...]:
        return tuple(p.numero for p in self.paginas if p.tipo == ESCANEADA)

    # FR-01-004/CA2 y CA4, DD-010, PA-022
    def _clasificar(self, numero: int) -> InfoPagina:
        pagina = self._doc[numero - 1]
        caracteres = len("".join(pagina.get_text("text").split()))
        area = abs(pagina.rect) or 1.0
        imagen_completa = any(
            abs(pymupdf.Rect(i["bbox"]) & pagina.rect) / area >= COBERTURA_IMAGEN_ESCANEO
            for i in pagina.get_image_info())
        escaneada = imagen_completa or caracteres < CONFIG["min_chars_pagina_con_texto"]
        return InfoPagina(numero, ESCANEADA if escaneada else TEXTO, caracteres)

    def _pagina(self, numero: int) -> pymupdf.Page:
        if not 1 <= numero <= self.num_paginas:
            raise IndexError(f"El documento no tiene la página {numero}")
        return self._doc[numero - 1]

    def texto(self, numero: int) -> str:
        """El texto extraíble de la página (en un escaneo con OCR antiguo, su capa de texto)."""
        return self._pagina(numero).get_text("text")

    def bloques(self, numero: int) -> list[Bloque]:
        """Los bloques de texto de la página, en el orden del propio PDF.

        No se reordenan por posición: en una página a dos columnas eso mezclaría las columnas
        (medido en T-10: las referencias de la columna derecha quedaban antes de su encabezado).
        """
        salida = []
        for b in self._pagina(numero).get_text("dict")["blocks"]:
            tramos = [s for linea in b.get("lines", []) for s in linea["spans"] if s["text"].strip()]
            if not tramos:
                continue
            texto = "\n".join("".join(s["text"] for s in linea["spans"]).strip() for linea in b["lines"]).strip()
            x0, y0, x1, y1 = b["bbox"]
            lineas = [[s for s in linea["spans"] if s["text"].strip()] for linea in b["lines"]]
            lineas = [l for l in lineas if l]
            primera = lineas[0]
            salida.append(Bloque(texto, x0, y0, x1, y1, max(s["size"] for s in tramos),
                                 all(_es_negrita(s) for s in tramos), len(lineas),
                                 "".join(s["text"] for s in primera).strip(), max(s["size"] for s in primera),
                                 all(_es_negrita(s) for s in primera)))
        return salida

    # DD-004: lo que se envía al modelo por cada página con texto.
    def pagina_como_pdf(self, numero: int) -> bytes:
        self._pagina(numero)
        with pymupdf.open() as nuevo:
            nuevo.insert_pdf(self._doc, from_page=numero - 1, to_page=numero - 1)
            return nuevo.tobytes(garbage=3, deflate=True)

    # FR-02-001, FR-06-002/CA3: un tramo de páginas consecutivas, para el resumen.
    def paginas_como_pdf(self, numeros: list[int]) -> bytes:
        for n in numeros:
            self._pagina(n)
        with pymupdf.open() as nuevo:
            for n in numeros:
                nuevo.insert_pdf(self._doc, from_page=n - 1, to_page=n - 1)
            return nuevo.tobytes(garbage=3, deflate=True)

    # DD-009: líneas con el tamaño de letra de cada tramo, para la verificación de cifras.
    def lineas(self, numero: int) -> list["Linea"]:
        pagina = self._pagina(numero)
        alto = pagina.rect.height or 1.0
        salida = []
        for b in pagina.get_text("dict")["blocks"]:
            for linea in b.get("lines", []):
                tramos = tuple((s["text"], round(s["size"], 1)) for s in linea["spans"] if s["text"].strip())
                if tramos:
                    salida.append(Linea("".join(t for t, _ in tramos).strip(), tramos,
                                        linea["bbox"][1] / alto, linea["bbox"][3] / alto))
        return salida

    # FR-04-008: lo que se envía al modelo y al OCR por cada página escaneada.
    def pagina_como_imagen(self, numero: int, ppp: int | None = None) -> bytes:
        return self._pagina(numero).get_pixmap(dpi=ppp or CONFIG["imagen_ppp"]).tobytes("png")

    # ------------------------------------------------------------------ secciones
    # FR-03-001, BR-007
    def dividir(self) -> Division:
        """Divide el documento en secciones y deja fuera referencias y apéndices."""
        encabezados = self._encabezados_del_indice()
        metodo = "indice"
        if len(encabezados) < 2:
            encabezados, metodo = self._encabezados_por_formato(), "encabezados"
        corte = next(((p, t) for p, t in encabezados if _cierra_el_cuerpo(t)), None)
        if corte is None and metodo == "indice":       # un índice puede no listar las referencias
            corte = next(((p, t) for p, t in self._encabezados_por_formato() if _cierra_el_cuerpo(t)), None)
        ultima = corte[0] if corte else self.num_paginas
        if corte and ultima > 1 and self._palabras_antes_de(*corte) < MIN_PALABRAS_DE_CUERPO:
            ultima -= 1                                 # las referencias abren la página: no trae cuerpo
        if corte in encabezados:
            cuerpo = encabezados[:encabezados.index(corte)]
        else:
            cuerpo = [(p, t) for p, t in encabezados if p <= ultima]

        if len(cuerpo) >= 2:
            secciones = []
            for i, (pagina, titulo) in enumerate(cuerpo):
                fin = cuerpo[i + 1][0] if i + 1 < len(cuerpo) else ultima
                # Si la sección siguiente abre su página, esta termina en la página anterior.
                if i + 1 < len(cuerpo) and fin > pagina and self._palabras_antes_de(*cuerpo[i + 1]) < MIN_PALABRAS_DE_CUERPO:
                    fin -= 1
                secciones.append(Seccion(titulo, 1 if i == 0 else pagina, max(fin, pagina)))
        else:
            metodo = "grupos"
            n = CONFIG["paginas_por_grupo_sin_encabezados"]
            secciones = [Seccion(_titulo_de_grupo(ini, min(ini + n - 1, ultima)), ini, min(ini + n - 1, ultima))
                         for ini in range(1, ultima + 1, n)]
        return Division(tuple(secciones), metodo, tuple(range(1, ultima + 1)), corte)

    def _palabras_antes_de(self, numero: int, titulo: str) -> int:
        """Palabras de la página que van antes de un encabezado (sin contar el margen superior)."""
        palabras = 0
        buscado = " ".join(titulo.split()).casefold()
        alto = self._pagina(numero).rect.height or 1.0
        for b in self.bloques(numero):
            primera = RE_CAPITULAR.sub("", " ".join((b.primera_linea or b.texto).split())).casefold()
            if primera == buscado or " ".join(b.texto.split()).casefold() == buscado:
                return palabras
            if b.y1 / alto > 0.08:
                palabras += len(b.texto.split())
        return palabras

    def _encabezados_del_indice(self) -> list[tuple[int, str]]:
        try:
            indice = [(nivel, str(titulo).strip(), pagina) for nivel, titulo, pagina, *_ in self._doc.get_toc()
                      if 1 <= pagina <= self.num_paginas and str(titulo).strip()]
        except Exception:
            return []
        if not indice:
            return []
        nivel = min(n for n, _, _ in indice)
        if sum(1 for n, _, _ in indice if n == nivel) == 1 and any(n == nivel + 1 for n, _, _ in indice):
            nivel += 1                                  # el primer nivel es solo el título del documento
        return [(pagina, titulo) for n, titulo, pagina in indice if n == nivel]

    def _encabezados_por_formato(self) -> list[tuple[int, str]]:
        """Líneas cortas, destacadas (letra mayor, negrita o mayúsculas) y con forma de encabezado."""
        # Las páginas escaneadas no se miran: su capa de texto antigua, cuando existe, no es fiable.
        # Medido el 2026-11-26 con un escaneo real de 7 páginas: daba un "REFERENCES" falso en la
        # página 1 y habría dejado fuera el resto. En un escaneo no se recorta nada.
        bloques = {n: self.bloques(n) for n in range(1, self.num_paginas + 1) if self.paginas[n - 1].tipo == TEXTO}
        tamanos = Counter()
        for lista in bloques.values():
            for b in lista:
                tamanos[round(b.tamano, 1)] += len(b.texto)
        if not tamanos:
            return []
        cuerpo = tamanos.most_common(1)[0][0]
        encontrados = []
        for numero, lista in bloques.items():
            for b in lista:
                if b.lineas <= 2:
                    titulo, tamano, negrita = " ".join(b.texto.split()), b.tamano, b.negrita
                else:
                    titulo, tamano, negrita = " ".join(b.primera_linea.split()), b.primera_tamano, b.primera_negrita
                titulo = RE_CAPITULAR.sub("", titulo)
                if not titulo or len(titulo) > MAX_CARACTERES_ENCABEZADO or titulo.endswith((".", ",", ";", ":")):
                    continue
                destacado = tamano >= cuerpo * 1.08 or negrita or (titulo.isupper() and len(titulo) > 3)
                sin_numero = RE_NUMERACION.sub("", titulo)
                nombre_conocido = bool(RE_CONOCIDOS.match(sin_numero) or _cierra_el_cuerpo(titulo))
                numerado = RE_NUMERADO.match(titulo)
                con_forma = bool(numerado and RE_PALABRA_INICIAL.match(numerado.group(2)))
                if nombre_conocido or (destacado and con_forma):
                    encontrados.append((numero, titulo))
        return encontrados


def _es_negrita(tramo: dict) -> bool:
    return bool(tramo["flags"] & 16) or "bold" in tramo["font"].lower()


# BR-007
def _cierra_el_cuerpo(titulo: str) -> bool:
    sin_numero = RE_NUMERACION.sub("", " ".join(titulo.split()))
    return bool(RE_REFERENCIAS.match(sin_numero) or RE_APENDICE.match(sin_numero))


def _titulo_de_grupo(ini: int, fin: int) -> str:
    return f"Página {ini}" if ini == fin else f"Páginas {ini} a {fin}"
