"""Punto de entrada: `python -m zoteroreader`."""
import sys


# SDD-01 §1
def main() -> int:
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
