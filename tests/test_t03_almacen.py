"""T-03: almacén SQLite (FR-02-002, FR-03-005, BR-010, NFR-010). Sin red y sin modelo."""
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from zoteroreader import almacen as alm
from zoteroreader import textos
from zoteroreader.almacen import Almacen, huella_pdf

RAIZ = Path(__file__).resolve().parent.parent
H = "a" * 64


@pytest.fixture
def ruta(tmp_path):
    return tmp_path / "data" / "zoteroreader.db"


def seis_secciones(a: Almacen, huella: str = H) -> None:
    a.registrar_documento(huella, biblioteca="grupo:1", clave_item="ITEM1", titulo="Artículo", paginas=6)
    a.definir_secciones(huella, [(f"Sección {n}", n, n) for n in range(1, 7)])


def traducir(a: Almacen, numeros, huella: str = H) -> None:
    for n in numeros:
        a.guardar_pagina(huella, n, texto_es=f"Texto de la página {n}", modelo="claude-haiku-5-5",
                         tokens_entrada=3900, tokens_salida=6000, usd=0.0034)


# ---------------------------------------------------------------- FR-02-002
def test_fr_02_002_ca1_el_resumen_sigue_tras_cerrar_y_abrir(ruta):
    with Almacen(ruta) as a:
        a.guardar_resumen(H, texto="Uno dos tres cuatro", modelo="claude-haiku-5-5", tokens_entrada=10, tokens_salida=20, usd=0.01)
    with Almacen(ruta) as a:
        r = a.resumen(H)
    assert r["texto"] == "Uno dos tres cuatro" and r["palabras"] == 4
    assert textos.f03(r["modelo"]) == "Generado por IA (claude-haiku-5-5). No lo cites: verifica contra el original."


def test_fr_02_002_ca2_el_resumen_nuevo_sustituye_al_anterior(ruta):
    with Almacen(ruta) as a:
        a.guardar_resumen(H, texto="Primero", modelo="claude-haiku-5-5")
        a.guardar_resumen(H, texto="Segundo resumen", modelo="claude-sonnet-5-5")
        r = a.resumen(H)
    assert (r["texto"], r["modelo"], r["palabras"]) == ("Segundo resumen", "claude-sonnet-5-5", 2)


def test_fr_02_002_documento_sin_resumen(ruta):
    with Almacen(ruta) as a:
        assert a.resumen(H) is None


# ---------------------------------------------------------------- FR-03-005
def test_fr_03_005_ca1_con_2_de_6_quedan_4_pendientes(ruta):
    with Almacen(ruta) as a:
        seis_secciones(a)
        traducir(a, [1, 2])
    with Almacen(ruta) as a:
        assert a.paginas_pendientes(H, list(range(1, 7))) == [3, 4, 5, 6]


def test_fr_03_005_ca2_completa_tras_reiniciar_no_deja_nada_pendiente(ruta):
    with Almacen(ruta) as a:
        seis_secciones(a)
        traducir(a, range(1, 7))
    with Almacen(ruta) as a:
        assert a.paginas_pendientes(H, list(range(1, 7))) == []
        assert [p["texto_es"] for p in a.paginas(H)] == [f"Texto de la página {n}" for n in range(1, 7)]
        assert len(a.secciones(H)) == 6


def test_fr_03_005_fallida_rechazada_o_en_curso_cuentan_como_pendientes(ruta):
    with Almacen(ruta) as a:
        traducir(a, [1])
        a.guardar_pagina(H, 2, estado=alm.FALLIDA, error="red")
        a.guardar_pagina(H, 3, estado=alm.RECHAZADA)
        a.guardar_pagina(H, 4, estado=alm.EN_CURSO)
        assert a.paginas_pendientes(H, [4, 3, 2, 1, 5]) == [2, 3, 4, 5]


def test_fr_03_005_reintentar_una_pagina_fallida_la_deja_hecha(ruta):
    with Almacen(ruta) as a:
        a.guardar_pagina(H, 2, estado=alm.FALLIDA, error="red")
        traducir(a, [2])
        p = a.pagina(H, 2)
    assert (p["estado"], p["error"], p["texto_es"]) == (alm.HECHA, "", "Texto de la página 2")


# ---------------------------------------------------------------- BR-010
def test_br_010_si_el_pdf_cambia_lo_guardado_deja_de_usarse(ruta, tmp_path):
    pdf = tmp_path / "articulo.pdf"
    pdf.write_bytes(b"%PDF-1.7 contenido original")
    antes = huella_pdf(pdf)
    with Almacen(ruta) as a:
        a.guardar_resumen(antes, texto="Resumen del original", modelo="claude-haiku-5-5")
        traducir(a, [1, 2], huella=antes)
        pdf.write_bytes(b"%PDF-1.7 contenido corregido")
        despues = huella_pdf(pdf)
        assert despues != antes
        assert a.resumen(despues) is None
        assert a.paginas(despues) == []
        assert a.paginas_pendientes(despues, [1, 2]) == [1, 2]
        assert a.resumen(antes) is not None, "lo del PDF anterior no se borra"


def test_br_010_la_huella_es_del_contenido_no_del_nombre(tmp_path):
    a, b = tmp_path / "a.pdf", tmp_path / "otro nombre.pdf"
    a.write_bytes(b"x" * 3_000_000)
    b.write_bytes(b"x" * 3_000_000)
    assert huella_pdf(a) == huella_pdf(b) and len(huella_pdf(a)) == 64


def test_br_010_dos_pdf_del_mismo_documento_guardan_por_separado(ruta):
    otro = "b" * 64
    with Almacen(ruta) as a:
        a.guardar_resumen(H, texto="Del primer PDF", modelo="m")
        a.guardar_resumen(otro, texto="Del segundo PDF", modelo="m")
        assert a.resumen(H)["texto"] == "Del primer PDF"
        assert a.resumen(otro)["texto"] == "Del segundo PDF"


# ---------------------------------------------------------------- NFR-010
GUION_CIERRE_BRUSCO = """
import os, sys
sys.path.insert(0, sys.argv[2])
from zoteroreader.almacen import Almacen
a = Almacen(sys.argv[1])
a.definir_secciones("H", [("S%d" % n, n, n) for n in range(1, 7)])
for n in (1, 2, 3):
    a.guardar_pagina("H", n, texto_es="pagina %d" % n, modelo="m")
# La página 4 queda a medias: transacción abierta, sin confirmar, y el proceso muere.
a._con.execute("BEGIN")
a._con.execute("INSERT INTO pagina (huella, numero, estado, texto_es) VALUES ('H', 4, 'hecha', 'a medias')")
os._exit(1)
"""


def test_nfr_010_un_cierre_a_mitad_de_la_traduccion_no_pierde_lo_terminado(ruta):
    ruta.parent.mkdir(parents=True)
    r = subprocess.run([sys.executable, "-c", GUION_CIERRE_BRUSCO, str(ruta), str(RAIZ)], capture_output=True, text=True)
    assert r.returncode == 1, r.stderr
    with Almacen(ruta) as a:
        assert [(p["numero"], p["texto_es"]) for p in a.paginas("H")] == [(1, "pagina 1"), (2, "pagina 2"), (3, "pagina 3")]
        assert a.paginas_pendientes("H", list(range(1, 7))) == [4, 5, 6]
        assert len(a.secciones("H")) == 6


def test_nfr_010_un_fallo_o_un_rechazo_no_borra_las_paginas_hechas(ruta):
    with Almacen(ruta) as a:
        traducir(a, [1, 2])
        a.guardar_pagina(H, 3, estado=alm.FALLIDA, error="No se pudo contactar al modelo")
        a.guardar_pagina(H, 4, estado=alm.RECHAZADA)
    with Almacen(ruta) as a:
        assert [p["estado"] for p in a.paginas(H)] == [alm.HECHA, alm.HECHA, alm.FALLIDA, alm.RECHAZADA]
        assert a.pagina(H, 1)["texto_es"] == "Texto de la página 1"


def test_adr_0004_tres_hilos_guardan_a_la_vez_sin_perder_paginas(ruta):
    with Almacen(ruta) as a:
        errores = []

        def trabajo(numeros):
            try:
                traducir(a, numeros)
            except Exception as e:  # pragma: no cover
                errores.append(e)

        hilos = [threading.Thread(target=trabajo, args=(range(i, 61, 3),)) for i in (1, 2, 3)]
        [h.start() for h in hilos]
        [h.join() for h in hilos]
        assert errores == []
        assert a.paginas_pendientes(H, list(range(1, 61))) == []


# ---------------------------------------------------------------- páginas y secciones
def test_el_ocr_y_la_traduccion_de_una_pagina_no_se_pisan(ruta):
    with Almacen(ruta) as a:
        a.guardar_ocr(H, 1, "94.3")
        a.guardar_pagina(H, 1, tipo="escaneada", texto_es="traducción")
        a.guardar_ocr(H, 2, "82.90")
        p1, p2 = a.pagina(H, 1), a.pagina(H, 2)
    assert (p1["texto_ocr"], p1["texto_es"], p1["estado"]) == ("94.3", "traducción", alm.HECHA)
    assert (p2["texto_ocr"], p2["estado"]) == ("82.90", alm.PENDIENTE)


def test_la_seccion_marcada_conserva_sus_cifras_faltantes(ruta):
    with Almacen(ruta) as a:
        seis_secciones(a)
        a.actualizar_seccion(H, 2, alm.MARCADA, ["94.3", "82.90"])
        a.definir_secciones(H, [(f"Sección {n}", n, n) for n in range(1, 7)])  # misma división: no se reinicia
    with Almacen(ruta) as a:
        s = a.secciones(H)[1]
    assert (s["estado"], s["cifras_faltantes"]) == (alm.MARCADA, ["94.3", "82.90"])


def test_una_division_distinta_reinicia_las_secciones(ruta):
    with Almacen(ruta) as a:
        seis_secciones(a)
        a.actualizar_seccion(H, 1, alm.LISTA)
        a.definir_secciones(H, [("Todo", 1, 6)])
        assert [(s["titulo"], s["estado"]) for s in a.secciones(H)] == [("Todo", alm.PENDIENTE)]


def test_estados_y_tipos_desconocidos_se_rechazan(ruta):
    with Almacen(ruta) as a:
        with pytest.raises(ValueError):
            a.guardar_pagina(H, 1, estado="terminada")
        with pytest.raises(ValueError):
            a.guardar_pagina(H, 1, tipo="imagen")
        with pytest.raises(ValueError):
            a.actualizar_seccion(H, 1, "ok")


def test_un_texto_con_comillas_y_sql_se_guarda_literal(ruta):
    raro = "'); DROP TABLE pagina; -- <b>x</b>"
    with Almacen(ruta) as a:
        a.registrar_documento(H, titulo=raro)
        a.guardar_pagina(H, 1, texto_es=raro)
        assert a.documento(H)["titulo"] == raro
        assert a.pagina(H, 1)["texto_es"] == raro


# ---------------------------------------------------------------- documento y marca de confidencial
def test_fr_07_004_ca4_la_marca_de_confidencial_sigue_tras_reabrir(ruta):
    with Almacen(ruta) as a:
        seis_secciones(a)
        assert a.es_confidencial(H) is False
        a.marcar_confidencial(H, True)
    with Almacen(ruta) as a:
        assert a.es_confidencial(H) is True
        a.registrar_documento(H, biblioteca="grupo:1", clave_item="ITEM1", titulo="Artículo", paginas=6)
        assert a.es_confidencial(H) is True, "volver a elegirlo no quita la marca"
        a.marcar_confidencial(H, False)
        assert a.es_confidencial(H) is False


def test_fr_07_004_la_marca_es_del_documento_y_sobrevive_a_un_pdf_nuevo(ruta):
    nuevo = "c" * 64
    with Almacen(ruta) as a:
        seis_secciones(a)
        a.marcar_confidencial(H, True)
        a.registrar_documento(nuevo, biblioteca="grupo:1", clave_item="ITEM1", titulo="Artículo", paginas=7)
        assert a.es_confidencial(nuevo) is True
        a.registrar_documento("d" * 64, biblioteca="grupo:1", clave_item="OTRO", titulo="Otro")
        assert a.es_confidencial("d" * 64) is False
        a.marcar_confidencial(nuevo, False)
        assert a.es_confidencial(H) is False


def test_marcar_un_documento_no_registrado_es_un_error(ruta):
    with Almacen(ruta) as a:
        with pytest.raises(KeyError):
            a.marcar_confidencial(H, True)


def test_fr_06_004_operacion_con_estimado_y_real(ruta):
    with Almacen(ruta) as a:
        i = a.registrar_operacion(H, "traducir", "claude-haiku-5-5", 0.06)
        a.cerrar_operacion(i, 0.058)
        op = a.operaciones(H)[0]
    assert (op["tipo"], op["estimado_usd"], op["real_usd"]) == ("traducir", 0.06, 0.058)
