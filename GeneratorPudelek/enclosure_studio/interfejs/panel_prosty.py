"""Tryb prosty: jedna strona od profilu do eksportu, na tym samym projekcie co tryb zaawansowany."""

from ..bryly import zespol as zs
from ..dokument import srodowisko
from ..rdzen import akumulator as aku, palety, pietra, podpowiedzi, powierzchnie as pw, radiator, uklad_radia, uklad_rury
from ..rdzen import projekt as pr
from ..rdzen.pismo import CZCIONKI
from ..rdzen.podpowiedzi import tekst as podp
from ..rdzen.umieszczenie import W_POKRYWIE
from ..rdzen.wnetrze import BOCZNE
from . import miniatury, panel_galki
from .kontrolki import Karta, Komunikat, Sekcja, Wybor, dymek, etykieta, guzik, oproznij, pion, poziom, wielka, wskaz
from .panel_akumulatora import UstawieniaAkumulatora
from .panel_elementu import wiersz, wiersze_uszczelki, wybor_miejsca, wybor_scianki, wybor_wyprowadzenia
from .panel_faktury import BOKI, GaleriaWzorow
from .panel_obudowy import StronaParametrow
from .panel_radia import UstawieniaRadia
from .panel_rury import UstawieniaRury, wybor_ksztaltu
from .panel_szafki import UstawieniaSzafki
from .panel_wielkosci import UstawieniaWielkosci
from .qt import Qt, QtCore, QtWidgets, Signal
from enclosure_studio.jezyk import T

GDZIE_W_RADIU = {"boki": T("Boki"), "pokrywa": T("Góra"), "wszedzie": T("Boki i góra")}
GDZIE = {"boki": T("Ścianki"), "pokrywa": T("Pokrywa"), "wszedzie": T("Ścianki i pokrywa")}
POWIERZCHNIE = {"boki": BOKI, "pokrywa": ("pokrywa",), "wszedzie": (*BOKI, "pokrywa")}
RODZAJE_POMIJANE = (*W_POKRYWIE, "regulacja")      # okna, diody i otwory na wkrętak dobiera program albo tryb zaawansowany
Z_MIEJSCEM = ("sterowanie", "antena")              # te stoją w pokrywie albo w ściance, więc zamiast wyprowadzenia mają miejsce
NAJWIECEJ_NAZW = 4
SZCZELNE_PROFILE = ("uszczelniana", "terenowa")


class PanelProsty(StronaParametrow):
    przejdz = Signal(str)            # zakładka trybu zaawansowanego
    zapisz_tpu = Signal()
    krok_po_kroku = Signal()
    gotowe_akumulatory = Signal()

    def __init__(self, sesja, styl):
        super().__init__(sesja, styl)
        self._pokazane, self.zlacza, self.kroki = None, {}, []
        t = self.tresc
        self.zmiany = pion(odstep=4)
        t.addLayout(self.zmiany)
        self.rura, self.szafka, self.radio = UstawieniaRury(self, False), UstawieniaSzafki(self, False), UstawieniaRadia(self, False)
        t.addWidget(self._krok(T("Kształt obudowy")).dodaj(wybor_ksztaltu(self), self.rura, self.szafka, self.radio))
        self.wielkosc = UstawieniaWielkosci(self)
        t.addWidget(self._krok(T("Wielkość obudowy")).dodaj(self.wielkosc))
        self.profil = Wybor({k: v[0] for k, v in pr.PROFILE.items()}, sesja.projekt["profil"], 2, podpowiedz=podp("profil"), rysunki=miniatury.profili())
        self.profil.wybrano.connect(lambda _: self._profil())
        self.wzmocnij = dymek(QtWidgets.QCheckBox(T("Wzmocnij")), podp("wzmocnij"))
        self.wzmocnij.clicked.connect(lambda _: self._profil())
        self.sekcja_profilu = self._krok(T("Profil pudełka")).dodaj(self.profil, self.wzmocnij)
        t.addWidget(self.sekcja_profilu)
        self.elementy = pion(odstep=6)
        t.addWidget(self._krok(T("Płytki i złącza")).dodaj(self.elementy))
        self.akumulator = UstawieniaAkumulatora(self, self.gotowe_akumulatory.emit)
        self.sekcja_akumulatora = self._krok(T("Akumulator z tyłu")).dodaj(self.akumulator)
        t.addWidget(self.sekcja_akumulatora)
        self.szczelna = dymek(QtWidgets.QCheckBox(T("Szczelna obudowa z uszczelkami TPU")), podp("uszczelnienie"))
        self.szczelna.clicked.connect(lambda _: self._uszczelnij())
        self.lista_uszczelek = etykieta("", "trzeci", True)
        self.guzik_tpu = guzik(T("Zapisz części z TPU…"), self.zapisz_tpu.emit, podpowiedz=podp("zapisz_tpu_prosty"))
        self.sekcja_uszczelnienia = self._krok(T("Uszczelnienie")).dodaj(self.szczelna, self.lista_uszczelek, self.guzik_tpu)
        t.addWidget(self.sekcja_uszczelnienia)
        self.napis = dymek(QtWidgets.QLineEdit(self.p["napis"]), podp("napis"))
        self.napis.setPlaceholderText(T("Tekst na pokrywie"))
        self.napis.editingFinished.connect(self._napis)
        self.sekcja_napisu = self._krok(T("Napis")).dodaj(self.napis, self.wybor("napis_czcionka", {k: v[0] for k, v in CZCIONKI.items()}))
        t.addWidget(self.sekcja_napisu)
        self.wzor = GaleriaWzorow(styl)
        self.wzor.wybrano.connect(lambda _: self._faktura())
        self.rozne_wzory = etykieta(T("Każda ścianka ma tu swój wzór. Wybór z listy da wszystkim ten sam."), "drugi", True)
        self.gdzie = Wybor(GDZIE, "boki", podpowiedz=podp("prosty_gdzie"))
        self.gdzie.wybrano.connect(lambda _: self._faktura())
        self.sekcja_faktury = self._krok(T("Faktura")).dodaj(self.gdzie, self.wzor, self.rozne_wzory, guzik(T("Zobacz na obudowie i dopasuj…"), lambda: self.przejdz.emit("faktura"), podpowiedz=podp("prosty_faktura")))
        t.addWidget(self.sekcja_faktury)
        self.sekcja_radiatora = self._krok(T("Żebra jak w radiatorze")).dodaj(self.wybor("radiator", radiator.MIEJSCA, 2))
        t.addWidget(self.sekcja_radiatora)
        t.addWidget(self._krok(T("Kolory w widoku 3D")).dodaj(self.lista("barwy", palety.nazwy())))
        self.stan = pion(odstep=6)
        t.addWidget(self._krok(T("Sprawdzenie i eksport")).dodaj(self.stan))
        t.addStretch(1)
        sesja.zaznaczono.connect(self._elementy)
        sesja.wskazano_zlacze.connect(self._pokaz_zlacze)
        self.odswiez()

    def _krok(self, tytul):
        """Kolejna sekcja strony; numer dostaje dopiero przy odświeżaniu, bo rura ma ich mniej niż pudełko."""
        s = Sekcja(tytul)
        self.kroki.append((s, tytul))
        return s

    def _ponumeruj(self):
        for numer, (s, _) in enumerate(((s, t) for s, t in self.kroki if not s.isHidden()), 1):
            s.numer = numer
            s.pokaz(s.otwarta)

    # ---- zmiany

    def _profil(self):
        profil = next(k for k, g in self.profil.przyciski.items() if g.isChecked())
        self.sesja.zmien(lambda p: pr.zastosuj_profil(p, profil, self.szczelna.isChecked(), self.wzmocnij.isChecked()))

    def _uszczelnij(self):
        if self.sesja.rurowa:
            self.sesja.zmien(lambda p: uklad_rury.uszczelnij(p, self.szczelna.isChecked()))
        elif self._szczelna_z_profilu():
            self.sesja.zmien(lambda p: uklad_radia.uszczelnij(p, self.szczelna.isChecked()))
        else:
            self._profil()

    def _szczelna_z_profilu(self):
        """Pudełko w tych profilach zawsze ma uszczelkę, ale radiostacja z wentylatorem musi umieć się jej pozbyć."""
        return self.sesja.radiowa and self.sesja.projekt["profil"] in SZCZELNE_PROFILE

    def _napis(self):
        if self.napis.text() != self.p["napis"]:
            self.sesja.zmien(lambda p: p["parametry"].update(napis=self.napis.text()))

    def _faktura(self):
        if self.wzor.biezaca:
            self.sesja.zmien(lambda p: pw.przypisz(p, self.wzor.biezaca, [n for n in POWIERZCHNIE[self.gdzie.biezaca] if n in pw.dostepne(p)]))

    # ---- odświeżanie

    def odswiez(self):
        super().odswiez()
        projekt, rurowa, szufladowa = self.sesja.projekt, self.sesja.rurowa, self.sesja.szufladowa
        self.wielkosc.odswiez()
        self.rura.odswiez()
        self.szafka.odswiez()
        self.radio.odswiez()
        self.akumulator.odswiez()
        for sekcja, widac in ((self.sekcja_profilu, not rurowa and not szufladowa), (self.sekcja_faktury, not rurowa and not szufladowa), (self.sekcja_radiatora, not rurowa), (self.sekcja_akumulatora, aku.dostepny(projekt)),
                              (self.sekcja_uszczelnienia, not szufladowa), (self.sekcja_napisu, not szufladowa)):
            sekcja.setVisible(widac)
        self._ponumeruj()
        self.napis.setPlaceholderText(T("Tekst na boku rury") if rurowa else T("Tekst na przednim panelu") if self.sesja.radiowa else T("Tekst na pokrywie"))
        self.profil.ustaw(projekt["profil"])
        self.wzmocnij.setChecked(self.p["zebra"] and self.p["oslony_zlaczy"])
        self.szczelna.setChecked(self.p["uszczelnienie"])
        self.szczelna.setEnabled(rurowa or self.sesja.radiowa or projekt["profil"] not in SZCZELNE_PROFILE)
        if not self.napis.hasFocus():
            self.napis.setText(self.p["napis"])
        for klucz, g in self.gdzie.przyciski.items():
            g.setText((GDZIE_W_RADIU if self.sesja.radiowa else GDZIE)[klucz])
        self._pokaz_fakture(pw.przypisane(projekt))
        self._pokaz_uszczelki()
        self._pokaz_zmiany(pr.zmienione_poza_profilem(projekt))
        self._elementy()
        self._pokaz_stan()

    def _pokaz_fakture(self, przypisane):
        wzory = {f["wzor"] for f in przypisane.values()}
        self.wzor.ustaw(pw.GLADKA if not wzory else next(iter(wzory)) if len(wzory) == 1 else None)
        self.wzor.odswiez()
        self.rozne_wzory.setVisible(len(wzory) > 1)
        dostepne = pw.dostepne(self.sesja.projekt)
        gdzie = next((k for k, n in POWIERZCHNIE.items() if {q for q in n if q in dostepne} == set(przypisane)), None)
        if gdzie:
            self.gdzie.ustaw(gdzie)

    def _pokaz_uszczelki(self):
        plan = self.sesja.calosc
        nazwy = [zs.nazwa_czesci(k, plan.projekt) for k in plan.czesci() if zs.material(k) == "TPU"] if plan else []
        radio = plan and plan.szafka and plan.szafka.radio
        nazwy += ([T("Uszczelki obu paneli")] if radio else [T("Uszczelka pokrywy")]) if self.p["uszczelnienie"] and not self.sesja.rurowa else []
        nazwy += [T("Uszczelka szybki")] if plan and (plan.oprawy or radio and plan.szafka.panele["przod"].plan.oprawy) else []
        self.lista_uszczelek.setText(T("Powstaną: ") + ", ".join(n[:1].lower() + n[1:] for n in sorted(nazwy)) + T(". Kształt uszczelki zmienisz po kliknięciu złącza na planszy.") if nazwy else T("Bez uszczelek. Wystarczy do obudowy, która stoi w pomieszczeniu."))
        self.guzik_tpu.setEnabled(bool(nazwy))

    def _pokaz_zmiany(self, zmienione):
        oproznij(self.zmiany)
        if not zmienione:
            return
        nazwy = [podpowiedzi.nazwa(k).lower() for k in zmienione[:NAJWIECEJ_NAZW]]
        reszta = T(" i {0} innych").format(len(zmienione) - NAJWIECEJ_NAZW) if len(zmienione) > NAJWIECEJ_NAZW else ""
        self.zmiany.addWidget(Komunikat(self.styl, "informacja", T("Inne niż w profilu: {0}{1}.").format(', '.join(nazwy), reszta)))
        self.zmiany.addLayout(poziom(guzik(T("Pokaż w zaawansowanym"), lambda: self.przejdz.emit("obudowa"), "lekki", podp("przejdz_do_zaawansowanego")),
                                     guzik(T("Przywróć profil"), lambda: self.sesja.zmien(pr.wroc_do_profilu), "lekki", podp("przywroc_profil")), None))

    def _pokaz_stan(self):
        oproznij(self.stan)
        r = self.sesja.raport
        if r.bledy:
            self.stan.addWidget(Komunikat(self.styl, "blad", T("Do poprawienia: {0}. {1}").format(len(r.bledy), r.bledy[0].tresc)))
        else:
            wazne = [u for u in r.ostrzezenia if u.kod != "niepotwierdzony"]
            self.stan.addWidget(Komunikat(self.styl, "ostrzezenie" if wazne else "gotowe", T("Uwagi: {0}. {1}").format(len(wazne), wazne[0].tresc) if wazne else T("Bez błędów. Przelicz bryły, a potem wyeksportuj pliki przyciskami na dole.")))
        self.stan.addWidget(guzik(T("Pokaż całą kontrolę"), lambda: self.przejdz.emit("kontrola"), podpowiedz=podp("zakladka_kontrola")))

    # ---- płytki i złącza

    def _elementy(self):
        """Przebudowa tylko wtedy, gdy zmieniło się coś poza położeniem: przeciąganie ma być płynne."""
        plan, projekt = self.sesja.calosc, self.sesja.projekt
        sciany = {(z.element, z.ident): z.sciana for z in plan.zlacza()} if plan else {}
        stan = (tuple(self.sesja.zaznaczenie), [(e["id"], e["typ"], e["nazwa"], str(e["zlacza"]), str(e["blokady"]), e.get("pietro")) for e in projekt["elementy"]], sciany, self._numery_pieter(), [{k: v for k, v in g.items() if k not in ("x", "y")} for g in projekt["galki"]], projekt["bez_obudowy"])
        if stan == self._pokazane:
            return
        self._pokazane, self.zlacza = stan, {}
        oproznij(self.elementy)
        for g in projekt["galki"]:
            self.elementy.addWidget(panel_galki.sekcja(self.sesja, self.styl, g, False))
        if not projekt["elementy"]:
            self.elementy.addWidget(dymek(etykieta(T("Przeciągnij podzespół z biblioteki na planszę albo kliknij go dwukrotnie."), "drugi", True), podp("dodaj_plytke")))
            self.elementy.addWidget(guzik(T("Obudowa krok po kroku…"), self.krok_po_kroku.emit, "glowny", podp("krok_po_kroku")))
            return
        for nr in self._numery_pieter() or (None,):
            if nr:
                self.elementy.addWidget(etykieta(pietra.opis(projekt, nr), "drugi"))
            for e in pietra.elementy(projekt, nr) if nr else projekt["elementy"]:
                self.elementy.addWidget(self._karta(e, plan.umieszczone[e["id"]].zlacza if plan else []))
        self.elementy.addLayout(poziom(guzik(T("Zaproponuj układ…"), lambda: self.przejdz.emit("uklad"), podpowiedz=podp("zakladka_uklad")),
                                       guzik(T("Więcej ustawień…"), lambda: self.przejdz.emit("element"), podpowiedz=podp("zakladka_element"))))

    def _numery_pieter(self):
        """Zajęte panele i szuflady od góry; w pudełku i rurze lista płytek nie ma podziału."""
        projekt = self.sesja.projekt
        if not self.sesja.pietrowa:
            return ()
        kolejne = [*(pietra.PANELE if self.sesja.radiowa else ()), *range(pietra.ile(projekt), 0, -1)]
        return tuple(nr for nr in kolejne if pietra.elementy(projekt, nr))

    def _karta(self, e, ustawione):
        d, ustawione = self.sesja.projekt["definicje"][e["typ"]], {z.ident: z for z in ustawione}
        uklad = pion(etykieta(e["nazwa"]), odstep=4)
        for z in d.get("zlacza", []):
            if z["rodzaj"] in RODZAJE_POMIJANE:
                continue
            for w in self._wiersze_zlacza(e, z, ustawione.get(z["id"])):
                uklad.addLayout(w)
        karta = Karta(uklad)
        karta.zaznacz(e["id"] in self.sesja.zaznaczenie)
        karta.setCursor(Qt.PointingHandCursor)
        dymek(karta, podp("zaznacz_na_planszy"))
        karta.klik.connect(lambda i=e["id"]: self.sesja.zaznacz([i]))
        return karta

    def _wiersze_zlacza(self, e, z, ustawione):
        """Wybory przy jednym złączu; uszczelkę pokazuje tylko zaznaczony element, żeby lista płytek nie urosła."""
        if z["rodzaj"] in Z_MIEJSCEM or z.get("panelowe") and z["rodzaj"] != "dlawik":
            glowny = wybor_miejsca(self.sesja, e, ustawione)
            yield wiersz(T("Miejsce"), glowny, "miejsce_sterowania")
        else:
            glowny = wybor_wyprowadzenia(self.sesja, e, z)
            yield wiersz(wielka(z["nazwa"]), glowny, "wyprowadzenie")
            if ustawione and ustawione.sciana in BOCZNE and glowny.currentData() not in ("brak", "wewnatrz"):
                yield wiersz(T("Ścianka"), wybor_scianki(self.sesja, e, z, ustawione.sciana), "sciana_zlacza")
        self.zlacza[e["id"], z["id"]] = glowny
        if ustawione and e["id"] in self.sesja.zaznaczenie:
            yield from wiersze_uszczelki(self.sesja, e, ustawione)

    def _pokaz_zlacze(self, ident, zlacze):
        cel = self.zlacza.get((ident, zlacze))
        if cel is not None and self.isVisible():
            obszar = self.findChild(QtWidgets.QScrollArea)
            QtCore.QTimer.singleShot(0, lambda: wskaz(obszar, cel))


def zapisz_tpu_do_katalogu(panel, panel_uszczelki):
    """Wspólny zapis uszczelek dla obu trybów; pyta o katalog, a wynik pokazuje dolny komunikat."""
    katalog = QtWidgets.QFileDialog.getExistingDirectory(panel, T("Gdzie zapisać uszczelki"), srodowisko.katalog_eksportu())
    if not katalog:
        return
    srodowisko.zapamietaj_katalog_eksportu(katalog)
    pliki = panel_uszczelki.zapisz_tpu_w(katalog)
    panel.komunikat("gotowe" if pliki else "blad", T("Zapisano części z TPU: {0}, w katalogu {1}").format(len(pliki), katalog) if pliki else T("Nie zapisano uszczelek. Powód jest w zakładce Uszczelka."))
