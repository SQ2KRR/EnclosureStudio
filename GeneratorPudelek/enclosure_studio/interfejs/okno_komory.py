"""Kreator komory bateryjnej, niezależny od planszy elektroniki."""
import json
from dataclasses import asdict
import FreeCAD as App
import FreeCADGui as Gui
from .qt import QtWidgets, QtCore
from ..rdzen.komora import Komora, OGNIWA, ZAMKNIECIA, UCHWYTY
from enclosure_studio.jezyk import T

class OknoKomory(QtWidgets.QDialog):
    def __init__(self, rodzic=None):
        super().__init__(rodzic)
        self.setWindowTitle(T("Generator Pudełek — komora bateryjna"))
        self.resize(550, 690)
        uklad = QtWidgets.QVBoxLayout(self)
        formularz = QtWidgets.QFormLayout()
        uklad.addLayout(formularz)
        self.pola = {}
        def lista(k, etykieta, opcje, opis):
            w = QtWidgets.QComboBox()
            for kod, tekst in opcje.items():
                w.addItem(tekst,kod)
            w.setToolTip(opis)
            formularz.addRow(etykieta,w)
            self.pola[k]=w
            return w
        def liczba(k, etykieta, minimum,maksimum,krok,opis,cal=False):
            w = QtWidgets.QSpinBox() if cal else QtWidgets.QDoubleSpinBox()
            w.setRange(minimum,maksimum)
            w.setSingleStep(krok)
            if not cal: w.setDecimals(2)
            w.setToolTip(opis)
            formularz.addRow(etykieta,w)
            self.pola[k]=w
        dom = Komora()
        typ=lista("typ",T("Typ ogniwa"),{"18650":"18650 Li-ion","26650":"26650 Li-ion","AA":"AA / NiMH"},T("Wybór wstawia wymiary nominalne; zmierz posiadane ogniwa."))
        liczba("liczba",T("Ogniwa szeregowo"),1,3,1,T("Ogniwa jedno za drugim, nie równolegle."),True)
        liczba("srednica",T("Średnica ogniwa [mm]"),10,30,.1,T("Największa rzeczywista średnica wraz z koszulką."))
        liczba("dlugosc",T("Długość ogniwa [mm]"),40,85,.1,T("Długość z wystającym biegunem i zabezpieczeniem."))
        liczba("luz",T("Luz średnicowy [mm]"),.3,2,.1,T("Łączny luz na średnicy, nie na stronę."))
        liczba("scianka",T("Ścianka min. [mm]"),2.4,6,.2,T("Grubość ścianki wokół zamka; rowek uszczelki może wymagać więcej."))
        liczba("sprezyna",T("Sprężyna po ściśnięciu [mm]"),0,20,.5,T("0 = sama blaszka; zmierz wysokość sprężyny przy docelowym nacisku."))
        liczba("styk",T("Średnica blaszki [mm]"),3,27,.5,T("Średnica kieszeni na metalową blaszkę lub podstawę sprężyny."))
        liczba("glebokosc_styku",T("Głębokość kieszeni [mm]"),.3,1.5,.1,T("Kieszeń na blaszkę, w dnie i osobnym krążku."))
        liczba("przewod",T("Średnica przewodu [mm]"),.8,3,.1,T("Średnica izolowanego przewodu wraz z luzem na przeciągnięcie."))
        lista("zamkniecie",T("Zamknięcie"),ZAMKNIECIA,T("Gwint o skoku 2 mm lub dwa występy bagnetowe."))
        lista("uchwyt",T("Obsługa korka"),UCHWYTY,T("Korek na monetę, za uchwyt lub z żłobkami."))
        liczba("luz_zamka",T("Luz zamka na stronę [mm]"),.15,.5,.05,T("Sprawdź na wydruku próbnego końca."))
        liczba("oring",T("Przekrój O-ringu [mm]"),0,2.5,.1,T("0 bez uszczelki; z uszczelką dobierz rzeczywisty wymiar przekroju 1–2,5 mm."))
        liczba("scisk",T("Ścisk O-ringu [%]"),10,30,1,T("Założenie do rowka czołowego, nie gwarancja szczelności."))
        self.wynik=QtWidgets.QLabel()
        self.wynik.setWordWrap(True)
        uklad.addWidget(self.wynik)
        ostrz=QtWidgets.QLabel(T("Komora pozostaje wentylowana przez wyprowadzenia przewodów. Nie jest szczelnym pakietem ani układem ochrony ogniw. Styk i sprężyna to zakupione części metalowe; krążek jest izolatorem."))
        ostrz.setWordWrap(True)
        uklad.addWidget(ostrz)
        pasek=QtWidgets.QHBoxLayout()
        for tekst,akcja,opis in (
            (T("Wczytaj JSON…"),self.wczytaj,T("Wczytaj zapisane wymiary komory.")),
            (T("Zapisz JSON…"),self.zapisz,T("Zapisz parametry komory do ponownej edycji.")),
            (T("Utwórz bryły"),self.utworz,T("Tworzy trzy oddzielne bryły w nowym dokumencie FreeCAD.")),
            (T("Zamknij"),self.reject,T("Zamyka kreator."))):
            b=QtWidgets.QPushButton(tekst);b.setToolTip(opis);b.clicked.connect(akcja);pasek.addWidget(b)
        uklad.addLayout(pasek)
        self.ustaw(dom)
        typ.currentIndexChanged.connect(self.zmien_typ)
        for w in self.pola.values():
            if isinstance(w,QtWidgets.QComboBox): w.currentIndexChanged.connect(self.odswiez)
            else: w.valueChanged.connect(self.odswiez)
        self.odswiez()

    def zmien_typ(self,*_):
        sr,dl=OGNIWA[self.pola["typ"].currentData()]
        self.pola["srednica"].setValue(sr);self.pola["dlugosc"].setValue(dl)
        self.pola["styk"].setValue(min(self.pola["styk"].value(),sr-3))
    def ustaw(self,p):
        for k,v in asdict(p).items():
            w=self.pola[k];w.blockSignals(True)
            if isinstance(w,QtWidgets.QComboBox): w.setCurrentIndex(w.findData(v))
            else: w.setValue(v)
            w.blockSignals(False)
        self.odswiez()
    def parametry(self):
        return Komora(**{k:w.currentData() if isinstance(w,QtWidgets.QComboBox) else w.value() for k,w in self.pola.items()}).sprawdz()
    def odswiez(self,*_):
        try:
            p=self.parametry()
            opis=T("Światło Ø {0:.2f} mm, korpus Ø {1:.2f} × {2:.2f} mm. Ogniwa: {3:.1f} mm.").format(2*p.r, 2*p.r_zew, p.czolo, p.dl_ogniw)
            if p.oring: opis+=T("\nO-ring: nominalna średnica wewnętrzna {0:.2f} mm, przekrój {1:.2f} mm; rowek {2:.2f} × {3:.2f} mm.").format(2*p.r_oring-p.oring, p.oring, p.szer_rowka, p.gleb_rowka)
            self.wynik.setText(opis)
        except ValueError as e:self.wynik.setText(str(e))
    def blad(self,e):
        QtWidgets.QMessageBox.warning(self,T("Komora bateryjna"),str(e))
    def zapisz(self):
        try:
            p=self.parametry()
            plik,_=QtWidgets.QFileDialog.getSaveFileName(self,T("Zapisz parametry"),"komora.json","JSON (*.json)")
            if plik:
                if not plik.lower().endswith(".json"): plik+=".json"
                with open(plik,"w",encoding="utf-8") as f:json.dump({"format":"KomoraBateryjna","schemat":1,"parametry":asdict(p)},f,ensure_ascii=False,indent=2)
        except Exception as e:self.blad(e)
    def wczytaj(self):
        try:
            plik,_=QtWidgets.QFileDialog.getOpenFileName(self,T("Wczytaj parametry"),"","JSON (*.json)")
            if plik:
                with open(plik,encoding="utf-8") as f:d=json.load(f)
                if d.get("format")!="KomoraBateryjna" or d.get("schemat")!=1: raise ValueError(T("To nie jest obsługiwany projekt komory."))
                self.ustaw(Komora(**d["parametry"]).sprawdz())
        except Exception as e:self.blad(e)
    def utworz(self):
        doc=None
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.WaitCursor)
        try:
            from ..bryly.komora import zbuduj
            p=self.parametry()
            bryly=zbuduj(p)
            doc=App.newDocument("KomoraBateryjna")
            doc.openTransaction(T("Utworzenie komory bateryjnej"))
            for k,s in bryly.items():
                ob=doc.addObject("Part::Feature",k)
                ob.Label={"Korpus":T("Korpus komory"),"Korek":T("Korek"),"Izolator_styku":T("Krążek stykowy — izolator")}[k]
                ob.Shape=s
                ob.ViewObject.ShapeColor=(0.2,0.26,0.31) if k=="Korpus" else (0.8,0.23,0.15) if k=="Korek" else (0.85,0.85,0.75)
                ob.addProperty("App::PropertyString","ParametryKomory",T("Komora"),T("Parametry do ponownego użycia w kreatorze."))
                ob.ParametryKomory=json.dumps(asdict(p),ensure_ascii=False)
                ob.setEditorMode("ParametryKomory",1)
            doc.recompute();doc.commitTransaction()
            Gui.activeDocument().activeView().viewAxonometric();Gui.activeDocument().activeView().fitAll()
            self.accept()
        except Exception as e:
            if doc: App.closeDocument(doc.Name)
            self.blad(e)
        finally:QtWidgets.QApplication.restoreOverrideCursor()

def otworz():
    okno=OknoKomory(Gui.getMainWindow())
    okno.exec() if hasattr(okno,"exec") else okno.exec_()
