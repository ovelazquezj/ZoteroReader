#!/usr/bin/env python3
# Copyright (c) 2026 Omar Francisco Velazquez Juarez — MIT License (ver LICENSE)
"""Auditoría automática de trazabilidad de ZoteroReader.

Procedencia: `auditoria/verificar_trazabilidad.py` del Taller SDD con IA (mismo autor, MIT),
adaptado en la fase 4 (SDD-01 §7) a un proyecto en Python: revisa los `.py` del paquete
`zoteroreader/` en lugar de `.js`/`.html`, y exige el paquete en lugar de `index.html`.

Uso:
    python verificar_trazabilidad.py <carpeta_proyecto> [--md reporte.md]

La carpeta debe tener el archivo de instrucciones del agente (AGENTS.md, .github/copilot-instructions.md, CLAUDE.md
o GEMINI.md), docs/ (VISION-00, SRS-01, SDD-01, BITACORA, CR-*) y el paquete zoteroreader/.
Revisa la cadena SRS → SDD → código (los .py de zoteroreader/, sin contar las pruebas) → BITACORA, el historial de CR
y, si la carpeta es un repositorio Git, que los commits citen IDs.
Código de salida: 0 si no hay hallazgos críticos, 1 si los hay.
"""
import argparse
import io
import re
import subprocess
import sys
from pathlib import Path

RE_FR_HEAD = re.compile(r"^#{2,4}\s+(?:~~)?(FR-\d{2}-\d{3})\b(.*)$", re.M)
RE_FR = re.compile(r"\bFR-\d{2}-\d{3}\b")
RE_CA_LINE = re.compile(r"\*\*(CA\d+)\b")
RE_VERIF = re.compile(r"(FR-\d{2}-\d{3})\s*[/·, ]\s*(CA\d+)[^|]*\|([^|]+)\|", re.I)
RE_FRONT = re.compile(r"^---\s*\n(.*?)\n---", re.S)
RE_ID = re.compile(r"\b(T-\d{2}|FR-\d{2}-\d{3}|NFR-\d{3}|BR-\d{3}|CR-\d{3}|PA-[A-Z]?\d{2,3}|DD-\d{3}|ADR-\d{4}"
                   r"|SRS-\d{2}|SDD-\d{2}|VISION-\d{2})\b")
# Orden de preferencia del archivo de instrucciones del agente (CR-003 PA-C12).
INSTRUCCIONES = ["AGENTS.md", ".github/copilot-instructions.md", "CLAUDE.md", "GEMINI.md"]
EXCLUIR = {".git", "docs", "tests", "piloto", "herramientas", "data", ".venv", "__pycache__"}
PAQUETE = "zoteroreader"


def leer(p):
    return io.open(p, encoding="utf-8").read() if p.exists() else ""


def es_prueba(p):
    n = p.name.lower()
    return n.startswith(("prueba", "test")) or ".test." in n or ".spec." in n


def codigo_del_proyecto(raiz):
    """Todos los .py del paquete del producto, sin pruebas ni carpetas auxiliares."""
    archivos = sorted(p for p in (raiz / PAQUETE).rglob("*.py")
                      if p.is_file() and not es_prueba(p)
                      and not set(p.relative_to(raiz).parts[:-1]) & EXCLUIR)
    return "\n".join(leer(p) for p in archivos), [p.relative_to(raiz).as_posix() for p in archivos]


def historial_git(raiz):
    """[(hash, autor, asunto)] si la carpeta es un repositorio Git; None si no lo es."""
    if not (raiz / ".git").exists():
        return None
    try:
        salida = subprocess.run(["git", "-C", str(raiz), "log", "--format=%h%x09%an%x09%s"],
                                capture_output=True, text=True, encoding="utf-8", check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return [tuple(l.split("\t", 2)) for l in salida.splitlines() if l.count("\t") >= 2]


def frontmatter(texto):
    m = RE_FRONT.match(texto)
    datos = {}
    if m:
        for linea in m.group(1).splitlines():
            if ":" in linea and not linea.startswith(" "):
                k, v = linea.split(":", 1)
                datos[k.strip()] = v.split("#")[0].strip()
    return datos


def requisitos(srs):
    """Devuelve {FR: {prioridad, cas, obsoleto}} a partir de los encabezados ### FR-…"""
    reqs = {}
    heads = list(RE_FR_HEAD.finditer(srs))
    for i, h in enumerate(heads):
        fin = heads[i + 1].start() if i + 1 < len(heads) else len(srs)
        bloque = srs[h.start():fin]
        bloque = bloque.split("\n## ")[0]
        prio = re.search(r"\*\*Prioridad:\*\*\s*(\w+)", bloque)
        obsoleto = "obsoleto" in h.group(2).lower() or "~~" in h.group(0) or \
            re.search(r"\*\*Estado:\*\*\s*obsoleto", bloque, re.I) is not None
        reqs[h.group(1)] = {
            "prioridad": prio.group(1) if prio else "?",
            "cas": sorted(set(RE_CA_LINE.findall(bloque)), key=lambda c: int(c[2:])),
            "obsoleto": obsoleto,
        }
    return reqs


def auditar(raiz: Path):
    docs = raiz / "docs"
    encontrados = [n for n in INSTRUCCIONES if (raiz / n).exists()]
    instr = encontrados[0] if encontrados else INSTRUCCIONES[0]
    clave_instr = (f"Instrucciones del agente ({instr})" if encontrados
                   else "Instrucciones del agente (AGENTS.md u otro de docs/agentes-viables.md)")
    archivos = {
        clave_instr: raiz / instr, "VISION-00": docs / "VISION-00.md",
        "SRS-01": docs / "SRS-01.md", "SDD-01": docs / "SDD-01.md",
        "BITACORA": docs / "BITACORA.md", f"Paquete {PAQUETE}/": raiz / PAQUETE / "__main__.py",
    }
    hallazgos = []  # (severidad, mensaje)
    presentes = {k: p.exists() for k, p in archivos.items()}
    for k, ok in presentes.items():
        if not ok:
            hallazgos.append(("CRÍTICO", f"Falta {k}"))
    if len(encontrados) > 1:
        hallazgos.append(("MENOR", f"Hay {len(encontrados)} archivos de instrucciones ({', '.join(encontrados)}); "
                                   f"se audita {instr}. Revisa que no se contradigan"))

    srs, sdd = leer(archivos["SRS-01"]), leer(archivos["SDD-01"])
    bit = leer(archivos["BITACORA"])
    code, archivos_codigo = codigo_del_proyecto(raiz)
    claude = leer(archivos[clave_instr])
    crs = sorted(docs.glob("CR-*.md")) if docs.exists() else []

    for nombre, texto in (("SRS-01", srs), ("SDD-01", sdd)):
        fm = frontmatter(texto)
        if texto and fm.get("estado") != "aprobado":
            hallazgos.append(("MAYOR", f"{nombre} no está aprobado (estado: {fm.get('estado', '?')})"))
    if claude and len(claude.splitlines()) > 200:
        hallazgos.append(("MENOR", f"{instr} tiene {len(claude.splitlines())} líneas; debería ser un índice corto"))

    reqs = requisitos(srs)
    vigentes = {k: v for k, v in reqs.items() if not v["obsoleto"]}
    en_sdd = set(RE_FR.findall(sdd))
    en_code = set(RE_FR.findall(code))
    verif = {}
    # Solo la sección "## 2. Verificación" cuenta como evidencia de verificación.
    m2 = re.search(r"^## 2\..*?(?=^## 3\.|\Z)", bit, re.S | re.M)
    bit_verif = m2.group(0) if m2 else bit
    for fr, ca, celda in RE_VERIF.findall(bit_verif):
        c = celda.upper()
        # Una celda puede mezclar resultados ("PASS (lógica) · PENDIENTE-HUMANO (visual)"): manda el más débil.
        res = "FAIL" if "FAIL" in c else "PENDIENTE-HUMANO" if "PENDIENTE" in c else "PASS" if "PASS" in c else None
        if res:
            verif[(fr, ca.upper())] = res  # la última fila manda

    filas = []
    for fr, info in vigentes.items():
        estados = [verif.get((fr, ca), "SIN-VERIFICAR") for ca in info["cas"]]
        filas.append((fr, info["prioridad"], fr in en_sdd, fr in en_code, info["cas"], estados))
        if fr not in en_sdd:
            hallazgos.append(("MAYOR", f"{fr} no aparece en SDD-01 (requisito sin diseño)"))
        if fr not in en_code and code:
            sev = "CRÍTICO" if info["prioridad"] == "Must" else "MENOR"
            hallazgos.append((sev, f"{fr} ({info['prioridad']}) no está referenciado en el código"))
        if len(info["cas"]) < 2:
            hallazgos.append(("MENOR", f"{fr} tiene menos de 2 criterios de aceptación"))
        for ca, est in zip(info["cas"], estados):
            if est == "FAIL":
                hallazgos.append(("CRÍTICO" if info["prioridad"] == "Must" else "MAYOR", f"{fr}/{ca} en FAIL"))
            elif est == "SIN-VERIFICAR" and info["prioridad"] == "Must":
                hallazgos.append(("MAYOR", f"{fr}/{ca} (Must) sin verificación en BITACORA"))

    huerfanos = sorted(en_code - set(reqs))
    for fr in huerfanos:
        hallazgos.append(("MAYOR", f"El código cita {fr}, que no existe en SRS-01 (alcance no autorizado)"))
    obsoletos_en_codigo = sorted(fr for fr in en_code if fr in reqs and reqs[fr]["obsoleto"])
    for fr in obsoletos_en_codigo:
        hallazgos.append(("MENOR", f"El código todavía cita {fr}, que está obsoleto"))

    pa_abiertas = re.findall(r"\|\s*(PA-\d{3})\s*\|[^\n]*\|\s*abierta\s*\|", srs + sdd)
    for pa in pa_abiertas:
        hallazgos.append(("MAYOR", f"{pa} sigue abierta"))
    # PA levantadas durante la construcción (bitácora/SDD) que nunca se registraron ni respondieron en un documento.
    pa_registradas = set(re.findall(r"\|\s*(PA-\d{3})\s*\|", srs))
    # Las PA de un CR se responden en la tabla del propio CR o en un archivo de respuestas del cliente.
    respuestas = [leer(c) for c in crs] + ([leer(f) for f in sorted(docs.glob("RESPUESTAS*.md"))] if docs.exists() else [])
    for linea in "\n".join(respuestas).splitlines():
        m = re.match(r"\|\s*(PA-\d{3})\s*\|", linea)
        if m and not re.search(r"\|\s*abierta\s*\|", linea):
            pa_registradas.add(m.group(1))
    for linea in (sdd + "\n" + bit).splitlines():
        if re.search(r"due|respuesta|respond|cerrad|acept|aprob|rechaz", linea, re.I) and not re.search(r"abiert|pendiente|sin respuesta", linea, re.I):
            pa_registradas |= set(re.findall(r"PA-\d{3}", linea))
    for pa in sorted(set(re.findall(r"PA-\d{3}", sdd + bit)) - pa_registradas):
        hallazgos.append(("MENOR", f"{pa} se menciona pero no consta su respuesta del dueño"))
    # Resultado más reciente de cada NFR en la bitácora (2.ª columna = qué se verificó, 3.ª = resultado).
    nfr_res = {}
    for linea in bit_verif.splitlines():
        celdas = [c.strip() for c in linea.split("|")]
        if len(celdas) > 4 and re.search(r"NFR-\d{3}", celdas[2]):
            c = celdas[3].upper()
            r_ = "FAIL" if "FAIL" in c else "PENDIENTE-HUMANO" if "PENDIENTE" in c else "PASS" if "PASS" in c else None
            if r_:
                for nfr in re.findall(r"NFR-\d{3}", celdas[2]):
                    nfr_res[nfr] = r_
    nfr_obsoletos = set(re.findall(r"(NFR-\d{3})[^\n]*obsoleto", srs, re.I))
    for nfr, r_ in sorted(nfr_res.items()):
        if r_ == "FAIL" and nfr not in nfr_obsoletos:
            hallazgos.append(("MAYOR", f"{nfr} en FAIL según la BITACORA"))
    sin_soporte = re.findall(r"\|\s*(SUP-\d{3})\s*\|[^\n]*\[sin soporte\]", srs)

    cr_info = []
    for cr in crs:
        t = leer(cr)
        fm = frontmatter(t)
        cid = fm.get("id", cr.stem)
        en_hist_srs = cid in srs.split("## 8.")[-1] if "## 8." in srs else cid in srs
        en_hist_sdd = cid in sdd
        nuevos = set(RE_FR.findall(t))
        faltan = sorted(fr for fr in nuevos if fr not in reqs)
        cr_info.append((cid, fm.get("estado", "?"), en_hist_srs, en_hist_sdd, faltan))
        if fm.get("estado") not in ("verificado", "implementado", "rechazado"):
            hallazgos.append(("MAYOR", f"{cid} en estado '{fm.get('estado')}' (no cerrado)"))
        if fm.get("estado") != "rechazado":
            if not en_hist_srs:
                hallazgos.append(("MAYOR", f"{cid} no aparece en el historial de SRS-01"))
            if not en_hist_sdd:
                hallazgos.append(("MAYOR", f"{cid} no aparece en SDD-01"))
            for fr in faltan:
                hallazgos.append(("MAYOR", f"{cid} menciona {fr}, que no existe en SRS-01"))

    git = historial_git(raiz)
    if git:
        sin_id = [(h, s) for h, _, s in git if not RE_ID.search(s)]
        if sin_id:
            ej = "; ".join(f"{h} «{s[:40]}»" for h, s in sin_id[:3])
            hallazgos.append(("MENOR", f"{len(sin_id)} de {len(git)} commits no citan ningún ID (p. ej. {ej})"))

    return {
        "raiz": raiz, "presentes": presentes, "git": git, "archivos_codigo": archivos_codigo,
        "filas": filas, "reqs": reqs, "huerfanos": huerfanos,
        "pa_abiertas": pa_abiertas, "sin_soporte": sin_soporte, "crs": cr_info,
        "hallazgos": hallazgos, "lineas_bitacora": len(bit.splitlines()),
    }


def reporte(r):
    o = [f"# Reporte de trazabilidad — `{r['raiz'].name}`", ""]
    o.append("## 1. Documentos")
    o.append("| Documento | Presente |\n|---|---|")
    o += [f"| {k} | {'sí' if v else '**NO**'} |" for k, v in r["presentes"].items()]
    total = len(r["filas"])
    ca_tot = sum(len(f[4]) for f in r["filas"])
    ca = {"PASS": 0, "FAIL": 0, "PENDIENTE-HUMANO": 0, "SIN-VERIFICAR": 0}
    for f in r["filas"]:
        for e in f[5]:
            ca[e] = ca.get(e, 0) + 1
    o += ["", "## 2. Resumen",
          f"- Requisitos vigentes: **{total}** (obsoletos: {sum(v['obsoleto'] for v in r['reqs'].values())})",
          f"- Con diseño en SDD: **{sum(f[2] for f in r['filas'])}/{total}** · referenciados en código: **{sum(f[3] for f in r['filas'])}/{total}**",
          f"- Criterios de aceptación: **{ca_tot}** → PASS {ca['PASS']} · FAIL {ca['FAIL']} · PENDIENTE-HUMANO {ca['PENDIENTE-HUMANO']} · sin verificar {ca['SIN-VERIFICAR']}",
          f"- PA abiertas: {len(r['pa_abiertas'])} · supuestos [sin soporte]: {len(r['sin_soporte'])}",
          f"- Change Requests: {len(r['crs'])} · referencias de código a FR inexistentes: {len(r['huerfanos'])}",
          f"- Líneas de BITACORA: {r['lineas_bitacora']}"]
    o += ["", "## 3. Matriz de trazabilidad", "| FR | Prioridad | SDD | Código | CA → resultado |", "|---|---|---|---|---|"]
    for fr, prio, s, c, cas, est in r["filas"]:
        ce = " · ".join(f"{a}:{e}" for a, e in zip(cas, est)) or "—"
        o.append(f"| {fr} | {prio} | {'✔' if s else '✘'} | {'✔' if c else '✘'} | {ce} |")
    if r["crs"]:
        o += ["", "## 4. Change Requests", "| CR | Estado | En historial SRS | En SDD | FR citados inexistentes |", "|---|---|---|---|---|"]
        for cid, est, hs, hd, falt in r["crs"]:
            o.append(f"| {cid} | {est} | {'✔' if hs else '✘'} | {'✔' if hd else '✘'} | {', '.join(falt) or '—'} |")
    o += ["", "## 5. Código e historial de Git", f"- Código revisado: {', '.join(r['archivos_codigo']) or '—'}"]
    if r["git"] is None:
        o.append("- La carpeta no es un repositorio Git (o Git no está disponible): no se revisan commits.")
    else:
        autores = {}
        for _, a, _ in r["git"]:
            autores[a] = autores.get(a, 0) + 1
        con_id = sum(1 for _, _, s in r["git"] if RE_ID.search(s))
        o.append(f"- Commits: **{len(r['git'])}** · citan IDs: **{con_id}** · autores: "
                 + (", ".join(f"{a} ({n})" for a, n in autores.items()) or "—"))
    o += ["", "## 6. Hallazgos"]
    orden = {"CRÍTICO": 0, "MAYOR": 1, "MENOR": 2}
    if not r["hallazgos"]:
        o.append("Sin hallazgos.")
    for sev, msg in sorted(r["hallazgos"], key=lambda h: orden[h[0]]):
        o.append(f"- **{sev}** — {msg}")
    return "\n".join(o) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta")
    ap.add_argument("--md", help="guardar el reporte en este archivo")
    a = ap.parse_args()
    r = auditar(Path(a.carpeta))
    texto = reporte(r)
    if a.md:
        io.open(a.md, "w", encoding="utf-8").write(texto)
    sys.stdout.reconfigure(encoding="utf-8")
    print(texto)
    return 1 if any(s == "CRÍTICO" for s, _ in r["hallazgos"]) else 0


if __name__ == "__main__":
    sys.exit(main())
