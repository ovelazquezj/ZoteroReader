"""NFR-006 (ASVS 1.3.2), parte 1: el producto no ejecuta código dinámico.

Recorre todos los `.py` de `zoteroreader/` en cada corrida, así que cubre también el código de las
tareas siguientes. La parte 2 (un PDF con instrucciones dentro) se prueba en T-06.
"""
import ast
from pathlib import Path

PAQUETE = Path(__file__).resolve().parent.parent / "zoteroreader"
PROHIBIDAS = {"eval", "exec", "compile", "__import__"}
MODULOS_PROHIBIDOS = {"pickle", "marshal", "shelve"}
ATRIBUTOS_PROHIBIDOS = {("os", "system"), ("os", "popen")}


def hallazgos_en(fuente: str, nombre: str) -> list[str]:
    encontrados = []
    for nodo in ast.walk(ast.parse(fuente, filename=nombre)):
        if isinstance(nodo, ast.Call):
            f = nodo.func
            if isinstance(f, ast.Name) and f.id in PROHIBIDAS:
                encontrados.append(f"{nombre}:{nodo.lineno} llama a {f.id}()")
            if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) \
                    and (f.value.id, f.attr) in ATRIBUTOS_PROHIBIDOS:
                encontrados.append(f"{nombre}:{nodo.lineno} llama a {f.value.id}.{f.attr}()")
            for kw in nodo.keywords:
                if kw.arg == "shell" and not (isinstance(kw.value, ast.Constant) and kw.value.value is False):
                    encontrados.append(f"{nombre}:{nodo.lineno} usa shell=")
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                if alias.name.split(".")[0] in MODULOS_PROHIBIDOS:
                    encontrados.append(f"{nombre}:{nodo.lineno} importa {alias.name}")
        if isinstance(nodo, ast.ImportFrom) and (nodo.module or "").split(".")[0] in MODULOS_PROHIBIDOS:
            encontrados.append(f"{nombre}:{nodo.lineno} importa {nodo.module}")
    return encontrados


def test_nfr_006_el_paquete_no_usa_eval_exec_ni_equivalentes():
    archivos = sorted(PAQUETE.rglob("*.py"))
    assert archivos, "no se encontró el paquete zoteroreader/"
    encontrados = []
    for p in archivos:
        encontrados += hallazgos_en(p.read_text(encoding="utf-8"), p.relative_to(PAQUETE.parent).as_posix())
    assert encontrados == []


def test_nfr_006_el_detector_si_detecta():
    malo = "import pickle\nimport os\nx = eval('1')\nexec('y=1')\nos.system('dir')\nrun('a', shell=True)\n"
    assert len(hallazgos_en(malo, "malo.py")) == 5
