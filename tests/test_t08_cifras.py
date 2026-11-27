"""T-08: verificación de cifras por código (FR-04-004/CA1, FR-04-005, NFR-001). Sin modelo."""
import pymupdf
import pytest

from zoteroreader import cifras
from zoteroreader.cifras import LectorCifras, extraer, faltantes
from zoteroreader.pdfdoc import DocumentoPdf

RELLENO = "This sentence is ordinary body text that only fills the page so it counts as a text page. " * 3


def test_fr_04_004_ca1_las_cifras_se_conservan_sin_redondear():
    original = extraer("reduced latency from 12.5 ms to 3.07 ms")
    assert sorted(original) == ["12.5", "3.07"]
    assert faltantes(original, "redujo la latencia de 12.5 ms a 3.07 ms") == []
    assert faltantes(original, "redujo la latencia de 12.5 ms a 3.1 ms") == ["3.07"]


def test_fr_04_005_ca1_todas_presentes_no_marca():
    assert faltantes(extraer("accuracy 94.3 with 12 layers (2017)"), "exactitud de 94.3 con 12 capas (2017)") == []


def test_fr_04_005_ca2_cifra_alterada_marca_y_lista_la_original():
    assert faltantes(extraer("an accuracy of 94.3%"), "una exactitud del 93.4%") == ["94.3"]


@pytest.mark.parametrize("traducido", ["1234 usuarios", "1 234 usuarios", "1 234 usuarios", "1,234 usuarios", "1.234 usuarios"])
def test_fr_04_005_ca3_los_separadores_de_miles_no_cambian_la_cifra(traducido):
    assert faltantes(extraer("1,234 users"), traducido) == []


def test_fr_04_005_ca3_en_sentido_contrario_y_con_decimales():
    assert faltantes(extraer("12345 samples and 1234.5 ms"), "12,345 muestras y 1,234.5 ms") == []
    assert faltantes(extraer("1,234 users"), "1235 usuarios") == ["1234"]
    assert faltantes(extraer("1,234 users"), "11234 usuarios") == ["1234"]


def test_fr_04_005_ca4_cuenta_las_repeticiones():
    original = extraer("a threshold of 0.5 and a dropout of 0.5")
    assert original["0.5"] == 2
    assert faltantes(original, "un umbral de 0.5 y un dropout distinto") == ["0.5"]
    assert faltantes(original, "un umbral de 0.5 y un dropout de 0.5") == []


def test_nfr_001_ninguna_cifra_alterada_pasa_sin_marcar():
    original = "We train for 300 epochs with lr 0.001, batch 64, and reach 82.90 F1, -0.5 drift, 1,024 tokens, 3.07 ms."
    bien = "Entrenamos 300 épocas con lr 0.001, lote 64, y alcanzamos 82.90 F1, deriva de -0.5, 1024 tokens, 3.07 ms."
    assert faltantes(extraer(original), bien) == []
    alteraciones = {"300": "30", "0.001": "0.01", "64": "46", "82.90": "82.09", "-0.5": "0.5", "1024": "1042", "3.07": "3.7"}
    for cifra, mala in alteraciones.items():
        mal = bien.replace(cifra, mala, 1)
        assert mal != bien
        assert cifra in faltantes(extraer(original), mal), f"{cifra} → {mala} pasó sin marcar"


def test_la_precision_y_el_signo_cuentan():
    assert faltantes(extraer("0.50"), "0.5") == ["0.50"]
    assert faltantes(extraer("a change of −0.3"), "un cambio de -0.3") == []
    assert faltantes(extraer("a change of -0.3"), "un cambio de 0.3") == ["-0.3"]
    assert sorted(extraer("ranges 5-10 and GPT-4")) == ["10", "4", "5"], "un guion entre palabras o cifras no es un signo"


def test_la_coma_decimal_del_espanol_es_la_misma_cifra():
    assert faltantes(extraer("94.3% and 0.05"), "94,3 % y 0,05") == []


def test_lo_que_no_es_una_cifra():
    assert extraer("x1 and H2O, version v1.2.3 with footnote¹ and 10⁻⁵") == {"10": 1}
    assert extraer("") == {}


def test_es_ecuacion():
    assert cifras.es_ecuacion("R1 ≥ I(X;Y1)   (4)")
    assert cifras.es_ecuacion("L = −Σ y log(ŷ)")
    assert not cifras.es_ecuacion("The model reaches an accuracy = 94.3 on the test split")
    assert not cifras.es_ecuacion("BERT 94.3 92.1")


# ---------------------------------------------------------------- con el PDF original (DD-009)
def pdf_de_articulo(ruta, paginas=3):
    doc = pymupdf.open()
    for n in range(paginas):
        pagina = doc.new_page()
        pagina.insert_text((72, 30), "IEEE TRANSACTIONS ON INFORMATION THEORY, VOL. 40, NO. 1, JANUARY 1994", fontsize=7)
        pagina.insert_text((300, 820), str(255 + n), fontsize=8)
        pagina.insert_textbox(pymupdf.Rect(72, 100, 520, 220), RELLENO, fontsize=10)
        if n == 0:
            pagina.insert_text((72, 240), "as shown in [12] and [3, 7], the gain is 94.3 percent", fontsize=10)
            pagina.insert_text((72, 270), "R", fontsize=10)
            pagina.insert_text((80, 273), "1", fontsize=6)
            pagina.insert_text((86, 270), " ≥ I(X;Y", fontsize=10)
            pagina.insert_text((126, 273), "1", fontsize=6)
            pagina.insert_text((132, 270), ")      (4)", fontsize=10)
            pagina.insert_text((72, 300), "see the note", fontsize=10)
            pagina.insert_text((132, 296), "2", fontsize=6)
            pagina.insert_text((140, 300), " for 82.90 details", fontsize=10)
    doc.save(ruta)
    return ruta


def test_fr_04_005_ca6_encabezado_pagina_cita_y_ecuacion_no_cuentan(tmp_path):
    with DocumentoPdf(pdf_de_articulo(tmp_path / "a.pdf")) as doc:
        original = LectorCifras(doc).de_pagina(1)
    assert sorted(original) == ["82.90", "94.3"], original
    traduccion = "Como se muestra en la bibliografía, la ganancia es de 94.3 por ciento. Véase la nota para 82.90 detalles."
    for ausente in ("40", "1994", "255", "12", "1"):
        assert ausente not in extraer(traduccion)
    assert faltantes(original, traduccion) == []


def test_fr_04_005_ca7_un_valor_de_tabla_alterado_marca(tmp_path):
    doc = pymupdf.open()
    pagina = doc.new_page()
    pagina.insert_textbox(pymupdf.Rect(72, 80, 520, 200), RELLENO, fontsize=10)
    for i, fila in enumerate(["Model      Accuracy   F1", "BERT       94.3       82.90", "LSTM       88.1       79.45"]):
        pagina.insert_text((72, 240 + 16 * i), fila, fontsize=10, fontname="cour")
    doc.save(tmp_path / "tabla.pdf")
    with DocumentoPdf(tmp_path / "tabla.pdf") as d:
        original = LectorCifras(d).de_pagina(1)
    assert sorted(original) == ["79.45", "82.90", "88.1", "94.3"]
    tabla_mala = "| Modelo | Exactitud | F1 |\n| BERT | 94.3 | 82.09 |\n| LSTM | 88.1 | 79.45 |"
    assert faltantes(original, tabla_mala) == ["82.90"]
    assert faltantes(original, tabla_mala.replace("82.09", "82.90")) == []


def test_dd_009_un_numero_en_el_margen_que_no_se_repite_si_cuenta(tmp_path):
    doc = pymupdf.open()
    pagina = doc.new_page()
    pagina.insert_text((72, 30), "Received 12 March 2021", fontsize=8)
    pagina.insert_textbox(pymupdf.Rect(72, 100, 520, 220), RELLENO, fontsize=10)
    doc.save(tmp_path / "m.pdf")
    with DocumentoPdf(tmp_path / "m.pdf") as d:
        assert sorted(LectorCifras(d).de_pagina(1)) == ["12", "2021"]


def test_dd_009_cifras_por_tramo_entre_encabezados(tmp_path):
    doc = pymupdf.open()
    p1 = doc.new_page()
    p1.insert_text((72, 80), "1 Introduction", fontsize=14, fontname="hebo")
    p1.insert_textbox(pymupdf.Rect(72, 100, 520, 200), RELLENO + " We use 111 items.", fontsize=10)
    p1.insert_text((72, 400), "2 Method", fontsize=14, fontname="hebo")
    p1.insert_textbox(pymupdf.Rect(72, 420, 520, 520), RELLENO + " We use 222 items.", fontsize=10)
    p2 = doc.new_page()
    p2.insert_textbox(pymupdf.Rect(72, 80, 520, 180), RELLENO + " And 333 more.", fontsize=10)
    p2.insert_text((72, 400), "References", fontsize=14, fontname="hebo")
    p2.insert_textbox(pymupdf.Rect(72, 420, 520, 520), RELLENO + " Vol. 444, 1999.", fontsize=10)
    doc.save(tmp_path / "s.pdf")
    with DocumentoPdf(tmp_path / "s.pdf") as d:
        lector = LectorCifras(d)
        intro = lector.de_tramo(1, 1, desde_titulo="1 Introduction", hasta_titulo="2 Method")
        metodo = lector.de_tramo(1, 2, desde_titulo="2 Method", hasta_titulo="References")
    assert sorted(intro) == ["1", "111"]
    assert sorted(metodo) == ["2", "222", "333"], "ni lo de la sección anterior ni lo de las referencias"


def test_una_pagina_escaneada_no_aporta_cifras_del_pdf(tmp_path):
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Fig. 3")
    doc.save(tmp_path / "e.pdf")
    with DocumentoPdf(tmp_path / "e.pdf") as d:
        assert LectorCifras(d).de_pagina(1) == {}


def test_dd_009_el_texto_de_dentro_de_una_figura_y_el_sello_de_arxiv_no_cuentan(tmp_path):
    doc = pymupdf.open()
    pagina = doc.new_page()
    pagina.insert_textbox(pymupdf.Rect(72, 100, 520, 220), RELLENO + " The gain is 94.3.", fontsize=10)
    for i, eje in enumerate(["10000", "8000", "6000", "93.92"]):
        pagina.insert_text((100, 300 + 10 * i), eje, fontsize=5.4)
    pagina.insert_text((20, 400), "arXiv:2404.15675v2  [cs.IR]  6 Sep 2024", fontsize=20)
    pagina.insert_text((72, 500), "Table 1: 88.1 and 79.45", fontsize=8)
    doc.save(tmp_path / "fig.pdf")
    with DocumentoPdf(tmp_path / "fig.pdf") as d:
        assert sorted(LectorCifras(d).de_pagina(1)) == ["1", "79.45", "88.1", "94.3"]
