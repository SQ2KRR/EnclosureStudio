"""Głośnik i wentylator w ściance: kratka, wieniec ustawiający kosz, słupki i pierścień dociskowy.

Oś z złącza wychodzi na zewnątrz, a zero leży na wewnętrznym licu ścianki,
do którego przylega ramka głośnika. Wieniec i słupki mają skos 45°, więc
drukują się bez podpór także w pionowej ściance.
"""

import math

from . import wkrety
from .ksztalty import DODAJ, OTWOR, PODCIECIE, Ksztalt, obrecz, otoczka, pudlo, walec
from .obejma import LUZ_ROWKA, ROWEK, Obejma, w_panelu
from .przestrzen import Uklad
from enclosure_studio.jezyk import T

RODZAJ, S45 = "glosnik", math.sqrt(0.5)
WZORY = {"plaster": T("Okrągłe otwory"), "rzedy": T("Rzędy otworów"), "siatka": T("Skośna siatka"), "promienie": T("Promienie"), "szczeliny": T("Szczeliny"), "otwor": T("Jeden otwór, bez kratki")}
ZWYKLA = "plaster"
WKRET = "wkret_2x10"
OTWOREK, ROZSTAW, RZAD_CO = 3.0, 4.5, 5.0
SZCZELINA, ODSTEP = 2.4, 4.8
OCZKO, OCZKO_CO = 3.4, 4.6     # kwadratowe oczko siatki; między oczkami zostają trzy ślady dyszy 0,4
BRZEG = 1.2                  # pełny pas przy krawędzi otworu
OPRAWY = {"brak": T("Bez oprawy"), "pierscien": T("Okrągły pierścień"), "ramka": T("Prostokątna ramka z siatką")}
PIERSCIEN, PIERSCIEN_WYS = 5.0, 2.4      # oprawa jest osobną częścią wklejaną w rowek; to jej szerokość i wysokość nad panelem
RAMKA, RAMKA_WYS, PROPORCJA, PIORO = 7.0, 3.0, 1.25, 3.0      # ramka siatki: szerokość, wysokość, ile razy jest szersza niż wyższa i grubość pióra w rowku
LUZ_KOSZA, WIENIEC = 0.4, 1.6
R_SLUPKA, R_UCHA, ZACHODZI = 2.9, 4.0, 2.0
GR_PIERSCIENIA = 2.4
USZCZELKA, SCISK = 1.0, 0.8


def oprawa(z):
    return z.ustawienia.get("oprawa", "brak")


def polowy(z):
    """(pół szerokości, pół wysokości) miejsca, które głośnik zajmuje na ściance: wieniec ze skosem od środka i gładkie pole od zewnątrz."""
    q, r = z.panel or {}, z.gniazdo["srednica"] / 2 + _pole(z)
    a, b = _pol_ramki(z) if oprawa(z) == "ramka" else (r, r)
    if q.get("ramka_sr") and not q.get("sruby_x"):
        wieniec = q["ramka_sr"] / 2 + LUZ_KOSZA + WIENIEC + max(q["ramka_gr"] - 0.2, 1.0)
        a, b = max(a, wieniec), max(b, wieniec)
    return a, b


def zasieg(z):
    return max(polowy(z))


def _pole(z):
    """Płaski pas wokół otworów: sam brzeg kratki albo miejsce na wklejany pierścień."""
    return PIERSCIEN + 1.5 if oprawa(z) == "pierscien" else 2.0


def _pol_ramki(z):
    b = z.gniazdo["srednica"] / 2 + 1.0
    return PROPORCJA * b + RAMKA, b + RAMKA


def otwory(p, z, wew, zew, czesc, u, dostepne):
    """Kształty i uwagi (poziom, treść) dla głośnika albo wentylatora w ściance o grubości zew − wew."""
    q, e, uwagi = z.panel or {}, z.element, []
    r = z.gniazdo["srednica"] / 2
    wzor = z.ustawienia.get("kratka", ZWYKLA)
    # Żebra profilu nie mogą dzielić kratki, więc przed nią powierzchnia jest płaska; przecięte żebro kończy się skosem 45°, żeby nie wisiało w druku.
    if oprawa(z) == "ramka":
        # Siatkę ma ramka, więc w samym panelu wystarczy jeden otwór.
        a, b = _pol_ramki(z)
        ksztalty = [pudlo(czesc, OTWOR, -a - 1.0, -b - 1.0, a + 1.0, b + 1.0, zew, zew + 15.0, u, T("pole kratki"), e, rozszerzenie=15.0), walec(czesc, OTWOR, 0, 0, r, wew - 1.0, zew + 1.0, u, T("kratka"), e), *_ramka(a, b, czesc, zew, u, e)]
    else:
        ksztalty = [walec(czesc, OTWOR, 0, 0, r + _pole(z), zew, zew + 15.0, u, T("pole kratki"), e, 15.0), *_wzor(wzor, r, czesc, wew - 1.0, zew + 1.0, u, e, q)]
    if oprawa(z) == "pierscien":
        o, swoje = pierscien(z, zew), {"uklad": u, "wlasciciel": e}
        ksztalty += [Ksztalt(f"ramka_glosnika_{e}", DODAJ, "obejma", (o,), o.dol, o.gora, opis=T("pierścień kratki"), **swoje), *w_panelu(o, czesc, wew, swoje)]
    if q.get("sruby_x"):
        if p["uszczelnienie"] and q.get("piasta_sr"):
            uwagi.append(("ostrzezenie", T("{0}: przez wentylator wejdzie woda, więc ta obudowa nie będzie szczelna; wyłącz uszczelnienie albo zrezygnuj z wentylatora").format(z.nazwa)))
        ksztalty += srubowe(q, czesc, wew, zew, u, z, p["kompensacja_otworow"] / 2)
        return ksztalty, uwagi
    wkret = (dostepne or {}).get(WKRET)
    if q.get("ramka_sr") and wkret:
        nowe, dodatkowe = _docisk(p, z, q, wew, zew, czesc, u, wkret)
        ksztalty += nowe
        uwagi += dodatkowe
    return ksztalty, uwagi


def srubowe(q, czesc, wew, zew, u, z, luz):
    """Otwory pod śruby kołnierza: cztery w narożach kwadratu albo dwa na jednej linii."""
    a, b, r = q["sruby_x"] / 2, q.get("sruby_y", 0.0) / 2, q["sruby_sr"] / 2 + luz
    miejsca = [(x, y) for x in (-a, a) for y in ((-b, b) if b else (q.get("sruby_dy", 0.0),))]
    return [walec(czesc, OTWOR, x, y, r, wew - 1.0, zew + 1.0, u, T("{0}: otwór śruby").format(z.nazwa), z.element) for x, y in miejsca]


def _wzor(wzor, r, czesc, z0, z1, u, e, q):
    if wzor == "otwor":
        yield walec(czesc, OTWOR, 0, 0, r, z0, z1, u, T("kratka"), e)
        return
    brzeg, zajete = r - BRZEG, q.get("piasta_sr", 0.0) / 2      # piasta wentylatora i tak nie przepuszcza powietrza
    if wzor == "szczeliny":
        ile = int(brzeg / ODSTEP)
        for k in range(-ile, ile + 1):
            pol = math.sqrt(max(brzeg ** 2 - (abs(k * ODSTEP) + SZCZELINA / 2) ** 2, 0.0))
            if pol > SZCZELINA:
                yield pudlo(czesc, OTWOR, k * ODSTEP - SZCZELINA / 2, -pol, k * ODSTEP + SZCZELINA / 2, pol, z0, z1, u, T("kratka"), e, SZCZELINA / 2 - 0.02)
        return
    if wzor == "promienie":
        yield from _promienie(brzeg, max(zajete, 0.16 * r), czesc, z0, z1, u, e)
        return
    if wzor == "rzedy":
        yield from _rzedy(r, zajete, czesc, z0, z1, u, e)
        return
    if wzor == "siatka":
        yield from _siatka(brzeg, zajete, czesc, z0, z1, u, e)
        return
    ile = int(brzeg / (ROZSTAW * 0.866)) + 1
    for k in range(-ile, ile + 1):
        y = k * ROZSTAW * 0.866
        for n in range(-2 * ile, 2 * ile + 1):
            x = (n + 0.5 * (k % 2)) * ROZSTAW
            if zajete - OTWOREK / 2 <= math.hypot(x, y) <= brzeg - OTWOREK / 2:
                yield walec(czesc, OTWOR, x, y, OTWOREK / 2, z0, z1, u, T("kratka"), e)


def _rzedy(r, od, czesc, z0, z1, u, e):
    """Prostokąt z równych rzędów okrągłych otworów, jak w sprzęcie stołowym; mieści się w kole membrany."""
    kolumny, rzedy = int(1.62 * r / RZAD_CO), int(0.95 * r / RZAD_CO)
    for k in range(kolumny + 1):
        for n in range(rzedy + 1):
            x, y = (k - kolumny / 2) * RZAD_CO, (n - rzedy / 2) * RZAD_CO
            if math.hypot(x, y) >= od:
                yield walec(czesc, OTWOR, x, y, OTWOREK / 2 + 0.25, z0, z1, u, T("kratka"), e)


def _siatka(brzeg, od, czesc, z0, z1, u, e):
    """Oczka obrócone o 45°, jak w siatce głośnikowej starych odbiorników."""
    v, pol = u.zloz(Uklad(((S45, -S45, 0), (S45, S45, 0), (0, 0, 1)))), OCZKO / 2
    ile = int(brzeg / OCZKO_CO) + 1
    for k in range(-ile, ile + 1):
        for n in range(-ile, ile + 1):
            x, y = k * OCZKO_CO, n * OCZKO_CO
            if od <= math.hypot(x, y) and math.hypot(abs(x) + pol, abs(y) + pol) <= brzeg:
                yield pudlo(czesc, OTWOR, x - pol, y - pol, x + pol, y + pol, z0, z1, v, T("kratka"), e)


def _ramka(a, b, czesc, zew, u, e):
    """Prostokątna ramka z siatką, wklejana piórem w rowek panelu. Drukuje się licem na stole."""
    nazwa, gora, r, d = f"ramka_glosnika_{e}", zew + RAMKA_WYS, 8.0, 1.0
    wynik = [pudlo(nazwa, DODAJ, -a, -b, a, b, zew, gora - 1.0, u, T("ramka kratki"), e, r=r), pudlo(nazwa, DODAJ, 1.0 - a, 1.0 - b, a - 1.0, b - 1.0, gora, gora - 1.0, u, T("ramka kratki"), e, r=r - 1.0, rozszerzenie=1.0),
             obrecz(nazwa, DODAJ, d - a, d - b, a - d, b - d, r - d, PIORO, zew - ROWEK, zew + 0.2, u, T("ramka kratki"), e),
             obrecz(czesc, OTWOR, d - a - LUZ_ROWKA, d - b - LUZ_ROWKA, a - d + LUZ_ROWKA, b - d + LUZ_ROWKA, r - d + LUZ_ROWKA, PIORO + 2 * LUZ_ROWKA, zew - ROWEK, zew + 1.0, u, T("rowek oprawy"), e)]
    kolumny, rzedy, pol = int((2 * (a - RAMKA) - OCZKO) / OCZKO_CO), int((2 * (b - RAMKA) - OCZKO) / OCZKO_CO), OCZKO / 2
    for k in range(kolumny + 1):
        for n in range(rzedy + 1):
            x, y = (k - kolumny / 2) * OCZKO_CO, (n - rzedy / 2) * OCZKO_CO
            wynik.append(pudlo(nazwa, OTWOR, x - pol, y - pol, x + pol, y + pol, zew - 1.0, gora + 1.0, u, T("kratka"), e))
    return wynik


def pierscien(z, zew):
    """Pierścień na panelu wokół kratki; ta sama konstrukcja co obejma pod gałką."""
    r = z.gniazdo["srednica"] / 2 + 1.0
    return Obejma("plaska", r, r + PIERSCIEN, zew, zew + PIERSCIEN_WYS)


def _promienie(brzeg, od, czesc, z0, z1, u, e):
    """Trzy kręgi coraz gęstszych szczelin; każdy następny jest przesunięty o pół podziałki."""
    szer = (brzeg - od - 2 * 2.0) / 3
    if szer < 3.0:
        szer = brzeg - od
    poczatek, nr = od, 0
    while poczatek + szer <= brzeg + 0.01:
        a, b = poczatek + SZCZELINA / 2, poczatek + szer - SZCZELINA / 2
        ile = max(int(2 * math.pi * a / (SZCZELINA + 1.8)), 5)
        for k in range(ile):
            kat = 2 * math.pi * (k + 0.5 * (nr % 2)) / ile
            c, s = math.cos(kat), math.sin(kat)
            yield otoczka(czesc, OTWOR, (a * c, a * s), SZCZELINA / 2, (max(b, a + 0.3) * c, max(b, a + 0.3) * s), SZCZELINA / 2, z0, z1, u, T("kratka"), e)
        poczatek, nr = poczatek + szer + 2.0, nr + 1


def _docisk(p, z, q, wew, zew, czesc, u, wkret):
    """Pierścień na czterech wkrętach dociska ramkę; głośnik nie musi mieć własnych otworów."""
    e, r, gr = z.element, q["ramka_sr"] / 2, q["ramka_gr"]
    szczelny = p["uszczelki_otworow"] and zew - wew >= USZCZELKA * SCISK + 1.2
    slup = max(gr - 0.2, 1.0)
    r_slupka = r + LUZ_KOSZA + R_SLUPKA - 0.3
    ucho = max(wkret["dlugosc"] + wkrety.ZAPAS_CZUBKA + wkrety.MIN_DNO - (zew - wew) - slup, 2.0)
    pol = wkrety.dobierz(wkret, ucho, zew - wew + slup)
    nazwa, dol = f"glosnik_{e}", wew - slup - max(ucho, GR_PIERSCIENIA + gr - slup)
    ksztalty = [walec(czesc, DODAJ, 0, 0, r + LUZ_KOSZA + WIENIEC, wew - slup, wew + 0.3, u, T("wieniec głośnika"), e, slup),
                walec(czesc, PODCIECIE, 0, 0, r + LUZ_KOSZA, wew - slup - 1.0, wew, u, T("wieniec głośnika"), e),
                walec(nazwa, DODAJ, 0, 0, r + 1.0, dol, wew - gr, u, T("pierścień głośnika"), e),
                walec(nazwa, OTWOR, 0, 0, r - ZACHODZI, dol - 1.0, wew + 1.0, u, T("pierścień głośnika"), e),
                walec(nazwa, OTWOR, 0, 0, r + LUZ_KOSZA, wew - gr, wew + 1.0, u, T("pierścień głośnika"), e)]
    for k in range(4):
        x, y = r_slupka * math.cos(math.pi / 4 + k * math.pi / 2), r_slupka * math.sin(math.pi / 4 + k * math.pi / 2)
        ksztalty += [walec(czesc, DODAJ, x, y, R_SLUPKA, wew - slup, wew + 0.3, u, T("słupek głośnika"), e, slup),
                     walec(czesc, OTWOR, x, y, wkrety.srednica_otworu(wkret, p["kompensacja_otworow"]) / 2, wew - slup - 0.5, wew - slup + pol.glebokosc, u, T("otwór pod wkręt"), e),
                     walec(nazwa, DODAJ, x, y, R_UCHA, dol, wew - slup, u, T("pierścień głośnika"), e),
                     walec(nazwa, OTWOR, x, y, wkret["przelot"] / 2, dol - 1.0, wew + 1.0, u, T("otwór śruby"), e)]
    if szczelny:
        dno, czesc_tpu = wew + USZCZELKA * SCISK, f"uszczelka_glosnika_{e}"
        ksztalty += [walec(czesc, OTWOR, 0, 0, r + 0.2, wew - 0.5, dno, u, T("wnęka uszczelki"), e),
                     walec(czesc_tpu, DODAJ, 0, 0, r, dno - USZCZELKA, dno, u, T("uszczelka elementu"), e),
                     walec(czesc_tpu, OTWOR, 0, 0, z.gniazdo["srednica"] / 2 + 0.3, dno - USZCZELKA - 1.0, dno + 1.0, u, T("otwór uszczelki"), e)]
    return ksztalty, [("informacja", T("{0}: przez kratkę wejdzie woda; za nią wklej membranę akustyczną albo weź głośnik wodoszczelny").format(z.nazwa))] if p["uszczelki_otworow"] else []


def wkretow(z):
    """Tyle wkrętów Ø2×10 trzyma pierścień dociskowy."""
    return 4 if z.rodzaj == RODZAJ and z.otwarte and (z.panel or {}).get("ramka_sr") and not (z.panel or {}).get("sruby_x") else 0
