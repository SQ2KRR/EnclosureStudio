"""Przekazanie niezależnej kopii części do opcjonalnego Surface Studio."""
import FreeCAD as App
import FreeCADGui as Gui
from .qt import QtWidgets


def przekaz():
    okno = Gui.getMainWindow()
    doc = App.ActiveDocument
    wybrane = Gui.Selection.getSelectionEx()
    if not doc or len(wybrane) != 1:
        QtWidgets.QMessageBox.warning(okno, 'Surface Studio', 'Zaznacz jedną część obudowy lub jej ściany.')
        return
    wybor = wybrane[0]
    obj = wybor.Object
    if getattr(obj, 'Klucz', '') not in ('korpus', 'pokrywa') or obj.Document != doc:
        QtWidgets.QMessageBox.warning(okno, 'Surface Studio', 'Zaznacz korpus albo pokrywę z Generatora Pudełek.')
        return
    nazwy = [n for n in Gui.listWorkbenches() if 'surface' in n.lower() and 'studio' in n.lower()]
    if len(nazwy) != 1:
        QtWidgets.QMessageBox.warning(okno, 'Surface Studio', 'Nie znaleziono jednoznacznie środowiska Surface Studio. Sprawdź instalację dodatku.')
        return
    sciany = [n for n in wybor.SubElementNames if n.startswith('Face')]
    doc.openTransaction('Kopia do fakturowania')
    try:
        kopia = doc.addObject('Part::Feature', 'KopiaDoFakturowania')
        kopia.Label = obj.Label + ' – do fakturowania'
        kopia.Shape = obj.Shape.copy()
        doc.recompute()
        if kopia.Shape.isNull() or not kopia.Shape.isValid():
            raise ValueError('Niepoprawna geometria kopii')
        doc.commitTransaction()
    except Exception as blad:
        doc.abortTransaction()
        QtWidgets.QMessageBox.warning(okno, 'Surface Studio', str(blad))
        return
    Gui.Selection.clearSelection()
    if sciany:
        for n in sciany:
            Gui.Selection.addSelection(doc.Name, kopia.Name, n)
    else:
        Gui.Selection.addSelection(kopia)
    Gui.activateWorkbench(nazwy[0])
    App.Console.PrintMessage('Generator Pudełek: utworzono niezależną kopię. Oryginał zachowano; ukryj go przed oceną faktury. Eksportuj kopię osobno.\n')
