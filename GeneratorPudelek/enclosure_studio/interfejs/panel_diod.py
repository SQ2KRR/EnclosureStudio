"""Ustawienia świateł diod: wspólne dla całej płytki albo osobne dla każdej diody."""

import copy

from ..rdzen import dioda, podpowiedzi
from ..rdzen.wyprowadzenia import tryby
from .kontrolki import Komunikat, Liczba, Lista, Sekcja, Wybor, dymek, etykieta, guzik, nazwij, poziom
from .qt import QtWidgets
from enclosure_studio.jezyk import T, znak


def wiersz(opis, widzet, podpowiedz=""):
    nazwa = etykieta(opis, zawijaj=True)
    nazwij(widzet, opis)
    for w in (nazwa, widzet) if podpowiedz else ():
        dymek(w, podpowiedzi.tekst(podpowiedz))
    uklad = poziom(nazwa, widzet)
    uklad.setStretch(0, 2)
    uklad.setStretch(1, 3)
    return uklad


class SekcjaDiod(Sekcja):
    def __init__(self, sesja, styl, e, diody, osobne, przebuduj):
        """`osobne` to elementy, przy których użytkownik chciał ustawiać diody pojedynczo; pamięta je panel, nie projekt."""
        super().__init__(T("Diody na pokrywie"))
        self.osobne = osobne
        self.sesja, self.styl, self.e, self.przebuduj = sesja, styl, e, przebuduj
        osobno = e["id"] in self.osobne or len({str(e["zlacza"].get(z["id"])) for z in diody}) > 1
        if len(diody) > 1:
            pole = QtWidgets.QCheckBox(T("Ustaw każdą osobno"))
            pole.setChecked(osobno)
            dymek(pole, podpowiedzi.tekst("diody_osobno"))
            pole.clicked.connect(lambda v: self._rozdziel(bool(v), diody))
            self.dodaj(pole)
        for grupa in ([z] for z in diody) if osobno else [diody]:
            self._grupa(grupa)

    def _rozdziel(self, osobno, diody):
        (self.osobne.add if osobno else self.osobne.discard)(self.e["id"])
        if not osobno:
            # Ustawienia pierwszej diody przechodzą na pozostałe, więc znowu są jedną grupą.
            wzor = self.e["zlacza"].get(diody[0]["id"], {})
            self.sesja.zmien(lambda _: self.e["zlacza"].update({z["id"]: copy.deepcopy(wzor) for z in diody}))
        self.przebuduj()

    def _grupa(self, zlacza):
        z = zlacza[0]
        zapis = self.e["zlacza"].get(z["id"], {})
        tryb, self.q = zapis.get("tryb", z.get("domyslnie", "brak")), {**dioda.DOMYSLNE, **zapis.get("dioda", {})}
        lista = Lista(tryby("dioda"), tryb)
        lista.wybrano.connect(lambda v: self._zmien(zlacza, tryb=v))
        self.dodaj(etykieta(", ".join(q["nazwa"] for q in zlacza), zawijaj=True), wiersz(T("Światło"), lista, "swiatlo_diody"))
        self._rada(zlacza, tryb)
        if tryb in dioda.TRYBY:
            {"przeswit": self._przeswit, "swiatlowod": self._swiatlowod, "okienko": self._okienko}[tryb](zlacza)
            if len(zlacza) > 1 and tryb != "swiatlowod":
                self._pstryczek(zlacza, "przegroda", T("Przegroda między diodami"))
            self._znak(zlacza)

    def _zmien(self, zlacza, tryb=None, **nowe):
        def zmiana(_):
            for z in zlacza:
                zapis = self.e["zlacza"].setdefault(z["id"], {})
                if tryb:
                    zapis["tryb"] = tryb
                if nowe:
                    zapis.setdefault("dioda", {}).update(nowe)
        self.sesja.zmien(zmiana)

    def _rada(self, zlacza, tryb):
        plan = self.sesja.plan
        umieszczona = next((x for x in plan.umieszczone[self.e["id"]].zlacza if x.ident == zlacza[0]["id"]), None) if plan else None
        if umieszczona is None or umieszczona.sciana != "pokrywa":
            return
        zalecany, opis = dioda.zalecany(plan, plan.wnetrze.h - umieszczona.punkt[2])
        self.dodaj(etykieta(opis, "trzeci", True))
        if tryb != zalecany:
            self.dodaj(guzik(T("Użyj: {0}").format(tryby('dioda')[zalecany].lower()), lambda: self._zmien(zlacza, tryb=zalecany), "lekki", podpowiedzi.tekst("uzyj_swiatla")))

    # ---- pola poszczególnych sposobów

    def _liczba(self, zlacza, klucz, opis, od, do, zero=""):
        pole = Liczba(od, do, self.q[klucz])
        if zero:
            pole.setSpecialValueText(zero)
        pole.valueChanged.connect(lambda v: self._zmien(zlacza, **{klucz: v}))
        self.dodaj(wiersz(opis, pole, klucz))

    def _pstryczek(self, zlacza, klucz, opis):
        pole = QtWidgets.QCheckBox(opis)
        pole.setChecked(self.q[klucz])
        dymek(pole, podpowiedzi.tekst(klucz))
        pole.clicked.connect(lambda v: self._zmien(zlacza, **{klucz: bool(v)}))
        self.dodaj(pole)

    def _przeswit(self, zlacza):
        self._liczba(zlacza, "przeswit_gr", T("Grubość nad diodą"), 0.2, 2.0)
        self._liczba(zlacza, "okno_szer", T("Szerokość plamy"), 1.5, 10.0)
        barwa = Wybor(dioda.BARWY, self.sesja.projekt["parametry"]["barwa_pokrywy"], ciasny=True, podpowiedz=podpowiedzi.tekst("barwa_pokrywy"), opis=T("Materiał pokrywy"))
        barwa.wybrano.connect(lambda v: self.sesja.zmien(lambda p: p["parametry"].update(barwa_pokrywy=v)))
        self.dodaj(etykieta(T("Materiał pokrywy"), "drugi"), barwa)

    def _swiatlowod(self, zlacza):
        pret = Lista(dioda.PRETY, self.q["pret"])
        pret.wybrano.connect(lambda v: self._zmien(zlacza, pret=v))
        self.dodaj(wiersz(T("Pręt"), pret, "pret"))
        if self.q["pret"] == "drukowany":
            self._liczba(zlacza, "pret_sr", T("Średnica pręta"), 1.6, 5.0)
        g = dioda.grupa_diody(self.sesja.plan, self.e["id"], zlacza[0]["id"]) if self.sesja.plan else None
        if g and self.q["pret"] == "filament":
            self.dodaj(Komunikat(self.styl, "informacja", T("Utnij {0} × {1:.1f} mm przezroczystego filamentu.").format(len(zlacza), dioda.dlugosc_preta(g)).replace(".", znak(), 1)))

    def _okienko(self, zlacza):
        self._liczba(zlacza, "okno_szer", T("Szerokość okienka"), 1.5, 10.0)
        self._liczba(zlacza, "okno_dl", T("Długość okienka"), 0.0, 40.0, "dopasuj")
        self._pstryczek(zlacza, "wkladka", T("Przezroczysta wkładka"))
        if self.q["wkladka"]:
            self._liczba(zlacza, "wkladka_gr", T("Grubość wkładki"), 0.2, 3.0)

    def _znak(self, zlacza):
        znak = Lista(dioda.ZNAKI, self.q["znak"])
        znak.wybrano.connect(lambda v: self._zmien(zlacza, znak=v))
        self.dodaj(wiersz(T("Znak obok"), znak, "znak"))
        if self.q["znak"] == "tekst":
            tekst = QtWidgets.QLineEdit(self.q["znak_tekst"])
            tekst.setPlaceholderText(T("np. ŁADOWANIE"))
            dymek(tekst, podpowiedzi.tekst("podpis_swiatla"))
            tekst.editingFinished.connect(lambda: self._zmien(zlacza, znak_tekst=tekst.text()))
            self.dodaj(tekst)
        if self.q["znak"] != "brak":
            self._liczba(zlacza, "znak_wys", T("Wysokość znaku"), 3.0, 12.0)
