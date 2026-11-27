"""Traducción del documento activo (ADR-0004, DD-004, DD-006, DD-008).

La unidad de petición y de guardado es la página; la sección es una vista que se arma con sus
páginas. Hasta 3 peticiones a la vez, en orden de lectura. Cada página se guarda en cuanto termina
(NFR-010). Al completarse las páginas de una sección, sus cifras se verifican por código
(FR-04-005).

Quien llama a `Traductor.traducir` ya mostró la estimación y tiene la confirmación (BR-004).
"""

from __future__ import annotations

import queue
import re
import threading
from dataclasses import dataclass
from typing import Callable

from zoteroreader import almacen as alm
from zoteroreader import cifras, textos
from zoteroreader import modelo as mod
from zoteroreader.almacen import Almacen
from zoteroreader.config import CONFIG
from zoteroreader.modelo import Modelo, ParteDocumento, ParteImagen, ParteTexto
from zoteroreader.pdfdoc import ESCANEADA, DocumentoPdf, Division

# Marcas fijas de la traducción guardada (DD-006). `voz_texto` se apoya en ellas.
MARCA_TABLA = "Descripción para voz:"
MARCA_FIGURA = "Descripción de la figura:"
MARCA_ECUACION = "Para voz:"
MARCA_NOTA = "[NOTA AL PIE]"
MARCA_ILEGIBLE = "[ilegible]"

CARACTERES_DE_CONTEXTO = 500        # DD-008
MIN_PALABRAS_PARA_NEGATIVA = 150    # por debajo, una página corta no se juzga por su extensión

# FR-03-002, FR-03-003, FR-04-001 a FR-04-004, DD-006
INSTRUCCION = f"""Traduce al español, completa y en orden, la página adjunta de un documento científico. No resumas ni omitas párrafos: cada párrafo del original tiene su párrafo en la traducción.

Reglas:
1. Idioma. El original puede estar en cualquier idioma. Si el texto ya está en español, consérvalo tal cual, palabra por palabra, y aporta solo las descripciones de las reglas 4 a 6.
2. Cifras. Conserva cada cifra con dígitos, con el mismo valor, el mismo signo y los mismos decimales del original, y con punto decimal. No redondees, no conviertas unidades y no escribas con letras un número que el original da con dígitos.
3. No traduzcas nombres propios, siglas, ni nombres de modelos, métodos, conjuntos de datos o programas. Conserva las citas de autor y año y las citas numéricas entre corchetes como están.
4. Tablas. Escribe la tabla completa en Markdown, con los encabezados traducidos y todos sus valores, cada uno en su fila y su columna. Una celda vacía o con un guion se queda vacía o con el guion. Debajo añade una línea que empiece por "{MARCA_TABLA}" con el título traducido, qué representan filas y columnas y lo destacado (máximos, mínimos y la comparación principal), nombrando al menos el valor más alto con su fila y su columna. No recites todos los valores, y no menciones ninguna cifra que no esté en la tabla.
5. Figuras. Traduce el pie y, a continuación, añade una línea que empiece por "{MARCA_FIGURA}" con el tipo de gráfica, los ejes con sus unidades, qué se compara y la tendencia principal. Si un valor no se distingue en la imagen, di que no es legible y no des ninguna cifra para él.
6. Ecuaciones. Consérvalas con su notación y con su número entre paréntesis si lo tienen, y debajo añade una línea que empiece por "{MARCA_ECUACION}" que la diga con palabras en español.
7. Encabezados. Escribe cada encabezado de sección de primer nivel en su propia línea, empezando por "## " y con el título traducido; los de subsección, con "### ". No inventes encabezados que la página no tiene.
8. Notas al pie. Deja la llamada a la nota donde está y escribe el texto de cada nota al final, en una línea que empiece por "{MARCA_NOTA}".
9. Si una parte de la página no es legible, escribe "{MARCA_ILEGIBLE}" en su lugar. Nunca rellenes con texto supuesto.
10. No traduzcas la lista de referencias bibliográficas ni los apéndices: si empiezan en esta página, detente justo antes de su encabezado y no lo escribas. Omite los encabezados y pies de página repetidos y los números de página.
11. Límites de la página. Traduce exactamente lo que hay en esta página, de principio a fin. Si la página empieza a mitad de una frase, traduce ese resto tal como está, sin reconstruir su comienzo. Si termina a mitad de una frase, tradúcela hasta donde llega y no la completes. El texto de las páginas vecinas se te da solo como contexto para entender esas frases partidas: no lo traduzcas ni lo añadas.

Devuelve solo la traducción, sin comentarios tuyos."""

# FR-04-008, BR-008
INSTRUCCION_ESCANEADA = INSTRUCCION + f"""

Esta página es una imagen escaneada. Léela con cuidado. Si toda la página es ilegible, responde únicamente "{MARCA_ILEGIBLE}"."""

# FR-04-007
INSTRUCCION_RELECTURA = """

Se adjunta además la imagen de esta misma página en alta resolución. Úsala para leer con especial cuidado las tablas y las figuras: comprueba cada valor de cada tabla contra la imagen y describe cada figura a partir de lo que se ve en ella."""

ILEGIBLE = "ilegible"               # motivo guardado en una página escaneada que no se pudo leer


# FR-04-008/CA3
def es_ilegible(texto: str) -> bool:
    """La respuesta dice que la página entera no se puede leer: la marca y casi nada más."""
    return MARCA_ILEGIBLE in texto and len(texto.replace(MARCA_ILEGIBLE, " ").split()) < 8


RE_ENCABEZADO = re.compile(r"^##\s+(.*\S)\s*$", re.M)


@dataclass(frozen=True)
class ResultadoTraduccion:
    paginas_pedidas: int
    paginas_hechas: int
    cancelada: bool
    tokens_entrada: int
    tokens_salida: int
    usd: float | None
    secciones: int
    secciones_terminadas: int       # listas o marcadas

    @property
    def completa(self) -> bool:
        return self.secciones > 0 and self.secciones_terminadas == self.secciones


@dataclass(frozen=True)
class VistaSeccion:
    """Lo que el investigador ve y oye de una sección."""
    orden: int
    titulo: str                     # traducido si la traducción trae su encabezado
    estado: str
    texto: str
    cifras_faltantes: tuple[str, ...]
    aviso: str                      # M-09, M-07 o M-08; vacío si no hay
    marca: str                      # F-03
    con_ocr: bool                   # FR-04-008/CA5
    paginas: tuple[int, ...]
    avisos_de_pagina: tuple[str, ...] = ()      # M-13 por cada página escaneada que no se pudo leer
    cifras_sin_respaldo: tuple[str, ...] = ()   # FR-04-001/CA4


# FR-03-004/CA1 (F-02)
def texto_de_progreso(terminadas: int, total: int) -> str:
    return textos.f02(min(terminadas + 1, total), total)


def _partir_por_encabezados(texto: str) -> tuple[str, list[str]]:
    """Devuelve (lo que va antes del primer encabezado `## `, [un trozo por cada encabezado])."""
    cortes = [m.start() for m in RE_ENCABEZADO.finditer(texto)]
    if not cortes:
        return texto, []
    trozos = [texto[a:b] for a, b in zip(cortes, cortes[1:] + [len(texto)])]
    return texto[:cortes[0]], trozos


CIERRES_DE_FRASE = ".!?:;)]»”\"*|"
RE_INICIO_NO_CORRIDO = re.compile(r"^(#|\||[-*+] |\d+[.)] |\$\$|Fig\.|Figura |Tabla |Table |Descripción |Para voz:|\[NOTA AL PIE\])")


# DD-008 (CR-004): una frase partida entre dos páginas se cose al armar la sección.
def unir_paginas(trozos: list[str]) -> str:
    """Une los textos de páginas consecutivas.

    Si uno termina a mitad de frase y el siguiente empieza con texto corrido, se unen con un
    espacio en lugar de un salto de párrafo; las notas al pie del primero pasan detrás del párrafo
    cosido. No se pierde ni se repite nada.
    """
    unido = ""
    for trozo in trozos:
        trozo = trozo.strip()
        if not unido:
            unido = trozo
            continue
        lineas = unido.split("\n")
        notas: list[str] = []
        while lineas and (not lineas[-1].strip() or lineas[-1].lstrip().startswith(MARCA_NOTA)):
            ultima = lineas.pop()
            if ultima.strip():
                notas.insert(0, ultima)
        cuerpo = "\n".join(lineas).rstrip()
        ultima_linea = cuerpo.split("\n")[-1].lstrip() if cuerpo else ""
        parrafos = [p for p in trozo.split("\n\n") if p.strip()]
        continuacion = None
        if cuerpo and cuerpo[-1] not in CIERRES_DE_FRASE and not ultima_linea.startswith(("#", "|")):
            # La continuación es el primer párrafo de texto corrido. Puede venir detrás de figuras o
            # tablas que la página siguiente coloca arriba (medido en T-10); entonces debe empezar en minúscula.
            for i, parrafo in enumerate(parrafos):
                if RE_INICIO_NO_CORRIDO.match(parrafo.lstrip()):
                    if parrafo.lstrip().startswith("#"):
                        break
                    continue
                if i == 0 or parrafo.lstrip()[:1].islower():
                    continuacion = i
                break
        if continuacion is not None:
            resto = parrafos[:continuacion] + parrafos[continuacion + 1:]
            unido = "\n\n".join([cuerpo + " " + parrafos[continuacion].strip()] + (["\n".join(notas)] if notas else []) + resto)
        else:
            unido = unido + "\n\n" + trozo
    return unido


# DD-004: la sección como vista sobre sus páginas.
def armar_textos(secciones: list[dict], paginas: dict[int, str]) -> dict[int, str]:
    """Reparte el texto traducido de cada página entre las secciones, sin perder ni repetir nada.

    Si una página trae tantos encabezados `## ` como secciones empiezan en ella, se corta por ellos.
    Si no coincide, la página entera va a la primera sección que la contiene.
    """
    textos_por_seccion: dict[int, list[str]] = {s["orden"]: [] for s in secciones}
    if not secciones:
        return {}
    primera = secciones[0]["orden"]
    for numero in sorted(paginas):
        texto = paginas[numero]
        contienen = [s for s in secciones if s["pagina_ini"] <= numero <= s["pagina_fin"]]
        if not contienen:
            continue
        empiezan = [s for s in contienen if s["pagina_ini"] == numero and s["orden"] != primera]
        continua = next((s for s in contienen if s not in empiezan), None)
        antes, trozos = _partir_por_encabezados(texto)
        if continua is not None and continua["orden"] == primera and numero == continua["pagina_ini"] \
                and len(trozos) == len(empiezan) + 1:
            antes, trozos = antes + trozos[0], trozos[1:]       # el encabezado de la primera sección
        if continua is None and trozos and len(trozos) == len(empiezan):
            trozos[0] = antes + trozos[0]                       # nada continúa: el preámbulo va con la primera
            antes = ""
        if len(trozos) == len(empiezan) and (continua is not None or not antes.strip()):
            if continua is not None and antes.strip():
                textos_por_seccion[continua["orden"]].append(antes)
            for seccion, trozo in zip(empiezan, trozos):
                textos_por_seccion[seccion["orden"]].append(trozo)
        else:
            textos_por_seccion[contienen[0]["orden"]].append(texto)
    return {orden: unir_paginas([t for t in trozos if t.strip()]) for orden, trozos in textos_por_seccion.items()}


# FR-03-002/CA1 y CA2, FR-04-006/CA1, FR-04-008/CA5, FR-06-003/CA1, BR-005
def vista_de_secciones(almacen: Almacen, huella: str) -> list[VistaSeccion]:
    """Las secciones de un documento tal como están guardadas. No llama al modelo."""
    secciones = almacen.secciones(huella)
    paginas = {p["numero"]: p for p in almacen.paginas(huella)}
    hechas = {n: p["texto_es"] for n, p in paginas.items() if p["estado"] == alm.HECHA}
    armados = armar_textos(secciones, hechas)
    vistas = []
    for s in secciones:
        numeros = tuple(range(s["pagina_ini"], s["pagina_fin"] + 1))
        texto = armados.get(s["orden"], "")
        m = RE_ENCABEZADO.search(texto)
        titulo = m.group(1).strip() if m and not texto[:m.start()].strip() else s["titulo"]
        aviso = ""
        if s["estado"] == alm.MARCADA:
            aviso = textos.m09(s["cifras_faltantes"])
        elif s["estado"] == alm.RECHAZADA:
            aviso = textos.TEXTOS["M-07"]
        elif s["estado"] == alm.FALLIDA:
            aviso = textos.TEXTOS["M-08"]
        modelos = list(dict.fromkeys(paginas[n]["modelo"] for n in numeros if n in hechas and paginas[n]["modelo"]))
        vistas.append(VistaSeccion(s["orden"], titulo, s["estado"], texto, tuple(s["cifras_faltantes"]), aviso,
                                   textos.f03(", ".join(modelos)) if modelos else "",
                                   any(paginas[n]["tipo"] == ESCANEADA for n in numeros if n in paginas), numeros,
                                   tuple(textos.m13(n) for n in numeros if n in paginas and paginas[n]["error"] == ILEGIBLE),
                                   tuple(cifras.cifras_sin_respaldo(texto, MARCA_TABLA))))
    return vistas


# FR-03-002, FR-03-004, FR-03-005, FR-06-002/CA4, FR-06-003, DD-004, DD-008
class Traductor:
    """Traduce las páginas pendientes de un documento y mantiene el estado de sus secciones."""

    def __init__(self, modelo: Modelo, documento: DocumentoPdf, almacen: Almacen, *,
                 al_avanzar: Callable[[str], None] | None = None,
                 leer_ocr: Callable[[int], str] | None = None):
        self.modelo, self.doc, self.almacen = modelo, documento, almacen
        self.huella = documento.huella
        self._al_avanzar = al_avanzar or (lambda _texto: None)
        self._leer_ocr = leer_ocr           # T-11: OCR local de una página escaneada
        self._cancelar = threading.Event()
        self._candado = threading.Lock()
        self.division: Division = documento.dividir()
        self._lector = cifras.LectorCifras(documento)
        almacen.definir_secciones(self.huella, [(s.titulo, s.pagina_ini, s.pagina_fin) for s in self.division.secciones])

    # FR-03-005/CA1
    def paginas_pendientes(self) -> list[int]:
        return self.almacen.paginas_pendientes(self.huella, list(self.division.paginas_cuerpo))

    # FR-06-001, FR-03-005/CA1: la estimación cubre solo lo pendiente.
    def estimar(self, paginas: list[int] | None = None) -> mod.Estimacion:
        return mod.estimar_traduccion(self.modelo.modelo, len(self.paginas_pendientes() if paginas is None else paginas))

    # FR-03-002/CA2, FR-06-003/CA2: las páginas de una sección que hay que volver a pedir.
    def paginas_de_seccion_pendientes(self, orden: int) -> list[int]:
        s = self.division.secciones[orden - 1]
        return self.almacen.paginas_pendientes(self.huella, list(range(s.pagina_ini, s.pagina_fin + 1)))

    # FR-03-004/CA2
    def cancelar(self) -> None:
        """No se inicia ninguna petición nueva; las que están en curso terminan y se guardan."""
        self._cancelar.set()

    def traducir(self, paginas: list[int] | None = None) -> ResultadoTraduccion:
        """Traduce las páginas dadas (de fábrica, todas las pendientes), 3 a la vez y en orden."""
        self._cancelar.clear()
        pedidas = sorted(self.paginas_pendientes() if paginas is None else paginas)
        operacion = self.almacen.registrar_operacion(self.huella, "traducir", self.modelo.modelo, self.estimar(pedidas).usd)
        cola: queue.Queue[int] = queue.Queue()
        for n in pedidas:
            cola.put(n)
        resultados: list[mod.Resultado] = []
        self._avisar()

        def trabajar() -> None:
            while not self._cancelar.is_set():
                try:
                    numero = cola.get_nowait()
                except queue.Empty:
                    return
                r = self._traducir_pagina(numero)
                with self._candado:
                    resultados.append(r)
                    self._actualizar_secciones()
                self._avisar()

        hilos = [threading.Thread(target=trabajar, daemon=True)
                 for _ in range(min(CONFIG["peticiones_simultaneas"], len(pedidas)))]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        with self._candado:
            self._actualizar_secciones()

        usd = None if any(r.usd is None for r in resultados) else sum(r.usd for r in resultados)
        self.almacen.cerrar_operacion(operacion, usd)
        secciones = self.almacen.secciones(self.huella)
        return ResultadoTraduccion(
            len(pedidas), sum(r.ok for r in resultados), self._cancelar.is_set(),
            sum(r.tokens_entrada for r in resultados), sum(r.tokens_salida for r in resultados), usd,
            len(secciones), sum(s["estado"] in (alm.LISTA, alm.MARCADA) for s in secciones))

    def _avisar(self) -> None:
        secciones = self.almacen.secciones(self.huella)
        terminadas = sum(s["estado"] in (alm.LISTA, alm.MARCADA) for s in secciones)
        self._al_avanzar(texto_de_progreso(terminadas, len(secciones)))

    # ------------------------------------------------------------------ una página
    def _texto_del_cuerpo(self, numero: int) -> str:
        """El texto de la página que se espera ver traducido: sin lo que sigue al corte (BR-007)."""
        hasta = self.division.corte[1] if self.division.corte and self.division.corte[0] == numero else None
        return "\n".join(self._lector.lineas_verificables(numero, None, hasta))

    def _contexto(self, numero: int) -> str:
        partes = []
        if numero > 1 and self.doc.paginas[numero - 2].tipo != ESCANEADA:
            final = " ".join(self.doc.texto(numero - 1).split())[-CARACTERES_DE_CONTEXTO:]
            if final:
                partes.append(f"Final de la página anterior (contexto, no lo traduzcas):\n{final}")
        if numero < self.doc.num_paginas and self.doc.paginas[numero].tipo != ESCANEADA:
            inicio = " ".join(self.doc.texto(numero + 1).split())[:CARACTERES_DE_CONTEXTO]
            if inicio:
                partes.append(f"Inicio de la página siguiente (contexto, no lo traduzcas):\n{inicio}")
        return "\n\n".join(partes)

    def _traducir_pagina(self, numero: int) -> mod.Resultado:
        info = self.doc.paginas[numero - 1]
        escaneada = info.tipo == ESCANEADA
        self.almacen.guardar_pagina(self.huella, numero, tipo=info.tipo, estado=alm.EN_CURSO)
        if escaneada:
            partes: list[mod.Parte] = [ParteImagen(self.doc.pagina_como_imagen(numero))]
            palabras = None
            if self._leer_ocr is not None:
                self.almacen.guardar_ocr(self.huella, numero, self._leer_ocr(numero))
        else:
            partes = [ParteDocumento(self.doc.pagina_como_pdf(numero))]
            palabras = len(self._texto_del_cuerpo(numero).split())
            palabras = palabras if palabras >= MIN_PALABRAS_PARA_NEGATIVA else None
        contexto = self._contexto(numero)
        if contexto:
            partes.append(ParteTexto(contexto))
        r = self.modelo.pedir(INSTRUCCION_ESCANEADA if escaneada else INSTRUCCION, partes, palabras_original=palabras)
        estado = {mod.OK: alm.HECHA, mod.RECHAZADA: alm.RECHAZADA}.get(r.estado, alm.FALLIDA)
        texto = r.texto if r.estado in (mod.OK, mod.CORTADA) else ""            # FR-06-002/CA6: lo cortado se conserva
        motivo = r.motivo
        if escaneada and r.ok and es_ilegible(texto):
            # FR-04-008/CA3, BR-003, BR-008: se dice que no se pudo leer; no se le atribuye texto ni cifras.
            texto, motivo = textos.m13(numero), ILEGIBLE
        self.almacen.guardar_pagina(
            self.huella, numero, tipo=info.tipo, estado=estado, texto_es=texto,
            modelo=r.modelo, tokens_entrada=r.tokens_entrada, tokens_salida=r.tokens_salida, usd=r.usd,
            continuaciones=r.continuaciones, error=motivo)
        return r

    # FR-04-007 (T-25)
    def releer_pagina(self, numero: int) -> bool:
        """Vuelve a traducir una página añadiendo su imagen en alta resolución, para leer mejor sus
        tablas y figuras. Solo si la respuesta es válida sustituye a la traducción anterior; después
        se vuelven a verificar las cifras de las secciones. Devuelve si se sustituyó."""
        info = self.doc.paginas[numero - 1]
        partes: list[mod.Parte] = [ParteImagen(self.doc.pagina_como_imagen(numero, CONFIG["ocr_ppp"]))]
        if info.tipo != ESCANEADA:
            partes.insert(0, ParteDocumento(self.doc.pagina_como_pdf(numero)))
        contexto = self._contexto(numero)
        if contexto:
            partes.append(ParteTexto(contexto))
        palabras = len(self._texto_del_cuerpo(numero).split()) if info.tipo != ESCANEADA else 0
        r = self.modelo.pedir(INSTRUCCION + INSTRUCCION_RELECTURA, partes,
                              palabras_original=palabras if palabras >= MIN_PALABRAS_PARA_NEGATIVA else None)
        if not r.ok:
            return False                                # la descripción anterior se conserva
        self.almacen.guardar_pagina(self.huella, numero, tipo=info.tipo, estado=alm.HECHA, texto_es=r.texto, modelo=r.modelo,
                                    tokens_entrada=r.tokens_entrada, tokens_salida=r.tokens_salida, usd=r.usd,
                                    continuaciones=r.continuaciones)
        with self._candado:
            self._actualizar_secciones()
        return True

    # ------------------------------------------------------------------ secciones
    def _original_de(self, indice: int) -> list[cifras.Counter]:
        """Las lecturas del original de una sección: el texto del PDF y, en páginas escaneadas, OCR y capa antigua."""
        secciones = self.division.secciones
        s = secciones[indice]
        con_titulos = self.division.metodo != "grupos"
        desde = s.titulo if con_titulos and indice > 0 else None
        hasta = None
        if con_titulos and indice + 1 < len(secciones) and secciones[indice + 1].pagina_ini == s.pagina_fin:
            hasta = secciones[indice + 1].titulo
        elif indice + 1 == len(secciones) and self.division.corte and self.division.corte[0] == s.pagina_fin:
            hasta = self.division.corte[1]
        lecturas = [self._lector.de_tramo(s.pagina_ini, s.pagina_fin, desde_titulo=desde, hasta_titulo=hasta)]
        guardadas = {p["numero"]: p for p in self.almacen.paginas(self.huella)}
        for n in range(s.pagina_ini, s.pagina_fin + 1):
            if self.doc.paginas[n - 1].tipo == ESCANEADA:
                lecturas.append(cifras.extraer(guardadas.get(n, {}).get("texto_ocr", "")))     # FR-04-005/CA5
                lecturas.append(cifras.extraer(self.doc.texto(n)))                              # FR-04-008/CA7
        return lecturas

    # FR-04-005, FR-04-006/CA1, FR-03-002/CA2, FR-06-003/CA1
    def _actualizar_secciones(self) -> None:
        paginas = {p["numero"]: p for p in self.almacen.paginas(self.huella)}
        guardadas = {s["orden"]: s for s in self.almacen.secciones(self.huella)}
        for indice, s in enumerate(self.division.secciones):
            orden = indice + 1
            estados = [paginas.get(n, {}).get("estado", alm.PENDIENTE) for n in range(s.pagina_ini, s.pagina_fin + 1)]
            if all(e == alm.HECHA for e in estados):
                traduccion = "\n".join(paginas[n]["texto_es"] for n in range(s.pagina_ini, s.pagina_fin + 1))
                faltan: list[str] = []
                for lectura in self._original_de(indice):
                    faltan += [c for c in cifras.faltantes(lectura, traduccion) if c not in faltan]
                nuevo, lista = (alm.MARCADA if faltan else alm.LISTA), faltan
            elif alm.RECHAZADA in estados:
                nuevo, lista = alm.RECHAZADA, []
            elif alm.FALLIDA in estados:
                nuevo, lista = alm.FALLIDA, []
            else:
                nuevo, lista = alm.PENDIENTE, []
            actual = guardadas.get(orden)
            if actual is None or actual["estado"] != nuevo or actual["cifras_faltantes"] != lista:
                self.almacen.actualizar_seccion(self.huella, orden, nuevo, lista)
