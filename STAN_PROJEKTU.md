# Stan projektu — 0.6.1 (26.12.2026)

Wersja publiczna przygotowana z przekazanej paczki. Skrypt publikacyjny wyklucza prywatne materiały, zdjęcia i związane z nimi testy. Na wyraźne wskazanie autora przywrócono dwa aktualne szablony TRAWIATOR EA i BS oraz przykładowy model FCStd EA; inne materiały pozostają wyłączone. Publiczna instrukcja PDF ma 40 stron. Pełny załączony PDF (42 strony) jest identyczny z instrukcją prywatną w ZIP; nie publikowano go.

- CRC ZIP poprawne; składnia 81 plików Python i makr w wariancie publicznym oraz Bash poprawna.
- Niezależne testy rdzenia pełnej paczki: **237/237 OK**.
- Dostarczony raport deklaruje również 94/94 testów brył, 71/71 okna, 40/40 macierzy mocowań i 27/27 macierzy krawędzi dla każdej z wersji FreeCAD 1.1.3 i 26.3.0; nie odtworzono ich niezależnie (środowisko kontrolne ma FreeCAD 1.0).
- Instalatory niezmienione względem 0.6.0; zachowano udokumentowaną ręczną instalację Flatpak 26.3 i poprawiono informację o schemacie projektu (5).
- Brak nowych prób fizycznych i deklaracji szczelności IP; wydanie rozwojowe.

## Historia 0.6.0

Wariant publiczny z dostarczonej paczki `EnclosureStudio(4).zip`, bez prywatnych modeli TRAWIATORA, zdjęć płytek, szablonów i testów zależnych od nich; instrukcja publiczna 40 stron. Zachowano poprawioną instrukcję instalacji z 0.5.1. Składnia 82 plików Python/makr poprawna, skrypty Bash poprawne. Niezależnie zaliczono 28/28 testów uszczelek na pełnym pakiecie. Raport dostarczony deklaruje 236/236 testów rdzenia, 94/94 prób brył, 67/67 okna, 40/40 macierzy mocowań i 27/27 macierzy krawędzi w FreeCAD 1.1.3 i 26.3.0. Nie powtarzano prób FreeCAD, GUI, Windows ani szczelności; poprawki 0.6.0 czekają na wydruk.

## Historia 0.5.1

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
