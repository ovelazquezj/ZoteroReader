"""La sesión: lo que la pantalla puede pedir, sin nada de Qt (DD-012, DD-014).

Reúne Zotero, el PDF, el modelo, el almacén y la voz detrás de operaciones que la ventana llama desde
sus hilos de trabajo. Aquí viven las reglas de la pantalla que se pueden probar sin ventanas: qué
botones están habilitados, qué mensaje se muestra, cuándo se pide confirmación.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from zoteroreader import almacen as alm
from zoteroreader import modelo as mod
from zoteroreader import resumen as res
from zoteroreader import textos, traduccion as tr, tts, voz_texto
from zoteroreader.almacen import Almacen
from zoteroreader.config import Preferencias
from zoteroreader.pdfdoc import DocumentoPdf, PdfNoDisponible, validar_ruta
from zoteroreader.zotero_local import (AdjuntoPdf, ApiLocalDesactivada, Biblioteca, Coleccion, Documento, ZoteroLocal,
                                       ZoteroNoResponde)

RESUMIR, TRADUCIR = "resumir", "traducir"
ESPERA_DEL_PERMISO_S = 120.0     # lo que se espera a que el investigador apruebe la ventana de Zotero
AVISO_OCR = "El original de esta sección se leyó con OCR."          # FR-04-008/CA5


class OperacionEnCurso(Exception):
    """Ya hay una operación en curso (BR-002)."""


class SinDocumento(Exception):
    """No hay un documento activo que se pueda procesar."""


@dataclass
class Ficha:
    """El documento activo y lo que la pantalla muestra de él (FR-01-003)."""
    biblioteca: Biblioteca
    documento: Documento
    pdf: AdjuntoPdf | None = None
    ruta: Path | None = None
    huella: str = ""
    paginas: int = 0
    mensaje: str = ""                   # M-03, M-04 o M-05; vacío si no hay nada que avisar
    procesable: bool = False            # habilita "Resumir" y "Traducir"
    confidencial: bool = False
    resumen: dict | None = None
    secciones: list[tr.VistaSeccion] = field(default_factory=list)

    # FR-05-001/CA2
    @property
    def puede_escuchar_resumen(self) -> bool:
        return self.resumen is not None

    # FR-05-002/CA3
    @property
    def puede_escuchar(self) -> bool:
        return any(s.texto for s in self.secciones)

    # FR-02-003/CA2 y CA5
    @property
    def puede_guardar_nota(self) -> bool:
        return self.resumen is not None and not self.documento.es_pdf_suelto

    # BR-005
    @property
    def marca_del_resumen(self) -> str:
        return textos.f03(self.resumen["modelo"]) if self.resumen else ""


@dataclass(frozen=True)
class Fila:
    """Una fila de la lista de documentos (FR-01-002, FR-06-005, FR-07-004/CA4)."""
    documento: Documento
    estado: str                         # "", "Resumen", "Traducción 2/6", "Traducción completa"…
    confidencial: bool


@dataclass(frozen=True)
class Preparacion:
    """Lo que se enseña antes de gastar: M-14 si procede, y la estimación F-01."""
    tipo: str
    estimacion: mod.Estimacion
    aviso_confidencial: str             # M-14, o vacío
    paginas: tuple[int, ...] = ()
    modelo: str = ""


# FR-01-001/CA3 y CA5
def mensaje_de_error(error: Exception) -> str:
    """El texto de pantalla que corresponde a un fallo."""
    if isinstance(error, ApiLocalDesactivada):
        return textos.TEXTOS["M-02"]
    if isinstance(error, ZoteroNoResponde):
        return textos.TEXTOS["M-01"]
    if isinstance(error, mod.FaltaClave):
        return textos.TEXTOS["M-06"]
    if isinstance(error, PdfNoDisponible):
        return textos.TEXTOS["M-05"]
    if isinstance(error, tts.ErrorDeVoz):
        return textos.TEXTOS["M-10"]
    if isinstance(error, NotaNoGuardada):
        return textos.TEXTOS["M-15"]
    return f"Ocurrió un error inesperado ({type(error).__name__})."


# FR-06-005
def texto_de_estado(estado: dict) -> str:
    partes = []
    if estado["resumen"]:
        partes.append("Resumen")
    if estado["secciones"] and estado["secciones_listas"] == estado["secciones"]:
        partes.append("Traducción completa")
    elif estado["secciones_listas"]:
        partes.append(f"Traducción {estado['secciones_listas']}/{estado['secciones']}")
    return " · ".join(partes)


class Sesion:
    def __init__(self, preferencias: Preferencias, almacen: Almacen, zotero: ZoteroLocal, *,
                 cliente_modelo: Any = None, motores_voz: dict | None = None, leer_ocr: Callable | None = None,
                 dir_audio: Path | None = None, dir_exportado: Path | None = None):
        self.prefs, self.almacen, self.zotero = preferencias, almacen, zotero
        self._cliente_modelo = cliente_modelo           # para pruebas; en uso real se crea con la clave
        self._motores_voz = motores_voz
        self._leer_ocr = leer_ocr                       # (DocumentoPdf, número) -> texto
        self._dir_audio = dir_audio
        self._dir_exportado = dir_exportado
        self.ficha: Ficha | None = None
        self.incluir_subcolecciones = False             # FR-01-002/CA5: de fábrica, sin marcar
        self._candado = threading.Lock()
        self._traductor: tr.Traductor | None = None
        self.en_curso = ""                              # "", "resumir" o "traducir"

    # ------------------------------------------------------------------ Zotero
    # FR-01-001
    def conectar(self, **kw) -> None:
        self.zotero.asegurar_disponible(self.prefs.ejecutable_de_zotero(), **kw)

    def arbol(self) -> list[tuple[Biblioteca, list[Coleccion]]]:
        return [(b, self.zotero.colecciones(b)) for b in self.zotero.bibliotecas()]

    # FR-01-002, FR-06-005, FR-07-004/CA4
    def listar(self, biblioteca: Biblioteca, coleccion: Coleccion) -> list[Fila]:
        filas = []
        for d in self.zotero.documentos(biblioteca, coleccion, self.incluir_subcolecciones):
            estado = self.almacen.estado_por_item(biblioteca.prefijo, d.clave)
            filas.append(Fila(d, texto_de_estado(estado), estado["confidencial"]))
        return filas

    # ------------------------------------------------------------------ documento activo
    # FR-01-003/CA3: la pantalla pregunta antes de cambiar si esto es verdadero.
    def hay_traduccion_en_curso(self) -> bool:
        return self.en_curso == TRADUCIR

    # FR-01-003, FR-01-004, BR-010
    def elegir(self, biblioteca: Biblioteca, documento: Documento, indice_pdf: int = 0) -> Ficha:
        """Hace de `documento` el documento activo. Si había una traducción en curso, la cancela
        conservando lo terminado (FR-01-003/CA3: la confirmación ya se pidió en pantalla)."""
        if self._traductor is not None and self.hay_traduccion_en_curso():
            self._traductor.cancelar()
        ficha = Ficha(biblioteca, documento)
        if not documento.tiene_pdf:
            ficha.mensaje = textos.TEXTOS["M-03"]
            self.ficha = ficha
            return ficha
        ficha.pdf = documento.pdfs[min(indice_pdf, len(documento.pdfs) - 1)]
        try:
            ficha.ruta = validar_ruta(ficha.pdf.ruta, carpeta_zotero=self.prefs.carpeta_zotero(), enlazado=ficha.pdf.enlazado)
            with DocumentoPdf(ficha.ruta) as doc:
                ficha.huella, ficha.paginas = doc.huella, doc.num_paginas
                if doc.tiene_paginas_escaneadas:
                    ficha.mensaje = textos.TEXTOS["M-04"]
        except PdfNoDisponible:
            ficha.mensaje = textos.TEXTOS["M-05"]
            self.ficha = ficha
            return ficha
        ficha.procesable = True
        self.almacen.registrar_documento(ficha.huella, biblioteca=biblioteca.prefijo, clave_item=documento.clave,
                                         clave_adjunto=ficha.pdf.clave, titulo=documento.titulo, paginas=ficha.paginas)
        self.ficha = ficha
        self.refrescar()
        return ficha

    def refrescar(self) -> Ficha:
        """Vuelve a leer del almacén lo guardado del documento activo. No llama al modelo."""
        f = self._activa()
        f.confidencial = self.almacen.es_confidencial(f.huella)
        f.resumen = self.almacen.resumen(f.huella)
        f.secciones = tr.vista_de_secciones(self.almacen, f.huella)
        return f

    def _activa(self) -> Ficha:
        if self.ficha is None or not self.ficha.procesable:
            raise SinDocumento("No hay un documento activo con un PDF válido")
        return self.ficha

    # FR-07-004/CA4 y CA6: la marca se guarda en los datos de ZoteroReader; nada se escribe en Zotero.
    def marcar_confidencial(self, confidencial: bool) -> None:
        f = self._activa()
        self.almacen.marcar_confidencial(f.huella, confidencial)
        f.confidencial = confidencial

    # ------------------------------------------------------------------ antes de gastar
    def _modelo(self, nombre: str | None = None) -> mod.Modelo:
        modelo = mod.abrir(self.prefs, cliente=self._cliente_modelo)        # sin clave: FaltaClave (M-06)
        if nombre:
            modelo.modelo = nombre
        return modelo

    def _nuevo_traductor(self, doc: DocumentoPdf, modelo: mod.Modelo, al_avanzar=None) -> tr.Traductor:
        leer = (lambda n: self._leer_ocr(doc, n)) if self._leer_ocr else None
        return tr.Traductor(modelo, doc, self.almacen, al_avanzar=al_avanzar, leer_ocr=leer)

    # FR-06-001, FR-07-004/CA1, FR-02-001/CA2, BR-004
    def preparar(self, tipo: str, *, seccion: int | None = None, modelo: str | None = None) -> Preparacion:
        """La estimación de una operación, sin enviar nada. Sin clave lanza `FaltaClave` (M-06)."""
        f = self._activa()
        if self.en_curso:
            raise OperacionEnCurso(self.en_curso)
        elegido = self._modelo(modelo)
        aviso = textos.TEXTOS["M-14"] if f.confidencial else ""
        if tipo == RESUMIR:
            return Preparacion(tipo, mod.estimar_resumen(elegido.modelo, f.paginas), aviso, modelo=elegido.modelo)
        with DocumentoPdf(f.ruta) as doc:
            t = self._nuevo_traductor(doc, elegido)
            paginas = t.paginas_de_seccion_pendientes(seccion) if seccion else t.paginas_pendientes()
            return Preparacion(tipo, t.estimar(paginas), aviso, tuple(paginas), elegido.modelo)

    def _empezar(self, tipo: str) -> None:
        with self._candado:
            if self.en_curso:
                raise OperacionEnCurso(self.en_curso)       # BR-002
            self.en_curso = tipo

    # ------------------------------------------------------------------ operaciones (ya confirmadas)
    # FR-02-001, FR-02-002
    def resumir(self, preparacion: Preparacion) -> res.Resumen:
        """Pide el resumen. Si sale bien, sustituye al guardado; si no, el anterior se conserva."""
        f = self._activa()
        modelo = self._modelo(preparacion.modelo)
        self._empezar(RESUMIR)
        try:
            operacion = self.almacen.registrar_operacion(f.huella, RESUMIR, modelo.modelo, preparacion.estimacion.usd)
            with DocumentoPdf(f.ruta) as doc:
                r = res.resumir(modelo, doc)
            self.almacen.cerrar_operacion(operacion, r.usd)
            if r.ok:
                self.almacen.guardar_resumen(f.huella, texto=r.texto, modelo=r.modelo, tokens_entrada=r.tokens_entrada,
                                             tokens_salida=r.tokens_salida, usd=r.usd, palabras=r.palabras)
            return r
        finally:
            self.en_curso = ""
            self.refrescar()

    # FR-03-002, FR-03-004, FR-03-005, FR-06-003
    def traducir(self, preparacion: Preparacion, al_avanzar: Callable[[str], None] | None = None) -> tr.ResultadoTraduccion:
        f = self._activa()
        modelo = self._modelo(preparacion.modelo)
        self._empezar(TRADUCIR)
        try:
            with DocumentoPdf(f.ruta) as doc:
                self._traductor = self._nuevo_traductor(doc, modelo, al_avanzar)
                resultado = self._traductor.traducir(list(preparacion.paginas))
            if resultado.completa:
                self.exportar()                         # FR-03-007/CA1: al quedar completa
            return resultado
        finally:
            self.en_curso = ""
            self._traductor = None
            self.refrescar()

    # FR-03-004/CA2
    def cancelar(self) -> None:
        if self._traductor is not None:
            self._traductor.cancelar()

    # ------------------------------------------------------------------ pantalla
    # FR-04-006/CA1, FR-04-008/CA3 y CA5, FR-06-003/CA1, FR-03-002/CA2, BR-005
    def avisos_de(self, seccion: tr.VistaSeccion) -> list[str]:
        avisos = [seccion.aviso] if seccion.aviso else []
        avisos += list(seccion.avisos_de_pagina)
        if seccion.con_ocr:
            avisos.append(AVISO_OCR)
        if seccion.cifras_sin_respaldo:
            avisos.append("La descripción de una tabla menciona cifras que no están en la tabla: "
                          + ", ".join(seccion.cifras_sin_respaldo) + ".")
        return avisos

    @staticmethod
    def acciones_de(seccion: tr.VistaSeccion) -> list[str]:
        """Los botones propios de una sección según su estado."""
        if seccion.estado == alm.RECHAZADA:
            return ["Reintentar con otro modelo"]
        if seccion.estado == alm.FALLIDA:
            return ["Reintentar esta sección"]
        return []

    # ------------------------------------------------------------------ voz
    def _decir(self, texto: str) -> tts.Audio:
        f = self._activa()
        return tts.sintetizar(texto, dir_audio=self._dir_audio, motor=self.prefs.motor_voz, voz=self.prefs.voz,
                              velocidad=self.prefs.velocidad_voz, volumen=self.prefs.volumen_voz,
                              confidencial=f.confidencial, motores=self._motores_voz)

    # FR-05-001
    def audio_del_resumen(self) -> tts.Audio:
        f = self._activa()
        if f.resumen is None:
            raise SinDocumento("El documento no tiene resumen")
        return self._decir(voz_texto.resumen_para_voz(f.resumen["texto"]))

    # FR-05-002, FR-03-006
    def secciones_para_voz(self) -> list[tuple[int, str]]:
        """(orden, texto para voz) de las secciones que ya se pueden leer, en orden."""
        return voz_texto.documento_para_voz(self.refrescar().secciones)

    # FR-05-002, FR-04-006/CA2
    def audio_de_seccion(self, orden: int) -> tts.Audio | None:
        """El audio de una sección; `None` si todavía no tiene texto (FR-03-006/CA2)."""
        texto = dict(self.secciones_para_voz()).get(orden)
        return self._decir(texto) if texto else None

    # ------------------------------------------------------------------ consumo y estado (T-22)
    # FR-06-004
    def texto_de_consumo(self) -> str:
        """Tokens y coste reales del documento activo, junto a lo estimado. Vacío si no se ha gastado nada."""
        c = self.almacen.consumo(self._activa().huella)
        if not (c["tokens_entrada"] or c["tokens_salida"]):
            return ""
        return (f"Consumo real: {c['tokens_entrada']} tokens de entrada · {c['tokens_salida']} de salida · "
                f"${c['usd']:.2f} USD (estimado: ${c['estimado_usd']:.2f} USD)")

    # FR-06-005
    def estado_de(self, biblioteca: Biblioteca, documento: Documento) -> str:
        return texto_de_estado(self.almacen.estado_por_item(biblioteca.prefijo, documento.clave))

    # ------------------------------------------------------------------ copia legible (T-24)
    # FR-03-007
    def exportar(self) -> Path | None:
        from zoteroreader import exportar as exp
        f = self._activa()
        return exp.exportar(self.almacen, f.huella, f.documento.titulo, self._dir_exportado)

    # ------------------------------------------------------------------ nota en Zotero (T-23)
    # FR-02-003/CA3
    def ya_tiene_nota(self) -> bool:
        return bool(self.almacen.notas(self._activa().huella))

    # FR-02-003, BR-001, NFR-002
    def guardar_nota(self) -> str:
        """Crea en Zotero una nota hija con el resumen y la marca F-03. Devuelve la clave de la nota.

        La pantalla ya pidió la confirmación (y la segunda, si ya existía una nota). Si Zotero
        rechaza la escritura lanza `NotaNoGuardada` (M-15); el resumen sigue guardado aquí.
        """
        from zoteroreader.zotero_local import ErrorZotero, EscrituraRechazada
        f = self._activa()
        if not f.puede_guardar_nota:
            raise SinDocumento("No hay un resumen o un documento al que colgar la nota")
        html = nota_html(f.resumen["texto"], f.marca_del_resumen)
        try:
            clave = self.prefs.get_clave_zotero()
            for intento in (1, 2):
                if not clave:
                    clave = self.zotero.autorizar(espera_s=ESPERA_DEL_PERMISO_S)
                    self.prefs.set_clave_zotero(clave)
                    self.prefs.guardar()
                try:
                    nota = self.zotero.crear_nota_hija(f.biblioteca, f.documento.clave, html, clave)
                    break
                except EscrituraRechazada:
                    if intento == 2:
                        raise
                    clave = ""                          # la clave guardada ya no vale: se pide otra, una vez
        except ErrorZotero as e:
            raise NotaNoGuardada(textos.TEXTOS["M-15"]) from e
        self.almacen.registrar_nota(f.huella, nota)
        return nota

    # ------------------------------------------------------------------ releer en alta resolución (T-25)
    # FR-04-007
    def preparar_relectura(self, pagina: int) -> Preparacion:
        f = self._activa()
        if self.en_curso:
            raise OperacionEnCurso(self.en_curso)
        if not 1 <= pagina <= f.paginas:
            raise SinDocumento(f"El documento no tiene la página {pagina}")
        elegido = self._modelo()
        estimacion = mod.estimar_traduccion(elegido.modelo, 1)
        return Preparacion("releer", estimacion, textos.TEXTOS["M-14"] if f.confidencial else "", (pagina,), elegido.modelo)

    # FR-04-007/CA1
    def releer(self, preparacion: Preparacion) -> bool:
        """Vuelve a leer una página con su imagen en alta resolución. Si sale bien, sustituye su
        traducción y se vuelven a verificar las cifras de su sección. Devuelve si se sustituyó."""
        f = self._activa()
        modelo = self._modelo(preparacion.modelo)
        self._empezar("releer")
        try:
            with DocumentoPdf(f.ruta) as doc:
                return self._nuevo_traductor(doc, modelo).releer_pagina(preparacion.paginas[0])
        finally:
            self.en_curso = ""
            self.refrescar()


class NotaNoGuardada(Exception):
    """Zotero no aceptó la nota (M-15)."""


# FR-02-003/CA1: la nota lleva el resumen y la marca F-03. Todo el texto va escapado.
def nota_html(resumen: str, marca: str) -> str:
    import html
    bloques = ["<h2>Resumen de ZoteroReader</h2>"]
    for parrafo in resumen.split("\n"):
        parrafo = parrafo.strip()
        if not parrafo:
            continue
        if parrafo.startswith("#"):
            bloques.append(f"<h3>{html.escape(parrafo.lstrip('# ').strip())}</h3>")
        else:
            bloques.append(f"<p>{html.escape(parrafo)}</p>")
    bloques.append(f"<hr><p><i>{html.escape(marca)}</i></p>")
    return "".join(bloques)
