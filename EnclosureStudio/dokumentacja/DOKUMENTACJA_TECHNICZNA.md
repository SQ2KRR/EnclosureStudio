# Dokumentacja techniczna

## Warstwy

| Katalog | Rola | Zna FreeCAD |
|---|---|---|
| `enclosure_studio/rdzen` | Model projektu, biblioteka, rozmieszczenie, mocowania, kontrola, automat, wzory faktur | Nie |
| `enclosure_studio/bryly` | Zamiana planu na bryły BREP, siatki z reliefem, próbniki | Tak |
| `enclosure_studio/dokument` | Obiekty FeaturePython, zapis, eksport, ustawienia użytkownika | Tak |
| `enclosure_studio/interfejs` | Okno edytora, plansza, panele, polecenia | Tak, z Qt |
| `biblioteka` | Podzespoły i wkręty w JSON | – |
| `szablony` | Gotowe projekty; tworzy je `narzedzia/zrob_szablony.py` | – |
| `testy` | Testy | Część |
| `instalator` | Instalacja uruchamiana wewnątrz FreeCAD | Tak |

Zależności biegną tylko w dół: `interfejs → dokument → bryly → rdzen`. Rdzeń da się testować zwykłym Pythonem.

### Moduły dodane w 0.3.0

| Moduł | Odpowiada za |
|---|---|
| `rdzen/styk.py` | Szerokość brzegu, położenie rowka, grzbiet zamiast listwy |
| `rdzen/pancerz.py` | Słupy śrub, żebra, ramka ekranu, łapy |
| `rdzen/dlawik.py`, `bryly/gwint.py` | Kołnierz, tuleja i zarys PG; nacinanie zwojów |
| `rdzen/oprawa.py` | Kieszeń, uszczelka i przykręcana ramka szybki |
| `rdzen/przycisk.py` | Drukowany przycisk z pierścieniem i ogranicznikiem |
| `rdzen/pismo.py` | Szerokość i automatyczne położenie napisu |
| `rdzen/podpowiedzi.py` | Teksty dymków; to samo źródło ma zasilić instrukcję PDF |
| `dokument/szablony.py` | Lista projektów startowych, dołączonych i własnych |

### Moduły dodane w 0.4.0

| Moduł | Odpowiada za |
|---|---|
| `rdzen/dioda.py` | Grupy diod, tulejka, przegroda, prześwit, światłowód, okienko, znaki, kontrola |
| `bryly/koszyk.py` | Podstawa i obejmy koszyka 18650, przeniesione z projektu dla CadQuery |
| `interfejs/panel_diod.py` | Sekcja „Diody na pokrywie” |

### Moduł dodany w 0.5.0

| Moduł | Odpowiada za |
|---|---|
| `rdzen/zasilanie.py` | Napięcie przetwornicy, krok montażu z jego ustawieniem, ochrona ogniwa, zgodność napięć na przewodach |

### Moduły dodane w 0.6.0

| Moduł | Odpowiada za |
|---|---|
| `rdzen/uszczelka_zlacza.py` | Pierścień TPU na gwint złącza: gotowe rozmiary, wnęka w ściance, ocena wymiarów |
| `rdzen/na_wprost.py` | Odległość gniazda USB od osi dławika i zgranie osi |
| `interfejs/okno_pierscieni.py` | Generator uszczelek złączy panelowych |

## Droga od projektu do pliku

1. **Projekt** to słownik zapisywany jako JSON. Jest jedynym źródłem prawdy, także w pliku FCStd.
2. `konstrukcja.zbuduj(projekt)` tworzy **Plan**: wnętrze, umieszczone elementy i listę `Ksztalt` (pudło, walec, pryzmat, z działaniem dodaj albo wytnij). Plansza i kontrola pracują na planie, dlatego reagują od razu.
3. `walidacja.sprawdz(plan)` zwraca raport.
4. `bryly/zespol.py` zamienia plan na bryły, sprawdza przenikanie i nakłada relief. Praca idzie krokami w generatorze, więc okno pokazuje postęp i może ją przerwać.
5. `dokument/zapis.py` wprowadza gotowy wynik jedną transakcją. Przy błędzie dokument zostaje nietknięty.
6. `dokument/eksport.py` ustawia części do druku i zapisuje pliki.

Wnętrze i mocowania zależą od siebie nawzajem: wspornik potrzebuje wysokości, a wysokość zależy od wspornika. `konstrukcja._ustal_wnetrze` liczy je na przemian, aż przestaną się zmieniać.

## Faktury: dlaczego siatka, a nie BREP

| | BREP (prototyp z bety) | Siatka (obecnie) |
|---|---|---|
| Czas jednej ścianki | 3–41 s | Ok. 1–3 s |
| Skóra, ziarno, splot | Tylko uproszczone bryły | Dowolne pole wysokości |
| Zmiana wzoru | Nowa kopia bryły | Zmiana liczby, bryła bez zmian |
| Edycja w CAD | Tysiące ścian, praktycznie niemożliwa | Gładka bryła w STEP |
| Zapis do druku | I tak zamieniany na siatkę | Bezpośredni |

Relief powstaje tak:

1. `powierzchnie.zarys` podaje obrys powierzchni i otworów. Każdy odcinek ma klasę: krawędzie, styk, okno, sterowanie, złącza, śruby, napis, wentylacja.
2. `relief.py` liczy na siatce węzłów odległość od każdej klasy i odejmuje szerokość jej pasa. Wynik mówi, gdzie zaczyna się wzór, dlatego obramowanie podąża za każdym kształtem.
3. Otwarcie morfologiczne usuwa pasy węższe niż `najwezej`.
4. Wzór z `faktury.py` daje wysokość 0…1 w milimetrach powierzchni. Potem dochodzą zakończenie i ramka.
5. `relief_siatka.py` siatkuje bryłę i wymienia trójkąty wskazanych płaskich ścian. Wierzchołki krawędzi zostają te same, więc siatka jest szczelna z zasady budowy.

Przy krawędzi zostaje co najmniej 0,8 mm nietkniętej powierzchni. Tam relief łączy się z bryłą.

Faktura jest przypisana do nazwy powierzchni (`pokrywa`, `przod`, `tyl`, `lewa`, `prawa`, `dno`), a nie do numeru ściany BREP. Numery zmieniają się przy każdej przebudowie, nazwy nie.

Oczko siatki to podziałka podzielona przez `probki` wzoru, razy dokładność. Gdy część przekracza limit trójkątów, oczko rośnie, ale najwyżej do 0,4 mm.

## Format projektu

JSON z polami `format`, `schemat`, `nazwa`, `profil`, `parametry`, `elementy`, `definicje`, `wkrety`, `przewody`, `faktury`. Definicje podzespołów i wkrętów są wewnątrz projektu, więc plik otworzy się także na komputerze bez Twojej biblioteki.

- Aktualny schemat to **5**. Migracja jest w `projekt.py`. Schemat 5 dodaje wymiary uszczelki szybki i pierścienie złączy; stare projekty dostają dawny przekrój 2,2 × 1,6 mm i wyłączone pierścienie. Schemat 4 dodaje światła diod i koszyki; stare projekty dają te same bryły. Nowe parametry schematu 3 mają wartości domyślne, które odtwarzają zachowanie 0.2.0. Schemat 1 miał jedną fazę; staje się dwiema krawędziami o tym samym wymiarze, dzięki czemu stary projekt daje tę samą bryłę.
- Nieznane pola są zachowywane przy odczycie i zapisie.
- Projekt o nowszym schemacie jest odrzucany, a okno podaje działającą wersję i tę, którą trzeba zainstalować. Numer bierze z pola `wersja_dodatku`, które dopisuje `eksport.zapisz_projekt`.

Zmieniasz format? Podnieś `SCHEMAT`, dopisz krok migracji i dodaj stary plik do `testy/dane`.

## Gwint pod dławik

Zwoje powstają w pełnym materiale, a rdzeń wierci się dopiero potem. Odwrotna kolejność zostawiała w jądrze geometrii bryły bez zwojów, i to bez błędu. Dlatego `gwint.natnij` porównuje ubytek z wartością z twierdzenia Pappusa i w razie niepowodzenia obraca początek helisy.

## Ramka szybki

Kieszeń w pokrywie nie zależy od grubości szybki. Zmienia się tylko długość docisku ramki, a ramka opiera się na szybce 0,2 mm przed pokrywą. Test pilnuje, że pokrywa dla szybki 0,3, 2 i 5 mm jest tą samą bryłą.

## Uszczelka złącza i pogrubianie uszczelek

Kołnierz SMA jest mały, a nakrętka anteny potrzebuje z drugiej strony cienkiej przegrody. Pierścień leży więc we wnęce od środka, a kołnierz obudowy trzyma go na obwodzie, żeby TPU nie uciekało na boki. `uszczelka_zlacza.za_gruba` pilnuje, żeby przegroda miała co najmniej 0,8 mm.

Pogrubienie (`uszczelka_dodatek`, `szybka_usz_dodatek`) nie rusza rowka. `uszczelka.do_rowka` zwęża przy tym przekrój tak, żeby materiał wypełnił najwyżej 95% rowka: TPU jest prawie nieściśliwe i bez tego rozepchnęłoby pokrywę.

## Wtyczka przez dławik

`na_wprost.pary` wiąże dławik z najbliższym zaślepionym gniazdem USB w tej samej ściance. Szukanie automatyczne pracuje na siatce i na osie nie patrzy, dlatego `_na_wprost_dlawikow` zgrywa je dopiero w gotowej propozycji i tylko wtedy, gdy nie przybywa błędów.

## Światła diod

`dioda.grupy` łączy diody jednej płytki o tych samych ustawieniach, stojące co najwyżej 5 mm od siebie. Każda grupa ma własny układ: oś x biegnie przez diody, zero leży na czubku najwyższej. Dolny koniec tulejki wynika z tego, co jest pod nią, więc tulejka nigdy nie dotyka elementów. Kształty trafiają do planu w kroku `_diody`, przed napisem, żeby napis je ominął.

Wkładka okienka leży na stopniu od zewnątrz. Od środka nie dałoby się jej włożyć, bo przeszkadza przegroda.

## Koszyk 18650

Koszyk budowany jest na miejscu, a nie z gotowych plików. Otwory w jego uszach muszą trafić w słupki obudowy, a te zależą od długości ogniwa. Test porównuje objętości z wzorcem z CadQuery.

## Jak dodać wzór faktury

1. W `rdzen/faktury.py` napisz funkcję `(x, y, p)`. Dostaje współrzędne w milimetrach jako tablice i słownik ustawień, a zwraca wysokość 0…1.
2. Dopisz ją do `WZORY` z typową podziałką, głębokością, zakresem i liczbą próbek.
3. Uruchom `testy.test_faktury` i `testy.test_faktury_bryly`. Sprawdzą zakres, powtarzalność i siatkę na każdej powierzchni.

Galeria, podgląd, próbnik i eksport biorą wzór z tej listy. Test pilnuje, że jest ich dokładnie siedem uzgodnionych, więc przy dodawaniu zmień go świadomie.

## Jak dodać sposób mocowania

Funkcja w `rdzen/mocowania.py` dostaje kontekst z ramą płytki i zwraca `Mocowanie` z kształtami, wkrętami i uwagami. Dopisz ją do `BUDOWNICZY` i `NAZWY`. Ten sam kod buduje słupki na dnie, pokrywie i ściankach, bo wymiary liczone są od lica płytki. Potem uruchom `testy/macierz_polaczen.py`.

## Automat

Przeszukiwanie wiązkowe: element po elemencie, na siatce, w czterech obrotach, z zachowaniem 40 najlepszych stanów. Zderzenia liczone są na prostopadłościanach. Najlepsze stany dostają pełny plan i raport. Gdy żaden nie jest poprawny, rusza druga próba: podpory wyświetlacza są w niej słupami do dna, a naroża między ściankami ze złączami muszą zostać wolne na śruby. Trzecia próba przenosi śruby na zewnątrz; propozycja niesie tę zmianę w polu `zmiany`, a projekt zmienia się dopiero po jej wybraniu. Szukanie jest powtarzalne, bez losowości.

## Testy

```bash
python3 -m unittest testy.test_rdzen testy.test_konstrukcja testy.test_terenowe testy.test_faktury testy.test_swiatla testy.test_uszczelki
freecadcmd testy/uruchom_w_freecad.py
freecad testy/uruchom_w_oknie.py
freecadcmd testy/macierz_polaczen.py
python3 testy/losowe_uklady.py 80 2
```

Pierwsze polecenie trwa minutę i nie wymaga FreeCAD. Drugie obejmuje także bryły i trwa kilkanaście minut. Trzecie samo zamyka FreeCAD, więc zapisz wcześniej swoją pracę.

## Instrukcja PDF

Treść jest w `narzedzia/instrukcja/tresc.md`, wygląd w `wyglad.css`. Zakresy ustawień i opisy makro `[[parametry: …]]` bierze wprost z `rdzen/projekt.py` i `rdzen/podpowiedzi.py`, więc nie rozjadą się z programem.

```bash
ES_ZRZUTY=zrzuty QT_SCALE_FACTOR=2 freecad narzedzia/instrukcja/zrzuty.py
python3 narzedzia/instrukcja/zrob_pdf.py zrzuty dokumentacja/INSTRUKCJA.pdf
```

Pierwsze polecenie otwiera program, robi zrzuty i samo go zamyka; potrzebuje ekranu 3200 × 2000 i polskiego języka FreeCAD. Drugie wymaga Chrome oraz pakietów `playwright`, `markdown`, `pypdf` i `pillow`. Fragmenty między `<!-- tylko:prywatna -->` a `<!-- /tylko -->` znikają po dodaniu `--publiczna`.

Instrukcję publiczną składa się ze zrzutów zrobionych w paczce publicznej, bo zwykłe pokazują zdjęcia prywatnych płytek. Gotowy plik leży w `narzedzia/instrukcja/INSTRUKCJA_PUBLICZNA.pdf`; bierze go `paczka_publiczna.sh`. Po zmianie numeru wersji odtwórz oba pliki PDF.

## Styl kodu

Polskie identyfikatory bez znaków diakrytycznych, komentarze po polsku wyjaśniające powód. Jedna funkcja robi jedną rzecz. Komunikaty dla użytkownika mówią, co przeszkadza i co można zmienić.
