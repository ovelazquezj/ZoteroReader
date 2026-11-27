"""T-25: comprobación real de SUP-011 (una petición, gasto menor de 0.05 USD).

Relee con Haiku 5.5, añadiendo la imagen en alta resolución, una página con tablas ya traducida en
la medición de T-10, y compara las cifras de las tablas antes y después. No es código del producto.
"""
import shutil
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "piloto"))

from medicion_t10 import COLECCION, buscar, clave_de_phdjournal                     # noqa: E402
from zoteroreader import cifras, modelo as mod, traduccion as tr                    # noqa: E402
from zoteroreader.almacen import Almacen                                            # noqa: E402
from zoteroreader.config import DIR_DATOS                                           # noqa: E402
from zoteroreader.pdfdoc import DocumentoPdf                                        # noqa: E402
from zoteroreader.zotero_local import ZoteroLocal                                   # noqa: E402

PAGINA = 8
sys.stdout.reconfigure(encoding="utf-8")
shutil.copyfile(DIR_DATOS / "medicion_t10.db", DIR_DATOS / "medicion_t25.db")
zotero = ZoteroLocal()
grupo = zotero.bibliotecas()[1]
d = next(x for x in zotero.documentos(grupo, buscar(zotero.colecciones(grupo), COLECCION)) if x.titulo.startswith("Artículo B"))


def tablas(texto: str) -> str:
    return "\n".join(l for l in texto.splitlines() if l.lstrip().startswith("|"))


with Almacen(DIR_DATOS / "medicion_t25.db") as almacen, DocumentoPdf(d.pdfs[0].ruta) as doc:
    t = tr.Traductor(mod.Modelo(mod.crear_cliente(clave_de_phdjournal())), doc, almacen)
    antes = almacen.pagina(doc.huella, PAGINA)
    original = cifras.LectorCifras(doc).de_pagina(PAGINA)
    t0 = time.time()
    sustituida = t.releer_pagina(PAGINA)
    despues = almacen.pagina(doc.huella, PAGINA)
    c_antes, c_despues = cifras.extraer(tablas(antes["texto_es"])), cifras.extraer(tablas(despues["texto_es"]))
    print("sustituida:", sustituida, "| segundos:", round(time.time() - t0, 1), "| usd:", round(despues["usd"] or 0, 4),
          "| tokens:", despues["tokens_entrada"], despues["tokens_salida"])
    print("cifras del original en la página:", sum(original.values()), "| distintas:", len(original))
    print("faltan antes:", cifras.faltantes(original, antes["texto_es"]), "| faltan después:", cifras.faltantes(original, despues["texto_es"]))
    print("valores en tablas antes:", sum(c_antes.values()), "| después:", sum(c_despues.values()),
          "| solo antes:", sorted((c_antes - c_despues).elements())[:12], "| solo después:", sorted((c_despues - c_antes).elements())[:12])
    print("filas de tabla antes/después:", len(tablas(antes["texto_es"]).splitlines()), len(tablas(despues["texto_es"]).splitlines()))
    print("secciones:", [(v.orden, v.estado, list(v.cifras_faltantes)) for v in tr.vista_de_secciones(almacen, doc.huella)])
