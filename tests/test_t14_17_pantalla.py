"""T-14 a T-17: pruebas de componentes de pantalla, con Qt sin ventana visible y todo lo demás simulado."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QLineEdit, QPlainTextEdit

from tests.conftest import SEIS
from tests.modelo_simulado import Respuesta
from tests.test_t14_17_sesion import RESUMEN
from zoteroreader.config import Preferencias
from zoteroreader.ui import dialogos, lectura
from zoteroreader.ui.ventana import Ventana, texto_de_contenido, texto_de_ficha

MALICIOSO = "<b>x</b><script>alert(1)</script>"


@pytest.fixture(scope="session")
def qt():
    return QApplication.instance() or QApplication([])


class SalidaFalsa:
    def __init__(self):
        self.eventos = []
        self.al_terminar = lambda: None

    def reproducir(self, ruta):
        self.eventos.append(("reproducir", ruta.name))

    def pausar(self):
        self.eventos.append(("pausar",))

    def reanudar(self):
        self.eventos.append(("reanudar",))

    def detener(self):
        self.eventos.append(("detener",))


@pytest.fixture
def ventana(qt, mundo):
    respuestas = {"confirmar": True, "preguntar": True, "vistas": []}

    def confirmar(_padre, preparacion):
        respuestas["vistas"].append(preparacion)
        return respuestas["confirmar"]

    v = Ventana(mundo.sesion, salida=SalidaFalsa(), confirmar=confirmar, preguntar=lambda *_a: respuestas["preguntar"])
    v.respuestas = respuestas

    def esperar():
        for _ in range(40):
            v.hilos.esperar()
            qt.processEvents()
            if not v.hilos._vivas:
                break
        qt.processEvents()

    v.esperar = esperar
    yield v
    v.close()


def abrir(ventana, mundo, documento):
    ventana.conectar()
    ventana.esperar()
    raiz = ventana.arbol.topLevelItem(0)
    ventana.arbol.setCurrentItem(raiz.child(0))
    ventana.esperar()
    for i in range(ventana.lista.topLevelItemCount()):
        if ventana.lista.topLevelItem(i).text(0) == documento.titulo:
            ventana.lista.setCurrentItem(ventana.lista.topLevelItem(i))
    ventana.esperar()


# ---------------------------------------------------------------- T-14
def test_fr_01_001_ca1_y_ca6_el_arbol_muestra_bibliotecas_y_colecciones(ventana, mundo):
    grupo = mundo.zotero_simulado.grupo(1234567, "GrupoEjemplo")
    investigacion = mundo.zotero_simulado.coleccion(grupo, "Investigacion")
    mundo.zotero_simulado.coleccion(grupo, "PHDjournal", madre=investigacion)
    ventana.conectar()
    ventana.esperar()
    raices = [ventana.arbol.topLevelItem(i) for i in range(ventana.arbol.topLevelItemCount())]
    assert [r.text(0) for r in raices] == ["Mi biblioteca", "GrupoEjemplo"]
    assert raices[1].child(0).text(0) == "Investigacion" and raices[1].child(0).child(0).text(0) == "PHDjournal"
    assert ventana.aviso_zotero.text() == ""


def test_fr_01_001_ca3_ca4_y_ca5_los_avisos_de_zotero_y_reintentar(ventana, mundo, monkeypatch):
    monkeypatch.setattr(mundo.sesion, "conectar", lambda **kw: mundo.zotero.comprobar())
    mundo.zotero_simulado.api_activa = False
    ventana.conectar()
    ventana.esperar()
    assert ventana.aviso_zotero.text().startswith("La API local de Zotero está desactivada.")
    assert ventana.arbol.topLevelItemCount() == 0
    mundo.zotero_simulado.api_activa, mundo.zotero_simulado.encendido = True, False
    ventana.boton_reintentar.click()
    ventana.esperar()
    assert ventana.aviso_zotero.text() == "No se pudo abrir Zotero. Ábrelo y pulsa Reintentar."
    assert ventana.arbol.topLevelItemCount() == 0 and ventana.boton_reintentar.isEnabled()
    mundo.zotero_simulado.encendido = True              # el investigador abre Zotero y pulsa "Reintentar"
    ventana.boton_reintentar.click()
    ventana.esperar()
    assert ventana.arbol.topLevelItemCount() == 1 and ventana.aviso_zotero.text() == ""


def test_fr_01_002_la_lista_muestra_titulo_autores_ano_y_marca_de_pdf(ventana, mundo):
    mundo.documento("Con PDF", autores=(("Ana", "Pérez"),), fecha="2023-05-01")
    sin = mundo.documento("Sin PDF", pdfs=0)
    abrir(ventana, mundo, sin)
    filas = {ventana.lista.topLevelItem(i).text(0): [ventana.lista.topLevelItem(i).text(c) for c in range(1, 5)]
             for i in range(ventana.lista.topLevelItemCount())}
    assert filas == {"Con PDF": ["Ana Pérez", "2023", "PDF", ""], "Sin PDF": ["Ana Pérez", "2024", "", ""]}
    assert not ventana.casilla_subcolecciones.isChecked(), "FR-01-002/CA5"


def test_fr_01_002_ca2_una_coleccion_vacia_muestra_m11(ventana, mundo):
    ventana.conectar()
    ventana.esperar()
    ventana.arbol.setCurrentItem(ventana.arbol.topLevelItem(0).child(0))
    ventana.esperar()
    assert ventana.lista.topLevelItemCount() == 0 and ventana.aviso_lista.text() == "Esta colección no tiene documentos."


def test_fr_01_003_ca1_y_ca2_los_botones_segun_el_documento(ventana, mundo):
    con, sin = mundo.documento("Con PDF"), mundo.documento("Sin PDF", pdfs=0)
    assert not ventana.boton_resumir.isEnabled() and not ventana.boton_traducir.isEnabled()
    abrir(ventana, mundo, con)
    assert ventana.boton_resumir.isEnabled() and ventana.boton_traducir.isEnabled() and ventana.mensaje.text() == ""
    assert ventana.ficha.text().startswith("Con PDF\nAna Pérez\n2024 · Revista de Prueba")
    assert not ventana.boton_escuchar.isEnabled() and not ventana.boton_escuchar_resumen.isEnabled()
    abrir(ventana, mundo, sin)
    assert ventana.mensaje.text() == "Este documento no tiene un PDF adjunto."
    assert not ventana.boton_resumir.isEnabled() and not ventana.boton_traducir.isEnabled()


def test_nfr_005_un_titulo_con_html_se_muestra_literal(ventana, mundo):
    d = mundo.documento(MALICIOSO, autores=((MALICIOSO, MALICIOSO),), revista=MALICIOSO)
    abrir(ventana, mundo, d)
    assert MALICIOSO in ventana.ficha.text() and ventana.ficha.textFormat() == Qt.TextFormat.PlainText
    assert ventana.lista.topLevelItem(0).text(0) == MALICIOSO
    mundo.modelo.responde(Respuesta(RESUMEN + "\n" + MALICIOSO))
    ventana.boton_resumir.click()
    ventana.esperar()
    assert MALICIOSO in ventana.contenido.toPlainText() and isinstance(ventana.contenido, QPlainTextEdit)
    for etiqueta in ventana.findChildren(QLabel):
        assert etiqueta.textFormat() == Qt.TextFormat.PlainText, etiqueta.text()[:30]


def test_nfr_005_los_dialogos_tambien_son_texto_plano(qt):
    caja = dialogos._caja(None, "Título", MALICIOSO, "Confirmar")
    assert caja.textFormat() == Qt.TextFormat.PlainText and caja.text() == MALICIOSO


# ---------------------------------------------------------------- T-15
def test_fr_06_001_ca1_y_ca2_resumir_muestra_f01_y_cancelar_no_pide_nada(ventana, mundo):
    abrir(ventana, mundo, mundo.documento())
    ventana.respuestas["confirmar"] = False
    ventana.boton_resumir.click()
    ventana.esperar()
    assert ventana.respuestas["vistas"][0].estimacion.texto().startswith("Modelo: claude-haiku-5-5 · Entrada: ~")
    assert mundo.modelo.peticiones == [] and ventana.contenido.toPlainText() == ""
    ventana.boton_traducir.click()
    ventana.esperar()
    assert mundo.modelo.peticiones == [] and mundo.almacen.paginas(mundo.sesion.ficha.huella) == []


def test_fr_02_001_ca1_y_fr_02_002_ca2_el_resumen_en_pantalla_y_resumir_de_nuevo(ventana, mundo):
    abrir(ventana, mundo, mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN))
    ventana.boton_resumir.click()
    ventana.esperar()
    texto = ventana.contenido.toPlainText()
    assert "Generado por IA (claude-haiku-5-5). No lo cites: verifica contra el original." in texto
    assert all(f"## {a}" in texto for a in ("Problema", "Método", "Resultados", "Limitaciones", "Por qué importa"))
    assert ventana.boton_resumir.text() == "Resumir de nuevo" and ventana.boton_escuchar_resumen.isEnabled()
    ventana.respuestas["confirmar"] = False             # "Resumir de nuevo" y cancelar: el anterior se conserva
    ventana.boton_resumir.click()
    ventana.esperar()
    assert ventana.contenido.toPlainText() == texto and len(mundo.modelo.peticiones) == 1


def test_fr_02_001_ca4_un_resumen_largo_muestra_su_numero_de_palabras(mundo):
    mundo.elegir(mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN.replace("palabra " * 70, "palabra " * 104)))
    mundo.resumir()
    assert texto_de_contenido(mundo.sesion, mundo.sesion.ficha).startswith("RESUMEN (520 palabras)\n")
    mundo.modelo.responde(Respuesta(RESUMEN.replace("palabra " * 70, "palabra " * 88)))
    mundo.resumir()
    assert texto_de_contenido(mundo.sesion, mundo.sesion.ficha).startswith("RESUMEN\nGenerado por IA")
    assert len(mundo.modelo.peticiones) == 2


def test_fr_02_001_ca2_sin_clave_la_pantalla_muestra_m06(qt, mundo_sin_clave):
    m = mundo_sin_clave
    v = Ventana(m.sesion, salida=SalidaFalsa(), confirmar=lambda *_a: True)
    m.elegir(m.documento())
    v._mostrar_ficha()
    v.boton_resumir.click()
    for _ in range(40):
        v.hilos.esperar()
        qt.processEvents()
    assert v.mensaje.text() == "Falta la clave de la API de Claude. Captúrala en Configuración."
    assert m.modelo.peticiones == []
    v.close()


def test_fr_03_002_y_fr_03_004_traducir_en_pantalla_con_progreso_y_secciones(ventana, mundo):
    abrir(ventana, mundo, mundo.documento(extra={3: "ALTERA 94.3 here."}))
    ventana.boton_traducir.click()
    ventana.esperar()
    texto = ventana.contenido.toPlainText()
    assert ventana.progreso.text() == "Traducción completa."
    assert [texto.index(f"SECCIÓN {n}:") for n in (1, 2, 3, 4)] == sorted(texto.index(f"SECCIÓN {n}:") for n in (1, 2, 3, 4))
    assert "SECCIÓN 3: 3 Resultados\nRevisa las cifras de esta sección: faltan 1 del original (94.3)." in texto
    assert ventana.boton_escuchar.isEnabled() and not ventana.boton_cancelar.isEnabled()
    assert ventana.combo_seccion.count() == 4


def test_fr_03_002_ca2_y_fr_06_003_ca1_el_boton_de_la_seccion_segun_su_estado(ventana, mundo):
    abrir(ventana, mundo, mundo.documento(extra={2: "RECHAZA", 3: "FALLA-RED"}))
    ventana.boton_traducir.click()
    ventana.esperar()
    ventana.combo_seccion.setCurrentIndex(0)
    assert not ventana.boton_seccion.isEnabled()
    ventana.combo_seccion.setCurrentIndex(1)
    assert ventana.boton_seccion.isEnabled() and ventana.boton_seccion.text() == "Reintentar con otro modelo"
    ventana.combo_seccion.setCurrentIndex(2)
    assert ventana.boton_seccion.isEnabled() and ventana.boton_seccion.text() == "Reintentar esta sección"
    texto = ventana.contenido.toPlainText()
    assert "El modelo declinó procesar esta parte. Puedes reintentar con otro modelo." in texto
    assert "No se pudo contactar al modelo. Lo ya procesado se conserva." in texto
    antes = len(mundo.modelo.peticiones)
    mundo.modelo.responde(Respuesta("\n## 3 Resultados\n" + "palabra " * 300 + "Section value 30.35 holds."))
    ventana.boton_seccion.click()
    ventana.esperar()
    assert len(mundo.modelo.peticiones) == antes + 1 and ventana.respuestas["vistas"][-1].paginas == (3,)
    assert not ventana.boton_seccion.isEnabled(), "la sección 3 ya no está fallida"


def test_fr_01_003_ca3_cambiar_de_documento_durante_una_traduccion_pide_confirmacion(ventana, mundo):
    a, b = mundo.documento("Documento A", SEIS), mundo.documento("Documento B")
    abrir(ventana, mundo, a)
    mundo.sesion.en_curso = "traducir"                  # una traducción de A está en curso
    ventana.respuestas["preguntar"] = False
    abrir(ventana, mundo, b)
    assert mundo.sesion.ficha.documento.titulo == "Documento A", "sin confirmar, A sigue activo"
    ventana.respuestas["preguntar"] = True
    mundo.sesion.en_curso = "traducir"
    abrir(ventana, mundo, b)
    assert mundo.sesion.ficha.documento.titulo == "Documento B"
    mundo.sesion.en_curso = ""


# ---------------------------------------------------------------- T-16
def lector_con(ordenes, total, audios=None):
    salida = SalidaFalsa()
    pedidos = []

    class Audio:
        def __init__(self, orden):
            from pathlib import Path
            self.ruta, self.aviso = Path(f"seccion-{orden}.mp3"), ""

    def pedir(orden, al_tener):
        pedidos.append(orden)
        al_tener((audios or {}).get(orden, Audio(orden)))

    lector = lectura.Lector(salida, pedir, ordenes=lambda: list(ordenes), total_de_secciones=lambda: total)
    return lector, salida, pedidos


def test_fr_05_003_ca1_pausar_y_reanudar_siguen_desde_el_mismo_punto():
    lector, salida, pedidos = lector_con([1, 2, 3, 4], 4)
    lector.escuchar()
    lector.pausar()
    assert lector.estado == lectura.PAUSADA
    lector.reanudar()
    assert lector.estado == lectura.LEYENDO and lector.actual == 1
    assert salida.eventos == [("detener",), ("reproducir", "seccion-1.mp3"), ("pausar",), ("reanudar",)]
    assert pedidos == [1], "reanudar no vuelve a pedir ni a empezar el audio"


def test_fr_05_003_ca2_detener_calla_y_deja_escuchar_disponible():
    lector, salida, _ = lector_con([1, 2], 2)
    lector.escuchar()
    lector.detener()
    assert lector.estado == lectura.DETENIDA and lector.actual is None and salida.eventos[-1] == ("detener",)
    lector.escuchar()
    assert lector.estado == lectura.LEYENDO and lector.actual == 1


def test_fr_05_002_ca1_al_terminar_una_seccion_sigue_la_siguiente_y_al_final_se_detiene():
    lector, salida, pedidos = lector_con([1, 2, 3], 3)
    lector.escuchar()
    for _ in range(3):
        lector.pista_terminada()
    assert pedidos == [1, 2, 3] and lector.estado == lectura.DETENIDA


def test_fr_05_003_un_audio_que_llega_tras_detener_no_suena():
    salida = SalidaFalsa()
    pendientes = []
    lector = lectura.Lector(salida, lambda orden, al_tener: pendientes.append(al_tener),
                            ordenes=lambda: [1, 2], total_de_secciones=lambda: 2)
    lector.escuchar()
    assert lector.estado == lectura.SINTETIZANDO
    lector.detener()
    pendientes[0](type("A", (), {"ruta": None, "aviso": ""})())
    assert lector.estado == lectura.DETENIDA and not any(e[0] == "reproducir" for e in salida.eventos)


def test_fr_05_001_y_fr_05_003_los_botones_de_voz_en_la_ventana(ventana, mundo):
    abrir(ventana, mundo, mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN))
    ventana.boton_resumir.click()
    ventana.esperar()
    assert not ventana.boton_pausa.isEnabled() and not ventana.boton_detener.isEnabled()
    ventana.boton_escuchar_resumen.click()
    ventana.esperar()
    assert ventana.lector.estado == lectura.LEYENDO and ventana.salida.eventos[-1][0] == "reproducir"
    assert ventana.boton_pausa.isEnabled() and ventana.boton_detener.isEnabled() and not ventana.boton_escuchar.isEnabled()
    ventana.boton_pausa.click()
    assert ventana.boton_pausa.text() == "Reanudar" and ventana.salida.eventos[-1] == ("pausar",)
    ventana.boton_pausa.click()
    assert ventana.boton_pausa.text() == "Pausar" and ventana.salida.eventos[-1] == ("reanudar",)
    ventana.boton_detener.click()
    assert ventana.lector.estado == lectura.DETENIDA and ventana.boton_escuchar_resumen.isEnabled()


def test_fr_05_006_si_falla_la_voz_la_pantalla_muestra_m10_y_el_texto_sigue(ventana, mundo):
    abrir(ventana, mundo, mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN))
    ventana.boton_resumir.click()
    ventana.esperar()
    mundo.voz.falla_edge = mundo.voz.falla_sapi = True
    ventana.boton_escuchar_resumen.click()
    ventana.esperar()
    assert ventana.estado_voz.text() == "No se pudo generar la voz." and ventana.lector.estado == lectura.DETENIDA
    assert "## Problema" in ventana.contenido.toPlainText()


# ---------------------------------------------------------------- T-17
def test_fr_07_001_ca1_a_ca3_probar_clave_en_configuracion(qt, tmp_path):
    prefs = Preferencias.cargar(tmp_path / "config.json")
    buenas = {"sk-ant-buena-de-prueba"}
    d = dialogos.Configuracion(prefs, probar_clave=lambda c: c in buenas)
    d.clave.setText("sk-ant-mala")
    d.boton_probar.click()
    assert d.estado_clave.text() == "La clave fue rechazada. No se guardó." and not prefs.tiene_clave()
    d.clave.setText("sk-ant-buena-de-prueba")
    d.boton_probar.click()
    assert d.estado_clave.text() == "La clave funciona y quedó guardada." and prefs.tiene_clave()
    reabierto = dialogos.Configuracion(Preferencias.cargar(tmp_path / "config.json"), probar_clave=lambda c: True)
    assert reabierto.clave.text() == "" and reabierto.clave.echoMode() == QLineEdit.EchoMode.Password
    assert "sk-ant" not in reabierto.clave.placeholderText() and "Guardada" in reabierto.clave.placeholderText()
    for campo in reabierto.findChildren(QLineEdit) + reabierto.findChildren(QLabel):
        assert "sk-ant-buena" not in campo.text()


def test_fr_07_002_ca1_instalacion_nueva_configuracion_muestra_haiku_5_5(qt, tmp_path):
    d = dialogos.Configuracion(Preferencias.cargar(tmp_path / "config.json"), probar_clave=lambda c: True)
    assert d.modelo.currentText() == "claude-haiku-5-5"
    d.modelo.setCurrentText("claude-sonnet-5-5")
    d.velocidad.setCurrentIndex(d.velocidad.findText("rápida"))
    d.guardar()
    guardadas = Preferencias.cargar(tmp_path / "config.json")
    assert (guardadas.modelo, guardadas.velocidad_voz) == ("claude-sonnet-5-5", "+20%")


def test_fr_07_003_ca1_la_lista_de_voces_solo_ofrece_espanol(qt, tmp_path):
    d = dialogos.Configuracion(Preferencias.cargar(tmp_path / "config.json"), probar_clave=lambda c: True)
    assert d.voz.count() >= 4 and all(d.voz.itemData(i).startswith("es-") for i in range(d.voz.count()))


def test_fr_07_004_ca1_m14_antes_de_la_estimacion_en_el_dialogo(mundo):
    mundo.elegir(mundo.documento())
    mundo.sesion.marcar_confidencial(True)
    preparacion = mundo.sesion.preparar("traducir")
    vistos = []

    def responder(respuestas):
        def preguntar(_padre, _titulo, texto, _boton):
            vistos.append(texto)
            return respuestas.pop(0)
        return preguntar

    assert dialogos.confirmar_operacion(None, preparacion, responder([False])) is False
    assert vistos == ["Este documento está marcado como confidencial. Su contenido se enviará al servicio del modelo. ¿Continuar?"]
    vistos.clear()
    assert dialogos.confirmar_operacion(None, preparacion, responder([True, True])) is True
    assert vistos[0].startswith("Este documento está marcado como confidencial") and vistos[1].startswith("Modelo: ")
    assert mundo.modelo.peticiones == []


def test_fr_07_004_ca4_la_casilla_y_la_marca_en_la_lista(ventana, mundo):
    d = mundo.documento("Borrador")
    abrir(ventana, mundo, d)
    assert ventana.casilla_confidencial.isEnabled() and not ventana.casilla_confidencial.isChecked()
    ventana.casilla_confidencial.click()
    ventana.esperar()
    assert mundo.almacen.es_confidencial(mundo.sesion.ficha.huella)
    assert ventana.lista.topLevelItem(0).text(4) == "Confidencial" and "Confidencial" in ventana.ficha.text()


def test_la_ficha_como_texto():
    from zoteroreader.ui.sesion import Ficha
    from zoteroreader.zotero_local import Biblioteca, Documento
    f = Ficha(Biblioteca("users/0", "Mi biblioteca"), Documento("K", "Título", ("Ana Pérez", "Luis Soto"), "2024", "Revista", ()))
    assert texto_de_ficha(f) == "Título\nAna Pérez, Luis Soto\n2024 · Revista"


# ---------------------------------------------------------------- hallazgos del cliente en su prueba manual (2026-11-26)
def test_la_zona_del_lector_cabe_en_una_pantalla_pequena(ventana, mundo):
    """En la pantalla del cliente la mitad de los botones y avisos quedaba fuera de la ventana."""
    abrir(ventana, mundo, mundo.documento("Un título largo " * 6))
    ventana.resize(1180, 720)
    ventana.show()
    QApplication.processEvents()
    assert ventana.minimumSizeHint().width() <= 1100, "la ventana puede estrecharse hasta caber en 1280 de ancho"
    zona = ventana.contenido.parentWidget()
    for boton in (ventana.boton_resumir, ventana.boton_traducir, ventana.boton_cancelar, ventana.boton_escuchar_resumen,
                  ventana.boton_escuchar, ventana.boton_pausa, ventana.boton_detener, ventana.boton_anterior,
                  ventana.boton_siguiente, ventana.boton_seccion, ventana.boton_releer, ventana.boton_nota):
        derecha = boton.mapTo(zona, boton.rect().topRight()).x()
        assert derecha <= zona.width(), f"{boton.text()!r} se sale de la zona del lector"
    assert ventana.mensaje.wordWrap() and ventana.progreso.wordWrap()
    assert ventana.mensaje.width() <= zona.width() and ventana.progreso.parentWidget() is zona, "los avisos van en su propia línea"


def test_con_varios_clics_seguidos_se_muestra_el_ultimo_documento_elegido(ventana, mundo):
    documentos = [mundo.documento(f"Documento {n}") for n in range(1, 6)]
    ventana.conectar()
    ventana.esperar()
    ventana.arbol.setCurrentItem(ventana.arbol.topLevelItem(0).child(0))
    ventana.esperar()
    abiertos = []
    original = mundo.sesion.elegir
    mundo.sesion.elegir = lambda *a, **k: (abiertos.append(a[1].titulo), original(*a, **k))[1]
    for i in range(ventana.lista.topLevelItemCount()):          # cinco clics sin esperar entre ellos
        ventana.lista.setCurrentItem(ventana.lista.topLevelItem(i))
    ventana.esperar()
    ultimo = ventana.lista.topLevelItem(ventana.lista.topLevelItemCount() - 1).text(0)
    assert ventana.ficha.text().splitlines()[0] == ultimo == mundo.sesion.ficha.documento.titulo
    assert abiertos[-1] == ultimo and len(abiertos) <= 3, "los clics intermedios no se abren; nunca dos PDF a la vez"
    assert ventana.boton_resumir.isEnabled() and ventana.mensaje.text() == ""


def test_preparar_la_estimacion_no_ocupa_el_hilo_de_la_pantalla(ventana, mundo):
    import threading
    abrir(ventana, mundo, mundo.documento())
    hilos = []
    original = mundo.sesion.preparar
    mundo.sesion.preparar = lambda *a, **k: (hilos.append(threading.current_thread() is threading.main_thread()), original(*a, **k))[1]
    mundo.modelo.responde(Respuesta(RESUMEN))
    ventana.boton_resumir.click()
    assert ventana.progreso.text() == "Preparando la estimación…" and not ventana.boton_resumir.isEnabled()
    ventana.esperar()
    assert hilos == [False], "la primera estimación carga la librería del modelo: no debe congelar la ventana"
    assert "## Problema" in ventana.contenido.toPlainText() and ventana.boton_resumir.isEnabled()

