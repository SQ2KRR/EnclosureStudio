"""Ustawianie elementów w rurze: płytki jedna za drugą, złącza w dekielkach, przyciski na boku.

W rurze nie ma czego szukać na siatce tak jak w pudełku. Najkrótsza rura wychodzi
wtedy, gdy płytki stoją w rzędzie, a te ze złączami na obu jego końcach.
"""

from . import gniazdo_anteny, umieszczenie
from .biblioteka import Postac
from .przestrzen import obejmij
from .umieszczenie import kat_dla_sciany, umiesc

ODSTEP = 3.0
OBOK_POLA = 14.0             # tyle zajmuje brzeg płaskiego pola razem ze skosem
KONCE = ("x-", "x+")
W_BIBLIOTECE_W_GORE = ("sterowanie",)


def na_szufladzie(definicja):
    """Płytka jedzie do środka rury; złącze panelowe do dekielka albo na bok."""
    zlacza = definicja.get("zlacza", [])
    return not zlacza or not all(z.get("panelowe") for z in zlacza)


def ustaw_w_scianie(e, definicja, sciana):
    """Obraca złącze panelowe do wskazanej ścianki albo do góry."""
    z = definicja["zlacza"][0]
    # Elementy sterujące opisano w bibliotece osią w górę, a gniazda i dławiki osią w bok.
    w_gore, w_bok = ("lezy", "na_krotkim_boku") if z["os"][2] else ("na_krotkim_boku", "lezy")
    if sciana == "pokrywa":
        e.update(montaz="pokrywa", postawa=w_gore, kat=0, z=0.0)
        return
    e.update(montaz="dno", postawa=w_bok, kat=kat_dla_sciany(definicja, z["id"], sciana, w_bok), z=0.0)


def _postac(projekt, e):
    lico = projekt["parametry"]["dekielek_gr"]
    return Postac(projekt["definicje"][e["typ"]], e.get("wymiary"), {"lico_dlawika": lico, "lico_anteny": lico, "mufa_na_zewnatrz": 0.0})


def _otwarte_boczne(projekt, e):
    d = projekt["definicje"][e["typ"]]
    return [z for z in d.get("zlacza", []) if z["rodzaj"] not in umieszczenie.W_POKRYWIE and e["zlacza"].get(z["id"], {}).get("tryb", z.get("domyslnie", "auto")) not in ("brak", "wewnatrz")]


def uloz(projekt):
    """Układa od nowa wszystko, co nie jest zablokowane; najdłuższy bok płytki idzie wzdłuż rury."""
    ruchome = [e for e in projekt["elementy"] if not e["blokady"].get("pozycja")]
    plytki = [e for e in ruchome if na_szufladzie(projekt["definicje"][e["typ"]])]
    panelowe = [e for e in ruchome if e not in plytki]
    for e in plytki:
        if e["montaz"] not in ("dno", "spod"):
            e["montaz"] = "dno"
        if e["postawa"] not in ("lezy", "odwrocony"):
            e["postawa"] = "lezy"
    na_boku = [e for e in panelowe if projekt["definicje"][e["typ"]]["zlacza"][0]["rodzaj"] in W_BIBLIOTECE_W_GORE]
    for e in panelowe:
        ustaw_w_scianie(e, projekt["definicje"][e["typ"]], "pokrywa" if e in na_boku else wolny_koniec(projekt, e))
    _rzad(projekt, plytki, na_boku)
    # Dopiero teraz wiadomo, z którego końca wychodzą płytki, więc złącza mogą wybrać luźniejszy dekielek.
    for e in panelowe:
        if e not in na_boku:
            ustaw_w_scianie(e, projekt["definicje"][e["typ"]], wolny_koniec(projekt, e))


def _rzad(projekt, plytki, na_boku):
    """Płytki i przyciski boku w jednym rzędzie: przycisk wchodzi głęboko do środka, a jego nakrętkę trzeba dosięgnąć od końca rury."""
    ze_zlaczem = [e for e in plytki if _otwarte_boczne(projekt, e)]
    lewa, prawa = ze_zlaczem[1:2], ze_zlaczem[:1]
    srodek = [e for e in plytki if e not in lewa + prawa]
    x, kolejka = 0.0, lewa + na_boku + srodek + prawa
    for e in kolejka:
        if e in na_boku:
            polowa = _polowa_boku(projekt, e)
            e["x"], e["y"] = round(x + polowa, 1), 0.0
            x += 2 * polowa + ODSTEP
            continue
        sciana = "x-" if e in lewa else "x+" if e in prawa else None
        if not e["blokady"].get("kat"):
            e["kat"] = _kat(projekt, e, sciana)
        e["x"], e["y"] = 0.0, 0.0
        od, do = _zajete(projekt, e)
        e["x"] = round(x - od, 1)
        x += do - od + ODSTEP


def _kat(projekt, e, sciana):
    d = projekt["definicje"][e["typ"]]
    if sciana:
        kat = kat_dla_sciany(d, _otwarte_boczne(projekt, e)[0]["id"], sciana, e["postawa"])
        if kat is not None:
            return kat
    od, do = _postac(projekt, e).baza()
    return 0 if do[0] - od[0] >= do[1] - od[1] else 90


def _zajete(projekt, e):
    """Zakres wzdłuż rury razem z przewodami i wtyczką włożoną w środku."""
    u = umiesc(projekt, {**e, "montaz": "dno"}, 0.0, _postac(projekt, e))
    od, do = obejmij(u.wewnetrzne())
    return od[0], do[0]


def _polowa_boku(projekt, e):
    od, do = obejmij(umiesc(projekt, {**e, "montaz": "dno"}, 0.0, _postac(projekt, e)).bryly)
    return max((do[0] - od[0]) / 2, OBOK_POLA)


def wolny_koniec(projekt, nowy):
    """Dekielek z mniejszą liczbą złączy; antena omija ten, w którym jest już inna antena."""
    def obciazenie(koniec):
        wynik = 0
        for e in projekt["elementy"]:
            if e is nowy:
                continue
            u = umiesc(projekt, {**e, "montaz": "dno"}, 0.0, _postac(projekt, e))
            for z in u.zlacza:
                if z.otwarte and z.sciana == koniec:
                    wynik += 10 if z.rodzaj == gniazdo_anteny.RODZAJ else 3 if not z.panelowe else 2
        return wynik
    return min(KONCE, key=obciazenie)


def dostaw(projekt, ident):
    """Nowy element: płytka staje na końcu rzędu, złącze w luźniejszym dekielku, przycisk na boku."""
    e = next(q for q in projekt["elementy"] if q["id"] == ident)
    d = projekt["definicje"][e["typ"]]
    if d.get("zlacza") and not na_szufladzie(d) and d["zlacza"][0]["rodzaj"] not in W_BIBLIOTECE_W_GORE:
        ustaw_w_scianie(e, d, wolny_koniec(projekt, e))
        return
    # Płytka ze złączem musi stać na końcu rzędu, a przycisk między płytkami, więc układamy całość.
    uloz(projekt)


def ustaw_ksztalt(projekt, ksztalt):
    """Zmienia kształt obudowy; płytki ustawiają się w rurze w jednym rzędzie, a w szafce i radiostacji na osobnych piętrach."""
    from . import uklad_pieter, uklad_radia      # te układy korzystają z tego modułu
    zlozone = {"szufladowa": uklad_pieter, "radiowa": uklad_radia}
    p = projekt["parametry"]
    if p["ksztalt"] == ksztalt:
        return
    poprzedni = p["ksztalt"]
    if poprzedni in zlozone:
        zlozone[poprzedni].wyjdz(projekt)
    p["ksztalt"] = ksztalt
    if ksztalt in zlozone:
        zlozone[ksztalt].wejdz(projekt)
        _zwin_rzad(projekt, poprzedni)
        return
    if ksztalt == "rurowa":
        uloz(projekt)
        return
    for e in projekt["elementy"]:
        if e["montaz"] == "spod":
            e["montaz"] = "dno"


def _zwin_rzad(projekt, poprzedni):
    """W rurze i w rozsuniętych szufladach wszystko stoi w jednym długim rzędzie; przeniesione tak dalej dałoby obudowę na metr."""
    from . import uklad_pieter, uklad_radia      # te układy korzystają z tego modułu
    p = projekt["parametry"]
    if p["ksztalt"] == "szufladowa" and poprzedni == "rurowa":
        uklad_pieter.rozloz(projekt)
    if p["ksztalt"] == "radiowa" and (p["radio_samouklad"] or poprzedni in ("rurowa", "szufladowa")):
        uklad_radia.uloz(projekt)


def uszczelnij(projekt, tak):
    """W rurze uszczelnienie to płaskie pierścienie pod dekielkami i uszczelki przy złączach; reszta profilu jej nie dotyczy."""
    projekt["parametry"].update(uszczelnienie=tak, uszczelki_zlaczy=tak, uszczelki_otworow=tak, uszczelki_pokrywy=tak)


def polozenie_na_planszy(projekt, plan, ident):
    """Współrzędne elementu takie, jakie widać na planszy; złącza na osi dekielka program ustawia sam, a w projekcie zostaje stary zapis."""
    e = next(q for q in projekt["elementy"] if q["id"] == ident)
    surowy = umiesc(projekt, {**e, "montaz": "dno"}, 0.0, _postac(projekt, e))
    v = [a - b for a, b in zip(plan.umieszczone[ident].uklad.przesuniecie, surowy.uklad.przesuniecie)]
    return e["x"] + v[0], e["y"] + v[1], e["z"] + v[2]
