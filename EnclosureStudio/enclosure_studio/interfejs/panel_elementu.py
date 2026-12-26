"""Zakładka „Element”: położenie, montaż, złącza, blokady i wymiary zaznaczonego podzespołu."""

from ..rdzen import biblioteka as bib
from ..rdzen import mocowania, na_wprost, podpowiedzi, projekt as pr, przewody, przycisk, uszczelka_zlacza, zasilanie
from ..rdzen.przestrzen import NAZWY_POSTAW, NAZWY_SCIAN
from ..rdzen.wnetrze import BOCZNE
from ..rdzen.wkrety import do_wyboru
from ..rdzen.wyprowadzenia import tryby
from .panel_diod import SekcjaDiod, wiersz
from .kontrolki import Karta, Komunikat, Liczba, Lista, Sekcja, Wybor, etykieta, guzik, oproznij, pion, poziom, przewijana
from .qt import QtWidgets

MONTAZ = {"dno": "na dnie", "pokrywa": "na pokrywie", "x-": "na lewej ściance", "x+": "na prawej ściance",
          "y-": "na przedniej ściance", "y+": "na tylnej ściance"}
NAZWY_TRYBOW = {"okno": {"auto": "Okno w pokrywie", "brak": "Bez okna"}, "dostep": {"auto": "Otwór na wkrętak", "przycisk": "Drukowany przycisk", "brak": "Bez otworu"}}
TRYBY_BOCZNE = {"dlawik": {"auto": "Gwintowany otwór", "brak": "Bez otworu"}, "regulacja": {"auto": "Otwór na wkrętak", "brak": "Bez otworu"}}
MIEJSCA_STEROWANIA = {"pokrywa": "w pokrywie", "y-": "w przedniej ściance", "y+": "w tylnej ściance", "x-": "w lewej ściance", "x+": "w prawej ściance"}
BLOKADY = {"pozycja": "Położenie", "kat": "Obrót", "wysokosc": "Wysokość", "zlacza": "Ścianki złączy"}
WYROWNANIA = (("lewo", "Lewe"), ("srodek_x", "Oś X"), ("prawo", "Prawe"), ("dol", "Dolne"), ("srodek_y", "Oś Y"), ("gora", "Górne"))


class PanelElementu(QtWidgets.QWidget):
    def __init__(self, sesja, styl):
        super().__init__()
        self.sesja, self.styl = sesja, styl
        self.tresc = pion(odstep=8)
        self.setLayout(pion(przewijana(self.tresc)))
        self.pozycje, self.pokazany, self.osobne_diody = {}, None, set()
        sesja.zmieniono.connect(self.odswiez)
        sesja.zaznaczono.connect(self.zbuduj)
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
        self.pokazany, self.pozycje = self._klucz(), {}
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
            k.klik.connect(lambda i=e["id"]: self.sesja.zaznacz([i]))
            self.tresc.addWidget(k)
        s = Sekcja("Przewody")
        for p in self.sesja.projekt["przewody"]:
            k = Karta(pion(etykieta(p["nazwa"])))
            k.klik.connect(lambda i=p["id"]: self.sesja.zaznacz([i]))
            s.dodaj(k)
        s.dodaj(etykieta("Zaznacz dwa elementy, żeby połączyć je przewodem.", "trzeci", True))
        self.tresc.addWidget(s)

    def _wiele(self, zaznaczone):
        self.tresc.addWidget(etykieta(f"Zaznaczono: {len(zaznaczone)}", "tytul"))
        siatka = QtWidgets.QGridLayout()
        siatka.setSpacing(4)
        for i, (sposob, opis) in enumerate(WYROWNANIA):
            siatka.addWidget(guzik(opis, lambda s=sposob: self.sesja.wyrownaj(s)), i // 3, i % 3)
        self.tresc.addWidget(Sekcja("Wyrównaj").dodaj(siatka))
        if len(zaznaczone) == 2:
            self.tresc.addWidget(guzik("Połącz przewodem", lambda: self._polacz(zaznaczone)))
        self.tresc.addWidget(guzik("Usuń zaznaczone", self.sesja.usun_zaznaczone))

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
        nazwa = QtWidgets.QLineEdit(p["nazwa"])
        nazwa.editingFinished.connect(lambda: self.sesja.zmien(lambda _: p.update(nazwa=nazwa.text())))
        self.tresc.addWidget(nazwa)
        punkty = przewody.trasa(p, self.sesja.plan.umieszczone) if self.sesja.plan else None
        if punkty:
            dlugosc, _ = przewody.ocen(p, punkty)
            self.tresc.addWidget(etykieta(f"Długość do odcięcia: {dlugosc:.0f} mm (z zapasem {p['zapas']:g} mm)", "drugi", True))
        for klucz, opis, od, do in (("srednica", "Średnica wiązki", 0.5, 15), ("promien", "Promień gięcia", 1, 60), ("zapas", "Zapas montażowy", 0, 100)):
            liczba = Liczba(od, do, p[klucz])
            liczba.valueChanged.connect(lambda v, k=klucz: self.sesja.zmien(lambda _: p.update({k: v})))
            self.tresc.addLayout(wiersz(opis, liczba))
        for koniec, opis in (("od", "Początek"), ("do", "Koniec")):
            self._wybor_przylacza(p, koniec, opis)
        self._punkty_przewodu(p)
        self.tresc.addWidget(guzik("Usuń przewód", self.sesja.usun_zaznaczone))

    def _wybor_przylacza(self, p, koniec, opis):
        e = self.sesja.element(p[koniec][0])
        if not e:
            return
        opcje = {q["id"]: q["nazwa"] for q in self.sesja.projekt["definicje"][e["typ"]].get("przylacza", [])}
        lista = Lista(opcje, p[koniec][1])
        lista.wybrano.connect(lambda v: self.sesja.zmien(lambda _: p[koniec].__setitem__(1, v)))
        self.tresc.addLayout(wiersz(f"{opis}: {e['nazwa']}", lista))

    def _punkty_przewodu(self, p):
        s = Sekcja("Trasa")
        auto = QtWidgets.QCheckBox("Prowadź automatycznie")
        auto.setChecked(bool(p.get("auto")))
        auto.setToolTip("Trasa omija płytki i słupki i poprawia się po każdym przesunięciu elementu")
        auto.clicked.connect(lambda v: self.sesja.zmien(lambda _: p.update(auto=bool(v))))
        s.dodaj(auto, etykieta("Kliknij przewód dwukrotnie, żeby dodać punkt, i przeciągnij go w dowolnym widoku. Trasa staje się wtedy ręczna.", "trzeci", True))
        for i, punkt in enumerate(p["punkty"]):
            pola = [Liczba(-500, 500, punkt[n], "", 1, 1.0) for n in range(3)]
            for n, pole in enumerate(pola):
                pole.setMinimumWidth(58)
                pole.valueChanged.connect(lambda v, a=i, b=n: self.sesja.zmien(lambda _: (p.update(auto=False), p["punkty"][a].__setitem__(b, v))))
            s.dodaj(poziom(*pola, guzik("Usuń", lambda a=i: self.sesja.zmien(lambda _: (p.update(auto=False), p["punkty"].pop(a))), "lekki"), odstep=4))
        self.tresc.addWidget(s)

    # ---- jeden element

    def _jeden(self, e):
        d = self.sesja.projekt["definicje"][e["typ"]]
        nazwa = QtWidgets.QLineEdit(e["nazwa"])
        nazwa.editingFinished.connect(lambda: nazwa.text() != e["nazwa"] and self.sesja.zmien(lambda _: e.update(nazwa=nazwa.text() or d["skrot"])))
        self.tresc.addWidget(nazwa)
        self._wymiana(e, d)
        self._wariant(e, d)
        self._napiecie(e, d)
        self._polozenie(e)
        if any(z["rodzaj"] == "sterowanie" for z in d.get("zlacza", [])):
            self._sterowanie(e)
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
        self.tresc.addLayout(poziom(guzik("Powiel", self.sesja.powiel), guzik("Usuń", self.sesja.usun_zaznaczone)))

    def _wymiana(self, e, d):
        zamienniki = {q["id"]: q["nazwa"] for q in self.sesja.biblioteka.podzespoly.values()
                      if q["kategoria"] == d["kategoria"] and self.sesja.biblioteka.na_liscie(q)}
        zamienniki.setdefault(d["id"], d["nazwa"])
        lista = Lista(zamienniki, d["id"])
        lista.wybrano.connect(lambda typ: typ != d["id"] and self.sesja.zmien(lambda p: pr.wymien_typ(p, e["id"], self.sesja.biblioteka.podzespoly[typ])))
        self.tresc.addWidget(lista)
        nowszy = self.sesja.biblioteka.podzespoly.get(d["id"])
        if nowszy and pr.jest_nowszy_opis(self.sesja.projekt, nowszy):
            self.tresc.addWidget(guzik("Odśwież z biblioteki", lambda: self.sesja.zmien(lambda p: pr.odswiez_opis(p, nowszy)),
                                       podpowiedz=podpowiedzi.tekst("odswiez_opis")))

    def _wariant(self, e, d):
        if not d.get("warianty"):
            return
        nazwa, biezacy = d.get("warianty_nazwa", "Rozmiar"), bib.wariant(d, e)
        lista = Lista({w["nazwa"]: w["nazwa"] for w in d["warianty"]}, biezacy["nazwa"])
        lista.wybrano.connect(lambda n: self.sesja.zmien(lambda p: pr.ustaw_wariant(p, e["id"], n)))
        self.tresc.addLayout(wiersz(nazwa, lista, nazwa.lower()))
        if biezacy.get("ochrona") is False:
            ochrona = QtWidgets.QCheckBox("Mam osobną płytkę ochronną")
            ochrona.setToolTip(podpowiedzi.tekst("osobna_ochrona"))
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
        opis_z = "Od pokrywy" if e["montaz"] == "pokrywa" else "Od dna"
        for pole, opis, blokada in (("x", "X środka", "pozycja"), ("y", "Y środka", "pozycja"), ("z", opis_z, "wysokosc"), ("kat", "Obrót", "kat")):
            stopnie = pole == "kat"
            liczba = Liczba(-360 if stopnie else -500, 360 if stopnie else 500, e[pole], "°" if stopnie else "mm", 1 if stopnie else 2, 90 if stopnie else 1.0)
            liczba.setEnabled(not e["blokady"].get(blokada))
            liczba.valueChanged.connect(lambda v, k=pole: self.sesja.zmien(lambda _: e.update({k: v})))
            self.pozycje[pole] = liczba
            s.dodaj(wiersz(opis, liczba))
        s.dodaj(poziom(guzik("Obróć −90°", lambda: self.sesja.obroc(-90)), guzik("Obróć +90°", lambda: self.sesja.obroc(90))))
        siatka = QtWidgets.QGridLayout()
        for i, (klucz, opis) in enumerate(BLOKADY.items()):
            c = QtWidgets.QCheckBox(opis)
            c.setChecked(bool(e["blokady"].get(klucz)))
            c.toggled.connect(lambda v, k=klucz: self.sesja.zmien(lambda _: e["blokady"].update({k: v})))
            siatka.addWidget(c, i // 2, i % 2)
        s.dodaj(etykieta("Zablokuj", "drugi"), siatka)
        self.tresc.addWidget(s)

    def _sterowanie(self, e):
        """Pokrętło lub przycisk siedzi w pokrywie albo w ściance, więc jeden wybór zastępuje montaż i ułożenie."""
        z = self.sesja.plan.umieszczone[e["id"]].zlacza[0] if self.sesja.plan else None
        miejsce = Lista(MIEJSCA_STEROWANIA, z.sciana if z else "pokrywa")
        miejsce.setEnabled(not e["blokady"].get("pozycja"))
        miejsce.wybrano.connect(lambda v: self.sesja.przenies_sterowanie(e["id"], v))
        s = Sekcja("Umieszczenie").dodaj(wiersz("Miejsce", miejsce))
        if z and z.sciana in BOCZNE:
            s.dodaj(guzik("Dosuń do ścianki", lambda: self.sesja.dosun_do_sciany(e["id"], z.ident)))
        s.dodaj(etykieta("Otwór, wnękę i gałkę zmienisz w sekcji „Wymiary”. Wymiary z biblioteki to założenia, zmierz swój element.", "trzeci", True))
        self.tresc.addWidget(s)

    def _montaz(self, e, d):
        s, m = Sekcja("Mocowanie"), {**d["mocowanie"], **e["mocowanie"]}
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
            dopasuj = QtWidgets.QCheckBox("Dopasuj słupki dna do okna pokrywy")
            dopasuj.setChecked(bool(e["mocowanie"].get("dopasuj_okno")))
            dopasuj.setEnabled(e["montaz"] == "dno")
            dopasuj.toggled.connect(lambda v: self.sesja.zmien(lambda _: e["mocowanie"].update(dopasuj_okno=v)))
            s.dodaj(dopasuj)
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
            tryb = Lista(NAZWY_TRYBOW.get(z["rodzaj"]) or TRYBY_BOCZNE.get(z["rodzaj"]) or tryby(z["rodzaj"], bool(z.get("wtyczka"))), e["zlacza"].get(z["id"], {}).get("tryb", z.get("domyslnie", "auto")))
            tryb.wybrano.connect(lambda v, k=z["id"]: self.sesja.zmien(lambda _: e["zlacza"].setdefault(k, {}).update(tryb=v)))
            s.dodaj(etykieta(z["nazwa"]), wiersz("Wyprowadzenie", tryb, "wyprowadzenie"))
            if z["rodzaj"] == "okno" and tryb.currentData() != "brak":
                self._margines_okna(s, e, z)
            if tryb.currentData() == "przycisk":
                self._przycisk(s, e, z)
            if z["rodzaj"] in NAZWY_TRYBOW:
                continue
            opcje = {b: NAZWY_SCIAN[b] for b in BOCZNE}
            sciana = Lista(opcje, sciany.get(z["id"]))
            sciana.setEnabled(not (e["blokady"].get("kat") or e["blokady"].get("zlacza")))
            sciana.wybrano.connect(lambda v, k=z["id"]: self.sesja.ustaw_sciane_zlacza(e["id"], k, v))
            dosun = guzik("Dosuń do ścianki", lambda k=z["id"]: self.sesja.dosun_do_sciany(e["id"], k), podpowiedz="Ustawia płytkę tak, żeby wtyczka sięgała do gniazda")
            dosun.setEnabled(sciany.get(z["id"]) in BOCZNE and not e["blokady"].get("pozycja"))
            s.dodaj(wiersz("Ścianka", sciana, "sciana_zlacza"), dosun)
            if z["id"] in ustawione:
                self._na_wprost(s, e, ustawione[z["id"]])
                self._pierscien(s, e, ustawione[z["id"]])
        self.tresc.addWidget(s)

    def _na_wprost(self, s, e, z):
        """Przy gnieździe, które patrzy w dławik: wtyczka przejdzie prosto tylko wtedy, gdy osie się zgadzają."""
        dlawik = na_wprost.dlawik_dla(z, self.sesja.plan.zlacza())
        if not dlawik:
            return
        opis = na_wprost.opis_odchylki(z, dlawik)
        s.dodaj(guzik("Na wprost dławika", lambda: self.sesja.na_wprost_dlawika(e["id"], z.ident), podpowiedz=podpowiedzi.tekst("na_wprost_dlawika")),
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

        rozmiar = Wybor({k: n for k, (n, _) in przycisk.ROZMIARY.items()}, next((k for k, (_, sr) in przycisk.ROZMIARY.items() if sr == q["glowka_sr"]), None))
        rozmiar.wybrano.connect(lambda k: zmien(glowka_sr=przycisk.ROZMIARY[k][1]))
        srednica = Liczba(przycisk.NAJMNIEJSZA_GLOWKA, przycisk.NAJWIEKSZA_GLOWKA, q["glowka_sr"])
        srednica.valueChanged.connect(lambda v: zmien(glowka_sr=v))
        polozenie = Lista(przycisk.POLOZENIA, q["polozenie"])
        polozenie.wybrano.connect(lambda v: zmien(polozenie=v))
        regulacja = QtWidgets.QCheckBox("Regulacja wkrętem Ø2×10")
        regulacja.setToolTip(podpowiedzi.tekst("regulacja_przycisku"))
        regulacja.setChecked(q["regulacja"])
        regulacja.setEnabled(q["glowka_sr"] >= przycisk.GLOWKA_GRUBEGO_TRZPIENIA)
        regulacja.clicked.connect(lambda v: zmien(regulacja=bool(v)))
        s.dodaj(rozmiar, wiersz("Średnica główki", srednica, "glowka_przycisku"), wiersz("Główka", polozenie, "polozenie_glowki"), regulacja)
        brak = przycisk.brak_wysokosci(self.sesja.plan, e["id"]) if self.sesja.plan else 0.0
        if brak:
            podnies = lambda p: p["parametry"].update(luz_pokrywy=round(p["parametry"]["luz_pokrywy"] + brak, 1))
            s.dodaj(guzik(f"Podnieś pokrywę o {brak:.1f} mm".replace(".", ","), lambda: self.sesja.zmien(podnies), "glowny"))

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
            prawa.addWidget(guzik("Potwierdź", lambda: self.sesja.ustaw_wymiar(e["id"], nazwa, liczba.value()), "lekki"))
        uklad = poziom(opis, prawa)
        uklad.setStretch(0, 1)
        ramka = QtWidgets.QWidget()
        ramka.setLayout(uklad)
        if w.get("uwaga"):
            ramka.setToolTip(w["uwaga"])
        return ramka
