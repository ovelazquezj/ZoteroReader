"""T-18 a T-25: cierre del hito mínimo y funciones deseables. Zotero, modelo y voz simulados."""
import base64
from pathlib import Path

import pytest

from tests.conftest import SEIS
from tests.modelo_simulado import Respuesta
from tests.test_t14_17_pantalla import SalidaFalsa, abrir, lector_con, qt, ventana  # noqa: F401  (montajes compartidos)
from tests.test_t14_17_sesion import RESUMEN
from zoteroreader import almacen as alm
from zoteroreader import exportar as exp
from zoteroreader.config import CONFIG
from zoteroreader.ui import lectura
from zoteroreader.ui import sesion as ses
from zoteroreader.ui.ventana import texto_de_contenido


# ---------------------------------------------------------------- T-18: una sesión completa, registrada
def test_nfr_002_y_nfr_011_sesion_completa_0_escrituras_y_solo_destinos_previstos(mundo):
    mundo.sesion.conectar()
    mundo.sesion.arbol()
    d = mundo.documento()
    mundo.elegir(d)
    mundo.modelo.responde(Respuesta(RESUMEN))
    mundo.resumir()
    mundo.traducir()
    mundo.sesion.audio_del_resumen()
    for orden, _ in mundo.sesion.secciones_para_voz():
        mundo.sesion.audio_de_seccion(orden)
    assert {metodo for metodo, _ in mundo.zotero_simulado.peticiones} == {"GET"}, "NFR-002: 0 escrituras en Zotero"
    assert all(url.startswith("http://127.0.0.1:23119/api/") for _, url in mundo.zotero.registro)
    assert len(mundo.modelo.peticiones) == 5, "1 resumen y 4 páginas: el contenido solo va al modelo…"
    assert {motor for motor, _ in mundo.voz.llamadas} == {"edge"}, "…y a la voz principal (NFR-011)"
    assert all("tools" not in p for p in mundo.modelo.peticiones)


def test_nfr_011_de_un_documento_confidencial_el_texto_solo_sale_hacia_el_modelo(mundo):
    mundo.elegir(mundo.documento())
    mundo.sesion.marcar_confidencial(True)
    mundo.modelo.responde(Respuesta(RESUMEN))
    mundo.resumir()
    mundo.traducir()
    mundo.sesion.audio_del_resumen()
    for orden, _ in mundo.sesion.secciones_para_voz():
        mundo.sesion.audio_de_seccion(orden)
    assert {motor for motor, _ in mundo.voz.llamadas} == {"sapi"}
    exportados = list((mundo.tmp / "data" / "exportado").glob("*.md"))
    assert len(exportados) == 1, "FR-03-007/CA4: la copia legible queda solo en los datos de ZoteroReader"


# ---------------------------------------------------------------- T-19: escuchar mientras se traduce
def test_fr_03_006_ca1_con_la_primera_seccion_lista_ya_se_puede_escuchar(mundo, monkeypatch):
    monkeypatch.setitem(CONFIG, "peticiones_simultaneas", 1)
    mundo.elegir(mundo.documento("Largo", SEIS))
    oido = []

    def al_avanzar(texto):
        if texto == "Sección 2 de 6" and not oido:
            voz = mundo.sesion.secciones_para_voz()
            oido.append([orden for orden, _ in voz])
            assert mundo.sesion.ficha.puede_escuchar
            assert mundo.sesion.audio_de_seccion(1) is not None and mundo.sesion.audio_de_seccion(2) is None

    r = mundo.sesion.traducir(mundo.sesion.preparar("traducir"), al_avanzar)
    assert oido == [[1]] and r.completa


def test_fr_03_006_ca1_y_ca2_el_lector_espera_la_seccion_siguiente_y_continua_solo():
    listas = [1, 2]
    lector, salida, pedidos = lector_con(listas, 4)
    lector.escuchar()
    assert lector.actual == 1 and lector.estado == lectura.LEYENDO
    lector.pista_terminada()
    assert lector.actual == 2
    lector.pista_terminada()                            # termina la 2 y la 3 aún no está traducida
    assert lector.estado == lectura.ESPERANDO and lector.aviso == "Esperando a que termine de traducirse la siguiente sección…"
    lector.seccion_lista()                              # avanza la traducción, pero la 3 sigue sin estar
    assert lector.estado == lectura.ESPERANDO
    listas.append(3)
    lector.seccion_lista()
    assert lector.estado == lectura.LEYENDO and lector.actual == 3 and pedidos == [1, 2, 3] and lector.aviso == ""
    listas.append(4)
    lector.pista_terminada()
    lector.pista_terminada()
    assert lector.estado == lectura.DETENIDA, "tras la última sección, la lectura termina"


# ---------------------------------------------------------------- T-20: navegar, velocidad y voz
def test_fr_05_005_ca1_siguiente_seccion_empieza_la_3_con_su_titulo(mundo):
    mundo.elegir(mundo.documento())
    mundo.traducir()
    lector, salida, pedidos = lector_con([1, 2, 3, 4], 4)
    lector.escuchar(desde=2)
    lector.siguiente()
    assert lector.actual == 3 and pedidos == [2, 3] and lector.estado == lectura.LEYENDO
    assert dict(mundo.sesion.secciones_para_voz())[3].startswith("3 Resultados.")


def test_fr_05_005_ca2_seccion_anterior_en_la_primera_la_vuelve_a_empezar():
    lector, salida, pedidos = lector_con([1, 2, 3, 4], 4)
    lector.escuchar()
    lector.anterior()
    assert lector.actual == 1 and pedidos == [1, 1]
    lector.siguiente()
    lector.anterior()
    assert lector.actual == 1 and pedidos == [1, 1, 2, 1]


def test_fr_05_005_ca3_la_velocidad_elegida_se_usa_en_la_siguiente_lectura(mundo):
    mundo.elegir(mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN))
    mundo.resumir()
    normal = mundo.sesion.audio_del_resumen()
    mundo.prefs.velocidad_voz = "+20%"                  # "rápida", elegida en Configuración
    rapida = mundo.sesion.audio_del_resumen()
    assert not rapida.reutilizado and rapida.ruta != normal.ruta and len(mundo.voz.llamadas) == 2


def test_fr_07_003_la_voz_elegida_es_la_que_se_usa(mundo):
    mundo.elegir(mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN))
    mundo.resumir()
    usadas = []
    original = mundo.voz._edge
    mundo.sesion._motores_voz["edge"] = lambda t, d, voz, vel, vol: (usadas.append(voz), original(t, d, voz, vel, vol))[1]
    mundo.prefs.voz = "es-ES-ElviraNeural"
    mundo.sesion.audio_del_resumen()
    assert usadas == ["es-ES-ElviraNeural"]


# ---------------------------------------------------------------- T-21: voz de respaldo y audio conservado
def test_fr_05_006_ca1_la_pantalla_muestra_m12_cuando_se_usa_la_voz_local(ventana, mundo):
    abrir(ventana, mundo, mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN))
    ventana.boton_resumir.click()
    ventana.esperar()
    mundo.voz.falla_edge = True
    ventana.boton_escuchar_resumen.click()
    ventana.esperar()
    assert ventana.lector.estado == lectura.LEYENDO
    assert "Sin conexión para la voz neuronal: se usa la voz local." in ventana.estado_voz.text()


def test_fr_05_007_ca1_y_ca2_el_audio_se_reutiliza_hasta_que_cambia_el_texto(mundo):
    mundo.elegir(mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN), Respuesta(RESUMEN.replace("palabra", "otra")))
    mundo.resumir()
    primero, segundo = mundo.sesion.audio_del_resumen(), mundo.sesion.audio_del_resumen()
    assert segundo.reutilizado and len(mundo.voz.llamadas) == 1
    mundo.resumir()                                     # el resumen cambia: su audio también
    tercero = mundo.sesion.audio_del_resumen()
    assert not tercero.reutilizado and tercero.ruta != primero.ruta and len(mundo.voz.llamadas) == 2


# ---------------------------------------------------------------- T-22: consumo y estado
def test_fr_06_004_ca1_la_ficha_muestra_tokens_y_coste_reales_junto_a_lo_estimado(mundo):
    mundo.elegir(mundo.documento())
    assert mundo.sesion.texto_de_consumo() == ""
    mundo.traducir()
    assert mundo.sesion.texto_de_consumo() == \
        "Consumo real: 15600 tokens de entrada · 24000 de salida · $0.01 USD (estimado: $0.01 USD)"


def test_fr_06_004_ca2_servir_desde_lo_guardado_no_aumenta_el_consumo(mundo):
    d = mundo.documento()
    mundo.elegir(d)
    mundo.traducir()
    antes = mundo.sesion.texto_de_consumo()
    mundo.reiniciar()
    mundo.elegir(d)
    mundo.elegir(d)
    assert mundo.sesion.texto_de_consumo() == antes and len(mundo.modelo.peticiones) == 4


def test_fr_06_005_ca1_y_ca2_el_estado_de_cada_documento_en_la_lista(mundo, monkeypatch):
    monkeypatch.setitem(CONFIG, "peticiones_simultaneas", 1)
    parcial, nada, completo = mundo.documento("Parcial", SEIS), mundo.documento("Nada"), mundo.documento("Completo")
    mundo.elegir(parcial)
    mundo.sesion.traducir(mundo.sesion.preparar("traducir"), lambda t: t == "Sección 3 de 6" and mundo.sesion.cancelar())
    mundo.elegir(completo)
    mundo.modelo.responde(Respuesta(RESUMEN))
    mundo.resumir()
    mundo.traducir()
    estados = {f.documento.titulo: f.estado for f in mundo.filas()}
    assert estados == {"Parcial": "Traducción 2/6", "Nada": "", "Completo": "Resumen · Traducción completa"}


def test_fr_06_005_la_fila_se_actualiza_en_pantalla_tras_traducir(ventana, mundo):
    abrir(ventana, mundo, mundo.documento())
    assert ventana.lista.topLevelItem(0).text(4) == ""
    ventana.boton_traducir.click()
    ventana.esperar()
    assert ventana.lista.topLevelItem(0).text(4) == "Traducción completa"
    assert ventana.consumo.text().startswith("Consumo real: 15600 tokens de entrada")


# ---------------------------------------------------------------- T-23: guardar el resumen como nota
def con_resumen(mundo, **kw):
    d = mundo.documento(**kw)
    mundo.elegir(d)
    mundo.modelo.responde(Respuesta(RESUMEN + "\n<script>x</script> & fin"))
    mundo.resumir()
    return d


def test_fr_02_003_ca1_se_crea_una_nota_hija_con_el_resumen_y_f03_y_nada_mas_cambia(mundo):
    d = con_resumen(mundo)
    antes = [e["key"] for e in mundo.zotero_simulado.elementos["users/0"]]
    clave = mundo.sesion.guardar_nota()
    nota = mundo.zotero_simulado.notas_creadas[0]
    assert (nota["parentItem"], nota["itemType"], nota["clave"]) == (d.clave, "note", clave)
    assert "Generado por IA (claude-haiku-5-5). No lo cites: verifica contra el original." in nota["note"]
    assert "<h3>Problema</h3>" in nota["note"] and "&lt;script&gt;x&lt;/script&gt; &amp; fin" in nota["note"]
    despues = [e["key"] for e in mundo.zotero_simulado.elementos["users/0"]]
    assert despues == antes + [clave], "solo se añade la nota; ningún otro elemento cambia"
    escrituras = [(m, r) for m, r in mundo.zotero_simulado.peticiones if m != "GET"]
    assert escrituras == [("POST", "/api/local/authorize"), ("POST", "/api/users/0/items")]


def test_fr_02_003_la_clave_de_escritura_se_pide_una_vez_y_se_guarda_cifrada(mundo):
    con_resumen(mundo)
    mundo.sesion.guardar_nota()
    mundo.sesion.guardar_nota()
    assert mundo.zotero_simulado.autorizaciones == 1 and len(mundo.zotero_simulado.notas_creadas) == 2
    en_disco = mundo.prefs.ruta.read_text(encoding="utf-8")
    assert mundo.zotero_simulado.clave_escritura not in en_disco and mundo.prefs.get_clave_zotero() == mundo.zotero_simulado.clave_escritura


def test_fr_02_003_ca2_y_ca5_sin_resumen_o_con_un_pdf_suelto_el_boton_esta_deshabilitado(mundo):
    ficha = mundo.elegir(mundo.documento())
    assert not ficha.puede_guardar_nota
    with pytest.raises(ses.SinDocumento):
        mundo.sesion.guardar_nota()
    adjunto = mundo.zotero_simulado.adjunto("users/0", mundo.coleccion, "suelto.pdf", carpeta=(mundo.carpeta_zotero / "storage").as_posix())
    destino = mundo.carpeta_zotero / "storage" / adjunto / "suelto.pdf"
    destino.parent.mkdir(parents=True)
    from tests.ayudas import pdf_por_secciones
    pdf_por_secciones(destino, ["1 Introduction", "2 Method"])
    suelto = next(x for x in mundo.listar() if x.es_pdf_suelto)
    mundo.elegir(suelto)
    mundo.modelo.responde(Respuesta(RESUMEN))
    mundo.resumir()
    assert mundo.sesion.ficha.resumen is not None and not mundo.sesion.ficha.puede_guardar_nota
    assert [m for m, _ in mundo.zotero_simulado.peticiones if m != "GET"] == []


def test_fr_02_003_ca3_con_una_nota_ya_guardada_se_pide_confirmacion_antes_de_crear_otra(ventana, mundo):
    d = mundo.documento()
    abrir(ventana, mundo, d)
    mundo.modelo.responde(Respuesta(RESUMEN))
    ventana.boton_resumir.click()
    ventana.esperar()
    assert ventana.boton_nota.isEnabled()
    preguntas = []
    respuestas = [True, True, False, True, True]

    def preguntar(_padre, _titulo, texto, _boton):
        preguntas.append(texto)
        return respuestas.pop(0)

    ventana._preguntar = preguntar
    ventana.boton_nota.click()
    ventana.esperar()
    assert ventana.mensaje.text() == "Nota guardada en Zotero." and len(mundo.zotero_simulado.notas_creadas) == 1
    ventana.boton_nota.click()                          # ya existe: avisa y, sin confirmar, no crea otra
    ventana.esperar()
    assert preguntas[2].startswith("Ya existe una nota de ZoteroReader para este documento.")
    assert len(mundo.zotero_simulado.notas_creadas) == 1
    ventana.boton_nota.click()                          # con la segunda confirmación, crea otra y no toca la primera
    ventana.esperar()
    notas = mundo.zotero_simulado.notas_creadas
    assert len(notas) == 2 and notas[0]["clave"] != notas[1]["clave"]
    assert {m for m, _ in mundo.zotero_simulado.peticiones} == {"GET", "POST"}, "nunca edita ni borra"


def test_fr_02_003_ca4_si_zotero_rechaza_la_escritura_m15_y_el_resumen_sigue(mundo):
    con_resumen(mundo)
    mundo.zotero_simulado.rechaza_escritura = True
    with pytest.raises(ses.NotaNoGuardada) as e:
        mundo.sesion.guardar_nota()
    assert ses.mensaje_de_error(e.value) == "No se pudo guardar la nota en Zotero. El resumen sigue guardado en ZoteroReader."
    assert mundo.sesion.refrescar().resumen is not None and not mundo.sesion.ya_tiene_nota()
    assert mundo.zotero_simulado.notas_creadas == []


def test_fr_02_003_ca4_si_el_investigador_no_autoriza_tambien_m15(mundo):
    con_resumen(mundo)
    mundo.zotero_simulado.autoriza = False
    with pytest.raises(ses.NotaNoGuardada):
        mundo.sesion.guardar_nota()
    assert mundo.prefs.get_clave_zotero() == ""


def test_fr_02_003_una_clave_caducada_se_renueva_una_sola_vez(mundo):
    con_resumen(mundo)
    mundo.prefs.set_clave_zotero("clave-vieja-que-ya-no-vale")
    mundo.sesion.guardar_nota()
    assert mundo.zotero_simulado.autorizaciones == 1 and len(mundo.zotero_simulado.notas_creadas) == 1
    assert mundo.prefs.get_clave_zotero() == mundo.zotero_simulado.clave_escritura


def test_br_001_y_nfr_002_lo_unico_que_se_escribe_en_zotero_es_la_nota_pedida(mundo):
    con_resumen(mundo)
    mundo.traducir()
    assert {m for m, _ in mundo.zotero_simulado.peticiones} == {"GET"}, "resumir y traducir no escriben"
    mundo.sesion.guardar_nota()
    assert [r for m, r in mundo.zotero_simulado.peticiones if m == "POST"] == ["/api/local/authorize", "/api/users/0/items"]


# ---------------------------------------------------------------- T-24: copia legible en Markdown
def exportado(mundo) -> Path:
    archivos = list((mundo.tmp / "data" / "exportado").glob("*.md"))
    assert len(archivos) == 1, archivos
    return archivos[0]


def test_fr_03_007_ca1_al_completarse_la_traduccion_existe_el_md_con_titulo_f03_y_secciones(mundo):
    mundo.elegir(mundo.documento("Artículo exportable"))
    mundo.traducir()
    texto = exportado(mundo).read_text(encoding="utf-8")
    assert texto.startswith("# Artículo exportable\n\nGenerado por IA (claude-haiku-5-5). No lo cites: verifica contra el original.")
    posiciones = [texto.index(t) for t in ("## 1 Introducción", "## 2 Método", "## 3 Resultados", "## 4 Conclusión")]
    assert posiciones == sorted(posiciones) and "Section value 40.45 holds" in texto


def test_fr_03_007_ca2_una_traduccion_incompleta_o_con_fallos_no_exporta_nada(mundo):
    mundo.elegir(mundo.documento(extra={3: "FALLA-RED"}))
    mundo.traducir()
    assert not (mundo.tmp / "data" / "exportado").exists() or not list((mundo.tmp / "data" / "exportado").glob("*"))
    assert mundo.sesion.exportar() is None


def test_fr_03_007_ca3_una_seccion_marcada_lleva_m09_en_el_archivo(mundo):
    mundo.elegir(mundo.documento(extra={3: "ALTERA 94.3 here."}))
    mundo.traducir()
    texto = exportado(mundo).read_text(encoding="utf-8")
    assert "## 3 Resultados\n\n> Revisa las cifras de esta sección: faltan 1 del original (94.3)." in texto
    assert texto.count("Revisa las cifras") == 1


def test_fr_03_007_ca5_un_titulo_peligroso_no_saca_el_archivo_de_la_carpeta(mundo, tmp_path):
    carpeta = tmp_path / "exportado"
    for titulo in ('..\\..\\Windows\\system32\\x', "../../etc/passwd", 'a<b>:"/\\|?*c', "CON", "...", "", "x" * 300):
        ruta = exp.ruta_de_exportacion(titulo, "ab12cd34" * 8, carpeta)
        assert ruta.parent == carpeta.resolve() and ruta.suffix == ".md" and ".." not in ruta.name
        assert not set('<>:"/\\|?*') & set(ruta.name) and len(ruta.name) < 110
    assert exp.nombre_de_archivo("CON", "ab12cd34") == "documento [ab12cd34].md"
    mundo.elegir(mundo.documento('Título: con "comillas" y barras'))
    mundo.traducir()
    assert exportado(mundo).parent == (mundo.tmp / "data" / "exportado").resolve()


def test_fr_03_007_ca6_el_resumen_va_al_inicio_antes_de_la_primera_seccion(mundo):
    mundo.elegir(mundo.documento())
    mundo.modelo.responde(Respuesta(RESUMEN))
    mundo.resumir()
    mundo.traducir()
    texto = exportado(mundo).read_text(encoding="utf-8")
    assert texto.index("## Resumen") < texto.index("### Problema") < texto.index("## Traducción") < texto.index("## 1 Introducción")


# ---------------------------------------------------------------- T-25: releer en alta resolución
def test_fr_04_007_ca1_la_relectura_sustituye_y_vuelve_a_verificar_las_cifras(mundo):
    mundo.elegir(mundo.documento(extra={3: "ALTERA 94.3 here."}))
    mundo.traducir()
    assert mundo.sesion.ficha.secciones[2].estado == alm.MARCADA
    preparacion = mundo.sesion.preparar_relectura(3)
    assert preparacion.tipo == "releer" and preparacion.paginas == (3,) and preparacion.estimacion.tokens_entrada == 3900
    antes = len(mundo.modelo.peticiones)
    mundo.modelo.responde(Respuesta("\n## 3 Resultados\n" + "palabra " * 300 + "Section value 30.35 holds. ALTERA 94.3 here."))
    assert mundo.sesion.releer(preparacion) is True
    seccion = mundo.sesion.ficha.secciones[2]
    assert seccion.estado == alm.LISTA and seccion.cifras_faltantes == () and "ALTERA 94.3 here." in seccion.texto
    enviado = mundo.modelo.peticiones[-1]
    assert len(mundo.modelo.peticiones) == antes + 1
    tipos = [b["type"] for b in enviado["messages"][0]["content"]]
    assert tipos[:2] == ["document", "image"], "la página y su imagen en alta resolución"
    assert base64.b64decode(enviado["messages"][0]["content"][1]["source"]["data"])[:4] == b"\x89PNG"
    assert "imagen de esta misma página en alta resolución" in enviado["system"]


def test_fr_04_007_ca2_cancelar_la_estimacion_conserva_lo_anterior_y_no_pide_nada(ventana, mundo):
    abrir(ventana, mundo, mundo.documento())
    ventana.boton_traducir.click()
    ventana.esperar()
    antes, texto = len(mundo.modelo.peticiones), ventana.contenido.toPlainText()
    ventana.combo_seccion.setCurrentIndex(1)
    assert ventana.boton_releer.isEnabled()
    ventana.respuestas["confirmar"] = False
    ventana.boton_releer.click()
    ventana.esperar()
    assert ventana.respuestas["vistas"][-1].tipo == "releer"
    assert len(mundo.modelo.peticiones) == antes and ventana.contenido.toPlainText() == texto


def test_fr_04_007_una_relectura_rechazada_conserva_la_version_anterior(mundo):
    mundo.elegir(mundo.documento())
    mundo.traducir()
    anterior = mundo.sesion.ficha.secciones[1].texto
    mundo.modelo.responde(Respuesta("", "refusal"))
    assert mundo.sesion.releer(mundo.sesion.preparar_relectura(2)) is False
    assert mundo.sesion.ficha.secciones[1].texto == anterior and mundo.sesion.ficha.secciones[1].estado == alm.LISTA


def test_el_contenido_en_pantalla_incluye_el_aviso_de_ocr_y_la_marca(mundo):
    mundo.elegir(mundo.documento())
    mundo.traducir()
    texto = texto_de_contenido(mundo.sesion, mundo.sesion.ficha)
    assert texto.count("Generado por IA (claude-haiku-5-5)") == 4 and "SECCIÓN 1: 1 Introducción" in texto


def test_fr_02_003_mientras_zotero_espera_el_permiso_el_resto_de_la_pantalla_sigue_disponible(ventana, mundo, qt):
    """Hallazgo del cliente (2026-11-26): al guardar la nota por primera vez, todo quedaba deshabilitado."""
    import threading
    import time
    uno, otro = mundo.documento("Uno"), mundo.documento("Otro")
    abrir(ventana, mundo, uno)
    mundo.modelo.responde(Respuesta(RESUMEN), Respuesta(RESUMEN))
    ventana.boton_resumir.click()
    ventana.esperar()
    mundo.zotero_simulado.espera_del_permiso = threading.Event()        # Zotero abre su ventana y espera
    ventana.boton_nota.click()
    for _ in range(20):
        qt.processEvents()
        time.sleep(0.02)
    assert "Local API Authorization" in ventana.mensaje.text()
    assert not ventana.boton_nota.isEnabled(), "no se pide la nota dos veces"
    assert ventana.boton_resumir.isEnabled() and ventana.boton_traducir.isEnabled() and ventana.boton_escuchar_resumen.isEnabled()
    mundo.sesion.elegir(mundo.biblioteca, otro)                         # se puede pasar a otro documento…
    ventana._mostrar_ficha()
    assert ventana.boton_resumir.isEnabled()
    resumen = mundo.sesion.resumir(mundo.sesion.preparar("resumir"))    # …y resumirlo
    assert resumen.ok
    mundo.zotero_simulado.espera_del_permiso.set()                      # el investigador aprueba en Zotero
    ventana.esperar()
    assert ventana.mensaje.text() == "Nota guardada en Zotero." and len(mundo.zotero_simulado.notas_creadas) == 1
    assert mundo.zotero_simulado.notas_creadas[0]["parentItem"] == uno.clave, "la nota va al documento desde el que se pidió"

