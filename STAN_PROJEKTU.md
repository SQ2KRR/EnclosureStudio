# Stan projektu — 0.5.1 (26.12.2026)

Wersja testowa z instrukcją PDF. Kontrola podczas publikacji: **208/208 testów rdzenia OK** (pełna przekazana paczka, Python, bez FreeCAD). Sprawdzono składnię Pythona i Bash. Dostarczony raport deklaruje także 83/83 testów brył, 59/59 testów okna, 40/40 macierzy mocowań, 27/27 macierzy krawędzi w każdej z wersji FreeCAD 1.1.3 i 26.3.0; nie powtórzono ich niezależnie.

W wersji 0.5.0 autor wykonał pierwszy wydruk, potwierdzając wstępnie pasowanie dławika PG11, pokrywy oraz pióra–wpustu. To nie jest próba szczelności ani test nowej wersji 0.5.1. Windows oraz automatyczne instalatory w rzeczywistym Flatpaku i AppImage nadal wymagają osobnych prób.

Prywatną instrukcję 38-stronicową i fotografie pominięto. Publiczny PDF 37 stron pochodzi z wariantu publicznego w paczce 0.5.1; poprawiono stronę instalacyjną, zachowując pozostałą treść.

## Próba terenowa złożonego prototypu — 26.12.2026

[Galeria rzeczywistych zdjęć](README.md#próba-terenowa--trawiator-rtk). Odbiornik EA w obudowie z projektu Enclosure Studio uzyskał RTK FIX z anteną QFH; ekran wskazywał między innymi 1,6 cm i 40 satelitów. Odczyty są estymatami odbiornika. Zdjęcia udostępniono za zgodą autora po kadrowaniu i korekcie kontrastu. Nie wykonano niezależnego pomiaru dokładności ani próby szczelności. Nie zmieniano kodu wydania 0.5.1.

## Historia 0.5.0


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
