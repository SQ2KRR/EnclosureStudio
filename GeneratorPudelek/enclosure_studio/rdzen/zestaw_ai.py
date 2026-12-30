"""„Zestaw dla AI”: jeden tekst, po którym dowolne AI przygotuje poprawną kartę podzespołu.

Listy dozwolonych pól i wartości bierzemy z modułu `karta`, więc instrukcja
nie rozjedzie się z tym, co program naprawdę przyjmuje.
"""

import json

from . import karta
from enclosure_studio.jezyk import T


def _w(liczba, zrodlo="pomiar"):
    return {"wartosc": liczba, "zrodlo": zrodlo}


PRZYKLAD = {
    "format": karta.FORMAT, "wersja": karta.WERSJA, "nazwa": "Płytka przykładowa z USB-C", "skrot": "Przykład", "kategoria": "Mikrokontrolery",
    "opis": "Wymyślona płytka, która pokazuje wszystkie pola.",
    "plytka": {"dlugosc": _w(52.0), "szerokosc": _w(28.0), "grubosc": _w(1.6)}, "gora": _w(3.4), "dol": _w(8.6),
    "otwory": [{"x": _w(2.6, "zdjecie"), "y": _w(2.6, "zdjecie"), "srednica": _w(3.0)}, {"x": _w(49.4, "zdjecie"), "y": _w(25.4, "zdjecie"), "srednica": _w(3.0)}],
    "elementy": [{"nazwa": "moduł radiowy", "strona": "gora", "x": _w(26.0, "zdjecie"), "y": _w(5.0, "zdjecie"), "dlugosc": _w(18.0, "zdjecie"), "szerokosc": _w(18.0, "zdjecie"), "wysokosc": _w(3.4)}],
    "zlacza": [{"nazwa": "USB-C", "rodzaj": "usb_c", "krawedz": "lewa", "strona": "gora", "srodek": _w(14.0, "zdjecie"), "wystaje": _w(1.4)}],
    "przyciski": [{"nazwa": "BOOT", "x": _w(4.0, "zdjecie"), "y": _w(6.5, "zdjecie"), "wysokosc": _w(2.0)}],
    "diody": [{"nazwa": "PWR", "x": _w(22.0, "zdjecie"), "y": _w(9.0, "zdjecie"), "wysokosc": _w(0.8, "zalozenie")}],
    "wyprowadzenia": [{"nazwa": "GND", "strona": "dol", "x": _w(9.6, "zdjecie"), "y": _w(1.6, "zdjecie")}],
    "antena": {"x": _w(45.0, "zdjecie"), "y": _w(5.0, "zdjecie"), "dlugosc": _w(7.0, "zdjecie"), "szerokosc": _w(18.0, "zdjecie")},
    "zdjecia": {"gora": "przyklad_gora.jpg"}, "uwagi": ["Położenia otworów odczytane ze zdjęcia, do sprawdzenia suwmiarką."],
}

PYTANIA = (T("Długość i szerokość samej płytki, bez wystających gniazd"), T("Grubość laminatu"), T("Wysokość najwyższego elementu nad płytką"), T("Długość pinów albo lutów pod płytką"),
           T("O ile każde gniazdo wystaje poza krawędź płytki"), T("Średnica otworów montażowych"))


def tekst():
    pola = "\n".join(f"- `{lista}[]`: {', '.join(f'`{p}`' for p in opis)}. Wymagane: {', '.join(karta.WYMAGANE[lista])}." for lista, opis in karta._POLA.items())
    pytania = "\n".join(f"{i}. {p}?" for i, p in enumerate(PYTANIA, 1))
    return f"""# Zestaw dla AI: karta podzespołu do Generatora Pudełek

Twoje zadanie: na podstawie zdjęć i wymiarów podanych przez użytkownika przygotuj jeden plik JSON, tak zwaną kartę podzespołu. Program sprawdzi go i doda podzespół do biblioteki obudów drukowanych w 3D.

## Zasady, których nie wolno złamać

1. Odpowiedz samym plikiem JSON, w kodowaniu UTF-8, bez komentarzy i bez tekstu dookoła.
2. Wszystkie wymiary są w milimetrach. Ułamki zapisuj z kropką: `1.6`.
3. Każdy wymiar zapisz razem ze źródłem: `{{"wartosc": 28.0, "zrodlo": "pomiar"}}`.
   - `pomiar`: liczbę podał Ci użytkownik i to on ją zmierzył. Nigdy nie używaj tego źródła dla własnych odczytów.
   - `karta`: liczba pochodzi z karty katalogowej, którą naprawdę widzisz.
   - `zdjecie`: odczytałeś ją ze zdjęcia, znając skalę.
   - `zalozenie`: wszystko inne, także typowe wymiary „z pamięci”.
4. Nie znasz wymiaru? Wpisz `null` i zapytaj o niego. Nie zgaduj. Program sam pokaże użytkownikowi, czego brakuje.
5. Nie dodawaj pól, których nie ma na liście. Program odrzuci cały plik.

## O co zapytać użytkownika, zanim zaczniesz

{pytania}

Poproś też o zdjęcie z góry zrobione prosto, z daleka i z lekkim przybliżeniem, żeby płytka nie była wykrzywiona.

## Układ współrzędnych

Patrz na płytkę od strony elementów i obróć ją tak, żeby dłuższy bok leżał poziomo. Początek układu to lewy dolny róg laminatu. X biegnie w prawo, Y do góry. Element po spodniej stronie ma te same X i Y, jakby płytka była przezroczysta.

## Pola karty

- `format`: zawsze `"{karta.FORMAT}"`, `wersja`: `"{karta.WERSJA}"`.
- `nazwa`: pełna nazwa z wersją płytki. `skrot`: do 18 znaków. `opis`: jedno zdanie.
- `kategoria`: jedna z: {', '.join(karta.KATEGORIE)}.
- `plytka`: `dlugosc`, `szerokosc`, `grubosc` laminatu.
- `gora`: wysokość najwyższego elementu nad laminatem. `dol`: jak daleko sięgają piny i luty pod laminatem.
{pola}
- `ekran`: {', '.join(f'`{p}`' for p in karta._EKRAN)}. `x` i `y` to lewy dolny róg świecącego obrazu, `grubosc` to szkło nad laminatem. Pola `szklo_…` są nieobowiązkowe.
- `antena`: {', '.join(f'`{p}`' for p in karta._ANTENA)} anteny WiFi na laminacie. Program pilnuje, żeby obok niej nie było metalu.
- `zdjecia`: `gora` i `dol` z nazwami plików. Zdjęcie musi być przycięte dokładnie do krawędzi laminatu. Zdjęcie spodu odbij w poziomie.
- `uwagi`: lista zdań dla użytkownika.

## Dozwolone wartości

- `rodzaj` złącza: {', '.join(f'`{k}` ({n})' for k, n in karta.ZLACZA.items())}. Rodzaj `prostokatne` wymaga pól `szerokosc` i `wysokosc`, a `okragle` pola `srednica`.
- `krawedz`: {', '.join(f'`{k}`' for k in karta.KRAWEDZIE)}. `srodek` to odległość osi złącza od początku tej krawędzi: na krawędzi lewej i prawej liczona od dołu, na dolnej i górnej od lewej strony.
- `wystaje`: o ile czoło gniazda wystaje poza krawędź laminatu. Gniazdo cofnięte ma liczbę ujemną.
- `strona`: `gora` albo `dol`.

## Zanim odeślesz plik, sprawdź

- X biegnie wzdłuż boku podanego jako `dlugosc`, a Y wzdłuż `szerokosc`,
- każdy otwór, przycisk i dioda leżą na płytce,
- żadna liczba od Ciebie nie ma źródła `pomiar`,
- plik otwiera się jako poprawny JSON.

## Przykład kompletnej karty

```json
{json.dumps(PRZYKLAD, ensure_ascii=False, indent=2)}
```

Jeśli program odrzuci plik, użytkownik wklei Ci listę błędów. Popraw je wszystkie i odeślij cały plik.
"""
