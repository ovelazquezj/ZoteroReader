"""Arranque del ejecutable empaquetado (PyInstaller). Desde el código fuente se usa `python -m zoteroreader`."""
import sys

from zoteroreader.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
