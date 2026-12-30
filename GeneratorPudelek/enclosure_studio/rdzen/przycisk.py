"""Drukowany przycisk nad mikroprzyciskiem płytki, w kształcie grzybka.

Spód główki jest stożkiem 45°, a pokrywa ma takie samo pogłębienie. Ten jeden
kształt załatwia trzy sprawy: część stoi na trzpieniu i drukuje się bez
podpór, główka nie wpadnie do środka, a stożek zatrzymuje ruch, zanim
mikroprzycisk zostanie zgnieciony. Od środka trzyma pierścień zatrzaskowy.

Rysujemy położenie spoczynkowe: przycisk wysunięty do oporu na pierścieniu.
Zero osi leży na czubku mikroprzycisku.
"""

from dataclasses import dataclass

from . import klapka, pismo, styk
from .ksztalty import DODAJ, OTWOR, kopula, pudlo, walec
from enclosure_studio.jezyk import T, znak

LUZ_SPOCZYNKOWY = 0.3        # tyle brakuje do mikroprzycisku, żeby niczego nie wciskał sam z siebie
WCISNIECIE = 0.6             # typowy skok mikroprzycisku 0,25 mm i zapas na niedokładność druku
SKOK = LUZ_SPOCZYNKOWY + WCISNIECIE
ROZMIARY = {"cienki": (T("Cienki"), 4.6), "gruby": (T("Gruby"), 8.0)}
NAJMNIEJSZA_GLOWKA, NAJWIEKSZA_GLOWKA = 4.6, 10.0
GLOWKA_GRUBEGO_TRZPIENIA = 6.4
POLOZENIA = {"wystajaca": T("Wystająca"), "zlicowana": T("Zlicowana"), "zaglebiona": T("Zagłębiona")}
ZAGLEBIENIE_GLOWKI = 1.0
OBRZEZE = 0.6                # walec między stożkiem a kopułką
PIERSCIEN_GR, PONIZEJ_PIERSCIENIA = 1.2, 0.8
LUZ_WNEKI = 0.3
PROWADNICA = 10.0
SCIANKA_PROWADNICY = 1.4
ODSTEP_OD_SCIANKI = 0.25
ZAKRES_REGULACJI = 1.5
DOMYSLNE = {"glowka_sr": 4.6, "polozenie": "wystajaca", "regulacja": False}


@dataclass(frozen=True)
class Wymiary:
    """Promienie i wysokości przycisku; wszystko, czego potrzebują kształty, kontrola i testy."""

    r_trzpienia: float
    r_rowka: float
    r_otworu: float
    r_glowki: float
    stopa: float            # dolny koniec trzpienia
    pierscien: float        # górna płaszczyzna pierścienia, czyli dolny koniec prowadnicy
    gniazdo: float          # górna krawędź pogłębienia, na którym siada główka
    szczyt: float
    brak: float             # o ile trzeba podnieść pokrywę
    wkret: dict             # wkręt regulacyjny albo None

    @property
    def stozek(self):
        return self.r_glowki - self.r_trzpienia

    @property
    def r_pierscienia(self):
        return self.r_otworu + (0.6 if self.r_trzpienia < 2.0 else 0.9)

    @property
    def prowadzenie(self):
        return self.gniazdo - self.stozek - self.pierscien

    @property
    def kopulka(self):
        return 0.5 * self.r_glowki


def ustawienia(z):
    q = {**DOMYSLNE, **z.ustawienia.get("przycisk", {})}
    q["glowka_sr"] = min(max(float(q["glowka_sr"]), NAJMNIEJSZA_GLOWKA), NAJWIEKSZA_GLOWKA)
    return q


def wymiary(p, z, wew, zew, wkrety=None):
    q = ustawienia(z)
    gruby = q["glowka_sr"] >= GLOWKA_GRUBEGO_TRZPIENIA - 1e-6
    r_trzpienia, r_rowka, r_glowki = (2.5, 1.9, q["glowka_sr"] / 2) if gruby else (1.6, 1.15, q["glowka_sr"] / 2)
    wkret = (wkrety or {}).get("wkret_2x10") if q["regulacja"] and gruby else None
    stopa = LUZ_SPOCZYNKOWY + (wkret["wysokosc_lba"] + ZAKRES_REGULACJI if wkret else 0.0)
    ponad_gniazdem = SKOK + OBRZEZE + 0.5 * r_glowki
    gniazdo = zew - {"wystajaca": 0.0, "zlicowana": ponad_gniazdem, "zaglebiona": ponad_gniazdem + ZAGLEBIENIE_GLOWKI}[q["polozenie"]]
    najnizej = stopa + PONIZEJ_PIERSCIENIA + PIERSCIEN_GR
    # Najniżej, jak pozwala mikroprzycisk; pod płaską pokrywą nic nie może wystawać, bo leży na stole spodem.
    dol_pokrywy = min(wew, gniazdo - (r_glowki - r_trzpienia) - 0.8)
    prowadnica = dol_pokrywy if styk.z_wpustem(p) else max(min(dol_pokrywy, wew - PROWADNICA), min(najnizej, dol_pokrywy))
    brak = max(najnizej - prowadnica, 0.0)
    if wkret:
        # Wkręt wykręcony do końca nie może wyjść przez kopułkę.
        brak = max(brak, LUZ_SPOCZYNKOWY + wkret["wysokosc_lba"] + wkret["dlugosc"] + ZAKRES_REGULACJI + 1.2 - (gniazdo + ponad_gniazdem))
    return Wymiary(r_trzpienia, r_rowka, r_trzpienia + p["luz_prowadnicy"] + p["kompensacja_otworow"] / 2, r_glowki, stopa, prowadnica, gniazdo, gniazdo + ponad_gniazdem,
                   round(brak + 0.049, 1) if brak > 1e-6 else 0.0, wkret)


def nazwy_czesci(z):
    return f"popychacz_{z.ident}_{z.element}", f"pierscien_{z.ident}_{z.element}"


def ksztalty(p, z, wew, zew, u, miejsce, wkrety=None):
    """Otwór z prowadnicą w pokrywie, przycisk i pierścień oraz uwagi; `miejsce` to odległość osi od najbliższej ścianki."""
    w = wymiary(p, z, wew, zew, wkrety)
    if w.brak:
        return [], [("blad", T("{0}: brakuje {1:.1f} mm wysokości na drukowany przycisk; zwiększ luz pod pokrywą").format(z.nazwa, w.brak) + (T(" albo wyłącz regulację") if w.wkret else ""))]
    potrzeba = max(w.r_pierscienia, w.r_otworu + 0.8, w.r_glowki + LUZ_WNEKI + 0.8 if w.gniazdo - w.stozek - 0.8 < wew else 0.0) + ODSTEP_OD_SCIANKI
    if potrzeba > miejsce:
        rada = T("wybierz cieńszy") if ustawienia(z)["polozenie"] == "wystajaca" else T("wybierz główkę wystającą")
        return [], [("blad", T("{0}: do ścianki jest {1:.1f} mm, a przycisk potrzebuje {2:.1f} mm; {3} albo odsuń płytkę od ścianki").format(z.nazwa, miejsce, potrzeba, rada))]
    czesci = _w_pokrywie(z, w, wew, zew, u, miejsce - ODSTEP_OD_SCIANKI) + _trzpien(z, w, u) + _pierscien(z, w, u)
    return czesci, list(_uwagi(p, z, w))


def _w_pokrywie(z, w, wew, zew, u, najszerzej):
    dol_kubka, e = w.gniazdo - w.stozek - 0.8, z.element
    wynik = [walec("pokrywa", OTWOR, 0, 0, w.r_otworu, w.pierscien - 0.1, zew + 0.5, u, z.nazwa, e),
             walec("pokrywa", OTWOR, 0, 0, w.r_trzpienia, w.gniazdo - w.stozek, w.gniazdo + 0.001, u, T("stożek: {0}").format(z.nazwa), e, w.stozek)]
    if w.gniazdo < zew - 0.05:
        wynik.append(walec("pokrywa", OTWOR, 0, 0, w.r_glowki + LUZ_WNEKI, w.gniazdo, zew + 0.5, u, T("wnęka: {0}").format(z.nazwa), e))
    if dol_kubka < wew - 0.05:
        wynik.append(walec("pokrywa", DODAJ, 0, 0, min(w.r_glowki + LUZ_WNEKI + SCIANKA_PROWADNICY, najszerzej), wew + 0.3, dol_kubka, u, T("prowadnica przycisku"), e))
    if w.pierscien < min(wew, dol_kubka) - 0.05:
        wynik.append(walec("pokrywa", DODAJ, 0, 0, min(w.r_otworu + SCIANKA_PROWADNICY, najszerzej), min(wew, dol_kubka) + 0.3, w.pierscien, u, T("prowadnica przycisku"), e))
    return wynik


def _trzpien(z, w, u):
    czesc, e = nazwy_czesci(z)[0], z.element
    rowek_dol, rowek_gora, stozek = w.pierscien - PIERSCIEN_GR, w.pierscien + 0.2, w.gniazdo + SKOK
    wynik = [walec(czesc, DODAJ, 0, 0, w.r_trzpienia, w.stopa, rowek_dol, u, "przycisk", e),
             walec(czesc, DODAJ, 0, 0, w.r_rowka, rowek_dol - 0.1, rowek_gora + 0.1, u, "przycisk", e),
             walec(czesc, DODAJ, 0, 0, w.r_trzpienia, rowek_gora, stozek - w.stozek + 0.05, u, "przycisk", e),
             walec(czesc, DODAJ, 0, 0, w.r_trzpienia, stozek - w.stozek, stozek, u, "przycisk", e, w.stozek),
             walec(czesc, DODAJ, 0, 0, w.r_glowki, stozek, stozek + OBRZEZE, u, "przycisk", e),
             kopula(czesc, 0, 0, w.r_glowki, stozek + OBRZEZE, w.szczyt, u, "przycisk", e)]
    if w.wkret:
        koniec = LUZ_SPOCZYNKOWY + w.wkret["wysokosc_lba"] + w.wkret["dlugosc"] + ZAKRES_REGULACJI
        wynik.append(walec(czesc, OTWOR, 0, 0, w.wkret["otwor"] / 2, w.stopa - 0.1, koniec, u, T("otwór regulacji"), e))
    return wynik


def _pierscien(z, w, u):
    """Pierścień rozcięty: wciska się go z boku w rowek trzpienia, dlatego przerwa jest węższa od rowka."""
    czesc, e, dol = nazwy_czesci(z)[1], z.element, w.pierscien - PIERSCIEN_GR
    r = w.r_rowka + 0.1
    return [walec(czesc, DODAJ, 0, 0, w.r_pierscienia, dol, w.pierscien, u, T("pierścień przycisku"), e),
            walec(czesc, OTWOR, 0, 0, r, dol - 0.1, w.pierscien + 0.1, u, T("otwór pierścienia"), e),
            pudlo(czesc, OTWOR, 0, -0.82 * r, w.r_pierscienia + 1, 0.82 * r, dol - 0.1, w.pierscien + 0.1, u, T("przerwa pierścienia"), e)]


def _uwagi(p, z, w):
    if w.prowadzenie < max(2.0, 0.25 * (w.gniazdo - w.stopa)):
        yield "ostrzezenie", T("{0}: prowadnica przycisku ma tylko {1:.1f} mm i może się klinować; pogrub pokrywę albo zwiększ luz pod nią").format(z.nazwa, w.prowadzenie)
    if ustawienia(z)["regulacja"]:
        yield ("informacja", T("{0}: po regulacji sprawdź, czy metalowy łeb wkręta nie dotyka elementów obok mikroprzycisku").format(z.nazwa)) if w.wkret else \
              ("ostrzezenie", T("{0}: wkręt regulacyjny mieści się dopiero w przycisku z główką od {1:g} mm; przycisk powstał bez regulacji").format(z.nazwa, GLOWKA_GRUBEGO_TRZPIENIA).replace(".", znak()))
    if p["uszczelnienie"]:
        yield "ostrzezenie", T("{0}: drukowany przycisk nie jest szczelny, choć obudowa ma uszczelkę; w zakładce Uszczelka włącz uszczelki w pokrywie, a dostaniesz klapkę TPU").format(z.nazwa)


# ------------------------------------------------------------------ kontrola na planie

def kontrola(plan):
    """Główki względem krawędzi, okna, śrub i siebie nawzajem."""
    p, w0 = plan.p, plan.wnetrze
    przyciski = [(z, wymiary(p, z, *_licowania(plan, z), plan.projekt["wkrety"])) for z in plan.zlacza() if z.rodzaj == "dostep" and z.tryb == "przycisk" and z.sciana == "pokrywa" and not klapka.wystepuje(p, z)]
    zajete = pismo.przeszkody(plan, {(z.element, z.nazwa) for z, _ in przyciski}) if przyciski else []
    brzeg = plan.pas - plan.krawedz_pokrywy - 0.6
    for i, (z, w) in enumerate(przyciski):
        x, y, _ = z.punkt
        r = w.r_glowki + (LUZ_WNEKI if ustawienia(z)["polozenie"] != "wystajaca" else 0.0)
        do_krawedzi = min(x - w0.x0, w0.x1 - x, y - w0.y0, w0.y1 - y)
        if do_krawedzi + brzeg < r:
            yield "blad", z.element, T("{0}: główka wychodzi na krawędź pokrywy; zmieści się najwyżej Ø{1:.1f} mm").format(z.nazwa, max(2 * (do_krawedzi + brzeg - r + w.r_glowki), 0))
        if any(_odleglosc(x, y, *q) < r + 0.8 for q in zajete):
            yield "blad", z.element, T("{0}: główka zachodzi na okno, śrubę albo inny otwór pokrywy; zmniejsz ją lub przesuń płytkę").format(z.nazwa)
        for z2, w2 in przyciski[i + 1:]:
            d = ((x - z2.punkt[0]) ** 2 + (y - z2.punkt[1]) ** 2) ** 0.5
            if d < w.r_glowki + w2.r_glowki + 0.4 or d < w.r_pierscienia + w2.r_pierscienia + 0.2:
                yield "blad", z.element, T("{0} i {1} są co {2:.1f} mm; oba muszą być cienkie, z główką do Ø{3:.1f} mm").format(z.nazwa, z2.nazwa, d, min(d - 0.4, NAJWIEKSZA_GLOWKA))


def _licowania(plan, z):
    wew = plan.wnetrze.h - z.punkt[2]
    return wew, wew + plan.p["pokrywa"]


def _odleglosc(x, y, x0, y0, x1, y1):
    dx, dy = max(x0 - x, x - x1, 0.0), max(y0 - y, y - y1, 0.0)
    return (dx * dx + dy * dy) ** 0.5


def brak_wysokosci(plan, ident):
    """O ile podnieść pokrywę, żeby zmieściły się wszystkie przyciski elementu; 0, gdy już się mieszczą."""
    braki = [klapka.brak(_licowania(plan, z)[0]) if klapka.wystepuje(plan.p, z) else wymiary(plan.p, z, *_licowania(plan, z), plan.projekt["wkrety"]).brak for z in plan.umieszczone[ident].zlacza
             if z.rodzaj == "dostep" and z.tryb == "przycisk" and z.sciana == "pokrywa"]
    return max(braki, default=0.0)
