---
id: AGENTE
tipo: AGENTE
titulo: Instrucciones para el agente — ZoteroReader
estado: aprobado
version: 1.0
autor: Omar Francisco Velazquez Juarez
fecha: 2026-11-25
depende_de: [VISION-00, SRS-01, SDD-01]
trazabilidad:
  origen: [ENUNCIADO-01]
  afecta: [todas las sesiones del agente]
---

# CLAUDE.md — ZoteroReader

<!-- Se lee en CADA sesión. Es un índice, no un diario. -->

## 1. Qué es este proyecto
Aplicación de escritorio para Windows que deja elegir un documento de la biblioteca **local** de
Zotero, lo resume, lo traduce completo al español y lo lee en voz alta, cuidando tablas, ecuaciones,
figuras y cifras. Parte de módulos copiados de `PHDjournal` (que no se modifica).
El cliente y dueño del producto es Omar Francisco Velazquez Juarez; tú eres el desarrollador.

**Fase actual:** 5 (construir), sin empezar: espera que el cliente indique la tarea. VISION-00 (v1.1),
SRS-01 (v1.1) y SDD-01 (v1.1, con el plan de tareas) están `aprobado`; ADR-0001 a 0005 `aceptado`; CR-001 y CR-002 `aprobado`.
Piloto en `piloto/RESULTADOS.md`. No hay código del producto. VISION-00 está `aprobado`.
CR-001 está `aprobado` (sin implementar). No hay SDD ni código.

## 2. Qué leer primero
En este orden y bajo demanda, sin copiar su contenido al chat:
`docs/BITACORA.md` §1 → `docs/ENUNCIADO-01.md` → `docs/VISION-00.md` → `docs/SRS-01.md` →
`docs/SDD-01.md` y `docs/ADR-*.md` (cuando existan) → `docs/CR-*.md`.

El método es STD-00 v1.2, del taller SDD del cliente. Estándar y plantillas:
`https://github.com/ovelazquezj/spec-driven-development-ai-workshop`
(`docs/estandar-sdd-taller.md` y `participante/plantillas/`).

## 3. Protocolo de trabajo
1. **Confirmar** lo que entiendes y qué archivos vas a tocar.
2. **Validar:** lista supuestos y huecos como `PA-` o `SUP-` con su etiqueta (`[evidencia]`,
   `[supuesto]`, `[sin soporte]`) y separa "lo exige el SRS" de "lo recomiendo".
3. **Esperar aprobación.** Formalizar un documento no da permiso para ejecutarlo. Entre fases hay
   una compuerta: la aprueba el cliente.
4. **Ejecutar solo la tarea indicada** (`T-nn`) y verificar sus CA.

Las decisiones se presentan al cliente una por una, con opciones y una recomendación, en lenguaje llano.

## 4. Lo que el agente NO puede hacer
- Resolver una `PA-` por su cuenta, o inventar una regla del cliente.
- Editar un documento `aprobado`: los cambios entran por `CR-nnn`.
- Agregar funciones fuera del SRS, ni traer de PHDjournal lo que VISION-00 §5 deja fuera.
- Escribir en la biblioteca de Zotero (SRS-01 BR-001; la única excepción prevista depende de CR-001 y
  no se prueba sobre colecciones reales) o tocar `PHDjournal`.
- Gastar en la API sin autorización del cliente: cada corrida que llame al modelo se avisa antes.
- Hacer commit o push sin que el cliente lo pida. Nunca `Co-Authored-By`.

## 5. Cómo verificar
Tras cada tarea y cada CR, en este orden:
1. `.venv\Scripts\python -m pytest` — **todas** las pruebas, no solo las de la tarea. Ninguna usa la
   red ni gasta.
2. `.venv\Scripts\python herramientas\verificar_trazabilidad.py .` — sin hallazgos críticos nuevos.
3. Revisión de seguridad (SRS-01 NFR-003 a NFR-006), anotada en `docs/BITACORA.md` §3.
4. Una línea por CA en `docs/BITACORA.md` §2: `FR-xx-nnn/CAn | PASS o FAIL | evidencia`.
   Los CA `[manual]` quedan `PENDIENTE-HUMANO` hasta que el cliente los verifique.

El plan está en `docs/SDD-01.md` §6 (T-01 a T-25). Se ejecuta **solo** la tarea que el cliente indique.
T-10, T-18, T-23 y T-25 gastan o escriben en Zotero: se avisa antes y se espera el permiso.

## 6. Convenciones y relevo
- Español en documentos, código y mensajes. Términos del glosario de SRS-01 §1, tal cual.
- IDs inmutables y citados en todo: comentario `# FR-xx-nnn, DD-nnn` antes de cada función; un commit
  por tarea, `T-03: FR-01-001..003`.
- Autor de los commits: Omar Francisco Velazquez Juarez.
- Al retomar el trabajo, registra el relevo en BITACORA §1 antes de cambiar nada.

---
<sub>Formato: STD-00 v1.2 · © 2026 Omar Francisco Velazquez Juarez · CC BY 4.0</sub>
