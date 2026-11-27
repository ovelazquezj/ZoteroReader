"""T-09: traducción página a página (FR-03-002 a FR-03-005, FR-04-001 a FR-04-003, FR-06-002/CA4), con modelo simulado."""
import pytest

from tests.ayudas import modelo_eco, pdf_plano, pdf_por_secciones, texto_de_la_peticion
from tests.modelo_simulado import ModeloSimulado, Respuesta
from zoteroreader import almacen as alm
from zoteroreader import cifras, traduccion as tr
from zoteroreader.almacen import Almacen
from zoteroreader.config import CONFIG
from zoteroreader.modelo import Modelo
from zoteroreader.pdfdoc import DocumentoPdf

CUATRO = ["1 Introduction", "2 Method", "3 Results", "4 Conclusion"]
SEIS = CUATRO + ["5 Discussion", "6 Outlook"]


@pytest.fixture
def almacen(tmp_path):
    with Almacen(tmp_path / "data" / "z.db") as a:
        yield a


def traductor(tmp_path, almacen, titulos=CUATRO, *, simulado=None, modelo="claude-haiku-5-5", **kw):
    ruta = tmp_path / "doc.pdf"
    if not ruta.exists():
        pdf_por_secciones(ruta, titulos, extra=kw.pop("extra", None))
    simulado = simulado or modelo_eco()
    doc = DocumentoPdf(ruta)
    return tr.Traductor(Modelo(simulado, modelo), doc, almacen, **kw), simulado


# ---------------------------------------------------------------- FR-03-002
def test_fr_03_002_ca1_cuatro_secciones_en_orden_con_titulo_traducido_y_marca(tmp_path, almacen):
    t, simulado = traductor(tmp_path, almacen)
    r = t.traducir()
    vistas = tr.vista_de_secciones(almacen, t.huella)
    assert r.completa and (r.paginas_pedidas, r.paginas_hechas, r.secciones) == (4, 4, 4)
    assert [v.titulo for v in vistas] == ["1 Introducción", "2 Método", "3 Resultados", "4 Conclusión"]
    assert [v.estado for v in vistas] == [alm.LISTA] * 4
    assert all(v.marca == "Generado por IA (claude-haiku-5-5). No lo cites: verifica contra el original." for v in vistas)
    for i, v in enumerate(vistas, start=1):
        assert f"Section value {i}0.{i}5 holds" in v.texto, "cada sección lleva su propio contenido"
        assert sum(f"Section value {j}0.{j}5" in v.texto for j in range(1, 5)) == 1
    assert "Some paper" not in " ".join(v.texto for v in vistas), "las referencias no se traducen (BR-007)"
    assert len(simulado.peticiones) == 4, "la página que solo trae referencias no se envía"


def test_fr_03_002_ca2_si_falla_la_seccion_3_las_demas_quedan_y_se_puede_reintentar(tmp_path, almacen):
    t, simulado = traductor(tmp_path, almacen, extra={3: "FALLA-RED"})
    t.traducir()
    vistas = tr.vista_de_secciones(almacen, t.huella)
    assert [v.estado for v in vistas] == [alm.LISTA, alm.LISTA, alm.FALLIDA, alm.LISTA]
    assert vistas[2].aviso == "No se pudo contactar al modelo. Lo ya procesado se conserva."
    assert t.paginas_de_seccion_pendientes(3) == [3] and t.paginas_de_seccion_pendientes(1) == []
    antes = len(simulado.peticiones)
    simulado.responde(Respuesta("\n## 3 Resultados\n" + "palabra " * 300 + "Section value 30.35 holds."))
    t.traducir(t.paginas_de_seccion_pendientes(3))
    assert len(simulado.peticiones) == antes + 1, "reintentar la sección 3 pide solo su página"
    assert [v.estado for v in tr.vista_de_secciones(almacen, t.huella)] == [alm.LISTA] * 4


def test_fr_03_002_ca4_y_ca5_la_instruccion_cubre_el_espanol_y_cualquier_idioma(tmp_path, almacen):
    t, simulado = traductor(tmp_path, almacen)
    t.traducir()
    sistema = simulado.peticiones[0]["system"]
    assert "Si el texto ya está en español, consérvalo tal cual" in sistema
    assert "El original puede estar en cualquier idioma" in sistema
    assert "No resumas ni omitas párrafos" in sistema


def test_fr_03_003_la_instruccion_protege_nombres_siglas_y_citas(tmp_path, almacen):
    assert "No traduzcas nombres propios, siglas, ni nombres de modelos, métodos, conjuntos de datos o programas" in tr.INSTRUCCION
    assert "Conserva las citas de autor y año" in tr.INSTRUCCION


# ---------------------------------------------------------------- FR-03-004
def test_fr_03_004_ca1_con_2_de_6_terminadas_dice_seccion_3_de_6():
    assert tr.texto_de_progreso(2, 6) == "Sección 3 de 6"
    assert tr.texto_de_progreso(0, 6) == "Sección 1 de 6" and tr.texto_de_progreso(6, 6) == "Sección 6 de 6"


def test_fr_03_004_ca2_cancelar_no_inicia_peticiones_nuevas_y_conserva_lo_hecho(tmp_path, almacen, monkeypatch):
    monkeypatch.setitem(CONFIG, "peticiones_simultaneas", 1)
    avisos = []

    def al_avanzar(texto):
        avisos.append(texto)
        if texto == "Sección 3 de 6":
            t.cancelar()

    t, simulado = traductor(tmp_path, almacen, SEIS, al_avanzar=al_avanzar)
    r = t.traducir()
    assert r.cancelada and len(simulado.peticiones) == 2
    vistas = tr.vista_de_secciones(almacen, t.huella)
    assert [v.estado for v in vistas] == [alm.LISTA, alm.LISTA] + [alm.PENDIENTE] * 4
    assert vistas[0].texto and vistas[1].texto
    assert avisos[0] == "Sección 1 de 6" and "Sección 3 de 6" in avisos


# ---------------------------------------------------------------- FR-03-005
def test_fr_03_005_ca1_con_2_de_6_la_estimacion_y_las_peticiones_cubren_las_4_pendientes(tmp_path, almacen):
    t, simulado = traductor(tmp_path, almacen, SEIS)
    t.traducir([1, 2])
    assert [v.estado for v in tr.vista_de_secciones(almacen, t.huella)][:2] == [alm.LISTA, alm.LISTA]
    pendientes = t.paginas_pendientes()
    assert pendientes == [3, 4, 5, 6]
    assert t.estimar().tokens_entrada == 4 * CONFIG["est_tokens_entrada_por_pagina"]
    t.traducir()
    assert len(simulado.peticiones) == 2 + 4
    assert sorted(texto_de_la_peticion(p).split("Section value ")[1][:5] for p in simulado.peticiones[2:6]) == \
        ["30.35", "40.45", "50.55", "60.65"]


def test_fr_03_005_ca2_completa_tras_reiniciar_aparece_y_no_pide_nada(tmp_path):
    ruta = tmp_path / "data" / "z.db"
    with Almacen(ruta) as a:
        t, _ = traductor(tmp_path, a, SEIS)
        t.traducir()
        huella = t.huella
    with Almacen(ruta) as a:                         # la aplicación se reinicia
        t2, simulado2 = traductor(tmp_path, a, SEIS)
        assert t2.paginas_pendientes() == [] and t2.estimar().tokens_entrada == 0
        r = t2.traducir()
        vistas = tr.vista_de_secciones(a, huella)
    assert simulado2.peticiones == [] and r.completa
    assert [v.estado for v in vistas] == [alm.LISTA] * 6 and all(v.texto for v in vistas)


# ---------------------------------------------------------------- FR-06-002 y FR-06-003
def test_fr_06_002_ca4_una_seccion_de_3_paginas_son_3_peticiones_unidas_en_orden(tmp_path, almacen):
    doc = DocumentoPdf(pdf_plano(tmp_path / "plano.pdf", 3))
    simulado = modelo_eco()
    t = tr.Traductor(Modelo(simulado), doc, almacen)
    t.traducir()
    vistas = tr.vista_de_secciones(almacen, t.huella)
    assert len(simulado.peticiones) == 3 and len(vistas) == 1 and vistas[0].paginas == (1, 2, 3)
    texto = vistas[0].texto
    assert texto.index("Page marker 100") < texto.index("Page marker 200") < texto.index("Page marker 300")


def test_fr_06_002_ca5_y_ca6_una_pagina_cortada_no_da_la_seccion_por_completa(tmp_path, almacen):
    t, simulado = traductor(tmp_path, almacen, extra={2: "CORTA-SIEMPRE"})
    r = t.traducir()
    vistas = tr.vista_de_secciones(almacen, t.huella)
    assert not r.completa and vistas[1].estado == alm.FALLIDA
    pagina = almacen.pagina(t.huella, 2)
    assert (pagina["estado"], pagina["continuaciones"]) == (alm.FALLIDA, 2)
    assert pagina["texto_es"].startswith("mitad de la página"), "lo ya traducido de ella se conserva"
    assert t.paginas_de_seccion_pendientes(2) == [2]


def test_fr_06_003_ca1_y_ca2_rechazo_de_la_seccion_2_y_reintento_con_otro_modelo(tmp_path, almacen):
    t, simulado = traductor(tmp_path, almacen, extra={2: "RECHAZA"})
    t.traducir()
    vistas = tr.vista_de_secciones(almacen, t.huella)
    assert [v.estado for v in vistas] == [alm.LISTA, alm.RECHAZADA, alm.LISTA, alm.LISTA]
    assert vistas[1].aviso == "El modelo declinó procesar esta parte. Puedes reintentar con otro modelo."
    assert almacen.pagina(t.huella, 2)["texto_es"] == "", "un rechazo no se guarda como traducción"

    otro = ModeloSimulado("\n## 2 Método\n" + "palabra " * 300 + "Section value 20.25 holds.")
    t2 = tr.Traductor(Modelo(otro, "claude-sonnet-5-5"), DocumentoPdf(tmp_path / "doc.pdf"), almacen)
    assert t2.paginas_de_seccion_pendientes(2) == [2]
    t2.traducir(t2.paginas_de_seccion_pendientes(2))
    vistas = tr.vista_de_secciones(almacen, t.huella)
    assert len(otro.peticiones) == 1 and otro.peticiones[0]["model"] == "claude-sonnet-5-5"
    assert vistas[1].estado == alm.LISTA and "claude-sonnet-5-5" in vistas[1].marca
    assert "claude-haiku-5-5" in vistas[0].marca and "sonnet" not in vistas[0].marca


def test_fr_06_003_ca4_tras_un_rechazo_el_sistema_no_reintenta_solo(tmp_path, almacen):
    t, simulado = traductor(tmp_path, almacen, extra={2: "RECHAZA"})
    t.traducir()
    assert len(simulado.peticiones) == 4 and {p["model"] for p in simulado.peticiones} == {"claude-haiku-5-5"}


# ---------------------------------------------------------------- cifras, contexto y concurrencia
def test_fr_04_005_y_fr_04_006_ca1_una_cifra_alterada_marca_la_seccion_con_m09(tmp_path, almacen):
    t, _ = traductor(tmp_path, almacen, extra={3: "ALTERA 94.3 here."})
    t.traducir()
    vistas = tr.vista_de_secciones(almacen, t.huella)
    assert [v.estado for v in vistas] == [alm.LISTA, alm.LISTA, alm.MARCADA, alm.LISTA]
    assert vistas[2].cifras_faltantes == ("94.3",)
    assert vistas[2].aviso == "Revisa las cifras de esta sección: faltan 1 del original (94.3)."
    assert vistas[2].texto, "una sección marcada sigue disponible"


def test_dd_008_cada_peticion_lleva_una_pagina_y_el_contexto_de_sus_vecinas(tmp_path, almacen):
    t, simulado = traductor(tmp_path, almacen)
    t.traducir([2])
    contenido = simulado.peticiones[0]["messages"][0]["content"]
    assert [b["type"] for b in contenido] == ["document", "text"]
    assert "Section value 20.25" in texto_de_la_peticion(simulado.peticiones[0])
    contexto = contenido[1]["text"]
    assert "Final de la página anterior (contexto, no lo traduzcas)" in contexto and "Section value 10.15 holds" in contexto
    assert "Inicio de la página siguiente (contexto, no lo traduzcas)" in contexto and "3 Results" in contexto
    assert "solo como contexto para entender esas frases partidas" in simulado.peticiones[0]["system"]


def test_adr_0004_tres_peticiones_a_la_vez_y_ninguna_pagina_perdida(tmp_path, almacen):
    doc = DocumentoPdf(pdf_plano(tmp_path / "largo.pdf", 20))
    simulado = modelo_eco()
    t = tr.Traductor(Modelo(simulado), doc, almacen)
    r = t.traducir()
    assert (r.paginas_hechas, len(simulado.peticiones)) == (20, 20) and r.completa
    assert CONFIG["peticiones_simultaneas"] == 3
    operacion = almacen.operaciones(t.huella)[0]
    assert operacion["real_usd"] == pytest.approx(r.usd) and operacion["estimado_usd"] is not None


# ---------------------------------------------------------------- FR-04-001 a FR-04-003: marcas y armado
def test_fr_04_001_a_003_la_instruccion_pide_las_marcas_de_tabla_figura_y_ecuacion():
    for marca in ("Descripción para voz:", "Descripción de la figura:", "Para voz:", "[NOTA AL PIE]", "[ilegible]"):
        assert marca in tr.INSTRUCCION
    assert "todos sus valores, cada uno en su fila y su columna" in tr.INSTRUCCION
    assert "Una celda vacía o con un guion se queda vacía o con el guion" in tr.INSTRUCCION
    assert "di que no es legible y no des ninguna cifra" in tr.INSTRUCCION
    assert "con su número entre paréntesis" in tr.INSTRUCCION


TABLA = ("Tabla 2: Exactitud por modelo\n\n| Modelo | Exactitud |\n|---|---|\n| BERT | 94.3 |\n| LSTM | 88.1 |\n| CNN | - |\n\n"
         "Descripción para voz: Tabla 2, exactitud por modelo. Compara tres modelos; el más alto es BERT, exactitud: 94.3.")


def test_fr_04_001_ca4_las_cifras_de_la_descripcion_estan_en_la_tabla():
    assert cifras.cifras_sin_respaldo(TABLA) == []
    assert cifras.cifras_sin_respaldo(TABLA.replace("exactitud: 94.3.", "exactitud: 95.1.")) == ["95.1"]
    assert cifras.cifras_sin_respaldo("Un párrafo con 12 y sin tablas.\n\nDescripción para voz: suelta 99.") == []


def test_armar_textos_reparte_una_pagina_compartida_sin_perder_ni_repetir():
    secciones = [{"orden": 1, "pagina_ini": 1, "pagina_fin": 2}, {"orden": 2, "pagina_ini": 2, "pagina_fin": 3},
                 {"orden": 3, "pagina_ini": 3, "pagina_fin": 3}]
    paginas = {1: "## Uno\nA1", 2: "A2 sigue\n## Dos\nB2", 3: "B3 sigue\n## Tres\nC3"}
    armado = tr.armar_textos(secciones, paginas)
    assert armado == {1: "## Uno\nA1 A2 sigue", 2: "## Dos\nB2 B3 sigue", 3: "## Tres\nC3"}
    # Si los encabezados no coinciden con lo esperado, la página entera va a la primera sección que la contiene.
    sin_marcas = tr.armar_textos(secciones, {1: "A1", 2: "A2 y B2 sin encabezado", 3: "B3 y C3"})
    assert sin_marcas == {1: "A1 A2 y B2 sin encabezado", 2: "B3 y C3", 3: ""}
    assert "".join(sin_marcas.values()).count("A2 y B2") == 1


# ---------------------------------------------------------------- DD-008 tras la medición de T-10 (CR-004)
def test_dd_008_una_frase_partida_entre_paginas_se_cose_al_armar():
    a = "Primer párrafo completo.\n\nLian et al. [14] utilizaron una red para aprender el embedding de la consulta,"
    b = "del usuario y del documento a la vez.\n\nSegundo párrafo de la página siguiente."
    assert tr.unir_paginas([a, b]) == ("Primer párrafo completo.\n\nLian et al. [14] utilizaron una red para aprender el embedding "
                                       "de la consulta, del usuario y del documento a la vez.\n\nSegundo párrafo de la página siguiente.")


def test_dd_008_las_notas_al_pie_pasan_detras_del_parrafo_cosido():
    a = "La frase queda a medias porque la página se acaba\n\n[NOTA AL PIE] 1 Nota de la primera página."
    b = "y sigue aquí hasta su punto.\n\nOtro párrafo."
    assert tr.unir_paginas([a, b]) == ("La frase queda a medias porque la página se acaba y sigue aquí hasta su punto.\n\n"
                                       "[NOTA AL PIE] 1 Nota de la primera página.\n\nOtro párrafo.")


def test_dd_008_no_se_cose_lo_que_no_es_una_frase_partida():
    assert tr.unir_paginas(["Frase cerrada.", "Otra frase."]) == "Frase cerrada.\n\nOtra frase."
    assert tr.unir_paginas(["Texto a medias", "## 2 Método\n\nTexto."]) == "Texto a medias\n\n## 2 Método\n\nTexto."
    assert tr.unir_paginas(["Texto a medias", "Fig. 1. Visión general."]) == "Texto a medias\n\nFig. 1. Visión general."
    assert tr.unir_paginas(["| a | b |\n|---|---|\n| 1 | 2 |", "sigue el texto."]) == "| a | b |\n|---|---|\n| 1 | 2 |\n\nsigue el texto."
    assert tr.unir_paginas([]) == "" and tr.unir_paginas(["solo una"]) == "solo una"


def test_dd_008_la_instruccion_pide_traducir_la_pagina_tal_como_esta():
    assert "Traduce exactamente lo que hay en esta página, de principio a fin" in tr.INSTRUCCION
    assert "no lo traduzcas ni lo añadas" in tr.INSTRUCCION


def test_dd_008_la_continuacion_puede_venir_detras_de_una_figura():
    a = "Un modelo preentrenado, equipado con una pérdida consciente de la posición"
    b = "Fig. 2. Visión general.\n\nDescripción de la figura: un diagrama.\n\nse alimenta con las características del usuario.\n\nOtro párrafo."
    assert tr.unir_paginas([a, b]) == ("Un modelo preentrenado, equipado con una pérdida consciente de la posición se alimenta con las "
                                       "características del usuario.\n\nFig. 2. Visión general.\n\nDescripción de la figura: un diagrama.\n\nOtro párrafo.")
    # Si tras la figura el texto empieza con mayúscula, no se asume que sea la continuación.
    c = "Fig. 2. Visión general.\n\nEl modelo se alimenta."
    assert tr.unir_paginas([a, c]) == a + "\n\n" + c
