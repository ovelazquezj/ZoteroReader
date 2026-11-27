"""Almacén: todo lo ya procesado, en una base SQLite (ADR-0002, SDD-01 §4).

La clave de lo guardado es la huella SHA-256 del archivo PDF: si el archivo cambia, su huella
cambia y lo guardado deja de usarse (BR-010). Cada página se guarda en su propia transacción, en
cuanto termina: un cierre a mitad de una traducción no pierde lo ya pagado (NFR-010).
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from datetime import datetime
from pathlib import Path

from zoteroreader.config import RUTA_BD

# Estados de una página (SDD-01 §2). Solo HECHA cuenta como trabajo terminado.
PENDIENTE, EN_CURSO, HECHA, FALLIDA, RECHAZADA = "pendiente", "en_curso", "hecha", "fallida", "rechazada"
ESTADOS_PAGINA = {PENDIENTE, EN_CURSO, HECHA, FALLIDA, RECHAZADA}
# Estados de una sección (SDD-01 §2).
LISTA, MARCADA = "lista", "marcada"
ESTADOS_SECCION = {PENDIENTE, LISTA, MARCADA, FALLIDA, RECHAZADA}
TIPOS_PAGINA = {"texto", "escaneada"}

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS documento (
    huella TEXT PRIMARY KEY, biblioteca TEXT NOT NULL DEFAULT '', clave_item TEXT NOT NULL DEFAULT '',
    clave_adjunto TEXT NOT NULL DEFAULT '', titulo TEXT NOT NULL DEFAULT '', paginas INTEGER NOT NULL DEFAULT 0,
    confidencial INTEGER NOT NULL DEFAULT 0, visto TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS pagina (
    huella TEXT NOT NULL, numero INTEGER NOT NULL, tipo TEXT NOT NULL DEFAULT 'texto',
    estado TEXT NOT NULL DEFAULT 'pendiente', texto_es TEXT NOT NULL DEFAULT '', texto_ocr TEXT NOT NULL DEFAULT '',
    modelo TEXT NOT NULL DEFAULT '', tokens_entrada INTEGER NOT NULL DEFAULT 0,
    tokens_salida INTEGER NOT NULL DEFAULT 0, usd REAL, continuaciones INTEGER NOT NULL DEFAULT 0,
    error TEXT NOT NULL DEFAULT '', PRIMARY KEY (huella, numero));
CREATE TABLE IF NOT EXISTS seccion (
    huella TEXT NOT NULL, orden INTEGER NOT NULL, titulo TEXT NOT NULL DEFAULT '', pagina_ini INTEGER NOT NULL,
    pagina_fin INTEGER NOT NULL, estado TEXT NOT NULL DEFAULT 'pendiente',
    cifras_faltantes TEXT NOT NULL DEFAULT '[]', PRIMARY KEY (huella, orden));
CREATE TABLE IF NOT EXISTS resumen (
    huella TEXT PRIMARY KEY, texto TEXT NOT NULL, palabras INTEGER NOT NULL, modelo TEXT NOT NULL,
    tokens_entrada INTEGER NOT NULL DEFAULT 0, tokens_salida INTEGER NOT NULL DEFAULT 0, usd REAL,
    fecha TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS operacion (
    id INTEGER PRIMARY KEY AUTOINCREMENT, huella TEXT NOT NULL, tipo TEXT NOT NULL, modelo TEXT NOT NULL,
    estimado_usd REAL, real_usd REAL, fecha TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS nota_zotero (huella TEXT NOT NULL, clave_nota TEXT NOT NULL, fecha TEXT NOT NULL);
"""


# BR-010, DD-002
def huella_pdf(ruta: str | Path) -> str:
    """Huella SHA-256 del contenido del archivo, en hexadecimal."""
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for trozo in iter(lambda: f.read(1 << 20), b""):
            h.update(trozo)
    return h.hexdigest()


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


# FR-02-002, FR-03-005, BR-010, NFR-010, DD-002
class Almacen:
    """Base SQLite de lo procesado. Se puede usar desde varios hilos (ADR-0004: 3 peticiones a la vez)."""

    def __init__(self, ruta: str | Path | None = None):
        self.ruta = Path(ruta) if ruta else RUTA_BD
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self._candado = threading.Lock()
        self._con = sqlite3.connect(self.ruta, check_same_thread=False)
        self._con.row_factory = sqlite3.Row
        with self._candado, self._con:
            self._con.executescript(_ESQUEMA)

    def cerrar(self) -> None:
        with self._candado:
            self._con.close()

    def __enter__(self) -> "Almacen":
        return self

    def __exit__(self, *_exc) -> None:
        self.cerrar()

    # Cada llamada es una transacción completa: o queda todo guardado, o nada (NFR-010).
    def _escribir(self, sql: str, parametros: tuple | dict = ()) -> sqlite3.Cursor:
        with self._candado, self._con:
            return self._con.execute(sql, parametros)

    def _leer(self, sql: str, parametros: tuple = ()) -> list[dict]:
        with self._candado:
            return [dict(f) for f in self._con.execute(sql, parametros).fetchall()]

    # ------------------------------------------------------------------ documento
    # BR-010, FR-07-004/CA4
    def registrar_documento(self, huella: str, *, biblioteca: str = "", clave_item: str = "",
                            clave_adjunto: str = "", titulo: str = "", paginas: int = 0) -> None:
        """Anota el PDF elegido. Si ya existía, actualiza sus datos y conserva su marca de confidencial.

        Si el PDF de un documento cambió (huella nueva), hereda la marca de confidencial que el
        investigador le puso al mismo documento de Zotero: la marca es del documento, no del archivo.
        """
        with self._candado, self._con:
            heredada = self._con.execute(
                "SELECT MAX(confidencial) FROM documento WHERE biblioteca = ? AND clave_item = ? AND clave_item != ''",
                (biblioteca, clave_item)).fetchone()[0] or 0
            self._con.execute(
                """INSERT INTO documento (huella, biblioteca, clave_item, clave_adjunto, titulo, paginas, confidencial, visto)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(huella) DO UPDATE SET biblioteca = excluded.biblioteca, clave_item = excluded.clave_item,
                       clave_adjunto = excluded.clave_adjunto, titulo = excluded.titulo, paginas = excluded.paginas,
                       confidencial = MAX(confidencial, excluded.confidencial), visto = excluded.visto""",
                (huella, biblioteca, clave_item, clave_adjunto, titulo, paginas, heredada, _ahora()))

    def documento(self, huella: str) -> dict | None:
        filas = self._leer("SELECT * FROM documento WHERE huella = ?", (huella,))
        if not filas:
            return None
        filas[0]["confidencial"] = bool(filas[0]["confidencial"])
        return filas[0]

    # FR-07-004/CA4 y CA6: la marca vive aquí, nunca en Zotero.
    def marcar_confidencial(self, huella: str, confidencial: bool) -> None:
        """Marca o desmarca el documento, en todos los PDF guardados del mismo documento de Zotero."""
        with self._candado, self._con:
            fila = self._con.execute("SELECT biblioteca, clave_item FROM documento WHERE huella = ?", (huella,)).fetchone()
            if fila is None:
                raise KeyError(f"documento no registrado: {huella[:12]}")
            self._con.execute("UPDATE documento SET confidencial = ? WHERE huella = ?", (int(confidencial), huella))
            if fila["clave_item"]:
                self._con.execute("UPDATE documento SET confidencial = ? WHERE biblioteca = ? AND clave_item = ?",
                                  (int(confidencial), fila["biblioteca"], fila["clave_item"]))

    def es_confidencial(self, huella: str) -> bool:
        doc = self.documento(huella)
        return bool(doc and doc["confidencial"])

    # ------------------------------------------------------------------ páginas
    # FR-03-005, NFR-010, DD-004
    def guardar_pagina(self, huella: str, numero: int, *, tipo: str = "texto", estado: str = HECHA,
                       texto_es: str = "", modelo: str = "", tokens_entrada: int = 0, tokens_salida: int = 0,
                       usd: float | None = None, continuaciones: int = 0, error: str = "") -> None:
        """Guarda el resultado de una página en su propia transacción. No toca su texto de OCR."""
        if estado not in ESTADOS_PAGINA:
            raise ValueError(f"estado de página desconocido: {estado!r}")
        if tipo not in TIPOS_PAGINA:
            raise ValueError(f"tipo de página desconocido: {tipo!r}")
        self._escribir(
            """INSERT INTO pagina (huella, numero, tipo, estado, texto_es, modelo, tokens_entrada, tokens_salida,
                                   usd, continuaciones, error)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(huella, numero) DO UPDATE SET tipo = excluded.tipo, estado = excluded.estado,
                   texto_es = excluded.texto_es, modelo = excluded.modelo, tokens_entrada = excluded.tokens_entrada,
                   tokens_salida = excluded.tokens_salida, usd = excluded.usd,
                   continuaciones = excluded.continuaciones, error = excluded.error""",
            (huella, numero, tipo, estado, texto_es, modelo, tokens_entrada, tokens_salida, usd, continuaciones, error))

    # FR-04-008 (el OCR corre en paralelo a la traducción y no debe pisarla)
    def guardar_ocr(self, huella: str, numero: int, texto_ocr: str) -> None:
        self._escribir(
            """INSERT INTO pagina (huella, numero, tipo, texto_ocr) VALUES (?, ?, 'escaneada', ?)
               ON CONFLICT(huella, numero) DO UPDATE SET texto_ocr = excluded.texto_ocr""",
            (huella, numero, texto_ocr))

    def paginas(self, huella: str) -> list[dict]:
        return self._leer("SELECT * FROM pagina WHERE huella = ? ORDER BY numero", (huella,))

    def pagina(self, huella: str, numero: int) -> dict | None:
        filas = self._leer("SELECT * FROM pagina WHERE huella = ? AND numero = ?", (huella, numero))
        return filas[0] if filas else None

    # FR-03-005/CA1 y CA2
    def paginas_pendientes(self, huella: str, numeros: list[int]) -> list[int]:
        """De las páginas pedidas, las que todavía no están hechas, en orden de lectura.

        Una página que quedó en curso, fallida o rechazada cuenta como pendiente.
        """
        hechas = {f["numero"] for f in self._leer(
            "SELECT numero FROM pagina WHERE huella = ? AND estado = ?", (huella, HECHA))}
        return [n for n in sorted(set(numeros)) if n not in hechas]

    # ------------------------------------------------------------------ secciones
    # FR-03-001, DD-004: la sección es una vista sobre sus páginas.
    def definir_secciones(self, huella: str, secciones: list[tuple[str, int, int]]) -> None:
        """Guarda la división en secciones `(título, página inicial, página final)`.

        Si la división es la misma que ya había, conserva el estado de cada sección.
        """
        with self._candado, self._con:
            actuales = [(f["titulo"], f["pagina_ini"], f["pagina_fin"]) for f in self._con.execute(
                "SELECT titulo, pagina_ini, pagina_fin FROM seccion WHERE huella = ? ORDER BY orden", (huella,))]
            if actuales == [tuple(s) for s in secciones]:
                return
            self._con.execute("DELETE FROM seccion WHERE huella = ?", (huella,))
            self._con.executemany(
                "INSERT INTO seccion (huella, orden, titulo, pagina_ini, pagina_fin) VALUES (?, ?, ?, ?, ?)",
                [(huella, i, t, ini, fin) for i, (t, ini, fin) in enumerate(secciones, start=1)])

    # FR-04-005, FR-04-006
    def actualizar_seccion(self, huella: str, orden: int, estado: str, cifras_faltantes: list[str] | None = None) -> None:
        if estado not in ESTADOS_SECCION:
            raise ValueError(f"estado de sección desconocido: {estado!r}")
        self._escribir("UPDATE seccion SET estado = ?, cifras_faltantes = ? WHERE huella = ? AND orden = ?",
                       (estado, json.dumps(cifras_faltantes or [], ensure_ascii=False), huella, orden))

    def secciones(self, huella: str) -> list[dict]:
        filas = self._leer("SELECT * FROM seccion WHERE huella = ? ORDER BY orden", (huella,))
        for f in filas:
            f["cifras_faltantes"] = json.loads(f["cifras_faltantes"])
        return filas

    # ------------------------------------------------------------------ resumen
    # FR-02-002
    def guardar_resumen(self, huella: str, *, texto: str, modelo: str, tokens_entrada: int = 0,
                        tokens_salida: int = 0, usd: float | None = None, palabras: int | None = None) -> None:
        """Guarda el resumen; si ya había uno, lo sustituye (FR-02-002/CA2)."""
        self._escribir(
            """INSERT INTO resumen (huella, texto, palabras, modelo, tokens_entrada, tokens_salida, usd, fecha)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(huella) DO UPDATE SET texto = excluded.texto, palabras = excluded.palabras,
                   modelo = excluded.modelo, tokens_entrada = excluded.tokens_entrada,
                   tokens_salida = excluded.tokens_salida, usd = excluded.usd, fecha = excluded.fecha""",
            (huella, texto, len(texto.split()) if palabras is None else palabras, modelo, tokens_entrada, tokens_salida, usd, _ahora()))

    def resumen(self, huella: str) -> dict | None:
        filas = self._leer("SELECT * FROM resumen WHERE huella = ?", (huella,))
        return filas[0] if filas else None

    # ------------------------------------------------------------------ operaciones
    # FR-06-004
    def registrar_operacion(self, huella: str, tipo: str, modelo: str, estimado_usd: float | None) -> int:
        return self._escribir(
            "INSERT INTO operacion (huella, tipo, modelo, estimado_usd, fecha) VALUES (?, ?, ?, ?, ?)",
            (huella, tipo, modelo, estimado_usd, _ahora())).lastrowid

    # FR-06-004
    def cerrar_operacion(self, id_operacion: int, real_usd: float | None) -> None:
        self._escribir("UPDATE operacion SET real_usd = ? WHERE id = ?", (real_usd, id_operacion))

    def operaciones(self, huella: str) -> list[dict]:
        return self._leer("SELECT * FROM operacion WHERE huella = ? ORDER BY id", (huella,))

    # ------------------------------------------------------------------ estado para la lista
    # FR-06-005, FR-07-004/CA4: sin abrir ningún PDF.
    def estado_por_item(self, biblioteca: str, clave_item: str) -> dict:
        """Lo guardado del PDF más reciente de un documento de Zotero.

        Devuelve `{"huella", "confidencial", "resumen", "secciones", "secciones_listas"}`; con
        `huella` vacía si nunca se eligió.
        """
        vacio = {"huella": "", "confidencial": False, "resumen": False, "secciones": 0, "secciones_listas": 0}
        if not clave_item:
            return vacio
        filas = self._leer("SELECT huella, confidencial FROM documento WHERE biblioteca = ? AND clave_item = ? "
                           "ORDER BY visto DESC, rowid DESC", (biblioteca, clave_item))
        if not filas:
            return vacio
        huella = filas[0]["huella"]
        secciones = self.secciones(huella)
        return {"huella": huella, "confidencial": any(f["confidencial"] for f in filas),
                "resumen": self.resumen(huella) is not None, "secciones": len(secciones),
                "secciones_listas": sum(s["estado"] in (LISTA, MARCADA) for s in secciones)}

    # FR-06-004: lo gastado de verdad en un documento.
    def consumo(self, huella: str) -> dict:
        paginas = self._leer("SELECT COALESCE(SUM(tokens_entrada), 0) e, COALESCE(SUM(tokens_salida), 0) s, "
                             "COALESCE(SUM(usd), 0) u FROM pagina WHERE huella = ?", (huella,))[0]
        resumen = self.resumen(huella) or {"tokens_entrada": 0, "tokens_salida": 0, "usd": 0}
        estimado = self._leer("SELECT COALESCE(SUM(estimado_usd), 0) e FROM operacion WHERE huella = ?", (huella,))[0]["e"]
        return {"tokens_entrada": paginas["e"] + resumen["tokens_entrada"], "tokens_salida": paginas["s"] + resumen["tokens_salida"],
                "usd": paginas["u"] + (resumen["usd"] or 0), "estimado_usd": estimado}

    # ------------------------------------------------------------------ notas en Zotero
    # FR-02-003/CA3
    def registrar_nota(self, huella: str, clave_nota: str) -> None:
        self._escribir("INSERT INTO nota_zotero (huella, clave_nota, fecha) VALUES (?, ?, ?)", (huella, clave_nota, _ahora()))

    def notas(self, huella: str) -> list[dict]:
        return self._leer("SELECT * FROM nota_zotero WHERE huella = ? ORDER BY rowid", (huella,))
