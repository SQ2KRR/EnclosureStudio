"""Uszczelki TPU przy otworach szczelnej obudowy, w kształcie złącza.

Pierścień na gwint SMA opisuje `uszczelka_zlacza`, a podkładkę dławika
`dlawik`. Tutaj są pozostałe otwory:

- mankiet: obejmuje wtyczkę USB w kieszeni ścianki; do niego zatyczka na
  czas, gdy przewodu nie ma. Pod samym gniazdem nie ma na uszczelkę miejsca,
  bo krawędź płytki stoi 0,3 mm od ścianki;
- podkładka: pod korpusem przycisku, przełącznika albo pokrętła, we wnęce
  od środka, żeby element nie zmienił położenia;
- ramka: pod kołnierzem elementu wciskanego od zewnątrz;
- korek: zamyka otwór na wkrętak;
- klapka: elastyczny przycisk w pokrywie, opisuje ją `klapka`.
"""

from . import klapka, styk
from .ksztalty import DODAJ, OTWOR
from .przestrzen import BOCZNE
from enclosure_studio.jezyk import T

GR_MANKIETU, KOLNIERZ_MANKIETU, GR_KOLNIERZA = 1.6, 1.6, 1.2
OBCISK, WCISK, LUZ_KOLNIERZA = 0.15, 0.2, 0.15
STOPIEN = 0.8                # kołnierz mankietu chowa się w ściance na tę głębokość
GLEBOKOSC_MANKIETU = 3.2     # płytszej kieszeni mankiet by się nie trzymał, więc cienka ścianka dostaje nadlew
BRZEG_NADLEWU = 1.2
NAD_ROWKIEM = 1.0            # tyle materiału zostaje między wycięciem a rowkiem uszczelki pokrywy
OD_STOLU = 0.8
SCISK = 0.8                  # wysokość po dociśnięciu względem swobodnej
GR_PODKLADKI, SZER_PODKLADKI, NAJCIENSZA = 1.2, 2.4, 0.8
GR_RAMKI = 0.8
MIN_PANEL = 1.2              # tyle materiału musi zostać pod nakrętką
GR_GLOWKI, KOLNIERZ_KORKA, WCISK_KORKA, ZADZIOR = 1.2, 1.8, 0.1, 0.35
KSZTALTY = {"dopasowany": T("Jak złącze"), "prostokatny": T("Prostokątny"), "owalny": T("Owalny"), "okragly": T("Okrągły")}
RODZAJE = {"mankiet": T("Mankiet na wtyczkę i zatyczka"), "podkladka": T("Podkładka pod korpus elementu"), "ramka": T("Ramka pod kołnierz elementu"), "korek": T("Korek otworu"), "klapka": T("Klapka TPU zamiast sztywnego przycisku")}
ZAKRESY = {"gr": (0.8, 4.0), "obcisk": (0.0, 0.6)}


def rodzaj(p, z):
    """Uszczelka, która należy się złączu, albo „” gdy żadna."""
    if not p["uszczelki_otworow"] or not z.otwarte or z.sciana is None or wylaczona(z):
        return ""
    if z.rodzaj.startswith("usb"):
        return "mankiet" if z.wtyczka and (z.sciana in BOCZNE or z.sciana == "pokrywa" and p["uszczelki_pokrywy"]) and z.tryb in ("auto", "przelot") else ""
    if klapka.wystepuje(p, z):
        return klapka.RODZAJ
    if z.rodzaj in ("dostep", "regulacja"):
        return "korek" if z.tryb == "auto" and not z.sygnal else ""
    if z.rodzaj != "sterowanie" or not z.panel:
        return ""
    return "ramka" if z.panel.get("od_srodka") else "podkladka" if z.panel.get("nakretka_sr") else ""


def wylaczona(z):
    return z.ustawienia.get("uszczelka", {}).get("rodzaj") == "brak"


def ustawienie(z, nazwa, domyslna):
    return float(z.ustawienia.get("uszczelka", {}).get(nazwa, domyslna))


def zarys(z, wzor):
    """Kształt otworu uszczelki: taki jak wtyczki albo wybrany przy złączu."""
    wybor = z.ustawienia.get("uszczelka", {}).get("ksztalt", "dopasowany")
    if wybor == "dopasowany":
        return wzor
    szer, wys = (wzor.get(k, wzor.get("srednica")) for k in ("szer", "wys"))
    if wybor == "okragly":
        return {"ksztalt": "okrag", "srednica": max(szer, wys)}
    return {"ksztalt": "prostokat", "szer": szer, "wys": wys, "r": min(szer, wys) / 2 if wybor == "owalny" else 0.8}


def _polowy(k):
    return k.get("szer", k.get("srednica")) / 2, k.get("wys", k.get("srednica")) / 2


def _czesc(z):
    return f"uszczelka_zlacza_{z.ident}_{z.element}"


def _zatyczka(z):
    return f"zatyczka_{z.ident}_{z.element}"


# ------------------------------------------------------------------ mankiet na wtyczkę

def _szerokosc_mankietu(z):
    return ustawienie(z, "gr", GR_MANKIETU)


def zasieg_mankietu(z):
    """(połowa szerokości, połowa wysokości) wycięcia w ściance razem z kołnierzem mankietu."""
    d = _szerokosc_mankietu(z) + KOLNIERZ_MANKIETU + LUZ_KOLNIERZA
    return tuple(a + d for a in _polowy(zarys(z, z.wtyczka)))


def nad_osia(p, z, rowek):
    """Odległość osi gniazda od brzegu korpusu, przy której wycięcie nie dojdzie do rowka uszczelki pokrywy."""
    return zasieg_mankietu(z)[1] + rowek + NAD_ROWKIEM if rodzaj(p, z) == "mankiet" else 0.0


def przeszkoda_mankietu(p, z, zlacza):
    """Powód, dla którego mankiet się nie zmieści, albo „”."""
    szer, wys = zasieg_mankietu(z)
    if z.sciana == "pokrywa":
        return ""
    pod_dnem = wys + OD_STOLU - z.punkt[2] - p["dno"]
    if pod_dnem > 0.05:
        return T("mankiet wyszedłby za nisko; podnieś płytkę o {0:.1f} mm albo wybierz zatyczkę").format(pod_dnem)
    i = 1 if z.sciana[0] == "x" else 0
    for inny in zlacza:
        if (inny.element, inny.ident) == (z.element, z.ident) or inny.sciana != z.sciana or rodzaj(p, inny) != "mankiet":
            continue
        szer2, wys2 = zasieg_mankietu(inny)
        if abs(inny.punkt[i] - z.punkt[i]) < szer + szer2 + 0.8 and abs(inny.punkt[2] - z.punkt[2]) < wys + wys2 + 0.8:
            return T("{0} jest za blisko na osobny mankiet; zaślep jedno z tych gniazd").format(inny.nazwa)
    return ""


def mankiet(p, z, wew, zew, u, profil):
    """Wycięcie w ściance, mankiet z kołnierzem i zatyczka dopasowana do niego."""
    q, gr = zarys(z, z.wtyczka), _szerokosc_mankietu(z)
    dno = max(z.wtyk_od_czola, wew) if z.tryb == "auto" else wew
    # Skos nadlewu schodzi pod gniazdo, więc nad samym stołem nadlew musi być niższy.
    nad_stolem = z.punkt[2] + p["dno"] - zasieg_mankietu(z)[1] - OD_STOLU
    czesc_obudowy = "pokrywa" if z.sciana == "pokrywa" else "korpus"
    # Pokrywa leżąca licem na stole nie może mieć nadlewu od góry.
    nad_stolem = nad_stolem if czesc_obudowy == "korpus" else GLEBOKOSC_MANKIETU if styk.z_wpustem(p) else 0.0
    nadlew = max(min(GLEBOKOSC_MANKIETU - zew + dno, nad_stolem), 0.0)
    lico, kolnierz = zew + nadlew - STOPIEN, gr + KOLNIERZ_MANKIETU
    czesc, zatyczka, e = _czesc(z), _zatyczka(z), z.element
    dol = dno - (1.0 if dno <= wew + 1e-6 else 0.0)
    podstawa = [profil(czesc_obudowy, DODAJ, q, kolnierz + LUZ_KOLNIERZA + BRZEG_NADLEWU, zew + nadlew, zew - 0.3, u, T("kołnierz złącza"), e, nadlew + 0.3)] if nadlew > 0.1 else []
    return podstawa + [
        profil(czesc_obudowy, OTWOR, q, gr - WCISK / 2, dol, zew + 12.0, u, T("{0}: kieszeń mankietu").format(z.nazwa), e),
        profil(czesc_obudowy, OTWOR, q, kolnierz + LUZ_KOLNIERZA, lico, zew + 12.0, u, T("{0}: gniazdo kołnierza").format(z.nazwa), e),
        profil(czesc, DODAJ, q, gr, dno + 0.1, lico + 0.3, u, "mankiet", e),
        profil(czesc, DODAJ, q, kolnierz, lico, lico + GR_KOLNIERZA, u, T("kołnierz mankietu"), e),
        profil(czesc, OTWOR, q, -ustawienie(z, "obcisk", OBCISK), dno - 1, zew + 4, u, T("otwór mankietu"), e),
        profil(zatyczka, DODAJ, q, 0.0, dno + 0.4, lico + GR_KOLNIERZA + 0.3, u, "korek", e),
        profil(zatyczka, DODAJ, q, kolnierz, lico + GR_KOLNIERZA, lico + GR_KOLNIERZA + 1.6, u, T("kołnierz zatyczki"), e)]


# ------------------------------------------------------------------ elementy panelowe

def podkladka(z, wew, grubosc, wneka_z_zewnatrz, czesc, u, profil):
    """Wnęka od środka i pierścień w niej; korpus elementu nadal przylega do ścianki. Zwraca (kształty, uwagi)."""
    q = z.panel
    zapas = grubosc - wneka_z_zewnatrz - MIN_PANEL
    gr = min(ustawienie(z, "gr", GR_PODKLADKI), zapas / SCISK)
    if gr < NAJCIENSZA - 1e-6:
        return [], [("ostrzezenie", T("{0}: ścianka jest za cienka na uszczelkę pod korpusem; pogrub ją do {1:.1f} mm").format(z.nazwa, grubosc + NAJCIENSZA * SCISK - zapas))]
    wew_sr = z.gniazdo["srednica"]
    zew_sr = wew_sr + 2 * SZER_PODKLADKI
    if q.get("kolek_gl"):
        zew_sr = min(zew_sr, 2 * (abs(q["kolek_x"]) - q["kolek_szer"] / 2 - 1.0))
    if zew_sr - wew_sr < 2.0:
        return [], [("ostrzezenie", T("{0}: kołek blokady jest za blisko osi na uszczelkę; uszczelnij gwint klejem albo oringiem pod nakrętką").format(z.nazwa))]
    dno, kolo = wew + gr * SCISK, lambda d: {"ksztalt": "okrag", "srednica": d}
    return [profil(czesc, OTWOR, kolo(zew_sr - WCISK), 0.0, wew - 0.5, dno, u, T("{0}: wnęka uszczelki").format(z.nazwa), z.element),
            profil(_czesc(z), DODAJ, kolo(zew_sr), 0.0, dno - gr, dno, u, T("uszczelka elementu"), z.element),
            profil(_czesc(z), OTWOR, kolo(wew_sr - 0.3 - 2 * ustawienie(z, "obcisk", OBCISK)), 0.0, dno - gr - 1, dno + 1, u, T("otwór uszczelki"), z.element)], []


def ramka(z, zew, czesc, u, profil):
    """Ramka pod kołnierzem elementu wciskanego od zewnątrz; wgłębienie zachowuje grubość, na której zaskakują jego zatrzaski."""
    gr, otwor, kolnierz = ustawienie(z, "gr", GR_RAMKI), z.gniazdo, z.wtyczka
    dno = zew - gr * SCISK
    return [profil(czesc, OTWOR, kolnierz, 0.1, dno, zew + 1, u, T("{0}: wgłębienie uszczelki").format(z.nazwa), z.element),
            profil(_czesc(z), DODAJ, kolnierz, 0.0, dno, dno + gr, u, T("uszczelka elementu"), z.element),
            profil(_czesc(z), OTWOR, otwor, 0.1, dno - 1, dno + gr + 1, u, T("otwór uszczelki"), z.element)]


# ------------------------------------------------------------------ korek

def korek(z, wew, zew, luz, u, profil):
    """Grzybek z zadziorem od środka: wypycha się palcem po zdjęciu pokrywy, a sam nie wypadnie."""
    czesc, e, r = _zatyczka(z), z.element, luz + WCISK_KORKA
    miejsce = [profil("korpus", OTWOR, z.gniazdo, luz + KOLNIERZ_KORKA + LUZ_KOLNIERZA, zew, zew + 12.0, u, T("{0}: miejsce na korek").format(z.nazwa), e)] if z.sciana in BOCZNE else []
    return miejsce + [
        profil(czesc, DODAJ, z.gniazdo, r, wew - 0.05, zew + 0.3, u, "korek", e),
        profil(czesc, DODAJ, z.gniazdo, r, wew, wew - ZADZIOR, u, "korek", e, ZADZIOR),
        profil(czesc, DODAJ, z.gniazdo, r, wew - ZADZIOR - 1.0, wew - ZADZIOR, u, "korek", e, ZADZIOR),
        profil(czesc, DODAJ, z.gniazdo, luz + KOLNIERZ_KORKA, zew, zew + GR_GLOWKI, u, T("kołnierz zatyczki"), e)]
