"""T-01: CONFIG es exactamente el de SDD-01 §4."""
import ast
from pathlib import Path

from zoteroreader.config import CONFIG

RAIZ = Path(__file__).resolve().parent.parent


def config_del_sdd() -> dict:
    sdd = (RAIZ / "docs" / "SDD-01.md").read_text(encoding="utf-8")
    bloque = sdd.split("```python\n")[1].split("```")[0]
    asignacion = ast.parse(bloque).body[0]
    assert asignacion.targets[0].id == "CONFIG"
    return ast.literal_eval(asignacion.value)


def test_sdd_4_config_igual_al_diseno():
    assert CONFIG == config_del_sdd()


def test_fr_07_002_el_modelo_de_fabrica_tiene_precio():
    assert CONFIG["modelo_fabrica"] in CONFIG["precios_usd_por_mtok"]
