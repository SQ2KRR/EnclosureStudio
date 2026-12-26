# Enclosure Studio

<img src="EnclosureStudio/zasoby/ikony/obudowa.svg" width="100" align="right" alt="Enclosure Studio">

**FreeCAD workbench for designing electronics enclosures for 3D printing.**

![Enclosure Studio — obudowa TRAWIATOR RTK na ciemnym marmurze](grafiki/baner-enclosure-studio.webp)

*Grafika prezentacyjna opracowana na podstawie zdjęć prototypu / Presentation artwork based on actual prototype photographs.*

**0.5.1 — publiczna wersja testowa / public preview**

FreeCAD 1.1+ · Linux / Windows (testy w toku) · offline · LGPL-2.1-or-later

[**Pobierz / Download ZIP**](https://github.com/SQ2KRR/EnclosureStudio/archive/refs/tags/v0.5.1.zip) · [Instalacja](INSTALACJA.md) · [Instrukcja](EnclosureStudio/dokumentacja/INSTRUKCJA.pdf) · [Ograniczenia](EnclosureStudio/dokumentacja/OGRANICZENIA.md)

---

## Projektuj obudowy, nie tylko pudełka

Enclosure Studio pozwala rozmieścić rzeczywiste podzespoły elektroniczne i na ich podstawie wygenerować parametryczny korpus, pokrywę i elementy montażowe.

| Konstrukcja | Wyposażenie i wykończenie |
|---|---|
| Układ ręczny i automatyczny | Biblioteka ESP32, OLED, GNSS, złączy i przetwornic |
| Pokrywy na wkręty, zatrzaski i wsuwane | Otwory USB, SMA, dławiki PG i elementy sterujące |
| Mocowania płytek i wyświetlaczy | Siedem wzorów faktur i napisy |
| Uszczelki TPU, konstrukcja terenowa | Koszyki 18650, kontrola przewodów i kolizji |

**Eksport:** STEP (gładka bryła), STL, 3MF oraz DXF dla wzorników. Dodatek działa bez internetu i nie wymaga pozostałych dodatków Studio.

## Od projektu do wydruku — TRAWIATOR RTK

Pierwszy fizyczny prototyp wykonany z projektu Enclosure Studio 0.5.0 (26.12.2026). Zdjęcia autora, jedynie wykadrowane; elementy nie zostały retuszowane.

![Korpus i pokrywa — rzeczywisty wydruk](grafiki/prototyp/prototyp-korpus-i-pokrywa.webp)

*Rozłożona obudowa: mocowania płytek, rowek uszczelki, obwodowe pióro–wpust i dławik PG11.*

| Pokrywa i dławik | Wzmocnienia i faktura boczna |
|---|---|
| ![Widok z góry](grafiki/prototyp/prototyp-widok-z-gory.webp) | ![Widok z boku](grafiki/prototyp/prototyp-bok-i-faktury.webp) |

Wstępnie potwierdzono pasowanie dławika PG11, pokrywy i połączenia pióro–wpust. Próby szczelności, montażu elektroniki i trwałości pozostają otwarte.

*Actual FDM-printed prototype. PG11 gland, lid and tongue-and-groove fit confirmed preliminarily; sealing and durability have not been tested.*

## Instalacja — Linux

Rozpakuj ZIP, zamknij FreeCAD i otwórz terminal w katalogu zawierającym skrypt:

```bash
bash zainstaluj_linux.sh
```

Instalator korzysta z katalogu danych wskazanego przez FreeCAD i zachowuje poprzednią wersję. W [INSTALACJA.md](INSTALACJA.md) znajduje się też ręczna metoda dla Flatpaka 26.3. Jeżeli nie wykryje trybu tekstowego Flatpaka, otwórz `Zainstaluj.FCMacro` w FreeCAD i wykonaj makro. Następnie uruchom FreeCAD ponownie.

## Windows

Rozpakuj ZIP i uruchom `zainstaluj_windows.bat`. Alternatywnie użyj makra. Instalator Windows wymaga jeszcze próby na rzeczywistym systemie.

## Stan wydania

Wersja 0.5.1 zawiera instrukcję PDF (37 stron, wariant publiczny) oraz poprawki przekroju gwintu i interfejsu. W poprzedniej wersji 0.5.0 autor potwierdził na pierwszym wydruku pasowanie dławika PG11 oraz pokrywy i pióra–wpustu. Nie oznacza to potwierdzenia szczelności ani wszystkich wariantów. Załączony raport rozwojowy podaje wyniki testów na FreeCAD 1.1.3 i 26.3.0. Nie są to testy wydruku, szczelności ani certyfikacja. Wymiary szacunkowe podzespołów trzeba potwierdzić przed drukiem. W repozytorium pokazano wybrane fotografie prototypu za zgodą autora. Prywatne modele i pozostałe materiały nie są częścią wydania; biblioteka korzysta z rysunków zastępczych.

- [Stan projektu i testy](STAN_PROJEKTU.md)
- [Zmiany wersji 0.5.1](CHANGELOG.md)
- [Biblioteka podzespołów](EnclosureStudio/dokumentacja/BIBLIOTEKA.md)
- [Dokumentacja techniczna](EnclosureStudio/dokumentacja/DOKUMENTACJA_TECHNICZNA.md)

## English

Enclosure Studio is an offline FreeCAD workbench for creating 3D-printable electronics enclosures. Place components manually or automatically, generate the enclosure, lid, mounts, openings, textures and TPU seals, then export the parts. This is a public preview; the current interface and detailed documentation are in Polish. Hardware fit, sealing and Windows installation are not yet validated. Download and extract the ZIP, close FreeCAD, then run the Linux or Windows installer above.

## Studio family

[Surface Studio](https://github.com/SQ2KRR/SurfaceStudio) · [Thread Studio](https://github.com/SQ2KRR/ThreadStudio) · [TechDraw Studio](https://github.com/SQ2KRR/TechDrawStudio)

## Licencja / License

Kod: LGPL-2.1-or-later. Czcionki: SIL Open Font License 1.1; teksty licencji dołączono w katalogu czcionek.
