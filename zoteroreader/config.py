"""Configuración de ZoteroReader.

Dos cosas distintas viven aquí:

- `CONFIG`: los valores de fábrica del diseño (SDD-01 §4). No los cambia el investigador.
- `Preferencias`: lo que el investigador elige en Configuración. Se guarda en `data/config.json`.

Los secretos (la clave de la API de Claude y la clave de escritura de Zotero) no se guardan en claro:
se cifran con DPAPI de Windows, que los ata a la cuenta de usuario. Copiado a otro equipo o a otra
cuenta, el archivo no se puede descifrar.
"""
# Procedencia: PHDjournal v1.1.0, config.py; adaptado (DD-001)

from __future__ import annotations

import base64
import json
import os
import shutil
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Callable

try:  # pywin32, presente en Windows
    import win32crypt  # type: ignore
except ImportError:  # pragma: no cover - fuera de Windows
    win32crypt = None  # type: ignore

RAIZ = Path(__file__).resolve().parent.parent
NOMBRE_APP = "ZoteroReader"


# NFR-012 (CR-006). Desde el código fuente los datos van en `data/`, junto al proyecto. En el
# ejecutable empaquetado no hay proyecto: van en la carpeta de datos del usuario.
def carpeta_de_datos(empaquetado: bool | None = None, sistema: str | None = None, entorno: dict | None = None) -> Path:
    empaquetado = getattr(sys, "frozen", False) if empaquetado is None else empaquetado
    sistema = os.name if sistema is None else sistema
    entorno = os.environ if entorno is None else entorno
    if not empaquetado:
        return RAIZ / "data"
    if sistema == "nt":
        base = entorno.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    else:
        base = entorno.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / NOMBRE_APP


DIR_DATOS = carpeta_de_datos()                 # no se versiona (SDD-01 §4)
RUTA_CONFIG = DIR_DATOS / "config.json"
RUTA_BD = DIR_DATOS / "zoteroreader.db"        # ADR-0002
DIR_AUDIO = DIR_DATOS / "audio"                # FR-05-007
DIR_EXPORTADO = DIR_DATOS / "exportado"        # FR-03-007 (CR-002)

MASCARA_CLAVE = "••••••••"                     # FR-07-001/CA3
PREFIJO_LLAVERO = "llavero:"                   # fuera de Windows el secreto vive en el llavero del sistema
RUTAS_DE_ZOTERO_EN_LINUX = ("~/Zotero_linux-x86_64/zotero", "/opt/zotero/zotero", "/usr/lib/zotero/zotero",
                            "/usr/local/bin/zotero", "/snap/bin/zotero-snap")

# SDD-01 §4. Cambiar un valor de esta tabla es cambiar el diseño: entra por CR.
CONFIG = {
    # Modelo (FR-07-002, SUP-004)
    "modelo_fabrica": "claude-haiku-5-5",
    "esfuerzo": "high",
    "precios_usd_por_mtok": {            # (entrada, salida); sin precio → "coste no disponible"
        "claude-haiku-5-5": (0.10, 0.50),
        "claude-sonnet-5-5": (2.00, 10.00),
        "claude-opus-5-5": (4.00, 20.00),
    },
    "max_tokens_entrada": 100_000,       # FR-06-002, NFR-007
    "max_tokens_salida": 32_000,
    "max_continuaciones": 2,             # FR-06-002/CA6
    "peticiones_simultaneas": 3,         # ADR-0004 (cliente)
    "umbral_negativa": 0.5,              # FR-06-003/CA3: palabras respuesta / palabras original
    # Estimación local, calibrada con el piloto (piloto/RESULTADOS.md)
    "est_tokens_entrada_por_pagina": 3_900,
    "est_tokens_salida_por_pagina": {"claude-haiku-5-5": 6_000, "*": 3_500},
    "est_tokens_salida_resumen": {"claude-haiku-5-5": 7_500, "*": 3_000},
    # PDF y OCR
    "min_chars_pagina_con_texto": 100,   # por página; SUP-008 era por documento
    "ocr_ppp": 300, "imagen_ppp": 200,
    "paginas_por_grupo_sin_encabezados": 3,  # FR-03-001/CA2
    # Resumen (BR-006)
    "resumen_palabras": (300, 400), "resumen_tolerancia": 450,
    # Zotero
    "zotero_puerto": 23119, "zotero_espera_s": 60,
    "zotero_exe": r"C:\Program Files\Zotero\zotero.exe",
    # Voz
    "voz_fabrica": "es-MX-JorgeNeural", "motor_fabrica": "edge",
}


# NFR-003. La entropía de DPAPI no es un secreto: es un separador de dominio, para que otro
# programa de la misma cuenta no descifre este dato por accidente.
def _entropia(dominio: str) -> bytes:
    return f"ZoteroReader/{dominio}/v1".encode("utf-8")


# NFR-003
def _cifrar(valor: str, dominio: str) -> str:
    """Cifra con DPAPI y devuelve base64. Cadena vacía si no hay valor."""
    valor = (valor or "").strip()
    if not valor:
        return ""
    if win32crypt is None:
        return _guardar_en_llavero(valor, dominio)
    blob = win32crypt.CryptProtectData(valor.encode("utf-8"), "ZoteroReader", _entropia(dominio), None, None, 0)
    return base64.b64encode(blob).decode("ascii")


# NFR-003, NFR-012 (CR-006). Fuera de Windows no hay DPAPI: el secreto se guarda en el llavero del
# sistema (Secret Service, KWallet) y en `config.json` queda solo una referencia. Nunca en claro.
def _guardar_en_llavero(valor: str, dominio: str) -> str:
    try:
        import keyring
        keyring.set_password(NOMBRE_APP, dominio, valor)
        if keyring.get_password(NOMBRE_APP, dominio) != valor:
            raise RuntimeError("el llavero no devolvió lo guardado")
    except Exception as e:
        raise RuntimeError("No se pudo guardar el secreto: este equipo no tiene un llavero del sistema disponible. "
                           "Como alternativa, define la variable de entorno ANTHROPIC_API_KEY antes de abrir "
                           "ZoteroReader.") from e
    return PREFIJO_LLAVERO + dominio


def _leer_del_llavero(dominio: str) -> str:
    try:
        import keyring
        return keyring.get_password(NOMBRE_APP, dominio) or ""
    except Exception:
        return ""


# NFR-003
def _descifrar(blob_b64: str, dominio: str) -> str:
    """Descifra. Cadena vacía si no hay dato, si está dañado o si es de otra cuenta."""
    if blob_b64.startswith(PREFIJO_LLAVERO):
        return _leer_del_llavero(blob_b64[len(PREFIJO_LLAVERO):])
    if not blob_b64 or win32crypt is None:
        return ""
    try:
        blob = base64.b64decode(blob_b64)
        _descripcion, datos = win32crypt.CryptUnprotectData(blob, _entropia(dominio), None, None, 0)
        return datos.decode("utf-8")
    except Exception:
        return ""


# FR-07-001, FR-07-002, FR-07-003, NFR-003
@dataclass
class Preferencias:
    """Lo que el investigador elige en Configuración."""

    # Modelo (FR-07-002): de fábrica, el del diseño
    modelo: str = CONFIG["modelo_fabrica"]
    clave_claude_cifrada: str = ""
    # Voz (FR-07-003)
    motor_voz: str = CONFIG["motor_fabrica"]   # "edge" (neuronal, en línea) o "sapi" (local)
    voz: str = CONFIG["voz_fabrica"]
    velocidad_voz: str = "+0%"
    volumen_voz: int = 80
    # Zotero
    zotero_exe: str = CONFIG["zotero_exe"]
    zotero_datos: str = ""                     # carpeta de datos de Zotero; vacío: la de fábrica (NFR-004)
    clave_zotero_cifrada: str = ""             # clave de escritura de la API local (FR-02-003)

    # Dónde se guarda; no forma parte de lo guardado.
    ruta: Path = field(default=RUTA_CONFIG, repr=False, compare=False)

    # FR-07-002/CA1: sin archivo, o con un archivo dañado, valen los valores de fábrica.
    @classmethod
    def cargar(cls, ruta: Path | None = None) -> "Preferencias":
        ruta = Path(ruta) if ruta else RUTA_CONFIG
        prefs = cls(ruta=ruta)
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return prefs
        if not isinstance(datos, dict):
            return prefs
        for campo in fields(cls):
            if campo.name == "ruta" or campo.name not in datos:
                continue
            valor = datos[campo.name]
            # Un valor de otro tipo (archivo editado a mano) no sustituye al de fábrica.
            if type(valor) is type(getattr(prefs, campo.name)):
                setattr(prefs, campo.name, valor)
        if not prefs.modelo.strip():
            prefs.modelo = CONFIG["modelo_fabrica"]
        return prefs

    # NFR-003: al disco solo llegan los secretos ya cifrados.
    def guardar(self) -> None:
        datos = asdict(self)
        del datos["ruta"]
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.ruta.with_suffix(".tmp")
        tmp.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.ruta)

    # FR-07-001, NFR-003
    def set_clave_claude(self, clave: str) -> None:
        """Cifra la clave. Una cadena vacía la borra."""
        self.clave_claude_cifrada = _cifrar(clave, "claude-api-key")

    # FR-07-001
    def get_clave_claude(self) -> str:
        clave = _descifrar(self.clave_claude_cifrada, "claude-api-key")
        if not clave and win32crypt is None:
            # Solo fuera de Windows, y solo si no hay llavero: la clave puede venir del entorno (CR-006).
            clave = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        return clave

    # FR-07-001 (M-06 cuando es falso)
    def tiene_clave(self) -> bool:
        return bool(self.get_clave_claude())

    # FR-07-001/CA3
    def clave_para_mostrar(self) -> str:
        """Lo que enseña el campo de Configuración: una máscara fija, nunca la clave."""
        return MASCARA_CLAVE if self.tiene_clave() else ""

    # FR-07-001/CA1 y CA2
    def probar_y_guardar_clave(self, clave: str, probar: Callable[[str], bool]) -> bool:
        """Prueba la clave con `probar` y la guarda solo si funciona.

        `probar` hace la petición real al servicio (llega en T-06). Si la rechaza, la clave
        anterior, si la había, queda como estaba.
        """
        clave = (clave or "").strip()
        if not clave or not probar(clave):
            return False
        self.set_clave_claude(clave)
        self.guardar()
        return True

    # FR-01-001/CA2, NFR-012 (CR-006): en Windows, la ruta de CONFIG; en Linux, donde esté instalado.
    def ejecutable_de_zotero(self, sistema: str | None = None) -> str:
        if (sistema or os.name) == "nt" or self.zotero_exe != CONFIG["zotero_exe"]:
            return self.zotero_exe
        en_ruta = shutil.which("zotero")
        if en_ruta:
            return en_ruta
        for candidata in RUTAS_DE_ZOTERO_EN_LINUX:
            if Path(candidata).expanduser().is_file():
                return str(Path(candidata).expanduser())
        return "zotero"

    # NFR-004: de fábrica, Zotero guarda sus datos en la carpeta `Zotero` del usuario (SUP-001).
    def carpeta_zotero(self) -> Path:
        return Path(self.zotero_datos) if self.zotero_datos.strip() else Path.home() / "Zotero"

    # FR-02-003, NFR-003
    def set_clave_zotero(self, clave: str) -> None:
        self.clave_zotero_cifrada = _cifrar(clave, "zotero-write-key")

    # FR-02-003
    def get_clave_zotero(self) -> str:
        return _descifrar(self.clave_zotero_cifrada, "zotero-write-key")
