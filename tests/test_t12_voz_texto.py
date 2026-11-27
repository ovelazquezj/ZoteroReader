"""T-12: texto para la voz (FR-05-004, FR-04-004/CA2-3, FR-04-006/CA2-3, FR-05-001/CA3, FR-05-002/CA1-2)."""
import pytest

from zoteroreader import almacen as alm
from zoteroreader import cifras, voz_texto as vt
from zoteroreader.traduccion import VistaSeccion


def vista(orden, titulo, texto, estado=alm.LISTA):
    return VistaSeccion(orden, titulo, estado, texto, (), "", "Generado por IA (m).", False, (orden,))


# ---------------------------------------------------------------- FR-05-004
def test_fr_05_004_ca1_sin_citas_entre_corchetes_ni_url():
    dicho = vt.texto_para_voz("como se muestra en [12, 15] y en https://example.org/x")
    assert "[12, 15]" not in dicho and "example.org" not in dicho and "12" not in dicho
    assert dicho == "como se muestra en y en"
    assert vt.texto_para_voz("Véase [3]–[5], [7] y www.sitio.org/a.") == "Véase, y."


def test_fr_05_004_ca2_conserva_las_cifras_y_la_referencia_a_la_tabla():
    dicho = vt.texto_para_voz("mejora de 12.5 a 3.07 (véase la Tabla 2)")
    assert dicho == "mejora de 12.5 a 3.07 (véase la Tabla 2)"


def test_fr_05_004_ca3_sin_marcas_de_formato():
    dicho = vt.texto_para_voz("## 2 Método\n\nUsamos **BERT** y *ajuste fino*:\n\n- primer paso\n- segundo paso\n\n> una cita\n\n`codigo`")
    for marca in ("**", "#", "*", "- ", ">", "`"):
        assert marca not in dicho, marca
    assert dicho.splitlines()[0] == "2 Método."
    assert "Usamos BERT y ajuste fino:" in dicho and "primer paso" in dicho and "codigo" in dicho


def test_fr_05_004_ca4_ni_la_llamada_ni_el_texto_de_la_nota_al_pie():
    texto = "El modelo converge¹ en 20 épocas.\n\n[NOTA AL PIE] ¹ Con semilla 42 en todos los casos."
    dicho = vt.texto_para_voz(texto)
    assert dicho == "El modelo converge en 20 épocas."
    assert "42" not in dicho and "¹" not in dicho


def test_fr_05_004_ca5_la_cita_de_autor_y_ano_se_conserva():
    assert vt.texto_para_voz("según Vaswani et al. (2017) y (Devlin et al., 2019) [4]") == \
        "según Vaswani et al. (2017) y (Devlin et al., 2019)"


def test_fr_05_004_no_toca_ninguna_cifra():
    texto = "Entrenamos 300 épocas con tasa 0.001 y lote 64; logramos 82.90 de F1, -0.5 de deriva y 1,024 tokens."
    assert cifras.faltantes(cifras.extraer(texto), vt.texto_para_voz(texto)) == []


# ---------------------------------------------------------------- FR-04-004: unidades y notaciones
def test_fr_04_004_ca2_las_unidades_se_dicen_completas():
    assert vt.texto_para_voz("3.07 ms") == "3.07 milisegundos"
    assert vt.texto_para_voz("de 12.5ms a 1 ms, 5 GB, 2.4 GHz, 65%, 30 dB y 1 kg") == \
        "de 12.5 milisegundos a 1 milisegundo, 5 gigabytes, 2.4 gigahercios, 65 por ciento, 30 decibelios y 1 kilogramo"


def test_fr_04_004_ca2_una_letra_suelta_sin_cifra_no_es_una_unidad():
    assert vt.texto_para_voz("el canal m y la variable s de K clases") == "el canal m y la variable s de K clases"
    assert vt.texto_para_voz("GPT-4 m") == "GPT-4 m", "sin cifra propia delante no se toca"
    assert vt.texto_para_voz("5 modelos") == "5 modelos"


@pytest.mark.parametrize("escrito, dicho", [
    ("1e-5", "diez a la menos cinco"), ("10⁻⁵", "diez a la menos cinco"), ("10^-5", "diez a la menos cinco"),
    ("10^{-5}", "diez a la menos cinco"), ("3e-4", "3 por diez a la menos cuatro"), ("2.5 × 10⁻³", "2.5 por diez a la menos tres"),
    ("10⁶", "diez a la seis"), ("1e25", "diez a la 25"),
])
def test_fr_04_004_ca3_la_notacion_cientifica_se_dice_con_palabras(escrito, dicho):
    assert vt.texto_para_voz(f"una tasa de {escrito} fija") == f"una tasa de {dicho} fija"


# ---------------------------------------------------------------- tablas, figuras y ecuaciones (FR-05-002/CA2)
SECCION = """## 3 Resultados

La Tabla 2 compara los modelos.

Tabla 2: Exactitud por modelo

| Modelo | Exactitud | F1 |
|---|---|---|
| BERT | 94.3 | 82.90 |
| LSTM | 88.1 | 79.45 |
| CNN | 85.0 | - |

Descripción para voz: Tabla 2, exactitud por modelo. Compara tres modelos por exactitud y F1; el más alto es BERT, exactitud: 94.3.

Figura 3: Latencia frente a tamaño de lote

Descripción de la figura: gráfica de líneas; el eje horizontal es el tamaño de lote y el vertical la latencia en ms. La latencia crece con el lote.

La pérdida es:

$$L = -\\sum y \\log(\\hat{y}) \\quad (4)$$

Para voz: L es igual a menos la suma de y por el logaritmo de y estimada. Es la ecuación 4.

Como muestra la ecuación 4, el ajuste es estable."""


def test_fr_05_002_ca2_las_descripciones_van_en_su_lugar():
    dicho = vt.texto_para_voz(SECCION)
    orden = [dicho.index(t) for t in ("La Tabla 2 compara", "Tabla 2: Exactitud por modelo", "Compara tres modelos",
                                      "Figura 3: Latencia", "Descripción de la figura:", "La pérdida es:",
                                      "L es igual a menos la suma", "Como muestra la ecuación 4")]
    assert orden == sorted(orden)


def test_fr_04_001_ca2_la_voz_dice_la_descripcion_y_no_recita_la_tabla():
    dicho = vt.texto_para_voz(SECCION)
    assert "Tabla 2, exactitud por modelo" in dicho and "BERT, exactitud: 94.3" in dicho
    assert "|" not in dicho and "Descripción para voz" not in dicho
    for valor in ("82.90", "88.1", "79.45", "85.0"):
        assert valor not in dicho, "no recita los valores de la tabla"


def test_fr_04_002_ca3_la_descripcion_de_la_figura_va_precedida_de_su_marca():
    dicho = vt.texto_para_voz(SECCION)
    assert "Descripción de la figura: gráfica de líneas" in dicho
    assert "la latencia en milisegundos" not in dicho and "la latencia en ms" in dicho, "una unidad sin cifra no se toca"


def test_fr_04_003_ca1_la_ecuacion_se_dice_con_palabras_y_no_con_su_notacion():
    dicho = vt.texto_para_voz(SECCION)
    assert "L es igual a menos la suma de y por el logaritmo de y estimada" in dicho
    assert "\\sum" not in dicho and "$$" not in dicho and "Para voz" not in dicho
    en_una_linea = vt.texto_para_voz("Así:\n\nR₁ ≥ I(X;Y₁)   (4)\n\nPara voz: R sub uno es mayor o igual que la información mutua.")
    assert en_una_linea == "Así:\n\nR sub uno es mayor o igual que la información mutua."


# ---------------------------------------------------------------- secciones y resumen
def test_fr_05_002_ca1_las_secciones_en_orden_con_su_titulo_antes():
    vistas = [vista(1, "1 Introducción", "## 1 Introducción\n\nTexto uno."), vista(2, "Páginas 4 a 6", "Texto dos, sin encabezado."),
              vista(3, "3 Resultados", "## 3 Resultados\n\nTexto tres."), vista(4, "4 Conclusión", "")]
    voz = vt.documento_para_voz(vistas)
    assert [orden for orden, _ in voz] == [1, 2, 3], "una sección sin texto todavía no se lee"
    assert voz[0][1] == "1 Introducción.\n\nTexto uno."
    assert voz[1][1] == "Páginas 4 a 6.\n\nTexto dos, sin encabezado."
    assert voz[2][1].startswith("3 Resultados.") and voz[2][1].count("3 Resultados") == 1


def test_fr_04_006_ca2_y_ca3_el_aviso_solo_en_la_seccion_marcada():
    marcada = vt.seccion_para_voz(vista(2, "2 Método", "## 2 Método\n\nUsamos 94.3.", estado=alm.MARCADA))
    normal = vt.seccion_para_voz(vista(2, "2 Método", "## 2 Método\n\nUsamos 94.3."))
    assert marcada == "2 Método.\n\nAtención: esta sección tiene cifras por revisar.\n\nUsamos 94.3."
    assert "Atención" not in normal and normal == "2 Método.\n\nUsamos 94.3."


def test_fr_05_001_ca3_el_resumen_para_voz_son_los_5_apartados_y_nada_mas():
    resumen = "\n\n".join(f"## {a}\nContenido de **{a.lower()}** con 94.3 [2]." for a in
                          ("Problema", "Método", "Resultados", "Limitaciones", "Por qué importa"))
    dicho = vt.resumen_para_voz(resumen)
    assert [l for l in dicho.splitlines() if l.endswith(".") and " " not in l.rstrip(".") or l == "Por qué importa."] == \
        ["Problema.", "Método.", "Resultados.", "Limitaciones.", "Por qué importa."]
    assert "Generado por IA" not in dicho and "#" not in dicho and "**" not in dicho and "[2]" not in dicho
    assert dicho.count("94.3") == 5
