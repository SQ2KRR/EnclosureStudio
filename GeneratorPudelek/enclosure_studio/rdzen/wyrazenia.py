"""Bezpieczne obliczanie wyrażeń wymiarowych z plików biblioteki.

Biblioteka jest zwykłym JSON-em, który można dostać od kogoś innego,
dlatego wyrażenia nigdy nie trafiają do eval().
"""

import ast
import operator
from enclosure_studio.jezyk import T

DZIALANIA = {
    ast.Add: operator.add, ast.Sub: operator.sub,
    ast.Mult: operator.mul, ast.Div: operator.truediv,
}
FUNKCJE = {"min": min, "max": max, "abs": abs}


class BrakWymiaru(ValueError):
    """Wyrażenie odwołuje się do wymiaru, którego nikt jeszcze nie podał."""

    def __init__(self, nazwa):
        super().__init__(T("brak wymiaru „{0}”").format(nazwa))
        self.nazwa = nazwa


def oblicz(wyrazenie, wymiary):
    if isinstance(wyrazenie, (int, float)):
        return float(wyrazenie)
    drzewo = ast.parse(str(wyrazenie), mode="eval").body
    return float(_wezel(drzewo, wymiary))


def _wezel(w, wymiary):
    if isinstance(w, ast.Constant) and isinstance(w.value, (int, float)):
        return w.value
    if isinstance(w, ast.Name):
        return _wymiar(w.id, wymiary)
    if isinstance(w, ast.BinOp) and type(w.op) in DZIALANIA:
        return DZIALANIA[type(w.op)](_wezel(w.left, wymiary), _wezel(w.right, wymiary))
    if isinstance(w, ast.UnaryOp) and isinstance(w.op, (ast.USub, ast.UAdd)):
        wartosc = _wezel(w.operand, wymiary)
        return -wartosc if isinstance(w.op, ast.USub) else wartosc
    if isinstance(w, ast.Call) and isinstance(w.func, ast.Name) and w.func.id in FUNKCJE:
        return FUNKCJE[w.func.id](*(_wezel(a, wymiary) for a in w.args))
    raise ValueError(T("niedozwolone wyrażenie wymiarowe"))


def _wymiar(nazwa, wymiary):
    if nazwa not in wymiary:
        raise ValueError(T("nieznany wymiar „{0}”").format(nazwa))
    if wymiary[nazwa] is None:
        raise BrakWymiaru(nazwa)
    return wymiary[nazwa]


def nazwy(wyrazenie):
    """Zbiór wymiarów użytych w wyrażeniu."""
    if isinstance(wyrazenie, (int, float)):
        return set()
    drzewo = ast.parse(str(wyrazenie), mode="eval")
    return {w.id for w in ast.walk(drzewo) if isinstance(w, ast.Name)} - set(FUNKCJE)
