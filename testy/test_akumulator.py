"""Testy komory akumulatora i gotowych obudów z akumulatorem. Próby na bryłach wymagają FreeCAD; bez niego są pomijane."""

import copy
import os
import sys
import unittest

os.environ["SQ2KRR_JEZYK"] = "pl"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "GeneratorPudelek"))
from enclosure_studio.rdzen import aku_gotowe, akumulator as aku, biblioteka, konstrukcja, montaz, pietra, projekt as pr, radio_gotowe, radio_plecy, uklad_auto, uklad_radia, uklad_rury, walidacja, wielkosc

try:
    import FreeCAD as App
    from enclosure_studio.bryly import akumulator as ba, elementy, zespol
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
            for x, y, _ in (k.uklad.punkt((*q, 0.0)) for q in k.sruby):
                koniec = ba.Part.makeCylinder(1.0, 0.8, App.Vector(x, y, -z.plan.p["dno"] - 8.5))
                self.assertAlmostEqual(koniec.common(z.czesci[ba.KOMORA]).Volume, koniec.Volume, places=3, msg=klucz)

    def test_komora_drukuje_sie_na_stojaco(self):
        for klucz, z in self.zespoly.items():
            s = eksport.do_druku(ba.KOMORA, z.czesci[ba.KOMORA], z.plan)
            self.assertAlmostEqual(s.BoundBox.ZLength, z.plan.komora.dlugosc, places=2)


PLASKIE = [k for k, g in radio_gotowe.GOTOWE.items() if g.grupa == "plaskie"]


def radiostacja(klucz, sciana):
    """Zwykła gotowa radiostacja, do której ktoś dołożył akumulator w panelu."""
    p = radio_gotowe.nowa("glosnik", BIBLIOTEKA)
    p["parametry"].update(radio_szer=229.0, radio_gl=0.0)
    aku.zaloz(p, BIBLIOTEKA, klucz, sciana)
    uklad_radia.uloz(p)
    return p


class PlanPlaskiej(unittest.TestCase):
    def test_kazdy_akumulator_z_obu_stron(self):
        for klucz in aku.RODZAJE:
            for sciana in ("x-", "x+"):
                with self.subTest(klucz=klucz, sciana=sciana):
                    p = radiostacja(klucz, sciana)
                    plan = konstrukcja.zbuduj(p)
                    self.assertEqual((aku.rodzaj(p), aku.strona(p)), (klucz, sciana))
                    self.assertEqual(bledy(plan), [])
                    self.assertGreaterEqual(len(plan.komora.sruby), 6)
                    self.assertGreaterEqual(len(plan.szafka.plecy.sruby), 4)

    def test_w_radiostacji_akumulator_wsuwa_sie_tylko_z_boku(self):
        p = radiostacja("dcb182", "y+")
        self.assertEqual(aku.strona(p), "x-")
        self.assertEqual(set(aku.strony(p)), {"x-", "x+"})

    def test_zmiana_ksztaltu_tam_i_z_powrotem(self):
        p = pudelko("pap20b3", elementy=(("arduino_nano_usb_c", 0, 0),))
        uklad_rury.ustaw_ksztalt(p, "radiowa")
        self.assertTrue(pietra.z_plecami(p))
        self.assertEqual(bledy(konstrukcja.zbuduj(p)), [])
        uklad_rury.ustaw_ksztalt(p, "prostokatna")
        self.assertEqual(pietra.pietro(p, aku.element(p)), 1)
        self.assertNotIn("pozycja", aku.element(p)["blokady"])

    def test_zapis_i_odczyt_nie_zmienia_planu(self):
        p = radio_gotowe.nowa("plaska", BIBLIOTEKA)
        q = pr.z_json(pr.do_json(p))
        a, b = konstrukcja.zbuduj(p), konstrukcja.zbuduj(q)
        self.assertEqual(a.komora.sruby, b.komora.sruby)
        self.assertEqual(wielkosc.zmierz(a), wielkosc.zmierz(b))

    def test_wielkosc_gotowej_zgadza_sie_z_opisem(self):
        for klucz in PLASKIE:
            g, w = radio_gotowe.GOTOWE[klucz].wielkosc, konstrukcja.zbuduj(radio_gotowe.nowa(klucz, BIBLIOTEKA)).szafka
            for obiecane, jest in zip(g, (w.w + 2 * w.scianka, w.h + 2 * w.scianka, w.yz + w.czola)):
                self.assertAlmostEqual(obiecane, jest, delta=0.6, msg=klucz)

    def test_zostaw_moje_elementy_nie_zdejmuje_akumulatora(self):
        p = radio_gotowe.nowa("plaska", BIBLIOTEKA)
        radio_gotowe.zastosuj(p, "przenosna", BIBLIOTEKA, wyposazenie=False)
        self.assertEqual(aku.rodzaj(p), "pap20b3")
        self.assertEqual(p["parametry"]["radio_podpora"], "klejone")

    def test_montaz_zaczyna_sie_od_komory_i_liczy_wszystkie_sruby(self):
        plan = konstrukcja.zbuduj(radio_gotowe.nowa("plaska", BIBLIOTEKA))
        tytuly = [k.tytul for k in montaz.kroki(plan)]
        self.assertEqual(tytuly[0], aku.element(plan.projekt)["nazwa"])
        self.assertTrue(any("skrzynkę tylną" in t for t in tytuly[:4]))
        self.assertIn("Wsuń akumulator", tytuly)


@unittest.skipUnless(App, "wymaga FreeCAD")
class BrylyPlaskiej(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zespoly = {k: zespol.zbuduj(radio_gotowe.nowa(k, BIBLIOTEKA)) for k in PLASKIE}
        cls.zespoly["prawa"] = zespol.zbuduj(radiostacja("pap20b3", "x+"))

    def test_bez_bledow_i_kazda_czesc_jest_jedna_bryla(self):
        for klucz, z in self.zespoly.items():
            self.assertEqual(z.raport.bledy, [], klucz)
            for n in (*ba.CZESCI, radio_plecy.SKRZYNKA, radio_plecy.USZCZELKA, "korpus", "pokrywa_tyl"):
                self.assertTrue(z.czesci[n].isValid(), (klucz, n))
                self.assertEqual(len(z.czesci[n].Solids), 1, (klucz, n))

    def test_tyl_jest_w_jednej_plaszczyznie_z_profilem(self):
        for klucz, z in self.zespoly.items():
            w, s = z.plan.szafka, z.plan.szafka.scianka
            k, t, a = (q.BoundBox for q in (z.czesci["komora_aku"], z.czesci["skrzynka_tylna"], elementy.model(z.plan.umieszczone[z.plan.komora.element])[0][0]))
            lewa = w.plecy.strona == "x-"
            self.assertAlmostEqual((k.XMin, k.XMax)[not lewa], (-s, w.w + s)[not lewa], places=2)
            self.assertAlmostEqual((t.XMin, t.XMax)[lewa], (-s, w.w + s)[lewa], places=2)
            self.assertAlmostEqual((a.XMin, a.XMax)[not lewa], (-s, w.w + s)[not lewa], places=2)      # akumulator równo z bokiem
            for q in (k, t):
                self.assertAlmostEqual(q.ZMax, w.h + s, places=2)
            self.assertAlmostEqual(k.YMax, z.czesci["pokrywa_tyl"].BoundBox.YMax, places=2)
            self.assertAlmostEqual(k.YMax - a.YMax, aku.ZAPAS_SPODU, places=2)
            self.assertLess(k.XMax if lewa else t.XMax, t.XMin if lewa else k.XMin)

    def test_akumulator_wyjezdza_w_bok_mimo_palaka_i_pokretel(self):
        for klucz, z in self.zespoly.items():
            k = z.plan.komora
            bryla = ba.akumulator(k.d, k.d["wys_zeba"])
            bryla.Placement = ba.polozenie(k.uklad)
            os = App.Vector(*k.uklad.wektor((0, 1, 0)))
            sztywne = {n: s for n, s in z.czesci.items() if zespol.material(n) != "TPU"}
            for dy in DROGA:
                s = bryla.copy()
                s.translate(os * dy)
                for n, czesc in sztywne.items():
                    if s.BoundBox.intersect(czesc.BoundBox):
                        self.assertLess(s.common(czesc).Volume, 1e-4, (klucz, n, dy))

    def test_sruby_trafiaja_w_material(self):
        for klucz, z in self.zespoly.items():
            w, k = z.plan.szafka, z.plan.komora
            lico = w.dl + radio_plecy.SCIANA_TYLU
            osie = [("komora_aku", *(k.uklad.punkt((x, y, 0))[i] for i in (0, 2))) for x, y in k.sruby] + [("skrzynka_tylna", x, q) for x, q in w.plecy.sruby]
            for n, x, q in osie:
                otwor = ba.Part.makeCylinder(1.1, 5.5, App.Vector(x, lico + 0.2, q), App.Vector(0, 1, 0))
                scianka = ba.Part.makeCylinder(2.9, 5.0, App.Vector(x, lico + 0.2, q), App.Vector(0, 1, 0)).cut(ba.Part.makeCylinder(2.0, 5.0, App.Vector(x, lico + 0.2, q), App.Vector(0, 1, 0)))
                self.assertLess(otwor.common(z.czesci[n]).Volume, 1e-3, (klucz, n))
                self.assertLess(otwor.common(z.czesci["korpus"]).Volume, 1e-3, (klucz, n))
                self.assertGreater(scianka.common(z.czesci[n]).Volume / scianka.Volume, 0.9, (klucz, n, x, q))

    def test_przewody_maja_droge_do_skrzynki_i_do_akumulatora(self):
        for klucz, z in self.zespoly.items():
            w = z.plan.szafka
            x0, z0, x1, z1 = w.plecy.okno
            droga = ba.Part.makeBox(x1 - x0 - 8, 12, z1 - z0 - 8, App.Vector(x0 + 4, w.dl - 1, z0 + 4))
            for n in ("korpus", "skrzynka_tylna", "uszczelka_skrzynki"):
                self.assertLess(droga.common(z.czesci[n]).Volume, 1e-3, (klucz, n))

    def test_uszczelka_skrzynki_siedzi_w_rowku(self):
        for klucz, z in self.zespoly.items():
            u = z.czesci["uszczelka_skrzynki"]
            self.assertLess(u.common(z.czesci["skrzynka_tylna"]).Volume, 1e-3, klucz)
            self.assertGreater(u.common(z.czesci["korpus"]).Volume, 1.0, klucz)      # dociska ją dopiero ściana profilu

    def test_czesci_mieszcza_sie_na_stole(self):
        for klucz in PLASKIE:
            z = self.zespoly[klucz]
            for n, s in z.czesci.items():
                b = eksport.do_druku(n, s, z.plan).BoundBox
                self.assertLess(max(b.XLength, b.YLength, b.ZLength), radio_gotowe.STOL, (klucz, n))
            self.assertAlmostEqual(eksport.do_druku("komora_aku", z.czesci["komora_aku"], z.plan).BoundBox.ZLength, z.plan.komora.dlugosc, delta=0.01)


if __name__ == "__main__":
    unittest.main()
