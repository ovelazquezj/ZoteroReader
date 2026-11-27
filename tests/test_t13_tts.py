"""T-13: síntesis de voz con los motores simulados (FR-05-001, FR-05-006, FR-05-007, FR-07-004/CA2-3, BR-011)."""
import inspect

import pytest

from zoteroreader import tts


class Motores:
    """Motores falsos que anotan a dónde habría ido el texto."""

    def __init__(self, falla_edge=False, falla_sapi=False):
        self.falla_edge, self.falla_sapi = falla_edge, falla_sapi
        self.llamadas: list[tuple[str, str]] = []     # (motor, destino de red o "equipo")

    def _edge(self, texto, destino, voz, velocidad, volumen):
        self.llamadas.append(("edge", "speech.platform.bing.com"))
        if self.falla_edge:
            raise OSError("sin conexión")
        destino.write_bytes(b"MP3" * 1000)

    def _sapi(self, texto, destino, voz, velocidad, volumen):
        self.llamadas.append(("sapi", "equipo"))
        if self.falla_sapi:
            raise RuntimeError("SAPI no disponible")
        destino.write_bytes(b"WAV" * 1000)

    def como_dict(self):
        return {tts.EDGE: self._edge, tts.SAPI: self._sapi}


def decir(texto, tmp_path, motores, **kw):
    return tts.sintetizar(texto, dir_audio=tmp_path / "audio", motores=motores.como_dict(), **kw)


def test_fr_05_001_el_resumen_se_sintetiza_con_la_voz_principal(tmp_path):
    m = Motores()
    audio = decir("Problema. El artículo estudia 94.3.", tmp_path, m)
    assert (audio.motor, audio.reutilizado, audio.aviso) == ("edge", False, "")
    assert audio.ruta.exists() and audio.ruta.suffix == ".mp3" and audio.ruta.parent == tmp_path / "audio"


def test_fr_05_007_ca1_el_mismo_texto_se_reutiliza_sin_sintetizar(tmp_path):
    m = Motores()
    primero = decir("Texto del resumen.", tmp_path, m)
    segundo = decir("Texto del resumen.", tmp_path, m)
    assert segundo.reutilizado and segundo.ruta == primero.ruta and len(m.llamadas) == 1


def test_fr_05_007_ca2_si_cambia_el_texto_la_voz_o_la_velocidad_se_sintetiza_de_nuevo(tmp_path):
    m = Motores()
    base = decir("Texto.", tmp_path, m)
    otros = [decir("Texto distinto.", tmp_path, m), decir("Texto.", tmp_path, m, voz="es-ES-ElviraNeural"),
             decir("Texto.", tmp_path, m, velocidad="+20%")]
    assert len(m.llamadas) == 4 and len({base.ruta, *(o.ruta for o in otros)}) == 4
    assert not any(o.reutilizado for o in otros)


def test_fr_05_006_ca1_si_falla_la_voz_principal_se_usa_la_local_y_se_avisa(tmp_path):
    m = Motores(falla_edge=True)
    audio = decir("Texto.", tmp_path, m)
    assert audio.motor == "sapi" and audio.aviso == "Sin conexión para la voz neuronal: se usa la voz local."
    assert [motor for motor, _ in m.llamadas] == ["edge", "sapi"]
    assert not list((tmp_path / "audio").glob("*.mp3")), "no queda un archivo a medias"


def test_fr_05_006_ca2_si_fallan_las_dos_se_muestra_m10(tmp_path):
    with pytest.raises(tts.ErrorDeVoz) as e:
        decir("Texto.", tmp_path, Motores(falla_edge=True, falla_sapi=True))
    assert str(e.value) == "No se pudo generar la voz."
    assert list((tmp_path / "audio").iterdir()) == []


def test_fr_07_004_ca2_un_documento_confidencial_usa_la_voz_local_y_0_peticiones_en_linea(tmp_path):
    m = Motores()
    audio = decir("Resumen de un borrador no publicado.", tmp_path, m, confidencial=True)
    assert audio.motor == "sapi" and audio.aviso == ""
    assert m.llamadas == [("sapi", "equipo")], "la voz en línea ni se intenta"


def test_fr_07_004_ca3_confidencial_y_falla_la_voz_local_m10_sin_recurrir_a_la_voz_en_linea(tmp_path):
    m = Motores(falla_sapi=True)
    with pytest.raises(tts.ErrorDeVoz) as e:
        decir("Resumen confidencial.", tmp_path, m, confidencial=True)
    assert str(e.value) == "No se pudo generar la voz."
    assert m.llamadas == [("sapi", "equipo")]


def test_br_011_y_nfr_011_registro_de_destinos_de_una_sesion(tmp_path):
    m = Motores()
    for n in range(3):
        decir(f"Sección {n} de un documento normal.", tmp_path, m)
    for n in range(3):
        decir(f"Sección {n} de un documento confidencial.", tmp_path, m, confidencial=True)
    destinos_confidencial = {d for _, d in m.llamadas[3:]}
    assert {d for _, d in m.llamadas[:3]} == {"speech.platform.bing.com"}
    assert destinos_confidencial == {"equipo"}


def test_fr_07_004_un_audio_confidencial_no_reutiliza_el_de_la_voz_en_linea(tmp_path):
    m = Motores()
    normal = decir("El mismo texto.", tmp_path, m)
    confidencial = decir("El mismo texto.", tmp_path, m, confidencial=True)
    assert normal.ruta != confidencial.ruta and confidencial.motor == "sapi"


def test_fr_05_006_el_motor_local_elegido_no_intenta_la_voz_en_linea(tmp_path):
    m = Motores()
    audio = decir("Texto.", tmp_path, m, motor=tts.SAPI)
    assert audio.motor == "sapi" and audio.aviso == "" and m.llamadas == [("sapi", "equipo")]


def test_fr_07_003_ca1_solo_se_ofrecen_voces_en_espanol():
    assert tts.VOCES and all(codigo.startswith("es-") for codigo, _ in tts.VOCES)
    assert tts.VELOCIDADES["normal"] == "+0%" and set(tts.VELOCIDADES) == {"lenta", "normal", "rápida"}


def test_un_texto_vacio_no_se_sintetiza(tmp_path):
    m = Motores()
    with pytest.raises(tts.ErrorDeVoz):
        decir("   ", tmp_path, m)
    assert m.llamadas == []


def test_nfr_003_el_modulo_no_registra_el_texto():
    fuente = inspect.getsource(tts)
    assert "logging" not in fuente and "print(" not in fuente
