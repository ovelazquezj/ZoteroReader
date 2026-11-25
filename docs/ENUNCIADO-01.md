---
id: ENUNCIADO-01
tipo: ENUNCIADO
titulo: Lector por voz de la biblioteca Zotero local
estado: aprobado
version: 1.1
autor: Omar Francisco Velazquez Juarez
fecha: 2026-11-25
depende_de: []
trazabilidad:
  origen: []
  afecta: [VISION-00]
---

# ENUNCIADO-01 — Lector por voz de la biblioteca Zotero local

Este documento recoge **lo que pidió el cliente, con sus palabras**, y las decisiones que tomó antes de
empezar a especificar. No se interpreta aquí: la interpretación va en VISION-00 y SRS-01.
El cliente y dueño del producto es Omar Francisco Velazquez Juarez.

## 1. Petición original (2026-11-25, textual)

> en esta carpeta tenemos el proyecto PHDJournal, quiero crear uno nuevo basado en el que permita:
> 1. Acceder a Zotero y poder elegir los documentos de una coleccion;
> 2. Resumir el texto documento seleccionado (uno a la vez);
> 3. que lea para que yo escuche ese resumen en español;
> 4. Traducir y leer todo el documento en español, debe tener especial cuidado en las cifras y datos
>    que no son legibles por solo texto;
> debera trabajar con Zotero local; debemos planear su desarrollo siguiendo la estrategia SDD que ya
> hemos desarrollado a lo largo de diversos proyectos y del cual ya tenemos incluso un curso que daremos

## 2. Decisiones del cliente antes de especificar (2026-11-25)

| ID | Pregunta | Decisión del cliente (textual o resumida) |
|---|---|---|
| D1 | Nombre y ubicación | `c:\dev\ZoteroReader` |
| D2 | Qué significa "basado en PHDjournal" | "Copiar": los módulos útiles se copian al repositorio nuevo; no se depende de PHDjournal |
| D3 | Cómo leer Zotero | "API local" |
| D4 | Tablas, ecuaciones y figuras | Visión siempre (las páginas se envían con su imagen, por secciones); recorte en alta resolución cuando haga falta; "usar Haiku 5.5" como modelo |
| D5 | Traducción por secciones, con caché y estimación de coste previa | "sí" |
| D6 | Solo PDF con capa de texto | "Sí" — **sustituida por D8** |
| D7 | Medidas de compensación por usar Haiku 5.5 (propuestas por el agente) | "aprobado": (a) esfuerzo `high` fijado explícitamente; (b) verificación de cifras por código, sin modelo; (c) prueba piloto con tres papers antes de congelar el SRS; (d) modelo elegible en Configuración, con Haiku 5.5 por defecto |
| D8 | PDF escaneados (corrección a VISION-00, sustituye a D6) | "si debe de ser capas de hacer OCR sobre PDF escaneados; con ese cambio queda aprobado el documento de VISION" |
| D9 | Prueba piloto (D7c) | "api de zotero activa; Coleccion Mi biblioteca/Investigacion/Articulos/2026/Muestra, selecciona 3 al azar" |

v1.1 (2026-11-25): se añadieron D8 y D9, dictadas por el cliente. El resto no cambió.

## 3. Lo que el cliente no dijo

Todo lo que no aparece en §1 ni en §2 es interpretación del agente. En VISION-00 y SRS-01 va marcado
`(supuesto)` o levantado como `PA-`, y no vale hasta que el cliente lo apruebe.

---
<sub>Formato: STD-00 v1.2 · © 2026 Omar Francisco Velazquez Juarez · CC BY 4.0</sub>
