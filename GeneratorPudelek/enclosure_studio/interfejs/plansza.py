"""Obsługa planszy: zaznaczanie, przeciąganie z przyciąganiem, klawiatura i upuszczanie z biblioteki."""

import dataclasses
import math

from ..rdzen import galki, przewody as prz
from ..rdzen import wyprowadzenia
from ..rdzen.konstrukcja import prostokat_napisu
from ..rdzen.przestrzen import Uklad, suma
from .qt import Qt, QtCore, Signal
from .rysunek_planszy import RysunekPlanszy
from .widoki import izometria
from enclosure_studio.jezyk import T

P = QtCore.QPointF
MIME = "application/x-enclosure-podzespol"
CZULOSC = 6.0      # piksele: przyciąganie i trafianie w punkty
ZASIEG_OSI = 26.0  # piksele: z takiej odległości gałka wskakuje na oś


def pozycja_myszy(z):
    return z.position() if hasattr(z, "position") else P(z.pos())


class Plansza(RysunekPlanszy):
    prosba_o_dodanie = Signal(str, float, float)
    komunikat = Signal(str)

    def __init__(self, sesja, styl):
        super().__init__(sesja, styl)
        self.siatka, self.przyciaganie = 1.0, True
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.StrongFocus)
        sesja.zmieniono.connect(self.update)
        sesja.zaznaczono.connect(self.update)

    # ================================================================ trafianie

    def element_pod(self, q):
        """Najbliższy widzowi element pod kursorem; zaznaczony wygrywa, więc da się przesuwać także zasłonięty."""
        plan, zaznaczone = self.sesja.plan_planszy, self.sesja.zaznaczenie
        if not plan:
            return None
        for u in sorted(reversed(self._od_najdalszego(plan)), key=lambda v: v.id not in zaznaczone):
            if any(self._wielokat_bryly(b).containsPoint(q, Qt.OddEvenFill) for b in u.sztywne()):
                return u.id
        return None

    def _przewod_pod(self, q):
        """(identyfikator, odcinek) przewodu pod kursorem."""
        for przewod in self.sesja.projekt["przewody"]:
            punkty = prz.trasa(przewod, self.sesja.plan.umieszczone) if self.sesja.plan else None
            for i, (a, b) in enumerate(zip(punkty or [], (punkty or [])[1:])):
                if _odleglosc_odcinka(q, self.rzutuj(a), self.rzutuj(b)) < max(CZULOSC, przewod["srednica"] * self.skala / 2):
                    return przewod["id"], i
        return None, None

    def _punkt_przewodu_pod(self, q):
        for przewod in self.sesja.projekt["przewody"]:
            if przewod["id"] not in self.sesja.zaznaczenie:
                continue
            for i, a in enumerate(przewod["punkty"]):
                d = self.rzutuj(a) - q
                if math.hypot(d.x(), d.y()) < CZULOSC + 3:
                    return przewod, i
        return None, None

    def zlacze_pod(self, q):
        """Złącze, którego wtyczkę, otwór albo uszczelkę wskazuje kursor; najbliższe, gdy zachodzą na siebie."""
        plan = self.sesja.plan
        if not plan or self.nazwa_rzutu == "izo":
            return None
        trafione = []
        for z in plan.zlacza():
            if not z.otwarte or z.sciana is None:
                continue
            bryly = [b for b in [wyprowadzenia.obwiednia_wtyczki(z)] if b and self.warstwy["serwis"]]
            bryly += [k.bryla() for k in plan.ksztalty if k.wlasciciel == z.element and (k.opis.startswith(z.nazwa) or z.ident in k.czesc)]
            if any(self._wielokat_bryly(b).containsPoint(q, Qt.OddEvenFill) for b in bryly):
                d = self.rzutuj(z.punkt) - q
                trafione.append((math.hypot(d.x(), d.y()), z))
        return min(trafione, key=lambda t: t[0])[1] if trafione else None

    def dopasuj_zaznaczenie(self):
        """Lupa ze strzałką: przybliża zaznaczone elementy, a bez zaznaczenia pokazuje całą obudowę."""
        plan, zaznaczone = self.sesja.plan_planszy, self.sesja.zaznaczenie
        bryly = [b for i in zaznaczone if plan and i in plan.umieszczone for b in plan.umieszczone[i].wewnetrzne()]
        self.dopasuj_do(bryly) if bryly else self.dopasuj()

    def _napis_pod(self, q):
        plan = self.sesja.plan
        b = prostokat_napisu(plan) if plan and self.nazwa_rzutu == "gora" else None
        return bool(b) and self._wielokat_bryly(b).boundingRect().contains(q)

    # ================================================================ mysz

    def mousePressEvent(self, z):
        q = pozycja_myszy(z)
        self.setFocus()
        if z.button() == Qt.MiddleButton or (z.button() == Qt.LeftButton and self.nazwa_rzutu == "izo"):
            rodzaj = "obrot" if self.nazwa_rzutu == "izo" and z.button() == Qt.LeftButton else "przewijanie"
            self.gest = {"rodzaj": rodzaj, "od": q}
            self.dopasuj_po_pokazaniu = False
            return
        if z.button() != Qt.LeftButton or not self.sesja.plan:
            return
        if self._chwyc_galke(q):
            return
        if self.sesja.plan_planszy.szafka:
            self._wejdz_na_pietro(q)
            return
        dodawanie = bool(z.modifiers() & (Qt.ControlModifier | Qt.ShiftModifier))
        self._zacznij_gest(q, dodawanie)
        self.update()

    # ---- gałka luzem: jedzie pod kursorem, a blisko osi sama na nią wskakuje

    def _chwyc_galke(self, q):
        ident = self.galka_pod(q)
        if ident is None:
            return False
        self.sesja.zaznacz([ident])
        ksztalty = self.galki_luzem()[ident]
        self.gest = {"rodzaj": "galka", "od": q, "galka": ident, "start": ksztalty, "ksztalty": ksztalty, "ruszony": False, "cel": None}
        self.update()
        return True

    def _gest_galka(self, q, swobodnie):
        d, gest = q - self.gest["od"], self.gest
        if not gest["ruszony"] and math.hypot(d.x(), d.y()) < 3:
            return
        gest["ruszony"] = True
        v = self.rzut.przesuniecie(d.x() / self.skala, -d.y() / self.skala)
        g = 0.1 if swobodnie or not self.przyciaganie else self.siatka
        v = tuple(round(a / g) * g for a in v)
        uklad = gest["start"][0].uklad.przesuniety(v)
        gest["cel"] = None if swobodnie else self._os_przy(gest["start"], uklad)
        if gest["cel"]:
            os_ = gest["cel"]
            uklad = os_.uklad.zloz(Uklad(przesuniecie=(0.0, 0.0, min(os_.z0, os_.z1) - galki.SPOD)))
            self.komunikat.emit(T("Puść, a gałka trafi na oś: {0}").format(self.sesja.element(os_.wlasciciel)["nazwa"]))
        else:
            self.komunikat.emit("")
        gest["ksztalty"] = [dataclasses.replace(k, uklad=uklad) for k in gest["start"]]

    def _os_przy(self, ksztalty, uklad):
        """Oś, do której gałka jest dość blisko na ekranie; im większa gałka, tym łatwiej trafić."""
        srodek = sum(min(k.z0, k.z1) + max(k.z0, k.z1) for k in ksztalty if k.rodzaj == "galka") / 2
        q, r = self.rzutuj(uklad.punkt((0.0, 0.0, srodek))), max(k.dane[0].r for k in ksztalty if k.rodzaj == "galka") * self.skala
        odleglosci = [(math.hypot((self.rzutuj(self.siedzenie(k)) - q).x(), (self.rzutuj(self.siedzenie(k)) - q).y()), n, k) for n, k in enumerate(self.osie_planszy())]
        blisko = min(odleglosci, default=(math.inf, 0, None))
        return blisko[2] if blisko[0] < min(max(ZASIEG_OSI, 0.6 * r), 3 * ZASIEG_OSI) else None

    def _pusc_galke(self, gest):
        if not gest["ruszony"]:
            return
        if gest["cel"]:
            self.komunikat.emit(self.sesja.zaloz_galke(gest["galka"], gest["cel"].wlasciciel))
            return
        g = galki.znajdz(self.sesja.projekt, gest["galka"])
        swiat = self.uklad_planszy.punkt(gest["ksztalty"][0].uklad.przesuniecie)
        x, y = galki.miejsce_w_sciance(self.sesja.calosc, g, swiat)
        self.sesja.zmien_galke(g["id"], x=round(x, 1), y=round(y, 1))

    def _wejdz_na_pietro(self, q):
        """Cała szafka służy do oglądania: kliknięcie otwiera szufladę, a zmiany robi się już w niej."""
        nr, ident = self.pietro_pod(q), self.element_pod(q)
        if nr is None:
            return
        self.sesja.pokaz_pietro(nr)
        if ident and self.sesja.element(ident):
            self.sesja.zaznacz([ident])
        self.dopasuj()

    def _zacznij_gest(self, q, dodawanie):
        przewod, i = self._punkt_przewodu_pod(q)
        if przewod:
            self.gest = {"rodzaj": "punkt", "od": q, "przewod": przewod["id"], "punkt": i, "start": list(przewod["punkty"][i])}
            return
        ident = self.element_pod(q)
        if ident is None:
            ident, _ = self._przewod_pod(q)
        if ident is None and self._napis_pod(q):
            ident = "napis"
        zlacze = None if ident == "napis" or dodawanie else self.zlacze_pod(q)
        if ident is None and zlacze:
            self.sesja.zaznacz([zlacze.element])
            self.sesja.wskazano_zlacze.emit(zlacze.element, zlacze.ident)
            return
        if ident is None:
            self.gest = {"rodzaj": "ramka", "od": q, "do": q, "dodawanie": dodawanie}
            return
        z = self.sesja.zaznaczenie
        if dodawanie:
            self.sesja.zaznacz([i for i in z if i != ident] if ident in z else z + [ident])
        elif ident not in z:
            self.sesja.zaznacz([ident])
        if zlacze and zlacze.element == ident:
            self.sesja.wskazano_zlacze.emit(ident, zlacze.ident)
        self._zacznij_przesuwanie(q, ident)

    def _zacznij_przesuwanie(self, q, ident):
        starty = {e["id"]: (e["x"], e["y"], e["z"]) for e in self.sesja.zaznaczone_elementy}
        self.gest = {"rodzaj": "przesuwanie", "od": q, "starty": starty, "glowny": ident, "ruszony": False,
                     "napis": self._przesuniecie_napisu() if ident == "napis" else None}

    def mouseMoveEvent(self, z):
        q = pozycja_myszy(z)
        self.mysz = q
        if not self.gest:
            self._kursor(q)
            self.update()
            return
        getattr(self, "_gest_" + self.gest["rodzaj"])(q, bool(z.modifiers() & Qt.AltModifier))
        self.update()

    def _kursor(self, q):
        if self.sesja.plan_planszy and self.galka_pod(q):
            self.setCursor(Qt.OpenHandCursor)
            return
        if self.sesja.plan_planszy and self.sesja.plan_planszy.szafka:
            self.setCursor(Qt.PointingHandCursor if self.nazwa_rzutu != "izo" and self.pietro_pod(q) else Qt.ArrowCursor)
            return
        nad = self.nazwa_rzutu != "izo" and (self._punkt_przewodu_pod(q)[0] or self.element_pod(q) or self._przewod_pod(q)[0] or self._napis_pod(q))
        zlacze = not nad and self.nazwa_rzutu != "izo" and self.zlacze_pod(q)
        self.setCursor(Qt.SizeAllCursor if nad else Qt.PointingHandCursor if zlacze else Qt.ArrowCursor)

    def _gest_przewijanie(self, q, _):
        d = q - self.gest["od"]
        self.srodek = [self.srodek[0] - d.x() / self.skala, self.srodek[1] + d.y() / self.skala]
        self.gest["od"] = q

    def _gest_obrot(self, q, _):
        d = q - self.gest["od"]
        self.kat_izo = [self.kat_izo[0] - 0.5 * d.x(), max(-89.0, min(89.0, self.kat_izo[1] + 0.5 * d.y()))]
        self.rzut = izometria(*self.kat_izo)
        self.gest["od"] = q

    def _gest_ramka(self, q, _):
        self.gest["do"] = q

    def _gest_punkt(self, q, swobodnie):
        d = q - self.gest["od"]
        v = self.rzut.przesuniecie(d.x() / self.skala, -d.y() / self.skala)
        g = 0.1 if swobodnie or not self.przyciaganie else self.siatka
        nowy = [round((self.gest["start"][i] + v[i]) / g) * g if v[i] else self.gest["start"][i] for i in range(3)]

        def zmiana(p):
            przewod = next(x for x in p["przewody"] if x["id"] == self.gest["przewod"])
            przewod["punkty"][self.gest["punkt"]], przewod["auto"] = nowy, False
        self.sesja.zmien(zmiana, ostatecznie=False)

    def _gest_przesuwanie(self, q, swobodnie):
        d = q - self.gest["od"]
        if not self.gest["ruszony"] and math.hypot(d.x(), d.y()) < 3:
            return
        self.gest["ruszony"] = True
        self.dopasuj_po_pokazaniu = False
        du, dv = d.x() / self.skala, -d.y() / self.skala
        if self.gest["napis"]:
            self._przesun_napis(du, dv, swobodnie)
            return
        ruchome = [i for i in self.gest["starty"] if self._mozna_ruszyc(i)]
        if not ruchome:
            self.komunikat.emit(T("Położenie tego elementu jest zablokowane."))
            return
        self._przesun_elementy(ruchome, du, dv, swobodnie or not self.przyciaganie)

    def _mozna_ruszyc(self, ident):
        blokady = self.sesja.element(ident)["blokady"]
        if self.rzut.osie == (0, 1):
            return not blokady.get("pozycja")
        return not (blokady.get("pozycja") and blokady.get("wysokosc"))

    def _przesuniecie_napisu(self):
        plan = self.sesja.plan
        return tuple(a - b for a, b in zip(plan.srodek_napisu, plan.wnetrze.srodek))

    def _przesun_napis(self, du, dv, swobodnie):
        g = 0.1 if swobodnie else self.siatka
        x, y = (round((a + b) / g) * g for a, b in zip(self.gest["napis"], (du, dv)))
        self.sesja.zmien(lambda p: p["parametry"].update(napis_x=x, napis_y=y, napis_auto=False), ostatecznie=False)

    def _przesun_elementy(self, ruchome, du, dv, swobodnie):
        """Element główny przyciąga się do siatki i sąsiadów, reszta zaznaczenia jedzie z nim o tyle samo."""
        glowny = self.gest["glowny"] if self.gest["glowny"] in ruchome else ruchome[0]
        v = self.rzut.przesuniecie(du, dv)
        if self.sesja.rurowa and (abs(v[1]) > 1.0 or abs(v[2]) > 1.0):
            self._uwolnij_zlacza(ruchome)
        start = self.gest["starty"][glowny]
        self.prowadnice = []
        if swobodnie:
            v = tuple(round(a, 1) for a in v)
        else:
            v = self._przyciagnij(glowny, start, v)
        self.sesja.zmien(lambda _: [self._ustaw(i, v) for i in ruchome], ostatecznie=False)

    def _uwolnij_zlacza(self, ruchome):
        for ident in ruchome:
            self.sesja.uwolnij_z_osi(ident)
            e = self.sesja.element(ident)
            if e["mocowanie"].get("na_osi") is False and ident not in self.gest.setdefault("uwolnione", {}):
                self.gest["uwolnione"][ident] = self.gest["starty"][ident] = (e["x"], e["y"], e["z"])

    def _ustaw(self, ident, v):
        e, (x, y, z) = self.sesja.element(ident), self.gest["starty"][ident]
        if not e["blokady"].get("pozycja"):
            e["x"], e["y"] = round(x + v[0], 3), round(y + v[1], 3)
        if v[2] and not e["blokady"].get("wysokosc"):
            # Odstęp elementu na pokrywie liczy się w dół, więc ruch w górę go zmniejsza.
            nowe = round(z + (-v[2] if e["montaz"] == "pokrywa" else v[2]), 3)
            e["z"] = nowe if e["mocowanie"].get("na_osi") is False else max(0.0, nowe)      # w rurze oś dekielka może leżeć poniżej szuflady

    def _przyciagnij(self, ident, start, v):
        g, wynik = self.siatka, [0.0, 0.0, 0.0]
        for i in range(3):
            if abs(v[i]) > 1e-9:
                wynik[i] = round((start[i] + v[i]) / g) * g - start[i]
        if self.sesja.plan and self.rzut.osie:
            for i in self.rzut.osie:
                if i < 2 and abs(v[i]) > 1e-9:
                    trafienie = self._linia_sasiada(ident, i, v[i])
                    if trafienie:
                        wynik[i], linia = trafienie
                        u = self.rzut.punkt(tuple(linia if n == i else 0 for n in range(3)))
                        self.prowadnice.append((True, u[0]) if self.rzut.osie[0] == i else (False, u[1]))
        return tuple(wynik)

    def _linia_sasiada(self, ident, os, ruch):
        """Szuka krawędzi lub osi sąsiada bliżej niż kilka pikseli; zwraca (przesunięcie, współrzędna)."""
        plan, prog = self.sesja.plan, CZULOSC / self.skala
        ja, e = plan.umieszczone[ident], self.sesja.element(ident)
        biezace = self.gest["starty"][ident][os] + ruch - (e["x"], e["y"])[os]
        moje = _linie(ja, os)
        najlepsza = None
        for u in plan.umieszczone.values():
            if u.id in self.gest["starty"]:
                continue
            for a in _linie(u, os):
                for m in moje:
                    d = a - (m + biezace)
                    if abs(d) < prog and (najlepsza is None or abs(d) < abs(najlepsza[0])):
                        najlepsza = (d, a)
        return (ruch + najlepsza[0], najlepsza[1]) if najlepsza else None

    def mouseReleaseEvent(self, z):
        gest, self.gest, self.prowadnice = self.gest, None, []
        if not gest:
            return
        if gest["rodzaj"] == "ramka":
            self._zaznacz_ramka(gest)
        elif gest["rodzaj"] == "galka":
            self._pusc_galke(gest)
        elif gest["rodzaj"] in ("przesuwanie", "punkt"):
            self.sesja.zatwierdz()
        self.update()

    def _zaznacz_ramka(self, gest):
        r = QtCore.QRectF(gest["od"], gest["do"]).normalized()
        trafione = [] if r.width() < 3 and r.height() < 3 else [
            u.id for u in self.sesja.plan.umieszczone.values()
            if r.contains(self._wielokat([n for b in u.sztywne() for n in b.naroza()]).boundingRect())]
        self.sesja.zaznacz((self.sesja.zaznaczenie if gest["dodawanie"] else []) + trafione)

    def mouseDoubleClickEvent(self, z):
        """Podwójne kliknięcie przewodu dokłada punkt załamania."""
        q = pozycja_myszy(z)
        ident, odcinek = self._przewod_pod(q) if self.sesja.plan and self.nazwa_rzutu != "izo" else (None, None)
        if ident is None:
            return
        przewod = next(x for x in self.sesja.projekt["przewody"] if x["id"] == ident)
        punkty = prz.trasa(przewod, self.sesja.plan.umieszczone)
        nowy = [round((a + b) / 2, 1) for a, b in zip(punkty[odcinek], punkty[odcinek + 1])]
        u, v = self.z_ekranu(q)
        cu, cv = self.rzut.punkt(nowy)
        nowy = list(suma(nowy, self.rzut.przesuniecie(u - cu, v - cv)))
        self.sesja.zmien(lambda _: (przewod.update(auto=False), przewod["punkty"].insert(odcinek, [round(a, 1) for a in nowy])))
        self.sesja.zaznacz([ident])

    def leaveEvent(self, _):
        self.mysz = None
        self.update()

    def wheelEvent(self, z):
        q = pozycja_myszy(z)
        przed = self.z_ekranu(q)
        self.skala = max(0.5, min(60.0, self.skala * 1.0015 ** z.angleDelta().y()))
        po = self.z_ekranu(q)
        self.srodek = [self.srodek[0] + przed[0] - po[0], self.srodek[1] + przed[1] - po[1]]
        self.dopasuj_po_pokazaniu = False
        self.update()

    # ================================================================ klawiatura

    STRZALKI = {Qt.Key_Left: (-1, 0), Qt.Key_Right: (1, 0), Qt.Key_Up: (0, 1), Qt.Key_Down: (0, -1)}

    def event(self, z):
        # FreeCAD przechwytuje pojedyncze litery i Delete jako skróty; tu mają działać na planszy.
        if z.type() == QtCore.QEvent.ShortcutOverride and (z.key() in self.STRZALKI or z.key() in (Qt.Key_R, Qt.Key_F, Qt.Key_Delete, Qt.Key_Escape, Qt.Key_Z, Qt.Key_Y, Qt.Key_A, Qt.Key_D)):
            z.accept()
            return True
        return super().event(z)

    def keyPressEvent(self, z):
        ctrl, shift = bool(z.modifiers() & Qt.ControlModifier), bool(z.modifiers() & Qt.ShiftModifier)
        k, s = z.key(), self.sesja
        if k in self.STRZALKI and self.rzut.osie:
            self._przesun_strzalka(*self.STRZALKI[k], 0.1 if shift else self.siatka)
        elif ctrl and k == Qt.Key_Z:
            s.ponow() if shift else s.cofnij()
        elif ctrl and k == Qt.Key_Y:
            s.ponow()
        elif ctrl and k == Qt.Key_A:
            s.zaznacz(list(s.plan.umieszczone) if s.plan else [])
        elif ctrl and k == Qt.Key_D:
            s.powiel()
        elif k == Qt.Key_R:
            s.obroc(-90 if shift else 90)
        elif k == Qt.Key_F:
            self.dopasuj()
        elif k == Qt.Key_Delete:
            s.usun_zaznaczone()
        elif k == Qt.Key_Escape:
            self._przerwij_gest()
        else:
            super().keyPressEvent(z)

    def _przesun_strzalka(self, du, dv, krok):
        g = self.sesja.zaznaczona_galka
        if g:
            x, y, _ = self.rzut.przesuniecie(du * krok, dv * krok)
            self.sesja.zmien_galke(g["id"], x=round(g["x"] + x, 1), y=round(g["y"] + y, 1))
            return
        starty = {e["id"]: (e["x"], e["y"], e["z"]) for e in self.sesja.zaznaczone_elementy}
        self.gest = {"starty": starty}
        ruchome, v = [i for i in starty if self._mozna_ruszyc(i)], self.rzut.przesuniecie(du * krok, dv * krok)
        if ruchome:
            self.sesja.zmien(lambda _: [self._ustaw(i, v) for i in ruchome])
        self.gest = None

    def _przerwij_gest(self):
        if self.gest and self.gest["rodzaj"] == "przesuwanie" and self.gest["ruszony"] and not self.gest["napis"]:
            self.sesja.zmien(lambda _: [self._ustaw(i, (0, 0, 0)) or self.sesja.element(i).update(z=s[2]) for i, s in self.gest["starty"].items()], ostatecznie=False)
        self.gest, self.prowadnice = None, []
        self.sesja.zaznacz([])
        self.update()

    # ================================================================ upuszczanie z biblioteki

    def dragEnterEvent(self, z):
        if z.mimeData().hasFormat(MIME):
            z.acceptProposedAction()

    def dragMoveEvent(self, z):
        typ = bytes(z.mimeData().data(MIME)).decode("utf-8")
        self.duch = (self.sesja.biblioteka.podzespoly[typ], pozycja_myszy(z))
        z.acceptProposedAction()
        self.update()

    def dragLeaveEvent(self, _):
        self.duch = None
        self.update()

    def dropEvent(self, z):
        typ = bytes(z.mimeData().data(MIME)).decode("utf-8")
        self.duch = None
        x, y = self._miejsce_na_planie(pozycja_myszy(z))
        z.acceptProposedAction()
        if self.sesja.cala_szafka and self.sesja.pietrowa:
            self.sesja.pokaz_pietro(self.pietro_pod(pozycja_myszy(z)) or self.sesja.pietro)
        self.prosba_o_dodanie.emit(typ, x, y)

    def _miejsce_na_planie(self, q):
        """Punkt upuszczenia na siatce; w widokach bocznych brakującą współrzędną jest środek wnętrza."""
        u, v = self.z_ekranu(q)
        srodek = self.sesja.plan.wnetrze.srodek if self.sesja.plan else (0.0, 0.0)
        if not self.rzut.osie:
            return srodek
        p, g = self.rzut.przesuniecie(u, v), self.siatka
        return tuple(round(p[i] / g) * g if i in self.rzut.osie else srodek[i] for i in range(2))


def _linie(u, os):
    """Krawędzie i oś płytki wzdłuż danej osi obudowy."""
    b = u.bryly[0]
    return b.dol[os], (b.dol[os] + b.gora[os]) / 2, b.gora[os]


def _odleglosc_odcinka(q, a, b):
    d = b - a
    m = d.x() ** 2 + d.y() ** 2
    t = 0 if m < 1e-9 else max(0.0, min(1.0, ((q.x() - a.x()) * d.x() + (q.y() - a.y()) * d.y()) / m))
    return math.hypot(q.x() - a.x() - t * d.x(), q.y() - a.y() - t * d.y())
