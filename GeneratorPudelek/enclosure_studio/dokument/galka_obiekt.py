"""Gałka z generatora jako zwykłe bryły w dokumencie, razem w jednej grupie."""

import Part

from ..bryly import zespol
from ..rdzen.palety import barwa
from enclosure_studio.jezyk import T


def utworz(doc, czesci, nazwa, siatki=None):
    """Opona ze wzorem ma siatkę zamiast bryły, więc do dokumentu trafia jako obiekt siatki."""
    doc.openTransaction(T("Generator Pudełek: gałka"))
    try:
        grupa = doc.addObject("App::DocumentObjectGroup", "Galka")
        grupa.Label = nazwa
        for klucz, s in czesci.items():
            siatka = (siatki or {}).get(klucz)
            o = doc.addObject("Mesh::Feature" if siatka else "Part::Feature", klucz)
            o.Label = zespol.PREFIKSY[zespol.rodzaj_czesci(klucz)]
            if siatka:
                o.Mesh = siatka.do_mesh()
            else:
                o.Shape = Part.Shape(s)
            grupa.addObject(o)
            if o.ViewObject:
                o.ViewObject.ShapeColor = barwa(klucz)
        doc.recompute()
    except Exception:
        doc.abortTransaction()
        raise
    doc.commitTransaction()
    return grupa
