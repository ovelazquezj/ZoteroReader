"""T-04: lectura de Zotero (FR-01-001, FR-01-002, FR-01-003/CA4, NFR-002) con Zotero simulado."""
from pathlib import Path

import pytest

from tests.zotero_simulado import ZoteroSimulado
from zoteroreader import textos, zotero_local as zl
from zoteroreader.config import CONFIG
from zoteroreader.zotero_local import ApiLocalDesactivada, Biblioteca, ErrorZotero, ZoteroLocal, ZoteroNoResponde

MIA = Biblioteca("users/0", "Mi biblioteca")


@pytest.fixture
def sim():
    return ZoteroSimulado()


@pytest.fixture
def zotero(sim):
    z = ZoteroLocal(transporte=sim.transporte())
    yield z
    z.cerrar()


class Reloj:
    """Tiempo falso: `dormir` adelanta el reloj y puede encender Zotero al cabo de un rato."""

    def __init__(self, sim, enciende_a_los=None):
        self.ahora, self.sim, self.enciende_a_los = 0.0, sim, enciende_a_los

    def reloj(self):
        return self.ahora

    def dormir(self, s):
        self.ahora += s
        if self.enciende_a_los is not None and self.ahora >= self.enciende_a_los:
            self.sim.encendido = True


def nombres(colecciones):
    return [c.nombre for c in colecciones]


def por_nombre(colecciones, nombre):
    return next(c for c in colecciones if c.nombre == nombre)


# ---------------------------------------------------------------- FR-01-001
def test_fr_01_001_ca1_el_arbol_muestra_la_coleccion_y_su_subcoleccion(sim, zotero):
    investigacion = sim.coleccion("users/0", "Investigacion")
    sim.coleccion("users/0", "PHDjournal", madre=investigacion)
    arbol = zotero.colecciones(MIA)
    assert nombres(arbol) == ["Investigacion"]
    assert nombres(arbol[0].hijas) == ["PHDjournal"]
    assert arbol[0].hijas[0].madre == arbol[0].clave


def test_fr_01_001_ca2_zotero_cerrado_se_lanza_y_se_espera(sim, zotero):
    sim.coleccion("users/0", "Investigacion")
    sim.encendido = False
    lanzados, t = [], Reloj(sim, enciende_a_los=12)
    abierto = zotero.asegurar_disponible("C:/zotero.exe", lanzar=lanzados.append, dormir=t.dormir, reloj=t.reloj)
    assert abierto is True and lanzados == ["C:/zotero.exe"]
    assert nombres(zotero.colecciones(MIA)) == ["Investigacion"]


def test_fr_01_001_ca2_zotero_ya_abierto_no_se_lanza(sim, zotero):
    lanzados = []
    assert zotero.asegurar_disponible(lanzar=lanzados.append) is False
    assert lanzados == []


def test_fr_01_001_ca3_api_local_desactivada_da_m02(sim, zotero):
    sim.api_activa = False
    lanzados = []
    with pytest.raises(ApiLocalDesactivada):
        zotero.asegurar_disponible(lanzar=lanzados.append)
    assert lanzados == [], "Zotero está abierto: no hay que lanzarlo"
    assert "M-02" in textos.TEXTOS


def test_fr_01_001_ca3_api_desactivada_tras_lanzarlo(sim, zotero):
    sim.encendido, sim.api_activa = False, False
    t = Reloj(sim, enciende_a_los=3)
    with pytest.raises(ApiLocalDesactivada):
        zotero.asegurar_disponible(lanzar=lambda exe: None, dormir=t.dormir, reloj=t.reloj)


def test_fr_01_001_ca4_reintentar_llena_el_arbol_sin_reiniciar(sim, zotero):
    sim.coleccion("users/0", "Investigacion")
    sim.encendido = False
    t = Reloj(sim)
    with pytest.raises(ZoteroNoResponde):
        zotero.asegurar_disponible(lanzar=lambda exe: None, dormir=t.dormir, reloj=t.reloj)
    sim.encendido = True                       # el investigador abre Zotero y pulsa "Reintentar"
    assert zotero.asegurar_disponible(lanzar=lambda exe: None) is False
    assert nombres(zotero.colecciones(MIA)) == ["Investigacion"]


def test_fr_01_001_ca5_sin_respuesta_en_60_segundos_da_m01(sim, zotero):
    sim.encendido = False
    t = Reloj(sim)
    with pytest.raises(ZoteroNoResponde):
        zotero.asegurar_disponible(lanzar=lambda exe: None, dormir=t.dormir, reloj=t.reloj)
    assert CONFIG["zotero_espera_s"] == 60
    assert 60 <= t.ahora < 63, "espera los 60 segundos, y no más"


def test_fr_01_001_ca5_ejecutable_inexistente_da_m01(sim, zotero, tmp_path):
    sim.encendido = False
    with pytest.raises(ZoteroNoResponde):
        zotero.asegurar_disponible(str(tmp_path / "no-existe" / "zotero.exe"), dormir=lambda s: None)


def test_fr_01_001_ca6_mi_biblioteca_y_la_de_grupo_como_raices(sim, zotero):
    grupo = sim.grupo(1234567, "GrupoEjemplo")
    sim.coleccion("users/0", "Personal")
    sim.coleccion(grupo, "Investigacion")
    bibliotecas = zotero.bibliotecas()
    assert [(b.prefijo, b.nombre) for b in bibliotecas] == [("users/0", "Mi biblioteca"), ("groups/1234567", "GrupoEjemplo")]
    assert nombres(zotero.colecciones(bibliotecas[0])) == ["Personal"]
    assert nombres(zotero.colecciones(bibliotecas[1])) == ["Investigacion"]


def test_fr_01_001_mas_de_100_colecciones_se_leen_todas(sim, zotero):
    raiz = sim.coleccion("users/0", "Raíz")
    for n in range(230):
        sim.coleccion("users/0", f"Sub {n:03d}", madre=raiz)
    arbol = zotero.colecciones(MIA)
    assert len(arbol) == 1 and len(arbol[0].hijas) == 230
    assert nombres(arbol[0].hijas) == sorted(nombres(arbol[0].hijas))


# ---------------------------------------------------------------- FR-01-002
def test_fr_01_002_ca1_tres_documentos_y_solo_dos_con_marca_de_pdf(sim, zotero):
    col = sim.coleccion("users/0", "Lecturas")
    sim.documento("users/0", col, "Con PDF uno", autores=(("Ana", "Pérez"), ("Luis", "Soto")), fecha="2023-11-03")
    sim.documento("users/0", col, "Sin PDF", pdfs=0)
    sim.documento("users/0", col, "Con PDF dos")
    docs = zotero.documentos(MIA, por_nombre(zotero.colecciones(MIA), "Lecturas"))
    assert [(d.titulo, d.tiene_pdf) for d in docs] == [("Con PDF uno", True), ("Sin PDF", False), ("Con PDF dos", True)]
    assert (docs[0].autores, docs[0].anio, docs[0].publicacion) == (("Ana Pérez", "Luis Soto"), "2023", "Revista de Prueba")


def test_fr_01_002_ca2_coleccion_sin_documentos_queda_vacia(sim, zotero):
    sim.coleccion("users/0", "Vacía")
    assert zotero.documentos(MIA, zotero.colecciones(MIA)[0]) == []
    assert textos.TEXTOS["M-11"] == "Esta colección no tiene documentos."


def test_fr_01_002_ca3_ni_notas_ni_adjuntos_son_filas_y_el_pdf_suelto_si(sim, zotero):
    col = sim.coleccion("users/0", "Muestra")
    sim.documento("users/0", col, "Artículo", con_nota=True, con_html=True)
    sim.adjunto("users/0", col, "suelto.pdf")
    sim.adjunto("users/0", col, "captura suelta.html", tipo_contenido="text/html")
    sim.nota_suelta("users/0", col)
    docs = zotero.documentos(MIA, zotero.colecciones(MIA)[0])
    assert [d.titulo for d in docs] == ["Artículo", "suelto.pdf"]
    assert docs[1].es_pdf_suelto and docs[1].tiene_pdf and docs[1].pdfs[0].nombre == "suelto.pdf"
    assert len(docs[0].pdfs) == 1, "la captura HTML no cuenta como PDF"


def test_fr_01_002_ca4_subcolecciones_solo_con_la_casilla(sim, zotero):
    c2027 = sim.coleccion("users/0", "2027")
    muestra = sim.coleccion("users/0", "Muestra", madre=c2027)
    borradores = sim.coleccion("users/0", "Borradores", madre=muestra)
    for n in range(10):
        sim.documento("users/0", muestra, f"Documento {n}")
    sim.documento("users/0", borradores, "En una subcolección de segundo nivel")
    raiz = zotero.colecciones(MIA)[0]
    assert zotero.documentos(MIA, raiz, incluir_subcolecciones=False) == []
    con_casilla = zotero.documentos(MIA, raiz, incluir_subcolecciones=True)
    assert len(con_casilla) == 11
    assert len(zotero.documentos(MIA, raiz.hijas[0], incluir_subcolecciones=False)) == 10


def test_fr_01_002_ca5_de_fabrica_no_incluye_subcolecciones(sim, zotero):
    madre = sim.coleccion("users/0", "Madre")
    sim.documento("users/0", sim.coleccion("users/0", "Hija", madre=madre), "Solo en la hija")
    assert zotero.documentos(MIA, zotero.colecciones(MIA)[0]) == []


def test_fr_01_002_un_documento_en_dos_colecciones_aparece_una_vez(sim, zotero):
    madre = sim.coleccion("users/0", "Madre")
    hija = sim.coleccion("users/0", "Hija", madre=madre)
    clave = sim.documento("users/0", madre, "En las dos")
    sim.elementos["users/0"][0]["data"]["collections"].append(hija)
    docs = zotero.documentos(MIA, zotero.colecciones(MIA)[0], incluir_subcolecciones=True)
    assert [d.clave for d in docs] == [clave]


def test_fr_01_002_mas_de_100_documentos_se_leen_todos(sim, zotero):
    col = sim.coleccion("users/0", "Grande")
    for n in range(130):
        sim.documento("users/0", col, f"Doc {n}", pdfs=1 if n % 2 else 0)
    docs = zotero.documentos(MIA, zotero.colecciones(MIA)[0])
    assert len(docs) == 130 and sum(d.tiene_pdf for d in docs) == 65


# ---------------------------------------------------------------- FR-01-003/CA4
def test_fr_01_003_ca4_con_dos_pdf_el_primero_va_primero_y_el_otro_queda_disponible(sim, zotero):
    col = sim.coleccion("users/0", "Lecturas")
    sim.documento("users/0", col, "Dos PDF", pdfs=2)
    doc = zotero.documentos(MIA, zotero.colecciones(MIA)[0])[0]
    assert [p.nombre for p in doc.pdfs] == ["Dos PDF 1.pdf", "Dos PDF 2.pdf"]
    assert doc.pdfs[0].ruta.name == "Dos PDF 1.pdf" and doc.pdfs[0].ruta != doc.pdfs[1].ruta


def test_la_ruta_del_pdf_sale_del_enlace_file(sim, zotero):
    assert zl.ruta_de_enlace("file:///C:/Users/x/Zotero/storage/AB12CD34/Art%C3%ADculo%20uno.pdf") == \
        Path("C:/Users/x/Zotero/storage/AB12CD34/Artículo uno.pdf")
    for malo in ("", "http://ejemplo.org/a.pdf", "https://zotero.org/x.pdf", "file://servidor/compartido/a.pdf", "ftp://x/a.pdf"):
        assert zl.ruta_de_enlace(malo) is None, malo


def test_un_pdf_enlazado_por_url_no_cuenta_como_archivo(sim, zotero):
    col = sim.coleccion("users/0", "Lecturas")
    clave = sim.documento("users/0", col, "Solo enlace", pdfs=0)
    sim.adjunto("users/0", col, "en-la-web.pdf", madre=clave, modo="linked_url")
    assert zotero.documentos(MIA, zotero.colecciones(MIA)[0])[0].tiene_pdf is False


# ---------------------------------------------------------------- NFR-002 y robustez
def test_nfr_002_una_sesion_de_lectura_hace_0_escrituras(sim, zotero):
    grupo = sim.grupo(1, "Grupo")
    col = sim.coleccion(grupo, "Lecturas")
    sim.documento(grupo, col, "Doc", pdfs=2, con_nota=True)
    zotero.asegurar_disponible()
    for b in zotero.bibliotecas():
        for c in zotero.colecciones(b):
            zotero.documentos(b, c, incluir_subcolecciones=True)
    assert sim.peticiones and {metodo for metodo, _ in sim.peticiones} == {"GET"}
    assert len(zotero.registro) == len(sim.peticiones)
    assert all(m == "GET" and url.startswith("http://127.0.0.1:23119/api/") for m, url in zotero.registro)


def test_nfr_002_el_modulo_solo_escribe_por_una_puerta():
    fuente = Path(zl.__file__).read_text(encoding="utf-8")
    for verbo in (".put(", ".patch(", ".delete(", '"PUT"', '"PATCH"', '"DELETE"', ".request("):
        assert verbo not in fuente, verbo
    assert fuente.count(".post(") == 1, "una sola llamada de escritura, dentro de `_post`"
    assert fuente.count("self._post(") == 2, "solo `autorizar` y `crear_nota_hija` escriben"


def test_una_clave_de_coleccion_rara_no_llega_a_zotero(sim, zotero):
    with pytest.raises(ErrorZotero):
        zotero.documentos(MIA, zl.Coleccion("../../items", "x", None))
    assert sim.peticiones == []


def test_una_respuesta_inesperada_es_un_error_claro(sim, zotero):
    with pytest.raises(ErrorZotero):
        zotero.documentos(MIA, zl.Coleccion("NOEXISTE", "x", None))


def test_campos_ausentes_no_revientan(sim, zotero):
    col = sim.coleccion("users/0", "Lecturas")
    sim.elementos["users/0"].append({"key": "RARO0001", "data": {"itemType": "book", "collections": [col]}})
    doc = zotero.documentos(MIA, zotero.colecciones(MIA)[0])[0]
    assert (doc.titulo, doc.autores, doc.anio, doc.publicacion, doc.tiene_pdf) == ("", (), "", "", False)
