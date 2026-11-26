"""Los textos de pantalla de ZoteroReader, en un solo lugar (SRS-01 §3.0).

`TEXTOS` guarda cada texto tal como está en la tabla del SRS, con sus huecos (`N`, `X`, `K`,
`(lista)`). Los textos con huecos se arman con las funciones de abajo; el resto se usa directo.
Una prueba compara este diccionario con la tabla: cambiar un texto aquí sin CR la hace fallar.
"""

# SRS-01 §3.0
TEXTOS = {
    "M-01": "No se pudo abrir Zotero. Ábrelo y pulsa Reintentar.",
    "M-02": "La API local de Zotero está desactivada. Actívala en los ajustes avanzados de Zotero y pulsa Reintentar.",
    "M-03": "Este documento no tiene un PDF adjunto.",
    "M-04": "Este PDF es escaneado: se leerá con OCR. Las cifras de las páginas escaneadas se verifican con menos garantía.",
    "M-05": "No se encontró el archivo PDF de este documento.",
    "M-06": "Falta la clave de la API de Claude. Captúrala en Configuración.",
    "M-07": "El modelo declinó procesar esta parte. Puedes reintentar con otro modelo.",
    "M-08": "No se pudo contactar al modelo. Lo ya procesado se conserva.",
    "M-09": "Revisa las cifras de esta sección: faltan N del original (lista).",
    "M-10": "No se pudo generar la voz.",
    "M-11": "Esta colección no tiene documentos.",
    "M-12": "Sin conexión para la voz neuronal: se usa la voz local.",
    "M-13": "No se pudo leer la página N: la imagen no es legible.",
    "M-14": "Este documento está marcado como confidencial. Su contenido se enviará al servicio del modelo. ¿Continuar?",
    "M-15": "No se pudo guardar la nota en Zotero. El resumen sigue guardado en ZoteroReader.",
    "F-01": "Modelo: X · Entrada: ~N tokens · Salida: ~N tokens · Coste estimado: ~$N.NN USD",
    "F-02": "Sección K de N",
    "F-03": "Generado por IA (X). No lo cites: verifica contra el original.",
}

COSTE_NO_DISPONIBLE = "coste no disponible"  # FR-06-001/CA3


# Arma un texto sustituyendo cada hueco una sola vez, en orden; falla si la plantilla cambió.
def _armar(clave: str, *pares: tuple[str, str]) -> str:
    texto = TEXTOS[clave]
    resto, salida = texto, ""
    for hueco, valor in pares:
        antes, encontrado, resto = resto.partition(hueco)
        if not encontrado:
            raise ValueError(f"{clave}: no se encontró el hueco {hueco!r}")
        salida += antes + valor
    return salida + resto


# FR-04-005, FR-04-006/CA1 (M-09)
def m09(cifras_faltantes: list[str]) -> str:
    """Aviso de sección marcada, con el número y la lista de cifras que faltan."""
    return _armar("M-09", ("faltan N", f"faltan {len(cifras_faltantes)}"),
                  ("(lista)", "(" + ", ".join(cifras_faltantes) + ")"))


# FR-04-008/CA3 (M-13)
def m13(pagina: int) -> str:
    """Aviso de página escaneada que no se pudo leer."""
    return _armar("M-13", ("página N", f"página {pagina}"))


# FR-06-001 (F-01)
def f01(modelo: str, tokens_entrada: int, tokens_salida: int, usd: float | None) -> str:
    """Estimación antes de gastar. Sin precio conocido (`usd=None`) dice `coste no disponible`."""
    pares = [("Modelo: X", f"Modelo: {modelo}"),
             ("Entrada: ~N", f"Entrada: ~{tokens_entrada}"),
             ("Salida: ~N", f"Salida: ~{tokens_salida}")]
    if usd is None:
        pares.append(("Coste estimado: ~$N.NN USD", COSTE_NO_DISPONIBLE))
    else:
        pares.append(("$N.NN", f"${usd:.2f}"))
    return _armar("F-01", *pares)


# FR-03-004 (F-02)
def f02(seccion: int, total: int) -> str:
    """Progreso de la traducción."""
    return _armar("F-02", ("Sección K", f"Sección {seccion}"), ("de N", f"de {total}"))


# BR-005 (F-03)
def f03(modelo: str) -> str:
    """Marca de origen de todo texto producido por el modelo."""
    return _armar("F-03", ("(X)", f"({modelo})"))
