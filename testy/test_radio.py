"""Testy radiostacji, uchwytów i gałek, bez FreeCAD. Uruchomienie z katalogu repozytorium: python3 -m unittest discover testy"""

import copy
import math
import os
import sys
import unittest
from collections import Counter

os.environ["SQ2KRR_JEZYK"] = "pl"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "GeneratorPudelek"))
from enclosure_studio.rdzen import akumulator, biblioteka, galka, konstrukcja, kreator, moletka, montaz, pietra, projekt, radio_uchwyty, uklad_radia, uklad_rury, walidacja

BIBLIOTEKA = biblioteka.Biblioteka()
BEZ_WYMIAROW = {"plytka_wlasna", "esp_antena_zewnetrzna"}      # te elementy czekają na wymiary użytkownika
TYLKO_W_PUDELKU = set(akumulator.TYPY)      # komora akumulatora przykręca się pod dno zwykłego pudełka


def radiostacja(typy, profil="terenowa", **parametry):
    p = projekt.nowy("próba")
    p["wkrety"] = copy.deepcopy(BIBLIOTEKA.wkrety)
    projekt.zastosuj_profil(p, profil)
    p["parametry"].update(parametry)
    for typ in typy:
        projekt.dodaj_element(p, BIBLIOTEKA.podzespoly[typ])
    uklad_rury.ustaw_ksztalt(p, "radiowa")
    return p


def trx(**parametry):
    return radiostacja([typ for typ, ile in kreator.PRZYKLAD_TRX.items() for _ in range(ile)], **parametry)


def bledy(plan):
    return [u.tresc for u in walidacja.sprawdz(plan).bledy]


def opisy(plan, poziom):
    return [u.tresc for u in walidacja.sprawdz(plan).uwagi if u.poziom == poziom and u.kod != "niepotwierdzony"]


class Uklad(unittest.TestCase):
    def test_przyklad_trx_jest_od_razu_poprawny(self):
        for profil in projekt.PROFILE:
            with self.subTest(profil):
                self.assertEqual(bledy(konstrukcja.zbuduj(trx(profil=profil))), [])

    def test_kazdy_element_trafia_na_swoja_scianke(self):
        p = trx()
        gdzie = {e["typ"]: e["pietro"] for e in p["elementy"]}
        for typ, nr in (("tft_35_ili9488", "przod"), ("enkoder_optyczny_38", "przod"), ("so239_kolnierz", "tyl"), ("xt60e_panel", "tyl"), ("glosnik_okragly", "gora")):
            self.assertEqual(gdzie[typ], nr, typ)
        self.assertNotIn(gdzie["stm32_black_pill"], pietra.PANELE)

    def test_kazdy_podzespol_miesci_sie_w_radiostacji(self):
        for typ in sorted(set(BIBLIOTEKA.podzespoly) - BEZ_WYMIAROW - TYLKO_W_PUDELKU):
            with self.subTest(typ):
                self.assertEqual(bledy(konstrukcja.zbuduj(radiostacja(["stm32_black_pill", "potencjometr_16", typ, typ]))), [])

    def test_gniazdo_usb_plytki_z_ekranem_nie_szuka_scianki_za_panelem(self):
        p = radiostacja(["ttgo_t_display"])
        p["elementy"][0]["zlacza"]["usb_c"] = {"tryb": "auto"}
        plan = konstrukcja.zbuduj(p)
        self.assertFalse(next(z for z in plan.zlacza() if z.rodzaj == "usb_c").otwarte)
        wnetrze = plan.szafka.panele["przod"].plan.wnetrze
        self.assertAlmostEqual(-wnetrze.x0, wnetrze.x1)

    def test_glosnik_na_gorze_omija_elementy_przodu(self):
        plan = konstrukcja.zbuduj(radiostacja(["glosnik_okragly"] * 3 + ["potencjometr_16"]))
        self.assertEqual(bledy(plan), [])

    def test_zmiana_ksztaltu_tam_i_z_powrotem(self):
        p = trx()
        for ksztalt in ("prostokatna", "radiowa", "szufladowa", "radiowa"):
            uklad_rury.ustaw_ksztalt(p, ksztalt)
        self.assertEqual(bledy(konstrukcja.zbuduj(p)), [])

    def test_zapis_i_odczyt_daja_te_sama_radiostacje(self):
        p = trx(radio_boki="m8", radio_uchwyt="palak", radio_raczki="moletowane")
        q = projekt.z_json(projekt.do_json(p))
        self.assertEqual(konstrukcja.zbuduj(p).gabaryty, konstrukcja.zbuduj(q).gabaryty)

    def test_takie_same_informacje_pokazuja_sie_raz(self):
        tresci = opisy(konstrukcja.zbuduj(trx()), "informacja")
        self.assertEqual([t for t, ile in Counter(tresci).items() if ile > 1], [])

    def test_dostawiony_element_nie_zachodzi_na_sasiadow(self):
        p = trx()
        for typ in ("esp32_devkit_v1_30", "potencjometr_9", "gniazdo_dc_m11"):
            e = projekt.dodaj_element(p, BIBLIOTEKA.podzespoly[typ])
            uklad_radia.dostaw(p, e, uklad_radia.gdzie(BIBLIOTEKA.podzespoly[typ]))
            self.assertEqual(bledy(konstrukcja.zbuduj(p)), [], typ)


class Uchwyty(unittest.TestCase):
    def test_uchwyt_sam_wybiera_gwint_a_bez_otworow_znika(self):
        p = projekt.nowy("próba")["parametry"]
        radio_uchwyty.wybierz(p, "radio_uchwyt", "palak")
        self.assertEqual((p["radio_boki"], p["radio_boki_sposob"]), ("m8", "nakretka"))
        radio_uchwyty.wybierz(p, "radio_boki", "brak")
        self.assertEqual(p["radio_uchwyt"], "brak")

    def test_wybrany_wczesniej_gwint_zostaje(self):
        p = projekt.nowy("próba")["parametry"]
        p["radio_boki"] = "m6"
        radio_uchwyty.wybierz(p, "radio_uchwyt", "kablak")
        self.assertEqual(p["radio_boki"], "m6")

    def test_palak_mija_galki_i_zostawia_miejsce_na_dlon(self):
        plan = konstrukcja.zbuduj(trx(radio_boki="m8", radio_uchwyt="palak", radio_raczki="moletowane"))
        q = radio_uchwyty.palak(plan, plan.szafka)
        blisko = q.dl - q.r
        for k in plan.ksztalty:
            if k.dzialanie == "dodaj" and k.czesc.startswith(("galka", "raczka", "pokrywa_przod")):
                b = k.bryla()
                for y, z in ((b.dol[1], b.dol[2]), (b.dol[1], b.gora[2])):
                    self.assertGreaterEqual(blisko, math.dist((q.y, q.z), (y, z)), k.czesc)
        self.assertGreaterEqual(blisko - (plan.szafka.h + plan.szafka.scianka - q.z), radio_uchwyty.NA_DLON - 0.5)
        self.assertGreaterEqual(q.uniesienie, 4.0)

    def test_palak_ma_te_same_wymiary_w_obu_polozeniach(self):
        a, b = (radio_uchwyty.palak(x, x.szafka) for x in (konstrukcja.zbuduj(trx(radio_boki="m8", radio_uchwyt="palak", radio_palak_pozycja=n)) for n in radio_uchwyty.POZYCJE))
        self.assertEqual((a.dl, a.r, a.gr, a.x0, a.x1), (b.dl, b.r, b.gr, b.x0, b.x1))

    def test_ciezka_radiostacja_dostaje_ostrzezenie_a_mocny_palak_nie(self):
        slaby = opisy(konstrukcja.zbuduj(trx(radio_boki="m8", radio_uchwyt="palak", radio_masa=12.0, radio_palak_sr=20.0, radio_palak_pret="brak")), "ostrzezenie")
        self.assertTrue(any("za cienka" in t for t in slaby) and any("stalowy pręt" in t for t in slaby))
        mocny = opisy(konstrukcja.zbuduj(trx(radio_boki="m8", radio_uchwyt="palak")), "ostrzezenie")
        self.assertFalse(any("rękojeś" in t.lower() for t in mocny))

    def test_kreator_poleca_probnik_palaka(self):
        o = kreator.Odpowiedzi(ksztalt="radiowa", uchwyt="palak", elementy=dict(kreator.PRZYKLAD_TRX))
        self.assertIn("palak", [rodzaj for rodzaj, _ in kreator.probniki(kreator.zbuduj(o, BIBLIOTEKA))])
        o.uchwyt = "brak"
        self.assertNotIn("palak", [rodzaj for rodzaj, _ in kreator.probniki(kreator.zbuduj(o, BIBLIOTEKA))])

    def test_wiekszy_luz_powieksza_gniazda_zebow(self):
        def gniazdo(luz):
            plan = konstrukcja.zbuduj(trx(radio_boki="m8", radio_uchwyt="palak", radio_luz_zebow=luz))
            b = next(k for k in plan.ksztalty if k.czesc == radio_uchwyty.PALAK and k.opis == radio_uchwyty.ZAB).bryla()
            return sum(b.gora[i] - b.dol[i] for i in range(3))
        self.assertGreater(gniazdo(0.6), gniazdo(0.2) + 0.5)

    def test_dwa_pokretla_kablaka_nie_zachodza_na_siebie(self):
        plan = konstrukcja.zbuduj(trx(radio_boki="m8", radio_uchwyt="kablak", radio_boki_ile=2, radio_boki_rozstaw=40.0))
        a, b = (next(k for k in plan.ksztalty if k.czesc == f"pokretlo_{nr}" and k.dzialanie == "dodaj").bryla() for nr in (1, 2))
        self.assertLess(a.gora[1], b.dol[1])

    def test_lista_zakupow_wymienia_sruby_uchwytow(self):
        zakupy = " ".join(opis for _, opis in montaz.lista_innych(konstrukcja.zbuduj(trx(radio_boki="m8", radio_uchwyt="palak", radio_raczki="gladkie"))))
        for czego in ("M5", "M8", "pręt gwintowany M6"):
            self.assertIn(czego, zakupy)


class Moletka(unittest.TestCase):
    def test_siatka_walka_jest_zamknieta(self):
        dookola, wzdluz = 14, 9
        krawedzie = Counter()
        for t in moletka.trojkaty(dookola, wzdluz):
            for a, b in zip(t, (*t[1:], t[0])):
                krawedzie[a, b] += 1
        self.assertEqual(max(krawedzie.values()), 1)
        otwarte = {a for a, b in krawedzie if (b, a) not in krawedzie}
        self.assertEqual({i for i, _ in otwarte}, {0, 2 * wzdluz})      # brakuje tylko obu denek

    def test_plaski_spod_lezy_na_stole(self):
        punkty = [q for rzad in moletka.wezly(14.0, 15, 10, 1.0, 9.9, 0.0, 60.0) for q in rzad]
        self.assertAlmostEqual(min(q[0] for q in punkty), -9.9)
        self.assertAlmostEqual(max(math.hypot(q[0], q[1]) for q in punkty), 14.0)


class Galki(unittest.TestCase):
    OS = galka.Os(6.0, 4.5, 15.0)

    def test_gotowe_wzory_nie_zglaszaja_bledow(self):
        for nazwa in galka.GOTOWE:
            sr, wys, ust = galka.gotowa(nazwa)
            q, uwagi = galka.policz(ust, sr, wys, 0.0, self.OS)
            with self.subTest(nazwa):
                self.assertIsNotNone(q)
                self.assertEqual([t for poziom, t in uwagi if poziom == "blad"], [])

    def test_galka_zakrywa_cala_os(self):
        sr, _, ust = galka.gotowa("radiowa")
        q, uwagi = galka.policz(ust, sr, 8.0, 0.0, self.OS)
        self.assertGreater(q.gora, self.OS.koniec)
        self.assertTrue(any("zakryć całą oś" in t for _, t in uwagi))

    def test_za_mala_galka_rezygnuje_z_grubej_opony(self):
        _, wys, ust = galka.gotowa("strojenie")
        q, uwagi = galka.policz({**ust, "opona_gr": 5.0}, 18.0, wys, 0.0, self.OS)
        self.assertFalse(q.opona)
        self.assertTrue(any("oponę" in t for _, t in uwagi))

    def test_enkoder_strojenia_dostaje_duza_galke_a_potencjometr_mala(self):
        p = trx()
        srednice = {e["typ"]: e["wymiary"]["galka_sr"]["wartosc"] for e in p["elementy"] if "galka_sr" in e["wymiary"]}
        self.assertGreaterEqual(srednice["enkoder_optyczny_38"], 40.0)
        self.assertLessEqual(srednice["potencjometr_16"], 25.0)


if __name__ == "__main__":
    unittest.main()
