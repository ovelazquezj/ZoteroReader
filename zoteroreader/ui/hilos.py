"""Hilos de trabajo: la pantalla nunca espera al modelo, a Zotero ni a la voz (DD-012)."""

from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QObject, QThread, Signal


class Tarea(QThread):
    """Corre una función fuera del hilo de la pantalla y avisa del resultado, del fallo o del avance."""

    terminada = Signal(object)
    fallida = Signal(object)
    avance = Signal(str)

    def __init__(self, funcion: Callable[..., Any], *argumentos: Any, con_avance: bool = False, padre: QObject | None = None):
        super().__init__(padre)
        self._funcion, self._argumentos, self._con_avance = funcion, argumentos, con_avance

    def run(self) -> None:
        try:
            if self._con_avance:
                resultado = self._funcion(*self._argumentos, self.avance.emit)
            else:
                resultado = self._funcion(*self._argumentos)
        except Exception as error:      # el fallo se enseña en pantalla con su mensaje; no tumba la aplicación
            self.fallida.emit(error)
        else:
            self.terminada.emit(resultado)


class Lanzador(QObject):
    """Mantiene vivas las tareas en curso y conecta sus avisos."""

    def __init__(self, padre: QObject | None = None):
        super().__init__(padre)
        self._vivas: set[Tarea] = set()

    def lanzar(self, funcion: Callable[..., Any], *argumentos: Any, al_terminar: Callable[[Any], None] | None = None,
               al_fallar: Callable[[Exception], None] | None = None, al_avanzar: Callable[[str], None] | None = None) -> Tarea:
        tarea = Tarea(funcion, *argumentos, con_avance=al_avanzar is not None, padre=self)
        self._vivas.add(tarea)
        if al_terminar:
            tarea.terminada.connect(al_terminar)
        if al_fallar:
            tarea.fallida.connect(al_fallar)
        if al_avanzar:
            tarea.avance.connect(al_avanzar)
        tarea.finished.connect(lambda: self._vivas.discard(tarea))
        tarea.start()
        return tarea

    def esperar(self, ms: int = 30000) -> None:
        """Espera a que terminen las tareas en curso (al cerrar la ventana y en las pruebas)."""
        for tarea in list(self._vivas):
            tarea.wait(ms)
