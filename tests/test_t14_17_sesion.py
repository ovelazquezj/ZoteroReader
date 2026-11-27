"""T-14 a T-17: las reglas de la pantalla, probadas sobre la sesión, sin ventanas."""
import pytest

from tests.conftest import SEIS
from tests.modelo_simulado import Respuesta
from zoteroreader import almacen as alm
from zoteroreader import modelo as mod
from zoteroreader import resumen as res
from zoteroreader import tts
from zoteroreader.config import CONFIG
from zoteroreader.ui import sesion as ses

RESUMEN = "\n\n".join(f"## {a}\n" + "palabra " * 70 for a in res.APARTADOS)


# ---------------------------------------------------------------- T-14: elegir un documento
def test_fr_01_003_ca1_con_pdf_se_muestra_la_ficha_y_se_habilitan_las_operaciones(mundo):
    ficha = mundo.elegir(mundo.documento("Con PDF", autores=(("Ana", "Pérez"),), fecha="2023-01-01"))
    assert ficha.procesable and ficha.mensaje == "" and ficha.paginas == 5 and len(ficha.huella) == 64
    d = ficha.documento
    assert (d.titulo, d.autores, d.anio, d.publicacion) == ("Con PDF", ("Ana Pérez",), "2023", "Revista de Prueba")
    assert not ficha.puede_escuchar and not ficha.puede_escuchar_resumen and ficha.resumen is None


def test_fr_01_003_ca2_sin_pdf_se_muestra_m03_y_nada_se_habilita(mundo):
    ficha = mundo.elegir(mundo.documento("Sin PDF", pdfs=0))
    assert ficha.mensaje == "Este documento no tiene un PDF adjunto." and not ficha.procesable
    with pytest.raises(ses.SinDocumento):
        mundo.sesion.preparar("resumir")
    assert mundo.modelo.peticiones == []


def test_fr_01_004_ca3_pdf_ausente_del_disco_m05(mundo):
    ficha = mundo.elegir(mundo.documento("Borrado", crear_archivo=False))
    assert ficha.mensaje == "No se encontró el archivo PDF de este documento." and not ficha.procesable


def test_fr_01_003_ca3_cambiar_de_documento_cancela_la_traduccion_y_conserva_lo_terminado(mundo, monkeypatch):
    monkeypatch.setitem(CONFIG, "peticiones_simultaneas", 1)
    a, b = mundo.documento("Documento A", SEIS), mundo.documento("Documento B")
    ficha_a = mundo.elegir(a)

    def al_avanzar(texto):
        if texto == "Sección 3 de 6":
            assert mundo.sesion.hay_traduccion_en_curso(), "la pantalla pregunta antes de cambiar"
            mundo.elegir(b)                                 # el investigador confirma el cambio

    r = mundo.sesion.traducir(mundo.sesion.preparar("traducir"), al_avanzar)
    assert r.cancelada and len(mundo.modelo.peticiones) == 2
    assert mundo.sesion.ficha.documento.titulo == "Documento B" and not mundo.sesion.hay_traduccion_en_curso()
    de_a = mundo.almacen.secciones(ficha_a.huella)
    assert [s["estado"] for s in de_a][:2] == [alm.LISTA, alm.LISTA], "las secciones terminadas de A se conservan"


def test_fr_01_003_ca4_con_dos_pdf_se_usa_el_primero_y_al_cambiar_se_ve_lo_de_ese_pdf(mundo):
    d = mundo.documento("Dos PDF", pdfs=2)
    primero = mundo.elegir(d)
    mundo.modelo.responde(Respuesta(RESUMEN))
    mundo.resumir()
    assert [p.nombre for p in d.pdfs] == ["Dos PDF 1.pdf", "Dos PDF 2.pdf"] and primero.pdf.nombre == "Dos PDF 1.pdf"
    segundo = mundo.elegir(d, 1)
    assert segundo.huella != primero.huella and segundo.resumen is None, "lo guardado es de cada PDF (BR-010)"
    assert mundo.elegir(d, 0).resumen is not None


def test_fr_01_004_ca2_un_pdf_escaneado_muestra_m04_y_sigue_habilitado(mundo):
    import pymupdf
    d = mundo.documento("Escaneo")
    doc = pymupdf.open()
    imagen = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 60, 85), False)
    imagen.clear_with(230)
    pagina = doc.new_page()
    pagina.insert_image(pagina.rect, pixmap=imagen)
    doc.save(d.pdfs[0].ruta)
    ficha = mundo.elegir(d)
    assert ficha.mensaje.startswith("Este PDF es escaneado: se leerá con OCR.") and ficha.procesable


def test_fr_01_001_los_fallos_de_zotero_dan_su_mensaje(mundo):
    from zoteroreader.zotero_local import ApiLocalDesactivada, ZoteroNoResponde
    assert ses.mensaje_de_error(ZoteroNoResponde("x")) == "No se pudo abrir Zotero. Ábrelo y pulsa Reintentar."
    assert ses.mensaje_de_error(ApiLocalDesactivada("x")).startswith("La API local de Zotero está desactivada.")
    assert "sk-ant" not in ses.mensaje_de_error(RuntimeError("clave sk-ant-123")), "un error inesperado no enseña su detalle"


def test_fr_01_002_ca5_la_casilla_de_subcolecciones_empieza_sin_marcar(mundo):
    assert mundo.sesion.incluir_subcolecciones is False


# ---------------------------------------------------------------- T-15: resumir
def test_fr_02_001_ca1_resumir_muestra_el_resumen_con_su_marca(mundo):
    mundo.elegir(mundo.documento())
    preparacion = mundo.sesion.preparar("resumir")
    assert preparacion.estimacion.texto().startswith("Modelo: claude-haiku-5-5 · Entrada: ~19500 tokens")
    assert mundo.modelo.peticiones == [], "hasta confirmar no se envía nada (BR-004)"
    mundo.modelo.responde(Respuesta(RESUMEN))
    r = mundo.sesion.resumir(preparacion)
    ficha = mundo.sesion.ficha
    assert r.ok and list(res.apartados(ficha.resumen["texto"])) == list(res.APARTADOS)
    assert ficha.marca_del_resumen == "Generado por IA (claude-haiku-5-5). No lo cites: verifica contra el original."
    assert ficha.puede_escuchar_resumen


def test_fr_02_001_ca2_sin_clave_m06_y_ninguna_peticion(mundo_sin_clave):
    m = mundo_sin_clave
    m.elegir(m.documento())
    with pytest.raises(mod.FaltaClave) as e:
        m.sesion.preparar("resumir")
    assert ses.mensaje_de_error(e.value) == "Falta la clave de la API de Claude. Captúrala en Configuración."
    with pytest.raises(mod.FaltaClave):
        m.sesion.preparar("traducir")
    assert m.modelo.peticiones == []


def test_fr_02_002_ca1_el_resumen_aparece_tras_reiniciar_sin_peticiones(mundo):
    d = mundo.documento()
    mundo.elegir(d)
    mundo.modelo.responde(Respuesta(RESUMEN))
    mundo.resumir()
    antes = len(mundo.modelo.peticiones)
    mundo.reiniciar()
    ficha = mundo.elegir(d)
    assert ficha.resumen is not None and ficha.marca_del_resumen.startswith("Generado por IA (claude-haiku-5-5)")
    assert len(mundo.modelo.peticiones) == antes


def test_fr_02_002_ca2_resumir_de_nuevo_sustituye_al_confirmar_y_conserva_al_cancelar(mundo):
    mundo.elegir(mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN))
    mundo.resumir()
    primero = mundo.sesion.ficha.resumen["texto"]
    preparacion = mundo.sesion.preparar("resumir")          # se muestra la estimación…
    assert mundo.sesion.refrescar().resumen["texto"] == primero and len(mundo.modelo.peticiones) == 1   # …y se cancela
    mundo.modelo.responde(Respuesta(RESUMEN.replace("palabra", "nueva")))
    mundo.sesion.resumir(preparacion)                       # se confirma
    assert "nueva" in mundo.sesion.ficha.resumen["texto"] and len(mundo.modelo.peticiones) == 2


def test_fr_02_002_un_resumen_rechazado_no_borra_el_anterior(mundo):
    mundo.elegir(mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN), Respuesta("", "refusal"))
    mundo.resumir()
    r = mundo.resumir()
    assert not r.ok and mundo.sesion.ficha.resumen is not None


# ---------------------------------------------------------------- T-15: traducir
def test_fr_06_001_ca1_y_ca2_la_estimacion_se_muestra_y_cancelarla_no_pide_ni_guarda(mundo):
    ficha = mundo.elegir(mundo.documento())
    preparacion = mundo.sesion.preparar("traducir")
    assert preparacion.estimacion.texto() == \
        "Modelo: claude-haiku-5-5 · Entrada: ~15600 tokens · Salida: ~24000 tokens · Coste estimado: ~$0.01 USD"
    assert preparacion.paginas == (1, 2, 3, 4) and preparacion.aviso_confidencial == ""
    assert mundo.modelo.peticiones == [] and mundo.almacen.paginas(ficha.huella) == []
    assert mundo.almacen.operaciones(ficha.huella) == []


def test_fr_03_002_ca1_traducir_deja_las_secciones_en_pantalla(mundo):
    mundo.elegir(mundo.documento())
    avisos = []
    r = mundo.sesion.traducir(mundo.sesion.preparar("traducir"), avisos.append)
    ficha = mundo.sesion.ficha
    assert r.completa and [s.titulo for s in ficha.secciones] == ["1 Introducción", "2 Método", "3 Resultados", "4 Conclusión"]
    assert all(s.marca.startswith("Generado por IA (claude-haiku-5-5)") for s in ficha.secciones)
    assert avisos[0] == "Sección 1 de 4" and avisos[-1] == "Sección 4 de 4"
    assert ficha.puede_escuchar and mundo.sesion.en_curso == ""


def test_fr_03_002_ca2_y_fr_06_002_ca6_la_seccion_fallida_ofrece_reintentar(mundo):
    mundo.elegir(mundo.documento(extra={3: "FALLA-RED"}))
    mundo.traducir()
    s = mundo.sesion.ficha.secciones
    assert [x.estado for x in s] == [alm.LISTA, alm.LISTA, alm.FALLIDA, alm.LISTA]
    assert mundo.sesion.avisos_de(s[2]) == ["No se pudo contactar al modelo. Lo ya procesado se conserva."]
    assert mundo.sesion.acciones_de(s[2]) == ["Reintentar esta sección"] and mundo.sesion.acciones_de(s[0]) == []
    preparacion = mundo.sesion.preparar("traducir", seccion=3)
    assert preparacion.paginas == (3,) and preparacion.estimacion.tokens_entrada == 3900


def test_fr_06_003_ca1_y_ca2_rechazo_reintento_con_otro_modelo_desde_la_pantalla(mundo):
    mundo.elegir(mundo.documento(extra={2: "RECHAZA"}))
    mundo.traducir()
    s = mundo.sesion.ficha.secciones[1]
    assert mundo.sesion.avisos_de(s) == ["El modelo declinó procesar esta parte. Puedes reintentar con otro modelo."]
    assert mundo.sesion.acciones_de(s) == ["Reintentar con otro modelo"]
    antes = len(mundo.modelo.peticiones)
    preparacion = mundo.sesion.preparar("traducir", seccion=2, modelo="claude-sonnet-5-5")
    assert preparacion.estimacion.texto().startswith("Modelo: claude-sonnet-5-5 ·") and preparacion.paginas == (2,)
    mundo.modelo.responde(Respuesta("\n## 2 Método\n" + "palabra " * 300 + "Section value 20.25 holds."))
    mundo.sesion.traducir(preparacion)
    assert len(mundo.modelo.peticiones) == antes + 1 and mundo.modelo.peticiones[-1]["model"] == "claude-sonnet-5-5"
    assert "claude-sonnet-5-5" in mundo.sesion.ficha.secciones[1].marca
    assert mundo.prefs.modelo == "claude-haiku-5-5", "el reintento no cambia el modelo elegido en Configuración"


def test_fr_04_006_ca1_la_seccion_marcada_muestra_m09(mundo):
    mundo.elegir(mundo.documento(extra={3: "ALTERA 94.3 here."}))
    mundo.traducir()
    assert mundo.sesion.avisos_de(mundo.sesion.ficha.secciones[2]) == \
        ["Revisa las cifras de esta sección: faltan 1 del original (94.3)."]


def test_br_002_una_sola_operacion_a_la_vez(mundo):
    mundo.elegir(mundo.documento())
    preparacion = mundo.sesion.preparar("traducir")
    mundo.sesion.en_curso = "traducir"
    with pytest.raises(ses.OperacionEnCurso):
        mundo.sesion.preparar("resumir")
    with pytest.raises(ses.OperacionEnCurso):
        mundo.sesion.traducir(preparacion)
    mundo.sesion.en_curso = ""


# ---------------------------------------------------------------- T-16: lectura
def test_fr_05_001_ca2_sin_resumen_escuchar_el_resumen_esta_deshabilitado(mundo):
    ficha = mundo.elegir(mundo.documento())
    assert not ficha.puede_escuchar_resumen
    with pytest.raises(ses.SinDocumento):
        mundo.sesion.audio_del_resumen()


def test_fr_05_001_escuchar_el_resumen_sintetiza_solo_los_apartados(mundo):
    mundo.elegir(mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN))
    mundo.resumir()
    audio = mundo.sesion.audio_del_resumen()
    motor, dicho = mundo.voz.llamadas[0]
    assert audio.motor == "edge" and motor == "edge" and dicho.startswith("Problema.")
    assert "Generado por IA" not in dicho and "#" not in dicho


def test_fr_05_002_ca3_sin_secciones_traducidas_escuchar_esta_deshabilitado(mundo):
    ficha = mundo.elegir(mundo.documento())
    assert not ficha.puede_escuchar and mundo.sesion.secciones_para_voz() == []


def test_fr_05_002_ca1_la_voz_lee_las_secciones_en_orden_con_su_titulo(mundo):
    mundo.elegir(mundo.documento())
    mundo.traducir()
    voz = mundo.sesion.secciones_para_voz()
    assert [orden for orden, _ in voz] == [1, 2, 3, 4]
    assert [texto.split(".")[0] for _, texto in voz] == ["1 Introducción", "2 Método", "3 Resultados", "4 Conclusión"]
    for orden, _ in voz:
        mundo.sesion.audio_de_seccion(orden)
    assert [t.split(".")[0] for _, t in mundo.voz.llamadas] == ["1 Introducción", "2 Método", "3 Resultados", "4 Conclusión"]


def test_fr_04_006_ca2_la_voz_avisa_antes_de_la_seccion_marcada(mundo):
    mundo.elegir(mundo.documento(extra={3: "ALTERA 94.3 here."}))
    mundo.traducir()
    voz = dict(mundo.sesion.secciones_para_voz())
    assert voz[3].startswith("3 Resultados.\n\nAtención: esta sección tiene cifras por revisar.")
    assert "Atención" not in voz[2]


# ---------------------------------------------------------------- T-17: configuración y confidencial
def test_fr_07_004_ca1_confidencial_m14_antes_de_la_estimacion_y_cancelar_no_pide(mundo):
    mundo.elegir(mundo.documento())
    mundo.sesion.marcar_confidencial(True)
    for tipo in ("resumir", "traducir"):
        preparacion = mundo.sesion.preparar(tipo)
        assert preparacion.aviso_confidencial == ("Este documento está marcado como confidencial. Su contenido se enviará "
                                                  "al servicio del modelo. ¿Continuar?")
    assert mundo.modelo.peticiones == []


def test_fr_07_004_ca2_y_ca3_confidencial_se_lee_con_la_voz_local(mundo):
    mundo.elegir(mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN))
    mundo.resumir()
    mundo.sesion.marcar_confidencial(True)
    assert mundo.sesion.audio_del_resumen().motor == "sapi"
    assert [motor for motor, _ in mundo.voz.llamadas] == ["sapi"]
    mundo.voz.falla_sapi = True
    mundo.sesion.prefs.velocidad_voz = "+20%"               # otro audio: no hay nada guardado que reutilizar
    with pytest.raises(tts.ErrorDeVoz) as e:
        mundo.sesion.audio_del_resumen()
    assert ses.mensaje_de_error(e.value) == "No se pudo generar la voz."
    assert "edge" not in [motor for motor, _ in mundo.voz.llamadas]


def test_fr_07_004_ca4_la_marca_sigue_tras_reiniciar_y_se_ve_en_la_lista(mundo):
    d = mundo.documento("Borrador")
    mundo.documento("Otro")
    mundo.elegir(d)
    mundo.sesion.marcar_confidencial(True)
    mundo.reiniciar()
    assert {f.documento.titulo: f.confidencial for f in mundo.filas()} == {"Borrador": True, "Otro": False}
    assert mundo.elegir(d).confidencial is True


def test_fr_07_004_ca5_sin_marcar_no_hay_m14_y_se_usa_la_voz_principal(mundo):
    mundo.elegir(mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN))
    preparacion = mundo.sesion.preparar("resumir")
    mundo.sesion.resumir(preparacion)
    assert preparacion.aviso_confidencial == "" and mundo.sesion.audio_del_resumen().motor == "edge"


def test_fr_07_004_ca6_marcar_y_desmarcar_no_escribe_en_zotero(mundo):
    mundo.elegir(mundo.documento())
    antes = len(mundo.zotero_simulado.peticiones)
    mundo.sesion.marcar_confidencial(True)
    mundo.sesion.marcar_confidencial(False)
    assert len(mundo.zotero_simulado.peticiones) == antes
    assert {m for m, _ in mundo.zotero_simulado.peticiones} == {"GET"}
    assert mundo.almacen.es_confidencial(mundo.sesion.ficha.huella) is False


def test_fr_07_002_ca2_otro_modelo_en_configuracion_se_ve_en_f01_y_f03(mundo):
    mundo.elegir(mundo.documento())
    mundo.prefs.modelo = "claude-sonnet-5-5"
    mundo.prefs.guardar()
    preparacion = mundo.sesion.preparar("traducir")
    assert preparacion.estimacion.texto().startswith("Modelo: claude-sonnet-5-5 ·")
    mundo.sesion.traducir(preparacion)
    assert all("claude-sonnet-5-5" in s.marca for s in mundo.sesion.ficha.secciones)
    assert {p["output_config"]["effort"] for p in mundo.modelo.peticiones} == {"high"}
