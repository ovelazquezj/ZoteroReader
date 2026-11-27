"""Diálogos: confirmaciones antes de gastar y Configuración (FR-06-001, FR-07-001 a FR-07-004)."""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                               QMessageBox, QPushButton, QVBoxLayout, QWidget)

from zoteroreader import modelo as mod
from zoteroreader import tts
from zoteroreader.config import CONFIG, Preferencias
from zoteroreader.ui.sesion import Preparacion

TITULOS = {"resumir": "Resumir", "traducir": "Traducir", "releer": "Releer en alta resolución"}


def _caja(padre: QWidget | None, titulo: str, texto: str, aceptar: str, cancelar: str = "Cancelar") -> QMessageBox:
    caja = QMessageBox(padre)
    caja.setWindowTitle(titulo)
    caja.setTextFormat(Qt.TextFormat.PlainText)         # NFR-005
    caja.setText(texto)
    caja.addButton(aceptar, QMessageBox.ButtonRole.AcceptRole)
    caja.setDefaultButton(caja.addButton(cancelar, QMessageBox.ButtonRole.RejectRole))
    return caja


def preguntar(padre: QWidget | None, titulo: str, texto: str, aceptar: str = "Continuar") -> bool:
    caja = _caja(padre, titulo, texto, aceptar)
    caja.exec()
    return caja.buttonRole(caja.clickedButton()) == QMessageBox.ButtonRole.AcceptRole


# FR-07-004/CA1 y FR-06-001/CA1 y CA2: primero M-14 si el documento es confidencial; después F-01.
def confirmar_operacion(padre: QWidget | None, preparacion: Preparacion,
                        preguntar_fn: Callable[[QWidget | None, str, str, str], bool] = preguntar) -> bool:
    titulo = TITULOS.get(preparacion.tipo, "Confirmar")
    if preparacion.aviso_confidencial and not preguntar_fn(padre, titulo, preparacion.aviso_confidencial, "Continuar"):
        return False
    return preguntar_fn(padre, titulo, preparacion.estimacion.texto(), "Confirmar")


# FR-07-001, FR-07-002, FR-07-003, FR-05-005/CA3
class Configuracion(QDialog):
    def __init__(self, preferencias: Preferencias, *, probar_clave: Callable[[str], bool] = mod.probar_clave,
                 probar_voz: Callable[[str], None] | None = None, padre: QWidget | None = None):
        super().__init__(padre)
        self.setWindowTitle("Configuración")
        self.prefs, self._probar_clave, self._probar_voz = preferencias, probar_clave, probar_voz

        self.clave = QLineEdit()
        self.clave.setEchoMode(QLineEdit.EchoMode.Password)
        # FR-07-001/CA3: la clave guardada nunca se carga en el campo; solo se indica que existe.
        self.clave.setPlaceholderText(f"Guardada ({preferencias.clave_para_mostrar()})" if preferencias.tiene_clave()
                                      else "Pega aquí tu clave de la API de Claude")
        self.boton_probar = QPushButton("Probar clave")
        self.boton_probar.clicked.connect(self.probar)
        self.estado_clave = QLabel("")
        self.estado_clave.setTextFormat(Qt.TextFormat.PlainText)

        self.modelo = QComboBox()
        self.modelo.setEditable(True)
        self.modelo.addItems(list(CONFIG["precios_usd_por_mtok"]))
        self.modelo.setCurrentText(preferencias.modelo)                 # FR-07-002/CA1: de fábrica, Haiku 5.5

        self.voz = QComboBox()
        for codigo, descripcion in tts.VOCES:                            # FR-07-003/CA1: solo español
            self.voz.addItem(f"{descripcion} ({codigo})", codigo)
        self.voz.setCurrentIndex(max(0, self.voz.findData(preferencias.voz)))
        self.boton_voz = QPushButton("Probar voz")
        self.boton_voz.clicked.connect(lambda: self._probar_voz and self._probar_voz(self.voz.currentData()))
        self.velocidad = QComboBox()
        for nombre, valor in tts.VELOCIDADES.items():
            self.velocidad.addItem(nombre, valor)
        self.velocidad.setCurrentIndex(max(0, self.velocidad.findData(preferencias.velocidad_voz)))

        fila_clave = QHBoxLayout()
        fila_clave.addWidget(self.clave)
        fila_clave.addWidget(self.boton_probar)
        fila_voz = QHBoxLayout()
        fila_voz.addWidget(self.voz)
        fila_voz.addWidget(self.boton_voz)
        formulario = QFormLayout()
        formulario.addRow("Clave de la API de Claude:", fila_clave)
        formulario.addRow("", self.estado_clave)
        formulario.addRow("Modelo:", self.modelo)
        formulario.addRow("Voz:", fila_voz)
        formulario.addRow("Velocidad de la voz:", self.velocidad)
        botones = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        botones.button(QDialogButtonBox.StandardButton.Save).setText("Guardar")
        botones.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        botones.accepted.connect(self.guardar)
        botones.rejected.connect(self.reject)
        caja = QVBoxLayout(self)
        caja.addLayout(formulario)
        caja.addWidget(botones)

    # FR-07-001/CA1 y CA2
    def probar(self) -> bool:
        clave = self.clave.text().strip()
        if not clave:
            self.estado_clave.setText("Escribe una clave para probarla.")
            return False
        try:
            guardada = self.prefs.probar_y_guardar_clave(clave, self._probar_clave)
        except RuntimeError as error:              # sin llavero del sistema (Linux): se explica, no se cae
            self.estado_clave.setText(str(error))
            return False
        if guardada:
            self.clave.clear()
            self.clave.setPlaceholderText(f"Guardada ({self.prefs.clave_para_mostrar()})")
            self.estado_clave.setText("La clave funciona y quedó guardada.")
            return True
        self.estado_clave.setText("La clave fue rechazada. No se guardó.")
        return False

    def guardar(self) -> None:
        if self.clave.text().strip() and not self.probar():
            return                                      # una clave sin probar o rechazada no se guarda
        self.prefs.modelo = self.modelo.currentText().strip() or CONFIG["modelo_fabrica"]
        self.prefs.voz = self.voz.currentData()
        self.prefs.velocidad_voz = self.velocidad.currentData()
        self.prefs.guardar()
        self.accept()
