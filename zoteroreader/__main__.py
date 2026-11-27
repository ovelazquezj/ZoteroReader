"""Punto de entrada: `python -m zoteroreader` o el ejecutable `ZoteroReader`.

    ZoteroReader                        abre la aplicación
    ZoteroReader --version              escribe la versión
    ZoteroReader --autoprueba [archivo] comprueba el programa instalado, sin ventanas ni red
"""
import sys


# SDD-01 §1, NFR-012
def main(argumentos: list[str] | None = None) -> int:
    argumentos = sys.argv[1:] if argumentos is None else argumentos
    if "--version" in argumentos:
        from zoteroreader import __version__
        print(f"ZoteroReader {__version__}")
        return 0
    if "--autoprueba" in argumentos:
        from zoteroreader import autoprueba
        resto = argumentos[argumentos.index("--autoprueba") + 1:]
        return autoprueba.ejecutar(resto[0] if resto else None)

    from PySide6.QtWidgets import QApplication

    from zoteroreader.almacen import Almacen
    from zoteroreader.config import Preferencias
    from zoteroreader.ocr import LectorOcr
    from zoteroreader.ui.sesion import Sesion
    from zoteroreader.ui.ventana import Ventana
    from zoteroreader.zotero_local import ZoteroLocal

    aplicacion = QApplication(sys.argv)
    aplicacion.setApplicationName("ZoteroReader")
    ocr = LectorOcr()
    with Almacen() as almacen:
        sesion = Sesion(Preferencias.cargar(), almacen, ZoteroLocal(), leer_ocr=ocr.leer_pagina)
        ventana = Ventana(sesion)
        ventana.showMaximized()
        ventana.conectar()
        return aplicacion.exec()


if __name__ == "__main__":
    sys.exit(main())
