"""Tył płaskiej radiostacji: po jednej stronie akumulator, po drugiej skrzynka na złącza i radiator.

Profil ma wtedy pełną tylną ścianę. Od środka przykręca się do niej komorę
akumulatora i skrzynkę tylną. Razem mają ten sam obrys co profil, więc
akumulator kończy się równo z bokiem, z górą i z tyłem radiostacji.

Skrzynka jest zwykłym pudełkiem, a jej pokrywą panel tylny. Dlatego gniazda,
uszczelki i śruby liczy ten sam kod co wszędzie.
"""

from dataclasses import dataclass, field

from . import akumulator as aku, pietra
from .ksztalty import DODAJ, OTWOR, pudlo, walec
from .przestrzen import SCIANY, SWIAT, Uklad, pudlo_swiata, wektorowy, zderzenie
from .umieszczenie import umiesc
from enclosure_studio.jezyk import T

SKRZYNKA, USZCZELKA = "skrzynka_tylna", "uszczelka_skrzynki"
STRONY = {"x-": T("Z lewej"), "x+": T("Z prawej")}
SCIANA_TYLU = pietra.SCIANA_TYLU
ZAPAS_ZA_SCIANA = 13.0           # przewód skręca za ścianą, a pod nim są jeszcze łby śrub
SZCZELINA = 0.4                  # między komorą a skrzynką
NAJWEZSZA_SKRZYNKA = 62.0
R_SLUPKA, WYS_SLUPKA = 4.2, 6.5  # słupki w skrzynce, w które wchodzą śruby ze środka profilu
OD_BRZEGU = 5.5                  # oś śruby od ścianki wnętrza
OBOK_OKNA = 6.0                  # między oknem a osią słupka zostaje miejsce na rowek uszczelki
OPIS_SCIANY, OPIS_OKNA, OPIS_SRUBY = T("tylna ściana profilu"), T("okno skrzynki tylnej"), T("otwór śruby skrzynki tylnej")
NA_PLASKO = Uklad(((1, 0, 0), (0, 0, -1), (0, 1, 0)))      # x w prawo, y do góry, z ku przodowi radiostacji


@dataclass
class Plecy:
    """Wymiary tyłu; położenia znane są dopiero po ustaleniu wielkości profilu."""

    element: dict
    d: dict                      # wymiary akumulatora
    strona: str                  # z której strony siedzi i z której się go wkłada
    dlugosc: float               # komory, wzdłuż szerokości radiostacji
    glebokosc: float             # o tyle komora i skrzynka wystają za ścianę profilu
    wysokosc: float              # najmniejsza wysokość profilu z zewnątrz
    scianka: float = 3.0         # skrzynki; z uszczelką jest grubsza niż ścianka profilu
    komora: object = None
    skrzynka: tuple = (0.0, 0.0)      # (x0, x1) z zewnątrz
    okno: tuple = ()                  # (x0, z0, x1, z1)
    sruby: list = field(default_factory=list)


def policz(projekt):
    """Plecy albo None, gdy w radiostacji nie ma akumulatora."""
    if not pietra.z_plecami(projekt):
        return None
    e = pietra.elementy(projekt, pietra.PLECY)[0]
    u = umiesc(projekt, e)
    d = {**u.postac.w}
    proba = aku.Komora(e["id"], d, SWIAT, 0.0, 0.0)
    strona = aku.zlacze(u).sciana
    return Plecy(e, d, strona if strona in STRONY else "x-", d["tyl_od_czola"] + aku.ZA_CZUBKIEM - d["dl_wsuniecia"], proba.glebokosc, d["korpus_szer"] + 2 * (aku.LUZ_OBOK + aku.POLICZEK),
                 pietra.parametry(projekt, "tyl")["sciana"])


def zajete_na_szerokosc(plecy):
    return plecy.dlugosc + SZCZELINA


def glebokosc_skrzynki(plecy, p):
    """Wnętrze skrzynki, od jej dna do panelu tylnego."""
    return plecy.glebokosc - pietra.DNO_SKRZYNKI - gr_panelu(p)


def gr_panelu(p):
    return min(p["radio_panel_tyl"], pietra.PANEL_SKRZYNKI)


def ustaw(plecy, wym):
    """Ustala położenie komory i skrzynki, gdy profil ma już swoją wielkość."""
    s, lewa = wym.scianka, plecy.strona == "x-"
    zajete = zajete_na_szerokosc(plecy)
    plecy.skrzynka = (-s + zajete, wym.w + s) if lewa else (-s, wym.w + s - zajete)
    os, gora = SCIANY[plecy.strona], (0.0, -1.0, 0.0)
    bok = wektorowy(os, gora)
    k = plecy.komora = aku.Komora(plecy.element["id"], plecy.d, SWIAT, plecy.dlugosc, wym.h / 2 + s, dno=SCIANA_TYLU)
    x = plecy.d["tyl_od_czola"] - s if lewa else wym.w + s - plecy.d["tyl_od_czola"]
    k.uklad = Uklad(tuple((bok[n], os[n], gora[n]) for n in range(3)), (x, wym.dl + SCIANA_TYLU + k.wierzch, wym.h / 2))


def tyl(wym):
    """Współrzędna y najdalszej płaszczyzny radiostacji."""
    return wym.dl + SCIANA_TYLU + wym.plecy.glebokosc


def uklad_panelu(wym, w):
    """Ze współrzędnych skrzynki, której pokrywą jest panel tylny, do radiostacji."""
    x1 = wym.plecy.skrzynka[1] - wym.plecy.scianka
    return Uklad(((-1, 0, 0), (0, 0, 1), (0, 1, 0)), (x1, tyl(wym) - gr_panelu(wym.p), wym.plecy.scianka - wym.scianka)).zloz(Uklad(przesuniecie=(-w.x0, -w.y0, -w.h)))


def dodaj_do_planu(plan, wym):
    """Ściana, okna na przewody i śruby; wszystko, co wycina się w profilu, trafia do jego kształtów."""
    q, k, s = wym.plecy, wym.plecy.komora, wym.scianka
    plan.komora = k
    plan.ksztalty.append(pudlo("korpus", DODAJ, -s, -s, wym.w + s, wym.h + s, -wym.dl - SCIANA_TYLU, -wym.dl, NA_PLASKO, OPIS_SCIANY, r=pietra.naroze(plan.p)))
    zajete = _przy_scianie(plan, wym)
    nad_oknem = _przewody(k)
    wkret = plan.projekt["wkrety"][aku.SRUBA]
    r = wkret["srednica_lba"] / 2 + aku.ODSTEP_LBA
    bok = wym.przy_boku + max(wym.lewo, wym.prawo)

    def wolne(x, y):
        a = k.uklad.punkt((x, y, k.wierzch + k.dno))
        leb = pudlo_swiata((a[0] - r, wym.dl - wkret["wysokosc_lba"] - 0.3, a[2] - r), (a[0] + r, wym.dl - 0.05, a[2] + r))
        return not any(zderzenie(leb, b) for b in (*zajete, nad_oknem))

    y1 = k.d["tyl_od_czola"] - s
    k.sruby = aku.rozstaw_sruby(k, (y1 + s - k.dlugosc + aku.BRZEG_SRUBY + 2.0, y1 - bok - r, wym.h / 2 - r), wolne)
    przelot = wkret["przelot"] / 2
    for x, y in k.sruby:
        a = k.uklad.punkt((x, y, 0.0))
        plan.ksztalty.append(walec("korpus", OTWOR, a[0], a[2], przelot, -wym.dl - SCIANA_TYLU - 1.0, -wym.dl + 1.0, NA_PLASKO, T("otwór śruby komory"), k.element))
    a, b = (k.uklad.punkt((x, y, 0.0)) for x, y in (aku.okno(k)[:2], aku.okno(k)[2:]))
    x0, x1, z0, z1 = *sorted((a[0], b[0])), *sorted((a[2], b[2]))
    plan.ksztalty.append(pudlo("korpus", OTWOR, x0, z0, x1, z1, -wym.dl - SCIANA_TYLU - 1.0, -wym.dl + 1.0, NA_PLASKO, T("okno przewodów akumulatora"), k.element))
    _skrzynka(plan, wym, q, zajete, r, przelot)
    plan.wkrety_szuflady += [wkret] * len(q.sruby)
    plan.uwagi += _uwagi(plan, wym, q)


def _przewody(k):
    x0, y0, x1, y1 = aku.okno(k)
    z = k.wierzch + k.dno
    a, b = k.uklad.punkt((x0, y0, z)), k.uklad.punkt((x1, y1, z + aku.WYS_PRZEWODOW))
    return pudlo_swiata([min(v) for v in zip(a, b)], [max(v) for v in zip(a, b)], T("przewody akumulatora"), "przewody", k.element)


def _przy_scianie(plan, wym):
    """Głośnik albo gniazdo na boku profilu, które sięga aż do tylnej ściany."""
    return [b for u in plan.umieszczone.values() if u.id != wym.plecy.element["id"] for b in u.sztywne() if b.gora[1] > wym.dl - 6.0 and b.dol[1] < wym.dl]


def _skrzynka(plan, wym, q, zajete, r, przelot):
    """Okno między profilem a skrzynką i śruby dookoła niego."""
    x0, x1 = q.skrzynka[0] + q.scianka, q.skrzynka[1] - q.scianka
    brzeg = OD_BRZEGU + q.scianka - wym.scianka
    # Przy boku profilu są szyny szuflad, więc śruby odsuwają się od niego dalej niż od strony komory.
    bok = max(wym.przy_boku + max(wym.lewo, wym.prawo) + r - q.scianka + wym.scianka, OD_BRZEGU)
    od, do = (x0 + OD_BRZEGU, x1 - bok) if q.strona == "x-" else (x0 + bok, x1 - OD_BRZEGU)
    osie_x = (od, (od + do) / 2, do) if do - od > 30.0 else (od, do)
    for z in (brzeg, wym.h - brzeg):
        for x in osie_x:
            leb = pudlo_swiata((x - r, wym.dl - 3.0, z - r), (x + r, wym.dl - 0.05, z + r))
            if not any(zderzenie(leb, b) for b in zajete):
                q.sruby.append((x, z))
    m = R_SLUPKA + OBOK_OKNA
    q.okno = (od, brzeg + m, do, wym.h - brzeg - m)
    lico = -wym.dl - SCIANA_TYLU
    a, b, c, d = q.okno
    plan.ksztalty.append(pudlo("korpus", OTWOR, a, b, c, d, lico - 1.0, -wym.dl + 1.0, NA_PLASKO, OPIS_OKNA, r=4.0))
    plan.ksztalty += [walec("korpus", OTWOR, x, z, przelot, lico - 1.0, -wym.dl + 1.0, NA_PLASKO, OPIS_SRUBY) for x, z in q.sruby]


def _uwagi(plan, wym, q):
    s, ident = q.scianka, q.element["id"]
    if len(pietra.elementy(plan.projekt, pietra.PLECY)) > 1:
        yield "blad", ident, T("obudowa może mieć tylko jeden akumulator na plecach; usuń pozostałe")
    if len(q.komora.sruby) < 6:
        yield "blad", ident, T("na tylnej ścianie jest miejsce tylko na {0} z co najmniej 6 śrub komory; poszerz radiostację").format(len(q.komora.sruby))
    if len(q.sruby) < 4:
        yield "blad", ident, T("skrzynkę tylną trzymają tylko {0} śruby; poszerz radiostację").format(len(q.sruby))
    w = wym.panele["tyl"].plan.wnetrze
    x0, x1 = q.skrzynka
    if w.x1 - w.x0 + 2 * s > x1 - x0 + 0.1:
        yield "blad", ident, T("złącza nie mieszczą się na panelu tylnym obok akumulatora; poszerz radiostację o {0:.0f} mm").format(w.x1 - w.x0 + 2 * s - x1 + x0 + 1)
    if w.h > glebokosc_skrzynki(q, plan.p) + 0.1:
        yield "blad", ident, T("element na panelu tylnym jest głębszy niż skrzynka obok akumulatora; wybierz płytszy")
    if plan.p["radio_podpora"] not in ("klejone", "brak"):
        yield "blad", ident, T("z akumulatorem z tyłu radiostacja stoi na samoprzylepnych nóżkach; wybierz je w polu „Pod spodem”")
    if plan.p["uszczelnienie"]:
        yield "informacja", ident, T("szczelność komory zależy od dwóch uszczelek TPU i od zalania wsuwek silikonem")
        yield "informacja", ident, T("śruby panelu tylnego siedzą za uszczelką, więc pod ich łby daj podkładki gumowe M3")
    yield "ostrzezenie", ident, aku.ostrzezenie_o_zabezpieczeniu()


# ------------------------------------------------------------------ nóżki pod wystającym tyłem

def miejsca_nozek(wym, r):
    """[(część, x, y)]: druga para stoi pod komorą i skrzynką, bo za profilem wisi cały akumulator."""
    q = wym.plecy
    y = tyl(wym) - r - 5.0      # przed szczeliną panelu tylnego
    przy_komorze = aku.DL_CHWYTU + r + 5.0      # dalej niż wycięcie na palce
    przy_skrzynce = max(15.0, r + 1.0 - wym.scianka)      # podstawa stożka nie może wyjść za bok
    if q.strona == "x-":
        return [("komora_aku", -wym.scianka + przy_komorze, y), (SKRZYNKA, wym.w - przy_skrzynce, y)]
    return [(SKRZYNKA, przy_skrzynce, y), ("komora_aku", wym.w + wym.scianka - przy_komorze, y)]
