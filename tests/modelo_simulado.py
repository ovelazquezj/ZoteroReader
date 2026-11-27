"""Modelo simulado para las pruebas (DD-014): un cliente falso con la forma del de Anthropic.

No usa la red y no gasta. Anota cada petición en `peticiones` (los argumentos tal como llegarían al
servicio). Las respuestas se programan con `responde(...)`; si no hay ninguna programada, contesta
con `por_defecto`, que puede ser un texto o una función `(argumentos) -> Respuesta`.
"""
import threading
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Callable

import anthropic
import httpx2 as httpx


@dataclass
class Respuesta:
    texto: str = "Texto traducido."
    stop_reason: str = "end_turn"
    entrada: int = 3900
    salida: int = 6000
    error: Exception | None = None


def error_de_red() -> Exception:
    return anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"))


def error_de_clave() -> Exception:
    peticion = httpx.Request("GET", "https://api.anthropic.com/v1/models")
    return anthropic.AuthenticationError("clave no válida", response=httpx.Response(401, request=peticion), body=None)


class _Flujo:
    def __init__(self, mensaje):
        self._mensaje = mensaje

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False

    def get_final_message(self):
        return self._mensaje


class ModeloSimulado:
    def __init__(self, por_defecto: str | Callable[[dict], Respuesta] = "Texto traducido."):
        self.peticiones: list[dict] = []
        self.consultas_de_modelos = 0
        self.clave_valida = True
        self._cola: list[Respuesta] = []
        self._por_defecto = por_defecto
        self._candado = threading.Lock()
        self.messages = SimpleNamespace(stream=self._stream)
        self.models = SimpleNamespace(list=self._listar_modelos)

    def responde(self, *respuestas: Respuesta) -> "ModeloSimulado":
        self._cola.extend(respuestas)
        return self

    def _stream(self, **argumentos):
        with self._candado:
            self.peticiones.append(argumentos)
            if self._cola:
                r = self._cola.pop(0)
            elif callable(self._por_defecto):
                r = None
            else:
                r = Respuesta(self._por_defecto)
        if r is None:
            r = self._por_defecto(argumentos)
        if r.error is not None:
            raise r.error
        contenido = [SimpleNamespace(type="thinking", thinking="", signature="firma"),
                     SimpleNamespace(type="text", text=r.texto)]
        return _Flujo(SimpleNamespace(content=contenido, stop_reason=r.stop_reason,
                                      usage=SimpleNamespace(input_tokens=r.entrada, output_tokens=r.salida)))

    def _listar_modelos(self, **_argumentos):
        self.consultas_de_modelos += 1
        if not self.clave_valida:
            raise error_de_clave()
        return SimpleNamespace(data=[])
