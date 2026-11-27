"""Síntesis de voz (FR-05-001, FR-05-006, FR-05-007, FR-07-004).

Dos motores:
- `edge`: voces neuronales de Microsoft, por `edge-tts`. Envía el texto a un servicio en línea.
- `sapi`: SAPI5 local, por `pyttsx3`. No sale del equipo. Es el respaldo cuando `edge` falla, y el
  único motor permitido para un documento confidencial (DD-013, BR-011).

El audio se guarda en `data/audio/` con un nombre que depende del texto, la voz y la velocidad: si
ninguno cambia, se reutiliza sin volver a sintetizar.

El texto que llega aquí ya es texto para voz (`voz_texto`); este módulo no lo modifica.
"""
# Procedencia: PHDjournal v1.1.0, tts.py; adaptado (DD-001)

from __future__ import annotations

import asyncio
import hashlib
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from zoteroreader import textos
from zoteroreader.config import DIR_AUDIO

EDGE, SAPI = "edge", "sapi"
TAMANO_MINIMO = 1024        # un archivo más pequeño no es audio útil

# FR-07-003/CA1: solo voces en español.
VOCES = [
    ("es-MX-JorgeNeural", "México, masculina"),
    ("es-MX-DaliaNeural", "México, femenina"),
    ("es-ES-AlvaroNeural", "España, masculina"),
    ("es-ES-ElviraNeural", "España, femenina"),
    ("es-AR-TomasNeural", "Argentina, masculina"),
    ("es-CO-GonzaloNeural", "Colombia, masculina"),
]
# FR-05-005/CA3
VELOCIDADES = {"lenta": "-15%", "normal": "+0%", "rápida": "+20%"}

Motor = Callable[[str, Path, str, str, int], None]      # (texto, destino, voz, velocidad, volumen)


class ErrorDeVoz(Exception):
    """No se pudo generar la voz con ningún motor permitido (M-10)."""


@dataclass(frozen=True)
class Audio:
    ruta: Path
    motor: str              # el que de verdad produjo el audio
    reutilizado: bool       # FR-05-007: salió de lo ya guardado
    aviso: str = ""         # M-12 si se usó la voz local por fallo de la principal


# FR-05-007
def ruta_audio(dir_audio: Path, texto: str, voz: str, velocidad: str, motor: str) -> Path:
    huella = hashlib.sha256(f"{motor}|{voz}|{velocidad}|{texto}".encode("utf-8")).hexdigest()[:24]
    return Path(dir_audio) / f"{huella}.{'mp3' if motor == EDGE else 'wav'}"


def _sintetizar_edge(texto: str, destino: Path, voz: str, velocidad: str, volumen: int) -> None:
    import edge_tts

    async def correr() -> None:
        com = edge_tts.Communicate(texto, voice=voz, rate=velocidad or "+0%",
                                   volume=f"{max(0, min(100, volumen)) - 100:+d}%")
        await com.save(str(destino))

    # edge-tts es asíncrono; se corre en un bucle propio dentro de este hilo.
    bucle = asyncio.new_event_loop()
    try:
        bucle.run_until_complete(correr())
    finally:
        bucle.close()


_bloqueo_sapi = threading.Lock()


def _sintetizar_sapi(texto: str, destino: Path, voz: str, velocidad: str, volumen: int) -> None:
    import pyttsx3

    # pyttsx3 no es seguro entre hilos; se serializa.
    with _bloqueo_sapi:
        motor = pyttsx3.init()
        try:
            # La velocidad viene como '+10%' o '-20%'; SAPI usa palabras por minuto.
            base = motor.getProperty("rate") or 200
            try:
                delta = int(str(velocidad).replace("%", "").replace("+", "") or 0)
            except ValueError:
                delta = 0
            motor.setProperty("rate", int(base * (1 + delta / 100.0)))
            motor.setProperty("volume", max(0.0, min(1.0, volumen / 100.0)))
            for instalada in motor.getProperty("voices") or []:
                if "spanish" in (instalada.name or "").lower() or "es-" in (instalada.id or "").lower():
                    motor.setProperty("voice", instalada.id)
                    break
            motor.save_to_file(texto, str(destino))
            motor.runAndWait()
        finally:
            try:
                motor.stop()
            except Exception:
                pass


MOTORES: dict[str, Motor] = {EDGE: _sintetizar_edge, SAPI: _sintetizar_sapi}


def _util(ruta: Path) -> bool:
    return ruta.exists() and ruta.stat().st_size > TAMANO_MINIMO


def _producir(motor: str, funcion: Motor, texto: str, dir_audio: Path, voz: str, velocidad: str, volumen: int) -> Audio | None:
    destino = ruta_audio(dir_audio, texto, voz if motor == EDGE else SAPI, velocidad, motor)
    if _util(destino):
        return Audio(destino, motor, True)
    try:
        funcion(texto, destino, voz, velocidad, volumen)
    except Exception:
        destino.unlink(missing_ok=True)
        return None
    if not _util(destino):
        destino.unlink(missing_ok=True)
        return None
    return Audio(destino, motor, False)


# FR-05-001, FR-05-006, FR-05-007, FR-07-004/CA2 y CA3, BR-011, DD-013
def sintetizar(texto: str, *, dir_audio: Path | None = None, motor: str = EDGE, voz: str = "es-MX-JorgeNeural",
               velocidad: str = "+0%", volumen: int = 80, confidencial: bool = False,
               motores: dict[str, Motor] | None = None) -> Audio:
    """Genera o reutiliza el audio de un texto.

    Con `confidencial=True` solo se usa la voz local: la voz en línea ni se intenta, y si la local
    falla se lanza `ErrorDeVoz`. Sin esa marca, si la voz principal falla se usa la local y se
    devuelve el aviso M-12.
    """
    texto = (texto or "").strip()
    if not texto:
        raise ErrorDeVoz(textos.TEXTOS["M-10"])
    dir_audio = Path(dir_audio) if dir_audio else DIR_AUDIO
    dir_audio.mkdir(parents=True, exist_ok=True)
    motores = motores or MOTORES
    intentar_edge = motor == EDGE and not confidencial
    if intentar_edge:
        audio = _producir(EDGE, motores[EDGE], texto, dir_audio, voz, velocidad, volumen)
        if audio:
            return audio
    audio = _producir(SAPI, motores[SAPI], texto, dir_audio, voz, velocidad, volumen)
    if audio is None:
        raise ErrorDeVoz(textos.TEXTOS["M-10"])
    if intentar_edge:
        return Audio(audio.ruta, audio.motor, audio.reutilizado, textos.TEXTOS["M-12"])
    return audio
