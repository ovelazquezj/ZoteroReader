"""T-05: validar el PDF, clasificar páginas y dividir en secciones (FR-01-004, FR-03-001, BR-007, NFR-004).

Los PDF se generan en la propia prueba. Sin red y sin modelo.
"""
from pathlib import Path

import pymupdf
import pytest

from zoteroreader import textos
from zoteroreader.almacen import huella_pdf
from zoteroreader.config import Preferencias
from zoteroreader.pdfdoc import ESCANEADA, TEXTO, DocumentoPdf, PdfNoDisponible, validar_ruta

PARRAFO = ("This paragraph is ordinary body text of the article and it carries enough characters to count "
           "as a page with a real text layer. ") * 3


def escribir_parrafo(pagina, y, texto=PARRAFO, tamano=10):
    pagina.insert_textbox(pymupdf.Rect(72, y, 520, y + 120), texto, fontsize=tamano, fontname="helv")


def pdf_con_encabezados(ruta: Path, encabezados, *, por_pagina=2, tamano=14, negrita=True, indice=False) -> Path:
    """Un PDF con un encabezado y un párrafo por tramo; `por_pagina` encabezados en cada página."""
    doc = pymupdf.open()
    toc = []
    for i, titulo in enumerate(encabezados):
        if i % por_pagina == 0:
            pagina = doc.new_page()
        y = 80 + (i % por_pagina) * 300
        pagina.insert_text((72, y), titulo, fontsize=tamano, fontname="hebo" if negrita else "helv")
        escribir_parrafo(pagina, y + 20)
        toc.append([1, titulo, doc.page_count])
    if indice:
        doc.set_toc(toc)
    doc.save(ruta)
    doc.close()
    return ruta


def pdf_sin_encabezados(ruta: Path, paginas: int) -> Path:
    doc = pymupdf.open()
    for n in range(paginas):
        escribir_parrafo(doc.new_page(), 80, f"Página {n + 1}. " + PARRAFO)
    doc.save(ruta)
    doc.close()
    return ruta


def pdf_escaneado(ruta: Path, paginas: int = 2, *, capa_de_texto: str = "") -> Path:
    """Páginas que son una sola imagen a página completa; opcionalmente con texto invisible encima."""
    doc = pymupdf.open()
    imagen = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 60, 85), False)
    imagen.clear_with(235)
    for _ in range(paginas):
        pagina = doc.new_page()
        pagina.insert_image(pagina.rect, pixmap=imagen)
        if capa_de_texto:
            pagina.insert_textbox(pymupdf.Rect(40, 40, 555, 800), capa_de_texto, fontsize=6, render_mode=3)
    doc.save(ruta)
    doc.close()
    return ruta


@pytest.fixture
def zotero(tmp_path):
    carpeta = tmp_path / "Zotero" / "storage" / "AB12CD34"
    carpeta.mkdir(parents=True)
    return tmp_path / "Zotero"


# ---------------------------------------------------------------- FR-01-004
def test_fr_01_004_ca1_pdf_con_capa_de_texto_no_da_ningun_aviso(zotero):
    ruta = pdf_sin_encabezados(zotero / "storage" / "AB12CD34" / "articulo.pdf", 3)
    with DocumentoPdf(validar_ruta(ruta, carpeta_zotero=zotero)) as doc:
        assert [p.tipo for p in doc.paginas] == [TEXTO] * 3
        assert doc.tiene_paginas_escaneadas is False
        assert doc.huella == huella_pdf(ruta)


def test_fr_01_004_ca2_pdf_sin_texto_extraible_se_trata_como_escaneado(zotero):
    ruta = pdf_escaneado(zotero / "storage" / "AB12CD34" / "escaneo.pdf", 5)
    with DocumentoPdf(validar_ruta(ruta, carpeta_zotero=zotero)) as doc:
        assert sum(p.caracteres for p in doc.paginas) < 800
        assert doc.tiene_paginas_escaneadas is True
        assert doc.paginas_escaneadas() == (1, 2, 3, 4, 5)
    assert textos.TEXTOS["M-04"].startswith("Este PDF es escaneado")


def test_fr_01_004_ca2_una_pagina_con_casi_nada_de_texto_es_escaneada(tmp_path):
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Fig. 3")
    escribir_parrafo(doc.new_page(), 80)
    doc.save(tmp_path / "mixto.pdf")
    with DocumentoPdf(tmp_path / "mixto.pdf") as d:
        assert [p.tipo for p in d.paginas] == [ESCANEADA, TEXTO]
        assert d.tiene_paginas_escaneadas is True


def test_fr_01_004_ca3_pdf_que_no_esta_en_el_disco_da_m05(zotero):
    with pytest.raises(PdfNoDisponible):
        validar_ruta(zotero / "storage" / "AB12CD34" / "borrado.pdf", carpeta_zotero=zotero)
    assert textos.TEXTOS["M-05"] == "No se encontró el archivo PDF de este documento."


def test_fr_01_004_ca4_imagen_a_pagina_completa_con_4000_caracteres_es_escaneada(tmp_path):
    capa = ("texto de un ocr antiguo con cifras 94.3 y 82.90 " * 130)[:6200]
    ruta = pdf_escaneado(tmp_path / "escaneo.pdf", 1, capa_de_texto=capa)
    with DocumentoPdf(ruta) as doc:
        assert doc.paginas[0].caracteres >= 4000
        assert doc.paginas[0].tipo == ESCANEADA
        assert "94.3" in doc.texto(1), "la capa de texto antigua sigue disponible como lectura extra (FR-04-008/CA7)"


def test_fr_01_004_una_figura_pequena_no_convierte_la_pagina_en_escaneo(tmp_path):
    doc = pymupdf.open()
    pagina = doc.new_page()
    escribir_parrafo(pagina, 80)
    imagen = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 30), False)
    imagen.clear_with(100)
    pagina.insert_image(pymupdf.Rect(72, 300, 372, 525), pixmap=imagen)
    doc.save(tmp_path / "con-figura.pdf")
    with DocumentoPdf(tmp_path / "con-figura.pdf") as d:
        assert d.paginas[0].tipo == TEXTO


# ---------------------------------------------------------------- NFR-004
@pytest.mark.parametrize("caso", ["dos_puntos", "otra_extension", "inexistente", "fuera", "carpeta", "no_es_pdf", "vacia"])
def test_nfr_004_rutas_invalidas_se_rechazan(zotero, tmp_path, caso):
    dentro = zotero / "storage" / "AB12CD34"
    fuera = tmp_path / "Documentos"
    fuera.mkdir()
    pdf_sin_encabezados(fuera / "secreto.pdf", 1)
    (dentro / "notas.txt").write_text("%PDF-1.7 esto no es un pdf por su extensión", encoding="utf-8")
    (dentro / "falso.pdf").write_text("<html>un muro de pago disfrazado</html>", encoding="utf-8")
    (dentro / "carpeta.pdf").mkdir()
    rutas = {
        "dos_puntos": dentro / ".." / ".." / ".." / "Documentos" / "secreto.pdf",
        "otra_extension": dentro / "notas.txt",
        "inexistente": dentro / "no-existe.pdf",
        "fuera": fuera / "secreto.pdf",
        "carpeta": dentro / "carpeta.pdf",
        "no_es_pdf": dentro / "falso.pdf",
        "vacia": "",
    }
    with pytest.raises(PdfNoDisponible):
        validar_ruta(rutas[caso], carpeta_zotero=zotero)


def test_nfr_004_un_archivo_enlazado_por_zotero_puede_estar_fuera(zotero, tmp_path):
    fuera = pdf_sin_encabezados(tmp_path / "enlazado.pdf", 1)
    assert validar_ruta(fuera, carpeta_zotero=zotero, enlazado=True) == fuera.resolve()
    with pytest.raises(PdfNoDisponible):
        validar_ruta(tmp_path / "enlazado.txt", carpeta_zotero=zotero, enlazado=True)


def test_nfr_004_un_pdf_valido_dentro_de_zotero_se_acepta(zotero):
    ruta = pdf_sin_encabezados(zotero / "storage" / "AB12CD34" / "Artículo con espacios.PDF", 1)
    assert validar_ruta(str(ruta), carpeta_zotero=zotero) == ruta.resolve()


def test_nfr_004_la_carpeta_de_zotero_de_fabrica_es_la_del_usuario(tmp_path):
    assert Preferencias().carpeta_zotero() == Path.home() / "Zotero"
    assert Preferencias(zotero_datos=str(tmp_path)).carpeta_zotero() == tmp_path


def test_un_archivo_danado_con_cabecera_de_pdf_da_m05(tmp_path):
    (tmp_path / "roto.pdf").write_bytes(b"%PDF-1.7\n" + b"\x00basura" * 50)
    with pytest.raises(PdfNoDisponible):
        DocumentoPdf(tmp_path / "roto.pdf")


# ---------------------------------------------------------------- FR-03-001 y BR-007
ENCABEZADOS_CA1 = ["Abstract", "1 Introduction", "2 Method", "3 Results", "References", "Appendix A"]


def test_fr_03_001_ca1_cuatro_secciones_en_orden_sin_referencias_ni_apendice(tmp_path):
    with DocumentoPdf(pdf_con_encabezados(tmp_path / "a.pdf", ENCABEZADOS_CA1)) as doc:
        d = doc.dividir()
    assert [s.titulo for s in d.secciones] == ["Abstract", "1 Introduction", "2 Method", "3 Results"]
    assert d.metodo == "encabezados"
    assert d.corte == (3, "References")
    assert d.paginas_cuerpo == (1, 2), "las referencias abren la página 3: no trae cuerpo"
    assert [(s.pagina_ini, s.pagina_fin) for s in d.secciones] == [(1, 1), (1, 1), (2, 2), (2, 2)]


def test_fr_03_001_ca1_con_el_indice_del_pdf(tmp_path):
    ruta = pdf_con_encabezados(tmp_path / "a.pdf", ENCABEZADOS_CA1, tamano=10, negrita=False, indice=True, por_pagina=1)
    with DocumentoPdf(ruta) as doc:
        d = doc.dividir()
    assert d.metodo == "indice"
    assert [s.titulo for s in d.secciones] == ["Abstract", "1 Introduction", "2 Method", "3 Results"]
    assert d.paginas_cuerpo == (1, 2, 3, 4), "las referencias abren la página 5: no trae cuerpo"


def test_fr_03_001_ca1_encabezados_en_mayusculas_con_romanos(tmp_path):
    titulos = ["Abstract", "I. INTRODUCTION", "II. SYSTEM MODEL", "III. RESULTS", "IV. CONCLUSION", "REFERENCES"]
    with DocumentoPdf(pdf_con_encabezados(tmp_path / "ieee.pdf", titulos, tamano=10, negrita=False)) as doc:
        d = doc.dividir()
    assert [s.titulo for s in d.secciones] == titulos[:-1]
    assert d.corte == (3, "REFERENCES")


def test_fr_03_001_las_subsecciones_no_abren_seccion(tmp_path):
    titulos = ["1 Introduction", "1.1 Motivation", "2 Method", "2.1 Data", "References"]
    with DocumentoPdf(pdf_con_encabezados(tmp_path / "sub.pdf", titulos)) as doc:
        d = doc.dividir()
    assert [s.titulo for s in d.secciones] == ["1 Introduction", "2 Method"]


def test_fr_03_001_ca2_doce_paginas_sin_encabezados_en_grupos_sin_huecos(tmp_path):
    with DocumentoPdf(pdf_sin_encabezados(tmp_path / "plano.pdf", 12)) as doc:
        d = doc.dividir()
    assert d.metodo == "grupos"
    assert [(s.pagina_ini, s.pagina_fin) for s in d.secciones] == [(1, 3), (4, 6), (7, 9), (10, 12)]
    cubiertas = [p for s in d.secciones for p in range(s.pagina_ini, s.pagina_fin + 1)]
    assert cubiertas == list(range(1, 13)) == list(d.paginas_cuerpo)
    assert d.secciones[0].titulo == "Páginas 1 a 3"


def test_fr_03_001_ca2_un_numero_de_paginas_que_no_es_multiplo_de_tres(tmp_path):
    with DocumentoPdf(pdf_sin_encabezados(tmp_path / "plano.pdf", 7)) as doc:
        d = doc.dividir()
    assert [(s.pagina_ini, s.pagina_fin) for s in d.secciones] == [(1, 3), (4, 6), (7, 7)]
    assert d.secciones[-1].titulo == "Página 7"


def test_br_007_sin_otros_encabezados_las_referencias_tambien_quedan_fuera(tmp_path):
    doc = pymupdf.open()
    for n in range(6):
        pagina = doc.new_page()
        if n == 4:
            pagina.insert_text((72, 60), "References", fontsize=12, fontname="hebo")
        escribir_parrafo(pagina, 80)
    doc.save(tmp_path / "refs.pdf")
    with DocumentoPdf(tmp_path / "refs.pdf") as d:
        division = d.dividir()
    assert division.metodo == "grupos" and division.corte == (5, "References")
    assert division.paginas_cuerpo == (1, 2, 3, 4)
    assert [(s.pagina_ini, s.pagina_fin) for s in division.secciones] == [(1, 3), (4, 4)]


def test_br_007_un_apendice_antes_de_las_referencias_tambien_corta(tmp_path):
    titulos = ["1 Introduction", "2 Method", "Appendix A: Proofs", "References"]
    with DocumentoPdf(pdf_con_encabezados(tmp_path / "ap.pdf", titulos)) as doc:
        d = doc.dividir()
    assert [s.titulo for s in d.secciones] == ["1 Introduction", "2 Method"]
    assert d.corte == (2, "Appendix A: Proofs")


def test_fr_03_001_encabezado_pegado_al_parrafo_y_letra_capitular(tmp_path):
    doc = pymupdf.open()
    for titulo in ("I. INTRODUCTION T", "II. SYSTEM MODEL", "2 R(D), (26)", "REFERENCES"):
        pagina = doc.new_page()
        pagina.insert_textbox(pymupdf.Rect(72, 60, 520, 400), titulo + chr(10) + PARRAFO, fontsize=10, fontname="helv")
    doc.save(tmp_path / "pegado.pdf")
    with DocumentoPdf(tmp_path / "pegado.pdf") as d:
        division = d.dividir()
    assert [s.titulo for s in division.secciones] == ["I. INTRODUCTION", "II. SYSTEM MODEL"]
    assert division.corte == (4, "REFERENCES")


def test_br_007_en_un_escaneo_con_capa_de_texto_no_se_recorta_nada(tmp_path):
    ruta = pdf_escaneado(tmp_path / "viejo.pdf", 7, capa_de_texto="REFERENCES" + chr(10) + "texto de un ocr antiguo " * 40)
    with DocumentoPdf(ruta) as doc:
        d = doc.dividir()
    assert d.corte is None and d.paginas_cuerpo == tuple(range(1, 8))


def test_fr_03_001_un_escaneo_sin_texto_se_divide_en_grupos(tmp_path):
    with DocumentoPdf(pdf_escaneado(tmp_path / "escaneo.pdf", 5)) as doc:
        d = doc.dividir()
    assert d.metodo == "grupos" and [(s.pagina_ini, s.pagina_fin) for s in d.secciones] == [(1, 3), (4, 5)]


# ---------------------------------------------------------------- lo que se envía por página
def test_dd_004_cada_pagina_sale_como_un_pdf_de_una_pagina(tmp_path):
    with DocumentoPdf(pdf_sin_encabezados(tmp_path / "plano.pdf", 3)) as doc:
        una = doc.pagina_como_pdf(2)
        with pymupdf.open(stream=una, filetype="pdf") as suelto:
            assert suelto.page_count == 1 and "Página 2." in suelto[0].get_text()
        assert doc.pagina_como_imagen(1, ppp=50)[:8] == b"\x89PNG\r\n\x1a\n"
        with pytest.raises(IndexError):
            doc.pagina_como_pdf(4)
    assert pymupdf.open(tmp_path / "plano.pdf").page_count == 3, "el original no se modifica"


def test_los_bloques_dan_texto_tamano_y_negrita(tmp_path):
    with DocumentoPdf(pdf_con_encabezados(tmp_path / "a.pdf", ["1 Introduction"])) as doc:
        bloques = doc.bloques(1)
    assert (bloques[0].texto, bloques[0].tamano, bloques[0].negrita) == ("1 Introduction", 14.0, True)
    assert bloques[1].negrita is False and bloques[1].tamano == 10.0 and bloques[1].y0 > bloques[0].y0
