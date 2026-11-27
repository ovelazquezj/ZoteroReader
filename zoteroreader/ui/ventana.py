"""La ventana de ZoteroReader: bibliotecas, documentos y lector (SDD-01 §1, DD-012).

Todo texto que viene de Zotero, del PDF o del modelo se muestra como texto plano (NFR-005): nunca
se interpreta como HTML. Las llamadas a Zotero, al modelo y a la voz corren en hilos de trabajo.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QHBoxLayout, QInputDialog, QLabel, QMainWindow, QPlainTextEdit,
                               QPushButton, QSplitter, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from zoteroreader import modelo as mod
from zoteroreader import textos, tts
from zoteroreader.config import CONFIG
from zoteroreader.ui import dialogos, lectura
from zoteroreader.ui.hilos import Lanzador
from zoteroreader.ui.sesion import RESUMIR, TRADUCIR, Ficha, Sesion, mensaje_de_error

ROL = Qt.ItemDataRole.UserRole
AVISO_PERMISO_DE_ZOTERO = ("Guardando la nota… Si es la primera vez, Zotero abre una ventana llamada "
                           "\"Local API Authorization\": apruébala allí. Espero hasta 2 minutos; mientras, puedes seguir trabajando.")
MUESTRA_DE_VOZ = "Esta es una muestra de la voz elegida para leer tus documentos."
MARCA_PDF, MARCA_CONFIDENCIAL = "PDF", "Confidencial"


# FR-01-003: la ficha del documento activo, como texto plano.
def texto_de_ficha(ficha: Ficha) -> str:
    d = ficha.documento
    lineas = [d.titulo or "(sin título)"]
    if d.autores:
        lineas.append(", ".join(d.autores))
    datos = " · ".join(x for x in (d.anio, d.publicacion) if x)
    if datos:
        lineas.append(datos)
    if ficha.procesable:
        lineas.append(f"{ficha.paginas} páginas" + (" · Confidencial" if ficha.confidencial else ""))
    return "\n".join(lineas)


# FR-02-001/CA1 y CA4, FR-03-002/CA1, FR-04-006/CA1, BR-005: lo que se lee en pantalla.
def texto_de_contenido(sesion: Sesion, ficha: Ficha) -> str:
    bloques = []
    if ficha.resumen:
        cabecera = "RESUMEN"
        if ficha.resumen["palabras"] > CONFIG["resumen_tolerancia"]:
            cabecera += f" ({ficha.resumen['palabras']} palabras)"
        bloques.append(f"{cabecera}\n{ficha.marca_del_resumen}\n\n{ficha.resumen['texto']}")
    for s in ficha.secciones:
        if not s.texto and not s.aviso:
            continue
        partes = [f"SECCIÓN {s.orden}: {s.titulo}"] + sesion.avisos_de(s)
        if s.marca:
            partes.append(s.marca)
        bloques.append("\n".join(partes) + ("\n\n" + s.texto if s.texto else ""))
    return ("\n\n" + "─" * 40 + "\n\n").join(bloques)


class SalidaQt:
    """El reproductor multimedia de Qt, con la forma que espera `lectura.Lector`."""

    def __init__(self, padre: QWidget):
        self._reproductor = QMediaPlayer(padre)
        self._audio = QAudioOutput(padre)
        self._reproductor.setAudioOutput(self._audio)
        self.al_terminar = lambda: None
        self._reproductor.mediaStatusChanged.connect(
            lambda estado: estado == QMediaPlayer.MediaStatus.EndOfMedia and self.al_terminar())

    def volumen(self, porcentaje: int) -> None:
        self._audio.setVolume(max(0, min(100, porcentaje)) / 100)

    def reproducir(self, ruta: Path) -> None:
        self._reproductor.setSource(QUrl.fromLocalFile(str(ruta)))
        self._reproductor.play()

    def pausar(self) -> None:
        self._reproductor.pause()

    def reanudar(self) -> None:
        self._reproductor.play()

    def detener(self) -> None:
        self._reproductor.stop()
        self._reproductor.setSource(QUrl())


def _etiqueta(texto: str = "") -> QLabel:
    etiqueta = QLabel(texto)
    etiqueta.setTextFormat(Qt.TextFormat.PlainText)             # NFR-005
    etiqueta.setWordWrap(True)
    etiqueta.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return etiqueta


class Ventana(QMainWindow):
    def __init__(self, sesion: Sesion, *, salida=None, confirmar=dialogos.confirmar_operacion, preguntar=dialogos.preguntar):
        super().__init__()
        self.sesion = sesion
        self._confirmar, self._preguntar = confirmar, preguntar
        self.hilos = Lanzador(self)
        self._operando = ""                 # operación lanzada desde esta ventana y aún sin terminar
        self._guardando_nota = False
        self._abriendo = False
        self._por_abrir = None
        self.setWindowTitle("ZoteroReader")
        self.resize(1180, 720)

        # --- zona 1: bibliotecas
        self.arbol = QTreeWidget()
        self.arbol.setHeaderLabel("Bibliotecas")
        self.arbol.currentItemChanged.connect(lambda *_: self._listar())
        self.aviso_zotero = _etiqueta()
        self.boton_reintentar = QPushButton("Reintentar")
        self.boton_reintentar.clicked.connect(self.conectar)
        self.boton_configuracion = QPushButton("Configuración")
        self.boton_configuracion.clicked.connect(self.abrir_configuracion)
        zona1 = self._columna(self.arbol, self.aviso_zotero, self.boton_reintentar, self.boton_configuracion)

        # --- zona 2: documentos
        self.casilla_subcolecciones = QCheckBox("Incluir subcolecciones")
        self.casilla_subcolecciones.setChecked(sesion.incluir_subcolecciones)       # FR-01-002/CA5
        self.casilla_subcolecciones.toggled.connect(self._cambiar_subcolecciones)
        self.lista = QTreeWidget()
        self.lista.setRootIsDecorated(False)
        self.lista.setHeaderLabels(["Título", "Autores", "Año", "PDF", "Estado"])
        self.lista.currentItemChanged.connect(self._elegir)
        self.aviso_lista = _etiqueta()
        zona2 = self._columna(self.casilla_subcolecciones, self.lista, self.aviso_lista)

        # --- zona 3: lector
        self.ficha = _etiqueta()
        self.combo_pdf = QComboBox()
        self.combo_pdf.activated.connect(lambda i: self._elegir_pdf(i))
        self.casilla_confidencial = QCheckBox("Documento confidencial")
        self.casilla_confidencial.clicked.connect(self._marcar_confidencial)
        self.mensaje = _etiqueta()
        self.progreso = _etiqueta()
        self.boton_resumir = QPushButton("Resumir")
        self.boton_traducir = QPushButton("Traducir")
        self.boton_cancelar = QPushButton("Cancelar")
        self.boton_resumir.clicked.connect(lambda: self.operar(RESUMIR))
        self.boton_traducir.clicked.connect(lambda: self.operar(TRADUCIR))
        self.boton_cancelar.clicked.connect(self.sesion.cancelar)
        self.combo_seccion = QComboBox()
        self.combo_seccion.currentIndexChanged.connect(lambda *_: self._actualizar_botones())
        self.boton_seccion = QPushButton("Reintentar esta sección")
        self.boton_seccion.clicked.connect(self.reintentar_seccion)
        self.boton_escuchar_resumen = QPushButton("Escuchar el resumen")
        self.boton_escuchar = QPushButton("Escuchar")
        self.boton_pausa = QPushButton("Pausar")
        self.boton_detener = QPushButton("Detener")
        self.boton_anterior = QPushButton("Sección anterior")
        self.boton_siguiente = QPushButton("Siguiente sección")
        self.estado_voz = _etiqueta()
        self.consumo = _etiqueta()
        self.boton_nota = QPushButton("Guardar como nota en Zotero")
        self.boton_nota.clicked.connect(self.guardar_nota)
        self.boton_releer = QPushButton("Releer en alta resolución")
        self.boton_releer.clicked.connect(self.releer)
        self.contenido = QPlainTextEdit()                       # NFR-005: texto plano, sin HTML
        self.contenido.setReadOnly(True)
        # Hallazgo del cliente (2026-11-26): con las filas largas la zona del lector no cabía en su
        # pantalla y la mitad de los botones y avisos quedaba fuera. Ahora: pocas piezas por fila,
        # los avisos en su propia línea y la zona puede estrecharse.
        self.combo_seccion.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.combo_seccion.setMinimumContentsLength(18)
        self.combo_pdf.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.combo_pdf.setMinimumContentsLength(18)
        self.fila_operaciones = self._fila(self.boton_resumir, self.boton_traducir, self.boton_cancelar)
        self.fila_seccion = self._fila(_etiqueta("Sección:"), self.combo_seccion, self.boton_seccion)
        self.fila_extras = self._fila(self.boton_releer, self.boton_nota)
        self.fila_voz = self._fila(self.boton_escuchar_resumen, self.boton_escuchar, self.boton_pausa, self.boton_detener)
        self.fila_navegar = self._fila(self.boton_anterior, self.boton_siguiente)
        zona3 = self._columna(self.ficha, self._fila(self.combo_pdf, self.casilla_confidencial), self.mensaje,
                              self.fila_operaciones, self.progreso, self.fila_seccion, self.fila_extras, self.fila_voz,
                              self.fila_navegar, self.estado_voz, self.consumo, self.contenido)
        zona3.layout().setStretchFactor(self.contenido, 1)
        for pieza in (zona1, zona2, zona3):
            pieza.setMinimumWidth(180)

        division = QSplitter()
        for zona, ancho in ((zona1, 260), (zona2, 420), (zona3, 600)):
            division.addWidget(zona)
        division.setSizes([240, 380, 660])
        division.setChildrenCollapsible(False)
        self.lista.setColumnWidth(0, 190)
        self.lista.setColumnWidth(1, 90)
        self.lista.setColumnWidth(2, 45)
        self.lista.setColumnWidth(3, 40)
        self.setCentralWidget(division)

        # --- lectura
        self.salida = salida or SalidaQt(self)
        self.salida.al_terminar = lambda: self.lector.pista_terminada()
        self.lector = lectura.Lector(self.salida, self._pedir_audio, ordenes=self._ordenes_legibles,
                                     total_de_secciones=lambda: len(self.sesion.ficha.secciones) if self.sesion.ficha else 0,
                                     al_cambiar=self._actualizar_botones)
        self.boton_escuchar_resumen.clicked.connect(self.lector.escuchar_resumen)
        self.boton_escuchar.clicked.connect(lambda: self.lector.escuchar())
        self.boton_pausa.clicked.connect(self._pausar_o_reanudar)
        self.boton_detener.clicked.connect(self.lector.detener)
        self.boton_anterior.clicked.connect(self.lector.anterior)
        self.boton_siguiente.clicked.connect(self.lector.siguiente)
        self._mostrar_ficha()

    @staticmethod
    def _columna(*piezas) -> QWidget:
        zona = QWidget()
        caja = QVBoxLayout(zona)
        for pieza in piezas:
            caja.addWidget(pieza) if isinstance(pieza, QWidget) else caja.addLayout(pieza)
        return zona

    @staticmethod
    def _fila(*piezas) -> QWidget:
        zona = QWidget()
        caja = QHBoxLayout(zona)
        caja.setContentsMargins(0, 0, 0, 0)
        for pieza in piezas:
            caja.addWidget(pieza)
        caja.addStretch(1)
        return zona

    # ------------------------------------------------------------------ Zotero
    # FR-01-001
    def conectar(self) -> None:
        """Abre Zotero si hace falta y llena el árbol. Si falla, M-01 o M-02 y el botón "Reintentar"."""
        self.aviso_zotero.setText("Conectando con Zotero…")
        self.boton_reintentar.setEnabled(False)

        def cargar():
            self.sesion.conectar()
            return self.sesion.arbol()

        self.hilos.lanzar(cargar, al_terminar=self._llenar_arbol, al_fallar=self._sin_zotero)

    def _sin_zotero(self, error: Exception) -> None:
        self.arbol.clear()
        self.lista.clear()
        self.aviso_zotero.setText(mensaje_de_error(error))
        self.boton_reintentar.setEnabled(True)

    def _llenar_arbol(self, bibliotecas) -> None:
        self.arbol.clear()
        self.aviso_zotero.setText("")
        self.boton_reintentar.setEnabled(True)

        def colgar(padre, biblioteca, colecciones):
            for coleccion in colecciones:
                nodo = QTreeWidgetItem(padre, [coleccion.nombre])
                nodo.setData(0, ROL, (biblioteca, coleccion))
                colgar(nodo, biblioteca, coleccion.hijas)

        for biblioteca, colecciones in bibliotecas:
            raiz = QTreeWidgetItem(self.arbol, [biblioteca.nombre])
            colgar(raiz, biblioteca, colecciones)
            raiz.setExpanded(True)

    def _cambiar_subcolecciones(self, marcada: bool) -> None:
        self.sesion.incluir_subcolecciones = marcada
        self._listar()

    # FR-01-002
    def _listar(self) -> None:
        nodo = self.arbol.currentItem()
        dato = nodo.data(0, ROL) if nodo else None
        if not dato:
            return
        self.aviso_lista.setText("Leyendo la colección…")
        self.hilos.lanzar(self.sesion.listar, *dato, al_terminar=lambda filas: self._llenar_lista(dato[0], filas),
                          al_fallar=lambda e: self.aviso_lista.setText(mensaje_de_error(e)))

    def _llenar_lista(self, biblioteca, filas) -> None:
        self.lista.blockSignals(True)
        self.lista.clear()
        for fila in filas:
            d = fila.documento
            estado = " · ".join(x for x in (MARCA_CONFIDENCIAL if fila.confidencial else "", fila.estado) if x)
            item = QTreeWidgetItem(self.lista, [d.titulo, ", ".join(d.autores), d.anio, MARCA_PDF if d.tiene_pdf else "", estado])
            item.setData(0, ROL, (biblioteca, d))
        self.lista.blockSignals(False)
        self.aviso_lista.setText("" if filas else textos.TEXTOS["M-11"])        # FR-01-002/CA2

    # ------------------------------------------------------------------ documento activo
    # FR-01-003
    def _elegir(self, actual, anterior) -> None:
        dato = actual.data(0, ROL) if actual else None
        if not dato:
            return
        if self.sesion.hay_traduccion_en_curso():               # FR-01-003/CA3
            if not self._preguntar(self, "Cambiar de documento",
                                   "Hay una traducción en curso. Si cambias de documento se cancela; las secciones "
                                   "ya terminadas se conservan. ¿Cambiar?", "Cambiar"):
                self.lista.blockSignals(True)
                self.lista.setCurrentItem(anterior)
                self.lista.blockSignals(False)
                return
        self.lector.detener()
        self._abrir(dato[0], dato[1], 0)

    def _elegir_pdf(self, indice: int) -> None:                 # FR-01-003/CA4
        f = self.sesion.ficha
        if f is not None:
            self.lector.detener()
            self._abrir(f.biblioteca, f.documento, indice)

    # Los documentos se abren de uno en uno. Si llegan varios clics seguidos, solo se abre el último:
    # así lo que se ve es siempre lo último que se eligió, y nunca hay dos lecturas de PDF a la vez.
    def _abrir(self, biblioteca, documento, indice: int) -> None:
        self._por_abrir = (biblioteca, documento, indice)
        self.mensaje.setText("Abriendo el documento…")
        if not self._abriendo:
            self._abrir_el_siguiente()

    def _abrir_el_siguiente(self) -> None:
        pedido, self._por_abrir = self._por_abrir, None
        if pedido is None:
            return
        self._abriendo = True
        self._actualizar_botones()
        self.hilos.lanzar(self.sesion.elegir, *pedido, al_terminar=lambda _f: self._abierto(None), al_fallar=self._abierto)

    def _abierto(self, error: Exception | None) -> None:
        self._abriendo = False
        if self._por_abrir is not None:
            self._abrir_el_siguiente()
            return
        self._mostrar_ficha()
        if error is not None:
            self.mensaje.setText(mensaje_de_error(error))

    def _marcar_confidencial(self, marcada: bool) -> None:      # FR-07-004
        self.sesion.marcar_confidencial(marcada)
        self._mostrar_ficha()
        self._listar()

    def _mostrar_ficha(self) -> None:
        f = self.sesion.ficha
        self.ficha.setText(texto_de_ficha(f) if f else "Elige una colección y un documento.")
        self.mensaje.setText(f.mensaje if f else "")
        self.combo_pdf.blockSignals(True)
        self.combo_pdf.clear()
        if f and len(f.documento.pdfs) > 1:
            self.combo_pdf.addItems([p.nombre for p in f.documento.pdfs])
            self.combo_pdf.setCurrentIndex(f.documento.pdfs.index(f.pdf) if f.pdf in f.documento.pdfs else 0)
        self.combo_pdf.setVisible(self.combo_pdf.count() > 1)
        self.combo_pdf.blockSignals(False)
        self.casilla_confidencial.setChecked(bool(f and f.confidencial))
        self._mostrar_contenido()

    def _mostrar_contenido(self) -> None:
        f = self.sesion.ficha
        barra = self.contenido.verticalScrollBar().value()
        self.contenido.setPlainText(texto_de_contenido(self.sesion, f) if f and f.procesable else "")
        self.consumo.setText(self.sesion.texto_de_consumo() if f and f.procesable else "")      # FR-06-004
        self.contenido.verticalScrollBar().setValue(barra)
        elegido = self.combo_seccion.currentData()
        self.combo_seccion.blockSignals(True)
        self.combo_seccion.clear()
        for s in (f.secciones if f else []):
            self.combo_seccion.addItem(f"{s.orden}. {s.titulo}", s.orden)
        if elegido is not None:
            self.combo_seccion.setCurrentIndex(max(0, self.combo_seccion.findData(elegido)))
        self.combo_seccion.blockSignals(False)
        self._actualizar_botones()

    def _seccion_elegida(self):
        f = self.sesion.ficha
        orden = self.combo_seccion.currentData()
        return next((s for s in f.secciones if s.orden == orden), None) if f else None

    # FR-01-003/CA1 y CA2, FR-05-001/CA2, FR-05-002/CA3, FR-05-003
    def _actualizar_botones(self) -> None:
        f = self.sesion.ficha
        libre = not self.sesion.en_curso and not self._operando and not self._abriendo
        procesable = bool(f and f.procesable)
        self.boton_resumir.setEnabled(procesable and libre)
        self.boton_resumir.setText("Resumir de nuevo" if f and f.resumen else "Resumir")        # FR-02-002/CA2
        self.boton_traducir.setEnabled(procesable and libre)
        self.boton_cancelar.setEnabled(TRADUCIR in (self.sesion.en_curso, self._operando))
        self.casilla_confidencial.setEnabled(procesable and libre)
        seccion = self._seccion_elegida()
        acciones = self.sesion.acciones_de(seccion) if seccion else []
        self.boton_seccion.setText(acciones[0] if acciones else "Reintentar esta sección")
        self.boton_seccion.setEnabled(bool(acciones) and libre)
        self.boton_releer.setEnabled(bool(seccion and seccion.texto) and libre)                 # FR-04-007
        self.boton_nota.setEnabled(bool(f and f.procesable and f.puede_guardar_nota) and libre  # FR-02-003/CA2 y CA5
                                   and not self._guardando_nota)
        estado = self.lector.estado
        sonando = estado in (lectura.LEYENDO, lectura.PAUSADA, lectura.ESPERANDO, lectura.SINTETIZANDO)
        self.boton_escuchar_resumen.setEnabled(bool(f and f.procesable and f.puede_escuchar_resumen) and not sonando)
        self.boton_escuchar.setEnabled(bool(f and f.procesable and f.puede_escuchar) and not sonando)
        self.boton_pausa.setEnabled(estado in (lectura.LEYENDO, lectura.PAUSADA))
        self.boton_pausa.setText("Reanudar" if estado == lectura.PAUSADA else "Pausar")
        self.boton_detener.setEnabled(sonando)
        en_documento = sonando and self.lector.actual not in (None, lectura.RESUMEN)
        self.boton_anterior.setEnabled(en_documento)
        self.boton_siguiente.setEnabled(en_documento)
        nombres = {lectura.SINTETIZANDO: "Generando la voz…", lectura.LEYENDO: "Leyendo", lectura.PAUSADA: "En pausa",
                   lectura.ESPERANDO: "", lectura.DETENIDA: ""}
        self.estado_voz.setText(" · ".join(x for x in (nombres[estado], self.lector.aviso) if x))

    # ------------------------------------------------------------------ operaciones
    # FR-06-001, FR-07-004/CA1, BR-004
    def operar(self, tipo: str, *, seccion: int | None = None, modelo: str | None = None) -> None:
        self._operando = tipo                                   # deshabilita los botones desde ya
        self.mensaje.setText("")
        self.progreso.setText("Preparando la estimación…")
        self._actualizar_botones()
        self.hilos.lanzar(lambda: self.sesion.preparar(tipo, seccion=seccion, modelo=modelo),
                          al_terminar=lambda preparacion: self._confirmar_y_lanzar(tipo, preparacion),
                          al_fallar=self._tras_fallo)             # sin clave: M-06, y ninguna petición

    def _confirmar_y_lanzar(self, tipo: str, preparacion) -> None:
        self._operando = ""
        self.progreso.setText("")
        self._actualizar_botones()
        if tipo == TRADUCIR and not preparacion.paginas:
            self.progreso.setText("La traducción ya está completa.")
            return
        if not self._confirmar(self, preparacion):              # Cancelar: 0 peticiones, nada guardado
            return
        self.mensaje.setText("")
        if tipo == RESUMIR:
            self.progreso.setText("Resumiendo…")
            self.hilos.lanzar(self.sesion.resumir, preparacion, al_terminar=self._tras_resumir, al_fallar=self._tras_fallo)
        else:
            self.hilos.lanzar(self.sesion.traducir, preparacion, al_terminar=self._tras_traducir, al_fallar=self._tras_fallo,
                              al_avanzar=self._avance)
        self._operando = tipo                                   # deshabilita los botones desde ya
        self._actualizar_botones()

    def _avance(self, texto: str) -> None:                      # FR-03-004/CA1
        self.progreso.setText(texto)
        if self.sesion.ficha and self.sesion.ficha.procesable:
            self.sesion.refrescar()
            self._mostrar_contenido()
        self.lector.seccion_lista()                             # FR-03-006/CA2

    def _tras_resumir(self, resumen) -> None:
        self._operando = ""
        self.progreso.setText("")
        self._listar_sin_perder_seleccion()
        if not resumen.ok:
            self.mensaje.setText(textos.TEXTOS["M-07" if resumen.estado == mod.RECHAZADA else "M-08"])
        self._mostrar_ficha()

    def _tras_traducir(self, resultado) -> None:
        self._operando = ""
        self.progreso.setText("Traducción cancelada." if resultado.cancelada else
                              "Traducción completa." if resultado.completa else "Traducción terminada con secciones por revisar.")
        self._mostrar_ficha()
        self.lector.seccion_lista()
        self._listar_sin_perder_seleccion()

    def _tras_fallo(self, error: Exception) -> None:
        self._operando = ""
        self.progreso.setText("")
        self._mostrar_ficha()
        self.mensaje.setText(mensaje_de_error(error))       # después de refrescar la ficha, para que no se borre

    # FR-06-005: la fila del documento activo refleja lo recién guardado.
    def _listar_sin_perder_seleccion(self) -> None:
        f = self.sesion.ficha
        for i in range(self.lista.topLevelItemCount()):
            item = self.lista.topLevelItem(i)
            dato = item.data(0, ROL)
            if f and dato and dato[1].clave == f.documento.clave:
                estado = self.sesion.estado_de(*dato)
                item.setText(4, " · ".join(x for x in (MARCA_CONFIDENCIAL if f.confidencial else "", estado) if x))

    # FR-03-002/CA2, FR-06-003/CA1 y CA2
    def reintentar_seccion(self) -> None:
        seccion = self._seccion_elegida()
        if seccion is None:
            return
        modelo = None
        if self.sesion.acciones_de(seccion) == ["Reintentar con otro modelo"]:
            otros = [m for m in CONFIG["precios_usd_por_mtok"] if m != self.sesion.prefs.modelo]
            modelo, aceptado = QInputDialog.getItem(self, "Reintentar con otro modelo", "Modelo:", otros, 0, False)
            if not aceptado:
                return
        self.operar(TRADUCIR, seccion=seccion.orden, modelo=modelo)

    # FR-02-003
    def guardar_nota(self) -> None:
        if not self._preguntar(self, "Guardar como nota en Zotero",
                               "Se creará en Zotero una nota nueva con el resumen, bajo este documento. "
                               "No se modifica nada más de tu biblioteca. ¿Guardar?", "Guardar"):
            return
        if self.sesion.ya_tiene_nota() and not self._preguntar(          # FR-02-003/CA3
                self, "Guardar como nota en Zotero",
                "Ya existe una nota de ZoteroReader para este documento. ¿Crear otra? La anterior no se toca.", "Crear otra"):
            return
        # Guardar la nota no bloquea nada más: la primera vez Zotero espera el permiso del
        # investigador en una ventana suya, y eso puede tardar (hallazgo del cliente, 2026-11-26).
        self.mensaje.setText(AVISO_PERMISO_DE_ZOTERO)
        self._guardando_nota = True
        self._actualizar_botones()
        self.hilos.lanzar(self.sesion.guardar_nota, al_terminar=lambda _clave: self._tras_nota("Nota guardada en Zotero."),
                          al_fallar=lambda e: self._tras_nota(mensaje_de_error(e)))

    def _tras_nota(self, texto: str) -> None:
        self._guardando_nota = False
        self.mensaje.setText(texto)
        self._actualizar_botones()

    # FR-04-007
    def releer(self, pagina: int | None = None) -> None:
        seccion = self._seccion_elegida()
        if seccion is None:
            return
        if not pagina:
            pagina = seccion.paginas[0]
            if len(seccion.paginas) > 1:
                pagina, aceptado = QInputDialog.getInt(self, "Releer en alta resolución", "Página del documento:",
                                                     seccion.paginas[0], seccion.paginas[0], seccion.paginas[-1])
                if not aceptado:
                    return
        try:
            preparacion = self.sesion.preparar_relectura(pagina)
        except Exception as error:
            self.mensaje.setText(mensaje_de_error(error))
            return
        if not self._confirmar(self, preparacion):              # FR-04-007/CA2: 0 peticiones, se conserva lo anterior
            return
        self.progreso.setText(f"Releyendo la página {pagina}…")
        self._operando = "releer"
        self._actualizar_botones()
        self.hilos.lanzar(self.sesion.releer, preparacion, al_terminar=self._tras_releer, al_fallar=self._tras_fallo)

    def _tras_releer(self, sustituida: bool) -> None:
        self._operando = ""
        self.progreso.setText("Página releída." if sustituida else "No se pudo releer: se conserva la versión anterior.")
        self._mostrar_ficha()

    # ------------------------------------------------------------------ voz
    def _ordenes_legibles(self) -> list[int]:
        f = self.sesion.ficha
        return [s.orden for s in f.secciones if s.texto] if f else []

    def _pedir_audio(self, orden: int, al_tener) -> None:
        funcion = self.sesion.audio_del_resumen if orden == lectura.RESUMEN else (lambda: self.sesion.audio_de_seccion(orden))
        self.hilos.lanzar(funcion, al_terminar=al_tener, al_fallar=al_tener)

    def _pausar_o_reanudar(self) -> None:
        self.lector.reanudar() if self.lector.estado == lectura.PAUSADA else self.lector.pausar()

    # ------------------------------------------------------------------ configuración
    def abrir_configuracion(self) -> None:
        dialogo = dialogos.Configuracion(self.sesion.prefs, probar_voz=self._probar_voz, padre=self)
        dialogo.exec()
        self._actualizar_botones()

    # FR-07-003/CA2
    def _probar_voz(self, voz: str) -> None:
        def muestra():
            return tts.sintetizar(MUESTRA_DE_VOZ, voz=voz, velocidad=self.sesion.prefs.velocidad_voz)

        self.hilos.lanzar(muestra, al_terminar=lambda audio: self.salida.reproducir(audio.ruta),
                          al_fallar=lambda e: self.estado_voz.setText(mensaje_de_error(e)))

    def closeEvent(self, evento) -> None:
        self.sesion.cancelar()
        self.lector.detener()
        self.hilos.esperar()
        super().closeEvent(evento)
