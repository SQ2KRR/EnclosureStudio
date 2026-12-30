> Szczegółowy opis przeniesiony ze strony głównej 30.12.2026. Aktualną wersję i pobieranie podaje [strona projektu](../README.md).

# Generator Pudełek 3.1

## Poprawka 3.1 — 29.12.2026

Panel ustawień otwiera się w czytelnym rozmiarze i zachowuje poprawkę katalogu NodeMCU z 3.0. Silnik geometryczny bez zmian. Test Qt poza FreeCAD; brak pełnej próby GUI w FreeCAD 1.1.

**Publiczne wydanie 3.1 – do prób wydruku • 28 grudnia 2026 r.**

Dodatek do FreeCAD 1.1 i nowszych do projektowania obudów elektroniki do druku 3D. Działa offline. Dawniej Enclosure Studio.

![Prototyp TRAWIATOR RTK podczas próby terenowej](../grafiki/prototyp/proba_fix/01_zestaw_fix.webp)

[**Pobierz ZIP instalacyjny 3.1**](https://github.com/SQ2KRR/GeneratorPudelek/releases/tag/v3.1) · [Kod źródłowy ZIP](https://github.com/SQ2KRR/GeneratorPudelek/archive/refs/heads/main.zip) · [Instalacja](../INSTALACJA.md) · [Dokumentacja](../GeneratorPudelek/README.md) · [Ograniczenia](../GeneratorPudelek/dokumentacja/OGRANICZENIA.md)

## Nowości 3.0

- Kompaktowe dekielki na wkręty bez zwiększania średnicy korpusu: płaski, półkulisty, stożkowy oraz sondowy z regulowaną kieszenią czujnika.
- Komory bateryjne na 1–3 ogniwa 18650, 26650 lub AA/NiMH w szeregu, z korkiem gwintowanym albo bagnetowym, rowkiem O-ring i kanałami przewodów.
- Przykładowe ustawienia komór w katalogu `GeneratorPudelek/przyklady/komory`.
- [Instrukcja komór i dekielków](../GeneratorPudelek/dokumentacja/KOMORY_I_DEKIELKI.md).

## Możliwości

- Pudełka i obudowy rurowe z szufladą oraz dekielkami.
- Układ podzespołów ręczny i automatyczny, biblioteka elementów, własne płytki.
- Mocowania, złącza, otwory, uszczelki TPU, napisy i wzory powierzchni.
- Części przeznaczone do druku 3D i integracja z Generatorem Anten.

## Instalacja

Rozpakuj ZIP, zamknij FreeCAD i uruchom w katalogu rozpakowanego archiwum:

```bash
bash zainstaluj_linux.sh
```

W systemie Windows uruchom `zainstaluj_windows.bat`. Alternatywnie wykonaj makro `Zainstaluj.FCMacro`. Instalator zachowuje poprzednią wersję, migruje katalog dodatku i pozostawia własne dane użytkownika. Więcej szczegółów w [instrukcji instalacji](../INSTALACJA.md).

## Przykłady

W menu gotowych projektów dostępny jest przykład ESP32 z akumulatorem 18650. Wcześniej opublikowane [przykłady TRAWIATOR RTK](https://github.com/SQ2KRR/GeneratorPudelek/tree/14b0772a6911525732ed8f36fd8baec3a7f81ce6/EnclosureStudio) pozostają dostępne w historii projektu. Wersja publiczna 3.0 nie zawiera prywatnych zdjęć płytek ani nowych plików projektowych TRAWIATOR.

## Rzeczywisty prototyp stacji bazowej RTK — TRAWIATOR BS

Stacja bazowa (BS) z anteną QFH, obudową cylindryczną i wysuwaną płytą elektroniki, wykonana według wcześniejszego projektu. Zdjęcia z 28.12.2026 dokumentują fizyczne wykonanie, nie test szczelności ani parametrów RF. Jest to inna konstrukcja niż pokazany niżej odbiornik EA.

![Rozłożona stacja bazowa RTK: osłona, antena, korpus i elektronika](../grafiki/prototyp/bs/01_widok_rozstrzelony.webp)

**[Galeria montażu BS](../grafiki/prototyp/bs/README.md)** · [Generator Anten](https://github.com/SQ2KRR/GeneratorAnten)

### Uszczelnienia stacji BS — kolejny etap prac (29.12.2026)

![Rozłożona stacja bazowa z czterema pierścieniami uszczelniającymi](../grafiki/prototyp/bs/07_uszczelnienia_widok_rozstrzelony.webp)

Fotografia autora przedstawia przygotowanie kompletu uszczelek wargowych oraz części stacji przed montażem. **[Galeria uszczelnień](../grafiki/prototyp/bs/README.md#przygotowanie-uszczelnień--29122026)** · [Galeria wydruków dodatku Uszczelki](https://github.com/SQ2KRR/Uszczelki/tree/main/dokumentacja/obrazy/wydruki). Szczelność nie została potwierdzona.

## Próba terenowa — TRAWIATOR RTK

**26.12.2026 — działający złożony prototyp.** Odbiornik EA w obudowie wydrukowanej z projektu Enclosure Studio, z ramką wyświetlacza, uszczelką obwodową, złączem SMA i przewodem zasilającym przeprowadzonym przez dławik PG11. Z anteną QFH odbiornik uzyskał RTK FIX; na zdjęciach widać wskazania 1,6–2,4 cm i 38–40 satelitów.

| Zestaw — FIX, 1,6 cm | Widok przestrzenny — FIX, 2,4 cm |
|---|---|
| ![Antena QFH i odbiornik](../grafiki/prototyp/proba_fix/02_fix_16mm.webp) | ![Obudowa z anteną, dławikiem i przewodami](../grafiki/prototyp/proba_fix/03_widok_przestrzenny.webp) |

![Zbliżenie odbiornika EA — FIX, 2,2 cm](../grafiki/prototyp/proba_fix/04_wyswietlacz.webp)

Fotografie autora zostały wyłącznie wykadrowane i poddane niewielkiej korekcie kontrastu. Nie zmieniano tła, geometrii obudowy, anteny, przewodów ani wskazań wyświetlacza. Wartości w centymetrach to szacunki odbiornika, nie niezależny pomiar dokładności. Mokra powierzchnia nie potwierdza klasy szczelności IP.

*Actual test photographs: the assembled EA receiver achieved RTK FIX with a QFH antenna. Displayed values are receiver estimates; no independent accuracy or ingress protection rating has been established.*

## Montaż elektroniki i uszczelek — TRAWIATOR RTK

**26.12.2026 — aktualny etap prototypu:** w korpusie zamontowano elektronikę i wyświetlacz, ramkę z szybką oraz uszczelkę obwodową. Do wykonania pozostało uszczelnienie złącza SMA. Próby szczelności nie przeprowadzono.

![Zestaw elementów — widok prezentacyjny](../grafiki/prototyp/montaz/elementy_marmur.webp)

### Montaż / Assembly

![Elektronika, pokrywa i uszczelka](../grafiki/prototyp/montaz/04_obudowa_pokrywa_uszczelka.webp)

| Elementy obudowy | Ramka, uszczelka okna i szybka |
|---|---|
| ![Elementy obudowy](../grafiki/prototyp/montaz/01_elementy.webp) | ![Ramka, uszczelka okna i szybka](../grafiki/prototyp/montaz/02_ramka_uszczelka_szybka.webp) |

| Uszczelka obwodowa i elektronika | Gniazdo SMA do uszczelnienia |
|---|---|
| ![Uszczelka i elektronika](../grafiki/prototyp/montaz/05_uszczelka_i_elektronika.webp) | <img src="../grafiki/prototyp/montaz/06_gniazdo_sma.webp" width="360" alt="Gniazdo SMA bez uszczelki"> |

*Fotografie autora zostały jedynie wykadrowane. / Actual prototype photos, cropped only. No ingress protection rating has been established.*

## Od projektu do wydruku — TRAWIATOR RTK

Pierwszy fizyczny prototyp wykonany z projektu Enclosure Studio 0.5.0 (26.12.2026). Zdjęcia autora, jedynie wykadrowane; elementy nie zostały retuszowane.

![Korpus i pokrywa — rzeczywisty wydruk](../grafiki/prototyp/prototyp-korpus-i-pokrywa.webp)

*Rozłożona obudowa: mocowania płytek, rowek uszczelki, obwodowe pióro–wpust i dławik PG11.*

| Pokrywa i dławik | Wzmocnienia i faktura boczna |
|---|---|
| ![Widok z góry](../grafiki/prototyp/prototyp-widok-z-gory.webp) | ![Widok z boku](../grafiki/prototyp/prototyp-bok-i-faktury.webp) |

Wstępnie potwierdzono pasowanie dławika PG11, pokrywy i połączenia pióro–wpust. Na tym pierwszym etapie próby szczelności, montażu elektroniki i trwałości pozostawały otwarte; aktualny stan podano w sekcji powyżej.

*Actual FDM-printed prototype. PG11 gland, lid and tongue-and-groove fit confirmed preliminarily; sealing and durability have not been tested.*


## Stan wydania

Instalacja 2.0 była wcześniej potwierdzona. W 3.0 sprawdzono 18 konfiguracji komór i cztery profile kompaktowych dekielków na bryłach; 330 dotychczasowych testów regresji przeszło przed końcowymi zmianami, a po nich zaliczono testy ukierunkowane. Starszy test brył wywołał awarię jądra FreeCAD 1.0 także na oryginalnym 2.0. Pełny interfejs FreeCAD 1.1.3, wydruki, szczelność i trwałość nowych zamknięć nie zostały jeszcze sprawdzone. Bagnet bez dodatkowego zatrzasku; komora generowana w osobnym dokumencie CAD.

[Generator Anten](https://github.com/SQ2KRR/GeneratorAnten) · [Wzory Powierzchni](https://github.com/SQ2KRR/WzoryPowierzchni) · [Gwintownik](https://github.com/SQ2KRR/Gwintownik) · [Rysunek Techniczny](https://github.com/SQ2KRR/RysunekTechniczny)

Licencja: MIT.

Od 28 grudnia 2026 r. aktualny kod własny na gałęzi głównej ma licencję [MIT](../LICENSE). Historyczne paczki ZIP i wcześniejsze wydania zachowują pierwotne licencje. Biblioteki i zasoby zewnętrzne zachowują własne licencje. Czcionki IBM Plex i Saira Stencil One: SIL Open Font License 1.1.

## Poprawka stacji bazowej TRAWIATOR RTK (29.12.2026)

[Poprawione sanki NodeMCU – ZIP (FCStd, STL, 3MF)](../wydania/Stacja_BS_sanki_poprawka_2026-12-29.zip). Pomiar płytki: 25,6 × 48,3 mm; gniazdo: 26,0 × 48,7 mm. Pasowanie fizyczne oraz trwałość zatrzasków pozostają do sprawdzenia. Wymiary w katalogu podzespołów zostały już zaktualizowane.
