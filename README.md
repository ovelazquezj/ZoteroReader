# ZoteroReader

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25403459.svg)](https://doi.org/10.5281/zenodo.25403459)

Aplicación de escritorio que deja elegir un documento de la biblioteca local de [Zotero](https://www.zotero.org), lo resume, lo traduce completo al español y lo lee en voz alta, con cuidado de tablas, ecuaciones, figuras y cifras.

Autor: Omar Francisco Velázquez Juárez · Versión 1.0.0 · Licencia GNU AGPL v3.0 (ver `LICENSE`)

## Qué hace

- Muestra las bibliotecas y colecciones de Zotero y abre Zotero si está cerrado. No modifica la biblioteca.
- Resume un documento en cinco apartados: problema, método, resultados, limitaciones y por qué importa.
- Traduce el documento completo, página por página, y guarda cada página en cuanto termina.
- Verifica por código, sin el modelo, que cada cifra del original está en la traducción; si falta alguna, marca la sección.
- Lee PDF escaneados con doble lectura: el modelo sobre la imagen y un reconocedor óptico local.
- Lee en voz alta el resumen y la traducción; dice las tablas resumidas, describe las figuras y dice las ecuaciones con palabras.
- Antes de cada operación muestra una estimación del coste y solo actúa si se confirma.

## Requisitos

- Windows 10 u 11, o Linux de 64 bits (x86-64) con escritorio gráfico y glibc 2.31 o posterior: Ubuntu 20.04, Debian 11, Fedora 32, RHEL 9, openSUSE Leap 15.3 y posteriores, Arch y derivadas. No funciona en RHEL 8 ni anteriores, en Alpine (no usa glibc) ni en equipos ARM.
- Zotero con la interfaz local activada (probado con Zotero 10.0.8): *Editar → Ajustes → Avanzado → Permitir que otras aplicaciones de este equipo se comuniquen con Zotero*.
- Una clave de la API de Claude (Anthropic). El uso del modelo tiene coste; la voz en línea necesita conexión.
- En Linux, para la voz local: `espeak` o `espeak-ng`. Para guardar la clave: un llavero del sistema (GNOME Keyring o KWallet); sin él, la clave se toma de la variable de entorno `ANTHROPIC_API_KEY`.

## Usar el ejecutable

- **Windows:** abrir `ZoteroReader.exe`. La primera vez tarda unos segundos en arrancar.
- **Linux:** `chmod +x ZoteroReader && ./ZoteroReader`. El ejecutable lleva dentro todo lo que necesita salvo las bibliotecas gráficas del sistema (OpenGL y X11), que cualquier escritorio ya tiene.

En *Configuración* se captura la clave y se eligen el modelo y la voz. Los datos del usuario se guardan en `%LOCALAPPDATA%\ZoteroReader` (Windows) o en `~/.local/share/ZoteroReader` (Linux).

Para comprobar una instalación, sin abrir ventanas ni usar la red:

```
ZoteroReader --autoprueba informe.txt
```

## Usar desde el código fuente

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt        # Linux: .venv/bin/python y requirements-linux.txt
.venv\Scripts\python -m zoteroreader
```

Pruebas (ninguna usa la red ni genera gasto):

```
.venv\Scripts\python -m pytest
```

## Generar los ejecutables

```
python herramientas/empaquetar.py          # Windows: deja dist/ZoteroReader.exe
bash herramientas/empaquetar_linux.sh      # Linux: usa Docker y deja dist/ZoteroReader
```

## Organización del código

| Carpeta | Contenido |
|---|---|
| `zoteroreader/` | El programa: Zotero, PDF, modelo, resumen, traducción, cifras, voz, almacén |
| `zoteroreader/ui/` | La pantalla: sesión, lectura, ventana, diálogos e hilos |
| `tests/` | Pruebas automáticas y simuladores de Zotero, del modelo y de la voz |
| `herramientas/` | Empaquetado y auditoría de trazabilidad |
| `docs/` | Requisitos, diseño, decisiones y bitácora (método STD-00) |

## Programas de terceros

ZoteroReader usa, sin modificarlas, PySide6 (LGPL 3.0), PyMuPDF (AGPL 3.0), anthropic (Apache 2.0), httpx2 (BSD), edge-tts (LGPL 3.0), pyttsx3 (MPL 2.0), RapidOCR con ONNX Runtime, OpenCV y NumPy (Apache 2.0, MIT y BSD), pywin32 (PSF) y keyring (MIT). Los ejecutables las incluyen. El modelo de lenguaje y la voz en línea son servicios externos que no se distribuyen con el programa.
