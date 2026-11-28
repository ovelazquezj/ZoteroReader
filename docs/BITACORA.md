---
id: BITACORA
tipo: BITACORA
titulo: Bitácora de ZoteroReader
estado: vivo
version: —
autor: Omar Francisco Velazquez Juarez
fecha: 2026-11-25
depende_de: [SRS-01, SDD-01]
trazabilidad:
  origen: []
  afecta: [auditoría]
---

# BITACORA — ZoteroReader

<!-- Una línea por evento. Lo más reciente al final. Si pasa de ~150 líneas, resume y archiva. -->

## 1. Decisiones y relevos
| Fecha/hora | Evento | Referencia |
|---|---|---|
| 2026-11-25 | Petición del cliente: lector por voz de Zotero local, basado en PHDjournal, con método SDD | ENUNCIADO-01 §1 |
| 2026-11-25 | D1 a D6 decididas (cliente): ubicación, copiar de PHDjournal, API local, visión, secciones con caché y estimación, solo PDF con texto | ENUNCIADO-01 §2 |
| 2026-11-25 | D4 ajustada (cliente): modelo Haiku 5.5. D7 aprobada (cliente): esfuerzo `high`, verificación de cifras por código, prueba piloto, modelo elegible | ENUNCIADO-01 §2 |
| 2026-11-25 | Método fijado: STD-00 v1.2 del taller SDD del cliente. Fases 0 a 4 con Claude Code en lugar del chat socrático | CLAUDE.md |
| 2026-11-25 | Fase 0: `CLAUDE.md` emitido como borrador desde el inicio (el estándar lo emite al cerrar la fase 4) porque el mismo agente hace las fases 0 a 4 y necesita las reglas en cada sesión | CLAUDE.md |
| 2026-11-25 | Hallazgo: la API local de Zotero está desactivada en el equipo (403). Bloquea validar SUP-003 | SRS-01 SUP-002, PA-015 |
| 2026-11-25 | Fase 1: VISION-00 v0.1 redactada, `en-revision`. Espera aprobación del cliente | VISION-00 |
| 2026-11-25 | Fase 2 adelantada como borrador: SRS-01 v0.1 con 15 PA abiertas. No se aprueba antes que VISION-00 ni antes del piloto | SRS-01 §7 |
| 2026-11-25 | Repositorio Git inicializado en `C:\dev\ZoteroReader`, rama `main`, sin commits: el primer commit lo ordena el cliente | — |
| 2026-11-25 | **Compuerta de la fase 1 cerrada:** VISION-00 aprobada (v1.0) con una corrección del cliente: OCR de PDF escaneados | ENUNCIADO-01 D8, VISION-00 |
| 2026-11-25 | API local de Zotero activada por el cliente. SUP-003 validado. Hallazgo: el material está en la biblioteca de grupo `GrupoEjemplo`, no en "Mi biblioteca" | SRS-01 SUP-001 a SUP-003, PA-017 |
| 2026-11-25 | Piloto: sorteados 3 documentos de `Investigacion/Articulos/2026/Muestra`. Corrida sin autorizar todavía | SRS-01 PA-012 |
| 2026-11-25 | SRS-01 v0.2: FR-04-008 (OCR), PA-016 a PA-018 nuevas | SRS-01 §8 |
| 2026-11-25 | El cliente respondió 15 PA, una por una (PA-001 a PA-010, PA-013, PA-014, PA-016 a PA-018). SRS-01 v0.3: 37 FR, 118 CA. Queda abierta PA-011, que depende del piloto | SRS-01 §7 y §8 |
| 2026-11-25 | PA-010 (guardar el resumen como nota) contradice VISION-00 §5, ya aprobada: se abrió CR-001, `propuesto`. Depende de SUP-013 `[sin soporte]` | CR-001 |
| 2026-11-25 | CR-001 aprobado por el cliente: FR-02-003 es Should; sin regla especial para confidenciales; se intenta la escritura local. VISION-00 pasa a v1.1 | CR-001 §5 y §6 |
| 2026-11-25 | Prueba de SUP-013: la API local de Zotero 10.0.8 atiende escrituras con clave (`/api/local/authorize`). La petición de autorización quedó en espera del cliente; no se creó ninguna nota | SRS-01 SUP-013 |
| 2026-11-25 | SUP-013 validado: con la autorización del cliente en Zotero, se creó en "Mi biblioteca" un documento de prueba (`HYBXKDPD`) con una nota hija (`FNEI6YWB`). La clave de escritura no se guardó. Falta probar la biblioteca de grupo | SRS-01 SUP-013 |
| 2026-11-25 | El cliente mantiene FR-07-004 (documento confidencial) como está. La clave de Claude para el piloto es la de PHDjournal (cifrada con DPAPI; se lee, no se copia) | SRS-01 FR-07-004 |
| 2026-11-25 | Piloto autorizado por el cliente (tope 2 USD) y ejecutado: gasto real 0.71 USD. Instalados para la prueba: Tesseract 5.4 (winget) y un entorno `piloto/.venv` con RapidOCR | `piloto/RESULTADOS.md` |
| 2026-11-25 | Hallazgos del piloto: Haiku declinó 3 páginas sin marcarlo como rechazo; la verificación de cifras da falsas alarmas; una traducción quedó cortada por límite de salida; un escaneo traía capa de texto. SRS-01 v0.5 con PA-019 a PA-024 | SRS-01 §7 |
| 2026-11-25 | El cliente respondió PA-011 y PA-019 a PA-024. SRS-01 v0.6, `en-revision`, sin PA abiertas. Espera la aprobación del cliente (compuerta de la fase 2) | SRS-01 §7 y §8 |
| 2026-11-25 | **Compuerta de la fase 2 cerrada:** SRS-01 aprobado por el cliente (v1.0): 37 FR, 128 CA, 0 PA abiertas, 1 supuesto `[sin soporte]` (SUP-011) | SRS-01 |
| 2026-11-25 | Primer commit (`b1db0f3`), ordenado por el cliente: fases 0 a 2 y piloto. Tesseract desinstalado | — |
| 2026-11-25 | Fase 3: el cliente decidió copiar solo lo útil de PHDjournal, guardar en SQLite con copia legible, y 3 peticiones a la vez. SDD-01 v0.1 (`en-revision`, §1 a §5) y ADR-0001 a ADR-0005 redactados | SDD-01, ADR-0001..0005 |
| 2026-11-25 | La copia legible en Markdown no está en SRS-01 v1.0: se abrió CR-002, `propuesto` | CR-002 |
| 2026-11-25 | **Compuerta de la fase 3 cerrada:** el cliente aprobó SDD-01 (v1.0), ADR-0003, ADR-0005 y CR-002 (FR-03-007, Should). SRS-01 pasa a v1.1: 38 FR | SDD-01, CR-002 |
| 2026-11-25 | Fase 4: plan de tareas T-01 a T-25 en SDD-01 §6 (v1.1); script de trazabilidad adaptado a Python en `herramientas/`; `CLAUDE.md` v0.2 con el procedimiento de verificación. Espera la aprobación del cliente | SDD-01 §6, CLAUDE.md §5 |
| 2026-11-25 | **Compuerta de la fase 4 cerrada:** el cliente aprobó el plan de tareas (SDD-01 v1.1) y `CLAUDE.md` (v1.0). Repositorio privado creado en GitHub por orden del cliente | SDD-01 §6, CLAUDE.md |
| 2026-11-26 | Relevo: sesión nueva de Claude Code. El cliente indicó continuar: empieza la fase 5 con T-01 (esqueleto, textos y CONFIG). Sin gasto ni escritura en Zotero | SDD-01 §6 |
| 2026-11-26 | T-01 terminada. CR-003 (usar `httpx2`, la librería que ya trae `anthropic`) creado por orden del cliente, aplicado y verificado: SDD-01 pasa a v1.2. SRS-01 no cambia | CR-003, SDD-01 §1 |
| 2026-11-26 | T-01 subida a GitHub (`84d50d4`). El cliente indicó proceder: T-02 (preferencias y secretos cifrados, copiados de PHDjournal). No se copió la lectura de la clave desde la variable de entorno `ANTHROPIC_API_KEY`: no está en el SRS | SDD-01 §6, DD-001 |
| 2026-11-26 | T-02 subida a GitHub (`059c73b`). El cliente indicó proceder: T-03 (`almacen.py`). Decisión de diseño menor del agente: la marca de confidencial se hereda entre los PDF de un mismo documento de Zotero, para que cambiar el archivo no la quite | SDD-01 §6, DD-002 |
| 2026-11-26 | T-03 subida a GitHub (`1c34096`). El cliente indicó proceder: T-04 (lectura de Zotero). Hallazgo: la API local de Zotero tardó a ratos más de 15 s y dejó peticiones sin responder; el cliente espera hasta 60 s por respuesta | SDD-01 §6, DD-003, DD-012 |
| 2026-11-26 | T-04 subida a GitHub (`34aef0f`). El cliente indicó proceder: T-05 (`pdfdoc.py`). Añadidos menores fuera de `pdfdoc`: `AdjuntoPdf.enlazado` y la preferencia `zotero_datos`, que NFR-004 necesita | SDD-01 §6, DD-010 |
| 2026-11-26 | Hallazgo en T-05, sin resolver, para el cliente: FR-01-004/CA2 habla de "menos de 800 caracteres en total" y el diseño aprobado (DD-010, CONFIG) clasifica por página con 100 caracteres. Se construyó lo del diseño; el CA se verifica con un PDF que cumple las dos condiciones | SRS-01 FR-01-004, SDD-01 DD-010 |
| 2026-11-26 | Hallazgo en T-05, sin resolver, para el cliente: en un PDF escaneado no se detectan encabezados, así que no se recortan referencias ni apéndices (BR-007 no se cumple en escaneos). Usar la capa de texto antigua dio un corte falso en un escaneo real | SRS-01 BR-007, FR-04-008 |
| 2026-11-26 | T-05 subida a GitHub (`3b8554a`). El cliente indicó proceder sin decidir los dos hallazgos de T-05, que siguen abiertos. T-06 (`modelo.py`), con modelo simulado. La continuación de una respuesta cortada se pide con un turno nuevo: Haiku 5.5 no admite que la petición termine con un turno del asistente | SDD-01 §6, DD-007 |
| 2026-11-26 | Hallazgo del entorno: cargar la librería `anthropic` tarda de 40 a 55 s en el equipo (en los dos entornos; las pruebas tardan menos de 1 s). Causa sin averiguar. Afectará al arranque de la aplicación: se vigila en T-14 | — |
| 2026-11-26 | T-06 subida a GitHub (`7935311`). El cliente indicó proceder con todo lo que resta, sin consultar commits ni tareas, y pidió un reporte al final. Los dos hallazgos de T-05 siguen sin decidir: se mantiene lo construido | SDD-01 §6 |
| 2026-11-26 | T-08: exclusiones medidas sobre 9 páginas reales del piloto (Artículo B, traducción de Haiku guardada), sin modelo. Sin exclusiones: 58 falsas alarmas. Con DD-009 tal como estaba escrito: 39, todas del texto de dentro de las figuras y del sello de arXiv. Añadidas dos exclusiones (líneas con letra menor que 0.65 del cuerpo; sello de arXiv): quedan 2, en un tramo que Haiku había declinado. Coste de las exclusiones: se verifican 107 cifras distintas de 199; una tabla en letra diminuta quedaría sin verificar | SDD-01 DD-009, `piloto/RESULTADOS.md` |
| 2026-11-26 | T-09: dos correcciones a `pdfdoc.dividir` halladas al orquestar: la página donde las referencias abren arriba no trae cuerpo y no se envía; una sección termina en la página anterior si la siguiente abre su página. Sin esto, un fallo en una página marcaba como fallidas dos secciones | SDD-01 DD-004 |
| 2026-11-26 | **T-10, medición real con gasto** (0.0986 USD de un tope de 0.50; clave de PHDjournal, leída sin copiar). 26 páginas de 2 artículos con Haiku 5.5, de página en página: 26 de 26 hechas, 0 rechazos, 0 cortes (en el piloto, con 3 páginas por petición, hubo 3 rechazos). DD-008 falló (5 de 24 límites con la frase a medias) y DD-009 dio falsas alarmas: se abrió CR-004, `propuesto`, y el código ya lo aplica por la instrucción del cliente de seguir sin consultas | CR-004, `piloto/medicion_t10.py` |
| 2026-11-26 | T-10: la estimación local se desvía: Artículo B estimado 0.034 y real 0.044 USD (+30 %); Artículo D estimado 0.054 y real 0.037 (−32 %). No se recalibró CONFIG: son 2 documentos | SDD-01 §4, DD-007 |
| 2026-11-26 | T-14 a T-17 (pantalla) construidas juntas: `ui/sesion.py` (reglas de pantalla, sin Qt), `ui/lectura.py` (máquina de estados de la voz, sin Qt), `ui/ventana.py`, `ui/dialogos.py`, `ui/hilos.py`. Un solo commit para las cuatro tareas porque comparten archivos. Prueba de humo contra el Zotero real, solo lectura: 2 bibliotecas, `Muestra` con 11 filas, ficha de un documento de 11 páginas, botones correctos, M-06 sin clave; arranque en 1.7 s | SDD-01 §6, DD-012 |
| 2026-11-26 | Hallazgo de la prueba NFR-005: una etiqueta fija de la ventana no estaba forzada a texto plano. Corregida; la prueba recorre todas las etiquetas | NFR-005 |
| 2026-11-26 | La lentitud al cargar la librería `anthropic` (40 a 55 s) anotada en T-06 no se repitió: la ventana arranca en 1.7 s | — |
| 2026-11-26 | T-18 a T-25 construidas. El plan pedía cerrar T-18 antes de T-19; el cliente indicó seguir con todo sin consultas, así que T-18 queda cerrada en lo automático y **abierta en lo manual**: los CA `[manual]` y los que dependen del modelo real los verifica el cliente | SDD-01 §6, VISION-00 §4 |
| 2026-11-26 | T-23: la escritura en Zotero se construyó y se probó solo con Zotero simulado. **No se hizo la prueba real** en la biblioteca de grupo (SUP-013): requiere que el cliente apruebe una ventana de Zotero y crea una nota que se sincroniza con el grupo. CR-001 queda `implementado`, no `verificado` | CR-001, SUP-013 |
| 2026-11-26 | T-25: comprobación real de SUP-011 (0.0051 USD): la relectura en alta resolución con Haiku 5.5 funciona; en la página probada no cambió ningún valor porque la primera lectura ya era completa. Se relee la página completa, no un recorte: CR-005 | CR-005, `piloto/medicion_t25.py` |
| 2026-11-26 | CR-005 `propuesto`: tres ajustes al SRS sin decidir (criterio de PDF escaneado, referencias en escaneos, relectura sin recorte). Gasto total en la API de esta fase: 0.1037 USD de un tope de 0.50 (T-10: 0.0986; T-25: 0.0051) | CR-005 |
| 2026-11-26 | La BITACORA pasa de 150 líneas: queda por resumir y archivar | STD-00 |
| 2026-11-26 | Hallazgo del cliente en su prueba manual: tras resumir y escuchar el primer documento, "dejó de funcionar". Causa: al pulsar "Guardar como nota en Zotero", la ventana deshabilitaba todas las operaciones mientras Zotero esperaba el permiso en su ventana "Local API Authorization" (hasta 5 minutos). Corregido: la nota ya no bloquea nada más, la espera baja a 2 minutos y el aviso nombra la ventana de Zotero. La librería del modelo pasa a cargarse al usarla | FR-02-003, DD-012 |
| 2026-11-26 | Segundo hallazgo del cliente en su prueba manual: "sigue sin abrir ningún otro documento". La base mostró que los documentos sí se abrían; una captura de su ventana mostró que la zona del lector no cabía en su pantalla: botones y avisos quedaban cortados a la derecha. Corregido: como mucho 4 botones por fila, avisos en su propia línea, ventana maximizada al abrir. De paso: los documentos se abren de uno en uno y se muestra el último elegido; la estimación se prepara fuera del hilo de la pantalla; un aviso de fallo ya no se borra al refrescar la ficha | NFR-012, DD-012 |
| 2026-11-26 | 2026-11-27. El cliente confirmó que el programa ya funciona y pidió prepararlo para el registro ante INDAUTOR como programa de cómputo, con un ejecutable para Windows y otro para Linux. Se abrió CR-006: plataforma (NFR-012), secretos fuera de Windows (NFR-003), carpeta de datos del ejecutable y licencia. La licencia propuesta, GNU AGPL 3.0, está pendiente de su decisión: PyMuPDF es AGPL y VISION-00 decía MIT | CR-006, `registro/` |
| 2026-11-26 | 2026-11-27. Expediente de registro en `registro/`, con el mismo esquema que un registro anterior del autor: descripción, descripción breve, ejemplar en PDF con índice de huellas y código numerado, dictamen de licencias y titularidad, borrador de nota de autoría y carpeta de entrega fuera de git. La herramienta del ejemplar se adaptó de la del propio cliente | `registro/LEEME.md` |
| 2026-11-26 | 2026-11-27. Ejecutables generados y validados con `ZoteroReader --autoprueba` (9 comprobaciones, sin ventanas ni red). Windows: `ZoteroReader.exe`, 231 MB, abre la ventana en unos 16 s. Linux: `ZoteroReader`, 293 MB, compilado en un contenedor Debian 11. La autoprueba encontró dos defectos del primer `.exe` (OCR incompleto y 48 bibliotecas tomadas de otra instalación de Python) y uno del de Linux (faltaba `libnsl`); corregidos en `herramientas/empaquetar.py` | CR-006, NFR-012 |
| 2026-11-26 | 2026-11-27. Decisiones del cliente sobre el registro: título de la obra aprobado; licencia GNU AGPL 3.0 (CR-006, D3); autor y titular único, sin coautoría de herramientas; obra primigenia; mismos datos personales que en registros anteriores del autor. La nota de autoría queda en firme, para firma. Siguen pendientes D2 y D4 de CR-006 (llavero en Linux y alcance de "cualquier distribución") | CR-006, `registro/LEEME.md` |
| 2026-11-26 | 2026-11-27. Corrección del cliente al expediente de registro: el formato no era el de ese registro anterior. Rehecho con el de sus registros más recientes: descripción en una sola página con cinco apartados y, como ejemplar, las diez primeras y las diez últimas páginas del código (20 de 137); el código completo no se entrega ni va en la memoria USB. Fecha de la solicitud: 1 de diciembre de 2026 | `registro/LEEME.md` |

## 2. Verificación
Una fila por criterio verificado; la más reciente manda.

| Fecha/hora | CA | Resultado | Evidencia |
|---|---|---|---|
| 2026-11-26 | T-01 · SRS-01 §3.0: los 18 textos (M-01 a M-15, F-01 a F-03) iguales a la tabla | PASS | `tests/test_t01_textos.py`: 27 pruebas; lee la tabla del propio SRS |
| 2026-11-26 | T-01 · SDD-01 §4: CONFIG igual al diseño | PASS | `tests/test_t01_config.py`: 2 pruebas; lee el bloque del propio SDD |
| 2026-11-26 | NFR-006, parte 1 de 2: búsqueda de `eval`/`exec` y equivalentes en `zoteroreader/` | PASS | `tests/test_nfr_006_sin_ejecucion_dinamica.py`: 0 usos. La parte 2 (PDF con instrucciones) es de T-06 |
| 2026-11-26 | T-01 · suite completa y script de trazabilidad | PASS | 31 de 31 pruebas. El script corre: 19 críticos, todos "FR Must sin referencia en el código", esperados hasta construir cada tarea; 0 de otro tipo |
| 2026-11-26 | FR-07-001/CA2 | PASS (lógica) | `test_fr_07_001_ca2_*` (3 pruebas): una clave rechazada o vacía no se guarda ni borra la anterior. El aviso en pantalla se verifica en T-17 |
| 2026-11-26 | FR-07-001/CA3 | PASS (lógica) | `test_fr_07_001_ca3_el_campo_no_muestra_la_clave`: máscara fija, sin ningún carácter de la clave. El campo en pantalla se verifica en T-17 |
| 2026-11-26 | FR-07-002/CA1 | PASS (lógica) | `test_fr_07_002_ca1_instalacion_nueva_usa_haiku_5_5`. La pantalla de Configuración se verifica en T-17 |
| 2026-11-26 | NFR-003 | PASS | `test_nfr_003_*` (3 pruebas) con DPAPI real y una clave de prueba: 0 apariciones en `config.json`, en el registro y en `repr` |
| 2026-11-26 | T-02 · suite completa y script de trazabilidad | PASS | 48 de 48 pruebas. Script: 18 críticos, todos "FR Must sin referencia en el código"; 0 de otro tipo |
| 2026-11-26 | FR-02-002/CA1 | PASS (lógica) | `test_fr_02_002_ca1_el_resumen_sigue_tras_cerrar_y_abrir`: el resumen y su modelo se leen de la base, sin modelo. La pantalla se verifica en T-15 |
| 2026-11-26 | FR-03-005/CA1 | PASS (lógica) | `test_fr_03_005_ca1_con_2_de_6_quedan_4_pendientes`. La estimación y las peticiones se verifican en T-09 |
| 2026-11-26 | FR-03-005/CA2 | PASS (lógica) | `test_fr_03_005_ca2_completa_tras_reiniciar_no_deja_nada_pendiente`. Las 0 peticiones se verifican en T-09 |
| 2026-11-26 | T-03 · BR-010: si el PDF cambia, lo guardado deja de usarse | PASS | `test_br_010_*` (3 pruebas) |
| 2026-11-26 | NFR-010 | PASS | `test_nfr_010_*` (2 pruebas): un proceso aparte guarda 3 páginas y muere con la cuarta a medias; al reabrir hay 3 hechas y 0 a medias. Con el modelo simulado se repite en T-09 |
| 2026-11-26 | T-03 · suite completa y script de trazabilidad | PASS | 70 de 70 pruebas. Script: críticos solo del tipo "FR Must sin referencia en el código" |
| 2026-11-26 | FR-01-001/CA1 | PASS (lógica) | `test_fr_01_001_ca1_*` con Zotero simulado. El árbol y los avisos en pantalla se verifican en T-14 |
| 2026-11-26 | FR-01-001/CA2 | PASS (lógica) | `test_fr_01_001_ca2_*` con Zotero simulado. El árbol y los avisos en pantalla se verifican en T-14 |
| 2026-11-26 | FR-01-001/CA3 | PASS (lógica) | `test_fr_01_001_ca3_*` con Zotero simulado. El árbol y los avisos en pantalla se verifican en T-14 |
| 2026-11-26 | FR-01-001/CA4 | PASS (lógica) | `test_fr_01_001_ca4_*` con Zotero simulado. El árbol y los avisos en pantalla se verifican en T-14 |
| 2026-11-26 | FR-01-001/CA5 | PASS (lógica) | `test_fr_01_001_ca5_*` con Zotero simulado. El árbol y los avisos en pantalla se verifican en T-14 |
| 2026-11-26 | FR-01-001/CA6 | PASS (lógica) | `test_fr_01_001_ca6_*` con Zotero simulado. El árbol y los avisos en pantalla se verifican en T-14 |
| 2026-11-26 | FR-01-002/CA1 | PASS (lógica) | `test_fr_01_002_ca1_*` con Zotero simulado. La lista en pantalla se verifica en T-14 |
| 2026-11-26 | FR-01-002/CA2 | PASS (lógica) | `test_fr_01_002_ca2_*` con Zotero simulado. La lista en pantalla se verifica en T-14 |
| 2026-11-26 | FR-01-002/CA3 | PASS (lógica) | `test_fr_01_002_ca3_*` con Zotero simulado. La lista en pantalla se verifica en T-14 |
| 2026-11-26 | FR-01-002/CA4 | PASS (lógica) | `test_fr_01_002_ca4_*` con Zotero simulado. La lista en pantalla se verifica en T-14 |
| 2026-11-26 | FR-01-002/CA5 | PASS (lógica) | `test_fr_01_002_ca5_*` con Zotero simulado. La lista en pantalla se verifica en T-14 |
| 2026-11-26 | FR-01-003/CA4 | PASS (lógica) | `test_fr_01_003_ca4_*`: los PDF de un documento, el primero por delante. La lista para cambiar se verifica en T-14 |
| 2026-11-26 | NFR-002 | PASS | `test_nfr_002_*` (2 pruebas): una sesión de lectura completa registra solo GET a `127.0.0.1`; el módulo no contiene ningún verbo de escritura. Se repite con la sesión completa en T-18 |
| 2026-11-26 | T-04 · lectura real de Zotero 10.0.8, solo GET | PASS | 2 bibliotecas, 3 y 48 colecciones; `Muestra`: 10 documentos y el PDF suelto `suelto.pdf`, 10 archivos presentes en disco; `2027`: 0 sin la casilla y 11 con ella. 11 peticiones, todas GET |
| 2026-11-26 | T-04 · suite completa y script de trazabilidad | PASS | 95 de 95 pruebas. Script: críticos solo del tipo "FR Must sin referencia en el código" |
| 2026-11-26 | FR-01-004/CA1 | PASS (lógica) | `test_fr_01_004_ca1_*`. Los botones se verifican en T-14 |
| 2026-11-26 | FR-01-004/CA2 | PASS (lógica) | `test_fr_01_004_ca2_*` (2 pruebas), con el criterio por página de DD-010. M-04 en pantalla se verifica en T-14 |
| 2026-11-26 | FR-01-004/CA3 | PASS (lógica) | `test_fr_01_004_ca3_*`. M-05 en pantalla se verifica en T-14 |
| 2026-11-26 | FR-01-004/CA4 | PASS | `test_fr_01_004_ca4_*`: imagen a página completa con más de 4000 caracteres, clasificada como escaneada |
| 2026-11-26 | FR-03-001/CA1 | PASS | `test_fr_03_001_ca1_*` (3 pruebas): por formato, por el índice del PDF y con numeración romana |
| 2026-11-26 | FR-03-001/CA2 | PASS | `test_fr_03_001_ca2_*` (2 pruebas) |
| 2026-11-26 | T-05 · BR-007: referencias y apéndices fuera | PASS en PDF con texto; no se cumple en escaneos | `test_br_007_*` (3 pruebas). Ver el hallazgo en §1 |
| 2026-11-26 | NFR-004 | PASS | `test_nfr_004_*` (11 pruebas): `..`, otra extensión, inexistente, fuera de la carpeta de Zotero, carpeta con nombre `.pdf`, archivo que no es PDF, ruta vacía |
| 2026-11-26 | T-05 · lectura real de los 10 PDF de `Muestra`, sin modelo | PASS con 1 caso flojo | 7 con secciones y corte correctos; 2 escaneos en grupos de 3 páginas, sin corte; `suelto.pdf` (12 páginas) solo da 2 secciones y no detecta sus referencias |
| 2026-11-26 | T-05 · suite completa y script de trazabilidad | PASS | 125 de 125 pruebas. Script: críticos solo del tipo "FR Must sin referencia en el código" |
| 2026-11-26 | FR-06-001/CA1 | PASS (lógica) | `test_fr_06_001_ca1_*`: F-01 con modelo, tokens y coste. Los botones se verifican en T-15 |
| 2026-11-26 | FR-06-001/CA2 | PASS (lógica) | `test_fr_06_001_ca2_*`: estimar hace 0 peticiones y no tiene acceso al servicio. "Cancelar" se verifica en T-15 |
| 2026-11-26 | FR-06-001/CA3 | PASS | `test_fr_06_001_ca3_*`: `coste no disponible`, sin importe |
| 2026-11-26 | FR-06-002/CA1 | PASS | `test_fr_06_002_ca1_*` |
| 2026-11-26 | FR-06-002/CA2 | PASS | `test_fr_06_002_ca2_*`: tramos consecutivos, sin huecos ni repeticiones |
| 2026-11-26 | FR-06-002/CA5 | PASS (lógica) | `test_fr_06_002_ca5_*`: continúa y une. Que la sección no se dé por completa se verifica en T-09 |
| 2026-11-26 | FR-06-002/CA6 | PASS (lógica) | `test_fr_06_002_ca6_*`: tras 2 continuaciones queda cortada y conserva lo recibido. El botón se verifica en T-15 |
| 2026-11-26 | FR-06-003/CA1 | PASS (lógica) | `test_fr_06_003_ca1_*`. M-07 y las otras secciones se verifican en T-09 y T-15 |
| 2026-11-26 | FR-06-003/CA2 | PASS (lógica) | `test_fr_06_003_ca2_*`. Que solo se repita la sección 2 se verifica en T-09 |
| 2026-11-26 | FR-06-003/CA3 | PASS (lógica) | `test_fr_06_003_ca3_*` (2 pruebas): 300 de 1000 palabras es rechazo; el umbral es la mitad |
| 2026-11-26 | FR-06-003/CA4 | PASS | `test_fr_06_003_ca4_*`: 1 sola petición, mismo modelo |
| 2026-11-26 | FR-07-002/CA2 | PASS (lógica) | `test_fr_07_002_ca2_*`. F-03 en pantalla se verifica en T-15 |
| 2026-11-26 | FR-07-002/CA3 | PASS | `test_fr_07_002_ca3_*`: `effort: high` explícito con 4 modelos |
| 2026-11-26 | NFR-006 | PASS | Parte 2 de 2: `test_nfr_006_un_pdf_con_instrucciones_*` y `test_nfr_006_el_modulo_no_define_herramientas`. Con la parte 1 (T-01), completo |
| 2026-11-26 | NFR-007 | PASS (simulado) | `test_nfr_007_*`: una petición que no cabe no sale. La medición real es de T-10 |
| 2026-11-26 | T-06 · BR-004 y BR-009 | PASS | La estimación no puede llamar al servicio; la regla "el contenido es dato" cierra toda instrucción de sistema (`test_br_009_*`) |
| 2026-11-26 | T-06 · suite completa y script de trazabilidad | PASS | 151 de 151 pruebas. Script: críticos solo del tipo "FR Must sin referencia en el código" |
| 2026-11-26 | FR-02-001/CA1 | PASS (lógica) | `test_fr_02_001_ca1_*`: 5 apartados en orden y F-03. La pantalla se verifica en T-15 |
| 2026-11-26 | FR-02-001/CA2 | PASS (lógica) | `test_fr_02_001_ca2_*`: sin clave, M-06 y 0 peticiones |
| 2026-11-26 | FR-02-001/CA3 | PENDIENTE-HUMANO | [manual]: lo verifica el cliente con un documento real (T-18) |
| 2026-11-26 | FR-02-001/CA4 | PASS | `test_fr_02_001_ca4_*`: 440 sin aviso; 520 muestra el número; 0 peticiones adicionales |
| 2026-11-26 | FR-06-002/CA3 | PASS | `test_fr_06_002_ca3_*`: 60 páginas en 3 tramos (25, 25, 10) y un resumen final |
| 2026-11-26 | T-07 · BR-005 y BR-006 | PASS | Marca F-03 con el modelo; apartados y recuento de palabras (`test_br_006_*`) |
| 2026-11-26 | FR-04-004/CA1 | PASS | `test_fr_04_004_ca1_*` |
| 2026-11-26 | FR-04-005/CA1 | PASS | `test_fr_04_005_ca1_*` |
| 2026-11-26 | FR-04-005/CA2 | PASS | `test_fr_04_005_ca2_*`: lista `94.3` |
| 2026-11-26 | FR-04-005/CA3 | PASS | `test_fr_04_005_ca3_*` (6 casos de separadores de miles) |
| 2026-11-26 | FR-04-005/CA4 | PASS | `test_fr_04_005_ca4_*`: cuenta repeticiones |
| 2026-11-26 | FR-04-005/CA6 | PASS | `test_fr_04_005_ca6_*`: encabezado repetido, número de página, cita y ecuación fuera, con un PDF generado |
| 2026-11-26 | FR-04-005/CA7 | PASS | `test_fr_04_005_ca7_*`: `82.90` contra `82.09` en una tabla |
| 2026-11-26 | NFR-001 | PASS | `test_nfr_001_*`: 7 cifras alteradas a propósito, las 7 marcadas |
| 2026-11-26 | T-08 · medición de DD-009 sobre el piloto | PASS con reserva | 2 falsas alarmas en 9 páginas (antes 58); control: una cifra alterada a mano se marca. Ver §1 |
| 2026-11-26 | FR-03-002/CA1 | PASS (lógica) | `test_fr_03_002_ca1_*`: 4 secciones en orden, título traducido y F-03. La pantalla se verifica en T-15 |
| 2026-11-26 | FR-03-002/CA2 | PASS (lógica) | `test_fr_03_002_ca2_*`: falla la 3, quedan 1, 2 y 4; reintentar pide 1 página. El botón se verifica en T-15 |
| 2026-11-26 | FR-03-002/CA3 | PENDIENTE-HUMANO | [manual]: el cliente con un documento real (T-18) |
| 2026-11-26 | FR-03-002/CA4 | PASS (instrucción) | La instrucción lo ordena (`test_fr_03_002_ca4_y_ca5_*`). El comportamiento del modelo real no está medido |
| 2026-11-26 | FR-03-002/CA5 | PASS (instrucción) | Ídem: no hay ningún filtro por idioma; el comportamiento del modelo real no está medido |
| 2026-11-26 | FR-03-003/CA1 | PASS (instrucción) | `test_fr_03_003_*`. Se observa con el modelo real en T-10 |
| 2026-11-26 | FR-03-003/CA2 | PASS (instrucción) | Ídem |
| 2026-11-26 | FR-03-004/CA1 | PASS (lógica) | `test_fr_03_004_ca1_*`: `Sección 3 de 6`. La pantalla se verifica en T-15 |
| 2026-11-26 | FR-03-004/CA2 | PASS (lógica) | `test_fr_03_004_ca2_*`: tras cancelar, 0 peticiones nuevas y 2 secciones guardadas |
| 2026-11-26 | FR-03-005/CA1 | PASS | `test_fr_03_005_ca1_*`: estimación y peticiones solo de lo pendiente |
| 2026-11-26 | FR-03-005/CA2 | PASS | `test_fr_03_005_ca2_*`: tras reiniciar, traducción completa y 0 peticiones |
| 2026-11-26 | FR-04-001/CA4 | PASS | `test_fr_04_001_ca4_*`: una cifra de la descripción que no está en la tabla se detecta |
| 2026-11-26 | FR-04-001/CA5 | PENDIENTE-HUMANO | [manual]: el cliente con un documento real (T-18) |
| 2026-11-26 | FR-06-002/CA4 | PASS | `test_fr_06_002_ca4_*`: 3 páginas, 3 peticiones, unidas en orden |
| 2026-11-26 | FR-06-002/CA5 | PASS | `test_fr_06_002_ca5_y_ca6_*`: una página cortada no da la sección por completa |
| 2026-11-26 | FR-06-002/CA6 | PASS (lógica) | Ídem: sección fallida, lo traducido se conserva. El botón se verifica en T-15 |
| 2026-11-26 | FR-06-003/CA1 | PASS (lógica) | `test_fr_06_003_ca1_y_ca2_*`: sección 2 con M-07, las otras 3 traducidas |
| 2026-11-26 | FR-06-003/CA2 | PASS (lógica) | Ídem: solo se vuelve a pedir la sección 2 y F-03 nombra el modelo nuevo |
| 2026-11-26 | NFR-010 | PASS | Con el modelo simulado: fallo y rechazo a mitad de una traducción no pierden lo terminado (`test_fr_03_002_ca2_*`, `test_fr_06_003_*`), además del cierre brusco de T-03 |
| 2026-11-26 | T-09 · FR-04-001 a FR-04-003: marcas de tabla, figura y ecuación | PASS (instrucción) | `test_fr_04_001_a_003_*`. FR-04-001/CA1 a CA3, FR-04-002/CA1 a CA3 y FR-04-003/CA1 y CA2 dependen del modelo real: se observan en T-10 y los verifica el cliente en T-18 |
| 2026-11-26 | NFR-008 | PASS | Medido: 16 páginas (Artículo D) 0.037 USD; 10 páginas (Artículo B) 0.044 USD, que a 15 páginas son 0.066. Umbral: 0.10 |
| 2026-11-26 | NFR-009 | PASS | Medido: resumen de Artículo B (11 páginas) en 19.4 s. Umbral: 60 s. Salió de 528 palabras: por encima de la tolerancia de 450, se muestra su número (BR-006) |
| 2026-11-26 | NFR-007 | PASS | Medido: la mayor entrada real por petición fue de unos 5300 tokens por página; el resumen completo, 39051. Límite: 100000 |
| 2026-11-26 | T-10 · DD-008 y DD-009 con el modelo real | PASS tras CR-004 | Ver CR-004 §7. Tiempos: 10 páginas en 115 s; 16 páginas en 82 s. Marcas presentes en lo traducido: 9 descripciones de tabla, 10 de figura, 9 ecuaciones dichas, 13 notas al pie |
| 2026-11-26 | FR-04-008/CA1 | PASS (lógica) | `test_fr_04_008_ca1_*` con OCR y modelo simulados |
| 2026-11-26 | FR-04-008/CA2 | PASS | `test_fr_04_008_ca2_*`: de 10 páginas, solo las 2 escaneadas pasan por OCR |
| 2026-11-26 | FR-04-008/CA3 | PASS (lógica) | `test_fr_04_008_ca3_*`: M-13 con el número; la página no lleva texto ni cifras. La pantalla se verifica en T-15 |
| 2026-11-26 | FR-04-008/CA4 | PASS | `test_fr_04_008_ca4_*`: OCR `94.3`, modelo `94.8`, sección marcada |
| 2026-11-26 | FR-04-008/CA5 | PASS (lógica) | `test_fr_04_008_ca5_*`. La indicación en pantalla se verifica en T-15 |
| 2026-11-26 | FR-04-008/CA6 | PASS | `test_fr_04_008_ca6_*`: RapidOCR real lee `94.3` y `82.90` con la red cortada |
| 2026-11-26 | FR-04-008/CA7 | PASS | `test_fr_04_008_ca7_*`: la capa de texto antigua marca una cifra ausente |
| 2026-11-26 | FR-04-005/CA5 | PASS | `test_fr_04_005_ca5_*` |
| 2026-11-26 | T-11 · BR-008 | PASS | Lo ilegible se dice ilegible. No medido con el modelo real: el piloto solo midió un escaneo simulado |
| 2026-11-26 | FR-05-004/CA1 | PASS | `test_fr_05_004_ca1_*` |
| 2026-11-26 | FR-05-004/CA2 | PASS | `test_fr_05_004_ca2_*` |
| 2026-11-26 | FR-05-004/CA3 | PASS | `test_fr_05_004_ca3_*` |
| 2026-11-26 | FR-05-004/CA4 | PASS | `test_fr_05_004_ca4_*` |
| 2026-11-26 | FR-05-004/CA5 | PASS | `test_fr_05_004_ca5_*` |
| 2026-11-26 | FR-04-004/CA2 | PASS | `test_fr_04_004_ca2_*` (2 pruebas) |
| 2026-11-26 | FR-04-004/CA3 | PASS | `test_fr_04_004_ca3_*` (8 notaciones) |
| 2026-11-26 | FR-04-006/CA2 | PASS (lógica) | `test_fr_04_006_ca2_y_ca3_*`: el aviso va antes del contenido. Oírlo se verifica en T-16 |
| 2026-11-26 | FR-04-006/CA3 | PASS | Ídem: sin aviso en una sección sin marcar |
| 2026-11-26 | FR-05-001/CA3 | PASS | `test_fr_05_001_ca3_*` |
| 2026-11-26 | FR-05-002/CA1 | PASS (lógica) | `test_fr_05_002_ca1_*`. Oírlo se verifica en T-16 |
| 2026-11-26 | FR-05-002/CA2 | PASS | `test_fr_05_002_ca2_*` |
| 2026-11-26 | FR-04-001/CA2 | PASS (lógica) | `test_fr_04_001_ca2_*`: la voz dice la descripción y no recita la tabla. Que la descripción nombre el valor más alto depende del modelo (T-18) |
| 2026-11-26 | FR-04-002/CA3 | PASS | `test_fr_04_002_ca3_*` |
| 2026-11-26 | FR-04-003/CA1 | PASS (lógica) | `test_fr_04_003_ca1_*`: se dice la versión con palabras, no la notación |
| 2026-11-26 | FR-07-004/CA2 | PASS (lógica) | `test_fr_07_004_ca2_*`: voz local y 0 peticiones a la voz en línea. El botón se verifica en T-16 |
| 2026-11-26 | FR-07-004/CA3 | PASS (lógica) | `test_fr_07_004_ca3_*`: M-10 sin recurrir a la voz en línea |
| 2026-11-26 | FR-05-006/CA1 | PASS (lógica) | `test_fr_05_006_ca1_*`: voz local y M-12 |
| 2026-11-26 | FR-05-006/CA2 | PASS (lógica) | `test_fr_05_006_ca2_*`: M-10 |
| 2026-11-26 | FR-05-007/CA1 | PASS (lógica) | `test_fr_05_007_ca1_*`: el mismo texto no se vuelve a sintetizar |
| 2026-11-26 | FR-07-003/CA1 | PASS (lógica) | `test_fr_07_003_ca1_*`: solo voces `es-` |
| 2026-11-26 | T-13 · BR-011 y NFR-011 (voz) | PASS | `test_br_011_y_nfr_011_*`: de un documento confidencial, 0 destinos en línea |
| 2026-11-26 | FR-01-001/CA1 | PASS | `test_fr_01_001_ca1_y_ca6_*` (pantalla, Zotero simulado) y prueba de humo con el Zotero real |
| 2026-11-26 | FR-01-001/CA2 | PASS (lógica) · PENDIENTE-HUMANO | Lanzar Zotero de verdad estando cerrado lo verifica el cliente (T-18) |
| 2026-11-26 | FR-01-001/CA3 | PASS | `test_fr_01_001_ca3_ca4_y_ca5_*`: M-02 y árbol vacío |
| 2026-11-26 | FR-01-001/CA4 | PASS | Ídem: "Reintentar" llena el árbol sin reiniciar |
| 2026-11-26 | FR-01-001/CA5 | PASS | Ídem: M-01, árbol vacío y botón "Reintentar" |
| 2026-11-26 | FR-01-001/CA6 | PASS | `test_fr_01_001_ca1_y_ca6_*` y prueba de humo: "Mi biblioteca" y `GrupoEjemplo` como raíces |
| 2026-11-26 | FR-01-002/CA1 | PASS | `test_fr_01_002_la_lista_*`: columnas y marca de PDF |
| 2026-11-26 | FR-01-002/CA2 | PASS | `test_fr_01_002_ca2_*`: M-11 |
| 2026-11-26 | FR-01-002/CA3 | PASS | Lógica en T-04; la lista usa la misma fuente |
| 2026-11-26 | FR-01-002/CA4 | PASS | Lógica en T-04; la casilla cambia `incluir_subcolecciones` y vuelve a listar. Con el Zotero real: 0 y 11 |
| 2026-11-26 | FR-01-002/CA5 | PASS | `test_fr_01_002_la_lista_*`: la casilla empieza sin marcar |
| 2026-11-26 | FR-01-003/CA1 | PASS | `test_fr_01_003_ca1_*` (sesión y pantalla) |
| 2026-11-26 | FR-01-003/CA2 | PASS | `test_fr_01_003_ca1_y_ca2_*`: M-03 y botones deshabilitados |
| 2026-11-26 | FR-01-003/CA3 | PASS | `test_fr_01_003_ca3_*` (sesión: cancela y conserva; pantalla: pide confirmación) |
| 2026-11-26 | FR-01-003/CA4 | PASS | `test_fr_01_003_ca4_*`: primer PDF, cambio y lo guardado de cada uno |
| 2026-11-26 | FR-01-004/CA1 | PASS | `test_fr_01_003_ca1_y_ca2_*`: sin mensaje y operaciones habilitadas |
| 2026-11-26 | FR-01-004/CA2 | PASS | `test_fr_01_004_ca2_*`: M-04 y operaciones habilitadas (criterio por página, ver hallazgo de T-05) |
| 2026-11-26 | FR-01-004/CA3 | PASS | `test_fr_01_004_ca3_*`: M-05 y operaciones deshabilitadas |
| 2026-11-26 | NFR-005 | PASS | `test_nfr_005_*` (2 pruebas): un título `<b>x</b><script>` se muestra literal en ficha, lista, contenido y diálogos |
| 2026-11-26 | FR-02-001/CA1 | PASS | `test_fr_02_001_ca1_*` (sesión y pantalla) |
| 2026-11-26 | FR-02-001/CA2 | PASS | `test_fr_02_001_ca2_*` (sesión y pantalla): M-06 y 0 peticiones |
| 2026-11-26 | FR-02-001/CA4 | PASS | `test_fr_02_001_ca4_*`: `RESUMEN (520 palabras)`; con 440, sin número |
| 2026-11-26 | FR-02-002/CA1 | PASS | `test_fr_02_002_ca1_*`: tras reiniciar, resumen con F-03 y 0 peticiones |
| 2026-11-26 | FR-02-002/CA2 | PASS | `test_fr_02_002_ca2_*` y `test_fr_02_001_ca1_y_fr_02_002_ca2_*` |
| 2026-11-26 | FR-03-002/CA1 | PASS | `test_fr_03_002_ca1_*` y `test_fr_03_002_y_fr_03_004_*` |
| 2026-11-26 | FR-03-002/CA2 | PASS | `test_fr_03_002_ca2_*` (sesión y pantalla): M-08 y "Reintentar esta sección" |
| 2026-11-26 | FR-03-004/CA1 | PASS | Avisos `Sección K de N` en pantalla durante la traducción |
| 2026-11-26 | FR-03-004/CA2 | PASS | Lógica en T-09; el botón "Cancelar" llama a `sesion.cancelar` y solo está activo durante una traducción |
| 2026-11-26 | FR-06-001/CA1 | PASS | `test_fr_06_001_ca1_y_ca2_*` (sesión y pantalla): F-01 con "Confirmar" y "Cancelar" |
| 2026-11-26 | FR-06-001/CA2 | PASS | Ídem: al cancelar, 0 peticiones y nada guardado |
| 2026-11-26 | FR-06-002/CA6 | PASS | `test_fr_03_002_ca2_y_fr_06_002_ca6_*`: sección fallida con "Reintentar esta sección" |
| 2026-11-26 | FR-06-003/CA1 | PASS | `test_fr_06_003_ca1_y_ca2_*` y pantalla: M-07 con "Reintentar con otro modelo" |
| 2026-11-26 | FR-06-003/CA2 | PASS | Ídem: solo la sección 2, F-03 con el modelo nuevo |
| 2026-11-26 | FR-06-003/CA3 | PASS | Lógica en T-06; la sección queda rechazada con M-07 y su botón |
| 2026-11-26 | FR-04-006/CA1 | PASS | `test_fr_04_006_ca1_*` y pantalla: M-09 con número y lista |
| 2026-11-26 | FR-05-001/CA1 | PENDIENTE-HUMANO | [manual]: oír el resumen completo (T-18) |
| 2026-11-26 | FR-05-001/CA2 | PASS | `test_fr_05_001_ca2_*` y pantalla |
| 2026-11-26 | FR-05-002/CA1 | PASS (lógica) · PENDIENTE-HUMANO | Orden y títulos verificados; oírlo lo verifica el cliente (T-18) |
| 2026-11-26 | FR-05-002/CA3 | PASS | `test_fr_05_002_ca3_*` y pantalla |
| 2026-11-26 | FR-05-003/CA1 | PASS (lógica) · PENDIENTE-HUMANO | `test_fr_05_003_ca1_*` con salida simulada; con el reproductor real lo verifica el cliente |
| 2026-11-26 | FR-05-003/CA2 | PASS (lógica) · PENDIENTE-HUMANO | `test_fr_05_003_ca2_*`; el "menos de 1 segundo" con audio real lo verifica el cliente |
| 2026-11-26 | FR-04-006/CA2 | PASS (lógica) · PENDIENTE-HUMANO | `test_fr_04_006_ca2_*`: el aviso va en el texto que se sintetiza; oírlo lo verifica el cliente |
| 2026-11-26 | FR-07-001/CA1 | PASS (simulado) · PENDIENTE-HUMANO | `test_fr_07_001_ca1_a_ca3_*`; con una clave real lo verifica el cliente (T-18) |
| 2026-11-26 | FR-07-001/CA2 | PASS | Ídem: rechazada, no se guarda |
| 2026-11-26 | FR-07-001/CA3 | PASS | Ídem: el campo nunca carga la clave |
| 2026-11-26 | FR-07-002/CA1 | PASS | `test_fr_07_002_ca1_*` |
| 2026-11-26 | FR-07-002/CA2 | PASS | `test_fr_07_002_ca2_*`: F-01 y F-03 con el modelo nuevo |
| 2026-11-26 | FR-07-004/CA1 | PASS | `test_fr_07_004_ca1_*` (sesión y diálogo): M-14 antes de F-01; cancelar, 0 peticiones |
| 2026-11-26 | FR-07-004/CA2 | PASS | `test_fr_07_004_ca2_y_ca3_*` |
| 2026-11-26 | FR-07-004/CA3 | PASS | Ídem |
| 2026-11-26 | FR-07-004/CA4 | PASS | `test_fr_07_004_ca4_*` (sesión y pantalla) |
| 2026-11-26 | FR-07-004/CA5 | PASS | `test_fr_07_004_ca5_*` |
| 2026-11-26 | FR-07-004/CA6 | PASS | `test_fr_07_004_ca6_*`: 0 escrituras en Zotero |
| 2026-11-26 | NFR-002 | PASS | `test_nfr_002_y_nfr_011_sesion_completa_*`: sesión completa (conectar, listar, elegir, resumir, traducir, escuchar) con 0 escrituras; `test_br_001_y_nfr_002_*`: la única escritura es la nota pedida |
| 2026-11-26 | NFR-011 | PASS | Ídem: el contenido solo va al modelo y a la voz principal; de un documento confidencial, solo al modelo (`test_nfr_011_*`); OCR sin red (T-11) |
| 2026-11-26 | NFR-012 | PENDIENTE-HUMANO | [manual]: el cliente en su equipo. Prueba de humo en Windows 11 con Zotero 10.0.8: la ventana arranca y lista la biblioteca real |
| 2026-11-26 | FR-04-001/CA1 | PENDIENTE-HUMANO | Depende del modelo real. La instrucción lo ordena y en T-10 hubo 9 tablas con su descripción; falta que el cliente compare una tabla con su original |
| 2026-11-26 | FR-04-001/CA3 | PENDIENTE-HUMANO | Depende del modelo real; la instrucción lo ordena |
| 2026-11-26 | FR-04-002/CA1 | PENDIENTE-HUMANO | Depende del modelo real; en T-10 hubo 10 figuras con su descripción |
| 2026-11-26 | FR-04-002/CA2 | PENDIENTE-HUMANO | Depende del modelo real; la instrucción lo ordena |
| 2026-11-26 | FR-04-003/CA2 | PENDIENTE-HUMANO | Depende del modelo real; la instrucción lo ordena |
| 2026-11-26 | FR-03-006/CA1 | PASS | `test_fr_03_006_ca1_*` (2 pruebas): con la sección 1 lista ya hay audio de ella |
| 2026-11-26 | FR-03-006/CA2 | PASS (lógica) | `test_fr_03_006_ca1_y_ca2_*`: espera, lo indica y continúa sola. Oírlo lo verifica el cliente |
| 2026-11-26 | FR-05-005/CA1 | PASS (lógica) | `test_fr_05_005_ca1_*` |
| 2026-11-26 | FR-05-005/CA2 | PASS (lógica) | `test_fr_05_005_ca2_*` |
| 2026-11-26 | FR-05-005/CA3 | PASS | `test_fr_05_005_ca3_*` |
| 2026-11-26 | FR-07-003/CA2 | PENDIENTE-HUMANO | [manual]: oír la muestra de voz |
| 2026-11-26 | FR-05-006/CA1 | PASS | `test_fr_05_006_ca1_la_pantalla_muestra_m12_*` |
| 2026-11-26 | FR-05-006/CA2 | PASS | `test_fr_05_006_si_falla_la_voz_la_pantalla_muestra_m10_*` |
| 2026-11-26 | FR-05-007/CA1 | PASS | `test_fr_05_007_ca1_y_ca2_*` |
| 2026-11-26 | FR-05-007/CA2 | PASS | Ídem y `test_fr_05_007_ca2_*` (T-13) |
| 2026-11-26 | FR-06-004/CA1 | PASS | `test_fr_06_004_ca1_*`: tokens y coste reales junto a lo estimado |
| 2026-11-26 | FR-06-004/CA2 | PASS | `test_fr_06_004_ca2_*` |
| 2026-11-26 | FR-06-005/CA1 | PASS | `test_fr_06_005_ca1_y_ca2_*`: `Traducción 2/6` |
| 2026-11-26 | FR-06-005/CA2 | PASS | Ídem: sin marca |
| 2026-11-26 | FR-02-003/CA1 | PASS (simulado) | `test_fr_02_003_ca1_*`. Sin prueba real en Zotero: ver §1 |
| 2026-11-26 | FR-02-003/CA2 | PASS | `test_fr_02_003_ca2_y_ca5_*` |
| 2026-11-26 | FR-02-003/CA3 | PASS (simulado) | `test_fr_02_003_ca3_*`: avisa y pide confirmación; nunca edita ni borra |
| 2026-11-26 | FR-02-003/CA4 | PASS (simulado) | `test_fr_02_003_ca4_*` (2 pruebas): M-15 y el resumen sigue |
| 2026-11-26 | FR-02-003/CA5 | PASS | `test_fr_02_003_ca2_y_ca5_*` |
| 2026-11-26 | FR-03-007/CA1 | PASS | `test_fr_03_007_ca1_*` |
| 2026-11-26 | FR-03-007/CA2 | PASS | `test_fr_03_007_ca2_*` |
| 2026-11-26 | FR-03-007/CA3 | PASS | `test_fr_03_007_ca3_*` |
| 2026-11-26 | FR-03-007/CA4 | PASS | `test_nfr_011_de_un_documento_confidencial_*`: el archivo queda en los datos de ZoteroReader |
| 2026-11-26 | FR-03-007/CA5 | PASS | `test_fr_03_007_ca5_*`: 7 títulos peligrosos, ninguno sale de la carpeta |
| 2026-11-26 | FR-03-007/CA6 | PASS | `test_fr_03_007_ca6_*` |
| 2026-11-26 | FR-04-007/CA1 | PASS | `test_fr_04_007_ca1_*`: sustituye y vuelve a verificar. Página completa, no recorte (CR-005) |
| 2026-11-26 | FR-04-007/CA2 | PASS | `test_fr_04_007_ca2_*`: al cancelar, 0 peticiones |
| 2026-11-26 | T-18 · suite completa y script de trazabilidad | PASS | 335 de 335 pruebas. Script: 0 hallazgos críticos; código de salida 0 |
| 2026-11-26 | FR-02-003/CA1 | PASS (simulado) | Además: `test_fr_02_003_mientras_zotero_espera_el_permiso_*`: con el permiso pendiente se puede resumir otro documento, y la nota va al documento desde el que se pidió |
| 2026-11-26 | NFR-012 | PENDIENTE-HUMANO | [manual]. Tras los hallazgos del cliente: `test_la_zona_del_lector_cabe_en_una_pantalla_pequena`, `test_con_varios_clics_seguidos_*`, `test_preparar_la_estimacion_no_ocupa_el_hilo_de_la_pantalla` |
| 2026-11-26 | NFR-012 | PASS (automático) · PENDIENTE-HUMANO | Ejecutable de Windows: autoprueba 9 de 9 y ventana abierta. Ejecutable de Linux: autoprueba 9 de 9 en Ubuntu 20.04, 22.04 y 24.04, Debian 12, Fedora 41, AlmaLinux 9 y openSUSE Leap 15.6, con solo las bibliotecas gráficas del sistema añadidas (`herramientas/probar_linux.sh`). No funciona en AlmaLinux 8 (glibc 2.28) ni en Alpine. Falta el uso real en un escritorio Linux: no se probó con Zotero ni con pantalla |
| 2026-11-26 | NFR-012 | PASS (automático) · PENDIENTE-HUMANO | Ejecutable de Linux: autoprueba 9 de 9 también en Arch; en total 8 distribuciones. Sigue sin probarse el uso real en un escritorio Linux |

## 3. Revisión de seguridad
| Fecha/hora | Tarea o CR | Requisito ASVS | Resultado | Evidencia |
|---|---|---|---|---|
| 2026-11-26 | T-01 | NFR-006 (ASVS 1.3.2) | Sin hallazgos | Prueba automática permanente sobre todo el paquete: sin `eval`, `exec`, `compile`, `__import__`, `pickle`, `os.system` ni `shell=` |
| 2026-11-26 | T-01 | NFR-003, NFR-004, NFR-005 | No aplica todavía | T-01 no maneja claves, rutas ni pantalla. `data/` y `.venv/` siguen fuera del repositorio |
| 2026-11-26 | T-02 | NFR-003 (ASVS 5.0, secretos) | Sin hallazgos | Los secretos solo existen cifrados con DPAPI, con un dominio por secreto; `repr` no los expone; escritura atómica sin archivo temporal sobrante; `data/` fuera del repositorio |
| 2026-11-26 | T-02 | NFR-006 (ASVS 1.3.2) | Sin hallazgos | La prueba permanente cubre `config.py`. El JSON de preferencias se lee con `json`, se filtra por campo y por tipo |
| 2026-11-26 | T-03 | NFR-006 (ASVS 1.3.2) e inyección SQL | Sin hallazgos | Todas las consultas llevan parámetros; ninguna arma SQL con texto. Prueba con un título `'); DROP TABLE…`: se guarda literal |
| 2026-11-26 | T-03 | NFR-003 | Sin hallazgos | La base no guarda claves. `data/zoteroreader.db` queda fuera del repositorio |
| 2026-11-26 | T-04 | NFR-002 (BR-001) | Sin hallazgos | Una sola puerta de salida (`_get`), solo GET, anfitrión fijo `127.0.0.1`, sin redirecciones ni variables de proxy del entorno |
| 2026-11-26 | T-04 | NFR-004 (ASVS 2.2.1), parte de entrada | Sin hallazgos | Las claves de Zotero se validan (8 letras o dígitos) antes de formar una ruta; solo se acepta un enlace `file:///` local. La validación de la ruta del PDF antes de abrirlo es de T-05 |
| 2026-11-26 | T-04 | NFR-006 (ASVS 1.3.2) | Sin hallazgos | Zotero se lanza con `subprocess.Popen` y lista de argumentos, sin intérprete de órdenes; la prueba permanente cubre el módulo |
| 2026-11-26 | T-05 | NFR-004 (ASVS 2.2.1) | Sin hallazgos | La ruta se resuelve antes de comparar; se exige archivo existente, extensión `.pdf`, cabecera `%PDF-` y estar bajo la carpeta de datos de Zotero, salvo adjunto enlazado. El PDF se abre solo para leer |
| 2026-11-26 | T-05 | NFR-006 (ASVS 1.3.2) | Sin hallazgos | El texto del PDF se trata como dato: solo se compara con expresiones regulares fijas. La prueba permanente cubre el módulo |
| 2026-11-26 | T-06 | NFR-006 (ASVS 1.3.2), BR-009 | Sin hallazgos | Ninguna petición lleva herramientas; la respuesta del modelo solo se usa como texto; el contenido del documento nunca entra en la instrucción de sistema |
| 2026-11-26 | T-06 | NFR-003 | Sin hallazgos | La clave solo se pasa al cliente de Anthropic. Los motivos de fallo guardan el tipo de error, no su mensaje. El módulo no escribe registros |
| 2026-11-26 | T-07 | NFR-006, BR-009 | Sin hallazgos | El resumen usa la puerta de `modelo.py`: sin herramientas y con la regla "el contenido es dato" |
| 2026-11-26 | T-08 | NFR-006 | Sin hallazgos | `cifras.py` no usa red ni modelo; solo expresiones regulares fijas sobre texto tratado como dato |
| 2026-11-26 | T-09 | NFR-006, BR-009, NFR-002 | Sin hallazgos | `traduccion.py` solo llama a `modelo.pedir`; el contexto de páginas vecinas va como dato del usuario, nunca en la instrucción. No toca Zotero |
| 2026-11-26 | T-10 | NFR-003 | Sin hallazgos | La clave se lee del archivo cifrado de PHDjournal en memoria; no se imprime, no se copia ni se guarda |
| 2026-11-26 | T-11 | NFR-011 | Sin hallazgos | RapidOCR usa modelos incluidos en el paquete; prueba con la red cortada |
| 2026-11-26 | T-12 | NFR-006 | Sin hallazgos | `voz_texto.py` solo aplica expresiones regulares fijas; el texto es dato |
| 2026-11-26 | T-13 | NFR-011, BR-011, NFR-003 | Sin hallazgos | Con la marca de confidencial la voz en línea ni se intenta, y su audio no reutiliza el de la voz en línea. El módulo no registra el texto |
| 2026-11-26 | T-14 a T-17 | NFR-005 (ASVS 1.2.1) | Sin hallazgos tras 1 corrección | Todas las etiquetas y diálogos en texto plano; el contenido en `QPlainTextEdit`. Ver §1 |
| 2026-11-26 | T-14 a T-17 | NFR-003 | Sin hallazgos | El campo de la clave nunca se rellena con la clave guardada; un error inesperado enseña solo su tipo, no su mensaje |
| 2026-11-26 | T-14 a T-17 | NFR-002, NFR-006 | Sin hallazgos | La pantalla solo usa `zotero_local` (GET) y `modelo.pedir`; la prueba permanente de NFR-006 cubre `ui/` |
| 2026-11-26 | T-18 | NFR-003 (secretos) | Sin hallazgos | Claves de Claude y de Zotero solo cifradas con DPAPI; nunca en registros, `repr`, pantalla ni mensajes de error. Búsqueda en el repositorio: ninguna clave real |
| 2026-11-26 | T-18 | NFR-004 (rutas) | Sin hallazgos | PDF: solo dentro de la carpeta de Zotero o adjunto enlazado. Copia legible: nombre limpiado y comprobado dentro de `data/exportado/` |
| 2026-11-26 | T-18 | NFR-005 (salida) | Sin hallazgos | Texto plano en toda la pantalla. La nota de Zotero es HTML: todo el texto del resumen va escapado (`test_fr_02_003_ca1_*`) |
| 2026-11-26 | T-18 | NFR-006 (ejecución) | Sin hallazgos | La prueba permanente cubre los 17 módulos. El modelo nunca recibe herramientas |
| 2026-11-26 | T-23 | NFR-002, BR-001 | Sin hallazgos en lo simulado | Una sola puerta de escritura (`_post`), usada por `autorizar` y `crear_nota_hija`; una prueba falla si aparece otra. Riesgo abierto: sin prueba real en la biblioteca de grupo |
| 2026-11-26 | CR-006 | NFR-003 (secretos) | Sin hallazgos | Fuera de Windows la clave va al llavero del sistema y en `config.json` queda una referencia; sin llavero no se guarda (`tests/test_cr006_ejecutable.py`). La carpeta `registro/formatos/`, con datos personales, está fuera de git |

## 4. Interacción con el agente
| Fecha/hora | Instrucción / corrección | Resultado |
|---|---|---|
| 2026-11-25 | "confirma lo que entiendes, espera por instrucciones" | El agente leyó PHDjournal y el estándar, confirmó y listó 6 decisiones abiertas |
| 2026-11-25 | El cliente cambió la propuesta del agente (Opus 5.5 por defecto) por Haiku 5.5 | El agente explicó el impacto y propuso 4 compensaciones (D7), aprobadas |
| 2026-11-25 | "aprobado, procede" | El agente redactó ENUNCIADO-01, VISION-00, SRS-01 (borrador), BITACORA y CLAUDE.md. No copió código ni diseñó: eso es fase 3 en adelante |
| 2026-11-25 | "si debe de ser capas de hacer OCR… con ese cambio queda aprobado el documento de VISION"; pidió las PA una por una | El agente aplicó la corrección, registró la aprobación de VISION-00, validó la API local, sorteó el piloto y presentó las PA |

## 5. Tablero de madurez
Fuente de los indicadores 2 a 5 y 8 a 9: `herramientas/verificar_trazabilidad.py`, adaptado a Python
en la fase 4.

| # | Qué se mide | Cómo se mide (fuente exacta) | Umbral | Fases 0–4 | Fases 5–6 | Tras el CR |
|---|---|---|---|---|---|---|
| 1 | Decisiones sin tomar | PA con estado `abierta` en SRS-01 §7 | 0 | 0 de 24 (2026-11-25) | 0 de 24; 3 preguntas nuevas en CR-005, sin decidir (2026-11-26) | |
| 2 | Requisitos verificables | FR con menos de 2 criterios de aceptación | 0 | 0 de 38 FR (SRS-01 v1.1, 2026-11-25) | 0 de 38 FR | |
| 3 | Diseño trazable | FR con diseño en SDD-01 | Y/Y | 38/38 en SDD-01 v1.0 (2026-11-25) | 38/38 | |
| 4 | Código trazable | FR Must sin referencia en el código | 0 | — | 0 de 30 FR Must (38/38 FR referenciados) | |
| 5 | Verificación | FR Must sin verificación o en FAIL | 0 | — | 0 en FAIL; 15 CA de FR Must en PENDIENTE-HUMANO (los verifica el cliente) | |
| 6 | Regresión | Pruebas en FAIL en la suite completa | 0 | — | 0 de 340 tras las correcciones de pantalla (2026-11-26) | |
| 7 | Seguridad | Hallazgos de la revisión de NFR-003 a NFR-006 | 0 | — | 0 abiertos; 1 corregido en T-14 (etiqueta sin texto plano) | |
| 8 | Control de cambios | CR no cerrados o sin reflejo en SRS y SDD | 0 | 2: CR-001 y CR-002 `aprobado`, sin implementar | 3 sin cerrar: CR-001 `implementado` (falta la prueba real), CR-004 y CR-005 `propuesto`; CR-002 y CR-003 `verificado` | |
| 9 | Continuidad | Commits que no citan IDs | 0 | — (sin commits) | 0 de los commits | |

## 6. Consumo
| Fase | Mensajes / interacciones | Nota |
|---|---|---|
| 0 a 2 (borrador) | 6 mensajes del cliente y 15 preguntas respondidas con opciones | Una sola sesión de Claude Code, 2026-11-25 |
| 5 y 6 (T-01 a T-25) | 9 mensajes del cliente, casi todos "procede" | 2026-11-26. Gasto en la API: 0.1037 USD (T-10 y T-25) |

---
<sub>Formato: STD-00 v1.2 · © 2026 Omar Francisco Velazquez Juarez · CC BY 4.0</sub>
