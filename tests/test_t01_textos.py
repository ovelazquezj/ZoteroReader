"""T-01: los textos de pantalla son exactamente los de la tabla de SRS-01 §3.0."""
import re
from pathlib import Path

import pytest

from zoteroreader import textos

RAIZ = Path(__file__).resolve().parent.parent
RE_FILA = re.compile(r"^\| ([MF]-\d{2}) \|[^|]*\| `(.+)` \|$", re.M)


def tabla_del_srs() -> dict[str, str]:
    srs = (RAIZ / "docs" / "SRS-01.md").read_text(encoding="utf-8")
    seccion = srs.split("### 3.0 ")[1].split("\n### ")[0]
    return dict(RE_FILA.findall(seccion))


TABLA = tabla_del_srs()


def test_srs_3_0_la_tabla_tiene_los_18_textos():
    esperados = {f"M-{n:02d}" for n in range(1, 16)} | {"F-01", "F-02", "F-03"}
    assert set(TABLA) == esperados


def test_srs_3_0_textos_py_no_tiene_textos_de_mas_ni_de_menos():
    assert set(textos.TEXTOS) == set(TABLA)


@pytest.mark.parametrize("clave", sorted(TABLA))
def test_srs_3_0_texto_igual_a_la_tabla(clave):
    assert textos.TEXTOS[clave] == TABLA[clave]


def test_fr_04_006_ca1_m09_lleva_numero_y_lista():
    assert textos.m09(["94.3", "82.90"]) == \
        "Revisa las cifras de esta sección: faltan 2 del original (94.3, 82.90)."


def test_fr_04_008_ca3_m13_lleva_el_numero_de_pagina():
    assert textos.m13(7) == "No se pudo leer la página 7: la imagen no es legible."


def test_fr_06_001_ca1_f01_con_modelo_tokens_y_coste():
    assert textos.f01("claude-haiku-5-5", 58500, 90000, 0.0509) == \
        "Modelo: claude-haiku-5-5 · Entrada: ~58500 tokens · Salida: ~90000 tokens · Coste estimado: ~$0.05 USD"


def test_fr_06_001_ca3_f01_sin_precio_dice_coste_no_disponible():
    texto = textos.f01("modelo-nuevo", 3900, 3500, None)
    assert texto == "Modelo: modelo-nuevo · Entrada: ~3900 tokens · Salida: ~3500 tokens · coste no disponible"
    assert "$" not in texto


def test_fr_03_004_f02_progreso():
    assert textos.f02(2, 4) == "Sección 2 de 4"


def test_br_005_f03_nombra_el_modelo():
    assert textos.f03("claude-haiku-5-5") == \
        "Generado por IA (claude-haiku-5-5). No lo cites: verifica contra el original."


def test_un_valor_con_letras_de_hueco_no_rompe_el_texto():
    # El nombre del modelo contiene "N" y "X": no debe confundirse con los huecos siguientes.
    assert textos.f01("X-N", 1, 2, 0.5) == \
        "Modelo: X-N · Entrada: ~1 tokens · Salida: ~2 tokens · Coste estimado: ~$0.50 USD"
