"""CONFIG: los valores de fábrica de ZoteroReader (SDD-01 §4).

Las preferencias en JSON y los secretos cifrados con DPAPI llegan en T-02 (DD-001).
"""

# SDD-01 §4. Cambiar un valor de esta tabla es cambiar el diseño: entra por CR.
CONFIG = {
    # Modelo (FR-07-002, SUP-004)
    "modelo_fabrica": "claude-haiku-5-5",
    "esfuerzo": "high",
    "precios_usd_por_mtok": {            # (entrada, salida); sin precio → "coste no disponible"
        "claude-haiku-5-5": (0.10, 0.50),
        "claude-sonnet-5-5": (2.00, 10.00),
        "claude-opus-5-5": (4.00, 20.00),
    },
    "max_tokens_entrada": 100_000,       # FR-06-002, NFR-007
    "max_tokens_salida": 32_000,
    "max_continuaciones": 2,             # FR-06-002/CA6
    "peticiones_simultaneas": 3,         # ADR-0004 (cliente)
    "umbral_negativa": 0.5,              # FR-06-003/CA3: palabras respuesta / palabras original
    # Estimación local, calibrada con el piloto (piloto/RESULTADOS.md)
    "est_tokens_entrada_por_pagina": 3_900,
    "est_tokens_salida_por_pagina": {"claude-haiku-5-5": 6_000, "*": 3_500},
    "est_tokens_salida_resumen": {"claude-haiku-5-5": 7_500, "*": 3_000},
    # PDF y OCR
    "min_chars_pagina_con_texto": 100,   # por página; SUP-008 era por documento
    "ocr_ppp": 300, "imagen_ppp": 200,
    "paginas_por_grupo_sin_encabezados": 3,  # FR-03-001/CA2
    # Resumen (BR-006)
    "resumen_palabras": (300, 400), "resumen_tolerancia": 450,
    # Zotero
    "zotero_puerto": 23119, "zotero_espera_s": 60,
    "zotero_exe": r"C:\Program Files\Zotero\zotero.exe",
    # Voz
    "voz_fabrica": "es-MX-JorgeNeural", "motor_fabrica": "edge",
}
