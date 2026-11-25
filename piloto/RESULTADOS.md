# Prueba piloto — resultados (2026-11-25)

Origen: ENUNCIADO-01 D7c, SRS-01 PA-012 y PA-018. Script: `piloto/piloto.py`. Salidas completas en
`piloto/resultados/` (no se versionan). **Gasto real: 0.71 USD** de un tope de 2.00.

Documentos (sorteados de `Investigacion/Articulos/2026/Muestra`): Artículo A (7 pág., resultó ser
un escaneo con capa de texto antigua), Artículo B (11 pág., tablas), Artículo C (9 pág.).
Todas las peticiones: esfuerzo `high`, páginas enviadas como PDF (texto más imagen).

## 1. Resumen del documento completo
| Documento | Modelo | Coste USD | Segundos | Palabras (pedidas: 300-400) |
|---|---|---|---|---|
| Artículo A | Haiku 5.5 | 0.0064 | 31 | 453 |
| Artículo A | Sonnet 5.5 | 0.0737 | 15 | 488 |
| Artículo B | Haiku 5.5 | 0.0074 | 30 | 372 |
| Artículo B | Sonnet 5.5 | 0.0962 | 14 | 447 |
| Artículo C | Haiku 5.5 | 0.0058 | 27 | 424 |
| Artículo C | Sonnet 5.5 | 0.0784 | 21 | 517 |

- Sonnet cuesta entre 11 y 13 veces más y tarda la mitad.
- Ninguno respetó siempre el límite de 400 palabras: 5 de 6 se pasaron.
- Cifras ajenas al original: 1 en 6 resúmenes. Haiku escribió `79.60` donde el documento dice `79.6`
  (cambió la precisión al hacer una resta por su cuenta).

## 2. Traducción de 2 páginas, Haiku contra Sonnet
| Documento | Modelo | Coste USD | Segundos | Tokens de salida | Cifras del original que no aparecen |
|---|---|---|---|---|---|
| Artículo A p. 3-4 | Haiku 5.5 | 0.0168 | 110 | 32000 (**cortada**) | 46 de 259 |
| Artículo A p. 3-4 | Sonnet 5.5 | 0.1887 | 93 | 17235 | 100 de 259 |
| Artículo B p. 7-8 | Haiku 5.5 | 0.0079 | 49 | 14247 | 11 de 169 |
| Artículo B p. 7-8 | Sonnet 5.5 | 0.0774 | 33 | 6189 | 10 de 169 |
| Artículo C p. 3-4 | Haiku 5.5 | 0.0121 | 76 | 23016 | 5 de 46 |
| Artículo C p. 3-4 | Sonnet 5.5 | 0.1062 | 55 | 9480 | 5 de 46 |

- En cifras, Haiku iguala a Sonnet en los dos documentos comparables y cuesta unas 10 veces menos.
- Haiku gasta entre 2 y 2.5 veces más tokens de salida que Sonnet para el mismo texto (razona más).
  En las 2 páginas más densas en ecuaciones agotó los 32000 tokens y la traducción quedó **cortada**.
- La calidad del español no se midió con números: hay que leer o escuchar los pares
  `trad_*_claude-haiku-5-5.md` y `trad_*_claude-sonnet-5-5.md`. En la muestra que revisó el agente
  (inicio y final de Artículo A con Haiku) la traducción y las líneas "Para voz:" son correctas.

## 3. Hallazgos que cambian el SRS
1. **Haiku declinó traducir las páginas 1 a 3 de Artículo B** ("sería reproducir casi todo el texto de un
   artículo protegido por derechos de autor") y devolvió un resumen. La respuesta llegó como normal
   (`end_turn`), no como rechazo: FR-06-003 no la habría detectado. Las páginas 4-6 y 7-9 del mismo
   documento sí se tradujeron con la misma instrucción.
2. **La verificación de cifras, tal como está escrita, da falsas alarmas en todas las secciones.**
   Lo que "falta" son números de página, encabezados (`1994`, `256`), números de cita y subíndices de
   ecuaciones (el `1` de `R₁`), no datos. Con Sonnet en Artículo A marcó 100 faltantes sin que se viera
   un dato perdido. FR-04-005 y NFR-001 necesitan definir qué cuenta como cifra.
3. **Páginas densas en ecuaciones:** 2 páginas por petición ya es demasiado para Haiku con esfuerzo
   `high`. Hay que partir por página o detectar el corte (`max_tokens`) y continuar.
4. **Artículo A es un escaneo que sí tiene capa de texto** (un OCR antiguo incrustado). El criterio
   "menos de 800 caracteres = escaneo" (SUP-008) no lo detecta.

## 4. OCR local (sin red, sin modelo)
Cifras del texto de referencia que el motor recupera, a 300 ppp:

| Páginas | Motor | Cifras recuperadas | Cifras de más | Segundos por página |
|---|---|---|---|---|
| Artículo B p. 7-9 (referencia exacta) | Tesseract 5.4 | 83.7 % | 1 | 5.7 |
| Artículo B p. 7-9 (referencia exacta) | RapidOCR | 94.8 % | 5 | 33.0 |
| Artículo A p. 3-4 (escaneo real) | Tesseract 5.4 | 82.6 % | 27 | 5.3 |
| Artículo A p. 3-4 (escaneo real) | RapidOCR | 85.3 % | 79 | 28.3 |

En Artículo A la referencia es el OCR antiguo del propio PDF, así que mide coincidencia, no acierto.
RapidOCR lee mejor las tablas limpias, pero es 6 veces más lento. Ninguno llega al 100 %: como
segunda lectura sirven para levantar dudas, no para dar una cifra por buena.

**Doble lectura** (Artículo B p. 7-8 convertidas a imagen, sin capa de texto, traducidas por Haiku):
faltaron 10 de 169 cifras, las mismas que con la capa de texto. Haiku leyó la imagen igual de bien
que el texto. Coste: 0.0068 USD, 43 s.

## 5. Traducción completa de un artículo con Haiku (Artículo B, p. 1-9, de 3 en 3)
0.026 USD y 164 s en total, pero las páginas 1-3 fueron declinadas (hallazgo 1). Las 6 páginas que sí
se tradujeron costaron 0.024 USD y 155 s: unos **0.004 USD y 26 s por página**. Para 15 páginas:
alrededor de 0.06 USD y 6 a 7 minutos si las peticiones van una tras otra.

## 6. Lo que el piloto no cubre
- Solo 3 documentos, del mismo campo y en inglés. No mide documentos en otros idiomas.
- No hubo juicio humano de la calidad de la traducción ni de cómo suena en voz.
- No se probó el recorte en alta resolución (SUP-011).
- No se midió con una sola página por petición.
