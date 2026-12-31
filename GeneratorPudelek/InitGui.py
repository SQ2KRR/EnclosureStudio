import FreeCADGui as Gui


class EnclosureStudioWorkbench(Gui.Workbench):
    MenuText = "Generator Pudełek"

    def __init__(self):
        # FreeCAD wykonuje ten plik bez zmiennej __file__, więc ścieżkę podaje pakiet.
        from enclosure_studio import sciezka
        from enclosure_studio.jezyk import T, nazwa_z_dopiskiem
        self.__class__.MenuText = nazwa_z_dopiskiem(self.MenuText)
        self.__class__.ToolTip = T("Obudowy elektroniki do druku 3D: rozmieszczanie, mocowania, złącza i uszczelki TPU")
        self.__class__.Icon = sciezka("zasoby", "ikony", "obudowa.svg")

    def Initialize(self):
        from enclosure_studio.interfejs import komendy
        from enclosure_studio.jezyk import dodaj_menu_jezyka
        komendy.zarejestruj()
        self.appendMenu(self.MenuText, komendy.menu())
        dodaj_menu_jezyka(self, self.MenuText)

    def Activated(self):
        """Edytor otwiera się sam, ale dopiero gdy FreeCAD skończy przełączać środowisko i ułoży swoje okna."""
        from enclosure_studio.interfejs import komendy
        from enclosure_studio.interfejs.qt import QtCore
        QtCore.QTimer.singleShot(0, komendy.wejdz)

    def Deactivated(self):
        from enclosure_studio.interfejs import komendy
        komendy.wyjdz()

    def GetClassName(self):
        return "Gui::PythonWorkbench"


Gui.addWorkbench(EnclosureStudioWorkbench())
