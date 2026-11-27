"""CR-006: el programa como ejecutable para Windows y Linux (NFR-012, NFR-003)."""
import sys
import types
from pathlib import Path

import pytest

from zoteroreader import __main__ as principal
from zoteroreader import config
from zoteroreader.config import CONFIG, Preferencias

SECRETO = "sk-ant-prueba-NO-ES-UNA-CLAVE-REAL-linux"


def test_nfr_012_desde_el_codigo_fuente_los_datos_van_junto_al_proyecto():
    assert config.carpeta_de_datos(empaquetado=False) == config.RAIZ / "data"


def test_nfr_012_el_ejecutable_guarda_los_datos_en_la_carpeta_del_usuario():
    windows = config.carpeta_de_datos(True, "nt", {"LOCALAPPDATA": "C:/Users/x/AppData/Local"})
    linux = config.carpeta_de_datos(True, "posix", {"XDG_DATA_HOME": "/home/x/.datos"})
    linux_de_fabrica = config.carpeta_de_datos(True, "posix", {})
    assert windows == Path("C:/Users/x/AppData/Local/ZoteroReader")
    assert linux == Path("/home/x/.datos/ZoteroReader")
    assert linux_de_fabrica == Path.home() / ".local" / "share" / "ZoteroReader"
    assert config.RAIZ not in windows.parents and config.RAIZ not in linux.parents, "nunca dentro del ejecutable"


@pytest.fixture
def linux_con_llavero(monkeypatch):
    """Simula un equipo sin DPAPI y con un llavero del sistema."""
    guardado = {}
    llavero = types.SimpleNamespace(
        set_password=lambda app, dominio, valor: guardado.__setitem__((app, dominio), valor),
        get_password=lambda app, dominio: guardado.get((app, dominio)))
    monkeypatch.setattr(config, "win32crypt", None)
    monkeypatch.setitem(sys.modules, "keyring", llavero)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return guardado


def test_nfr_003_en_linux_la_clave_va_al_llavero_y_nunca_al_disco(linux_con_llavero, tmp_path):
    prefs = Preferencias.cargar(tmp_path / "config.json")
    assert prefs.probar_y_guardar_clave(SECRETO, lambda c: True)
    assert linux_con_llavero == {("ZoteroReader", "claude-api-key"): SECRETO}
    en_disco = (tmp_path / "config.json").read_text(encoding="utf-8")
    assert SECRETO not in en_disco and '"clave_claude_cifrada": "llavero:claude-api-key"' in en_disco
    recargadas = Preferencias.cargar(tmp_path / "config.json")
    assert recargadas.get_clave_claude() == SECRETO and recargadas.clave_para_mostrar() == config.MASCARA_CLAVE
    assert SECRETO not in repr(recargadas)


def test_nfr_003_en_linux_sin_llavero_no_se_guarda_y_se_explica(monkeypatch, tmp_path):
    def sin_llavero(*_a):
        raise RuntimeError("no hay Secret Service")

    monkeypatch.setattr(config, "win32crypt", None)
    monkeypatch.setitem(sys.modules, "keyring", types.SimpleNamespace(set_password=sin_llavero, get_password=sin_llavero))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    prefs = Preferencias.cargar(tmp_path / "config.json")
    with pytest.raises(RuntimeError) as e:
        prefs.probar_y_guardar_clave(SECRETO, lambda c: True)
    assert "llavero del sistema" in str(e.value) and "ANTHROPIC_API_KEY" in str(e.value) and SECRETO not in str(e.value)
    assert not (tmp_path / "config.json").exists() and not prefs.tiene_clave()
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRETO)        # la alternativa: la clave viene del entorno, sin guardarse
    assert prefs.get_clave_claude() == SECRETO and prefs.tiene_clave()


def test_nfr_003_en_windows_la_variable_de_entorno_no_se_usa(monkeypatch, tmp_path):
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRETO)
    assert not Preferencias.cargar(tmp_path / "config.json").tiene_clave(), "en Windows manda solo lo guardado con DPAPI"


def test_nfr_012_el_ejecutable_de_zotero(monkeypatch, tmp_path):
    assert Preferencias().ejecutable_de_zotero() == CONFIG["zotero_exe"], "en Windows, la ruta del diseño"
    assert Preferencias(zotero_exe="D:/Zotero/zotero.exe").ejecutable_de_zotero() == "D:/Zotero/zotero.exe"
    monkeypatch.setattr(config.shutil, "which", lambda nombre: "/usr/bin/zotero" if nombre == "zotero" else None)
    assert Preferencias().ejecutable_de_zotero("posix") == "/usr/bin/zotero"
    monkeypatch.setattr(config.shutil, "which", lambda nombre: None)
    assert Preferencias().ejecutable_de_zotero("posix") == "zotero", "si no se encuentra, se intenta por nombre y falla con M-01"
    assert Preferencias(zotero_exe="/opt/mi/zotero").ejecutable_de_zotero("posix") == "/opt/mi/zotero"


def test_nfr_012_version_y_autoprueba(tmp_path, capsys):
    assert principal.main(["--version"]) == 0
    assert capsys.readouterr().out.strip().startswith("ZoteroReader 1.")
    informe = tmp_path / "autoprueba.txt"
    assert principal.main(["--autoprueba", str(informe)]) == 0
    texto = informe.read_text(encoding="utf-8")
    assert texto.count("[ok]") == 9 and "[FALLA]" not in texto and texto.strip().endswith("RESULTADO: todo en orden")
    assert not list((config.DIR_DATOS).glob("prueba*")), "la autoprueba no toca los datos del usuario"
