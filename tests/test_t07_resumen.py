"""T-07: el resumen (FR-02-001, FR-06-002/CA3, BR-005, BR-006), con el modelo simulado."""
import pymupdf
import pytest

from tests.modelo_simulado import ModeloSimulado, Respuesta, error_de_red
from zoteroreader import modelo as mod
from zoteroreader import resumen as res
from zoteroreader.config import CONFIG, Preferencias
from zoteroreader.modelo import Modelo
from zoteroreader.pdfdoc import DocumentoPdf


def pdf(tmp_path, paginas=3):
    doc = pymupdf.open()
    for n in range(paginas):
        doc.new_page().insert_textbox(pymupdf.Rect(72, 72, 520, 400), f"Page {n + 1}. We report an accuracy of 94.3% " * 6)
    ruta = tmp_path / f"doc{paginas}.pdf"
    doc.save(ruta)
    return DocumentoPdf(ruta)


def resumen_de(palabras_por_apartado=70):
    return "\n\n".join(f"## {a}\n" + "palabra " * palabras_por_apartado for a in res.APARTADOS)


def test_fr_02_001_ca1_resumen_con_los_5_apartados_y_la_marca_del_modelo(tmp_path):
    simulado = ModeloSimulado(resumen_de(70))
    with pdf(tmp_path) as doc:
        r = res.resumir(Modelo(simulado, "claude-haiku-5-5"), doc)
    assert r.ok and list(res.apartados(r.texto)) == ["Problema", "Método", "Resultados", "Limitaciones", "Por qué importa"]
    assert r.apartados_faltantes == () and r.palabras == 350
    assert r.marca == "Generado por IA (claude-haiku-5-5). No lo cites: verifica contra el original."
    assert r.peticiones == 1 and len(simulado.peticiones) == 1
    enviado = simulado.peticiones[0]
    assert enviado["messages"][0]["content"][0]["type"] == "document", "se envía el documento completo"
    assert "español" in enviado["system"] and "exactamente como aparecen" in enviado["system"]
    assert all(a in enviado["system"] for a in res.APARTADOS)


def test_fr_02_001_ca2_sin_clave_se_muestra_m06_y_no_se_pide_nada(tmp_path):
    simulado = ModeloSimulado()
    prefs = Preferencias.cargar(tmp_path / "config.json")
    with pytest.raises(mod.FaltaClave) as e:
        mod.abrir(prefs, cliente=simulado)
    assert str(e.value) == "Falta la clave de la API de Claude. Captúrala en Configuración."
    assert simulado.peticiones == []


def test_fr_07_002_ca2_con_clave_se_usa_el_modelo_elegido(tmp_path):
    prefs = Preferencias.cargar(tmp_path / "config.json")
    prefs.set_clave_claude("sk-ant-prueba-no-real")
    prefs.modelo = "claude-sonnet-5-5"
    assert mod.abrir(prefs, cliente=ModeloSimulado()).modelo == "claude-sonnet-5-5"


def test_fr_02_001_ca4_hasta_450_palabras_sin_aviso_y_por_encima_solo_el_numero(tmp_path):
    with pdf(tmp_path) as doc:
        simulado = ModeloSimulado().responde(Respuesta(resumen_de(88)), Respuesta(resumen_de(104)))
        de_440 = res.resumir(Modelo(simulado), doc)
        de_520 = res.resumir(Modelo(simulado), doc)
    assert (de_440.palabras, de_440.aviso_extension) == (440, "")
    assert (de_520.palabras, de_520.aviso_extension, de_520.ok) == (520, "520 palabras", True)
    assert len(simulado.peticiones) == 2, "una petición por resumen: nunca se repite por la extensión"
    assert CONFIG["resumen_tolerancia"] == 450


def test_br_006_las_palabras_de_los_titulos_no_cuentan():
    assert res.contar_palabras("## Por qué importa\nuna dos tres\n\n## Método\ncuatro") == 4
    assert res.contar_palabras("sin títulos son cinco palabras") == 5


def test_br_006_un_resumen_sin_un_apartado_lo_dice(tmp_path):
    incompleto = "\n\n".join(f"## {a}\ntexto" for a in res.APARTADOS[:4])
    with pdf(tmp_path) as doc:
        r = res.resumir(Modelo(ModeloSimulado(incompleto)), doc)
    assert r.ok and r.apartados_faltantes == ("Por qué importa",)


def test_fr_06_002_ca3_un_documento_que_no_cabe_se_resume_por_tramos(tmp_path):
    simulado = ModeloSimulado().responde(Respuesta("Notas del tramo uno. 94.3"), Respuesta("Notas del tramo dos."),
                                         Respuesta("Notas del tramo tres."), Respuesta(resumen_de(70)))
    with pdf(tmp_path, paginas=60) as doc:
        r = res.resumir(Modelo(simulado), doc)
    assert r.ok and r.peticiones == 4 and r.apartados_faltantes == ()
    for enviado in simulado.peticiones:
        partes = enviado["messages"][0]["content"]
        assert len(partes) == 1
    tamanos = []
    for enviado in simulado.peticiones[:3]:
        import base64
        with pymupdf.open(stream=base64.b64decode(enviado["messages"][0]["content"][0]["source"]["data"]), filetype="pdf") as tramo:
            tamanos.append(tramo.page_count)
    assert tamanos == [25, 25, 10] and all(t * CONFIG["est_tokens_entrada_por_pagina"] <= 100_000 for t in tamanos)
    final = simulado.peticiones[3]["messages"][0]["content"][0]["text"]
    assert final.index("tramo uno") < final.index("tramo dos") < final.index("tramo tres") and "94.3" in final
    assert r.tokens_entrada == 4 * 3900 and r.tokens_salida == 4 * 6000


def test_fr_06_003_un_rechazo_o_un_fallo_no_dan_un_resumen(tmp_path):
    with pdf(tmp_path) as doc:
        rechazado = res.resumir(Modelo(ModeloSimulado().responde(Respuesta("", "refusal"))), doc)
        fallido = res.resumir(Modelo(ModeloSimulado().responde(Respuesta(error=error_de_red()))), doc)
    assert (rechazado.estado, rechazado.ok) == (mod.RECHAZADA, False)
    assert (fallido.estado, fallido.ok) == (mod.FALLIDA, False)


def test_un_tramo_rechazado_detiene_el_resumen_largo(tmp_path):
    simulado = ModeloSimulado().responde(Respuesta("Notas."), Respuesta("", "refusal"))
    with pdf(tmp_path, paginas=60) as doc:
        r = res.resumir(Modelo(simulado), doc)
    assert r.estado == mod.RECHAZADA and len(simulado.peticiones) == 2 and r.texto == ""
