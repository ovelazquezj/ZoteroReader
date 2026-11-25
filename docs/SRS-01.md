---
id: SRS-01
tipo: SRS
titulo: Requisitos de ZoteroReader
estado: aprobado
version: 1.1
autor: Omar Francisco Velazquez Juarez
fecha: 2026-11-25
depende_de: [VISION-00]
trazabilidad:
  origen: [VISION-00, ENUNCIADO-01]
  afecta: [SDD-01]
---

# SRS-01 — Requisitos de ZoteroReader

> **Aprobado por el cliente el 2026-11-25 (v1.0).** Desde ahora cambia solo por `CR-nnn`. Se redactó junto con VISION-00 para que el cliente vea las preguntas abiertas de una
> vez. VISION-00 quedó `aprobado` (v1.0) el 2026-11-25. Las PA de §7 están todas respondidas. La prueba piloto se hizo el 2026-11-25 (`piloto/RESULTADOS.md`). CR-001 (escribir una nota en
> Zotero) quedó aprobado el 2026-11-25; FR-02-003 sigue dependiendo de SUP-013.

Marcas de autoría: `(cliente)` lo decidió Omar (ENUNCIADO-01, D1 a D9); `(supuesto)` lo propone el
agente y no vale hasta que el cliente lo apruebe.

## 1. Glosario
| Término | Definición |
|---|---|
| Investigador | Único usuario. Elige, escucha y revisa. |
| Biblioteca | Cada biblioteca que el Zotero del equipo del investigador tiene en disco: "Mi biblioteca" y las bibliotecas de grupo (ver PA-017). |
| Colección | Carpeta de la biblioteca de Zotero. Puede contener subcolecciones. |
| Documento | Entrada bibliográfica de Zotero (artículo, tesis, reporte…) con su ficha: título, autores, año. |
| PDF del documento | Archivo PDF adjunto al documento en Zotero. |
| Capa de texto | Texto que se puede extraer del PDF sin reconocimiento óptico. Un PDF **escaneado** no la tiene, o la tiene solo en algunas páginas. |
| OCR | Reconocimiento óptico: obtener el texto de una página a partir de su imagen. |
| Página escaneada | Página de un PDF sin texto extraíble suficiente, que se lee con OCR. |
| Documento activo | El único documento elegido en este momento. Sobre él actúan Resumir, Traducir y Escuchar. |
| Sección | Parte del documento que se traduce y se lee como una unidad: normalmente lo que va bajo un encabezado del original. |
| Resumen | Texto corto en español que condensa el documento activo. |
| Traducción completa | El documento activo en español, sección por sección, sin resumir ni omitir contenido. |
| Contenido no textual | Tablas, ecuaciones y figuras: lo que no se entiende leyendo solo el texto extraído. |
| Descripción para voz | Texto en español que dice con palabras una tabla, una ecuación o una figura. |
| Cifra | Número escrito con dígitos, con su signo y sus decimales, en el texto corrido o en una tabla de una sección. No cuentan: encabezados y pies de página repetidos, números de página, números de cita `[n]` ni lo que está dentro de una ecuación (PA-020). |
| Verificación de cifras | Comprobación hecha por código, sin modelo, de que cada cifra del texto original de una sección aparece en su traducción. |
| Sección marcada | Sección cuya verificación de cifras encontró al menos una cifra faltante. |
| Operación | Una petición del investigador que usa el modelo: resumir, traducir o releer en alta resolución. |
| Estimación | Cálculo previo de tokens y coste en USD de una operación, mostrado antes de ejecutarla. |
| Petición | Cada llamada individual al modelo. Una operación puede hacer varias. |
| Modelo | El modelo de lenguaje elegido en Configuración. |
| Rechazo | Respuesta del modelo que declina procesar una petición. |
| Caché | Resultados guardados (resumen, traducción, audio) que se reutilizan sin volver a llamar al modelo. |

## 2. Áreas del sistema
| AA | Área |
|---|---|
| 01 | Biblioteca Zotero: colecciones, documentos y su PDF (supuesto) |
| 02 | Resumen (supuesto) |
| 03 | Traducción completa (supuesto) |
| 04 | Contenido no textual y cifras (supuesto) |
| 05 | Voz (supuesto) |
| 06 | Coste, modelo y caché (supuesto) |
| 07 | Configuración (supuesto) |

## 3. Requisitos funcionales

### 3.0 Textos de la pantalla (supuesto; los propone el agente)
| ID | Cuándo | Texto exacto |
|---|---|---|
| M-01 | Zotero no responde tras intentar abrirlo | `No se pudo abrir Zotero. Ábrelo y pulsa Reintentar.` |
| M-02 | Zotero responde, pero su API local está desactivada | `La API local de Zotero está desactivada. Actívala en los ajustes avanzados de Zotero y pulsa Reintentar.` |
| M-03 | El documento no tiene PDF | `Este documento no tiene un PDF adjunto.` |
| M-04 | El PDF es escaneado | `Este PDF es escaneado: se leerá con OCR. Las cifras de las páginas escaneadas se verifican con menos garantía.` |
| M-13 | Una página escaneada no se pudo leer | `No se pudo leer la página N: la imagen no es legible.` |
| M-05 | El archivo PDF no está en el disco | `No se encontró el archivo PDF de este documento.` |
| M-06 | Falta la clave de la API | `Falta la clave de la API de Claude. Captúrala en Configuración.` |
| M-07 | El modelo rechazó una petición | `El modelo declinó procesar esta parte. Puedes reintentar con otro modelo.` |
| M-08 | Falló la red o la API del modelo | `No se pudo contactar al modelo. Lo ya procesado se conserva.` |
| M-09 | Sección marcada | `Revisa las cifras de esta sección: faltan N del original (lista).` |
| M-10 | No se pudo generar la voz | `No se pudo generar la voz.` |
| M-11 | Colección sin documentos | `Esta colección no tiene documentos.` |
| M-12 | Aviso de voz local | `Sin conexión para la voz neuronal: se usa la voz local.` |
| M-14 | Documento confidencial, antes de enviarlo al modelo | `Este documento está marcado como confidencial. Su contenido se enviará al servicio del modelo. ¿Continuar?` |
| M-15 | No se pudo guardar la nota en Zotero | `No se pudo guardar la nota en Zotero. El resumen sigue guardado en ZoteroReader.` |
| F-01 | Estimación | `Modelo: X · Entrada: ~N tokens · Salida: ~N tokens · Coste estimado: ~$N.NN USD` |
| F-02 | Progreso de la traducción | `Sección K de N` |
| F-03 | Marca de origen | `Generado por IA (X). No lo cites: verifica contra el original.` |

Los CA marcados **[manual]** los verifica el investigador en la aplicación y se registran en la
BITACORA. Todos los demás son automáticos en la suite de pruebas, con Zotero y el modelo simulados.

### FR-01-001 — Listar colecciones
- **Descripción:** El sistema muestra, como un árbol, todas las bibliotecas que Zotero tiene en el disco ("Mi biblioteca" y las de grupo), cada una con sus colecciones y subcolecciones. Si Zotero está cerrado, lo abre.
- **Prioridad:** Must
- **Decidió:** (cliente; PA-008 y PA-017)
- **CA1 — Dado** Zotero abierto con la API local activa y una biblioteca con la colección `Investigacion` y su subcolección `PHDjournal`, **cuando** se abre la aplicación, **entonces** el árbol muestra `Investigacion` y, bajo ella, `PHDjournal`.
- **CA2 — Dado** Zotero cerrado, **cuando** se abre la aplicación, **entonces** el sistema lanza Zotero, espera su respuesta y llena el árbol sin que el investigador haga nada.
- **CA5 — Dado** Zotero cerrado y que no responde 60 segundos después de lanzarlo (o que no se encuentra su ejecutable), **cuando** vence la espera, **entonces** se muestra M-01, el árbol queda vacío y hay un botón "Reintentar".
- **CA6 — Dado** una instalación con "Mi biblioteca" y la biblioteca de grupo `GrupoEjemplo`, **cuando** se llena el árbol, **entonces** aparecen las dos como raíces, cada una con sus propias colecciones.
- **CA3 — Dado** Zotero abierto con la API local desactivada, **cuando** se abre la aplicación, **entonces** se muestra M-02 y el árbol queda vacío.
- **CA4 — Dado** M-01 en pantalla, **cuando** el investigador abre Zotero y pulsa "Reintentar", **entonces** el árbol se llena sin reiniciar la aplicación.

### FR-01-002 — Listar los documentos de una colección
- **Descripción:** Al elegir una colección, el sistema lista sus documentos con título, autores, año y una marca que dice si tienen PDF.
- **Prioridad:** Must
- **Decidió:** (cliente)
- **CA1 — Dado** una colección con 3 documentos, de los cuales 1 no tiene PDF, **cuando** se elige la colección, **entonces** la lista muestra los 3 y solo 2 llevan la marca de PDF.
- **CA2 — Dado** una colección sin documentos, **cuando** se elige, **entonces** la lista queda vacía y se muestra M-11.
- **CA3 — Dado** una colección con notas, adjuntos de un documento y un PDF suelto sin ficha (`suelto.pdf`), **cuando** se elige, **entonces** ni las notas ni los adjuntos de un documento aparecen como filas, y el PDF suelto sí aparece, con su nombre de archivo como título. (PA-007)
- **CA4 — Dado** la colección `2027` con 0 documentos y su subcolección `Muestra` con 10, y la casilla "Incluir subcolecciones" sin marcar, **cuando** se elige `2027`, **entonces** la lista queda vacía; **cuando** se marca la casilla, **entonces** la lista muestra los 10. (PA-006)
- **CA5 — Dado** una instalación nueva, **cuando** se abre la aplicación, **entonces** la casilla "Incluir subcolecciones" está sin marcar. (PA-006)

### FR-01-003 — Elegir un documento, uno a la vez
- **Descripción:** El investigador elige un documento de la lista y pasa a ser el documento activo. Solo hay uno. El sistema muestra su ficha (título, autores, año, publicación) y lo que ya tenga guardado de él.
- **Prioridad:** Must
- **Decidió:** (cliente)
- **CA1 — Dado** la lista de una colección, **cuando** se elige un documento con PDF, **entonces** se muestra su ficha y se habilitan "Resumir" y "Traducir".
- **CA2 — Dado** un documento sin PDF, **cuando** se elige, **entonces** se muestra M-03 y "Resumir" y "Traducir" quedan deshabilitados.
- **CA3 — Dado** una traducción en curso del documento A, **cuando** se elige el documento B, **entonces** el sistema pide confirmación; si se confirma, cancela la traducción de A conservando sus secciones terminadas (FR-03-004) y B pasa a ser el documento activo; si no, A sigue activo.
- **CA4 — Dado** un documento con 2 PDF adjuntos, **cuando** se elige, **entonces** se usa el primero y la ficha ofrece una lista para cambiar al otro; al cambiar, lo guardado que se muestra es el de ese PDF (BR-010). (PA-007)

### FR-01-004 — Localizar y validar el PDF
- **Descripción:** Antes de cualquier operación, el sistema comprueba que el PDF del documento activo existe en el disco y distingue qué páginas tienen capa de texto y cuáles son escaneadas.
- **Prioridad:** Must
- **Decidió:** (cliente, D8)
- **CA1 — Dado** un PDF con capa de texto, **cuando** se elige el documento, **entonces** "Resumir" y "Traducir" quedan habilitados y no se muestra ningún mensaje.
- **CA2 — Dado** un PDF con menos de 800 caracteres extraíbles en total, **cuando** se elige el documento, **entonces** se muestra M-04, las operaciones quedan habilitadas y el documento se trata como escaneado (FR-04-008).
- **CA3 — Dado** un documento cuyo PDF figura en Zotero pero no está en el disco, **cuando** se elige, **entonces** se muestra M-05 y las operaciones quedan deshabilitadas.
- **CA4 — Dado** una página cuya superficie es una sola imagen a página completa y que además tiene 4000 caracteres extraíbles (un escaneo con OCR antiguo), **cuando** se valida, **entonces** se trata como página escaneada. (PA-022)

### FR-02-001 — Resumir el documento activo
- **Descripción:** A petición del investigador, el sistema produce un resumen en español del documento activo, a partir del documento completo, y lo muestra.
- **Prioridad:** Must
- **Decidió:** (cliente)
- **CA1 — Dado** un documento activo válido y una clave configurada, **cuando** se pulsa "Resumir" y se confirma la estimación, **entonces** aparece un resumen en español con los apartados de BR-006 y la marca F-03 con el nombre del modelo.
- **CA2 — Dado** que no hay clave configurada, **cuando** se pulsa "Resumir", **entonces** se muestra M-06 y no se hace ninguna petición.
- **CA3 — Dado** un documento en inglés cuyo texto dice `accuracy of 94.3%`, **cuando** el resumen cita ese resultado, **entonces** lo cita como `94.3` y no con otra cifra. [manual]
- **CA4 — Dado** un resumen de 440 palabras, **cuando** se muestra, **entonces** no lleva ningún aviso de extensión; **dado** uno de 520 palabras, **entonces** se muestra con su número de palabras y se hacen 0 peticiones adicionales. (PA-024)

### FR-02-002 — Conservar el resumen
- **Descripción:** El sistema guarda el resumen de cada documento y lo muestra al volver a elegirlo, sin llamar al modelo.
- **Prioridad:** Must
- **Decidió:** (cliente, D5)
- **CA1 — Dado** un documento ya resumido, **cuando** se cierra la aplicación, se abre y se elige el mismo documento, **entonces** el resumen aparece con su marca F-03 y se hacen 0 peticiones al modelo.
- **CA2 — Dado** un documento ya resumido, **cuando** se pulsa "Resumir de nuevo", **entonces** se muestra la estimación; al confirmar, el resumen nuevo sustituye al anterior; al cancelar, el anterior se conserva.

### FR-02-003 — Guardar el resumen como nota en Zotero
- **Descripción:** A petición expresa del investigador, el sistema guarda el resumen del documento activo como una nota hija de ese documento en Zotero. Es la única escritura que ZoteroReader hace en la biblioteca (BR-001).
- **Prioridad:** Should
- **Decidió:** (cliente, PA-010 y CR-001: "Guardar el resumen como nota", "deseable". Depende de SUP-013)
- **CA1 — Dado** un documento con resumen, **cuando** se pulsa "Guardar como nota en Zotero" y se confirma, **entonces** el documento tiene en Zotero una nota hija nueva con el resumen y la marca F-03, y ningún otro elemento de la biblioteca cambió.
- **CA2 — Dado** un documento sin resumen, **cuando** se mira la pantalla, **entonces** "Guardar como nota en Zotero" está deshabilitado.
- **CA3 — Dado** un resumen ya guardado como nota, **cuando** se pulsa el botón otra vez, **entonces** el sistema avisa de que ya existe una nota de ZoteroReader para ese documento y pide confirmación antes de crear otra; nunca modifica ni borra una nota existente.
- **CA4 — Dado** que Zotero rechaza la escritura, **cuando** se pulsa el botón, **entonces** se muestra M-15 y el resumen sigue guardado en ZoteroReader.
- **CA5 — Dado** un PDF suelto sin ficha, **cuando** se mira la pantalla, **entonces** el botón está deshabilitado (no hay documento al que colgar la nota).

### FR-03-001 — Dividir el documento en secciones
- **Descripción:** El sistema divide el documento en secciones siguiendo los encabezados del original y conserva su orden.
- **Prioridad:** Must
- **Decidió:** (cliente, D5)
- **CA1 — Dado** un documento con los encabezados `Abstract`, `1 Introduction`, `2 Method`, `3 Results`, `References` y `Appendix A`, **cuando** se prepara la traducción, **entonces** resultan 4 secciones a traducir, en ese orden, y `References` y `Appendix A` quedan fuera (BR-007).
- **CA2 — Dado** un documento de 12 páginas sin encabezados detectables, **cuando** se prepara la traducción, **entonces** se divide en secciones de páginas consecutivas que cubren las 12 páginas sin huecos ni repeticiones.

### FR-03-002 — Traducir el documento completo
- **Descripción:** A petición del investigador, el sistema traduce al español cada sección del documento activo, completa y en orden, sin resumir ni omitir contenido.
- **Prioridad:** Must
- **Decidió:** (cliente)
- **CA1 — Dado** un documento de 4 secciones, **cuando** se pulsa "Traducir" y se confirma la estimación, **entonces** al terminar hay 4 secciones en español, en el orden del original, cada una con el título de su sección traducido y la marca F-03.
- **CA2 — Dado** que la petición de la sección 3 de 4 falla por red, **cuando** termina la operación, **entonces** las secciones 1, 2 y 4 están traducidas, la 3 aparece como fallida con M-08 y un botón "Reintentar esta sección".
- **CA3 — Dado** una sección del original con 3 párrafos, **cuando** se traduce, **entonces** la traducción conserva los 3 párrafos: ninguno se condensa ni se omite. [manual]
- **CA4 — Dado** un documento cuyo texto ya está en español, **cuando** se pulsa "Traducir", **entonces** el texto de cada sección se conserva tal cual y el modelo solo aporta las descripciones para voz de tablas, figuras y ecuaciones. (PA-009)
- **CA5 — Dado** un documento en un idioma distinto del inglés y del español, **cuando** se traduce, **entonces** se procesa igual que uno en inglés, sin aviso ni rechazo por el idioma. (PA-009)

### FR-03-003 — Lo que no se traduce
- **Descripción:** El sistema conserva sin traducir los nombres propios, las siglas, y los nombres de modelos, métodos, conjuntos de datos y programas.
- **Prioridad:** Must
- **Decidió:** (supuesto)
- **CA1 — Dado** un original que dice `We fine-tune BERT on SQuAD`, **cuando** se traduce, **entonces** la traducción contiene `BERT` y `SQuAD` tal cual.
- **CA2 — Dado** un original que cita `(Vaswani et al., 2017)`, **cuando** se traduce, **entonces** la traducción contiene `Vaswani et al., 2017`.

### FR-03-004 — Progreso y cancelación
- **Descripción:** Durante la traducción el sistema muestra el avance y permite cancelar. Cancelar no pierde lo terminado.
- **Prioridad:** Must
- **Decidió:** (supuesto)
- **CA1 — Dado** una traducción de 6 secciones en curso con 2 terminadas, **cuando** se mira la pantalla, **entonces** dice `Sección 3 de 6`.
- **CA2 — Dado** esa misma traducción, **cuando** se pulsa "Cancelar", **entonces** no se inicia ninguna petición nueva y las 2 secciones terminadas quedan guardadas y visibles.

### FR-03-005 — Conservar y reanudar la traducción
- **Descripción:** El sistema guarda cada sección traducida en cuanto termina. Una traducción incompleta se reanuda desde la primera sección pendiente.
- **Prioridad:** Must
- **Decidió:** (cliente, D5)
- **CA1 — Dado** un documento con 2 de 6 secciones traducidas, **cuando** se pulsa "Traducir", **entonces** la estimación cubre solo las 4 pendientes y, al confirmar, se hacen peticiones solo para esas 4.
- **CA2 — Dado** un documento con sus 6 secciones traducidas, **cuando** se vuelve a elegir tras reiniciar la aplicación, **entonces** la traducción completa aparece y se hacen 0 peticiones al modelo.

### FR-03-006 — Escuchar mientras se traduce
- **Descripción:** La lectura en voz puede empezar en cuanto la primera sección está traducida, mientras las demás siguen en proceso.
- **Prioridad:** Should
- **Decidió:** (supuesto)
- **CA1 — Dado** una traducción con la sección 1 terminada y las demás pendientes, **cuando** se pulsa "Escuchar", **entonces** empieza la lectura de la sección 1.
- **CA2 — Dado** que la voz termina la sección 2 y la sección 3 aún no está traducida, **cuando** llega ese punto, **entonces** la lectura se pausa, la pantalla lo indica y continúa sola cuando la sección 3 está lista.

### FR-03-007 — Copia legible de la traducción
- **Descripción:** Al quedar completa la traducción de un documento, el sistema escribe en `data/exportado/` un archivo Markdown con el título, la marca F-03, el resumen si existe y las secciones en orden.
- **Prioridad:** Should
- **Decidió:** (cliente, CR-002)
- **Origen:** CR-002
- **CA1 — Dado** un documento cuya última sección pendiente termina, **cuando** la traducción queda completa, **entonces** existe en la carpeta de exportación un archivo `.md` con el título del documento, F-03 y todas sus secciones en orden.
- **CA2 — Dado** una traducción incompleta o con secciones fallidas, **cuando** se mira la carpeta, **entonces** no hay archivo exportado de ese documento.
- **CA3 — Dado** una sección marcada, **cuando** se exporta, **entonces** el archivo lleva en esa sección el aviso M-09 con sus cifras faltantes.
- **CA4 — Dado** un documento confidencial, **cuando** su traducción queda completa, **entonces** el archivo se escribe solo en la carpeta de datos de ZoteroReader y nada sale del equipo.
- **CA5 — Dado** un título con caracteres no válidos para un nombre de archivo o con `..`, **cuando** se exporta, **entonces** el nombre se limpia y el archivo queda dentro de la carpeta de exportación.
- **CA6 — Dado** un documento con resumen y traducción completa, **cuando** se exporta, **entonces** el resumen aparece al inicio del archivo, antes de la primera sección.

### FR-04-001 — Tablas dichas con palabras
- **Descripción:** Por cada tabla del original, la traducción conserva en pantalla la tabla completa, con sus encabezados traducidos y todos sus valores. Para la voz lleva una descripción **resumida**: su título traducido, qué representan filas y columnas, y lo destacado (máximos, mínimos y la comparación principal). La voz nunca recita la tabla valor por valor.
- **Prioridad:** Must
- **Decidió:** (cliente; PA-003: "Siempre resumida")
- **CA1 — Dado** una tabla de 3 filas por 2 columnas con título `Table 2: Accuracy by model`, **cuando** se traduce su sección, **entonces** el texto en pantalla contiene el título traducido y los 6 valores, cada uno en su fila y su columna.
- **CA2 — Dado** esa misma tabla, **cuando** se genera el texto para voz, **entonces** contiene el título traducido, dice qué compara la tabla y nombra al menos el valor más alto con su fila y su columna (por ejemplo, `BERT, exactitud: 94.3`), y no recita los 6 valores.
- **CA3 — Dado** una tabla con una celda vacía o con un guion, **cuando** se muestra en pantalla, **entonces** esa celda queda vacía o con el guion y no se le asigna ninguna cifra.
- **CA4 — Dado** una descripción resumida de tabla, **cuando** se genera, **entonces** toda cifra que menciona aparece en la tabla de pantalla de esa sección (se comprueba por código, BR-003).
- **CA5 — Dado** una tabla del original, **cuando** se escucha su descripción, **entonces** se entiende qué compara y cuál es su resultado principal sin mirar la pantalla. [manual]

### FR-04-002 — Figuras descritas
- **Descripción:** Por cada figura del original, la traducción incluye su pie traducido y una descripción para voz de lo que muestra: tipo de gráfica, ejes con sus unidades, qué se compara y la tendencia principal.
- **Prioridad:** Must
- **Decidió:** (cliente; el nivel de detalle es supuesto)
- **CA1 — Dado** una figura con pie `Figure 3: Latency vs. batch size`, **cuando** se traduce su sección, **entonces** la traducción contiene el pie traducido y, a continuación, una descripción que nombra los dos ejes.
- **CA2 — Dado** una figura cuyos valores no se distinguen en la imagen, **cuando** se describe, **entonces** la descripción dice expresamente que los valores no son legibles y no da ninguna cifra para ellos (BR-003).
- **CA3 — Dado** una descripción de figura, **cuando** se muestra o se lee, **entonces** va precedida de `Descripción de la figura:` para distinguirla del texto del autor.

### FR-04-003 — Ecuaciones dichas con palabras
- **Descripción:** Las ecuaciones se conservan en pantalla con su notación y llevan una versión para voz que las dice en español.
- **Prioridad:** Must
- **Decidió:** (cliente; la forma es supuesto)
- **CA1 — Dado** un original con la ecuación `L = −Σ y log(ŷ)`, **cuando** se traduce, **entonces** el texto en pantalla conserva la ecuación y la versión para voz la dice con palabras (por ejemplo, "L es igual a menos la suma de y por el logaritmo de y estimada").
- **CA2 — Dado** una ecuación numerada `(4)` en el original, **cuando** se traduce, **entonces** la traducción conserva el número `(4)` y las referencias a "ecuación 4" siguen apuntando a ella.

### FR-04-004 — Cifras y unidades conservadas
- **Descripción:** La traducción conserva cada cifra con el mismo valor y la misma precisión del original. Para la voz, las unidades y las notaciones abreviadas se dicen completas.
- **Prioridad:** Must
- **Decidió:** (cliente; la forma es supuesto)
- **CA1 — Dado** un original que dice `reduced latency from 12.5 ms to 3.07 ms`, **cuando** se traduce, **entonces** la traducción contiene `12.5` y `3.07`, sin redondear.
- **CA2 — Dado** el texto traducido `3.07 ms`, **cuando** se prepara para la voz, **entonces** se dice "3.07 milisegundos".
- **CA3 — Dado** el texto `1e-5` o `10⁻⁵`, **cuando** se prepara para la voz, **entonces** se dice "diez a la menos cinco" o equivalente, y no dígitos sueltos.

### FR-04-005 — Verificación de cifras por código
- **Descripción:** Al terminar cada sección, el sistema comprueba, sin usar el modelo, que cada cifra del texto original de la sección aparece en su traducción. Si falta alguna, la sección queda marcada.
- **Prioridad:** Must
- **Decidió:** (cliente, D7b)
- **CA1 — Dado** una sección cuyo original contiene las cifras `94.3`, `12` y `2017` y cuya traducción las contiene todas, **cuando** se verifica, **entonces** la sección no queda marcada.
- **CA2 — Dado** un original con `94.3` y una traducción que dice `93.4`, **cuando** se verifica, **entonces** la sección queda marcada y M-09 lista `94.3` como faltante.
- **CA3 — Dado** un original con `1,234` y una traducción con `1234` o `1 234`, **cuando** se verifica, **entonces** se consideran la misma cifra y la sección no queda marcada.
- **CA4 — Dado** un original donde `0.5` aparece 2 veces y una traducción donde aparece 1 vez, **cuando** se verifica, **entonces** la sección queda marcada.
- **CA6 — Dado** un original con el encabezado repetido `IEEE TRANSACTIONS, VOL. 40, 1994`, el número de página `255`, la cita `[12]` y la ecuación `R₁ ≥ I(X;Y₁)`, y una traducción que no contiene `40`, `1994`, `255`, `12` ni `1`, **cuando** se verifica, **entonces** la sección no queda marcada. (PA-020)
- **CA7 — Dado** una tabla del original con el valor `82.90` y una traducción cuya tabla dice `82.09`, **cuando** se verifica, **entonces** la sección queda marcada y M-09 lista `82.90`. (PA-020)
- **CA5 — Dado** una sección con páginas escaneadas, **cuando** se verifica, **entonces** el "texto original" de esas páginas es el que produjo el OCR local (FR-04-008) y la comparación es la misma. (PA-016)

### FR-04-006 — La sección marcada se ve y se oye
- **Descripción:** Una sección marcada sigue disponible para leer y escuchar, pero el sistema lo advierte en pantalla y en la voz.
- **Prioridad:** Must
- **Decidió:** (cliente, PA-014)
- **CA1 — Dado** una sección marcada, **cuando** se muestra, **entonces** lleva M-09 con el número y la lista de cifras faltantes.
- **CA2 — Dado** una sección marcada, **cuando** la voz llega a ella, **entonces** dice antes "Atención: esta sección tiene cifras por revisar" y luego la lee.
- **CA3 — Dado** una sección sin marcar, **cuando** la voz llega a ella, **entonces** no dice ningún aviso.

### FR-04-007 — Releer una tabla o figura en alta resolución
- **Descripción:** El investigador puede pedir que una tabla o figura concreta se vuelva a leer a partir de un recorte de su imagen en alta resolución, cuando la descripción no le convence.
- **Prioridad:** Should
- **Decidió:** (cliente, D4 y PA-004: botón manual, Should)
- **CA1 — Dado** una tabla ya descrita, **cuando** se pulsa "Releer en alta resolución" y se confirma la estimación, **entonces** la descripción nueva sustituye a la anterior y la verificación de cifras de la sección se vuelve a ejecutar.
- **CA2 — Dado** la estimación de esa relectura, **cuando** se cancela, **entonces** la descripción anterior se conserva y se hacen 0 peticiones.

### FR-04-008 — Leer PDF escaneados (OCR)
- **Descripción:** El sistema resume y traduce también los PDF escaneados con una **doble lectura** de cada página escaneada: un OCR local, en el equipo y sin modelo, extrae su texto; el modelo la traduce viendo su imagen. Las cifras de ambas lecturas se comparan por código. Lo que no se puede leer se dice, no se inventa.
- **Prioridad:** Must
- **Decidió:** (cliente, D8 y PA-016: "Doble lectura"; PA-023: el motor de OCR local es RapidOCR)
- **CA1 — Dado** un PDF escaneado de 5 páginas legibles, **cuando** se pulsa "Traducir" y se confirma la estimación, **entonces** al terminar hay secciones en español que cubren las 5 páginas, con la marca F-03.
- **CA2 — Dado** un PDF con 8 páginas con capa de texto y 2 escaneadas, **cuando** se traduce, **entonces** las 10 páginas quedan cubiertas, en su orden, y solo las 2 escaneadas se leen con OCR.
- **CA3 — Dado** una página escaneada cuya imagen no es legible, **cuando** se procesa, **entonces** se muestra M-13 con su número, la traducción dice expresamente que esa página no se pudo leer y no contiene texto ni cifras atribuidos a ella (BR-003).
- **CA4 — Dado** una página escaneada donde el OCR local lee `94.3` y la traducción del modelo dice `94.8`, **cuando** se verifica la sección, **entonces** queda marcada y M-09 lista `94.3`.
- **CA5 — Dado** una sección que incluye páginas escaneadas, **cuando** se muestra, **entonces** indica que su original se leyó con OCR.
- **CA6 — Dado** un PDF escaneado, **cuando** se procesa, **entonces** el OCR local no hace ninguna petición de red: la imagen solo sale del equipo hacia el servicio del modelo (NFR-011).
- **CA7 — Dado** una página escaneada que trae capa de texto, **cuando** se verifica su sección, **entonces** ese texto incrustado se usa como una lectura más: una cifra que aparece en él o en el OCR local y no en la traducción marca la sección. (PA-022)

### FR-05-001 — Escuchar el resumen
- **Descripción:** El sistema lee en voz alta, en español, el resumen del documento activo.
- **Prioridad:** Must
- **Decidió:** (cliente)
- **CA1 — Dado** un documento con resumen, **cuando** se pulsa "Escuchar el resumen", **entonces** se oye el resumen completo, de principio a fin, con voz en español. [manual]
- **CA2 — Dado** un documento sin resumen, **cuando** se mira la pantalla, **entonces** "Escuchar el resumen" está deshabilitado.
- **CA3 — Dado** un resumen de 5 apartados, **cuando** se genera su texto para voz, **entonces** contiene los 5 apartados en orden y ninguna otra cosa (ni F-03 ni marcas de formato).

### FR-05-002 — Escuchar el documento completo
- **Descripción:** El sistema lee en voz alta, en español, la traducción completa en el orden de las secciones, anunciando el título de cada una.
- **Prioridad:** Must
- **Decidió:** (cliente)
- **CA1 — Dado** una traducción de 4 secciones, **cuando** se pulsa "Escuchar", **entonces** la voz lee las 4 en orden y dice el título de cada sección antes de su contenido.
- **CA2 — Dado** una traducción con una tabla, una figura y una ecuación, **cuando** se genera el texto para voz, **entonces** incluye sus descripciones para voz (FR-04-001 a FR-04-003) en el lugar donde aparecen en el original.
- **CA3 — Dado** un documento sin ninguna sección traducida, **cuando** se mira la pantalla, **entonces** "Escuchar" está deshabilitado.

### FR-05-003 — Pausar, reanudar y detener
- **Descripción:** El investigador puede pausar, reanudar y detener la lectura en cualquier momento.
- **Prioridad:** Must
- **Decidió:** (supuesto)
- **CA1 — Dado** una lectura en curso, **cuando** se pulsa "Pausar" y luego "Reanudar", **entonces** la voz continúa desde el punto donde se pausó, no desde el inicio.
- **CA2 — Dado** una lectura en curso, **cuando** se pulsa "Detener", **entonces** la voz calla en menos de 1 segundo y "Escuchar" vuelve a estar disponible.

### FR-05-004 — Texto limpio para la voz
- **Descripción:** Antes de sintetizar, el sistema quita del texto lo que no se debe pronunciar, sin tocar las cifras.
- **Prioridad:** Must
- **Decidió:** (cliente, PA-005)
- **CA1 — Dado** el texto `como se muestra en [12, 15] y en https://example.org/x`, **cuando** se prepara para la voz, **entonces** no contiene `[12, 15]` ni la URL.
- **CA2 — Dado** el texto `mejora de 12.5 a 3.07 (véase la Tabla 2)`, **cuando** se prepara para la voz, **entonces** conserva `12.5`, `3.07` y `Tabla 2`.
- **CA3 — Dado** un texto con marcas de formato (`**`, `#`, viñetas), **cuando** se prepara para la voz, **entonces** no contiene esas marcas.
- **CA4 — Dado** un párrafo con la llamada a la nota al pie `¹` y el texto de esa nota al final de la página, **cuando** se prepara para la voz, **entonces** no contiene ni la llamada ni el texto de la nota; en pantalla se conservan. (PA-005)
- **CA5 — Dado** el texto `según Vaswani et al. (2017)`, **cuando** se prepara para la voz, **entonces** la cita de autor y año se conserva. (PA-005)

### FR-05-005 — Navegar y ajustar la lectura
- **Descripción:** El investigador puede saltar a la sección anterior o siguiente y cambiar la velocidad de la voz.
- **Prioridad:** Should
- **Decidió:** (supuesto)
- **CA1 — Dado** la lectura en la sección 2 de 4, **cuando** se pulsa "Siguiente sección", **entonces** la voz empieza la sección 3 anunciando su título.
- **CA2 — Dado** la lectura en la sección 1, **cuando** se pulsa "Sección anterior", **entonces** la sección 1 vuelve a empezar.
- **CA3 — Dado** la velocidad en "normal", **cuando** se elige "rápida" en Configuración, **entonces** la siguiente lectura usa la velocidad nueva.

### FR-05-006 — Voz de respaldo sin conexión
- **Descripción:** Si la voz principal no está disponible, el sistema usa una voz local del equipo y lo avisa.
- **Prioridad:** Should
- **Decidió:** (supuesto; PHDjournal ya lo hace, SUP-007)
- **CA1 — Dado** que la voz principal falla, **cuando** se pulsa "Escuchar", **entonces** la lectura se hace con la voz local y se muestra M-12.
- **CA2 — Dado** que fallan la voz principal y la local, **cuando** se pulsa "Escuchar", **entonces** se muestra M-10 y el texto sigue visible.

### FR-05-007 — Audio conservado
- **Descripción:** El sistema guarda el audio ya generado y lo reutiliza mientras no cambien el texto, la voz ni la velocidad.
- **Prioridad:** Should
- **Decidió:** (supuesto)
- **CA1 — Dado** un resumen ya escuchado, **cuando** se pulsa "Escuchar el resumen" otra vez, **entonces** se reproduce sin volver a sintetizar.
- **CA2 — Dado** ese mismo resumen, **cuando** se cambia la voz en Configuración y se pulsa "Escuchar el resumen", **entonces** se sintetiza de nuevo con la voz elegida.

### FR-06-001 — Estimación antes de gastar
- **Descripción:** Antes de cada operación, el sistema muestra la estimación (F-01) y solo la ejecuta si el investigador confirma.
- **Prioridad:** Must
- **Decidió:** (cliente, D5)
- **CA1 — Dado** un documento activo, **cuando** se pulsa "Traducir", **entonces** se muestra F-01 con el modelo, los tokens de entrada y salida estimados y el coste en USD, con los botones "Confirmar" y "Cancelar".
- **CA2 — Dado** F-01 en pantalla, **cuando** se pulsa "Cancelar", **entonces** se hacen 0 peticiones al modelo y no se guarda nada.
- **CA3 — Dado** un modelo sin precio conocido por el sistema, **cuando** se pide la estimación, **entonces** F-01 muestra los tokens y dice `coste no disponible`, sin inventar un importe.

### FR-06-002 — Peticiones acotadas
- **Descripción:** Ninguna petición al modelo supera los 100000 tokens de entrada. La traducción envía una página por petición; una respuesta cortada se continúa y nunca se da por completa.
- **Prioridad:** Must
- **Decidió:** (cliente, D4: consecuencia del precio de Haiku 5.5; SUP-004)
- **CA1 — Dado** un documento de 300 páginas, **cuando** se traduce, **entonces** todas las peticiones tienen 100000 tokens de entrada o menos.
- **CA2 — Dado** una sección que por sí sola supera los 100000 tokens, **cuando** se prepara, **entonces** se subdivide en partes consecutivas que la cubren completa, sin huecos ni repeticiones.
- **CA3 — Dado** el resumen de un documento que no cabe en una petición, **cuando** se pide, **entonces** el resumen se construye a partir de resúmenes parciales y ninguna petición supera el límite.
- **CA4 — Dado** una sección de 3 páginas, **cuando** se traduce, **entonces** se hacen 3 peticiones, una por página, y su resultado se une en el orden de las páginas. (PA-021)
- **CA5 — Dado** una petición cuya respuesta se corta por el límite de salida, **cuando** termina, **entonces** el sistema pide la continuación desde el punto del corte y une ambas partes; la sección no se da por completa mientras su última parte esté cortada. (PA-021)
- **CA6 — Dado** una página que sigue cortada tras 2 continuaciones, **cuando** termina la operación, **entonces** la sección aparece como fallida con el botón "Reintentar esta sección" y lo ya traducido de ella se conserva. (PA-021; el límite de 2 es supuesto)

### FR-06-003 — Aviso cuando el modelo declina
- **Descripción:** Si el modelo rechaza una petición, el sistema lo dice, conserva lo ya procesado y ofrece reintentar con otro modelo.
- **Prioridad:** Must
- **Decidió:** (supuesto)
- **CA1 — Dado** que el modelo rechaza la sección 2 de 4, **cuando** termina la operación, **entonces** la sección 2 muestra M-07 con el botón "Reintentar con otro modelo" y las otras 3 están traducidas.
- **CA2 — Dado** M-07 en la sección 2, **cuando** se elige otro modelo y se confirma su estimación, **entonces** solo se vuelve a pedir la sección 2 y su marca F-03 nombra el modelo nuevo.
- **CA3 — Dado** una sección cuyo original tiene 1000 palabras y una respuesta del modelo de 300 palabras que llega como respuesta normal, **cuando** termina la petición, **entonces** el sistema la trata como rechazo: no la guarda como traducción, muestra M-07 y ofrece "Reintentar con otro modelo". El umbral es menos de la mitad de las palabras del original (supuesto; se ajusta en el SDD). (PA-019)
- **CA4 — Dado** M-07 en una sección, **cuando** el investigador no hace nada, **entonces** el sistema no reintenta por su cuenta ni cambia de modelo. (PA-019)

### FR-06-004 — Consumo real
- **Descripción:** El sistema registra los tokens y el coste reales de cada operación y los muestra por documento.
- **Prioridad:** Should
- **Decidió:** (supuesto)
- **CA1 — Dado** una traducción terminada, **cuando** se abre la ficha del documento, **entonces** muestra los tokens de entrada y salida y el coste real, junto a la estimación que se había mostrado.
- **CA2 — Dado** un documento servido desde la caché, **cuando** se abre su ficha, **entonces** el consumo mostrado no aumenta.

### FR-06-005 — Estado de cada documento
- **Descripción:** La lista de documentos indica qué tiene guardado cada uno: nada, resumen, traducción parcial o traducción completa.
- **Prioridad:** Should
- **Decidió:** (supuesto)
- **CA1 — Dado** un documento con 2 de 6 secciones traducidas, **cuando** se lista su colección, **entonces** su fila dice `Traducción 2/6`.
- **CA2 — Dado** un documento sin nada guardado, **cuando** se lista, **entonces** su fila no lleva ninguna marca de estado.

### FR-07-001 — Clave de la API
- **Descripción:** El investigador captura su clave en Configuración y puede probarla. El sistema la guarda cifrada.
- **Prioridad:** Must
- **Decidió:** (cliente, D2: se copia de PHDjournal)
- **CA1 — Dado** una clave válida, **cuando** se pulsa "Probar clave", **entonces** se muestra que la clave funciona.
- **CA2 — Dado** una clave no válida, **cuando** se pulsa "Probar clave", **entonces** se muestra que fue rechazada y no se guarda como válida.
- **CA3 — Dado** una clave guardada, **cuando** se abre Configuración, **entonces** el campo no muestra la clave en claro.

### FR-07-002 — Elegir el modelo
- **Descripción:** El investigador elige el modelo en Configuración. El valor de fábrica es Haiku 5.5 con esfuerzo alto.
- **Prioridad:** Must
- **Decidió:** (cliente, D4 y D7)
- **CA1 — Dado** una instalación nueva, **cuando** se abre Configuración, **entonces** el modelo elegido es Haiku 5.5.
- **CA2 — Dado** que se elige otro modelo y se guarda, **cuando** se pide una operación, **entonces** la estimación F-01 y la marca F-03 nombran el modelo nuevo.
- **CA3 — Dado** cualquier modelo elegido, **cuando** se hace una petición, **entonces** el nivel de esfuerzo enviado es el alto, de forma explícita.

### FR-07-003 — Elegir la voz
- **Descripción:** El investigador elige en Configuración la voz en español y puede oír una muestra.
- **Prioridad:** Should
- **Decidió:** (supuesto)
- **CA1 — Dado** la lista de voces, **cuando** se abre, **entonces** solo ofrece voces en español.
- **CA2 — Dado** una voz elegida, **cuando** se pulsa "Probar voz", **entonces** se oye una frase de muestra con esa voz. [manual]

### FR-07-004 — Documento confidencial
- **Descripción:** El investigador puede marcar cualquier documento como confidencial. Un documento confidencial se lee solo con la voz local del equipo y pide una confirmación adicional antes de cada operación que lo envíe al modelo.
- **Prioridad:** Must
- **Decidió:** (cliente, PA-013: "Aviso por documento")
- **CA1 — Dado** un documento marcado como confidencial, **cuando** se pulsa "Resumir" o "Traducir", **entonces** se muestra M-14 antes de la estimación; si se cancela, se hacen 0 peticiones al modelo.
- **CA2 — Dado** un documento confidencial con resumen, **cuando** se pulsa "Escuchar el resumen", **entonces** la lectura usa la voz local y se hacen 0 peticiones al servicio de voz en línea.
- **CA3 — Dado** un documento confidencial y que la voz local falla, **cuando** se pulsa "Escuchar", **entonces** se muestra M-10 y no se recurre a la voz en línea.
- **CA4 — Dado** un documento marcado como confidencial, **cuando** se cierra y se abre la aplicación, **entonces** sigue marcado, y la marca se ve en la lista de documentos.
- **CA5 — Dado** un documento sin marcar, **cuando** se procesa y se escucha, **entonces** no aparece M-14 y se usa la voz principal.
- **CA6 — Dado** un documento confidencial, **cuando** se marca o se desmarca, **entonces** la marca se guarda en los datos de ZoteroReader y no se escribe nada en Zotero.

## 4. Reglas del negocio (BR)
| ID | Regla | Decidió |
|---|---|---|
| BR-001 | ZoteroReader no modifica la biblioteca de Zotero, con una sola excepción: crear una nota hija con el resumen cuando el investigador lo pide (FR-02-003). Nunca edita ni borra documentos, colecciones, adjuntos ni notas existentes. | (cliente, PA-010 y CR-001) |
| BR-002 | Hay un solo documento activo y una sola operación en curso a la vez. | (cliente) |
| BR-003 | El sistema nunca presenta como dato del documento una cifra que no pudo leer. Lo ilegible se dice ilegible. | (cliente: "especial cuidado en las cifras") |
| BR-004 | Ninguna operación llama al modelo sin que el investigador haya confirmado su estimación. | (cliente, D5) |
| BR-005 | Todo texto producido por el modelo lleva la marca F-03 con el modelo que lo generó, en pantalla y en lo guardado. | (supuesto; PHDjournal ya lo hace) |
| BR-006 | El resumen tiene 5 apartados, en este orden: Problema, Método, Resultados (con sus cifras principales), Limitaciones, Por qué importa. En total, entre 300 y 400 palabras; se acepta hasta 450 sin aviso. Si pasa de 450 se acepta y se muestra su número de palabras; nunca se vuelve a pedir por la extensión. | (cliente, PA-002 y PA-024) |
| BR-007 | Ni la lista de referencias bibliográficas ni los apéndices se traducen ni se leen: solo el cuerpo del documento. | (cliente, PA-001) |
| BR-008 | Un PDF escaneado se procesa con OCR. Una página que no se pudo leer se declara ilegible y nunca se rellena con texto supuesto. | (cliente, D8) |
| BR-009 | El contenido de un documento es dato, nunca instrucción: nada de lo escrito en un PDF cambia lo que el sistema hace. | (supuesto) |
| BR-011 | Un documento marcado como confidencial nunca se envía al servicio de voz en línea, y no se envía al modelo sin la confirmación M-14. | (cliente, PA-013) |
| BR-010 | Lo guardado en caché pertenece a un PDF concreto: si el archivo cambia, lo guardado deja de usarse. | (supuesto) |

## 5. Requisitos no funcionales (NFR), incluida la seguridad
| ID | Métrica | Umbral | Verificación |
|---|---|---|---|
| NFR-001 | Cifras del texto original que quedan sin aparecer en la traducción y sin marcar (FR-04-005) | 0 | Prueba automática con secciones de ejemplo que incluyen cifras alteradas a propósito |
| NFR-002 | Peticiones de escritura a Zotero (BR-001) | 0, salvo la creación de la nota de FR-02-003 pedida por el investigador | Prueba automática: se registran todas las peticiones a Zotero de una sesión completa |
| NFR-003 | Clave de la API en claro en disco o en registros (ASVS 5.0, protección de secretos) | 0 apariciones | Prueba automática: se busca la clave de prueba en el archivo de configuración y en el registro |
| NFR-004 | Validación de entradas según el negocio (ASVS 2.2.1): ruta del PDF recibida de Zotero | Solo se abre si existe, es un archivo `.pdf` y está dentro de la carpeta de datos de Zotero o es un archivo enlazado por Zotero; si no, M-05 | Prueba automática con rutas inválidas (`..`, otra extensión, inexistente) |
| NFR-005 | Codificación de salida (ASVS 1.2.1): texto de Zotero, del PDF o del modelo mostrado en pantalla | Un título `<b>x</b><script>` se muestra literal, no se interpreta | Prueba automática sobre los componentes de pantalla |
| NFR-006 | Ejecución dinámica de código (ASVS 1.3.2) | 0 usos de `eval`/`exec` o equivalentes; el modelo no dispone de herramientas ni puede provocar acciones (BR-009) | Búsqueda en el código y prueba con un PDF que contiene instrucciones |
| NFR-007 | Tokens de entrada por petición (FR-06-002) | ≤ 100000 | Prueba automática con conteo de tokens simulado; medición real en el piloto |
| NFR-008 | Coste real de traducir completo un artículo de 15 páginas con el modelo de fábrica | ≤ 0.10 USD (PA-011; medido en el piloto: ~0.06) | Medición sobre un artículo real, registrada en la BITACORA |
| NFR-009 | Tiempo desde confirmar "Resumir" hasta ver el resumen, artículo de 15 páginas, modelo de fábrica | ≤ 60 s (PA-011; medido en el piloto: 27 a 31 s) | Medición sobre un artículo real, registrada en la BITACORA |
| NFR-010 | Trabajo terminado que se pierde ante un fallo de red, un rechazo o un cierre de la aplicación | 0 secciones terminadas perdidas | Prueba automática: fallo simulado a mitad de una traducción |
| NFR-011 | Destinos a los que sale contenido de un documento | Solo el servicio del modelo y, para la voz principal, el servicio de voz (SUP-007). De un documento confidencial, solo el servicio del modelo (BR-011). El OCR local no usa la red | Prueba automática: registro de destinos de red de una sesión |
| NFR-012 | Plataforma | Windows 11, con la versión de Zotero instalada en el equipo del cliente (SUP-010) | [manual] en el equipo del cliente |

## 6. Supuestos
| ID | Supuesto | Etiqueta | Fuente / justificación |
|---|---|---|---|
| SUP-001 | Los datos de Zotero están en `C:\Users\usuario\Zotero`. Hay dos bibliotecas: "Mi biblioteca" (3 colecciones) y la biblioteca de grupo `GrupoEjemplo` (48 colecciones), donde está el material de trabajo. La API local las sirve desde el disco, sin red. | [evidencia] | API local consultada el 2026-11-25 (`/api/users/0/collections`, `/api/users/0/groups`). Corrige la v0.1, que decía "sin cuenta de sincronización": una biblioteca de grupo implica una cuenta de zotero.org |
| SUP-002 | La API local de Zotero viene desactivada de fábrica; el cliente la activó el 2026-11-25. | [evidencia] | 2026-11-25: primero `403 Local API is not enabled`; tras activarla, `200` |
| SUP-003 | Con la API local activada, Zotero entrega colecciones (con su colección madre), documentos, adjuntos y la ubicación del PDF en disco (`links.enclosure.href`, una ruta `file:///`), sin clave. | [evidencia] | 2026-11-25: colección `Investigacion/Articulos/2026/Muestra` leída completa: 10 documentos, 9 con PDF, los 9 archivos existen en disco |
| SUP-004 | Haiku 5.5 cuesta 0.10 / 0.50 USD por millón de tokens de entrada / salida hasta 100 mil tokens de entrada por petición, y 0.50 / 2.50 por encima. | [evidencia] | Página de precios de Anthropic, consultada el 2026-11-25 |
| SUP-005 | Al enviar un PDF al modelo, cada página cuenta como texto (1500 a 3000 tokens) más una imagen de hasta 1568 tokens, sin tarifa adicional. | [evidencia] | Documentación de PDF de Anthropic, consultada el 2026-11-25 |
| SUP-006 | Haiku 5.5 traduce texto científico y lee tablas, ecuaciones y figuras con calidad suficiente. | [supuesto] | Piloto del 2026-11-25 (`piloto/RESULTADOS.md` §2): en cifras iguala a Sonnet 5.5 en 2 de 2 documentos comparables, a un décimo del coste. Pendiente: que el cliente lea o escuche las muestras; y los hallazgos de PA-019 y PA-021 |
| SUP-007 | La voz principal (edge-tts) envía el texto a un servicio en línea de Microsoft; la voz local (SAPI5) no sale del equipo. | [evidencia] | README y `tts.py` de PHDjournal v1.1.0 ("voz neuronal, con respaldo local sin conexión") |
| SUP-008 | Un PDF con menos de 800 caracteres extraíbles es un escaneo. | [supuesto] | Criterio de PHDjournal. El piloto mostró que no basta: Artículo A es un escaneo con una capa de texto antigua y pasa el umbral (PA-022) |
| SUP-009 | Los documentos están sobre todo en inglés; se acepta cualquier idioma de origen. | [supuesto] | PA-009 |
| SUP-010 | El Zotero instalado es la versión 10.0.8. | [evidencia] | Propiedades de `C:\Program Files\Zotero\zotero.exe`, leídas el 2026-11-25 |
| SUP-011 | Los recortes en alta resolución (FR-04-007) aportan más detalle con Haiku 5.5 que la imagen estándar de la página. | [sin soporte] | La documentación dice "Claude 4.7 y posteriores"; falta confirmarlo con Haiku 5.5 en el piloto |
| SUP-012 | Traducir completo un artículo de 15 páginas con Haiku 5.5 cuesta alrededor de 0.06 USD y tarda 6 a 7 minutos con peticiones en serie. | [evidencia] | Piloto del 2026-11-25: 0.004 USD y 26 s por página en 6 páginas de un artículo (`piloto/RESULTADOS.md` §5). La v0.1 estimaba 0.02 a 0.03 USD sin contar el razonamiento |
| SUP-013 | La API local de Zotero 10 permite crear una nota hija en un documento, sin pasar por zotero.org, con una clave que el investigador autoriza una vez en una ventana de Zotero (`POST /api/local/authorize`, con `appName`). Cada escritura lleva los encabezados `Zotero-API-Key` y `Zotero-Server-ID`. | [evidencia] | Prueba del 2026-11-25 en Zotero 10.0.8, "Mi biblioteca": se creó el documento de prueba `HYBXKDPD` y su nota hija `FNEI6YWB`, y se leyó de vuelta. **No probado:** escribir en la biblioteca de grupo ni sobre un documento ya existente del cliente; se prueba en la fase 6 con su permiso |
| SUP-014 | RapidOCR, local, sin red y sin coste, es útil como segunda lectura de las cifras. | [evidencia] | Piloto del 2026-11-25 (`piloto/RESULTADOS.md` §4): recupera el 94.8 % de las cifras en páginas limpias, a 33 s por página; Tesseract 5.4, el 83.7 %. No llega al 100 %: levanta dudas, no da una cifra por buena |

## 7. Preguntas abiertas
El agente no las resuelve. La columna "Propuesta" es la opción que quedó escrita en el borrador; el
cliente la confirma o la cambia.

| ID | Pregunta | Propuesta del agente | Respuesta | Quién respondió | Estado |
|---|---|---|---|---|---|
| PA-001 | ¿La lista de referencias se traduce y se lee? | No; los apéndices sí (BR-007) | Ni referencias ni apéndices: solo el cuerpo (BR-007) | cliente (2026-11-25) | respondida |
| PA-002 | ¿Qué apartados y qué extensión tiene el resumen? | 5 apartados (BR-006); 300 a 400 palabras, unos 2 a 3 minutos de audio | 5 apartados, 300 a 400 palabras (BR-006) | cliente (2026-11-25) | respondida |
| PA-003 | Al leer una tabla, ¿se dicen todos los valores o solo los destacados? ¿Hay un tamaño a partir del cual se resume? | Todos los valores (FR-04-001); sin límite de tamaño en este borrador | Siempre resumida en la voz; la tabla completa queda en pantalla (FR-04-001) | cliente (2026-11-25) | respondida |
| PA-004 | Recorte en alta resolución: ¿lo pide el investigador con un botón o lo decide el sistema? ¿Es Must o Should? | Botón manual; Should (FR-04-007) | Botón manual; Should | cliente (2026-11-25) | respondida |
| PA-005 | En la voz, ¿se omiten las citas entre corchetes, las URL y las notas al pie? | Se omiten citas `[n]` y URL; se conservan en pantalla. Notas al pie: sin decidir | La voz omite citas `[n]`, URL y notas al pie; conserva las citas de autor y año (FR-05-004) | cliente (2026-11-25) | respondida |
| PA-006 | Al elegir una colección, ¿se listan también los documentos de sus subcolecciones? | No: solo los de esa colección | Solo los de la colección, con una casilla "Incluir subcolecciones" (FR-01-002) | cliente (2026-11-25) | respondida |
| PA-007 | Si un documento tiene varios PDF, ¿cuál se usa? ¿Se listan los PDF sueltos, sin ficha? | El primero, con opción de elegir otro; los PDF sueltos no se listan | El primero, con opción de cambiar; los PDF sueltos sí se listan (FR-01-002, FR-01-003) | cliente (2026-11-25) | respondida |
| PA-008 | Si Zotero está cerrado, ¿ZoteroReader lo abre solo, como hace PHDjournal? | No en el hito mínimo: se muestra M-01 | Sí: lo abre solo (FR-01-001) | cliente (2026-11-25) | respondida |
| PA-009 | ¿Se aceptan documentos en idiomas distintos del inglés? Si el documento ya está en español, ¿se lee tal cual sin traducir? | Cualquier idioma de origen; en español se lee sin traducir | Cualquier idioma; en español no se traduce el texto (FR-03-002) | cliente (2026-11-25) | respondida |
| PA-010 | ¿ZoteroReader debe guardar algo en Zotero (por ejemplo, el resumen como nota)? | No: solo lectura (BR-001) | Sí: guardar el resumen como nota (FR-02-003). Requiere CR-001 sobre VISION-00 §5 | cliente (2026-11-25) | respondida |
| PA-011 | ¿Qué umbrales se fijan para el coste (NFR-008) y el tiempo de espera (NFR-009)? | Con los números del piloto: coste de traducir 15 páginas ≤ 0.10 USD (medido: ~0.06); resumen visible en ≤ 60 s (medido: 27 a 31 s) | Coste ≤ 0.10 USD y resumen en ≤ 60 s (NFR-008, NFR-009). Sin umbral para el tiempo de traducción | cliente (2026-11-25) | respondida |
| PA-012 | Prueba piloto (D7c): ¿con qué 3 documentos de la biblioteca se hace, y contra qué modelo se compara Haiku 5.5? | 3 artículos con tablas y ecuaciones elegidos por el cliente; contra Sonnet 5.5 | 3 al azar de `Investigacion/Articulos/2026/Muestra` (sorteo del 2026-11-25 entre los 9 con PDF): `XLXBP47R` Artículo A (7 pág.), `B6AXLCST` Wu et al. 2024, Artículo B (11 pág.), `MXC3IEC8` Artículo C (9 pág.). Los 3 tienen capa de texto: el piloto no cubre OCR (PA-018). Falta autorizar la corrida | cliente (D9) | respondida |
| PA-013 | El texto de los documentos sale del equipo hacia el servicio del modelo y, con la voz principal, hacia el servicio de voz (NFR-011). ¿Es aceptable para todo lo que hay en la biblioteca, incluidos borradores no publicados? | Sin propuesta: es decisión del cliente | Aviso por documento: marca de confidencial, voz local y confirmación extra (FR-07-004, BR-011) | cliente (2026-11-25) | respondida |
| PA-014 | En una sección marcada, ¿la voz debe avisar antes de leerla? | Sí (FR-04-006/CA2) | Sí: avisa y la lee (FR-04-006) | cliente (2026-11-25) | respondida |
| PA-015 | Activar la API local de Zotero en el equipo del cliente (SUP-002) para poder validar SUP-003. | Lo hace el cliente en los ajustes avanzados de Zotero | Activada; SUP-003 validado | cliente | respondida |
| PA-016 | OCR (D8): ¿quién lee las páginas escaneadas, y contra qué se verifican sus cifras, si no hay texto original extraíble? | Ver opciones presentadas al cliente | Doble lectura: OCR local más modelo con la imagen; cifras comparadas por código (FR-04-008) | cliente (2026-11-25) | respondida |
| PA-017 | ¿Se muestran las bibliotecas de grupo además de "Mi biblioteca"? El material de trabajo está en el grupo `GrupoEjemplo` (SUP-001) | Sí: todas las bibliotecas que Zotero tenga en disco | Todas las bibliotecas que Zotero tenga en disco (FR-01-001) | cliente (2026-11-25) | respondida |
| PA-018 | Los 3 documentos del piloto tienen capa de texto. ¿Se añade un PDF escaneado al piloto para probar el OCR? | Sí: uno, elegido por el cliente | Sí: un escaneo simulado con páginas de uno de los 3 documentos, convertidas a imagen | cliente (2026-11-25) | respondida |
| PA-019 | En el piloto, Haiku 5.5 declinó traducir 3 páginas alegando derechos de autor y lo hizo con una respuesta de apariencia normal, que FR-06-003 no detecta. ¿Cómo se trata? | Detectar por código una traducción mucho más corta que su original, tratarla como rechazo (M-07) y ofrecer reintentar con otro modelo | Detectar por código y ofrecer otro modelo; el investigador decide (FR-06-003/CA3 y CA4) | cliente (2026-11-25) | respondida |
| PA-020 | La verificación de cifras marca como faltantes números de página, encabezados, números de cita y subíndices de ecuaciones: casi toda sección quedaría marcada. ¿Qué cuenta como cifra? | Excluir encabezados y pies repetidos, citas `[n]` y el contenido de las ecuaciones; verificar el texto corrido y las tablas | Texto corrido y tablas; fuera encabezados, pies, citas `[n]` y ecuaciones (glosario, FR-04-005) | cliente (2026-11-25) | respondida |
| PA-021 | Con 2 páginas densas en ecuaciones por petición, Haiku agotó el límite de salida y la traducción quedó cortada. ¿Cómo se parte el trabajo? | Una página por petición en secciones densas, y si aun así se corta, continuar desde el corte; nunca dar por completa una sección cortada | Una página por petición y continuar si se corta (FR-06-002) | cliente (2026-11-25) | respondida |
| PA-022 | Hay escaneos que ya traen una capa de texto de un OCR antiguo (Artículo A). ¿Se tratan como escaneo? | Sí: una página cuya superficie es una sola imagen se trata como escaneada aunque tenga texto, y su capa de texto se usa como una lectura más | Como escaneo, con su texto incrustado como lectura extra (FR-01-004/CA4, FR-04-008/CA7) | cliente (2026-11-25) | respondida |
| PA-023 | Motor de OCR local, con los números del piloto: RapidOCR (94.8 % de cifras, 33 s por página) o Tesseract (83.7 %, 5.7 s, instalador aparte). | RapidOCR | RapidOCR (FR-04-008) | cliente (2026-11-25) | respondida |
| PA-024 | Los resúmenes del piloto se pasaron de 400 palabras en 5 de 6 casos. ¿El límite es estricto? | Tolerancia hasta 450; si se pasa, se acepta y no se vuelve a pedir | Tolerancia hasta 450; por encima se acepta y se muestra el número de palabras (BR-006) | cliente (2026-11-25) | respondida |

## 8. Historial
| Versión | Fecha | Cambio | Origen |
|---|---|---|---|
| 0.1 | 2026-11-25 | Borrador inicial | VISION-00 v0.1, ENUNCIADO-01 |
| 0.2 | 2026-11-25 | OCR de PDF escaneados: FR-04-008 nuevo, FR-01-004, BR-008, M-04 y M-13. SUP-001 a SUP-003 corregidos con la API local ya activa. PA-012 y PA-015 respondidas; PA-016 a PA-018 nuevas | ENUNCIADO-01 D8 y D9, VISION-00 v1.0 |
| 0.3 | 2026-11-25 | Respuestas del cliente a PA-001 a PA-010, PA-013, PA-014 y PA-016 a PA-018. Nuevos: FR-02-003 (nota en Zotero, sujeto a CR-001), FR-07-004 (documento confidencial), BR-011, SUP-013, SUP-014, M-14, M-15. Reescrito FR-04-001 (tabla resumida en la voz). Queda abierta PA-011 | Sesión del 2026-11-25 |
| 0.4 | 2026-11-25 | CR-001 aprobado: FR-02-003 confirmado como Should. SUP-013 pasa a `[evidencia]` (escritura local probada). FR-07-004 se mantiene como Must por decisión del cliente | CR-001, sesión del 2026-11-25 |
| 0.5 | 2026-11-25 | Resultados del piloto: SUP-006, SUP-008, SUP-012 y SUP-014 actualizados; PA-011 con propuesta; PA-019 a PA-024 nuevas | `piloto/RESULTADOS.md` |
| 0.6 | 2026-11-25 | Respuestas del cliente a PA-011 y PA-019 a PA-024: CA nuevos en FR-01-004, FR-02-001, FR-04-005, FR-04-008, FR-06-002 y FR-06-003; definición de Cifra; NFR-008 y NFR-009 con umbral; BR-006. Sin PA abiertas: pasa a `en-revision` | Sesión del 2026-11-25 |
| 1.0 | 2026-11-25 | Aprobado por el cliente, sin cambios sobre la v0.6 | "SRS-01 aprobado" |
| 1.1 | 2026-11-25 | FR-03-007 nuevo (copia legible en Markdown) | CR-002 |

---
<sub>Formato: STD-00 v1.2 · © 2026 Omar Francisco Velazquez Juarez · CC BY 4.0</sub>
