---
id: VISION-00
tipo: VISION
titulo: ZoteroReader
estado: aprobado
version: 1.1
autor: Omar Francisco Velazquez Juarez
fecha: 2026-11-25
depende_de: [ENUNCIADO-01]
trazabilidad:
  origen: [ENUNCIADO-01]
  afecta: [SRS-01]
---

# VISION-00 — ZoteroReader

Marcas de autoría: `(cliente)` lo decidió Omar (ENUNCIADO-01); `(supuesto)` lo propuso el agente y
quedó aceptado al aprobarse este documento.

> **Aprobado por el cliente el 2026-11-25** con una corrección: la aplicación debe poder leer PDF
> escaneados mediante OCR (ENUNCIADO-01 D8, que sustituye a D6). Desde ahora cambia solo por `CR-nnn`.
> **v1.1 (2026-11-25, CR-001):** se permite guardar el resumen como nota en Zotero.

## 1. Experiencia
El investigador tiene Zotero abierto y abre ZoteroReader. Ve el árbol de sus colecciones, elige una y
aparece la lista de sus documentos. Elige **un** documento. (cliente)

Con el documento elegido puede hacer dos cosas (cliente):
- **Resumir y escuchar.** Pide el resumen, ve cuánto va a costar y confirma. El resumen aparece en
  español y, al pulsar "Escuchar", una voz en español lo lee.
- **Traducir y escuchar completo.** Pide la traducción, ve la estimación y confirma. La aplicación
  traduce el documento al español sección por sección y lo lee en voz alta. Las tablas, las ecuaciones
  y las figuras no se saltan ni se leen como símbolos sueltos: se dicen con palabras. Si en una sección
  alguna cifra del original no aparece en la traducción, la sección queda marcada para revisarla.

Detalles de pantalla que propone el agente (supuesto): tres zonas (colecciones, documentos, lector);
la lectura empieza cuando la primera sección está lista, sin esperar a todo el documento; lo ya
resumido o traducido se guarda y no se vuelve a pagar.

## 2. Objetivo y resultado
- **Problema:** el investigador tiene en Zotero más literatura de la que puede leer sentado, casi toda
  en inglés. Quiere **escucharla en español** sin perder los datos, que es justo lo que un lector de
  texto a voz común destroza: tablas, ecuaciones, figuras y cifras. (cliente; redacción del agente)
- **Objetivo:** escuchar en español el resumen o el texto completo de cualquier documento con PDF de
  su biblioteca local, tenga capa de texto o sea un escaneo, con las cifras conservadas o marcadas cuando no se pudo garantizar. (cliente)
- **Sale bien:** el texto en español aparece en pantalla, se oye la voz y ninguna sección queda
  marcada por cifras. (supuesto)
- **Sale mal:** aparece el motivo (Zotero cerrado, API local desactivada, documento sin PDF, página
  escaneada que no se pudo leer, falta la clave, el modelo declinó) y no se gasta nada en esa operación. (supuesto)

## 3. Usuarios y acciones
| Usuario | Acciones |
|---|---|
| Investigador (único usuario) (cliente) | Elegir colección y documento; resumir; escuchar el resumen; traducir y escuchar el documento completo; pausar y detener la lectura; revisar secciones marcadas; guardar el resumen como nota en Zotero (CR-001); elegir modelo y voz en Configuración |

## 4. Alcance por hitos
| Hito | Incluye | Prioridad |
|---|---|---|
| Mínimo | Colecciones y documentos de Zotero local, solo lectura (D3). Selección de un documento a la vez. Resumen en español. Lectura en voz del resumen. Traducción completa por secciones con visión (D4, D5) y lectura en voz. Tablas, ecuaciones y figuras dichas con palabras. Verificación de cifras por código y marcado de secciones (D7b). Estimación de coste antes de cada operación (D5). Caché de resúmenes y traducciones (D5). Modelo elegible, Haiku 5.5 por defecto, esfuerzo `high` (D4, D7a, D7d). PDF con capa de texto y PDF escaneados, leídos con OCR (D8). Ninguna petición por encima de 100 mil tokens de entrada. Aviso cuando el modelo declina. Pausar y detener la voz. (cliente; el detalle es supuesto) | Must |
| Deseable | Empezar a escuchar antes de que termine la traducción. Saltar a la sección anterior o siguiente y cambiar la velocidad. Audio en caché. Voz local de respaldo sin conexión. Consumo real por documento. Estado de cada documento en la lista. Recorte en alta resolución de una tabla o figura (D4, PA-004). Guardar el resumen como nota hija del documento en Zotero (CR-001). (supuesto) | Should |
| Extra | Resaltar en pantalla lo que se está leyendo. Exportar el audio a un archivo. (supuesto) | Could |

No se pasa al siguiente hito sin terminar el anterior.

## 5. Fuera de alcance (supuesto, salvo lo marcado)
- Todo lo que hace PHDjournal y aquí no se pidió: búsqueda de novedades, ranking, temas, venues,
  programación diaria, notificaciones, importación de PDF sueltos, exportación a Zotero.
- **Escribir en Zotero**, salvo guardar el resumen como nota hija del documento cuando el investigador
  lo pide (CR-001). Nada existente se edita ni se borra.
- Zotero en la nube: API web de zotero.org y sincronización. (cliente: "debera trabajar con Zotero local")
- Otros formatos: EPUB, capturas HTML, Word.
- Procesar varios documentos a la vez o por lotes. (cliente: "uno a la vez")
- Idiomas de salida distintos del español. (cliente)
- Varios usuarios, cuentas o perfiles. Sistemas distintos de Windows.
- Cambiar PHDjournal: se copia de él, no se modifica. (cliente, D2)

## 6. Restricciones técnicas
- Repositorio propio en `C:\dev\ZoteroReader`. (cliente, D1)
- Base copiada de PHDjournal v1.1.0: Python, PySide6, SDK `anthropic`, PyMuPDF, edge-tts con respaldo
  SAPI5, clave cifrada con DPAPI de Windows. Qué módulos se copian lo decide el SDD. (cliente, D2)
- Zotero se lee por su **API local** en `127.0.0.1:23119`, con Zotero abierto. (cliente, D3)
  El cliente la activó el 2026-11-25 (SRS-01 SUP-002).
- Modelos por la API de Claude, con las páginas enviadas como texto más imagen. (cliente, D4)
- Modelo por defecto `claude-haiku-5-5`, esfuerzo `high`, elegible en Configuración. (cliente, D4 y D7)
- Método de trabajo: STD-00 v1.2 (estándar SDD del taller del propio cliente). (cliente)
- Commits con autor Omar Francisco Velazquez Juarez, sin `Co-Authored-By`. Licencia MIT, como
  PHDjournal. (cliente, regla global; la licencia es supuesto)
- Seguridad: OWASP ASVS 5.0 nivel 1, como base de los NFR. (STD-00 §4)

## 7. Criterio de terminado del proyecto (supuesto)
El hito mínimo está terminado cuando:
- todos los CA Must están en PASS en la BITACORA: los automáticos con la suite de pruebas y los
  `[manual]` verificados por el cliente escuchando un documento real de su biblioteca;
- la revisión de seguridad está hecha y registrada;
- el tablero de madurez de la BITACORA está al día;
- cada tarea `T-nn` está en su propio commit, que cita sus IDs.

---
<sub>Formato: STD-00 v1.2 · © 2026 Omar Francisco Velazquez Juarez · CC BY 4.0</sub>
