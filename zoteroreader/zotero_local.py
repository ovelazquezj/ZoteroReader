"""Cliente de la API local de Zotero (ADR-0003, DD-003).

Es el único módulo que habla con Zotero, y siempre a `127.0.0.1`. Toda lectura pasa por
`ZoteroLocal._get` y toda escritura por `ZoteroLocal._post`; las dos anotan la petición en
`registro` (NFR-002). Solo dos funciones escriben: `autorizar`, que pide a Zotero una clave que el
investigador aprueba en una ventana de Zotero, y `crear_nota_hija`, que crea una nota nueva bajo un
documento (FR-02-003, BR-001). El módulo no tiene ninguna función que edite o borre.

Forma de las respuestas, comprobada contra Zotero 10.0.8 el 2026-11-26:
- `/users/0/collections`, `/groups/<id>/collections`: lista paginada (`limit` ≤ 100, `start`), con
  `data.name` y `data.parentCollection` (`false` en la raíz).
- `/…/collections/<clave>/items/top`: documentos y PDF sueltos; `/…/items?itemType=attachment`:
  todos los adjuntos de la colección, con `data.parentItem` y `links.enclosure.href` (`file:///…`).
- Zotero puede tardar más de 15 s en responder una colección: el tiempo de espera es largo y la
  pantalla nunca llama a este módulo desde su hilo (DD-012).
"""
# Procedencia de `lanzar_zotero`: PHDjournal v1.1.0, zotero.py; adaptado (DD-001)

from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable
from urllib.parse import unquote, urlsplit

import httpx2 as httpx  # anthropic trae httpx2; no mezclar con httpx (CR-003)

from zoteroreader.config import CONFIG

ANFITRION = "127.0.0.1"
TAM_PAGINA = 100
ESPERA_RESPUESTA_S = 60.0
MI_BIBLIOTECA = "users/0"
NOMBRE_MI_BIBLIOTECA = "Mi biblioteca"
TIPOS_QUE_NO_SON_DOCUMENTO = {"note", "annotation"}
ENLACES_CON_ARCHIVO = {"imported_file", "imported_url", "linked_file"}


class ErrorZotero(RuntimeError):
    """Zotero respondió algo inesperado."""


class ZoteroNoResponde(ErrorZotero):
    """Zotero está cerrado, no se pudo abrir o no respondió a tiempo (M-01)."""


class ApiLocalDesactivada(ErrorZotero):
    """Zotero responde, pero su API local está desactivada (M-02)."""


class EscrituraRechazada(ErrorZotero):
    """Zotero no aceptó la escritura: clave ausente, caducada o sin permiso (M-15)."""


@dataclass(frozen=True)
class Biblioteca:
    prefijo: str            # "users/0" o "groups/<id>"
    nombre: str


@dataclass
class Coleccion:
    clave: str
    nombre: str
    madre: str | None       # clave de la colección madre; None en la raíz
    hijas: list["Coleccion"] = field(default_factory=list)


@dataclass(frozen=True)
class AdjuntoPdf:
    clave: str
    nombre: str             # nombre del archivo
    ruta: Path | None       # dónde dice Zotero que está; `pdfdoc` la valida antes de abrirla (NFR-004)
    enlazado: bool = False  # archivo enlazado: puede estar fuera de la carpeta de datos de Zotero


@dataclass(frozen=True)
class Documento:
    clave: str
    titulo: str
    autores: tuple[str, ...]
    anio: str
    publicacion: str
    pdfs: tuple[AdjuntoPdf, ...]   # el primero es el que se usa (FR-01-003/CA4)
    es_pdf_suelto: bool = False

    @property
    def tiene_pdf(self) -> bool:
        return bool(self.pdfs)


# NFR-004: Zotero entrega la ubicación como `file:///C:/…`; cualquier otro esquema no es un archivo.
def ruta_de_enlace(href: str) -> Path | None:
    partes = urlsplit(href or "")
    if partes.scheme != "file" or partes.netloc not in ("", "localhost"):
        return None
    ruta = unquote(partes.path)
    if re.match(r"^/[A-Za-z]:", ruta):
        ruta = ruta[1:]
    return Path(ruta) if ruta else None


# FR-01-001/CA2
def lanzar_zotero(exe: str) -> None:
    """Abre Zotero minimizado y sin robar el foco. No espera a que responda."""
    ruta = Path(shutil.which(exe) or exe)
    if not ruta.is_file():
        raise ZoteroNoResponde(f"No se encontró el ejecutable de Zotero en {ruta}")
    inicio = None
    if os.name == "nt":
        inicio = subprocess.STARTUPINFO()
        inicio.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        inicio.wShowWindow = 7  # SW_SHOWMINNOACTIVE
    subprocess.Popen([str(ruta)], startupinfo=inicio,
                     creationflags=getattr(subprocess, "DETACHED_PROCESS", 0), close_fds=True)


# FR-01-001, FR-01-002, FR-01-003/CA4, NFR-002, DD-003
class ZoteroLocal:
    """Lectura de la biblioteca local de Zotero."""

    def __init__(self, puerto: int | None = None, *, transporte: httpx.BaseTransport | None = None):
        self.base = f"http://{ANFITRION}:{puerto or CONFIG['zotero_puerto']}/api"
        self._cliente = httpx.Client(transport=transporte, timeout=httpx.Timeout(ESPERA_RESPUESTA_S, connect=3.0),
                                     headers={"Zotero-API-Version": "3"}, trust_env=False, follow_redirects=False)
        self.registro: list[tuple[str, str]] = []   # (método, URL) de cada petición hecha (NFR-002)
        self._id_servidor = ""                      # Zotero lo exige de vuelta en cada escritura

    def cerrar(self) -> None:
        self._cliente.close()

    # NFR-002: la única puerta de salida hacia Zotero. Solo GET, solo a 127.0.0.1.
    def _get(self, ruta: str, **parametros) -> httpx.Response:
        url = f"{self.base}/{ruta.lstrip('/')}"
        self.registro.append(("GET", url))
        try:
            r = self._cliente.get(url, params=parametros or None)
        except httpx.HTTPError as e:
            raise ZoteroNoResponde(f"Zotero no responde: {type(e).__name__}") from e
        if r.status_code == 403:
            raise ApiLocalDesactivada("La API local de Zotero está desactivada")
        if r.status_code != 200:
            raise ErrorZotero(f"Zotero respondió {r.status_code} a {ruta}")
        self._id_servidor = r.headers.get("Zotero-Server-ID", self._id_servidor)
        return r

    # NFR-002, BR-001: la única puerta de escritura. Solo la usan `autorizar` y `crear_nota_hija`.
    def _post(self, ruta: str, cuerpo: object, *, clave: str = "", espera_s: float = ESPERA_RESPUESTA_S) -> httpx.Response:
        url = f"{self.base}/{ruta.lstrip('/')}"
        self.registro.append(("POST", url))
        cabeceras = {"Zotero-Server-ID": self._id_servidor}
        if clave:
            cabeceras["Zotero-API-Key"] = clave
        try:
            r = self._cliente.post(url, json=cuerpo, headers=cabeceras, timeout=httpx.Timeout(espera_s, connect=3.0))
        except httpx.HTTPError as e:
            raise ZoteroNoResponde(f"Zotero no responde: {type(e).__name__}") from e
        if r.status_code in (401, 403):
            raise EscrituraRechazada(f"Zotero rechazó la escritura ({r.status_code})")
        if r.status_code not in (200, 201):
            raise ErrorZotero(f"Zotero respondió {r.status_code} a {ruta}")
        return r

    # ------------------------------------------------------------------ escritura (solo la nota del resumen)
    # FR-02-003, SUP-013
    def autorizar(self, espera_s: float = 300.0) -> str:
        """Pide a Zotero una clave de escritura. Zotero muestra una ventana y espera a que el
        investigador la apruebe; por eso la espera es larga. Devuelve la clave (no se registra)."""
        self.comprobar()
        try:
            clave = self._post("local/authorize", {"appName": "ZoteroReader"}, espera_s=espera_s).json().get("key", "")
        except ValueError:
            clave = ""
        if not clave:
            raise EscrituraRechazada("Zotero no entregó una clave de escritura")
        return str(clave)

    # FR-02-003/CA1, BR-001
    def crear_nota_hija(self, biblioteca: Biblioteca, clave_item: str, html: str, clave: str) -> str:
        """Crea una nota nueva bajo un documento. No modifica ni borra nada. Devuelve la clave de la nota."""
        if not self._id_servidor:
            self.comprobar()
        cuerpo = [{"itemType": "note", "parentItem": _clave_valida(clave_item), "note": html, "tags": [], "relations": {}}]
        r = self._post(f"{biblioteca.prefijo}/items", cuerpo, clave=clave)
        try:
            creada = (r.json().get("successful") or {}).get("0") or {}
        except ValueError:
            creada = {}
        clave_nota = creada.get("key") or (creada.get("data") or {}).get("key")
        if not clave_nota:
            raise EscrituraRechazada("Zotero no confirmó la nota creada")
        return str(clave_nota)

    def _lista(self, ruta: str, **parametros) -> list[dict]:
        """Recorre todas las páginas de una lista."""
        todo: list[dict] = []
        while True:
            r = self._get(ruta, limit=TAM_PAGINA, start=len(todo), **parametros)
            pagina = r.json()
            if not isinstance(pagina, list):
                raise ErrorZotero(f"Zotero no devolvió una lista en {ruta}")
            todo.extend(e for e in pagina if isinstance(e, dict))
            total = r.headers.get("Total-Results", "")
            if not pagina or len(pagina) < TAM_PAGINA or (total.isdigit() and len(todo) >= int(total)):
                return todo

    # ------------------------------------------------------------------ disponibilidad
    # FR-01-001/CA3
    def comprobar(self) -> None:
        """Lanza `ZoteroNoResponde` o `ApiLocalDesactivada` si Zotero no está listo."""
        self._get(f"{MI_BIBLIOTECA}/collections", limit=1)

    # FR-01-001/CA2, CA3, CA4 y CA5
    def asegurar_disponible(self, exe: str | None = None, *, lanzar: Callable[[str], None] = lanzar_zotero,
                            dormir: Callable[[float], None] = time.sleep,
                            reloj: Callable[[], float] = time.monotonic) -> bool:
        """Deja Zotero listo. Si está cerrado, lo abre y espera hasta `zotero_espera_s`.

        Devuelve `True` si hubo que abrirlo. Lanza `ZoteroNoResponde` (M-01) si no se encuentra el
        ejecutable o vence la espera, y `ApiLocalDesactivada` (M-02) si responde con la API apagada.
        """
        try:
            self.comprobar()
            return False
        except ApiLocalDesactivada:
            raise
        except ZoteroNoResponde:
            pass
        lanzar(exe or CONFIG["zotero_exe"])
        limite = reloj() + CONFIG["zotero_espera_s"]
        while reloj() < limite:
            dormir(1.5)
            try:
                self.comprobar()
                return True
            except ApiLocalDesactivada:
                raise
            except ZoteroNoResponde:
                continue
        raise ZoteroNoResponde(f"Zotero no respondió en {CONFIG['zotero_espera_s']} segundos")

    # ------------------------------------------------------------------ bibliotecas y colecciones
    # FR-01-001/CA6
    def bibliotecas(self) -> list[Biblioteca]:
        """"Mi biblioteca" y todas las de grupo que Zotero tiene en el disco."""
        grupos = self._lista(f"{MI_BIBLIOTECA}/groups")
        return [Biblioteca(MI_BIBLIOTECA, NOMBRE_MI_BIBLIOTECA)] + [
            Biblioteca(f"groups/{int(g['id'])}", str((g.get("data") or {}).get("name") or g["id"]))
            for g in grupos if str(g.get("id", "")).isdigit()]

    # FR-01-001/CA1
    def colecciones(self, biblioteca: Biblioteca) -> list[Coleccion]:
        """El árbol de colecciones de una biblioteca: devuelve las de la raíz, con sus hijas dentro."""
        por_clave: dict[str, Coleccion] = {}
        for c in self._lista(f"{biblioteca.prefijo}/collections"):
            datos = c.get("data") or {}
            madre = datos.get("parentCollection")
            por_clave[c["key"]] = Coleccion(c["key"], str(datos.get("name") or ""), madre if isinstance(madre, str) else None)
        raices = []
        for col in por_clave.values():
            (por_clave[col.madre].hijas if col.madre in por_clave else raices).append(col)
        for col in por_clave.values():
            col.hijas.sort(key=lambda h: h.nombre.casefold())
        return sorted(raices, key=lambda h: h.nombre.casefold())

    # ------------------------------------------------------------------ documentos
    # FR-01-002/CA1 a CA5
    def documentos(self, biblioteca: Biblioteca, coleccion: Coleccion, incluir_subcolecciones: bool = False) -> list[Documento]:
        """Los documentos de una colección. De fábrica no incluye los de sus subcolecciones (PA-006).

        Una lista vacía es el caso de M-11.
        """
        colecciones = [coleccion]
        if incluir_subcolecciones:
            pendientes = list(coleccion.hijas)
            while pendientes:
                hija = pendientes.pop(0)
                colecciones.append(hija)
                pendientes.extend(hija.hijas)
        vistos: dict[str, Documento] = {}
        for col in colecciones:
            for doc in self._documentos_de(biblioteca, col.clave):
                vistos.setdefault(doc.clave, doc)
        return list(vistos.values())

    def _documentos_de(self, biblioteca: Biblioteca, clave_coleccion: str) -> list[Documento]:
        base = f"{biblioteca.prefijo}/collections/{_clave_valida(clave_coleccion)}"
        raiz = self._lista(f"{base}/items/top")
        if not raiz:
            return []
        pdfs_por_madre: dict[str, list[tuple[str, AdjuntoPdf]]] = {}
        for a in self._lista(f"{base}/items", itemType="attachment"):
            pdf = _como_pdf(a)
            madre = (a.get("data") or {}).get("parentItem")
            if pdf and isinstance(madre, str):
                pdfs_por_madre.setdefault(madre, []).append((str(a["data"].get("dateAdded") or ""), pdf))
        documentos = []
        for e in raiz:
            datos = e.get("data") or {}
            tipo = datos.get("itemType")
            if tipo in TIPOS_QUE_NO_SON_DOCUMENTO:
                continue
            if tipo == "attachment":            # PDF suelto, sin ficha (PA-007)
                pdf = _como_pdf(e)
                if pdf:
                    documentos.append(Documento(e["key"], pdf.nombre, (), "", "", (pdf,), es_pdf_suelto=True))
                continue
            pdfs = tuple(p for _, p in sorted(pdfs_por_madre.get(e["key"], []), key=lambda t: t[0]))
            documentos.append(Documento(e["key"], str(datos.get("title") or ""), _autores(datos),
                                        _anio(e), _publicacion(datos), pdfs))
        return documentos


# Una clave de Zotero son 8 letras o dígitos; así no puede alterar la ruta de la petición.
def _clave_valida(clave: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9]{8}", clave or ""):
        raise ErrorZotero(f"Clave de Zotero no válida: {clave!r}")
    return clave


# FR-01-002/CA1 y CA3
def _como_pdf(adjunto: dict) -> AdjuntoPdf | None:
    datos = adjunto.get("data") or {}
    if datos.get("itemType") != "attachment" or datos.get("contentType") != "application/pdf":
        return None
    if datos.get("linkMode") not in ENLACES_CON_ARCHIVO:
        return None
    enlace = ((adjunto.get("links") or {}).get("enclosure") or {}).get("href", "")
    ruta = ruta_de_enlace(enlace)
    nombre = str(datos.get("filename") or (ruta.name if ruta else "") or datos.get("title") or "")
    return AdjuntoPdf(adjunto["key"], nombre, ruta, enlazado=datos.get("linkMode") == "linked_file")


def _autores(datos: dict) -> tuple[str, ...]:
    nombres = []
    for c in datos.get("creators") or []:
        if not isinstance(c, dict):
            continue
        nombre = c.get("name") or " ".join(p for p in (c.get("firstName"), c.get("lastName")) if p)
        if nombre:
            nombres.append(str(nombre).strip())
    return tuple(nombres)


def _anio(elemento: dict) -> str:
    fecha = str((elemento.get("meta") or {}).get("parsedDate") or (elemento.get("data") or {}).get("date") or "")
    m = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", fecha)
    return m.group(1) if m else ""


def _publicacion(datos: dict) -> str:
    for campo in ("publicationTitle", "proceedingsTitle", "bookTitle", "conferenceName", "repository",
                  "university", "institution", "websiteTitle", "publisher"):
        if datos.get(campo):
            return str(datos[campo])
    return ""
