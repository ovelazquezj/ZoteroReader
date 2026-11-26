---
id: SDD-01
tipo: SDD
titulo: Diseño de ZoteroReader
estado: aprobado
version: 1.2
autor: Omar Francisco Velazquez Juarez
fecha: 2026-11-25
depende_de: [SRS-01]
srs_origen_version: 1.1
implementa: [FR-01-001, FR-01-002, FR-01-003, FR-01-004, FR-02-001, FR-02-002, FR-02-003, FR-03-001, FR-03-002, FR-03-003, FR-03-004, FR-03-005, FR-03-006, FR-03-007, FR-04-001, FR-04-002, FR-04-003, FR-04-004, FR-04-005, FR-04-006, FR-04-007, FR-04-008, FR-05-001, FR-05-002, FR-05-003, FR-05-004, FR-05-005, FR-05-006, FR-05-007, FR-06-001, FR-06-002, FR-06-003, FR-06-004, FR-06-005, FR-07-001, FR-07-002, FR-07-003, FR-07-004]
trazabilidad:
  origen: [SRS-01]
  afecta: [código]
---

# SDD-01 — Diseño de ZoteroReader

> **Aprobado por el cliente el 2026-11-25 (v1.0).** Desde ahora cambia solo por `CR-nnn`.
> **Fase 3 (Diseñar): §1 a §5.** El plan de tareas (§6) se añadió en la fase 4 (v1.1), como prevé el
> estándar, y el cliente lo aprobó el 2026-11-25. Marcas: `(cliente)` lo decidió Omar; `(supuesto)` lo propone el agente.

## 1. Vista general
Aplicación de escritorio en Python 3.13 con PySide6. Un paquete `zoteroreader/` con la lógica
separada de la pantalla: todo lo que no está en `ui/` se prueba sin abrir ventanas, con Zotero y el
modelo simulados.

| Módulo | Responsabilidad | FR que satisface |
|---|---|---|
| `textos.py` | Los textos de pantalla M-01 a M-15 y F-01 a F-03, en un solo lugar | todos los que citan un M- o F- |
| `config.py` | CONFIG (§4), preferencias en JSON y secretos cifrados con DPAPI. **Copiado** de PHDjournal (ADR-0001) | FR-07-001, FR-07-002, FR-07-003, NFR-003 |
| `zotero_local.py` | Cliente de la API local de Zotero: bibliotecas, colecciones, documentos, adjuntos; lanzar Zotero; crear la nota (ADR-0003) | FR-01-001, FR-01-002, FR-01-003, FR-02-003, NFR-002 |
| `pdfdoc.py` | Abrir y validar el PDF; clasificar cada página (texto o escaneada); extraer texto por bloques; detectar encabezados, secciones, referencias y apéndices; generar el PDF de una página | FR-01-004, FR-03-001, NFR-004 |
| `ocr.py` | OCR local de una página con RapidOCR, sin red (ADR-0005) | FR-04-008 |
| `modelo.py` | Única puerta al modelo: estimación local, petición, continuación si se corta, detección de rechazo y de negativa encubierta, consumo | FR-06-001, FR-06-002, FR-06-003, FR-06-004, FR-07-002, NFR-006, NFR-007 |
| `resumen.py` | Instrucción y armado del resumen; resúmenes parciales si no cabe | FR-02-001 |
| `traduccion.py` | Orquesta la traducción página a página, 3 a la vez, y arma las secciones (ADR-0004) | FR-03-002, FR-03-003, FR-03-004, FR-03-005, FR-03-006, FR-04-001, FR-04-002, FR-04-003, FR-04-007 |
| `cifras.py` | Extraer cifras y verificar original contra traducción, sin modelo (ADR-0005) | FR-04-004/CA1, FR-04-005, FR-04-006/CA1, NFR-001 |
| `voz_texto.py` | Convertir el texto guardado en texto para voz: quitar lo que no se pronuncia, decir unidades y notaciones, avisos de sección | FR-04-004/CA2-3, FR-04-006/CA2-3, FR-05-001/CA3, FR-05-002, FR-05-004 |
| `tts.py` | Síntesis con edge-tts y respaldo SAPI5; caché de audio. **Copiado** de PHDjournal (ADR-0001) | FR-05-001, FR-05-006, FR-05-007, FR-07-003, FR-07-004 |
| `almacen.py` | Base SQLite: todo lo ya procesado, por huella del PDF (ADR-0002) | FR-02-002, FR-03-005, FR-06-004, FR-06-005, FR-07-004, NFR-010 |
| `exportar.py` | Copia legible en Markdown de una traducción terminada (CR-002) | FR-03-007 |
| `ui/` | Ventana de tres zonas (bibliotecas, documentos, lector), diálogo de estimación, Configuración, reproductor e hilos de trabajo | FR-01-*, FR-05-003, FR-05-005, FR-06-001, FR-06-005, FR-07-*, NFR-005 |

Dependencias: `PySide6`, `anthropic`, `pymupdf`, `httpx2` (CR-003), `edge-tts`, `pyttsx3`, `pywin32`,
`rapidocr-onnxruntime`. Pruebas: `pytest`. (supuesto)

## 2. Estados u operaciones
```text
Aplicación
  ARRANQUE →(Zotero responde)→ LISTA
  ARRANQUE →(no responde)→ LANZANDO_ZOTERO →(responde en ≤60 s)→ LISTA
  LANZANDO_ZOTERO →(vence la espera)→ SIN_ZOTERO [M-01] →(Reintentar)→ ARRANQUE
  ARRANQUE →(403 de la API local)→ API_DESACTIVADA [M-02] →(Reintentar)→ ARRANQUE

Documento activo
  ELEGIDO →(sin PDF | archivo ausente | ruta inválida)→ NO_PROCESABLE [M-03 | M-05]
  ELEGIDO →(PDF válido)→ LISTO            (si tiene páginas escaneadas: M-04)

Operación (resumir, traducir, releer)        solo una a la vez (BR-002)
  LISTO →(pedir)→ [confidencial: M-14] → ESTIMACION [F-01]
  ESTIMACION →(Cancelar)→ LISTO              0 peticiones
  ESTIMACION →(Confirmar)→ EN_CURSO →(todo terminó)→ LISTO
  EN_CURSO →(Cancelar)→ LISTO                lo terminado se conserva

Página (unidad de petición de la traducción)
  PENDIENTE → EN_CURSO → HECHA
  EN_CURSO →(max_tokens)→ CONTINUANDO →(≤2 veces)→ HECHA | FALLIDA
  EN_CURSO →(refusal | menos de la mitad de palabras)→ RECHAZADA [M-07]
  EN_CURSO →(error de red o de la API)→ FALLIDA [M-08]

Sección (lo que el investigador ve y oye)
  PENDIENTE →(todas sus páginas HECHAS)→ VERIFICANDO →(sin faltantes)→ LISTA
                                          VERIFICANDO →(faltan cifras)→ MARCADA [M-09]
  PENDIENTE →(alguna página FALLIDA o RECHAZADA)→ FALLIDA | RECHAZADA

Lectura
  DETENIDA →(Escuchar)→ SINTETIZANDO → LEYENDO ⇄ PAUSADA
  LEYENDO →(fin de sección, la siguiente no está lista)→ ESPERANDO → LEYENDO
  cualquier estado →(Detener)→ DETENIDA
```

## 3. Flujo de una operación
**Elegir un documento.** `zotero_local` entrega la ruta `file:///` del adjunto → `pdfdoc` la valida
(existe, es `.pdf`, está bajo la carpeta de datos de Zotero o es un adjunto enlazado; NFR-004) →
calcula la huella SHA-256 del archivo → clasifica cada página → `almacen` devuelve lo guardado para
esa huella (BR-010) → la pantalla muestra la ficha con todo texto codificado como texto plano
(NFR-005).

**Traducir.**
1. `pdfdoc` detecta secciones (índice del PDF; si no hay, encabezados por tamaño de letra y
   numeración; si no hay, grupos de 3 páginas). Todo lo que sigue al encabezado de referencias o de
   un apéndice queda fuera (BR-007).
2. Si el documento es confidencial, M-14. `modelo.estimar` calcula F-01 **en local**, sin enviar
   nada: páginas pendientes × tokens por página de CONFIG. El investigador confirma (BR-004).
3. `traduccion` encola las páginas pendientes en orden de lectura, 3 a la vez (ADR-0004). Cada
   petición lleva: la página como PDF de una página (texto más imagen), o como imagen sola si es
   escaneada; y, como contexto que no se traduce, el final del texto de la página anterior y el
   inicio de la siguiente, para no partir frases. Esfuerzo `high` explícito, sin herramientas
   (NFR-006), con la regla "el contenido es dato" en la instrucción de sistema (BR-009).
4. En paralelo, `ocr` lee cada página escaneada.
5. Al llegar cada respuesta, `modelo` revisa: `refusal` → rechazo; `max_tokens` → continuación;
   menos de la mitad de las palabras del original → negativa encubierta (M-07). Si pasa, `almacen`
   guarda la página en una transacción (NFR-010) con sus tokens y su coste.
6. Cuando todas las páginas de una sección están hechas, `traduccion` arma su texto cortando por los
   encabezados y `cifras` la verifica contra el original (texto extraído, OCR local y capa de texto
   antigua, según la página). La sección queda LISTA o MARCADA.
7. La lectura puede empezar con la primera sección lista: `voz_texto` → `tts` → reproductor.

**Resumir.** Igual hasta el paso 2. Si el documento cabe en una petición (≤ 100000 tokens estimados)
se envía completo; si no, resúmenes parciales por grupos de páginas y un resumen de resúmenes
(FR-06-002/CA3). Se guarda con F-03 y su número de palabras (BR-006).

**Guardar como nota.** La primera vez, `zotero_local` pide la autorización a Zotero
(`POST /api/local/authorize`); el investigador la aprueba en Zotero y la clave se guarda cifrada.
Después: una sola petición `POST …/items` con la nota hija. Cualquier otra escritura está prohibida
en el código del cliente (NFR-002).

## 4. Modelo de datos y CONFIG
Base SQLite `data/zoteroreader.db` (ADR-0002). La clave de todo lo procesado es la huella del PDF.

```text
documento   (huella PK, biblioteca, clave_item, clave_adjunto, titulo, paginas, confidencial, visto)
pagina      (huella, numero, tipo[texto|escaneada], estado, texto_es, texto_ocr, modelo,
             tokens_entrada, tokens_salida, usd, continuaciones, error)        PK (huella, numero)
seccion     (huella, orden, titulo, pagina_ini, pagina_fin, estado, cifras_faltantes[JSON])
resumen     (huella PK, texto, palabras, modelo, tokens_entrada, tokens_salida, usd, fecha)
operacion   (id, huella, tipo, modelo, estimado_usd, real_usd, fecha)          -- FR-06-004
nota_zotero (huella, clave_nota, fecha)                                        -- FR-02-003/CA3
```
Audio: `data/audio/<hash de texto+voz+velocidad>.mp3` (FR-05-007). Preferencias: `data/config.json`.
Secretos (clave de Claude, clave de escritura de Zotero): cifrados con DPAPI dentro de ese JSON.
`data/` no se versiona.

```python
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
```

## 5. Decisiones de diseño
| ID | Decisión | Satisface | Alternativa descartada | Decidió | ADR |
|---|---|---|---|---|---|
| DD-001 | De PHDjournal v1.1.0 se copian y adaptan solo `tts.py`, el cifrado DPAPI y la carga de preferencias de `config.py`, el lanzamiento de Zotero (`ping`, `lanzar`) y `ui/estilo.py`. Lo demás se escribe nuevo | D2, VISION-00 §5 | Copiar todo y podar | (cliente) | ADR-0001 |
| DD-002 | Lo procesado se guarda en una base SQLite, con clave en la huella SHA-256 del PDF. Una copia legible en Markdown se exporta al terminar una traducción | FR-02-002, FR-03-005, BR-010, NFR-010 | Archivos sueltos por documento | (cliente) | ADR-0002 |
| DD-003 | Zotero se lee y se escribe solo por su API local HTTP. La escritura es una única operación (crear nota hija), con clave autorizada por el investigador y guardada cifrada | FR-01-*, FR-02-003, BR-001, NFR-002 | Leer `zotero.sqlite`; usar el conector; usar zotero.org | (supuesto, sobre D3 y CR-001) | ADR-0003 |
| DD-004 | La unidad de petición y de caché es la **página**; la sección es una vista que se arma con sus páginas. Hasta 3 peticiones a la vez, en orden de lectura | FR-03-*, FR-06-002, PA-021 | Una petición por sección; peticiones en serie | (cliente) | ADR-0004 |
| DD-005 | Página escaneada: imagen al modelo y OCR local con RapidOCR. La verificación de cifras compara por código la traducción contra el texto extraído, el OCR local y la capa de texto antigua | FR-04-005, FR-04-008, NFR-001 | Que un segundo modelo verifique | (cliente, PA-016, PA-020, PA-022, PA-023; el detalle es supuesto) | ADR-0005 |
| DD-006 | La traducción se guarda como Markdown con marcas fijas: `Descripción para voz:`, `Descripción de la figura:`, `Para voz:`, `[NOTA AL PIE]`, `[ilegible]`. `voz_texto` se apoya en esas marcas | FR-04-001 a FR-04-003, FR-05-004 | Salida JSON con esquema: más rígida y no probada en el piloto | (supuesto; formato probado en el piloto) | — |
| DD-007 | La estimación F-01 se calcula en local con constantes de CONFIG; no se usa el conteo de tokens del servicio | FR-06-001, BR-004, BR-011 | Contar tokens en el servicio: enviaría el documento antes de la confirmación | (supuesto) | — |
| DD-008 | Una frase pertenece a la página donde empieza. Cada petición recibe como contexto, sin traducirlo, el final del texto de la página anterior y el inicio de la siguiente | FR-03-002/CA3 | Solapar páginas: duplicaría texto y cifras | (supuesto; sin medir, se prueba en T- de la fase 5) | — |
| DD-009 | Cifras del original que se verifican: las de los bloques de texto y de tabla, excluyendo bloques repetidos en el margen superior o inferior, citas `[n]`, tramos en tamaño de subíndice o superíndice y líneas de ecuación. Se buscan en toda la traducción, incluidas sus ecuaciones | FR-04-005/CA6-7, PA-020 | Verificar todo: falsas alarmas en cada sección (piloto) | (supuesto sobre PA-020) | ADR-0005 |
| DD-010 | Página escaneada = una imagen que cubre al menos el 80 % de la página, tenga o no texto; o menos de 100 caracteres extraíbles | FR-01-004/CA2 y CA4, PA-022 | Umbral de 800 caracteres por documento | (supuesto) | — |
| DD-011 | Las unidades y notaciones se dicen completas por código, con una tabla (`ms` → "milisegundos", `1e-5` → "diez a la menos cinco"), no por el modelo | FR-04-004/CA2-3 | Pedírselo al modelo: no verificable | (supuesto) | — |
| DD-012 | Toda llamada al modelo y a Zotero corre en hilos de trabajo; la pantalla nunca espera. Reproducción con el reproductor multimedia de Qt | FR-03-004, FR-05-003 | — | (supuesto) | — |
| DD-013 | Documento confidencial: `tts` recibe el motor forzado a SAPI5 y no intenta edge-tts | FR-07-004, BR-011 | — | (cliente, PA-013) | — |
| DD-014 | Pruebas con `pytest`: Zotero simulado con un transporte HTTP falso, modelo simulado con un cliente falso. Ninguna prueba automática usa la red ni gasta | SRS-01 §3.0, NFR-002, NFR-011 | — | (supuesto) | — |

**Riesgos abiertos que el diseño no cierra**
- DD-008 y DD-009 no están medidos: el piloto tradujo de 2 y 3 páginas, no de una en una, y verificó
  sin exclusiones. Se miden en la primera tarea que los toque, antes de construir encima.
- Escribir la nota en la biblioteca de **grupo** no está probado (SUP-013).
- SUP-011 (recorte en alta resolución con Haiku) sigue `[sin soporte]`; solo afecta a FR-04-007 (Should).
- RapidOCR tarda unos 30 s por página: un escaneo largo retrasa la verificación, no la traducción.

## 6. Plan de tareas
Fase 4. Una tarea = una instrucción al agente = un commit (`T-nn: FR-…`). Una tarea termina cuando
sus CA están en PASS, **todas** las pruebas anteriores siguen pasando, la revisión de seguridad está
anotada en BITACORA §3 y cada CA tiene su línea en BITACORA §2. Los CA `[manual]` los verifica el
cliente. Ninguna prueba automática usa la red ni gasta (DD-014); las dos tareas que sí gastan lo dicen.

| Tarea | Descripción | Implementa | Se verifica con | Hito |
|---|---|---|---|---|
| T-01 | Esqueleto: paquete `zoteroreader/`, entorno, `requirements.txt`, `pytest`, `textos.py` (M-01 a M-15, F-01 a F-03) y CONFIG | SDD-01 §4; NFR-006 | Prueba que compara cada texto con la tabla de SRS-01 §3.0; búsqueda de `eval`/`exec`; el script de trazabilidad corre | Mínimo |
| T-02 | `config.py` copiado de PHDjournal: preferencias y secretos cifrados (DD-001) | FR-07-001 (lógica), FR-07-002/CA1, NFR-003 | Pruebas de FR-07-001/CA2-3, FR-07-002/CA1 y NFR-003 con una clave de prueba | Mínimo |
| T-03 | `almacen.py`: base SQLite, huella del PDF, guardado por página (DD-002) | FR-02-002, FR-03-005, BR-010, NFR-010 | Pruebas de FR-02-002/CA1, FR-03-005/CA1-2, BR-010 y NFR-010 (cierre simulado a mitad de una traducción) | Mínimo |
| T-04 | `zotero_local.py`, lectura: bibliotecas, colecciones, documentos, adjuntos, PDF sueltos, subcolecciones; lanzar Zotero (DD-003) | FR-01-001, FR-01-002, FR-01-003/CA4, NFR-002 | Pruebas de FR-01-001/CA1-6 y FR-01-002/CA1-5 con Zotero simulado; registro de peticiones: 0 escrituras | Mínimo |
| T-05 | `pdfdoc.py`: validar ruta, clasificar páginas, extraer bloques, detectar secciones, referencias y apéndices (DD-010) | FR-01-004, FR-03-001, BR-007, NFR-004 | Pruebas de FR-01-004/CA1-4, FR-03-001/CA1-2 y NFR-004 con PDF generados en la prueba | Mínimo |
| T-06 | `modelo.py`: estimación local, petición con esfuerzo alto, rechazo, corte y continuación, negativa encubierta, consumo (DD-007) | FR-06-001 (lógica), FR-06-002/CA1-2 y CA5-6, FR-06-003 (lógica), FR-07-002/CA2-3, BR-004, BR-009, NFR-006, NFR-007 | Pruebas con el modelo simulado, incluido un PDF con instrucciones dentro (NFR-006) | Mínimo |
| T-07 | `resumen.py`: instrucción, 5 apartados, extensión, resúmenes parciales | FR-02-001, FR-06-002/CA3, BR-005, BR-006 | Pruebas de FR-02-001/CA1-2 y CA4, FR-06-002/CA3. FR-02-001/CA3 `[manual]` | Mínimo |
| T-08 | `cifras.py`: extracción con exclusiones y verificación (DD-009). Incluye medir las exclusiones sobre las páginas del piloto, sin modelo | FR-04-004/CA1, FR-04-005/CA1-4 y CA6-7, NFR-001 | Pruebas de cada CA; informe de falsas alarmas sobre las traducciones ya guardadas en `piloto/resultados/` | Mínimo |
| T-09 | `traduccion.py`: una página por petición, 3 a la vez, contexto entre páginas, armado de secciones, marcas de tabla, figura y ecuación, documento en español, cancelar y reanudar (DD-004, DD-006, DD-008) | FR-03-002, FR-03-003, FR-03-004, FR-03-005, FR-04-001, FR-04-002, FR-04-003, FR-06-002/CA4 | Pruebas con el modelo simulado de todos sus CA automáticos. FR-03-002/CA3 y FR-04-001/CA5 `[manual]` | Mínimo |
| T-10 | **Medición real, con gasto** (tope 0.50 USD, lo autoriza el cliente): un artículo del piloto traducido de página en página. Mide DD-008 (frases partidas), DD-009 (falsas alarmas), coste y tiempo | NFR-008, NFR-009; valida DD-008 y DD-009 | Resultados en BITACORA §2. Si DD-008 o DD-009 fallan, se abre un CR antes de seguir | Mínimo |
| T-11 | `ocr.py` y páginas escaneadas: imagen al modelo, RapidOCR, tres lecturas en la verificación (DD-005) | FR-04-008, FR-04-005/CA5, BR-008 | Pruebas de FR-04-008/CA1-7 con el OCR y el modelo simulados; una prueba con RapidOCR real sobre una página generada | Mínimo |
| T-12 | `voz_texto.py`: texto para voz, unidades y notaciones, avisos de sección (DD-011) | FR-05-004, FR-04-004/CA2-3, FR-04-006/CA2-3, FR-05-001/CA3, FR-05-002/CA1-2 | Pruebas de cada CA | Mínimo |
| T-13 | `tts.py` copiado de PHDjournal: síntesis, respaldo local, caché de audio, motor forzado en confidenciales (DD-001, DD-013) | FR-05-001 (lógica), FR-07-004/CA2-3, BR-011 | Pruebas con los motores simulados; registro de destinos de red | Mínimo |
| T-14 | Pantalla base: ventana de tres zonas, árbol, lista, ficha, hilos de trabajo; texto siempre como texto plano (DD-012) | FR-01-001 a FR-01-004 (pantalla), NFR-005 | Pruebas de componentes: FR-01-003/CA1-4 y NFR-005 | Mínimo |
| T-15 | Pantalla de operaciones: estimación F-01, resumir, traducir, progreso, cancelar, reintentar, sección marcada, rechazo | FR-02-001, FR-02-002/CA2, FR-03-004, FR-06-001, FR-06-003, FR-04-006/CA1 | Pruebas de componentes de sus CA | Mínimo |
| T-16 | Lectura: reproductor, Escuchar, Pausar, Reanudar, Detener | FR-05-001, FR-05-002, FR-05-003, FR-04-006 | Pruebas de FR-05-001/CA2, FR-05-002/CA3, FR-05-003/CA1-2. FR-05-001/CA1 `[manual]` | Mínimo |
| T-17 | Configuración: clave con "Probar clave", modelo, marca de confidencial | FR-07-001, FR-07-002, FR-07-004 | Pruebas de sus CA | Mínimo |
| T-18 | Cierre del hito mínimo: sesión completa registrada (NFR-002, NFR-011), revisión de seguridad NFR-003 a NFR-006, tablero de madurez; el cliente verifica los CA `[manual]` con un documento real (gasta lo de un documento) | NFR-002, NFR-011, NFR-012; VISION-00 §7 | BITACORA §2 y §3 completas; script de trazabilidad sin hallazgos críticos | Mínimo |
| T-19 | Escuchar mientras se traduce | FR-03-006 | Pruebas de FR-03-006/CA1-2 | Deseable |
| T-20 | Navegar entre secciones, velocidad y elección de voz | FR-05-005, FR-07-003 | Pruebas de sus CA. FR-07-003/CA2 `[manual]` | Deseable |
| T-21 | Avisos de voz de respaldo y reutilización del audio en pantalla | FR-05-006, FR-05-007 | Pruebas de sus CA | Deseable |
| T-22 | Consumo real por documento y estado en la lista | FR-06-004, FR-06-005 | Pruebas de sus CA | Deseable |
| T-23 | Guardar el resumen como nota en Zotero. Antes: probar la escritura en la biblioteca de grupo sobre un documento de prueba, con permiso del cliente (SUP-013) | FR-02-003, BR-001, NFR-002 | Pruebas de FR-02-003/CA1-5 con Zotero simulado; una prueba real anotada en BITACORA | Deseable |
| T-24 | Copia legible en Markdown (CR-002) | FR-03-007 | Pruebas de FR-03-007/CA1-6 | Deseable |
| T-25 | Releer una tabla o figura en alta resolución. Antes: comprobar SUP-011 con una petición real (gasto menor de 0.05 USD) | FR-04-007 | Pruebas de FR-04-007/CA1-2; resultado de SUP-011 en BITACORA | Deseable |

Orden: T-01 a T-18 completan el hito mínimo; no se empieza T-19 sin cerrar T-18 (VISION-00 §4).
Los 38 FR vigentes tienen al menos una tarea.

## 7. Convención de trazabilidad en el código
Comentario antes de cada función o clase: `# FR-01-003, DD-004`. Código copiado de PHDjournal:
cabecera `# Procedencia: PHDjournal v1.1.0, <archivo>; adaptado (DD-001)`. Pruebas: el nombre cita el
criterio, `test_fr_04_005_ca2_cifra_alterada`. Commits: `T-03: FR-01-001..003`.
El script de trazabilidad, adaptado a `.py`, está en `herramientas/verificar_trazabilidad.py`.

## 8. Historial
| Versión | Fecha | Cambio | Origen |
|---|---|---|---|
| 0.1 | 2026-11-25 | Diseño inicial, §1 a §5 | SRS-01 v1.0, `piloto/RESULTADOS.md` |
| 1.0 | 2026-11-25 | Aprobado por el cliente; incorpora FR-03-007 | SRS-01 v1.1, CR-002 |
| 1.1 | 2026-11-25 | §6 Plan de tareas (T-01 a T-25), fase 4. No cambia §1 a §5 | STD-00, fase 4 |
| 1.2 | 2026-11-26 | §1: la librería HTTP es `httpx2`, no `httpx` | CR-003 |

---
<sub>Formato: STD-00 v1.2 · © 2026 Omar Francisco Velazquez Juarez · CC BY 4.0</sub>
