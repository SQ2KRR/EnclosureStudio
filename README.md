# Enclosure Studio

<img src="EnclosureStudio/zasoby/ikony/obudowa.svg" width="100" align="right" alt="Enclosure Studio">

**FreeCAD workbench for designing electronics enclosures for 3D printing.**

![Enclosure Studio — działający prototyp TRAWIATOR RTK podczas próby terenowej](grafiki/prototyp/proba_fix/01_zestaw_fix.webp)

*Rzeczywista fotografia autora: złożony odbiornik EA, antena QFH, stan RTK FIX. Jedynie kadrowanie i delikatna korekta kontrastu. / Actual working prototype, cropped and contrast-adjusted only.*

**0.6.1 — publiczna wersja testowa / public preview**

FreeCAD 1.1+ · Linux / Windows (testy w toku) · offline · LGPL-2.1-or-later

[**Pobierz / Download ZIP**](https://github.com/SQ2KRR/EnclosureStudio/archive/refs/heads/main.zip) · [Instalacja](INSTALACJA.md) · [Instrukcja](EnclosureStudio/dokumentacja/INSTRUKCJA.pdf) · [Ograniczenia](EnclosureStudio/dokumentacja/OGRANICZENIA.md)

---

## Nowości w 0.6.1 / What's new

- Osobne okna z czytelnymi przyczynami nieudanego otwierania i zapisywania projektów JSON i FCStd.
- Informacja o wymaganej wersji dodatku przy niezgodnym schemacie projektu.
- Osiem ostatnich projektów w menu Projekt i zapamiętywanie katalogów projektu oraz eksportu uszczelek.
- Zaktualizowana instrukcja PDF.

## Nowości w 0.6.0

- Generator uszczelek złączy panelowych: SMA, RP-SMA, BNC, N, GX, M oraz własne wymiary.
- Wnęka i pierścień TPU przy gnieździe SMA; pogrubianie uszczelek bez zmiany już wydrukowanego rowka.
- Automatyczne ustawienie USB płytki na osi dławika, kontrola współosiowości.
- Poprawki pokrywy, położenia zaślepionego gniazda i okien dialogowych.

Poprawki wynikają z rzeczywistego montażu wcześniejszego prototypu. Wersja 0.6.0 wymaga jeszcze wydruku kontrolnego i próby szczelności.

## Projektuj obudowy, nie tylko pudełka

Enclosure Studio pozwala rozmieścić rzeczywiste podzespoły elektroniczne i na ich podstawie wygenerować parametryczny korpus, pokrywę i elementy montażowe.

| Konstrukcja | Wyposażenie i wykończenie |
|---|---|
| Układ ręczny i automatyczny | Biblioteka ESP32, OLED, GNSS, złączy i przetwornic |
| Pokrywy na wkręty, zatrzaski i wsuwane | Otwory USB, SMA, dławiki PG i elementy sterujące |
| Mocowania płytek i wyświetlaczy | Siedem wzorów faktur i napisy |
| Uszczelki TPU, konstrukcja terenowa | Koszyki 18650, kontrola przewodów i kolizji |

**Eksport:** STEP (gładka bryła), STL, 3MF oraz DXF dla wzorników. Dodatek działa bez internetu i nie wymaga pozostałych dodatków Studio.

## Przykładowe projekty TRAWIATOR RTK / Example projects

Dwa edytowalne projekty obudów pochodzące z paczki 0.6.1 (schemat 5), udostępnione za zgodą autora. Po zainstalowaniu dodatku są dostępne jako gotowe projekty w menu Enclosure Studio.

- [Odbiornik terenowy EA — projekt JSON](EnclosureStudio/szablony/trawiator_rtk_terenowy.json): OLED, ESP32-S3, LC29H-EA, dławik PG11 i pierścień SMA.
- [Stacja bazowa BS — projekt JSON](EnclosureStudio/szablony/trawiator_rtk_baza.json): ESP32-S3, LC29H-BS, dławik PG11, bez wyświetlacza.
- [Odbiornik terenowy — model FreeCAD FCStd](EnclosureStudio/przyklady/TRAWIATOR_RTK_terenowy.FCStd): gotowa geometria przykładowego projektu.

Modele są przykładami rozwojowymi, a nie dokładną kopią pierwszego fizycznego wydruku autora. Przed drukiem potwierdź wymiary, pasowanie i szczelność. Zdjęcia podzespołów z pełnej prywatnej paczki nie są publikowane.

## Próba terenowa — TRAWIATOR RTK

**26.12.2026 — działający złożony prototyp.** Odbiornik EA w obudowie wydrukowanej z projektu Enclosure Studio, z ramką wyświetlacza, uszczelką obwodową, złączem SMA i przewodem zasilającym przeprowadzonym przez dławik PG11. Z anteną QFH odbiornik uzyskał RTK FIX; na zdjęciach widać wskazania 1,6–2,4 cm i 38–40 satelitów.

| Zestaw — FIX, 1,6 cm | Widok przestrzenny — FIX, 2,4 cm |
|---|---|
| ![Antena QFH i odbiornik](grafiki/prototyp/proba_fix/02_fix_16mm.webp) | ![Obudowa z anteną, dławikiem i przewodami](grafiki/prototyp/proba_fix/03_widok_przestrzenny.webp) |

![Zbliżenie odbiornika EA — FIX, 2,2 cm](grafiki/prototyp/proba_fix/04_wyswietlacz.webp)

Fotografie autora zostały wyłącznie wykadrowane i poddane niewielkiej korekcie kontrastu. Nie zmieniano tła, geometrii obudowy, anteny, przewodów ani wskazań wyświetlacza. Wartości w centymetrach to szacunki odbiornika, nie niezależny pomiar dokładności. Mokra powierzchnia nie potwierdza klasy szczelności IP.

*Actual test photographs: the assembled EA receiver achieved RTK FIX with a QFH antenna. Displayed values are receiver estimates; no independent accuracy or ingress protection rating has been established.*

## Montaż elektroniki i uszczelek — TRAWIATOR RTK

**26.12.2026 — aktualny etap prototypu:** w korpusie zamontowano elektronikę i wyświetlacz, ramkę z szybką oraz uszczelkę obwodową. Do wykonania pozostało uszczelnienie złącza SMA. Próby szczelności nie przeprowadzono.

![Zestaw elementów na ciemnym marmurze](grafiki/prototyp/montaz/elementy_marmur.webp)

*Grafika prezentacyjna opracowana generatywnie na podstawie fotografii części; nie jest fotografią dokumentacyjną.*

### Rzeczywiste fotografie montażu / Actual assembly photographs

![Elektronika, pokrywa i uszczelka](grafiki/prototyp/montaz/04_obudowa_pokrywa_uszczelka.webp)

| Elementy obudowy | Ramka, uszczelka okna i szybka |
|---|---|
| ![Elementy obudowy](grafiki/prototyp/montaz/01_elementy.webp) | ![Ramka, uszczelka okna i szybka](grafiki/prototyp/montaz/02_ramka_uszczelka_szybka.webp) |

| Uszczelka obwodowa i elektronika | Gniazdo SMA do uszczelnienia |
|---|---|
| ![Uszczelka i elektronika](grafiki/prototyp/montaz/05_uszczelka_i_elektronika.webp) | <img src="grafiki/prototyp/montaz/06_gniazdo_sma.webp" width="360" alt="Gniazdo SMA bez uszczelki"> |

*Fotografie autora zostały jedynie wykadrowane. / Actual prototype photos, cropped only. No ingress protection rating has been established.*

## Od projektu do wydruku — TRAWIATOR RTK

Pierwszy fizyczny prototyp wykonany z projektu Enclosure Studio 0.5.0 (26.12.2026). Zdjęcia autora, jedynie wykadrowane; elementy nie zostały retuszowane.

![Korpus i pokrywa — rzeczywisty wydruk](grafiki/prototyp/prototyp-korpus-i-pokrywa.webp)

*Rozłożona obudowa: mocowania płytek, rowek uszczelki, obwodowe pióro–wpust i dławik PG11.*

| Pokrywa i dławik | Wzmocnienia i faktura boczna |
|---|---|
| ![Widok z góry](grafiki/prototyp/prototyp-widok-z-gory.webp) | ![Widok z boku](grafiki/prototyp/prototyp-bok-i-faktury.webp) |

Wstępnie potwierdzono pasowanie dławika PG11, pokrywy i połączenia pióro–wpust. Na tym pierwszym etapie próby szczelności, montażu elektroniki i trwałości pozostawały otwarte; aktualny stan podano w sekcji powyżej.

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

Wersja 0.6.1 zawiera aktualną instrukcję PDF (40 stron, wariant publiczny). Podczas publikacji niezależnie zaliczono 237/237 testów rdzenia na pełnej przekazanej paczce oraz sprawdzono składnię 81 plików Python i makr w wariancie publicznym. Raport dostarczony z paczką deklaruje 237/237 testów rdzenia, 94/94 prób brył, 71/71 testów okna, 40/40 macierzy mocowań i 27/27 macierzy krawędzi w FreeCAD 1.1.3 i 26.3.0. Nie powtarzano testów brył i GUI w tych wersjach FreeCAD ani prób Windows i szczelności. Wymiary szacunkowe podzespołów trzeba potwierdzić przed drukiem. W repozytorium pokazano wybrane fotografie prototypu za zgodą autora. Za zgodą autora dołączono aktualne modele przykładowe TRAWIATOR EA i BS. Pozostałe prywatne materiały nie są częścią wydania; biblioteka korzysta z rysunków zastępczych.

- [Stan projektu i testy](STAN_PROJEKTU.md)
- [Zmiany wersji 0.6.1](CHANGELOG.md)
- [Biblioteka podzespołów](EnclosureStudio/dokumentacja/BIBLIOTEKA.md)
- [Dokumentacja techniczna](EnclosureStudio/dokumentacja/DOKUMENTACJA_TECHNICZNA.md)

## English

Enclosure Studio is an offline FreeCAD workbench for creating 3D-printable electronics enclosures. Place components manually or automatically, generate the enclosure, lid, mounts, openings, textures and TPU seals, then export the parts. This is a public preview; the current interface and detailed documentation are in Polish. Version 0.6.1 improves project opening and saving, reports compatibility errors, remembers recent projects and folders, and updates the manual. Version 0.6.0 added panel-connector gaskets, TPU gasket adjustments, and USB-to-cable-gland alignment. The earlier enclosure has been physically assembled; the new seals, ingress protection and Windows installation are still unverified. Download and extract the ZIP, close FreeCAD, then run the Linux or Windows installer above.

## Studio family

[Antenna Studio](https://github.com/SQ2KRR/AntennaStudio) · [Surface Studio](https://github.com/SQ2KRR/SurfaceStudio) · [Thread Studio](https://github.com/SQ2KRR/ThreadStudio) · [TechDraw Studio](https://github.com/SQ2KRR/TechDrawStudio)

## Licencja / License

Kod: LGPL-2.1-or-later. Czcionki: SIL Open Font License 1.1; teksty licencji dołączono w katalogu czcionek.
