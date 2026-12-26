import FreeCADGui as Gui


class EnclosureStudioWorkbench(Gui.Workbench):
    MenuText = "Enclosure Studio"
    ToolTip = "Obudowy elektroniki do druku 3D: rozmieszczanie, mocowania, złącza i uszczelki TPU"

    def __init__(self):
        # FreeCAD wykonuje ten plik bez zmiennej __file__, więc ścieżkę podaje pakiet.
        from enclosure_studio import sciezka
        self.__class__.Icon = sciezka("zasoby", "ikony", "obudowa.svg")

    def Initialize(self):
        from enclosure_studio.interfejs import komendy
        komendy.zarejestruj()
        self.appendToolbar("Enclosure Studio", komendy.PASEK)
        self.appendMenu("Enclosure Studio", komendy.menu())

    def GetClassName(self):
        return "Gui::PythonWorkbench"


Gui.addWorkbench(EnclosureStudioWorkbench())
