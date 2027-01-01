"""Testy komory akumulatora i gotowych obudów z akumulatorem. Próby na bryłach wymagają FreeCAD; bez niego są pomijane."""

import copy
import os
import sys
import unittest

os.environ["SQ2KRR_JEZYK"] = "pl"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "GeneratorPudelek"))
from enclosure_studio.rdzen import aku_gotowe, akumulator as aku, biblioteka, konstrukcja, montaz, projekt as pr, uklad_auto, walidacja

try:
    import FreeCAD as App
    from enclosure_studio.bryly import akumulator as ba, zespol
    from enclosure_studio.dokument import eksport
except ImportError:
    App = None

BIBLIOTEKA = biblioteka.Biblioteka()
DROGA = (0, 0.5, 2, 5, 9, 14, 20, 30, 45, 60, 80, 100)      # milimetry wysunięcia akumulatora


def pudelko(klucz, sciana="y+", profil="standardowa", elementy=(), **parametry):
    p = pr.nowy()
    p["wkrety"] = copy.deepcopy(BIBLIOTEKA.wkrety)
    pr.zastosuj_profil(p, profil)
    p["parametry"].update(parametry)
    for typ, x, y in elementy:
        pr.dodaj_element(p, BIBLIOTEKA.podzespoly[typ], x, y)
    aku.zaloz(p, BIBLIOTEKA, klucz, sciana)
    return p


def bledy(plan):
    return [u.tresc for u in walidacja.sprawdz(plan).bledy]


class Plan(unittest.TestCase):
    def test_kazdy_akumulator_z_kazdej_strony(self):
        for klucz in aku.RODZAJE:
            for sciana in aku.STRONY:
                with self.subTest(klucz=klucz, sciana=sciana):
                    p = pudelko(klucz, sciana)
                    plan = konstrukcja.zbuduj(p)
                    self.assertEqual((aku.rodzaj(p), aku.strona(p)), (klucz, sciana))
                    self.assertEqual(bledy(plan), [])
                    self.assertEqual(len(plan.komora.sruby), 8)

    def test_tyl_akumulatora_jest_rowno_ze_scianka(self):
        """Także wtedy, gdy obudowa ma cokół albo słupy śrub, które wystają przed ściankę."""
        for profil in pr.PROFILE:
            with self.subTest(profil):
                plan = konstrukcja.zbuduj(pudelko("pap20b3", profil=profil))
                k = plan.komora
                _, y, _ = k.uklad.punkt((0, k.d["tyl_od_czola"], 0))
                self.assertAlmostEqual(y, plan.wnetrze.y1 + aku.lico(plan), places=6)
                self.assertAlmostEqual(k.uklad.przesuniecie[0], plan.wnetrze.srodek[0], places=6)

    def test_akumulator_zostaje_na_srodku_przy_niesymetrycznej_plytce(self):
        plan = konstrukcja.zbuduj(pudelko("dcb182", elementy=[("esp32_devkit_v1_30", 70, 20), ("lm2596_modul", 0, 20)]))
        self.assertAlmostEqual(plan.komora.uklad.przesuniecie[0], plan.wnetrze.srodek[0], places=6)

    def test_bez_akumulatora_nic_sie_nie_zmienia(self):
        p = pudelko("dcb182", elementy=[("lm2596_modul", 0, 0)])
        aku.zaloz(p, BIBLIOTEKA, aku.BRAK)
        self.assertIsNone(konstrukcja.zbuduj(p).komora)
        self.assertEqual(aku.rodzaj(p), aku.BRAK)

    def test_zmiana_profilu_nie_psuje_komory(self):
        p = pudelko("pap204a1")
        for profil in pr.PROFILE:
            pr.zastosuj_profil(p, profil, wzmocnienie=True)
            self.assertFalse([t for t in bledy(konstrukcja.zbuduj(p)) if "TPU" in t or "dno" in t], profil)

    def test_dwa_akumulatory_i_cienkie_dno_to_blad(self):
        p = pudelko("dcb182")
        pr.dodaj_element(p, BIBLIOTEKA.podzespoly["akumulator_parkside_x20v"])
        self.assertTrue(any("tylko jeden akumulator" in t for t in bledy(konstrukcja.zbuduj(p))))
        self.assertTrue(any("dno nad komorą" in t.lower() for t in bledy(konstrukcja.zbuduj(pudelko("dcb182") | {"parametry": {**pudelko("dcb182")["parametry"], "dno": 2.0}}))))

    def test_uklad_automatyczny_omija_okno_przewodow(self):
        p = pudelko("dcb182", elementy=[("esp32_devkit_v1_30", 0, 0), ("lm2596_modul", 0, 30), ("przekaznik_2", 0, 60)])
        for e in p["elementy"]:
            if e["typ"] == "esp32_devkit_v1_30":
                e["zlacza"]["usb"] = {"tryb": "brak"}
        wynik = uklad_auto.rozwiaz(uklad_auto.Zadanie(p, limit_czasu=15.0))
        self.assertEqual(wynik.propozycje[0].raport.bledy, [])
        self.assertIsNotNone(wynik.propozycje[0].plan.komora)

    def test_lista_wkretow_i_kroki_montazu(self):
        plan = konstrukcja.zbuduj(pudelko("dcb182"))
        nazwa = aku.nazwa_sruby(plan)
        self.assertEqual(montaz.lista_wkretow(plan)[nazwa][0], len(plan.sruby) + 6 + 8)
        tytuly = [k.tytul for k in montaz.kroki(plan)]
        self.assertLess(tytuly.index("Akumulator DeWalt"), tytuly.index("Wsuń akumulator"))

    def test_projekt_wraca_z_pliku_bez_zmian(self):
        p = pudelko("pap204a1", "x-")
        q = pr.z_json(pr.do_json(p))
        self.assertEqual((aku.rodzaj(q), aku.strona(q)), ("pap204a1", "x-"))
        self.assertEqual(konstrukcja.zbuduj(q).komora.sruby, konstrukcja.zbuduj(p).komora.sruby)


class Gotowe(unittest.TestCase):
    def test_gotowe_obudowy_sa_bez_bledow(self):
        for klucz, g in aku_gotowe.GOTOWE.items():
            with self.subTest(klucz):
                p = aku_gotowe.nowa(klucz, BIBLIOTEKA)
                plan = konstrukcja.zbuduj(p)
                raport = walidacja.sprawdz(plan)
                self.assertEqual(raport.bledy, [])
                # Zostają tylko: wymiary do zmierzenia i przypomnienie o bezpieczniku.
                self.assertEqual([u.tresc for u in raport.ostrzezenia if u.kod != "niepotwierdzony" and "odcięcie" not in u.tresc], [])
                self.assertEqual(aku.rodzaj(p), g.akumulator)
                self.assertGreaterEqual(len(plan.komora.sruby), 8)
                self.assertLess(max(plan.gabaryty), 250)


@unittest.skipUnless(App, "Wymaga FreeCAD")
class Bryly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zespoly = {k: zespol.zbuduj(pudelko(k, aku_styl="rowki")) for k in aku.RODZAJE}

    def w_szynie(self, klucz):
        """Części komory przeniesione do układu szyny."""
        z = self.zespoly[klucz]
        wstecz = ba.polozenie(z.plan.komora.uklad).inverse()
        czesci = {}
        for n in ba.CZESCI:
            s = z.czesci[n].copy()
            s.Placement = wstecz.multiply(s.Placement)
            czesci[n] = s
        return z.plan.komora, czesci

    def test_czesci_sa_jedna_poprawna_bryla_i_sie_nie_przenikaja(self):
        for klucz, z in self.zespoly.items():
            with self.subTest(klucz):
                self.assertEqual(z.raport.bledy, [])
                for n in ba.CZESCI:
                    self.assertTrue(z.czesci[n].isValid())
                    self.assertEqual(len(z.czesci[n].Solids), 1, n)

    def test_akumulator_wsuwa_sie_cala_droge(self):
        for klucz in aku.RODZAJE:
            k, czesci = self.w_szynie(klucz)
            wsuniety = ba.akumulator(k.d, k.d["wys_zeba"])
            sztywne = [czesci[n] for n in (ba.KOMORA, ba.KASETA, ba.KLAMRA)]      # wsuwki wchodzą w szczeliny styków, których uproszczony akumulator nie ma
            for dy in DROGA:
                s = wsuniety.copy()
                s.translate(App.Vector(0, dy, 0))
                for czesc in sztywne:
                    self.assertLess(s.common(czesc).Volume, 1e-4, (klucz, dy))

    def test_zab_trzyma_a_zamek_nie_przebija_plyty(self):
        for klucz in aku.RODZAJE:
            k, czesci = self.w_szynie(klucz)
            zab = ba.zab(k.d)
            self.assertLess(zab.common(czesci[ba.KOMORA]).Volume, 1e-4)
            zab.translate(App.Vector(0, k.d["luz_wzdluz"] / 2 + 0.5, 0))
            self.assertGreater(zab.common(czesci[ba.KOMORA]).Volume, 10)
            nad = ba.blok(-8, 8, k.d["y_zeba"] + 1, k.d["a_zab"] - 1, k.d["wys_zeba"] + 1.5, k.wierzch - 2)
            self.assertAlmostEqual(nad.common(czesci[ba.KOMORA]).Volume, nad.Volume, places=3)

    def test_kaseta_schodzi_w_komore_a_wsuwki_wchodza_w_kasete(self):
        for klucz in aku.RODZAJE:
            k, czesci = self.w_szynie(klucz)
            wsuwki = ba.wsuwki(ba.Uklad(k))
            for dz in (0, 1, 3, 6, 12, 20):
                for s in (czesci[ba.KASETA], czesci[ba.KLAMRA], *wsuwki):
                    s = s.copy()
                    s.translate(App.Vector(0, 0, dz))
                    self.assertLess(s.common(czesci[ba.KOMORA]).Volume, 1e-4, (klucz, dz))
            for dy in (0, -2, -6, -12, -20):
                for s in (czesci[ba.KLAMRA], *wsuwki):
                    s = s.copy()
                    s.translate(App.Vector(0, dy, 0))
                    self.assertLess(s.common(czesci[ba.KASETA]).Volume, 1e-4, (klucz, dy))

    def test_bieguny_sa_po_wlasciwych_stronach(self):
        """DeWalt ma plus po przeciwnej stronie niż Parkside; patrzymy tak samo na oba."""
        plus = {k: ba.Uklad(self.zespoly[k].plan.komora).styki()[0][1] for k in aku.RODZAJE}
        self.assertLess(plus["dcb182"], 0)
        self.assertGreater(plus["pap20b3"], 0)

    def test_uszczelki_wypelniaja_rowki(self):
        for klucz in aku.RODZAJE:
            k, _ = self.w_szynie(klucz)
            u = ba.Uklad(k)
            for petla in (u.petla_kasety(), u.petla_okna()):
                self.assertTrue(0.75 < ba._uszczelka(petla, 0).Volume / ba._rowek(petla, 0).Volume < 0.97)

    def test_sruby_wchodza_w_pelny_material(self):
        """Otwór śruby nie może wyjść ani na szynę, ani na akumulator: tędy weszłaby woda."""
        for klucz, z in self.zespoly.items():
            k = z.plan.komora
            for x, y in k.sruby:
                koniec = ba.Part.makeCylinder(1.0, 0.8, App.Vector(x, y, -z.plan.p["dno"] - 8.5))
                self.assertAlmostEqual(koniec.common(z.czesci[ba.KOMORA]).Volume, koniec.Volume, places=3, msg=klucz)

    def test_komora_drukuje_sie_na_stojaco(self):
        for klucz, z in self.zespoly.items():
            s = eksport.do_druku(ba.KOMORA, z.czesci[ba.KOMORA], z.plan)
            self.assertAlmostEqual(s.BoundBox.ZLength, z.plan.komora.dlugosc, places=2)


if __name__ == "__main__":
    unittest.main()
