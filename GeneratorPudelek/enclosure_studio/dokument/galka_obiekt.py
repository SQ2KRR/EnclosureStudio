"""Gałka z generatora jako zwykłe bryły w dokumencie, razem w jednej grupie."""

import Part

from ..bryly import zespol
from .obiekty import BARWY
from enclosure_studio.jezyk import T


def utworz(doc, czesci, nazwa):
    doc.openTransaction(T("Generator Pudełek: gałka"))
    try:
        grupa = doc.addObject("App::DocumentObjectGroup", "Galka")
        grupa.Label = nazwa
        for klucz, s in czesci.items():
            o = doc.addObject("Part::Feature", klucz)
            o.Label, o.Shape = zespol.PREFIKSY[klucz.partition("_")[0]], Part.Shape(s)
            grupa.addObject(o)
            if o.ViewObject:
                o.ViewObject.ShapeColor = BARWY.get(klucz.partition("_")[0], BARWY["pokrywa"])
        doc.recompute()
    except Exception:
        doc.abortTransaction()
        raise
    doc.commitTransaction()
    return grupa
