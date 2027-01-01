"""Wymiary styku korpusu z pokrywą: szerokość brzegu, położenie rowka i wpustu.

Osobny moduł, bo tych samych liczb potrzebują jednocześnie wnętrze, plan,
generator brył i elementy biblioteki przykręcane do kołnierza.
"""

from . import dlawik, gniazdo_anteny, uszczelka
from enclosure_studio.jezyk import T

WPUST_GR = 1.2           # grzbiet na korpusie, który ustawia pokrywę i zasłania uszczelkę od środka
WPUST_WYS = 1.5
LUZ_WPUSTU = 0.25
PRZY_WPUSCIE = 0.6       # materiał pokrywy między rowkiem grzbietu a uszczelką
STYKI = {"listwa": T("Listwa pod pokrywą"), "wpust": T("Grzbiet i płaska pokrywa")}


PLASKI = "plaski"        # brzeg z samym rowkiem uszczelki; tylko tylny koniec radiostacji, bo profil stoi na nim w druku


def z_wpustem(p):
    """Czy pokrywa jest od spodu płaska; na korpusie stoi wtedy grzbiet albo, w styku PLASKI, nie ma niczego."""
    return p["uszczelnienie"] and p["styk_pokrywy"] in ("wpust", PLASKI)


def wys_grzbietu(p):
    return 0.0 if p["styk_pokrywy"] == PLASKI else WPUST_WYS


def z_listwa(p):
    """Czy pod uszczelnianą pokrywą wisi listwa usztywniająca, która zabiera miejsce we wnętrzu."""
    return p["uszczelnienie"] and p["styk_pokrywy"] != "wpust"


def rowek(p):
    return uszczelka.rowek(p["uszczelka_przekroj"], p["uszczelka_szer"], p["uszczelka_wys"], p["uszczelka_scisk"], p["uszczelka_wypelnienie_rowka"])


def os_rowka(p):
    """Odległość osi uszczelki od wewnętrznego lica ścianki."""
    r = rowek(p)
    if z_wpustem(p):
        return WPUST_GR + LUZ_WPUSTU + PRZY_WPUSCIE + r.szerokosc / 2
    return max(p["sciana"], r.szerokosc + 2 * p["rowek_brzeg"]) / 2


def pas(p):
    """Szerokość brzegu, na którym siada pokrywa; przy uszczelce poszerza się na zewnątrz w kołnierz."""
    if not p["uszczelnienie"]:
        return p["sciana"]
    if not z_wpustem(p):
        return max(p["sciana"], 2 * os_rowka(p))
    return max(p["sciana"], os_rowka(p) + rowek(p).szerokosc / 2 + p["rowek_brzeg"])


def lico_dlawika(p):
    return dlawik.lico(p, pas(p))


def wysokosc_zebra(p):
    """Żebro kończy się pod kołnierzem uszczelki, więc nie może wystawać przed niego."""
    return min(p["zebro_wys"], pas(p) - p["sciana"]) if p["uszczelnienie"] else p["zebro_wys"]


def wysieg_scianki(p):
    """O ile cokół i pełne żebra wystają przed ściankę."""
    return wysokosc_zebra(p) if p["cokol"] or p["zebra"] and p["zebra_pelne"] else 0.0


def wymiary_obudowy(p, montaz):
    """Wymiary, których podzespół z biblioteki nie zna, dopóki nie trafi do konkretnej obudowy."""
    return {"lico_dlawika": lico_dlawika(p), "lico_anteny": gniazdo_anteny.lico(p, pas(p), montaz),
            "dno_gr": p["dno"], "panel_gr": p["pokrywa"],
            "mufa_na_zewnatrz": 1.0 if gniazdo_anteny.na_zewnatrz(p, montaz) else 0.0}
