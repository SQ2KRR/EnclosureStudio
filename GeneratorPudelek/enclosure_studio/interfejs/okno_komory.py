"""Kreator komory bateryjnej, niezależny od planszy elektroniki."""
import json
from dataclasses import asdict
import FreeCAD as App
import FreeCADGui as Gui
from .qt import QtWidgets, QtCore
from ..rdzen.komora import Komora, OGNIWA, ZAMKNIECIA, UCHWYTY

class OknoKomory(QtWidgets.QDialog):
    def __init__(self, rodzic=None):
        super().__init__(rodzic)
        self.setWindowTitle("Generator Pudełek — komora bateryjna")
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
        typ=lista("typ","Typ ogniwa",{"18650":"18650 Li-ion","26650":"26650 Li-ion","AA":"AA / NiMH"},"Wybór wstawia wymiary nominalne; zmierz posiadane ogniwa.")
        liczba("liczba","Ogniwa szeregowo",1,3,1,"Ogniwa jedno za drugim, nie równolegle.",True)
        liczba("srednica","Średnica ogniwa [mm]",10,30,.1,"Największa rzeczywista średnica wraz z koszulką.")
        liczba("dlugosc","Długość ogniwa [mm]",40,85,.1,"Długość z wystającym biegunem i zabezpieczeniem.")
        liczba("luz","Luz średnicowy [mm]",.3,2,.1,"Łączny luz na średnicy, nie na stronę.")
        liczba("scianka","Ścianka min. [mm]",2.4,6,.2,"Grubość ścianki wokół zamka; rowek uszczelki może wymagać więcej.")
        liczba("sprezyna","Sprężyna po ściśnięciu [mm]",0,20,.5,"0 = sama blaszka; zmierz wysokość sprężyny przy docelowym nacisku.")
        liczba("styk","Średnica blaszki [mm]",3,27,.5,"Średnica kieszeni na metalową blaszkę lub podstawę sprężyny.")
        liczba("glebokosc_styku","Głębokość kieszeni [mm]",.3,1.5,.1,"Kieszeń na blaszkę, w dnie i osobnym krążku.")
        liczba("przewod","Średnica przewodu [mm]",.8,3,.1,"Średnica izolowanego przewodu wraz z luzem na przeciągnięcie.")
        lista("zamkniecie","Zamknięcie",ZAMKNIECIA,"Gwint o skoku 2 mm lub dwa występy bagnetowe.")
        lista("uchwyt","Obsługa korka",UCHWYTY,"Korek na monetę, za uchwyt lub z żłobkami.")
        liczba("luz_zamka","Luz zamka na stronę [mm]",.15,.5,.05,"Sprawdź na wydruku próbnego końca.")
        liczba("oring","Przekrój O-ringu [mm]",0,2.5,.1,"0 bez uszczelki; z uszczelką dobierz rzeczywisty wymiar przekroju 1–2,5 mm.")
        liczba("scisk","Ścisk O-ringu [%]",10,30,1,"Założenie do rowka czołowego, nie gwarancja szczelności.")
        self.wynik=QtWidgets.QLabel()
        self.wynik.setWordWrap(True)
        uklad.addWidget(self.wynik)
        ostrz=QtWidgets.QLabel("Komora pozostaje wentylowana przez wyprowadzenia przewodów. Nie jest szczelnym pakietem ani układem ochrony ogniw. Styk i sprężyna to zakupione części metalowe; krążek jest izolatorem.")
        ostrz.setWordWrap(True)
        uklad.addWidget(ostrz)
        pasek=QtWidgets.QHBoxLayout()
        for tekst,akcja,opis in (
            ("Wczytaj JSON…",self.wczytaj,"Wczytaj zapisane wymiary komory."),
            ("Zapisz JSON…",self.zapisz,"Zapisz parametry komory do ponownej edycji."),
            ("Utwórz bryły",self.utworz,"Tworzy trzy oddzielne bryły w nowym dokumencie FreeCAD."),
            ("Zamknij",self.reject,"Zamyka kreator.")):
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
            opis=f"Światło Ø {2*p.r:.2f} mm, korpus Ø {2*p.r_zew:.2f} × {p.czolo:.2f} mm. Ogniwa: {p.dl_ogniw:.1f} mm."
            if p.oring: opis+=f"\nO-ring: nominalna średnica wewnętrzna {2*p.r_oring-p.oring:.2f} mm, przekrój {p.oring:.2f} mm; rowek {p.szer_rowka:.2f} × {p.gleb_rowka:.2f} mm."
            self.wynik.setText(opis)
        except ValueError as e:self.wynik.setText(str(e))
    def blad(self,e):
        QtWidgets.QMessageBox.warning(self,"Komora bateryjna",str(e))
    def zapisz(self):
        try:
            p=self.parametry()
            plik,_=QtWidgets.QFileDialog.getSaveFileName(self,"Zapisz parametry","komora.json","JSON (*.json)")
            if plik:
                if not plik.lower().endswith(".json"): plik+=".json"
                with open(plik,"w",encoding="utf-8") as f:json.dump({"format":"KomoraBateryjna","schemat":1,"parametry":asdict(p)},f,ensure_ascii=False,indent=2)
        except Exception as e:self.blad(e)
    def wczytaj(self):
        try:
            plik,_=QtWidgets.QFileDialog.getOpenFileName(self,"Wczytaj parametry","","JSON (*.json)")
            if plik:
                with open(plik,encoding="utf-8") as f:d=json.load(f)
                if d.get("format")!="KomoraBateryjna" or d.get("schemat")!=1: raise ValueError("To nie jest obsługiwany projekt komory.")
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
            doc.openTransaction("Utworzenie komory bateryjnej")
            for k,s in bryly.items():
                ob=doc.addObject("Part::Feature",k)
                ob.Label={"Korpus":"Korpus komory","Korek":"Korek","Izolator_styku":"Krążek stykowy — izolator"}[k]
                ob.Shape=s
                ob.ViewObject.ShapeColor=(0.2,0.26,0.31) if k=="Korpus" else (0.8,0.23,0.15) if k=="Korek" else (0.85,0.85,0.75)
                ob.addProperty("App::PropertyString","ParametryKomory","Komora","Parametry do ponownego użycia w kreatorze.")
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
