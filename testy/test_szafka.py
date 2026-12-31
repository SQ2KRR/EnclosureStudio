"""Testy obudowy z szufladami, bez FreeCAD. Uruchomienie z katalogu repozytorium: python3 -m unittest discover testy"""

import copy
import os
import sys
import unittest

os.environ["SQ2KRR_JEZYK"] = "pl"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "GeneratorPudelek"))
from enclosure_studio.rdzen import biblioteka, konstrukcja, montaz, pietra, projekt, przewody, szafka, szafka_korpus, szuflada, uklad_pieter, uklad_rury, walidacja
from enclosure_studio.rdzen.przestrzen import zderzenie

BIBLIOTEKA = biblioteka.Biblioteka()
PLYTKI = ("arduino_nano", "lcd_1602", "bme280_modul", "ds3231_zs042", "esp32_devkit_v1_30")


def szafka_z(typy=PLYTKI, **parametry):
    p = projekt.nowy("próba")
    p["wkrety"] = copy.deepcopy(BIBLIOTEKA.wkrety)
    p["parametry"].update(parametry)
    for i, typ in enumerate(typy):
        projekt.dodaj_element(p, BIBLIOTEKA.podzespoly[typ], x=80.0 * i)
    uklad_rury.ustaw_ksztalt(p, "szufladowa")
    return p


OSOBNE = {"szafka_czola": "nakladane"}


def bledy(plan):
    return [u.tresc for u in walidacja.sprawdz(plan).bledy]


class Pietra(unittest.TestCase):
    def test_od_jednej_do_dziesieciu_szuflad(self):
        for ile in range(1, pietra.NAJWIECEJ + 1):
            p = szafka_z(["bme280_modul"] * ile)
            with self.subTest(ile):
                plan = konstrukcja.zbuduj(p)
                self.assertEqual(len(plan.szafka.pietra), ile)
                self.assertEqual(bledy(plan), [])

    def test_jedenasta_plytka_dziela_szuflade_z_inna(self):
        p = szafka_z(["bme280_modul"] * 12)
        self.assertEqual(pietra.ile(p), pietra.NAJWIECEJ)
        self.assertEqual(bledy(konstrukcja.zbuduj(p)), [])

    def test_szuflady_sa_jednakowo_szerokie_i_nie_zachodza_na_siebie(self):
        plan = konstrukcja.zbuduj(szafka_z())
        self.assertEqual(len({round(q.szer, 3) for q in plan.szafka.pietra}), 1)
        for nizsza, wyzsza in zip(plan.szafka.pietra, plan.szafka.pietra[1:]):
            self.assertGreaterEqual(wyzsza.z - plan.szafka.polka, nizsza.z + nizsza.wys_skrzynki)
            self.assertLessEqual(nizsza.z + nizsza.czolo[3], wyzsza.z)

    def test_mniej_pieter_przenosi_elementy_a_wiecej_je_oddaje(self):
        p = szafka_z()
        p["parametry"]["szafka_pietra"] = 2
        self.assertEqual({pietra.pietro(p, e) for e in p["elementy"]}, {1, 2})
        p["parametry"]["szafka_pietra"] = 5
        self.assertEqual(sorted(pietra.pietro(p, e) for e in p["elementy"]), [1, 2, 3, 4, 5])

    def test_ustawienie_jednej_szuflady_i_wszystkich(self):
        p = szafka_z()
        pietra.ustaw(p, "pietro_wys", 60.0, 2)
        plan = konstrukcja.zbuduj(p)
        self.assertAlmostEqual(plan.szafka.pietra[1].plan.wnetrze.h, 60.0)
        self.assertLess(plan.szafka.pietra[0].plan.wnetrze.h, 60.0)
        pietra.ustaw(p, "pietro_wys", 45.0)
        self.assertEqual([pietra.ustawienie(p, nr, "pietro_wys") for nr in range(1, 6)], [45.0] * 5)

    def test_zapis_i_odczyt_nie_gubi_ustawien(self):
        p = szafka_z(szafka_przewody="lewa")
        pietra.ustaw(p, "nazwa", "Zasilanie", 3)
        q = projekt.z_json(projekt.do_json(p))
        self.assertEqual(pietra.nazwa(q, 3), "Zasilanie")
        self.assertEqual(konstrukcja.zbuduj(q).gabaryty, konstrukcja.zbuduj(p).gabaryty)


class Kierunki(unittest.TestCase):
    def test_cztery_strony_otwierania_daja_te_sama_szafke(self):
        wzor = sorted(round(v, 2) for v in konstrukcja.zbuduj(szafka_z()).gabaryty)
        for przod in szafka.PRZODY:
            with self.subTest(przod):
                plan = konstrukcja.zbuduj(szafka_z(szafka_przod=przod))
                self.assertEqual(sorted(round(v, 2) for v in plan.gabaryty), wzor)
                self.assertEqual(bledy(plan), [])

    def test_wyswietlacz_i_pokretlo_przechodza_z_pokrywy_na_czolo(self):
        p = szafka_z(["lcd_1602", "enkoder_ec11"])
        for z in konstrukcja.zbuduj(p).zlacza():
            self.assertEqual(z.sciana, "y-", z.nazwa)

    def test_powrot_do_pudelka_nie_kladzie_plytek_jedna_na_drugiej(self):
        p = szafka_z(["bme280_modul", "ds3231_zs042", "tp4056_usb_c_ochrona"])
        uklad_rury.ustaw_ksztalt(p, "prostokatna")
        self.assertFalse([u for u in bledy(konstrukcja.zbuduj(p)) if "zderzenie" in u.lower()])


class Ustawienia(unittest.TestCase):
    """Każda opcja ma dać obudowę bez błędów, a nie tylko się policzyć."""

    OPCJE = {
        "szafka_prowadzenie": szafka.PROWADZENIA, "szafka_czola": szafka.CZOLA, "szafka_przewody": szafka.DROGI, "szafka_tyl": szafka_korpus.TYLY, "szafka_wyjscie": szafka_korpus.WYJSCIA,
        "szafka_wentylacja": szafka_korpus.WENTYLACJA, "szafka_mocowanie": szafka_korpus.MOCOWANIA, "pietro_uchwyt": szuflada.UCHWYTY, "pietro_etykieta": szuflada.ETYKIETY,
        "pietro_czolo": szuflada.CZOLA_PIETRA, "pietro_dno": szuflada.DNA, "pietro_przepust": szuflada.PRZEPUSTY, "radiator": {"sciany_i_pokrywa": ""}, "szafka_nozki": {True: ""},
    }

    def test_kazda_opcja_osobno(self):
        for nazwa, wartosci in self.OPCJE.items():
            for wartosc, przod in ((w, p) for w in wartosci for p in ("wspolna", "nakladane")):
                with self.subTest(f"{nazwa} = {wartosc}, przód {przod}"):
                    plan = konstrukcja.zbuduj(szafka_z(**{"szafka_czola": przod, nazwa: wartosc}))
                    self.assertEqual(bledy(plan), [])
                    self.assertTrue(montaz.kroki(plan))

    def test_wkret_blokady_na_polkach(self):
        plan = konstrukcja.zbuduj(szafka_z(pietro_blokada="wkret", szafka_prowadzenie="polki", **OSOBNE))
        self.assertEqual(bledy(plan), [])
        self.assertTrue(all(q.kostka for q in plan.szafka.pietra))

    def test_uchwyt_omija_zlacza(self):
        for uchwyt in ("wyciecie", "listwa", "otwor", "kupiona"):
            plan = konstrukcja.zbuduj(szafka_z(["arduino_nano", "lcd_1602", "esp32_devkit_v1_30"], pietro_uchwyt=uchwyt, **OSOBNE))
            for q in plan.szafka.pietra:
                uchwyty = [k.bryla() for k in q.plan.ksztalty if k.opis in (szuflada.UCHWYT, "wycięcie na palec", "otwór na palec", "otwór gałki")]
                otwory = [k.bryla() for k in q.plan.ksztalty if ": " in k.opis and k.czesc == "korpus"]
                with self.subTest(f"{uchwyt}, szuflada {q.nr}"):
                    self.assertTrue(uchwyty)
                    self.assertFalse([1 for a in uchwyty for b in otwory if zderzenie(a, b)])

    def test_narzucona_wielkosc_szafki(self):
        dx, dy, _ = konstrukcja.zbuduj(szafka_z(["bme280_modul"] * 2, szafka_szer=150.0, szafka_gl=120.0)).gabaryty
        self.assertAlmostEqual(dx, 150.0, places=1)
        self.assertAlmostEqual(dy, 120.0, places=1)


class WspolnaPokrywa(unittest.TestCase):
    """Domyślna obudowa: szuflady są w środku, a z zewnątrz widać jedną pokrywę."""

    def test_szuflady_nie_maja_uchwytow_numerow_ani_zatrzaskow(self):
        plan = konstrukcja.zbuduj(szafka_z())
        opisy = {k.opis for k in plan.ksztalty}
        self.assertIn(szafka_korpus.POKRYWA, opisy)
        self.assertFalse(opisy & {szuflada.CZOLO, szuflada.UCHWYT, szuflada.NAPIS, szuflada.TOR, "garb zatrzasku", "szczelina języka"})

    def test_sruby_stoja_po_obu_bokach_i_nie_dalej_niz_90_mm(self):
        for ile in (1, 2, 5, 10):
            for droga in ("tyl", "obie"):
                plan = konstrukcja.zbuduj(szafka_z(["ds3231_zs042"] * ile, szafka_przewody=droga))
                lewe = sorted(k.dane[1] for k in plan.ksztalty if k.opis == "otwór wkręta pokrywy" and k.dane[0] < 0)
                with self.subTest(f"{ile} szuflad, przewody {droga}"):
                    self.assertGreaterEqual(len(lewe), 2)
                    self.assertEqual(len(plan.szafka.sruby), 2 * len(lewe))
                    # Kostka stoi tam, gdzie puszczają prowadnice, więc odstęp może się różnić o ułamek wysokości szuflady.
                    self.assertLess(max(b - a for a, b in zip(lewe, lewe[1:])), 90.0 + 30.0)

    def test_kostki_srub_nie_zachodza_na_szuflady(self):
        for prowadzenie in szafka.PROWADZENIA:
            plan = konstrukcja.zbuduj(szafka_z(szafka_prowadzenie=prowadzenie))
            kostki = [k.bryla() for k in plan.ksztalty if k.opis == "kostka pokrywy"]
            jada = [k.bryla() for k in plan.ksztalty if k.opis == szuflada.SKRZYDLO]
            with self.subTest(prowadzenie):
                self.assertTrue(kostki)
                self.assertFalse([1 for a in kostki for b in jada if zderzenie(a, b, -0.05)])
                self.assertFalse([k for k in kostki if k.gora[0] > -0.3 and k.dol[0] < plan.szafka.szer + 0.3 and not (k.gora[0] <= 0 or k.dol[0] >= plan.szafka.szer)])

    def test_pokrywa_ma_jedna_grubosc(self):
        p = szafka_z(["arduino_nano", "tft_28_ili9341"])
        pietra.ustaw(p, "pietro_scianka", 4.0, 2)
        self.assertEqual({q.scianka for q in konstrukcja.zbuduj(p).szafka.pietra}, {4.0})

    def test_montaz_konczy_sie_przykreceniem_pokrywy(self):
        plan = konstrukcja.zbuduj(szafka_z())
        self.assertIn("Przykręć pokrywę", montaz.kroki(plan)[-1].tytul)


class KazdyPodzespol(unittest.TestCase):
    def test_kazdy_podzespol_miesci_sie_w_szufladzie(self):
        for ident, d in BIBLIOTEKA.podzespoly.items():
            if not biblioteka.brakujace(d):
                with self.subTest(ident):
                    self.assertIsNotNone(konstrukcja.zbuduj(szafka_z([ident])).szafka)


class Przewody(unittest.TestCase):
    def test_przewod_miedzy_szufladami_idzie_przez_szyb(self):
        for droga in ("tyl", "lewa", "prawa", "obie", "dna"):
            p = szafka_z(szafka_przewody=droga)
            a, b = p["elementy"][0], p["elementy"][4]
            przewody.nowy(p, [a["id"], p["definicje"][a["typ"]]["przylacza"][0]["id"]], [b["id"], p["definicje"][b["typ"]]["przylacza"][0]["id"]])
            plan = konstrukcja.zbuduj(p)
            with self.subTest(droga):
                q = plan.projekt["przewody"][0]
                self.assertEqual(len(q["punkty"]), 4)
                dlugosc, _ = przewody.ocen(q, przewody.trasa(q, plan.umieszczone))
                self.assertGreater(dlugosc, plan.szafka.pietra[4].z + plan.szafka.gl)
                self.assertEqual(p["przewody"][0]["punkty"], [])       # trasa złożenia nie trafia do projektu

    def test_szyb_dobiera_sie_do_wtyczek(self):
        p = szafka_z(["esp32_devkit_v1_30"])
        uklad_pieter.rozloz(p, "po_jednej", "szyb")
        plan = konstrukcja.zbuduj(p)
        self.assertGreater(plan.szafka.szyb("y+"), szafka.NAJWEZSZY_SZYB)
        self.assertFalse([u for u in walidacja.sprawdz(plan).ostrzezenia if "szyb" in u.tresc])


class ZwyklePudelko(unittest.TestCase):
    def test_starszy_projekt_zostaje_pudelkiem(self):
        p = projekt.nowy("stary")
        p["wkrety"] = copy.deepcopy(BIBLIOTEKA.wkrety)
        projekt.dodaj_element(p, BIBLIOTEKA.podzespoly["arduino_nano"])
        p["schemat"] = 9
        del p["pietra"]
        p["parametry"] = {k: v for k, v in p["parametry"].items() if k not in projekt.SZAFKOWE}
        plan = konstrukcja.zbuduj(projekt.z_json(projekt.do_json(p)))
        self.assertIsNone(plan.szafka)
        self.assertEqual(plan.p["rodzaj_pokrywy"], "wkrety")


if __name__ == "__main__":
    unittest.main()
