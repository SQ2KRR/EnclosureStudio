"""Elementy sterujące w ściance lub pokrywie: otwór, wnęka, blokada obrotu, gałka i światłowód.

Układ złącza ma oś z skierowaną na zewnątrz, a zero leży na wewnętrznym
licu ścianki, do którego przylega korpus elementu. Wymiary pochodzą
z biblioteki, gdzie są jawnie oznaczone jako założenia do zmierzenia.
"""

import math

from . import galka, kratka, obejma
from .ksztalty import DODAJ, OTWOR, pryzmat, pudlo, walec
from enclosure_studio.jezyk import T

MIN_PANEL = 1.2          # cieńszego materiału pod nakrętką nie zostawiamy
LUZ_KOLKA = 0.3
LUZ_GALKI = 1.0          # szczelina między gałką a wnęką, na stronę
NAD_WNEKA = 0.6          # gałka nie ociera o obudowę
LUZ_OSI = 0.1
LUZ_TULEJKI, SCIANKA_TULEJKI = 0.15, 1.2
LEB_M3_SR, LEB_M3_WYS, MIN_POD_LBEM = 6.4, 2.2, 2.4      # łeb kulisty ISO 7380 z luzem


def otwory(p, z, wew, zew, czesc, uklad, profil):
    """Kształty i uwagi dla elementu mocowanego w ściance o grubości zew − wew."""
    q, grubosc, uwagi = z.panel or {}, zew - wew, []
    ksztalty = [profil(czesc, OTWOR, z.gniazdo, p["kompensacja_otworow"] / 2, wew - 1, zew + 1, uklad, T("{0}: otwór").format(z.nazwa), z.element)]
    wneka = _glebokosc_wneki(z, q, grubosc, uwagi)
    if wneka:
        ksztalty.append(_wneka(z, q, wneka, wew, zew, czesc, uklad))
    if q.get("sruby_x"):
        ksztalty += kratka.srubowe(q, czesc, wew, zew, uklad, z, p["kompensacja_otworow"] / 2)
    if q.get("kolo_srub"):
        ksztalty += _sruby_na_kole(p, z, q, wew, zew, czesc, uklad, uwagi)
    if q.get("kolek_gl"):
        ksztalty.append(_blokada_obrotu(z, q, grubosc - (0.0 if q.get("od_srodka") else wneka), wew, czesc, uklad, uwagi))
    if q.get("kolnierz_sr"):
        ksztalty += _tulejka(z, q, wew, czesc, uklad)
    if q.get("galka_sr"):
        lico = zew - (0.0 if q.get("od_srodka") else wneka)
        ksztalty += _nowa_galka(z, q, lico, wew, zew, czesc, uklad, uwagi) if z.ustawienia.get("galka") else _galka(z, q, lico, uklad, uwagi)
    if q.get("swiatlowod_dl"):
        ksztalty += _swiatlowod(z, q, wew, zew, uklad)
    return ksztalty, uwagi


def _sruby_na_kole(p, z, q, wew, zew, czesc, uklad, uwagi):
    """Trzy śruby M3 od przodu. Łby chowają się w ściance, żeby gałka mogła stać tuż nad nią."""
    r, wynik, luz = q["kolo_srub"] / 2, [], p["kompensacja_otworow"] / 2
    leb = min(LEB_M3_WYS, zew - wew - MIN_POD_LBEM)
    if leb < LEB_M3_WYS - 0.05:
        uwagi.append(("informacja", T("{0}: łby śrub wystają o {1:.1f} mm ponad ściankę; pogrub ją do {2:.1f} mm albo weź śruby z płaskim łbem").format(z.nazwa, LEB_M3_WYS - max(leb, 0.0), LEB_M3_WYS + MIN_POD_LBEM)))
    for k in range(3):
        a = math.pi / 2 + 2 * math.pi * k / 3
        x, y = r * math.cos(a), r * math.sin(a)
        wynik.append(walec(czesc, OTWOR, x, y, q["sruby_sr"] / 2 + luz, wew - 1.0, zew + 1.0, uklad, T("{0}: otwór śruby").format(z.nazwa), z.element))
        if leb > 0.3:
            wynik.append(walec(czesc, OTWOR, x, y, LEB_M3_SR / 2, zew - leb, zew + 1.0, uklad, T("{0}: otwór śruby").format(z.nazwa), z.element))
    return wynik


def _glebokosc_wneki(z, q, grubosc, uwagi):
    """Wnęka życzona przez użytkownika albo wymuszona, gdy ścianka jest za gruba na gwint lub zatrzaski."""
    zadana, wymuszona = q.get("wneka_gl", 0.0), max(grubosc - q.get("panel_max", 1e3), 0.0)
    if wymuszona > zadana + 0.05:
        strona = T("od środka") if q.get("od_srodka") else T("od zewnątrz")
        uwagi.append(("informacja", T("{0}: ścianka {1:g} mm jest za gruba, więc wokół otworu powstaje wnęka {2:.1f} mm {3}").format(z.nazwa, grubosc, wymuszona, strona)))
    wneka = max(zadana, wymuszona)
    if wneka and grubosc - wneka < MIN_PANEL - 1e-6:
        uwagi.append(("blad", T("{0}: pod nakrętką zostałoby {1:.1f} mm materiału, potrzeba {2:g} mm; pogrub ściankę albo zmniejsz wnękę").format(z.nazwa, max(grubosc - wneka, 0), MIN_PANEL)))
    return round(wneka, 2) if wneka > 0.05 else 0.0


def srednica_wneki(z, q):
    """Wnęka mieści gałkę, a bez niej nakrętkę z miejscem na klucz nasadowy."""
    if q.get("galka_sr"):
        return q["galka_sr"] + 2 * LUZ_GALKI
    return max(q.get("wneka_sr", 0.0), q.get("nakretka_sr", 0.0) + 3.0)


def polowy(z):
    """(pół szerokości, pół wysokości) zajętego miejsca razem z wnęką, w osiach pokrywy; prostokątny miernik nie zabiera całego kwadratu."""
    q = z.panel or {}
    pierscien = galka.zasieg_z_obejma(z.ustawienia["galka"], q["galka_sr"]) if q.get("galka_sr") and z.ustawienia.get("galka") else 0.0
    kolo = max(srednica_wneki(z, q) if q.get("galka_sr") or q.get("nakretka_sr") else 0.0, 2 * pierscien)
    a, b = (max([kolo] + [k.get("srednica", k.get(bok, 0.0)) for k in (z.gniazdo, z.wtyczka) if k]) / 2 for bok in ("szer", "wys"))
    return (b, a) if abs(z.szerokosc[1]) > 0.5 else (a, b)


def zasieg(z):
    """Promień koła zajętego na zewnętrznej powierzchni razem z wnęką."""
    return max(polowy(z))


def zasieg_od_srodka(z):
    """Promień tulejki diody, która wystaje z pokrywy do wnętrza; 0 dla pozostałych elementów."""
    kolnierz = (z.panel or {}).get("kolnierz_sr", 0.0)
    return kolnierz / 2 + LUZ_TULEJKI + SCIANKA_TULEJKI if kolnierz else 0.0


def _wneka(z, q, wneka, wew, zew, czesc, uklad):
    if q.get("od_srodka") and "srednica" in z.gniazdo:
        return walec(czesc, OTWOR, 0, 0, z.gniazdo["srednica"] / 2 + 2.0, wew - 1, wew + wneka, uklad, T("{0}: wnęka").format(z.nazwa), z.element)
    if q.get("od_srodka"):
        s, w = z.gniazdo["szer"] / 2 + 2.0, z.gniazdo["wys"] / 2 + 2.0
        return pudlo(czesc, OTWOR, -s, -w, s, w, wew - 1, wew + wneka, uklad, T("{0}: wnęka").format(z.nazwa), z.element, 1.0)
    return walec(czesc, OTWOR, 0, 0, srednica_wneki(z, q) / 2, zew - wneka, zew + 1, uklad, T("{0}: wnęka").format(z.nazwa), z.element)


def _blokada_obrotu(z, q, material, wew, czesc, uklad, uwagi):
    """Nieprzelotowe gniazdo na kołek korpusu: element nie obróci się razem z gałką, a z zewnątrz nic nie widać."""
    gl = q["kolek_gl"] + LUZ_KOLKA
    if material - gl < 0.8:
        uwagi.append(("ostrzezenie", T("{0}: gniazdo blokady obrotu przebija ściankę; pogrub ją albo odetnij kołek").format(z.nazwa)))
    s, w = q["kolek_szer"] / 2 + LUZ_KOLKA, q["kolek_gr"] / 2 + LUZ_KOLKA
    x, y = q.get("kolek_x", 0.0), q.get("kolek_y", 0.0)
    return pudlo(czesc, OTWOR, x - s, y - w, x + s, y + w, wew - 0.01, wew + gl, uklad, T("{0}: blokada obrotu").format(z.nazwa), z.element)


def _tulejka(z, q, wew, czesc, uklad):
    """Kołnierz od środka, który ustawia diodę prosto w otworze."""
    r, h = q["kolnierz_sr"] / 2 + LUZ_TULEJKI, q["kolnierz_wys"]
    return [walec(czesc, DODAJ, 0, 0, r + SCIANKA_TULEJKI, wew + 0.3, wew - h, uklad, "tulejka", z.element),
            walec(czesc, OTWOR, 0, 0, r, wew + 0.01, wew - h - 0.1, uklad, T("gniazdo tulejki"), z.element)]


# ------------------------------------------------------------------ części drukowane

def _galka(z, q, lico, uklad, uwagi):
    """Gałka na oś z płaskim ścięciem: radełkowany bok, wskaźnik i komora na nakrętkę."""
    czesc, r = f"galka_{z.element}", q["galka_sr"] / 2
    dol, nakretka = lico + NAD_WNEKA, lico + q.get("nakretka_gr", 0.0) + 0.5
    koniec_osi = q["os_koniec"]
    gora = max(dol + q["galka_wys"], koniec_osi + 1.7)
    if gora > dol + q["galka_wys"] + 0.05:
        uwagi.append(("informacja", T("{0}: gałka ma {1:.1f} mm wysokości, bo musi zakryć całą oś").format(z.nazwa, gora - dol)))
    if koniec_osi - nakretka < 5.0:
        uwagi.append(("ostrzezenie", T("{0}: oś wchodzi w gałkę tylko na {1:.1f} mm; wybierz element z dłuższą osią albo zmniejsz grubość ścianki").format(z.nazwa, max(koniec_osi - nakretka, 0))))
    komora = q.get("nakretka_sr", 0.0) / 2 + 0.6
    ksztalty = [walec(czesc, DODAJ, 0, 0, r, dol, gora - 1.0, uklad, T("gałka"), z.element),
                walec(czesc, DODAJ, 0, 0, r - 1.0, gora, gora - 1.0, uklad, T("gałka"), z.element, 1.0),
                pryzmat(czesc, OTWOR, _przekroj_osi(q["os_sr"] / 2 + LUZ_OSI, q["os_plaska"] - q["os_sr"] / 2 + LUZ_OSI), dol - 0.1, koniec_osi + 0.5, uklad, T("gniazdo osi"), z.element),
                pudlo(czesc, OTWOR, -0.6, r * 0.35, 0.6, r + 1, gora - 0.8, gora + 1, uklad, T("wskaźnik"), z.element)]
    if nakretka > dol:
        ksztalty.append(walec(czesc, OTWOR, 0, 0, komora, dol - 0.1, nakretka, uklad, T("komora nakrętki"), z.element))
    ile = max(int(math.pi * r / 2.6), 8)
    for k in range(ile):
        a = 2 * math.pi * (k + 0.5) / ile + math.pi / 2
        ksztalty.append(walec(czesc, OTWOR, (r + 0.55) * math.cos(a), (r + 0.55) * math.sin(a), 1.1, dol - 0.1, gora + 0.1, uklad, "chwyt", z.element))
    return ksztalty


def os_elementu(z, q, lico):
    """Oś i przeszkody pod gałką, od wewnętrznego lica ścianki."""
    komora = max(lico + q.get("nakretka_gr", 0.0), q.get("kolnierz_lozyska", 0.0)) + 0.5
    return galka.Os(q["os_sr"], q["os_plaska"], q["os_koniec"], bool(q.get("os_rowki")), q.get("nakretka_sr", 0.0), komora)


def osadzenie_galki(z, grubosc):
    """(spód gałki, oś) elementu w ściance o danej grubości; tego potrzebuje podgląd w oknie generatora."""
    q = z.panel
    lico = grubosc - (0.0 if q.get("od_srodka") else _glebokosc_wneki(z, q, grubosc, []))
    return lico + NAD_WNEKA, os_elementu(z, q, lico)


def _nowa_galka(z, q, lico, wew, zew, czesc, uklad, uwagi):
    g, nowe = galka.policz(z.ustawienia["galka"], q["galka_sr"], q["galka_wys"], lico + NAD_WNEKA, os_elementu(z, q, lico), z.nazwa, zew)
    uwagi += nowe
    w_scianie = obejma.w_panelu(g.obejma, czesc, wew, {"uklad": uklad, "wlasciciel": z.element}) if g.obejma else []
    return galka.ksztalty(g, z.element, uklad, z.element) + w_scianie


def _przekroj_osi(r, plaska, n=40):
    """Koło ścięte na wysokości `plaska`; przy pełnej osi ścięcie wypada poza kołem."""
    if plaska >= r:
        return [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    a = math.asin(plaska / r)
    od, zakres = math.pi - a, math.pi + 2 * a
    return [(r * math.cos(od + zakres * k / n), r * math.sin(od + zakres * k / n)) for k in range(n + 1)]


def _swiatlowod(z, q, wew, zew, uklad):
    """Przezroczysty pręt z kołnierzem oporowym: wprowadza światło diody z płytki na powierzchnię."""
    r = z.gniazdo["srednica"] / 2 - 0.1
    czesc = f"swiatlowod_{z.element}"
    return [walec(czesc, DODAJ, 0, 0, r, wew - q["swiatlowod_dl"], zew, uklad, T("światłowód"), z.element),
            walec(czesc, DODAJ, 0, 0, r + 1.0, wew - 1.2, wew, uklad, T("światłowód"), z.element)]
