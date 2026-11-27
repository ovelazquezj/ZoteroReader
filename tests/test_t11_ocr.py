"""T-11: páginas escaneadas (FR-04-008, FR-04-005/CA5, BR-008). OCR y modelo simulados, más una lectura real con RapidOCR."""
import socket

import pymupdf
import pytest

from tests.ayudas import PARRAFO
from tests.modelo_simulado import ModeloSimulado, Respuesta
from zoteroreader import almacen as alm
from zoteroreader import traduccion as tr
from zoteroreader.almacen import Almacen
from zoteroreader.modelo import Modelo
from zoteroreader.ocr import LectorOcr
from zoteroreader.pdfdoc import ESCANEADA, DocumentoPdf


def pagina_escaneada(doc, capa_de_texto=""):
    imagen = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 60, 85), False)
    imagen.clear_with(235)
    pagina = doc.new_page()
    pagina.insert_image(pagina.rect, pixmap=imagen)
    if capa_de_texto:
        pagina.insert_textbox(pymupdf.Rect(40, 40, 555, 800), capa_de_texto, fontsize=6, render_mode=3)


def pdf(ruta, escaneadas, de_texto=0, capa_de_texto=""):
    doc = pymupdf.open()
    for n in range(de_texto):
        doc.new_page().insert_textbox(pymupdf.Rect(72, 80, 520, 500), f"Text page {n + 1}. " + PARRAFO, fontsize=10)
    for _ in range(escaneadas):
        pagina_escaneada(doc, capa_de_texto)
    doc.save(ruta)
    return DocumentoPdf(ruta)


@pytest.fixture
def almacen(tmp_path):
    with Almacen(tmp_path / "z.db") as a:
        yield a


def test_fr_04_008_ca1_un_escaneo_de_5_paginas_queda_cubierto_con_su_marca(tmp_path, almacen):
    simulado = ModeloSimulado("Texto traducido de la página escaneada, con el valor 7.5 leído de la imagen.")
    doc = pdf(tmp_path / "e.pdf", 5)
    t = tr.Traductor(Modelo(simulado), doc, almacen, leer_ocr=lambda n: "scanned text with 7.5")
    r = t.traducir()
    vistas = tr.vista_de_secciones(almacen, t.huella)
    assert r.completa and len(simulado.peticiones) == 5
    assert sorted(p for v in vistas for p in v.paginas) == [1, 2, 3, 4, 5]
    assert all(v.estado == alm.LISTA and v.marca.startswith("Generado por IA (claude-haiku-5-5)") for v in vistas)
    enviado = simulado.peticiones[0]
    assert enviado["messages"][0]["content"][0]["type"] == "image", "la página escaneada viaja como imagen"
    assert "imagen escaneada" in enviado["system"]


def test_fr_04_008_ca2_solo_las_paginas_escaneadas_pasan_por_ocr(tmp_path, almacen):
    leidas = []
    simulado = ModeloSimulado(lambda argumentos: Respuesta("Text page traducida. " + "palabra " * 200))
    doc = pdf(tmp_path / "mixto.pdf", escaneadas=2, de_texto=8)
    t = tr.Traductor(Modelo(simulado), doc, almacen, leer_ocr=lambda n: leidas.append(n) or "texto de ocr")
    r = t.traducir()
    assert r.paginas_hechas == 10 and sorted(leidas) == [9, 10]
    paginas = almacen.paginas(t.huella)
    assert [p["numero"] for p in paginas] == list(range(1, 11))
    assert [p["tipo"] for p in paginas] == ["texto"] * 8 + [ESCANEADA] * 2
    assert [bool(p["texto_ocr"]) for p in paginas] == [False] * 8 + [True] * 2


def test_fr_04_008_ca3_una_pagina_ilegible_se_dice_y_no_se_rellena(tmp_path, almacen):
    simulado = ModeloSimulado().responde(Respuesta("[ilegible]"))
    doc = pdf(tmp_path / "e.pdf", 1)
    t = tr.Traductor(Modelo(simulado), doc, almacen, leer_ocr=lambda n: "")
    t.traducir()
    vista = tr.vista_de_secciones(almacen, t.huella)[0]
    assert vista.avisos_de_pagina == ("No se pudo leer la página 1: la imagen no es legible.",)
    assert vista.texto == "No se pudo leer la página 1: la imagen no es legible."
    assert tr.es_ilegible("[ilegible]") and tr.es_ilegible("La página es [ilegible].")
    assert not tr.es_ilegible("Un párrafo largo y legible con una palabra [ilegible] en medio de muchas otras palabras.")


def test_fr_04_008_ca4_el_ocr_lee_94_3_y_el_modelo_dice_94_8(tmp_path, almacen):
    simulado = ModeloSimulado("La exactitud alcanzada fue de 94.8 por ciento en la prueba.")
    doc = pdf(tmp_path / "e.pdf", 1)
    t = tr.Traductor(Modelo(simulado), doc, almacen, leer_ocr=lambda n: "The accuracy reached 94.3 percent")
    t.traducir()
    vista = tr.vista_de_secciones(almacen, t.huella)[0]
    assert vista.estado == alm.MARCADA and vista.cifras_faltantes == ("94.3",)
    assert vista.aviso == "Revisa las cifras de esta sección: faltan 1 del original (94.3)."


def test_fr_04_005_ca5_el_original_de_una_pagina_escaneada_es_lo_que_leyo_el_ocr(tmp_path, almacen):
    simulado = ModeloSimulado("Se usaron 1,234 muestras y 0.5 de umbral.")
    doc = pdf(tmp_path / "e.pdf", 1)
    t = tr.Traductor(Modelo(simulado), doc, almacen, leer_ocr=lambda n: "We used 1234 samples and a 0.5 threshold")
    t.traducir()
    assert tr.vista_de_secciones(almacen, t.huella)[0].estado == alm.LISTA, "misma comparación que con texto"


def test_fr_04_008_ca5_la_seccion_indica_que_se_leyo_con_ocr(tmp_path, almacen):
    simulado = ModeloSimulado(lambda argumentos: Respuesta("Text page traducida. " + "palabra " * 200))
    doc = pdf(tmp_path / "mixto.pdf", escaneadas=3, de_texto=3)
    t = tr.Traductor(Modelo(simulado), doc, almacen, leer_ocr=lambda n: "")
    t.traducir()
    assert [v.con_ocr for v in tr.vista_de_secciones(almacen, t.huella)] == [False, True]


def test_fr_04_008_ca7_la_capa_de_texto_antigua_cuenta_como_una_lectura_mas(tmp_path, almacen):
    simulado = ModeloSimulado("El artículo informa una tasa de 0.72 en el caso gaussiano.")
    doc = pdf(tmp_path / "viejo.pdf", 1, capa_de_texto="The paper reports a rate of 0.72 and a distortion of 3.07")
    t = tr.Traductor(Modelo(simulado), doc, almacen, leer_ocr=lambda n: "The paper reports a rate of 0.72")
    t.traducir()
    vista = tr.vista_de_secciones(almacen, t.huella)[0]
    assert vista.estado == alm.MARCADA and vista.cifras_faltantes == ("3.07",)


class RedCortada(Exception):
    pass


def test_fr_04_008_ca6_rapidocr_real_lee_cifras_y_no_usa_la_red(tmp_path, monkeypatch):
    def sin_red(*_a, **_k):
        raise RedCortada("el OCR local intentó abrir una conexión")

    monkeypatch.setattr(socket, "socket", sin_red)
    monkeypatch.setattr(socket, "create_connection", sin_red)
    doc = pymupdf.open()
    pagina = doc.new_page()
    pagina.insert_text((60, 120), "The accuracy reached 94.3 percent", fontsize=22)
    pagina.insert_text((60, 180), "with a latency of 82.90 ms", fontsize=22)
    doc.save(tmp_path / "limpio.pdf")
    with DocumentoPdf(tmp_path / "limpio.pdf") as d:
        texto = LectorOcr().leer_pagina(d, 1)
    assert "94.3" in texto and "82.90" in texto
    assert texto.index("94.3") < texto.index("82.90"), "de arriba abajo"
