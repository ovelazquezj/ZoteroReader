"""T-10, segunda pasada: (1) sin gasto, vuelve a verificar las cifras de lo ya traducido con las
exclusiones corregidas; (2) con gasto mínimo, repite 3 páginas con la instrucción de CR-004."""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "piloto"))

from medicion_t10 import COLECCION, buscar, clave_de_phdjournal                     # noqa: E402
from tests.modelo_simulado import ModeloSimulado                                    # noqa: E402
from zoteroreader import modelo as mod, traduccion as tr                            # noqa: E402
from zoteroreader.almacen import Almacen                                            # noqa: E402
from zoteroreader.config import DIR_DATOS                                           # noqa: E402
from zoteroreader.pdfdoc import DocumentoPdf                                        # noqa: E402
from zoteroreader.zotero_local import ZoteroLocal                                   # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
zotero = ZoteroLocal()
grupo = zotero.bibliotecas()[1]
docs = zotero.documentos(grupo, buscar(zotero.colecciones(grupo), COLECCION))
with Almacen(DIR_DATOS / "medicion_t10.db") as almacen:
    for inicio in ("Artículo B", "Artículo D"):
        d = next(x for x in docs if x.titulo.startswith(inicio))
        with DocumentoPdf(d.pdfs[0].ruta) as doc:
            falso = ModeloSimulado()
            t = tr.Traductor(mod.Modelo(falso), doc, almacen)
            t.traducir()
            assert falso.peticiones == []
            print(inicio, "→", [(v.orden, v.estado, list(v.cifras_faltantes)) for v in tr.vista_de_secciones(almacen, doc.huella)])
if "--gastar" in sys.argv:
    d = next(x for x in docs if x.titulo.startswith("Artículo B"))
    with Almacen(DIR_DATOS / "medicion_t10b.db") as almacen, DocumentoPdf(d.pdfs[0].ruta) as doc:
        t = tr.Traductor(mod.Modelo(mod.crear_cliente(clave_de_phdjournal())), doc, almacen)
        r = t.traducir([2, 3, 4])
        print("gasto", round(r.usd or 0, 4), "hechas", r.paginas_hechas)
        paginas = {p["numero"]: p["texto_es"] for p in almacen.paginas(doc.huella)}
        for n in (2, 3):
            fin = re.sub(r"\[NOTA AL PIE\].*", "", paginas[n], flags=re.S).rstrip()
            print(f"--- fin de {n}: …{fin[-110:]!r}\n--- inicio de {n + 1}: {paginas[n + 1][:150]!r}")
        cosido = tr.unir_paginas([paginas[2], paginas[3], paginas[4]])
        print("párrafos:", [len(paginas[n].split("\n\n")) for n in (2, 3, 4)], "→ cosido", len(cosido.split("\n\n")))
