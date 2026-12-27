"""Zakładka „Element”: położenie, montaż, złącza, blokady i wymiary zaznaczonego podzespołu."""

import os

from ..dokument import eksport, srodowisko
from ..rdzen import biblioteka as bib
from ..rdzen import gniazdo_anteny, klapka, mocowania, na_wprost, projekt as pr, przewody, przycisk, uszczelka_zlacza, uszczelki_otworow, zasilanie, zlacze_studio
from ..rdzen.podpowiedzi import tekst as T
from ..rdzen.rura_wnetrze import NIEDOSTEPNE
from ..rdzen.przestrzen import NAZWY_POSTAW, NAZWY_SCIAN
from ..rdzen.wnetrze import BOCZNE
from ..rdzen.wkrety import do_wyboru
from ..rdzen.wyprowadzenia import tryby
from .panel_diod import SekcjaDiod, wiersz
from .kontrolki import Karta, Komunikat, Liczba, Lista, Sekcja, Wybor, dymek, etykieta, guzik, oproznij, pion, poziom, przewijana, wielka, wskaz
from .panel_rury import na_osi, wiersze_montazu
from .qt import QtCore, QtWidgets

FILTR_ZLACZA = "Złącze anteny (*.json)"
MONTAZ = {"dno": "na dnie", "pokrywa": "na pokrywie", "x-": "na lewej ściance", "x+": "na prawej ściance",
          "y-": "na przedniej ściance", "y+": "na tylnej ściance"}
NAZWY_TRYBOW = {"okno": {"auto": "Okno w pokrywie", "brak": "Bez okna"}, "dostep": {"auto": "Otwór na wkrętak", "przycisk": "Drukowany przycisk", "brak": "Bez otworu"}}
TRYBY_BOCZNE = {"dlawik": {"auto": "Gwintowany otwór", "brak": "Bez otworu"}, "regulacja": {"auto": "Otwór na wkrętak", "brak": "Bez otworu"}}
PRZEZNACZENIA = {"dlawik_pg": "Przewód: dławik PG", "dlawik_m": "Przewód: dławik metryczny", "gniazdo_anteny_g12": "Wyjście antenowe (G 1/2)", "sma_panelowe": "Gniazdo SMA", "gniazdo_gwintowane": "Gniazdo na nakrętkę (N, BNC, GX, M)"}
MIEJSCA_STEROWANIA = {"pokrywa": "w pokrywie", "y-": "w przedniej ściance", "y+": "w tylnej ściance", "x-": "w lewej ściance", "x+": "w prawej ściance"}
MIEJSCA_W_RURZE = {"x-": "w lewym dekielku", "x+": "w prawym dekielku", "pokrywa": "na boku, z góry", "y-": "na boku, z przodu", "y+": "na boku, z tyłu"}
BLOKADY = {"pozycja": "Położenie", "kat": "Obrót", "wysokosc": "Wysokość", "zlacza": "Ścianki złączy"}
WYROWNANIA = (("lewo", "Lewe"), ("srodek_x", "Oś X"), ("prawo", "Prawe"), ("dol", "Dolne"), ("srodek_y", "Oś Y"), ("gora", "Górne"))


def wybor_wyprowadzenia(sesja, e, z):
    """Lista sposobów wyprowadzenia złącza `z` (opis z biblioteki); zmiana od razu trafia do projektu."""
    opcje = NAZWY_TRYBOW.get(z["rodzaj"]) or TRYBY_BOCZNE.get(z["rodzaj"]) or tryby(z["rodzaj"], bool(z.get("wtyczka")))
    lista = Lista(opcje, e["zlacza"].get(z["id"], {}).get("tryb", z.get("domyslnie", "auto")))
    lista.wybrano.connect(lambda v: sesja.zmien(lambda _: e["zlacza"].setdefault(z["id"], {}).update(tryb=v)))
    return lista


def wybor_scianki(sesja, e, z, biezaca):
    opcje = {b: NAZWY_SCIAN[b] for b in BOCZNE}
    if sesja.rurowa:
        # Złącze płytki wychodzi tylko przez dekielek, a dławik może też stanąć na boku.
        opcje = {b: MIEJSCA_W_RURZE[b] for b in (BOCZNE if z.get("panelowe") else ("x-", "x+"))}
    lista = Lista(opcje, biezaca)
    lista.setEnabled(not (e["blokady"].get("kat") or e["blokady"].get("zlacza")))
    lista.wybrano.connect(lambda v: sesja.ustaw_sciane_zlacza(e["id"], z["id"], v))
    return lista


def wybor_miejsca(sesja, e, z):
    """Pokrętło, przycisk albo antena siedzi w pokrywie lub w ściance; jeden wybór zmienia i montaż, i ułożenie."""
    miejsce = Lista(MIEJSCA_W_RURZE if sesja.rurowa else MIEJSCA_STEROWANIA, z.sciana if z else "pokrywa")
    miejsce.setEnabled(not e["blokady"].get("pozycja"))
    miejsce.wybrano.connect(lambda v: sesja.przenies_sterowanie(e["id"], v))
    return miejsce


def wiersze_uszczelki(sesja, e, z):
    """Uszczelka TPU w kształcie złącza; wybory trafiają do ustawień tego jednego złącza."""
    rodzaj = uszczelki_otworow.rodzaj(sesja.projekt["parametry"], z)
    if not rodzaj and not uszczelki_otworow.wylaczona(z):
        return

    def zmien(**nowe):
        sesja.zmien(lambda _: e["zlacza"].setdefault(z.ident, {}).setdefault("uszczelka", {}).update(nowe))

    wybor = Lista({"auto": uszczelki_otworow.RODZAJE.get(rodzaj, "Dopasowana do złącza"), "brak": "Bez uszczelki"}, "auto" if rodzaj else "brak")
    wybor.wybrano.connect(lambda v: zmien(rodzaj=v))
    yield wiersz("Uszczelka", wybor, "uszczelka_zlacza")
    if rodzaj == "mankiet":
        ksztalt = Lista(uszczelki_otworow.KSZTALTY, z.ustawienia.get("uszczelka", {}).get("ksztalt", "dopasowany"))
        ksztalt.wybrano.connect(lambda v: zmien(ksztalt=v))
        yield wiersz("Kształt", ksztalt, "uszczelka_ksztalt")
    domyslne = {"mankiet": uszczelki_otworow.GR_MANKIETU, "podkladka": uszczelki_otworow.GR_PODKLADKI, "ramka": uszczelki_otworow.GR_RAMKI}
    if rodzaj in domyslne:
        opis, klucz = ("Grubość ścianki", "uszczelka_scianka") if rodzaj == "mankiet" else ("Grubość", "uszczelka_grubosc")
        yield _liczba_uszczelki(z, zmien, "gr", opis, domyslne[rodzaj], klucz)
    if rodzaj in ("mankiet", "podkladka"):
        yield _liczba_uszczelki(z, zmien, "obcisk", "Obcisk", uszczelki_otworow.OBCISK, "uszczelka_obcisk")


def _liczba_uszczelki(z, zmien, pole, opis, domyslna, podpowiedz):
    liczba = Liczba(*uszczelki_otworow.ZAKRESY[pole], uszczelki_otworow.ustawienie(z, pole, domyslna), krok=0.05)
    liczba.valueChanged.connect(lambda v: zmien(**{pole: v}))
    return wiersz(opis, liczba, podpowiedz)


class PanelElementu(QtWidgets.QWidget):
    def __init__(self, sesja, styl):
        super().__init__()
        self.sesja, self.styl = sesja, styl
        self.tresc = pion(odstep=8)
        self.setLayout(pion(przewijana(self.tresc)))
        self.pozycje, self.pokazany, self.osobne_diody, self.zlacza = {}, None, set(), {}
        sesja.zmieniono.connect(self.odswiez)
        sesja.zaznaczono.connect(self.zbuduj)
        sesja.wskazano_zlacze.connect(self.pokaz_zlacze)
        self.zbuduj()

    def odswiez(self):
        """W trakcie przeciągania zmieniają się tylko liczby, więc nie przebudowujemy całej strony."""
        klucz = self._klucz()
        if klucz != self.pokazany:
            self.zbuduj()
            return
        zaznaczone = self.sesja.zaznaczone_elementy
        if len(zaznaczone) == 1:
            for pole, liczba in self.pozycje.items():
                if not liczba.hasFocus():
                    liczba.ustaw_cicho(zaznaczone[0][pole])

    def _klucz(self):
        """Wszystko poza położeniem: zmiana tych pól wymaga przebudowania strony."""
        zaznaczone = self.sesja.zaznaczone_elementy
        definicje = self.sesja.projekt["definicje"]
        stan = [str({k: v for k, v in e.items() if k not in ("x", "y", "z", "kat")}) + str(definicje[e["typ"]]) for e in zaznaczone]
        return (tuple(self.sesja.zaznaczenie), tuple(stan), len(self.sesja.projekt["elementy"]), str(self.sesja.projekt["przewody"]))

    def zbuduj(self):
        self.pokazany, self.pozycje, self.zlacza = self._klucz(), {}, {}
        oproznij(self.tresc)
        zaznaczone = self.sesja.zaznaczone_elementy
        przewod = next((p for p in self.sesja.projekt["przewody"] if p["id"] in self.sesja.zaznaczenie), None)
        if len(zaznaczone) == 1:
            self._jeden(zaznaczone[0])
        elif zaznaczone:
            self._wiele(zaznaczone)
        elif przewod:
            self._przewod(przewod)
        else:
            self._nic()
        self.tresc.addStretch(1)

    # ---- brak zaznaczenia i kilka elementów

    def _nic(self):
        self.tresc.addWidget(etykieta("Kliknij element na planszy, żeby zmienić jego położenie, mocowanie i wymiary.", "drugi", True))
        for e in self.sesja.projekt["elementy"]:
            k = Karta(pion(etykieta(e["nazwa"]), etykieta(self.sesja.projekt["definicje"][e["typ"]]["nazwa"], "trzeci", True), odstep=0))
            dymek(k, T("zaznacz_na_planszy"))
            k.klik.connect(lambda i=e["id"]: self.sesja.zaznacz([i]))
            self.tresc.addWidget(k)
        s = Sekcja("Przewody")
        for p in self.sesja.projekt["przewody"]:
            k = Karta(pion(etykieta(p["nazwa"])))
            dymek(k, T("zaznacz_na_planszy"))
            k.klik.connect(lambda i=p["id"]: self.sesja.zaznacz([i]))
            s.dodaj(k)
        s.dodaj(etykieta("Zaznacz dwa elementy, żeby połączyć je przewodem.", "trzeci", True))
        self.tresc.addWidget(s)

    def _wiele(self, zaznaczone):
        self.tresc.addWidget(etykieta(f"Zaznaczono: {len(zaznaczone)}", "tytul"))
        siatka = QtWidgets.QGridLayout()
        siatka.setSpacing(4)
        for i, (sposob, opis) in enumerate(WYROWNANIA):
            siatka.addWidget(guzik(opis, lambda s=sposob: self.sesja.wyrownaj(s), podpowiedz=T(f"wyrownaj_{sposob}")), i // 3, i % 3)
        self.tresc.addWidget(Sekcja("Wyrównaj").dodaj(siatka))
        if len(zaznaczone) == 2:
            self.tresc.addWidget(guzik("Połącz przewodem", lambda: self._polacz(zaznaczone), podpowiedz=T("polacz_przewodem")))
        self.tresc.addWidget(guzik("Usuń zaznaczone", self.sesja.usun_zaznaczone, podpowiedz=T("usun")))

    def _polacz(self, para):
        konce = []
        for e in para:
            przylacza = self.sesja.projekt["definicje"][e["typ"]].get("przylacza", [])
            if not przylacza:
                self.tresc.insertWidget(1, Komunikat(self.styl, "ostrzezenie", f"{e['nazwa']} nie ma w bibliotece punktu przyłączenia przewodów."))
                return
            konce.append([e["id"], przylacza[0]["id"]])
        nowy = {}
        nazwa = f"{para[0]['nazwa']} – {para[1]['nazwa']}"
        self.sesja.zmien(lambda p: nowy.update(przewody.nowy(p, *konce, nazwa=nazwa)))
        self.sesja.zaznacz([nowy["id"]])

    # ---- przewód

    def _przewod(self, p):
        nazwa = dymek(QtWidgets.QLineEdit(p["nazwa"]), T("nazwa_przewodu"))
        nazwa.editingFinished.connect(lambda: self.sesja.zmien(lambda _: p.update(nazwa=nazwa.text())))
        self.tresc.addWidget(nazwa)
        punkty = przewody.trasa(p, self.sesja.plan.umieszczone) if self.sesja.plan else None
        if punkty:
            dlugosc, _ = przewody.ocen(p, punkty)
            self.tresc.addWidget(etykieta(f"Długość do odcięcia: {dlugosc:.0f} mm (z zapasem {p['zapas']:g} mm)", "drugi", True))
        for klucz, opis, od, do in (("srednica", "Średnica wiązki", 0.5, 15), ("promien", "Promień gięcia", 1, 60), ("zapas", "Zapas montażowy", 0, 100)):
            liczba = Liczba(od, do, p[klucz])
            liczba.valueChanged.connect(lambda v, k=klucz: self.sesja.zmien(lambda _: p.update({k: v})))
            self.tresc.addLayout(wiersz(opis, liczba, f"przewod_{klucz}"))
        for koniec, opis in (("od", "Początek"), ("do", "Koniec")):
            self._wybor_przylacza(p, koniec, opis)
        self._punkty_przewodu(p)
        self.tresc.addWidget(guzik("Usuń przewód", self.sesja.usun_zaznaczone, podpowiedz=T("usun")))

    def _wybor_przylacza(self, p, koniec, opis):
        e = self.sesja.element(p[koniec][0])
        if not e:
            return
        opcje = {q["id"]: q["nazwa"] for q in self.sesja.projekt["definicje"][e["typ"]].get("przylacza", [])}
        lista = Lista(opcje, p[koniec][1])
        lista.wybrano.connect(lambda v: self.sesja.zmien(lambda _: p[koniec].__setitem__(1, v)))
        self.tresc.addLayout(wiersz(f"{opis}: {e['nazwa']}", lista, "przewod_koniec"))

    def _punkty_przewodu(self, p):
        s = Sekcja("Trasa")
        auto = QtWidgets.QCheckBox("Prowadź automatycznie")
        auto.setChecked(bool(p.get("auto")))
        dymek(auto, T("trasa_auto"))
        auto.clicked.connect(lambda v: self.sesja.zmien(lambda _: p.update(auto=bool(v))))
        s.dodaj(auto, etykieta("Kliknij przewód dwukrotnie, żeby dodać punkt, i przeciągnij go w dowolnym widoku. Trasa staje się wtedy ręczna.", "trzeci", True))
        for i, punkt in enumerate(p["punkty"]):
            pola = [Liczba(-500, 500, punkt[n], "", 1, 1.0) for n in range(3)]
            for n, pole in enumerate(pola):
                pole.setMinimumWidth(58)
                dymek(pole, T("punkt_trasy"))
                pole.valueChanged.connect(lambda v, a=i, b=n: self.sesja.zmien(lambda _: (p.update(auto=False), p["punkty"][a].__setitem__(b, v))))
            s.dodaj(poziom(*pola, guzik("Usuń", lambda a=i: self.sesja.zmien(lambda _: (p.update(auto=False), p["punkty"].pop(a))), "lekki", T("usun_punkt")), odstep=4))
        self.tresc.addWidget(s)

    # ---- jeden element

    def _jeden(self, e):
        d = self.sesja.projekt["definicje"][e["typ"]]
        nazwa = dymek(QtWidgets.QLineEdit(e["nazwa"]), T("nazwa_elementu"))
        nazwa.editingFinished.connect(lambda: nazwa.text() != e["nazwa"] and self.sesja.zmien(lambda _: e.update(nazwa=nazwa.text() or d["skrot"])))
        self.tresc.addWidget(nazwa)
        self._wymiana(e, d)
        self._przeznaczenie(e)
        self._wariant(e, d)
        self._napiecie(e, d)
        self._polozenie(e)
        if any(z["rodzaj"] in ("sterowanie", gniazdo_anteny.RODZAJ) for z in d.get("zlacza", [])):
            self._sterowanie(e)
        else:
            if any(z.get("panelowe") and z["rodzaj"] != "dlawik" for z in d.get("zlacza", [])):
                self._miejsce(e)
            else:
                self._montaz(e, d)
            diody = [z for z in d.get("zlacza", []) if z.get("sygnal") == "dioda"]
            if len(d.get("zlacza", [])) > len(diody):
                self._zlacza(e, [z for z in d["zlacza"] if z not in diody])
            if diody:
                self.tresc.addWidget(SekcjaDiod(self.sesja, self.styl, e, diody, self.osobne_diody, self.zbuduj))
        self._wymiary(e, d)
        if d.get("uwagi"):
            s = Sekcja("Uwagi o podzespole", False)
            for u in d["uwagi"]:
                s.dodaj(Komunikat(self.styl, "informacja", u))
            self.tresc.addWidget(s)
        self.tresc.addLayout(poziom(guzik("Powiel", self.sesja.powiel, podpowiedz=T("powiel")), guzik("Usuń", self.sesja.usun_zaznaczone, podpowiedz=T("usun"))))

    def _wymiana(self, e, d):
        zamienniki = {q["id"]: q["nazwa"] for q in self.sesja.biblioteka.podzespoly.values()
                      if q["kategoria"] == d["kategoria"] and self.sesja.biblioteka.na_liscie(q)}
        zamienniki.setdefault(d["id"], d["nazwa"])
        lista = Lista(zamienniki, d["id"], T("wymiana"), "Podzespół")
        lista.wybrano.connect(lambda typ: typ != d["id"] and self.sesja.zmien(lambda p: pr.wymien_typ(p, e["id"], self.sesja.biblioteka.podzespoly[typ])))
        self.tresc.addWidget(lista)
        nowszy = self.sesja.biblioteka.podzespoly.get(d["id"])
        if nowszy and pr.jest_nowszy_opis(self.sesja.projekt, nowszy):
            self.tresc.addWidget(guzik("Odśwież z biblioteki", lambda: self.sesja.zmien(lambda p: pr.odswiez_opis(p, nowszy)),
                                       podpowiedz=T("odswiez_opis")))

    def _przeznaczenie(self, e):
        """Przepust w ściance można przeznaczyć na przewód albo na antenę bez usuwania i dodawania elementu."""
        if e["typ"] not in PRZEZNACZENIA:
            return
        lista = Lista(PRZEZNACZENIA, e["typ"])
        lista.wybrano.connect(lambda typ: typ != e["typ"] and self.sesja.przeznacz_przepust(e["id"], typ))
        self.tresc.addLayout(wiersz("Przeznaczenie", lista, "przeznaczenie"))

    def _wariant(self, e, d):
        if not d.get("warianty"):
            return
        nazwa, biezacy = d.get("warianty_nazwa", "Rozmiar"), bib.wariant(d, e)
        lista = Lista({w["nazwa"]: w["nazwa"] for w in d["warianty"]}, biezacy["nazwa"])
        lista.wybrano.connect(lambda n: self.sesja.zmien(lambda p: pr.ustaw_wariant(p, e["id"], n)))
        self.tresc.addLayout(wiersz(nazwa, lista, nazwa.lower()))
        if biezacy.get("ochrona") is False:
            ochrona = QtWidgets.QCheckBox("Mam osobną płytkę ochronną")
            dymek(ochrona, T("osobna_ochrona"))
            ochrona.setChecked(bool(e.get("osobna_ochrona")))
            ochrona.clicked.connect(lambda v: self.sesja.zmien(lambda _: e.update(osobna_ochrona=bool(v))))
            self.tresc.addWidget(ochrona)

    def _napiecie(self, e, d):
        n = d.get("napiecie")
        if not n:
            return
        wybrane, zmien = zasilanie.napiecie(e, d), lambda v: self.sesja.zmien(lambda _: e.update(napiecie=float(v)))
        if "zakres" in n:
            pole = Liczba(*n["zakres"], wybrane, "V", 1, 0.5)
            pole.valueChanged.connect(zmien)
        else:
            pole = Lista({f"{v:g}": f"{v:g} V" for v, _ in n["nastawy"]}, f"{wybrane:g}")
            pole.setEnabled(len(n["nastawy"]) > 1)
            pole.wybrano.connect(zmien)
        self.tresc.addLayout(wiersz("Napięcie", pole, "napiecie"))
        self.tresc.addWidget(etykieta(zasilanie.jak_ustawic(e, d), "trzeci", True))

    def _polozenie(self, e):
        s = Sekcja("Położenie")
        opis_z = "Od szuflady" if self.sesja.rurowa else "Od pokrywy" if e["montaz"] == "pokrywa" else "Od dna"
        for pole, opis, blokada in (("x", "X środka", "pozycja"), ("y", "Y środka", "pozycja"), ("z", opis_z, "wysokosc"), ("kat", "Obrót", "kat")):
            stopnie = pole == "kat"
            liczba = Liczba(-360 if stopnie else -500, 360 if stopnie else 500, e[pole], "°" if stopnie else "mm", 1 if stopnie else 2, 90 if stopnie else 1.0)
            liczba.setEnabled(not e["blokady"].get(blokada))
            liczba.valueChanged.connect(lambda v, k=pole: self.sesja.zmien(lambda _: e.update({k: v})))
            self.pozycje[pole] = liczba
            s.dodaj(wiersz(opis, liczba, f"polozenie_{pole}"))
        s.dodaj(poziom(guzik("Obróć −90°", lambda: self.sesja.obroc(-90), podpowiedz=T("obroc")), guzik("Obróć +90°", lambda: self.sesja.obroc(90), podpowiedz=T("obroc"))))
        siatka = QtWidgets.QGridLayout()
        for i, (klucz, opis) in enumerate(BLOKADY.items()):
            c = dymek(QtWidgets.QCheckBox(opis), T(f"blokada_{klucz}"))
            c.setChecked(bool(e["blokady"].get(klucz)))
            c.toggled.connect(lambda v, k=klucz: self.sesja.zmien(lambda _: e["blokady"].update({k: v})))
            siatka.addWidget(c, i // 2, i % 2)
        s.dodaj(etykieta("Zablokuj", "drugi"), siatka)
        self.tresc.addWidget(s)

    def _miejsce(self, e):
        """Gniazdo SMA, N albo GX siedzi w ściance, w pokrywie albo w dekielku rury."""
        z = self.sesja.plan.umieszczone[e["id"]].zlacza[0] if self.sesja.plan else None
        s = Sekcja("Umieszczenie").dodaj(wiersz("Miejsce", wybor_miejsca(self.sesja, e, z), "miejsce_sterowania"))
        if z and self.sesja.rurowa and z.sciana in ("x-", "x+"):
            s.dodaj(na_osi(self.sesja, e))
        self.tresc.addWidget(s)

    def _sterowanie(self, e):
        z = self.sesja.plan.umieszczone[e["id"]].zlacza[0] if self.sesja.plan else None
        s = Sekcja("Umieszczenie").dodaj(wiersz("Miejsce", wybor_miejsca(self.sesja, e, z), "miejsce_sterowania"))
        if z and self.sesja.rurowa and z.sciana in ("x-", "x+"):
            s.dodaj(na_osi(self.sesja, e))
        elif z and z.sciana in BOCZNE and not self.sesja.rurowa:
            s.dodaj(guzik("Dosuń do ścianki", lambda: self.sesja.dosun_do_sciany(e["id"], z.ident), podpowiedz=T("dosun_do_scianki")))
        if z and z.rodzaj == gniazdo_anteny.RODZAJ:
            s.dodaj(etykieta("Przewód anteny podłącz do płytki dopiero po wkręceniu anteny: obraca się razem z nią. Przy złączu SMA płytki wybierz „Wtyczka w środku obudowy”.", "trzeci", True))
        else:
            s.dodaj(etykieta("Otwór, wnękę i gałkę zmienisz w sekcji „Wymiary”. Wymiary z biblioteki to założenia, zmierz swój element.", "trzeci", True))
        if z and z.rodzaj == gniazdo_anteny.RODZAJ:
            s.dodaj(poziom(guzik("Wczytaj z dodatku do anten…", lambda: self._wczytaj_zlacze(e), podpowiedz=T("wczytaj_zlacze_anteny")),
                           guzik("Zapisz dla dodatku do anten…", lambda: self._zapisz_zlacze(e), podpowiedz=T("zapisz_zlacze_anteny"))))
        self.tresc.addWidget(s)
        uszczelka = list(wiersze_uszczelki(self.sesja, e, z)) if z else []
        if uszczelka:
            self.zlacza[z.ident] = u = Sekcja("Uszczelka TPU").dodaj(*uszczelka)
            self.tresc.addWidget(u)

    def _zapisz_zlacze(self, e):
        start = os.path.join(srodowisko.katalog_projektow(), eksport.nazwa_pliku("zlacze anteny") + ".json")
        plik, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Zapisz złącze anteny", start, FILTR_ZLACZA)
        if plik:
            self.zapisz_zlacze_w(e, plik)

    def zapisz_zlacze_w(self, e, plik):
        try:
            z = zlacze_studio.z_gniazda(self.sesja.projekt["parametry"], self.sesja.plan.umieszczone[e["id"]].postac.w)
            with open(plik, "w", encoding="utf-8") as f:
                f.write(zlacze_studio.do_json(z) + "\n")
        except (OSError, zlacze_studio.BladDefinicji) as blad:
            QtWidgets.QMessageBox.warning(self, "Nie zapisano złącza", str(blad))

    def _wczytaj_zlacze(self, e):
        plik, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Wczytaj złącze anteny", srodowisko.katalog_projektow(), FILTR_ZLACZA)
        if plik:
            self.wczytaj_zlacze_z(e, plik)

    def wczytaj_zlacze_z(self, e, plik):
        try:
            with open(plik, encoding="utf-8") as f:
                z = zlacze_studio.z_json(f.read())
        except (OSError, UnicodeDecodeError, zlacze_studio.BladDefinicji) as blad:
            QtWidgets.QMessageBox.warning(self, "Nie wczytano złącza", str(blad))
            return
        uwagi = []
        self.sesja.zmien(lambda p: uwagi.extend(zlacze_studio.wpisz(p, e["id"], z)))
        if uwagi:
            QtWidgets.QMessageBox.information(self, "Złącze anteny", "\n".join(q[:1].upper() + q[1:] + "." for q in uwagi))

    def _montaz(self, e, d):
        s, m = Sekcja("Mocowanie"), {**d["mocowanie"], **e["mocowanie"]}
        if self.sesja.rurowa:
            self._montaz_w_rurze(s, e, d, m)
            return
        montaz = Lista(MONTAZ, e["montaz"])
        montaz.wybrano.connect(lambda v: self._zmien_montaz(e, v))
        postawa = Lista(NAZWY_POSTAW, e["postawa"])
        postawa.wybrano.connect(lambda v: self.sesja.zmien(lambda _: e.update(postawa=v)))
        rodzaj = Lista({k: mocowania.NAZWY[k] for k in mocowania.dostepne(d, e["montaz"])}, m["rodzaj"])
        rodzaj.wybrano.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(rodzaj=v)))
        s.dodaj(wiersz("Montaż", montaz, "montaz"), wiersz("Ułożenie", postawa, "postawa"), wiersz("Sposób", rodzaj, "sposob"))
        if m["rodzaj"] in ("slupki", "wsporniki", "dociski", "polka", "ramka", "przez_pokrywe"):
            wkret = Lista(do_wyboru(self.sesja.projekt["wkrety"], m.get("wkret")), m.get("wkret"))
            wkret.wybrano.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(wkret=v)))
            s.dodaj(wiersz("Wkręt", wkret, "wkret"), *self._opis_wkretow(e))
        if any(z.get("rodzaj") == "okno" for z in d.get("zlacza", [])):
            dopasuj = dymek(QtWidgets.QCheckBox("Dopasuj słupki dna do okna pokrywy"), T("dopasuj_okno"))
            dopasuj.setChecked(bool(e["mocowanie"].get("dopasuj_okno")))
            dopasuj.setEnabled(e["montaz"] == "dno")
            dopasuj.toggled.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(dopasuj_okno=v)))
            s.dodaj(dopasuj)
        self.tresc.addWidget(s)

    def _montaz_w_rurze(self, s, e, d, m):
        if all(z.get("panelowe") for z in d.get("zlacza", [])) and d.get("zlacza"):
            s.dodaj(na_osi(self.sesja, e))
            self.tresc.addWidget(s)
            return
        s.dodaj(*wiersze_montazu(self.sesja, e, d, Lista))
        dozwolone = [k for k in mocowania.dostepne(d, "dno") if k not in NIEDOSTEPNE]
        rodzaj = Lista({k: mocowania.NAZWY[k] for k in dozwolone}, m["rodzaj"] if m["rodzaj"] in dozwolone else dozwolone[0])
        rodzaj.wybrano.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(rodzaj=v)))
        s.dodaj(wiersz("Sposób", rodzaj, "sposob"))
        if m["rodzaj"] in ("slupki", "dociski", "polka"):
            wkret = Lista(do_wyboru(self.sesja.projekt["wkrety"], m.get("wkret")), m.get("wkret"))
            wkret.wybrano.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(wkret=v)))
            s.dodaj(wiersz("Wkręt", wkret, "wkret"), *self._opis_wkretow(e))
        self.tresc.addWidget(s)

    def _zmien_montaz(self, e, montaz):
        def zmiana(_):
            e["montaz"] = montaz
            if montaz != "pokrywa" and {**self.sesja.projekt["definicje"][e["typ"]]["mocowanie"], **e["mocowanie"]}["rodzaj"] in mocowania.PRZY_POKRYWIE:
                e["mocowanie"]["rodzaj"] = "slupki"
        self.sesja.zmien(zmiana)

    def _opis_wkretow(self, e):
        m = self.sesja.plan.mocowania[e["id"]] if self.sesja.plan else None
        if not m or not m.wkrety:
            return []
        w = m.wkrety[0].polaczenie
        tekst = f"zazębienie {w.zazebienie:.1f} mm, otwór Ø{w.wkret['otwor']:.1f} na {w.glebokosc:.1f} mm"
        return [etykieta(tekst.replace(".", ","), "trzeci", True)]

    def _zlacza(self, e, zlacza):
        s = Sekcja("Złącza")
        plan = self.sesja.plan
        ustawione = {z.ident: z for z in plan.umieszczone[e["id"]].zlacza} if plan else {}
        sciany = {k: z.sciana for k, z in ustawione.items()}
        for z in zlacza:
            tryb = wybor_wyprowadzenia(self.sesja, e, z)
            self.zlacza[z["id"]] = naglowek = etykieta(wielka(z["nazwa"]))
            s.dodaj(naglowek, wiersz("Wyprowadzenie", tryb, "wyprowadzenie"))
            if z["rodzaj"] == "okno" and tryb.currentData() != "brak":
                self._margines_okna(s, e, z)
            if tryb.currentData() == "przycisk" and not (z["id"] in ustawione and klapka.wystepuje(self.sesja.projekt["parametry"], ustawione[z["id"]])):
                self._przycisk(s, e, z)      # klapka TPU nie ma główki ani regulacji, więc tych ustawień wtedy nie widać
            if z["id"] in ustawione:
                s.dodaj(*wiersze_uszczelki(self.sesja, e, ustawione[z["id"]]))
            if z["id"] in ustawione:
                self._pierscien(s, e, ustawione[z["id"]])
            if z["rodzaj"] in NAZWY_TRYBOW or z.get("panelowe") and z["rodzaj"] != "dlawik":
                continue
            sciana = wybor_scianki(self.sesja, e, z, sciany.get(z["id"]))
            dosun = guzik("Dosuń do ścianki", lambda k=z["id"]: self.sesja.dosun_do_sciany(e["id"], k), podpowiedz=T("dosun_do_scianki"))
            dosun.setEnabled(sciany.get(z["id"]) in BOCZNE and not e["blokady"].get("pozycja"))
            dosun.setVisible(not (self.sesja.rurowa and z.get("panelowe")))
            s.dodaj(wiersz("Ścianka", sciana, "sciana_zlacza"), dosun)
            if z["id"] in ustawione:
                self._na_wprost(s, e, ustawione[z["id"]])
        self.tresc.addWidget(s)

    def _na_wprost(self, s, e, z):
        """Przy gnieździe, które patrzy w dławik: wtyczka przejdzie prosto tylko wtedy, gdy osie się zgadzają."""
        dlawik = na_wprost.dlawik_dla(z, self.sesja.plan.zlacza())
        if not dlawik:
            return
        opis = na_wprost.opis_odchylki(z, dlawik)
        s.dodaj(guzik("Na wprost dławika", lambda: self.sesja.na_wprost_dlawika(e["id"], z.ident), podpowiedz=T("na_wprost_dlawika")),
                etykieta(f"Gniazdo jest {opis} dławika.".replace(".", ",", opis.count(".")) if opis else "Gniazdo leży na osi dławika.", "trzeci", True))

    def _pierscien(self, s, e, z):
        """Wymiary pierścienia TPU na gwint; puste ustawienie znaczy „dobierz do gwintu i kołnierza”."""
        if not uszczelka_zlacza.wystepuje(self.sesja.projekt["parametry"], z):
            return
        q = uszczelka_zlacza.dla_zlacza(z)
        s.dodaj(etykieta("Uszczelka TPU na gwint", "drugi"))
        for pole, opis in (("wew", "Średnica wewnętrzna"), ("zew", "Średnica zewnętrzna"), ("gr", "Grubość")):
            liczba = Liczba(*uszczelka_zlacza.ZAKRESY[pole], getattr(q, pole))
            liczba.valueChanged.connect(lambda v, k=pole: self.sesja.zmien(lambda _: e["zlacza"].setdefault(z.ident, {}).setdefault("uszczelka", {}).update({k: v})))
            s.dodaj(wiersz(opis, liczba, f"pierscien_{pole}"))

    def pokaz_zlacze(self, ident, zlacze):
        """Kliknięcie złącza na planszy przewija do jego ustawień i na chwilę je podświetla."""
        self.odswiez()
        cel = self.zlacza.get(zlacze)
        if cel is not None and self.sesja.zaznaczenie == [ident]:
            obszar = self.findChild(QtWidgets.QScrollArea)
            QtCore.QTimer.singleShot(0, lambda: wskaz(obszar, cel))

    def _margines_okna(self, s, e, z):
        wartosc = e["zlacza"].get(z["id"], {}).get("margines", z.get("margines", self.sesja.projekt["parametry"]["okno_margines"]))
        liczba = Liczba(0.0, 4.0, wartosc)
        liczba.valueChanged.connect(lambda v: self.sesja.zmien(lambda _: e["zlacza"].setdefault(z["id"], {}).update(margines=v)))
        s.dodaj(wiersz("Margines okna", liczba, "okno_margines"))

    def _przycisk(self, s, e, z):
        """Ustawienia drukowanego przycisku; zmiana trafia do projektu od razu, jak każda inna."""
        q = {**przycisk.DOMYSLNE, **e["zlacza"].get(z["id"], {}).get("przycisk", {})}

        def zmien(**nowe):
            self.sesja.zmien(lambda _: e["zlacza"].setdefault(z["id"], {}).setdefault("przycisk", {}).update(nowe))

        rozmiar = Wybor({k: n for k, (n, _) in przycisk.ROZMIARY.items()}, next((k for k, (_, sr) in przycisk.ROZMIARY.items() if sr == q["glowka_sr"]), None), podpowiedz=T("rozmiar_przycisku"), opis="Rozmiar przycisku")
        rozmiar.wybrano.connect(lambda k: zmien(glowka_sr=przycisk.ROZMIARY[k][1]))
        srednica = Liczba(przycisk.NAJMNIEJSZA_GLOWKA, przycisk.NAJWIEKSZA_GLOWKA, q["glowka_sr"])
        srednica.valueChanged.connect(lambda v: zmien(glowka_sr=v))
        polozenie = Lista(przycisk.POLOZENIA, q["polozenie"])
        polozenie.wybrano.connect(lambda v: zmien(polozenie=v))
        regulacja = QtWidgets.QCheckBox("Regulacja wkrętem Ø2×10")
        dymek(regulacja, T("regulacja_przycisku"))
        regulacja.setChecked(q["regulacja"])
        regulacja.setEnabled(q["glowka_sr"] >= przycisk.GLOWKA_GRUBEGO_TRZPIENIA)
        regulacja.clicked.connect(lambda v: zmien(regulacja=bool(v)))
        s.dodaj(rozmiar, wiersz("Średnica główki", srednica, "glowka_przycisku"), wiersz("Główka", polozenie, "polozenie_glowki"), regulacja)
        brak = przycisk.brak_wysokosci(self.sesja.plan, e["id"]) if self.sesja.plan else 0.0
        if brak:
            podnies = lambda p: p["parametry"].update(luz_pokrywy=round(p["parametry"]["luz_pokrywy"] + brak, 1))
            s.dodaj(guzik(f"Podnieś pokrywę o {brak:.1f} mm".replace(".", ","), lambda: self.sesja.zmien(podnies), "glowny", T("luz_pokrywy")))

    def _wymiary(self, e, d):
        niepewne = set(self.sesja.niepewne(e["id"])) if not self.sesja.braki else set()
        s = Sekcja(f"Wymiary ({len(niepewne)} do potwierdzenia)" if niepewne else "Wymiary", bool(niepewne))
        wartosci = bib.wartosci(d, e["wymiary"])
        kolejnosc = sorted(d["wymiary"], key=lambda n: n not in niepewne)
        for nazwa in kolejnosc:
            s.dodaj(self._wiersz_wymiaru(e, d, nazwa, wartosci[nazwa], nazwa in niepewne))
        self.tresc.addWidget(s)

    def _wiersz_wymiaru(self, e, d, nazwa, wartosc, niepewny):
        w, zrodlo = d["wymiary"][nazwa], bib.zrodlo_wymiaru(d, e["wymiary"], nazwa)
        opis = pion(etykieta(w["opis"], zawijaj=True), odstep=0)
        tolerancja = f" ±{w['tolerancja']:g}".replace(".", ",") if w.get("tolerancja") and zrodlo in ("zdjecie", "zalozenie") else ""
        dopisek = etykieta(bib.ZRODLA[zrodlo] + tolerancja, "trzeci", True)
        if niepewny:
            dopisek.setStyleSheet(f"color: {self.styl.barwy['uwaga']};")
        opis.addWidget(dopisek)
        # Dolna granica −0,01 oznacza „nie podano”; dodatnie zero jest poprawnym wymiarem.
        liczba = Liczba(-0.01, 500, -0.01 if wartosc is None else wartosc)
        liczba.setSpecialValueText("podaj")
        liczba.valueChanged.connect(lambda v: v >= 0 and self.sesja.ustaw_wymiar(e["id"], nazwa, v))
        prawa = pion(liczba, odstep=3)
        if niepewny:
            prawa.addWidget(guzik("Potwierdź", lambda: self.sesja.ustaw_wymiar(e["id"], nazwa, liczba.value()), "lekki", T("potwierdz_wymiar")))
        uklad = poziom(opis, prawa)
        uklad.setStretch(0, 1)
        ramka = QtWidgets.QWidget()
        ramka.setLayout(uklad)
        dymek(ramka, T("wymiar_elementu") + (f"\n{w['uwaga']}" if w.get("uwaga") else ""))
        return ramka
