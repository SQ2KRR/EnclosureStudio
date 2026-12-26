"""Enclosure Studio — obudowy elektroniki do druku 3D w FreeCAD."""

import os

WERSJA = "0.6.0"
KATALOG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sciezka(*czesci):
    """Ścieżka wewnątrz dodatku, niezależna od sposobu instalacji FreeCAD."""
    return os.path.join(KATALOG, *czesci)
