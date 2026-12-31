"""Testy rdzenia bez FreeCAD. Uruchomienie z katalogu repozytorium: python3 -m unittest discover testy"""

import copy
import glob
import json
import os
import sys
import unittest

os.environ["SQ2KRR_JEZYK"] = "pl"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "GeneratorPudelek"))
from enclosure_studio.rdzen import biblioteka, konstrukcja, kreator, projekt, radiator, uklad_auto

BIBLIOTEKA = biblioteka.Biblioteka()


def ulozony(typy, **parametry):
    p = projekt.nowy("próba")
    p["wkrety"] = copy.deepcopy(BIBLIOTEKA.wkrety)
    p["parametry"].update(parametry)
    for typ in typy:
        projekt.dodaj_element(p, BIBLIOTEKA.podzespoly[typ])
    wynik = uklad_auto.Wynik()
    for _ in kreator.szukanie(p, wynik):
        pass
    return konstrukcja.zbuduj(wynik.propozycje[0].projekt)


def zebra(plan, czesc):
    return [k.bryla() for k in plan.ksztalty if k.czesc == czesc and k.opis == radiator.OPIS]


def teksty(o, pole=""):
    """Wszystkie teksty wpisu biblioteki, które widzi użytkownik."""
    if isinstance(o, dict):
        return [t for k, v in o.items() for t in teksty(v, k)]
    if isinstance(o, list):
        return [t for v in o for t in teksty(v, pole)]
    return [o] if isinstance(o, str) and pole in biblioteka.POLA_TEKSTU else []


class Biblioteka(unittest.TestCase):
    def test_kazdy_wpis_sie_wczytuje_i_ma_komplet_wymiarow(self):
        self.assertEqual(BIBLIOTEKA.pominiete, [])
        # Szablon własnej płytki i nierozpoznany ESP celowo czekają na wymiary.
        bez_wymiarow = {i for i, d in BIBLIOTEKA.podzespoly.items() if biblioteka.brakujace(d)}
        self.assertLessEqual(bez_wymiarow, {"plytka_wlasna", "esp_antena_zewnetrzna"})

    def test_teksty_sa_przetlumaczone(self):
        """Nazwy własne, takie jak „ESP32-CAM”, zostają bez zmian, więc pytamy tylko o teksty z polskimi literami."""
        katalog = os.path.join(os.path.dirname(__file__), "..", "GeneratorPudelek")
        slowniki = {}
        for jezyk in ("en", "ru"):
            with open(os.path.join(katalog, "enclosure_studio", "jezyki", f"{jezyk}.json"), encoding="utf-8") as plik:
                slowniki[jezyk] = json.load(plik)
        for sciezka in glob.glob(os.path.join(katalog, "biblioteka", "*", "*.json")):
            with open(sciezka, encoding="utf-8") as plik:
                polskie = {t for t in teksty(json.load(plik)) if set(t.lower()) & set("ąćęłńóśźż")}
            for jezyk, slownik in slowniki.items():
                self.assertEqual(polskie - set(slownik), set(), (jezyk, os.path.basename(sciezka)))

    def test_otwory_leza_na_plytce(self):
        for ident, d in BIBLIOTEKA.podzespoly.items():
            if not d.get("otwory") or biblioteka.brakujace(d):
                continue
            postac = biblioteka.Postac(d)
            od, do = postac.baza()
            for x, y, sr in postac.otwory():
                with self.subTest(ident):
                    self.assertTrue(od[0] <= x - sr / 2 and x + sr / 2 <= do[0] and od[1] <= y - sr / 2 and y + sr / 2 <= do[1])

    def test_zakladka_nie_odcina_zaczepow(self):
        plan = ulozony(["bh1750_modul"])
        szczyt = max(k.bryla().gora[2] for k in plan.ksztalty if k.opis == "zaczep")
        self.assertLessEqual(szczyt, plan.wnetrze.h - plan.p["zakladka"] + 1e-6)


class Radiator(unittest.TestCase):
    def test_domyslnie_nie_ma_zeber(self):
        plan = ulozony(["arduino_nano"])
        self.assertEqual(zebra(plan, "korpus") + zebra(plan, "pokrywa"), [])

    def test_zebra_omijaja_okno_i_powiekszaja_gabaryt(self):
        gladka, zebrowana = ulozony(["lcd_1602_i2c"]), ulozony(["lcd_1602_i2c"], radiator="sciany_i_pokrywa")
        self.assertAlmostEqual(zebrowana.gabaryty[0] - gladka.gabaryty[0], 2 * zebrowana.p["radiator_wys"], places=3)
        okno = next(z for z in zebrowana.zlacza() if z.rodzaj == "okno")
        pol_x, pol_y = (okno.gniazdo[n] / 2 for n in ("szer", "wys"))
        for b in zebra(zebrowana, "pokrywa"):
            obok = b.dol[0] > okno.punkt[0] + pol_x or b.gora[0] < okno.punkt[0] - pol_x or b.dol[1] > okno.punkt[1] + pol_y or b.gora[1] < okno.punkt[1] - pol_y
            self.assertTrue(obok)

    def test_stary_projekt_otwiera_sie_bez_zeber(self):
        stary = projekt.nowy("stary")
        stary["schemat"] = 8
        for nazwa in [n for n in stary["parametry"] if n.startswith("radiator")]:
            del stary["parametry"][nazwa]
        self.assertEqual(projekt.przenies(stary)["parametry"]["radiator"], "brak")

    def test_wolne_odcinki(self):
        self.assertEqual(radiator.wolne(0, 100, [(40, 60), (95, 99)]), [(0, 40), (60, 95)])


if __name__ == "__main__":
    unittest.main()
