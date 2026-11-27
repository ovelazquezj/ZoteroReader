---
id: REPORTE-FASE-5
tipo: REPORTE
titulo: Reporte de la construcción de ZoteroReader (T-01 a T-25)
estado: vivo
version: —
autor: Omar Francisco Velazquez Juarez
fecha: 2026-11-26
depende_de: [SRS-01, SDD-01, BITACORA]
trazabilidad:
  origen: [SDD-01 §6]
  afecta: [cliente]
---

# Reporte de la construcción — ZoteroReader, T-01 a T-25

Fecha: 2026-11-26. Detalle por criterio en `docs/BITACORA.md` §2; este documento es el resumen.

## 1. Estado

Las 25 tareas del plan están construidas y subidas a GitHub. La aplicación arranca
(`.venv\Scripts\python -m zoteroreader`), lee tu Zotero real y muestra tus documentos. **Todavía no
se ha usado de principio a fin con un documento real desde la ventana**: eso es lo que falta, y es
tuyo (§4).

| Qué | Valor |
|---|---|
| Tareas construidas | 25 de 25 |
| Pruebas automáticas | 335 de 335 pasan; ninguna usa la red ni gasta |
| Criterios de aceptación | 134: 118 en PASS, 16 pendientes de que tú los verifiques, 0 en FAIL, 0 sin verificar |
| Script de trazabilidad | 0 hallazgos críticos; 7 mayores, todos de CR sin cerrar (§5) |
| Requisitos con código | 38 de 38 |
| Código | unas 4000 líneas de producto y 3900 de pruebas |
| Commits | 18, todos con tu autoría y con su tarea citada |
| Gasto en la API | 0.1037 USD de un tope de 0.50 (medición de T-10 y comprobación de T-25) |
| Escrituras en tu Zotero | 0 |

## 2. Lo que hace la aplicación

- Abre Zotero si está cerrado y muestra "Mi biblioteca" y la de grupo, con sus colecciones.
- Lista los documentos de una colección, con marca de PDF, estado guardado y marca de confidencial.
- Valida el PDF, distingue páginas con texto de páginas escaneadas y lo divide en secciones, dejando
  fuera referencias y apéndices.
- Resume en 5 apartados y traduce página por página, 3 a la vez, mostrando antes la estimación.
- Guarda cada página en cuanto termina: cancelar, cerrar o un fallo no pierden lo hecho.
- Verifica por código que cada cifra del original está en la traducción y marca la sección si falta.
- Lee en voz alta el resumen y el documento, con pausa, reanudar, detener y salto de sección; puede
  empezar a leer mientras sigue traduciendo.
- Documentos confidenciales: confirmación extra antes de enviarlos al modelo y solo voz local.
- Exporta una copia en Markdown al completar una traducción, en `data/exportado/`.
- Puede guardar el resumen como nota en Zotero y releer una página en alta resolución.

## 3. Lo que se midió con el modelo real (T-10)

Dos artículos de tu colección `Muestra`, 26 páginas, con Haiku 5.5:

| Medida | Resultado | Umbral |
|---|---|---|
| Páginas traducidas | 26 de 26, sin rechazos ni cortes | — |
| Coste de un artículo de 16 páginas | 0.037 USD | 0.10 |
| Coste de un artículo de 10 páginas | 0.044 USD (0.066 a 15 páginas) | 0.10 |
| Tiempo del resumen (11 páginas) | 19.4 s | 60 s |
| Tiempo de traducción | 10 páginas en 115 s; 16 páginas en 82 s | sin umbral |
| Falsas alarmas de cifras | 0 en un artículo; 1 aviso sin clasificar en el otro | — |

En el piloto, con 3 páginas por petición, Haiku había declinado 3 páginas; de página en página no
declinó ninguna.

Dos decisiones de diseño que no estaban medidas fallaron y se corrigieron (CR-004):

- **Frases partidas entre páginas.** El modelo no completaba siempre la frase que quedaba a medias.
  Ahora cada página se traduce tal como está y la frase se cose al armar la sección.
- **Falsas alarmas de cifras.** Venían del texto de dentro de las figuras, del sello de arXiv, del pie
  editorial de la primera página y de leer mal las páginas a dos columnas. Pasaron de 58 a 0 en el
  artículo medido.

La estimación de coste se desvía: en un artículo quedó 30 % por debajo del coste real y en el otro
32 % por encima. No la recalibré con solo dos documentos.

## 4. Lo que falta, y es tuyo

1. **Capturar tu clave en Configuración.** ZoteroReader no tiene clave propia: las mediciones usaron
   la de PHDjournal, leída sin copiarla.
2. **Verificar los 16 criterios pendientes** con un documento real (lista en la BITACORA, marcados
   `PENDIENTE-HUMANO`). En resumen: que Zotero se abra solo estando cerrado; que el resumen cite bien
   una cifra; que la traducción no condense párrafos; que tablas, figuras y ecuaciones se vean y se
   oigan bien; que la voz suene, pause, reanude y se detenga; que "Probar clave" y "Probar voz"
   funcionen.
3. **Decidir CR-004 y CR-005** (§5).
4. **Probar la nota en Zotero.** Está construida y probada con un Zotero simulado. No hice la prueba
   real: crea una nota en tu biblioteca de grupo, que se sincroniza, y necesita que apruebes una
   ventana de Zotero.

## 5. Decisiones abiertas

| CR | Estado | Qué pide |
|---|---|---|
| CR-001 (nota en Zotero) | implementado | Falta la prueba real para darlo por verificado |
| CR-002 (copia en Markdown) | verificado | — |
| CR-003 (`httpx2`) | verificado | — |
| CR-004 | propuesto, **ya aplicado en el código** | Aprobar los dos cambios de diseño de §3. Si no, se revierten |
| CR-005 | propuesto | Tres ajustes de texto del SRS: cuándo un PDF cuenta como escaneado; aceptar que en escaneos se traduzcan también las referencias; aceptar que la relectura sea de la página completa y no de un recorte |

## 6. Limitaciones conocidas

- **PDF escaneados:** no se recortan referencias ni apéndices. El OCR local tarda unos 30 s por
  página y retrasa esa página. No se probó ningún escaneo con el modelo real en esta fase.
- **Detección de secciones:** en 1 de tus 10 PDF (`suelto.pdf`) solo detecta 2 secciones y no encuentra
  las referencias, así que las traduciría.
- **Verificación de cifras:** las exclusiones quitan falsas alarmas a cambio de cobertura. Una tabla
  en letra diminuta quedaría sin verificar.
- **Relectura en alta resolución:** funciona (0.0051 USD, 32 s), pero en la página probada no cambió
  nada porque la primera lectura ya era completa. No hay evidencia de que mejore el resultado.
- **Idiomas:** que un documento en español se conserve tal cual, y que otros idiomas se traduzcan,
  depende de la instrucción al modelo; no se midió.
- **Pantalla:** las tablas se ven como texto Markdown sin formato, porque todo se muestra como texto
  plano por seguridad.
- **Zotero:** durante las pruebas tardó a ratos más de 15 s en responder; la aplicación espera hasta
  60 s. No averigüé la causa.
- **Sin `README` ni archivo de licencia** en el repositorio: no estaban en ninguna tarea.
- **La BITACORA pasa de 350 líneas**; el estándar pide resumirla y archivarla.

## 7. Cosas que quedaron en tu equipo

- `data/` (fuera del repositorio): la base de la aplicación y tres bases de medición con las
  traducciones de dos artículos (`medicion_t10.db`, `medicion_t10b.db`, `medicion_t25.db`). Se pueden
  borrar.
- En "Mi biblioteca" de Zotero sigue el documento de prueba `HYBXKDPD` con su nota, creado el
  2026-11-25. Puedes borrarlo.
- La configuración de Git de este repositorio fija tu nombre completo como autor.

---
<sub>Formato: STD-00 v1.2 · © 2026 Omar Francisco Velazquez Juarez · CC BY 4.0</sub>
