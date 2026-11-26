"""T-02: preferencias y secretos cifrados (FR-07-001, FR-07-002/CA1, NFR-003).

Usa DPAPI de verdad (es local, no usa la red) y una clave de prueba que no es una clave real.
"""
import json
import logging

import pytest

from zoteroreader import config
from zoteroreader.config import CONFIG, MASCARA_CLAVE, Preferencias

CLAVE_DE_PRUEBA = "sk-ant-prueba-NO-ES-UNA-CLAVE-REAL-0123456789"


@pytest.fixture
def ruta(tmp_path):
    return tmp_path / "data" / "config.json"


def test_fr_07_002_ca1_instalacion_nueva_usa_haiku_5_5(ruta):
    prefs = Preferencias.cargar(ruta)
    assert prefs.modelo == "claude-haiku-5-5" == CONFIG["modelo_fabrica"]
    assert not ruta.exists(), "cargar no debe escribir nada"


def test_fr_07_002_el_modelo_elegido_se_conserva_al_reabrir(ruta):
    prefs = Preferencias.cargar(ruta)
    prefs.modelo = "claude-sonnet-5-5"
    prefs.guardar()
    assert Preferencias.cargar(ruta).modelo == "claude-sonnet-5-5"


def test_fr_07_001_ca1_clave_valida_se_guarda_y_se_recupera(ruta):
    prefs = Preferencias.cargar(ruta)
    assert prefs.probar_y_guardar_clave(CLAVE_DE_PRUEBA, lambda c: True) is True
    assert Preferencias.cargar(ruta).get_clave_claude() == CLAVE_DE_PRUEBA


def test_fr_07_001_ca2_clave_rechazada_no_se_guarda(ruta):
    prefs = Preferencias.cargar(ruta)
    assert prefs.probar_y_guardar_clave(CLAVE_DE_PRUEBA, lambda c: False) is False
    assert not prefs.tiene_clave()
    assert not ruta.exists()


def test_fr_07_001_ca2_clave_rechazada_no_borra_la_anterior(ruta):
    prefs = Preferencias.cargar(ruta)
    prefs.probar_y_guardar_clave(CLAVE_DE_PRUEBA, lambda c: True)
    assert prefs.probar_y_guardar_clave("sk-ant-otra-mala", lambda c: False) is False
    assert Preferencias.cargar(ruta).get_clave_claude() == CLAVE_DE_PRUEBA


def test_fr_07_001_ca2_clave_vacia_no_se_prueba_ni_se_guarda(ruta):
    llamadas = []
    prefs = Preferencias.cargar(ruta)
    assert prefs.probar_y_guardar_clave("   ", lambda c: llamadas.append(c) or True) is False
    assert llamadas == []


def test_fr_07_001_ca3_el_campo_no_muestra_la_clave(ruta):
    prefs = Preferencias.cargar(ruta)
    assert prefs.clave_para_mostrar() == ""
    prefs.probar_y_guardar_clave(CLAVE_DE_PRUEBA, lambda c: True)
    mostrado = Preferencias.cargar(ruta).clave_para_mostrar()
    assert mostrado == MASCARA_CLAVE
    assert not any(trozo in mostrado for trozo in (CLAVE_DE_PRUEBA, CLAVE_DE_PRUEBA[-4:], "sk-"))


def test_nfr_003_la_clave_no_esta_en_claro_en_disco_ni_en_registros(ruta, caplog):
    with caplog.at_level(logging.DEBUG):
        prefs = Preferencias.cargar(ruta)
        prefs.probar_y_guardar_clave(CLAVE_DE_PRUEBA, lambda c: True)
        prefs.set_clave_zotero(CLAVE_DE_PRUEBA + "-zotero")
        prefs.guardar()
        recargadas = Preferencias.cargar(ruta)
    for archivo in ruta.parent.iterdir():
        assert CLAVE_DE_PRUEBA.encode("utf-8") not in archivo.read_bytes(), archivo.name
    assert [p.name for p in ruta.parent.iterdir()] == ["config.json"], "no queda archivo temporal"
    assert CLAVE_DE_PRUEBA not in caplog.text
    assert CLAVE_DE_PRUEBA not in repr(prefs) + repr(recargadas) + str(prefs)
    assert recargadas.get_clave_zotero() == CLAVE_DE_PRUEBA + "-zotero"


def test_nfr_003_cada_secreto_tiene_su_dominio(ruta):
    prefs = Preferencias.cargar(ruta)
    prefs.set_clave_claude(CLAVE_DE_PRUEBA)
    prefs.clave_zotero_cifrada = prefs.clave_claude_cifrada
    assert prefs.get_clave_zotero() == ""


def test_nfr_003_un_dato_cifrado_danado_no_revienta(ruta):
    prefs = Preferencias.cargar(ruta)
    prefs.clave_claude_cifrada = "esto-no-es-un-blob"
    assert prefs.get_clave_claude() == ""
    assert not prefs.tiene_clave()


def test_borrar_la_clave(ruta):
    prefs = Preferencias.cargar(ruta)
    prefs.set_clave_claude(CLAVE_DE_PRUEBA)
    prefs.set_clave_claude("")
    assert prefs.clave_claude_cifrada == ""


@pytest.mark.parametrize("contenido", ["{esto no es json", "[1, 2]", ""])
def test_archivo_de_preferencias_danado_vuelve_a_fabrica(ruta, contenido):
    ruta.parent.mkdir(parents=True)
    ruta.write_text(contenido, encoding="utf-8")
    assert Preferencias.cargar(ruta) == Preferencias()


def test_valores_desconocidos_o_de_otro_tipo_se_ignoran(ruta):
    ruta.parent.mkdir(parents=True)
    ruta.write_text(json.dumps({"modelo": 7, "volumen_voz": "alto", "voz": "es-ES-AlvaroNeural",
                                "campo_de_otra_version": True, "ruta": "C:/otro/lado.json"}), encoding="utf-8")
    prefs = Preferencias.cargar(ruta)
    assert prefs.modelo == CONFIG["modelo_fabrica"]
    assert prefs.volumen_voz == 80
    assert prefs.voz == "es-ES-AlvaroNeural"
    assert prefs.ruta == ruta


def test_modelo_vacio_vuelve_al_de_fabrica(ruta):
    ruta.parent.mkdir(parents=True)
    ruta.write_text(json.dumps({"modelo": "  "}), encoding="utf-8")
    assert Preferencias.cargar(ruta).modelo == CONFIG["modelo_fabrica"]


def test_los_datos_viven_en_data_que_no_se_versiona():
    assert config.RUTA_CONFIG.parent == config.DIR_DATOS == config.RAIZ / "data"
    assert "data/" in (config.RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()
