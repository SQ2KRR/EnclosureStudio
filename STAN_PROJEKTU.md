# Stan projektu — 0.5.0 (26.12.2026)

Pierwsze publiczne wydanie testowe. Program i instalatory pochodzą z przekazanej paczki 0.5.0. Prywatne zdjęcia, modele i szablony wyłączono zgodnie z przygotowanym skryptem publikacyjnym.

## Testy z raportu rozwojowego

W Ubuntu 24.04, z FreeCAD z conda-forge, raport paczki podaje następujące wyniki dla każdej z wersji FreeCAD 1.1.3 i 26.3.0:

| Zestaw | Wynik |
|---|---:|
| Rdzeń i konstrukcja | 207/207 |
| Bryły i siatki | 83/83 |
| Okno | 56/56 |
| Macierz mocowań | 40/40 |
| Macierz krawędzi | 27/27 |

Dodatkowo raport odnotowuje 120 losowych zestawów układu automatycznego bez błędów w pierwszej propozycji oraz próbę utworzenia obudowy od zera w wariancie publicznym bez zdjęć. To wyniki dostarczone z pierwotną paczką, nie deklaracja ponownego wykonania wszystkich testów podczas publikacji.

## Do wykonania

- Próba wydruku i rzeczywistego montażu, dopasowanie luzów.
- Test szczelności pustej obudowy; bez deklaracji stopnia IP.
- Weryfikacja instalatora na Windows, rzeczywistym Flatpaku i AppImage.
- Instrukcja PDF, kreator pierwszej obudowy i angielski interfejs.
- Publikacja w menedżerze dodatków FreeCAD po ustaleniu zgodności.

Szczegóły: [ograniczenia](EnclosureStudio/dokumentacja/OGRANICZENIA.md).

## Kontrola podczas publikacji

Ponownie wykonano 207 testów rdzenia, konstrukcji, faktur, świateł i stylu terenowego na pełnej przekazanej paczce (Python, bez FreeCAD): **207/207 OK**. Wariant publiczny przeszedł kompilację składniową wszystkich plików Python i kontrolę składni skryptów Bash. Nie powtarzano testów brył, interfejsu ani wydruków. W kodzie nie zmieniono logiki; usunięto jedynie imię z komentarza.
