"""La lectura en voz alta como máquina de estados, sin Qt (SDD-01 §2, FR-05-003, FR-05-005, FR-03-006).

    DETENIDA →(Escuchar)→ SINTETIZANDO → LEYENDO ⇄ PAUSADA
    LEYENDO →(fin de sección, la siguiente no está lista)→ ESPERANDO → LEYENDO
    cualquier estado →(Detener)→ DETENIDA

El `Lector` no sabe sintetizar ni sonar: pide el audio con `pedir_audio(orden, al_tener)` y lo
entrega a una `salida` con `reproducir(ruta)`, `pausar()`, `reanudar()` y `detener()`. La pantalla
pone el reproductor de Qt y los hilos; las pruebas, objetos simulados.
"""

from __future__ import annotations

from typing import Any, Callable

DETENIDA, SINTETIZANDO, LEYENDO, PAUSADA, ESPERANDO = "detenida", "sintetizando", "leyendo", "pausada", "esperando"
RESUMEN = 0             # "orden" reservado para el resumen
AVISO_ESPERANDO = "Esperando a que termine de traducirse la siguiente sección…"     # FR-03-006/CA2


class Lector:
    def __init__(self, salida: Any, pedir_audio: Callable[[int, Callable[[Any], None]], None], *,
                 ordenes: Callable[[], list[int]], total_de_secciones: Callable[[], int],
                 al_cambiar: Callable[[], None] | None = None):
        self._salida = salida
        self._pedir_audio = pedir_audio             # (orden, al_tener(audio | None | Exception))
        self._ordenes = ordenes                     # secciones que ya se pueden leer, en orden
        self._total = total_de_secciones            # cuántas secciones tendrá el documento
        self._al_cambiar = al_cambiar or (lambda: None)
        self.estado = DETENIDA
        self.actual: int | None = None              # orden de la sección que suena; RESUMEN para el resumen
        self.aviso = ""                             # M-12, M-10 o el aviso de espera
        self._turno = 0                             # descarta audios que llegan tras un Detener o un salto

    # FR-05-001
    def escuchar_resumen(self) -> None:
        self._empezar(RESUMEN)

    # FR-05-002/CA1, FR-03-006/CA1: empieza por la primera sección que ya esté lista.
    def escuchar(self, desde: int | None = None) -> None:
        ordenes = self._ordenes()
        if not ordenes:
            return
        self._empezar(desde if desde in ordenes else ordenes[0])

    # FR-05-003/CA1
    def pausar(self) -> None:
        if self.estado == LEYENDO:
            self._salida.pausar()
            self._cambiar(PAUSADA)

    # FR-05-003/CA1: sigue desde el punto donde se pausó.
    def reanudar(self) -> None:
        if self.estado == PAUSADA:
            self._salida.reanudar()
            self._cambiar(LEYENDO)

    # FR-05-003/CA2
    def detener(self) -> None:
        self._turno += 1
        self._salida.detener()
        self.actual, self.aviso = None, ""
        self._cambiar(DETENIDA)

    # FR-05-005/CA1
    def siguiente(self) -> None:
        if self.actual in (None, RESUMEN):
            return
        posteriores = [o for o in self._ordenes() if o > self.actual]
        if posteriores:
            self._empezar(posteriores[0])

    # FR-05-005/CA2: en la primera sección, "anterior" la vuelve a empezar.
    def anterior(self) -> None:
        if self.actual in (None, RESUMEN):
            return
        anteriores = [o for o in self._ordenes() if o < self.actual]
        self._empezar(anteriores[-1] if anteriores else self.actual)

    # Lo llama la salida cuando una pista termina de sonar.
    def pista_terminada(self) -> None:
        if self.estado != LEYENDO:
            return
        if self.actual == RESUMEN:
            self.detener()
            return
        posteriores = [o for o in self._ordenes() if o > self.actual]
        if posteriores:
            self._empezar(posteriores[0])
        elif self.actual < self._total():
            self.aviso = AVISO_ESPERANDO                # FR-03-006/CA2
            self._cambiar(ESPERANDO)
        else:
            self.detener()

    # FR-03-006/CA2: lo llama la pantalla cada vez que la traducción avanza.
    def seccion_lista(self) -> None:
        if self.estado == ESPERANDO and self.actual is not None:
            posteriores = [o for o in self._ordenes() if o > self.actual]
            if posteriores:
                self._empezar(posteriores[0])

    def _empezar(self, orden: int) -> None:
        self._turno += 1
        turno = self._turno
        self._salida.detener()
        self.actual, self.aviso = orden, ""
        self._cambiar(SINTETIZANDO)
        self._pedir_audio(orden, lambda audio: self._audio_listo(turno, audio))

    def _audio_listo(self, turno: int, audio: Any) -> None:
        if turno != self._turno:
            return                                      # se pulsó Detener o se saltó de sección mientras tanto
        if audio is None or isinstance(audio, Exception):
            self.actual = None
            self.aviso = str(audio) if isinstance(audio, Exception) else ""     # M-10
            self._cambiar(DETENIDA)
            return
        self.aviso = audio.aviso                        # M-12 si se usó la voz local
        self._salida.reproducir(audio.ruta)
        self._cambiar(LEYENDO)

    def _cambiar(self, estado: str) -> None:
        self.estado = estado
        self._al_cambiar()
