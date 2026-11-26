"""Punto de entrada: `python -m zoteroreader`.

La pantalla se construye en T-14 (SDD-01 §6). Hasta entonces solo informa la versión.
"""
import sys

from zoteroreader import __version__


# SDD-01 §1 (T-01: esqueleto)
def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"ZoteroReader {__version__}. La pantalla todavía no está construida (SDD-01 §6, T-14).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
