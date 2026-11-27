"""Montaje común: una sesión completa con Zotero, modelo y voz simulados. Sin red y sin gasto."""
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")     # las pruebas de pantalla no abren ventanas

from tests.ayudas import modelo_eco, pdf_por_secciones                      # noqa: E402
from tests.zotero_simulado import ZoteroSimulado                            # noqa: E402
from zoteroreader import tts                                                # noqa: E402
from zoteroreader.almacen import Almacen                                    # noqa: E402
from zoteroreader.config import Preferencias                                # noqa: E402
from zoteroreader.ui.sesion import Sesion                                   # noqa: E402
from zoteroreader.zotero_local import Biblioteca, ZoteroLocal               # noqa: E402

CUATRO = ["1 Introduction", "2 Method", "3 Results", "4 Conclusion"]
SEIS = CUATRO + ["5 Discussion", "6 Outlook"]
CLAVE_DE_PRUEBA = "sk-ant-prueba-NO-ES-UNA-CLAVE-REAL"


class VozSimulada:
    def __init__(self):
        self.falla_edge = self.falla_sapi = False
        self.llamadas: list[tuple[str, str]] = []           # (motor, texto)

    def _edge(self, texto, destino, voz, velocidad, volumen):
        self.llamadas.append(("edge", texto))
        if self.falla_edge:
            raise OSError("sin conexión")
        destino.write_bytes(b"MP3" * 1000)

    def _sapi(self, texto, destino, voz, velocidad, volumen):
        self.llamadas.append(("sapi", texto))
        if self.falla_sapi:
            raise RuntimeError("SAPI no disponible")
        destino.write_bytes(b"WAV" * 1000)

    def motores(self):
        return {tts.EDGE: self._edge, tts.SAPI: self._sapi}


class Mundo:
    """Todo lo que rodea a una sesión de prueba."""

    def __init__(self, tmp_path: Path, con_clave: bool = True):
        self.tmp = tmp_path
        self.carpeta_zotero = tmp_path / "Zotero"
        (self.carpeta_zotero / "storage").mkdir(parents=True)
        self.zotero_simulado = ZoteroSimulado()
        self.coleccion = self.zotero_simulado.coleccion("users/0", "Lecturas")
        self.modelo = modelo_eco()
        self.voz = VozSimulada()
        self.prefs = Preferencias.cargar(tmp_path / "data" / "config.json")
        self.prefs.zotero_datos = str(self.carpeta_zotero)
        if con_clave:
            self.prefs.set_clave_claude(CLAVE_DE_PRUEBA)
        self.ruta_bd = tmp_path / "data" / "z.db"
        self.almacen = Almacen(self.ruta_bd)
        self.zotero = ZoteroLocal(transporte=self.zotero_simulado.transporte())
        self.sesion = self.nueva_sesion()
        self.biblioteca = Biblioteca("users/0", "Mi biblioteca")

    def nueva_sesion(self) -> Sesion:
        return Sesion(self.prefs, self.almacen, self.zotero, cliente_modelo=self.modelo, motores_voz=self.voz.motores(),
                      dir_audio=self.tmp / "data" / "audio", dir_exportado=self.tmp / "data" / "exportado")

    def reiniciar(self) -> Sesion:
        """Cierra y vuelve a abrir la aplicación: almacén y sesión nuevos sobre los mismos archivos."""
        self.almacen.cerrar()
        self.almacen = Almacen(self.ruta_bd)
        self.sesion = self.nueva_sesion()
        return self.sesion

    def documento(self, titulo="Artículo de prueba", titulos=CUATRO, *, pdfs=1, extra=None, crear_archivo=True, **kw):
        """Añade a Zotero un documento con su PDF en disco y devuelve su `Documento`."""
        clave = self.zotero_simulado.documento("users/0", self.coleccion, titulo, pdfs=0, **kw)
        nombre = "".join("_" if c in '<>:"/\|?*' else c for c in titulo)
        for i in range(pdfs):
            adjunto = self.zotero_simulado.adjunto("users/0", self.coleccion, f"{nombre} {i + 1}.pdf", madre=clave,
                                                   agregado=f"2026-01-0{i + 1}T00:00:00Z",
                                                   carpeta=(self.carpeta_zotero / "storage").as_posix())
            if crear_archivo:
                destino = self.carpeta_zotero / "storage" / adjunto / f"{nombre} {i + 1}.pdf"
                destino.parent.mkdir(parents=True)
                pdf_por_secciones(destino, titulos if i == 0 else titulos[:2], extra=extra)
        return next(d for d in self.listar() if d.clave == clave)

    def listar(self):
        return [f.documento for f in self.filas()]

    def filas(self):
        coleccion = next(c for c in self.zotero.colecciones(self.biblioteca) if c.clave == self.coleccion)
        return self.sesion.listar(self.biblioteca, coleccion)

    def elegir(self, documento, indice_pdf=0):
        return self.sesion.elegir(self.biblioteca, documento, indice_pdf)

    def traducir(self, **kw):
        return self.sesion.traducir(self.sesion.preparar("traducir", **kw))

    def resumir(self):
        return self.sesion.resumir(self.sesion.preparar("resumir"))


@pytest.fixture
def mundo(tmp_path):
    m = Mundo(tmp_path)
    yield m
    m.almacen.cerrar()
    m.zotero.cerrar()


@pytest.fixture
def mundo_sin_clave(tmp_path):
    m = Mundo(tmp_path, con_clave=False)
    yield m
    m.almacen.cerrar()
    m.zotero.cerrar()
