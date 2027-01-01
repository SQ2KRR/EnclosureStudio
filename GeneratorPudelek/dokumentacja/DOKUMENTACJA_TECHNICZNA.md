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

### Moduły dodane w 1.0

| Moduł | Odpowiada za |
|---|---|
| `rdzen/gniazdo_anteny.py` | Gniazdo-mufa G 1/2 w ściance i w pokrywie: pole, mufa, położenie zwojów, wysokość korpusu |
| `rdzen/uszczelki_otworow.py` | Uszczelki TPU w kształcie złącza: mankiet z zatyczką, podkładka, ramka, korek |
| `rdzen/uzytecznosc.py` | Czy da się podłączyć przewód, dokręcić dławik i sięgnąć wkrętakiem |
| `interfejs/okno_planszy.py`, `interfejs/panel_boczny.py` | Okno z planszą i panel po prawej, wydzielone ze `studio.py` |
| `interfejs/panel_prosty.py` | Tryb prosty |
| `interfejs/wyszukiwarka.py` | Szukanie ustawień; spis powstaje z kontrolek w panelu |
| `interfejs/widok_freecad.py` | Plansza jako karta FreeCAD: lupy, kostka, cofnij, zapisz |

### Moduły dodane w 2.0

| Moduł | Odpowiada za |
|---|---|
| `rdzen/rura.py`, `rura_wnetrze.py`, `rura_boki.py`, `dekielek.py`, `uklad_rury.py` | Rura: najmniejszy okrąg, szuflada, szyny, sanki, pola na boku, dekielki, układanie w rzędzie |
| `bryly/rura.py` | Bryły rury i dekielków; gwint i faza czoła rury wycinane jednym cięciem, bo osobno jądro OCC zawodzi |
| `rdzen/klapka.py` | Szczelny przycisk z TPU, także wspólny dla dwóch mikroprzycisków |
| `rdzen/zlacze_studio.py` | Plik `studio.zlacze-montazowe` 1.0, wspólny z dodatkiem do anten |
| `rdzen/karta.py`, `paczki.py`, `zestaw_ai.py` | Prosta karta podzespołu, czytanie cudzych plików, tekst dla AI |
| `dokument/skrzynka.py` | Obserwowany katalog i zapis podzespołu ze zdjęciami |
| `interfejs/okno_karty.py`, `plansza_karty.py`, `okno_paczki.py` | Kreator ze zdjęcia, podgląd paczki, zestaw dla AI |
| `rdzen/wydruki.py`, `bryly/odcisk.py`, `interfejs/panel_wydrukow.py` | Które wydruki nadal pasują do projektu |
| `rdzen/poprawki.py`, `interfejs/okno_poprawek.py` | Poprawki luzów z wydruku i profil drukarki |
| `rdzen/kreator.py`, `interfejs/okno_pierwsza.py` | Obudowa krok po kroku |

### Moduły dodane w 5.0

| Moduł | Odpowiada za |
|---|---|
| `rdzen/pietra.py` | Ustawienia wspólne i własne szuflady, kierunek otwierania, wycinek projektu dla jednej szuflady |
| `rdzen/szuflada.py` | Jedna szuflada: boki, przepust, otwór na palec, a przy osobnych czołach także uchwyt, napis i tor zatrzasku |
| `rdzen/szafka.py`, `szafka_korpus.py` | Wymiary obudowy z szufladami, przewody między piętrami, korpus: prowadnice, szyb, pokrywa ze śrubami, tył |
| `rdzen/uklad_pieter.py` | Rozkładanie płytek na szuflady |
| `bryly/szafka.py` | Bryły korpusu, pokrywy i szuflad, ustawienie do druku i próbnik prowadnic |
| `interfejs/panel_szafki.py`, `rysunek_szafki.py` | Ustawienia szuflad i rysunek całej obudowy |

Szuflada jest zwykłym pudełkiem bez pokrywy, więc mocowania, otwory złączy i kontrola działają w niej tak samo. `szafka.zbuduj` liczy plany szuflad dwa razy: najpierw każdą osobno, a potem wszystkie na wspólną szerokość i głębokość. Przy wspólnej pokrywie (`szafka_czola = "wspolna"`, domyślnie) przednia ścianka każdego pudełka przechodzi na jedną płytę: `bryly/szafka._czesci_przodu` dzieli kształty na te, które stoją na szufladzie, i te, które trzymają się pokrywy. W kodzie „szafka” oznacza całą obudowę z szufladami. Korpus drukuje się na tylnej ściance, szuflady na dnie, a pokrywa licem na stole.

### Moduły dodane w 6.0

| Moduł | Zadanie |
|---|---|
| `rdzen/radio.py` | Wymiary radiostacji, sześć ścianek i profil z szynami |
| `rdzen/radio_dodatki.py` | Nóżki, składana podpórka, wentylacja |
| `rdzen/radio_uchwyty.py` | Otwory z gwintem na bokach, pałąk, kabłąk, rączki i ich lista zakupów |
| `rdzen/uklad_radia.py` | Rozkładanie elementów po ściankach i szufladach |
| `rdzen/kratka.py` | Kratka i pierścień głośnika albo wentylatora |
| `rdzen/galka.py`, `bryly/galka.py` | Obliczenia i bryły gałek |
| `rdzen/moletka.py`, `bryly/moletka.py` | Moletowany wałek |
| `interfejs/panel_radia.py`, `rysunek_radia.py` | Ustawienia radiostacji i rysunek całości |
| `interfejs/okno_galki.py`, `podglad_bryly.py` | Generator gałek z podglądem 3D |

Każda ścianka radiostacji jest pokrywą osobnego, płaskiego pudełka (`szafka.panele`), dlatego ekrany, gniazda, gałki i uszczelki działają na niej tak samo jak na zwykłej pokrywie. `radio.zbuduj` liczy najpierw każdą ściankę i szufladę osobno, a potem wszystkie jeszcze raz we wspólnym profilu. Profil to dwa takie pudełka bez dna, złączone plecami. Zęby pałąka mają boki pod 45°, więc drukują się bez podpór, a śruba tylko je dociska.

Moletka składa się z płaskich trójkątów, bo jądro przecina je szybciej niż kawałki powierzchni krzywych. `zespol.kontrola` porównuje najpierw granice i płaszczyzny ścian, a jądra pyta dopiero o pary, które mogą się stykać.

### Moduły dodane w 8.1

| Moduł | Zadanie |
|---|---|
| `rdzen/galki.py` | Gałki luzem: miejsce obok obudowy, podłoże pod gałką, zakładanie, zdejmowanie i zamiana na osiach |
| `rdzen/wielkosc.py` | Wielkość obudowy: pomiar z zewnątrz, wymiary trzymane, wzrost i zmniejszanie razem z zawartością |
| `interfejs/panel_galki.py`, `rysunek_galek.py`, `przesuwanie_3d.py` | Ustawienia gałki, rysunek na planszy i przeciąganie w widoku 3D |
| `interfejs/panel_wielkosci.py` | Pola wielkości, wspólne dla obu trybów i wszystkich kształtów |

Gałka luzem to wpis w `projekt["galki"]`, a gałka na osi należy do elementu, w polu `galka` jego złącza. `galki.Podloze` liczy wysokość gałki z tego, co jest pod nią, więc w żadnym miejscu nie wchodzi ona w obudowę. Osie pokazuje kształt pomocniczy `ksztalty.OS`; nie bierze on udziału w bryłach ani w kontroli zderzeń. Przeciąganie w 3D przesuwa sam obraz (`SoMatrixTransform`), a projekt zmienia się dopiero po puszczeniu myszy.

Parametry `min_dx`, `radio_szer` i pozostałe mówią, od ilu milimetrów obudowa zaczyna, i nie obejmują brzegów paneli ani uszu. Dlatego liczba wpisana przez człowieka jest osobno, w `projekt["trzymane"]`, a `wielkosc.dopasuj` dobiera do niej parametr, mierząc gotowy plan.

### Moduły dodane w 8.0

| Moduł | Zadanie |
|---|---|
| `panel_wspolny.py`, `dokumentacja_wspolna.py` | Kopie wspólnych modułów z `SQ2KRR/standard`: przełącznik trybu, nagłówki kroków, pasek opisu ustawienia i okno dokumentacji. Nie poprawia się ich ręcznie |
| `interfejs/miniatury.py` | Rysunki przy wyborze kształtu i profilu; przekroje profili są liczone z tych samych liczb co bryły |
| `interfejs/dokumentacja_obudowy.py` | Składa dokument z części zapisanych w dokumencie FreeCAD, planu montażu i raportu kontroli |

Przycisk **Dokumentacja…** otwiera wspólne okno, a rysunek na arkuszu z 7.0 (`okno_rysunku.py`) jest w nim dodatkowym przyciskiem i zostaje pod **Rysunek…** w panelu.

### Moduły dodane w 7.0

| Moduł | Zadanie |
|---|---|
| `rdzen/radio_gotowe.py`, `interfejs/okno_radiostacji.py` | Gotowe radiostacje: opis zestawu i lista z obrazkami |
| `rdzen/radio_tloczenia.py` | Wypukłe listwy na ściankach profilu |
| `rdzen/palety.py` | Zestawy kolorów w widoku 3D |
| `rdzen/bieznik.py`, `opona_siatka.py`, `bryly/opona.py` | Bieżnik opony: wzór zwinięty dookoła gałki jako zamknięta siatka |
| `rdzen/obejma.py`, `bryly/obejma.py` | Obejma pod gałką, skala i świecące łuki |
| `rdzen/rozstrzelenie.py`, `interfejs/widok_3d.py` | Widok rozłożony, przezroczysta skorupa i przekrój |
| `rdzen/odnosniki.py`, `interfejs/rysunek_zlozeniowy.py`, `zdjecia_3d.py`, `okno_rysunku.py` | Rysunek złożeniowy: numery, zdjęcia brył i arkusze PDF |
| `interfejs/galeria.py` | Kafelki z obrazkami |

Gotowa radiostacja to wpis w `GOTOWE`: wielkość, elementy, gałki, parametry i wzór. `zastosuj` zamienia go w zwykły projekt, a panele układa `uklad_radia`. Pole `miejsca` ustawia elementy na sztywno i wyłącza układanie, bo rozmieszczenie jest wtedy częścią stylu. Obrazek nowego zestawu leży w `zasoby/radiostacje/<klucz>.png`; test pilnuje, że go nie brakuje.

Uszy śrub zastępuje `naroza = "kolnierz"`: gładka rama, w której siedzą śruby. Zewnętrzny promień profilu (`pietra.naroze`) może być większy niż promień, od którego liczy się wnętrze, ale w narożu zawsze zostaje 0,8 grubości ścianki.

Opona ze wzorem ma dwie postacie: gładką bryłę do kontroli i plików STEP oraz siatkę do druku i podglądu. Tak samo działają ścianki ze wzorem.

Szyna obok głośnika na boku sięga od ścianki aż do szuflady, dlatego `radio._odcinki_szyny` robi w niej przerwę na głośnik, jego pierścień i elementy paneli.

## Numer wersji

Numer ma postać **X.Y** i jeden dla całego zestawu.

- **X rośnie**, gdy program umie coś dużego i nowego, gdy obsługuje się go inaczej albo gdy starsza wersja nie otworzy projektu zapisanego w nowej.
- **Y rośnie** przy wszystkim innym. Po zmianie X wraca do zera, a po 1.9 jest 2.0.
- Każda przekazana paczka ma nowy numer. Dwa różne pliki nigdy nie mają tego samego.
- `SCHEMAT` w `rdzen/projekt.py` rośnie tylko razem z X, więc przy tym samym X projekty otwierają się w obie strony.
- Numer jest w nazwie paczki, instrukcji, plików do druku i każdego pliku z eksportu. Dodaje go `eksport.nazwa_pliku`.
- Numer nie mówi, czy coś sprawdzono w druku. To podaje `RAPORT_TESTOW.md`.

Źródłem jest `WERSJA` w `enclosure_studio/__init__.py`. `testy/test_wersja.py` porównuje z nią `package.xml`, oba README, `STAN_PROJEKTU.md`, dokumentację i stopkę PDF. `narzedzia/pakuj.sh` uruchamia ten test przed złożeniem paczki.

## Karta z planszą

FreeCAD pyta aktywną kartę, które polecenia obsługuje, i wysyła jej wybrane. Dlatego plansza jest dodana przez `Gui.getMainWindow().addWindow`, a `WidokFreeCAD` odpowiada na pytania. FreeCAD 1.1 mimo to gasi przyciski kostki na karcie, która nie jest widokiem 3D. `KostkaWidokow` zapala je z powrotem, dopóki plansza jest na wierzchu.

Edytor działa bez dokumentu (`Sesja.doc` równe `None`). Tworzy go `Sesja.kroki_zastosowania`. Do tego czasu niezapisany projekt ma kopię w katalogu danych, w pliku `niezapisany_projekt.json`.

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

- Aktualny schemat to **12**. Migracja jest w `projekt.py`. Wersja 8.1 dodała bez zmiany schematu pola `galki` (gałki luzem), `trzymane` (wymiary wpisane przez człowieka) i `bez_obudowy` (projekt samej gałki); gdy ich nie ma, wszystko działa jak w 8.0. Schemat 12 dodaje bieżnik opony, obejmę i światło w `galka`, pola `kratka` i `oprawa` złącza oraz parametry `radio_samouklad`, `radio_palak_budowa`, `radio_tloczenia*` i `barwy`; stare radiostacje dostają wyłączone układanie, dawny promień naroży i pałąk w jednym kawałku. Schemat 11 dodaje kształt `radiowa`, parametry `radio_*`, nazwy ścianek (`przod`, `tyl`, `gora`, `dol`, `lewo`, `prawo`) w polu `pietro` i ustawienia `galka` złącza; stare projekty dają te same bryły. Schemat 10 dodaje kształt `szufladowa`, parametry `szafka_*` i `pietro_*`, słownik `pietra` z własnymi ustawieniami szuflad i pole `pietro` elementu; stare projekty zostają pudełkiem albo rurą. Schemat 7 dodaje kształt rurowy (`ksztalt`, `rura_*`, `szuflada_*`, `dekielek_*`), `uszczelki_pokrywy` i pole `wydruki` z odciskami wydrukowanych części; stare projekty zostają pudełkiem i dają te same bryły. Schemat 6 dodaje uszczelki otworów i luz gwintu anteny; stare projekty mają uszczelki otworów wyłączone, więc dają te same bryły. Schemat 5 dodaje wymiary uszczelki szybki i pierścienie złączy; stare projekty dostają dawny przekrój 2,2 × 1,6 mm i wyłączone pierścienie. Schemat 4 dodaje światła diod i koszyki; stare projekty dają te same bryły. Nowe parametry schematu 3 mają wartości domyślne, które odtwarzają zachowanie 0.2.0. Schemat 1 miał jedną fazę; staje się dwiema krawędziami o tym samym wymiarze, dzięki czemu stary projekt daje tę samą bryłę.
- Nieznane pola są zachowywane przy odczycie i zapisie.
- Projekt o nowszym schemacie jest odrzucany, a okno podaje działającą wersję i tę, którą trzeba zainstalować. Numer bierze z pola `wersja_dodatku`, które dopisuje `eksport.zapisz_projekt`.

Zmieniasz format? Podnieś `SCHEMAT`, dopisz krok migracji i dodaj stary plik do `testy/dane`.

## Gwint pod dławik

Zwoje powstają w pełnym materiale, a rdzeń wierci się dopiero potem. Odwrotna kolejność zostawiała w jądrze geometrii bryły bez zwojów, i to bez błędu. Dlatego `gwint.natnij` porównuje ubytek z wartością z twierdzenia Pappusa i w razie niepowodzenia obraca początek helisy.

Na wałku rury zwoje i fazę czoła wycina się razem. Faza wycięta przed zwojami nie daje ich naciąć, a po nich gubi całą bryłę przy wielu średnicach od 95 mm.

Siatkowanie bryły ze zwojami zostawia czasem szczelinę, zależnie od podziału. `eksport._siatka` próbuje dokładności z `DOKLADNOSCI_SIATKI` i bierze pierwszą siatkę zamkniętą, bez przecięć. `eksport.nieszczelne` czyta zapisane pliki z powrotem, a okno eksportu wymienia te ze szczelinami.

`bryly/prymitywy.granice` podaje prawdziwe gabaryty bryły z gwintem. Zwykły `BoundBox` liczy też punkty sterujące zwojów, które leżą kilka milimetrów poza nią, więc część trafiałaby nad stół drukarki.

## Gniazdo anteny G 1/2

Gwint ma wymiary ISO 228-1: 14 zwojów na cal, 20,955 / 18,631 mm, zarys 55°. Bruzda ma dno szerokości P/6, tak jak w nakrętce anteny Stefana. Położenie zwojów należy do standardu „Złącze Studio”: szczyt zwoju anteny przecina kierunek +x w płaszczyźnie pola, dlatego antena zatrzymuje się w każdej obudowie tak samo. Test mierzy to promieniem na siatce gotowej bryły.

W pokrywie z grzbietem mufa wychodzi na zewnątrz, bo taka pokrywa drukuje się licem do góry. W pozostałych i w ściance wychodzi do środka, a w ściance stoi na podporze sięgającej dna.

## Uszczelki otworów

`uszczelki_otworow.rodzaj` mówi, jaka uszczelka należy się złączu. Pod samym gniazdem USB nie ma na nią miejsca, bo krawędź płytki stoi 0,3 mm od ścianki. Mankiet obejmuje więc wtyczkę w kieszeni ścianki, a gdy ścianka jest za cienka, dostaje z zewnątrz nadlew. Ustawienia jednego złącza są w `elementy[].zlacza[id].uszczelka`.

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

Galeria, podgląd, próbnik i eksport biorą wzór z tej listy. Ten sam wzór pojawi się na radiostacji i na oponach gałek; obrazek bieżnika dodaj do `zasoby/biezniki`.

## Jak dodać sposób mocowania

Funkcja w `rdzen/mocowania.py` dostaje kontekst z ramą płytki i zwraca `Mocowanie` z kształtami, wkrętami i uwagami. Dopisz ją do `BUDOWNICZY` i `NAZWY`. Ten sam kod buduje słupki na dnie, pokrywie i ściankach, bo wymiary liczone są od lica płytki. Potem uruchom `testy/macierz_polaczen.py`.

## Automat

Przeszukiwanie wiązkowe: element po elemencie, na siatce, w czterech obrotach, z zachowaniem 40 najlepszych stanów. Zderzenia liczone są na prostopadłościanach. Najlepsze stany dostają pełny plan i raport. Gdy żaden nie jest poprawny, rusza druga próba: podpory wyświetlacza są w niej słupami do dna, a naroża między ściankami ze złączami muszą zostać wolne na śruby. Trzecia próba przenosi śruby na zewnątrz; propozycja niesie tę zmianę w polu `zmiany`, a projekt zmienia się dopiero po jej wybraniu. Szukanie jest powtarzalne, bez losowości.

## Testy

```bash
python3 -m unittest testy.test_rdzen testy.test_konstrukcja testy.test_terenowe testy.test_faktury testy.test_swiatla testy.test_uszczelki testy.test_przepusty testy.test_wersja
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
