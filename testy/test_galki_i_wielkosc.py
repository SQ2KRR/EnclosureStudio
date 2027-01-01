"""Testy gałek luzem i wielkości obudowy, bez FreeCAD. Uruchomienie z katalogu repozytorium: python3 -m unittest discover testy"""

import copy
import math
import os
import sys
import unittest

os.environ["SQ2KRR_JEZYK"] = "pl"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "GeneratorPudelek"))
from enclosure_studio.rdzen import biblioteka, galka, galki, konstrukcja, montaz, pietra, projekt, radio_gotowe, uklad_radia, uklad_rury, walidacja, wielkosc
from enclosure_studio.rdzen.ksztalty import DODAJ

BIBLIOTEKA = biblioteka.Biblioteka()
KSZTALTY = "prostokatna", "rurowa", "szufladowa", "radiowa"


def obudowa(ksztalt, typy=("enkoder_ec11", "potencjometr_16", "arduino_nano")):
    p = projekt.nowy("próba")
    p["wkrety"] = copy.deepcopy(BIBLIOTEKA.wkrety)
    for n, typ in enumerate(typy):
        projekt.dodaj_element(p, BIBLIOTEKA.podzespoly[typ], 30.0 * n, 0.0)
    uklad_rury.ustaw_ksztalt(p, ksztalt)
    return p


def zestaw(nazwa="nowoczesna"):
    p = radio_gotowe.nowa(nazwa, BIBLIOTEKA, projekt.nowy(), radio_gotowe.JAK_W_ZESTAWIE)
    p["parametry"]["radio_samouklad"] = True
    uklad_radia.rozloz(p)
    return p


def zmien(p, zmiana):
    """Tak samo robi sesja edytora: zmiana, a po niej dobranie wielkości."""
    przed = copy.deepcopy(p)
    zmiana(p)
    wielkosc.po_zmianie(przed, p)
    return p


def wymiary(p):
    return wielkosc.zmierz(konstrukcja.zbuduj(p))


def wstaw_galke(p, styl="teren"):
    sr, wys, ust = galka.gotowa(styl)
    scianka = "przod" if pietra.radiowa(p) else None
    g = galki.nowa(p, sr, wys, ust, scianka=scianka)
    galki.usun(p, [g["id"]])
    g["x"], g["y"] = galki.wolne_miejsce(konstrukcja.zbuduj(p), galki.promien(g), scianka)
    p["galki"].append(g)
    return g


def przenika(plan):
    """Czy walec którejś gałki luzem wchodzi w obudowę albo w podzespół."""
    obce = [k.bryla() for k in plan.ksztalty if k.dzialanie == DODAJ and k.wlasciciel not in plan.luzem] + [b for u in plan.umieszczone.values() for b in u.sztywne()]
    return any(_w_srodku(ksztalty, b) for ksztalty in plan.luzem.values() for b in obce)


def _w_srodku(ksztalty, bryla):
    uklad, r = ksztalty[0].uklad, max(k.dane[0].r for k in ksztalty if k.rodzaj == "galka")
    naroza = [uklad.odwrotnie(q) for q in bryla.naroza()]
    od, do = ([f(q[i] for q in naroza) for i in range(3)] for f in (min, max))
    z0, z1 = (f(f(k.z0, k.z1) for k in ksztalty) for f in (min, max))
    return math.hypot(max(od[0], 0, -do[0]), max(od[1], 0, -do[1])) < r - 0.01 and od[2] < z1 - 0.01 and do[2] > z0 + 0.01


class GalkiLuzem(unittest.TestCase):
    def test_galka_jest_osobna_czescia_i_nie_powieksza_obudowy(self):
        for ksztalt in KSZTALTY:
            with self.subTest(ksztalt):
                p = obudowa(ksztalt)
                bylo = wymiary(p)
                g = wstaw_galke(p)
                plan = konstrukcja.zbuduj(p)
                self.assertIn(g["id"], plan.luzem)
                self.assertEqual(bylo, wymiary(p))
                self.assertFalse(przenika(plan))

    def test_przesuwana_po_obudowie_nigdy_w_nia_nie_wchodzi(self):
        for ksztalt in KSZTALTY:
            p = obudowa(ksztalt)
            g = wstaw_galke(p)
            for x in range(-60, 160, 44):
                for y in range(-60, 120, 45):
                    with self.subTest(f"{ksztalt} {x} {y}"):
                        g.update(x=x, y=y)
                        self.assertFalse(przenika(konstrukcja.zbuduj(p)))

    def test_osie_maja_tylko_enkodery_i_potencjometry(self):
        for ksztalt in KSZTALTY:
            with self.subTest(ksztalt):
                p = obudowa(ksztalt)
                self.assertEqual({e["id"] for e in p["elementy"][:2]}, {k.wlasciciel for k in galki.osie(konstrukcja.zbuduj(p))})

    def test_zakladanie_zamiana_i_zdejmowanie(self):
        p = obudowa("prostokatna")
        a, b = p["elementy"][:2]
        g = wstaw_galke(p)
        galki.zaloz(p, g["id"], a["id"])
        self.assertEqual([], p["galki"])
        self.assertEqual(g["sr"], galki.zalozona(p, a)[0])
        druga = wstaw_galke(p, "korbka")
        duza = druga["sr"]
        galki.zaloz(p, druga["id"], a["id"])
        self.assertEqual([g["sr"]], [q["sr"] for q in p["galki"]], "poprzednia gałka ma zostać luzem")
        galki.przeloz(p, a["id"], b["id"])
        self.assertEqual(duza, galki.zalozona(p, b)[0])
        galki.zdejmij(p, b["id"], konstrukcja.zbuduj(p))
        self.assertEqual(2, len(p["galki"]))
        self.assertFalse(galki.zalozona(p, b)[0])
        self.assertFalse(przenika(konstrukcja.zbuduj(p)))

    def test_projekt_z_wersji_bez_galek_luzem(self):
        p = obudowa("prostokatna")
        wzor = wymiary(p)
        for pole in ("galki", "trzymane", "bez_obudowy"):
            p.pop(pole)
        self.assertEqual(wzor, wymiary(p))

    def test_zestaw_do_zlozenia_galki(self):
        p = obudowa("prostokatna")
        wstaw_galke(p)
        self.assertTrue(any("Złóż gałkę" in k[0] if isinstance(k, tuple) else "Złóż gałkę" in str(k) for k in montaz.kroki(konstrukcja.zbuduj(p))))


class Wielkosc(unittest.TestCase):
    def test_duzy_glosnik_z_przodu_zostaje_z_przodu_a_obudowa_rosnie(self):
        p = zestaw()
        bylo = wymiary(p)
        glosnik = BIBLIOTEKA.podzespoly["glosnik_okragly"]
        zmien(p, lambda q: uklad_radia.ustaw_sztuki(q, glosnik, "przod", 1, "77 mm"))
        uklad_radia.rozloz(p)
        e = next(e for e in p["elementy"] if e["typ"] == glosnik["id"])
        self.assertEqual("przod", e["pietro"])
        self.assertGreater(wymiary(p)["radio_szer"], bylo["radio_szer"] + 50)
        self.assertEqual([], [u.tresc for u in walidacja.sprawdz(konstrukcja.zbuduj(p)).bledy])
        zmien(p, lambda q: projekt.usun_elementy(q, [e["id"]]))
        for n, mm in wymiary(p).items():
            self.assertLessEqual(mm, bylo[n] + 0.1, n)

    def test_usuniecie_nigdy_nie_powieksza(self):
        for nazwa in ("nowoczesna", "retro"):
            p = zestaw(nazwa)
            for _ in range(4):
                bylo, ostatni = wymiary(p), p["elementy"][-1]["id"]
                zmien(p, lambda q: projekt.usun_elementy(q, [ostatni]))
                with self.subTest(f"{nazwa} {ostatni}"):
                    self.assertTrue(all(mm <= bylo[n] + 0.1 for n, mm in wymiary(p).items()))

    def test_wpisany_wymiar_jest_trzymany(self):
        proby = [(zestaw(), "radio_szer", (300.0, 200.0, 150.0)), (obudowa("prostokatna"), "min_dx", (150.0, 180.0)), (obudowa("rurowa"), "rura_dl", (260.0,)), (obudowa("szufladowa"), "szafka_szer", (200.0,))]
        for p, nazwa, liczby in proby:
            for mm in liczby:
                with self.subTest(f"{nazwa} {mm}"):
                    zmien(p, lambda q: wielkosc.trzymaj(q, nazwa, mm))
                    self.assertAlmostEqual(mm, wymiary(p)[nazwa], delta=0.1)
            ostatni = p["elementy"][-1]["id"]
            zmien(p, lambda q: projekt.usun_elementy(q, [ostatni]))
            self.assertAlmostEqual(liczby[-1], wymiary(p)[nazwa], delta=0.1, msg="po usunięciu elementu")
            zmien(p, lambda q: wielkosc.trzymaj(q, nazwa, None))
            self.assertLess(wymiary(p)[nazwa], max(liczby))

    def test_za_maly_wymiar_nie_robi_wiezy(self):
        p = zmien(zestaw(), lambda q: wielkosc.trzymaj(q, "radio_szer", 100.0))
        jest = wymiary(p)
        self.assertGreater(jest["radio_szer"], 100.0)
        self.assertLess(jest["radio_wys"], 2 * jest["radio_szer"])
        self.assertEqual([], [u.tresc for u in walidacja.sprawdz(konstrukcja.zbuduj(p)).bledy])

    def test_powrot_z_rury_nie_robi_radiostacji_na_metr(self):
        p = zestaw()
        bylo = wymiary(p)["radio_szer"]
        for ksztalt in ("rurowa", "szufladowa", "radiowa"):
            uklad_rury.ustaw_ksztalt(p, ksztalt)
        self.assertLess(wymiary(p)["radio_szer"], 1.2 * bylo)


if __name__ == "__main__":
    unittest.main()
