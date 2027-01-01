# Własne podzespoły

## Trzy sposoby bez pisania pliku

1. **Nowy ze zdjęcia…** Wczytaj zdjęcie płytki, przeciągnij znaczniki na jej rogi, wpisz zmierzoną długość i naciśnij **Prostuj zdjęcie**. Potem klikaj otwory, złącza, przyciski i diody. Po prawej widać, czego jeszcze brakuje.
2. **Więcej sposobów → Zestaw dla AI…** Skopiuj zestaw do dowolnego AI, dołącz zdjęcie i wymiary. Odpowiedź zapisz jako plik `.json` w obserwowanym katalogu. Program ją sprawdzi i zapyta, czy dodać.
3. **Więcej sposobów → Z samych wymiarów…** Prosta płytka z czterema otworami.

Podzespoły trafiają do katalogu danych FreeCAD, do `EnclosureStudio/biblioteka/`. Aktualizacja dodatku ich nie rusza. Prawy przycisk na podzespole zapisuje go jako paczkę ZIP.

Karta podzespołu to prosty format z samymi wymiarami. Jego pola opisuje zestaw dla AI. Paczka ZIP zawiera karty albo pełne wpisy JSON, zdjęcia JPG lub PNG i nieobowiązkowy plik `paczka.json` z polami `format` (`GeneratorPudelek.paczka`), `wersja`, `nazwa` i `numer`.

## Pełny wpis biblioteki

Bardziej złożony podzespół opisuje plik JSON. Weź wzór z `biblioteka/podzespoly/`, zmień `id` i zapisz w swoim katalogu. Plik o tym samym `id` zastępuje fabryczny.

| Co dodajesz | Wzór |
|---|---|
| Prostą płytkę | `plytka_wlasna.json` |
| Płytkę ze złączami | `esp32_s3_n16r8.json` |
| Pokrętło, przycisk, przełącznik | `enkoder_ec11.json`, `przycisk_chwilowy_m12.json` |
| Osobną diodę w pokrywie lub światłowód | `dioda_led_5.json`, `swiatlowod_3.json` |
| Dławik albo inny element w kilku rozmiarach | `dlawik_pg.json`, `dlawik_m.json` |
| Gwintowane gniazdo na antenę | `gniazdo_anteny_g12.json` |
| Gniazdo dokręcane nakrętką, z pierścieniem TPU | `gniazdo_gwintowane.json` |

Zdjęcia własnych podzespołów kładź obok, w `EnclosureStudio/biblioteka/zdjecia/`. Dodatek szuka ich tam najpierw. Nazwę pliku podaj w polu `miniatura` albo `nakladki`.

## Układ współrzędnych

Początek leży w lewym dolnym narożu spodu płytki, patrząc od strony elementów. X biegnie wzdłuż płytki, Y w poprzek, Z od spodu ku elementom.

## Pola

| Pole | Znaczenie |
|---|---|
| `wymiary` | Nazwa → `wartosc`, `zrodlo`, `opis`, opcjonalnie `tolerancja`, `uwaga`, `krytyczny`, `zakres` (najmniejsza i największa dozwolona wartość). `null` oznacza brak pomiaru, nie zero |
| `bryly` | Prostopadłościany lub walce. Pierwsza to płytka i wyznacza położenie |
| `otwory` | Otwory montażowe płytki |
| `zlacza` | Punkt czoła, kierunek wtykania, kształt gniazda i wtyczki |
| `strefy` | Strefa anteny, w której kontrola szuka metalu |
| `przylacza` | Miejsca, z których wychodzą przewody. `"wyjscie": true` oznacza wyjście przetwornicy, `napiecie` to napięcie, którego spodziewa się wejście płytki |
| `podgrupa` | Podział grupy w bibliotece, np. „ESP32”. Pojawia się, gdy grupa ma co najmniej dwie |
| `standard` | Nazwa i wersja standardu złącza, którego trzyma się podzespół |
| `mocowanie` | Domyślny sposób mocowania i strefy, w których wolno podeprzeć płytkę |
| `montaz_opis` | Zdanie do instrukcji montażu, np. „Włóż od środka i dokręć nakrętkę” |
| `warianty` | Rozmiary do wyboru: `nazwa` i zestaw `wymiary`. Rozmiar startowy podaje pole `wariant`. Wymiar może mieć własne `zrodlo`. `uwaga` trafia do kontroli, dopóki wymiar jest założeniem |
| `warianty_nazwa` | Podpis listy, gdy to nie rozmiar, np. „Ogniwo”. Nazwa elementu zostaje wtedy bez zmian |
| `napiecie` | Dla przetwornicy: `domyslne` oraz `nastawy` (pary napięcie i sposób ustawienia) albo `zakres` z opisem `jak`. Wzory: `stepup_bs01.json`, `stepup_mt3608_hw045.json` |
| `zestaw` | Co należy do podzespołu: `wkrety`, `inne` (rzeczy do kupienia), `kroki` tuż po zamocowaniu i `kroki_koncowe` po podłączeniu wszystkich przewodów |
| `nastepca` | Identyfikator podzespołu, który ten zastępuje. Taki wpis znika z listy, ale zostaje dla starych projektów |
| `plaszczyzna_montazu` | Wysokość lica, które przylega do ścianki; tylko dla elementów panelowych |

Współrzędne mogą być działaniami na wymiarach, np. `"pcb_dl - 0.4"`. Dozwolone są `+ - * /`, nawiasy oraz `min`, `max`, `abs`.

`zrodlo` przyjmuje: `pomiar`, `zdjecie`, `zalozenie`, `wyliczenie`, `karta` (karta katalogowa), `norma`, `model` (odczytane z pliku 3D części). Wymiar `krytyczny` ze źródłem `zdjecie`, `zalozenie` albo `karta` blokuje eksport końcowy do czasu potwierdzenia. Nie wpisuj `pomiar`, jeśli liczby nie zmierzyłeś.

## Role brył

- `plytka` – laminat,
- `twarde` – elementy, których nic nie może dotknąć,
- `przelotowe` – część złącza wychodząca przez ściankę,
- `na_panelu` – czoło, które leży na ściance od zewnątrz, np. ramka miernika albo klawiatura; program stawia je na licu ścianki każdej grubości,
- `przewody` – obwiednia miękkich przewodów,
- `rezerwa` – miejsce, które zajmie przy elemencie sama obudowa, np. tuleja gwintu.

## Położenie ścianki przy złączu

- `sciana_od_czola` – gdzie ma być wewnętrzne lico ścianki, licząc od czoła złącza wzdłuż kierunku wtykania; do środka liczby ujemne.
- `wtyk_od_czola` – gdzie zaczyna się obudowa wtyczki. Od tego miejsca na zewnątrz dodatek wycina kieszeń.

## Wyświetlacz

Złącze o rodzaju `okno` może mieć `margines` (margines okna dla tego modelu, ważniejszy od ustawienia projektu) i `szklo` z polami `szer` i `wys`. Gdy okno jest większe od szkła, program ostrzega.

## Dławik

Złącze o rodzaju `dlawik` ma w polu `panel` wymiary `gwint_sr`, `gwint_skok`, `gwint_rdzen`, `klucz` i `gwint_dl`. W działaniach wolno użyć `lico_dlawika`: to odległość czoła kołnierza od wnętrza obudowy, którą zna dopiero projekt.

Zarys gwintu inny niż PG podaje `gwint_kat`, np. 60 dla metrycznego. Bez tego pola kąt wynosi 80°.

## Gniazdo anteny

Złącze o rodzaju `antena` ma w polu `panel` wymiary gwintu (`gwint_sr`, `gwint_skok`, `gwint_rdzen`, `gwint_kat`), długość mufy `mufa_dl`, średnicę pola `pole_sr`, kołnierz anteny (`kolnierz_sr`, `kolnierz_gr`), jej uszczelkę (`usz_wew`, `usz_zew`, `usz_gr`), obrys anteny (`antena_sr`, `antena_dl`) i głębokość jej gwintu `wsun`. W działaniach wolno użyć `lico_anteny` i `mufa_na_zewnatrz`, które zna dopiero projekt.

## Czujnik wychodzący przez pokrywę

Złącze o rodzaju `dostep` z polem `"sygnal": "czujnik"` robi okrągły otwór w pokrywie nad czołem czujnika. Ujemne `sciana_od_czola` mówi, ile czujnika wchodzi w pokrywę. Wzór: `hc_sr04.json`.

## Dioda na płytce

Złącze o rodzaju `dostep` z polem `"sygnal": "dioda"` i `"domyslnie": "brak"`. Punkt to czubek diody. Taka dioda dostaje sposoby pokazania światła zamiast drukowanego przycisku. Wzór: `ladowarka_tp4056_mini_usb.json`. Bryły obok diody opisz dokładnie, bo jedno duże pudło „elementy” program uzna za zasłonę.

## Regulacja w ściance

Złącze o rodzaju `regulacja` robi okrągły otwór na wkrętak w ściance, na którą patrzy pokrętło. Wzór: `stepup_mt3608_hw045.json`.

## Podzespół z drukowaną częścią

Pole `wydruk` wskazuje część, którą buduje dodatek (dziś tylko `koszyk_18650`). Bryły zastępcze tej części mają `"drukowana": true` i nie pojawiają się w podglądzie, bo zastępuje je prawdziwa.

## Elementy sterujące

Złącze ma `rodzaj` równy `sterowanie`, a szczegóły opisuje pole `panel`. Podajesz tylko to, co dany element ma:

| Pole w `panel` | Skutek |
|---|---|
| `panel_max` | Największa grubość ścianki pod gwintem. Grubsza dostaje wnękę sama |
| `nakretka_sr`, `nakretka_gr` | Miejsce na nakrętkę i klucz |
| `wneka_gl`, `wneka_sr`, `od_srodka` | Zagłębienie z zewnątrz albo od środka |
| `kolek_gl`, `kolek_szer`, `kolek_gr`, `kolek_x`, `kolek_y` | Nieprzelotowe gniazdo, które blokuje obrót korpusu |
| `galka_sr`, `galka_wys`, `os_sr`, `os_plaska`, `os_koniec` | Drukowana gałka na oś |
| `kolnierz_sr`, `kolnierz_wys` | Tulejka prowadząca diodę |
| `swiatlowod_dl` | Drukowany światłowód |

## Wkręty

Pliki są w `biblioteka/wkrety/`. `rodzaj` to `samogwintujacy`, `metryczna` albo `wkladka`; program nigdy nie zamienia jednego na drugi. `"posiadany": true` stawia wkręt na początku list.
