"""T-10: medición real, con gasto (tope 0.50 USD), del producto ya construido.

No es código del producto. Traduce página a página dos artículos de la colección del piloto con el
modelo de fábrica y mide: frases partidas entre páginas (DD-008), falsas alarmas de cifras (DD-009),
coste (NFR-008) y tiempo del resumen (NFR-009). Usa una base aparte, `data/medicion_t10.db`.

La clave es la de PHDjournal, leída de su archivo cifrado; no se copia ni se imprime.
"""
import base64
import json
import re
import sys
import time
from pathlib import Path

import win32crypt

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from zoteroreader import modelo as mod, resumen as res, traduccion as tr          # noqa: E402
from zoteroreader.almacen import Almacen                                            # noqa: E402
from zoteroreader.config import DIR_DATOS, Preferencias                             # noqa: E402
from zoteroreader.pdfdoc import DocumentoPdf, validar_ruta                          # noqa: E402
from zoteroreader.zotero_local import ZoteroLocal                                   # noqa: E402

TOPE_USD = 0.45
COLECCION = ["Investigacion", "Articulos", "2026", "Muestra"]
DOCUMENTOS = [("Artículo B", True), ("Artículo D", False)]        # (inicio del título, ¿también resumen?)


def clave_de_phdjournal() -> str:
    cfg = json.loads(Path(r"PHDjournal\data\config.json").read_text(encoding="utf-8"))
    _d, datos = win32crypt.CryptUnprotectData(base64.b64decode(cfg["clave_claude_cifrada"]),
                                              b"PHDjournal/claude-api-key/v1", None, None, 0)
    return datos.decode("utf-8")


def buscar(colecciones, ruta):
    c = next(x for x in colecciones if x.nombre == ruta[0])
    return c if len(ruta) == 1 else buscar(c.hijas, ruta[1:])


def frases(texto: str) -> list[str]:
    limpio = re.sub(r"\s+", " ", re.sub(r"^#+ .*$|^\|.*$", " ", texto, flags=re.M))
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+", limpio) if len(f.split()) >= 6]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    zotero = ZoteroLocal()
    grupo = zotero.bibliotecas()[1]
    docs = zotero.documentos(grupo, buscar(zotero.colecciones(grupo), COLECCION))
    cliente = mod.crear_cliente(clave_de_phdjournal())
    modelo = mod.Modelo(cliente)
    gasto = 0.0
    informe = {"modelo": modelo.modelo, "documentos": []}
    with Almacen(DIR_DATOS / "medicion_t10.db") as almacen:
        for inicio, con_resumen in DOCUMENTOS:
            d = next(x for x in docs if x.titulo.startswith(inicio))
            ruta = validar_ruta(d.pdfs[0].ruta, carpeta_zotero=Preferencias().carpeta_zotero())
            with DocumentoPdf(ruta) as doc:
                fila = {"titulo": inicio, "paginas": doc.num_paginas}
                if con_resumen and gasto < TOPE_USD:
                    t0 = time.time()
                    r = res.resumir(modelo, doc)
                    gasto += r.usd or 0
                    fila["resumen"] = {"estado": r.estado, "segundos": round(time.time() - t0, 1), "palabras": r.palabras,
                                       "apartados_faltantes": list(r.apartados_faltantes), "usd": round(r.usd or 0, 4),
                                       "tokens": [r.tokens_entrada, r.tokens_salida]}
                    if r.ok:
                        almacen.guardar_resumen(doc.huella, texto=r.texto, modelo=r.modelo, usd=r.usd)
                    print("resumen", inicio, fila["resumen"], flush=True)
                traductor = tr.Traductor(modelo, doc, almacen, al_avanzar=lambda t: print("  ", t, flush=True))
                pendientes = traductor.paginas_pendientes()
                estimacion = traductor.estimar()
                if gasto + (estimacion.usd or 0) * 1.5 > TOPE_USD:
                    print("TOPE: no se traduce", inicio)
                    break
                t0 = time.time()
                r = traductor.traducir()
                gasto += r.usd or 0
                vistas = tr.vista_de_secciones(almacen, doc.huella)
                paginas = {p["numero"]: p for p in almacen.paginas(doc.huella)}
                hechas = [paginas[n] for n in sorted(paginas) if paginas[n]["estado"] == "hecha"]
                repetidas, sin_cierre = [], []
                for a, b in zip(hechas, hechas[1:]):
                    fa, fb = frases(a["texto_es"]), frases(b["texto_es"])
                    if fa and fb and (fa[-1] in b["texto_es"] or fb[0] in a["texto_es"]):
                        repetidas.append([a["numero"], b["numero"]])
                    final = re.sub(r"\[NOTA AL PIE\].*", "", a["texto_es"], flags=re.S).rstrip()
                    if final and final[-1] not in ".!?:|)*”\"":
                        sin_cierre.append([a["numero"], final[-60:]])
                fila.update({
                    "metodo": traductor.division.metodo, "secciones": len(vistas), "paginas_cuerpo": len(traductor.division.paginas_cuerpo),
                    "paginas_pedidas": len(pendientes), "paginas_hechas": r.paginas_hechas, "segundos": round(time.time() - t0, 1),
                    "estimado_usd": round(estimacion.usd or 0, 4), "real_usd": round(r.usd or 0, 4),
                    "tokens": [r.tokens_entrada, r.tokens_salida],
                    "estados_pagina": {n: (p["estado"], p["error"], p["continuaciones"]) for n, p in paginas.items()},
                    "estados_seccion": [(v.orden, v.titulo[:40], v.estado, list(v.cifras_faltantes)) for v in vistas],
                    "frases_repetidas_entre_paginas": repetidas, "paginas_sin_cierre_de_frase": sin_cierre,
                    "marcas": {m: sum(p["texto_es"].count(m) for p in hechas)
                               for m in (tr.MARCA_TABLA, tr.MARCA_FIGURA, tr.MARCA_ECUACION, tr.MARCA_NOTA, tr.MARCA_ILEGIBLE)},
                })
                informe["documentos"].append(fila)
                print(json.dumps({k: v for k, v in fila.items() if k != "estados_pagina"}, ensure_ascii=False, indent=1), flush=True)
    informe["gasto_total_usd"] = round(gasto, 4)
    (DIR_DATOS / "medicion_t10.json").write_text(json.dumps(informe, ensure_ascii=False, indent=1), encoding="utf-8")
    print("GASTO TOTAL USD", round(gasto, 4))
    return 0


if __name__ == "__main__":
    sys.exit(main())
