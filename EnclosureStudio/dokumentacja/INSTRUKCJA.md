# Instrukcja

## Okno

- **Po lewej** biblioteka. Przeciągnij kafel na planszę albo kliknij go dwukrotnie. Na wąskim ekranie biblioteka chowa się sama; wraca przyciskiem **Biblioteka**.
- **Na środku** plansza w milimetrach z widokami z sześciu stron i szkicem 3D. Widok z dołu pokazuje prawdziwy spód, a nie lustrzane odbicie.
- **Po prawej** zakładki **Element**, **Obudowa**, **Faktura**, **Układ**, **Uszczelka** i **Kontrola**.

Plansza zmienia się od razu. Bryły w dokumencie powstają po naciśnięciu **Przelicz bryły**. Obliczenia można przerwać przyciskiem **Przerwij**, dokument zostaje wtedy bez zmian. **Anuluj zmiany** wraca do wersji zapisanej w dokumencie.

| Czynność na planszy | Sposób |
|---|---|
| Zaznaczanie kilku elementów | Ctrl + kliknięcie albo ramka |
| Przesuwanie | Przeciąganie; z klawiszem Alt bez przyciągania |
| Przesuwanie o krok siatki, o 0,1 mm | Strzałki, Shift + strzałki |
| Obrót o 90° | R, Shift + R |
| Zmiana wysokości | Przeciąganie w górę lub w dół w widoku z boku |
| Powiększanie i przewijanie | Kółko myszy, przeciąganie środkowym przyciskiem |
| Cała obudowa w oknie | F |
| Cofnij, ponów | Ctrl + Z, Ctrl + Y |
| Powiel, usuń, odznacz | Ctrl + D, Delete, Esc |
| Nowe załamanie przewodu | Dwukrotne kliknięcie przewodu |

**Przekrój** na dolnym pasku tnie prawdziwe bryły płaszczyzną równoległą do widoku. Suwak przesuwa cięcie. Tak najszybciej sprawdzisz głębokość wkrętów i luz pod wyświetlaczem.

Zatrzymaj wskaźnik na nazwie ustawienia, a dymek powie, co ono zmienia w gotowej obudowie.

## Kolejność pracy

1. Rozstaw podzespoły albo otwórz gotowy projekt.
2. **Układ**: wybierz cel i naciśnij **Zaproponuj układy**. Kliknięta propozycja trafia na planszę, Ctrl + Z ją cofa.
3. **Element**: sprawdź mocowanie, wkręty, złącza i wymiary.
4. **Obudowa**: wybierz profil i dopasuj parametry.
5. **Faktura**: wybierz powierzchnie i wzory.
6. **Kontrola**: przejrzyj uwagi. Kliknięcie uwagi zaznacza element.
7. **Przelicz bryły**, a potem **Eksport…**

## Mocowanie wyświetlacza

| Sposób | Jak ustawić w zakładce Element | Kiedy |
|---|---|---|
| Wsporniki w korpusie | Montaż: na pokrywie, sposób: **Wsporniki w korpusie** | Domyślnie. Wkręcasz od przodu |
| Wysokie słupki podstawy | Montaż: na dnie, sposób: **Słupki pod otwory**, zaznacz **Dopasuj słupki dna do okna pokrywy** | Najprostsza podstawa. Płytki pod spodem trzeba wkręcić wcześniej |
| Wyjmowana ramka | Montaż: na pokrywie, sposób: **Wyjmowana ramka** | Wyświetlacz wychodzi razem z ramką i odsłania elektronikę. Obudowa jest wyższa |
| Przez pokrywę | Montaż: na pokrywie, sposób: **Przez pokrywę, z listwą od tyłu** | Wyświetlacz schodzi razem z pokrywą. Tylko do obudów bez uszczelki |

W trzech pierwszych pokrywa jest wolna od przewodów. Wysokość dobiera się sama do okna, płytki, ekranu i elementów pod spodem.

Zakładka **Kontrola**, sekcja **Kolejność montażu**, podaje kolejne kroki i ostrzega, gdy jedna płytka zasłania wkręty drugiej.

## Wkręty

Obudowa dopasowuje się do wkrętów, które masz. Na początku listy są posiadane, przy pozostałych stoi „trzeba dokupić”. Program nie zamienia wkręta sam.

| Wkręt | Rodzaj | Otwór |
|---|---|---|
| Ø2×10 | Samogwintujący | 1,8 mm |
| Ø3×10 | Samogwintujący | 2,7 mm |
| M3×10, łeb kulisty | Metryczny, formuje gwint w tworzywie | 2,7 mm |
| M3×10 z wkładką | Metryczny w mosiężnej wkładce | według wkładki |

Gwint metryczny w samym tworzywie zużywa się po kilku–kilkunastu odkręceniach. Do pokrywy otwieranej często wybierz wkładkę.

Każdy wkręt jest sprawdzany: długość, łeb, grubość płytki, głębokość osadzenia, materiał pod końcem i dojście wkrętaka.

## Obudowa

- **Profil** ustawia wartości początkowe. **Uszczelnij** i **Wzmocnij** łączą się z każdym profilem.
- **Krawędzie**: spód podstawy i góra pokrywy mają osobno wybór ostra, faza albo zaokrąglenie, z własnym wymiarem. Promień naroży pionowych jest od nich niezależny.
- **Luzy montażowe**: ciasne, standard albo luźne, z możliwością ręcznej zmiany.
- **Wzmocnienia**: stopki słupków, skos przy dnie, pogrubienie wokół złączy, żebra, osłony złączy, nakładki TPU na naroża.
- **Pokrywa**: na wkręty, na zatrzaski albo wsuwana.
- **Projekt → Zapisz parametry jako domyślne** sprawia, że nowe obudowy zaczynają od Twoich ustawień.

## Styl terenowy

Wybierz profil **Terenowa**. Włącza razem słupy śrub, cokół, pełne żebra, uszczelkę, przykręcaną ramkę szybki i pokrywę z płaskim spodem. Każdy z tych elementów można potem wyłączyć lub zmienić w sekcjach **Wzmocnienia** i **Styl terenowy**.

Łapy do przykręcenia na ścianę lub maszt same omijają dławik i złącza, żeby wkrętak miał do nich dojście. Gdy brakuje miejsca, program o tym powie. Gabaryt podany na planszy i w raporcie zawiera łapy, objętość nie.

## Dławik kablowy

1. Przeciągnij **Dławik kablowy PG** z grupy **Złącza panelowe**.
2. W zakładce **Element** wybierz **Rozmiar** i ściankę.
3. Naciśnij **Dosuń do ścianki**.

| Rozmiar | Przewód | Otwór |
|---|---|---|
| PG7 | 3–6,5 mm | Ø12,5 mm |
| PG9 | 4–8 mm | Ø15,2 mm |
| PG11 | 5–10 mm | Ø18,6 mm |
| PG13,5 | 6–12 mm | Ø20,4 mm |
| PG16 | 10–14 mm | Ø22,5 mm |

Zakres przewodu pochodzi z karty dławików poliamidowych i zależy od marki. Najpierw wydrukuj próbnik **Gwint pod dławik**, a luz, który pasuje, wpisz w sekcji **Dławiki kablowe**. Dławik wkręcaj ręką do oporu, pod kołnierz daj podkładkę TPU.

## Szybka w przykręcanej ramce

Zakładka **Uszczelka**, sekcja **Szybka wyświetlacza**, wybór **Przykręcana ramka**.

1. Podaj grubość szybki, którą masz. Dla PET z butelki to ok. 0,3 mm; zmierz.
2. Wybierz wkręt. Program dobierze do niego wysokość ramki.
3. Uszczelka w rowek kieszeni, na nią szybka, na wierzch ramka. Wkręty dokręcaj na krzyż.

Zmieniasz szybkę na grubszą albo cieńszą? Zmień grubość i wydrukuj od nowa tylko **Ramkę szybki**. Pokrywa i uszczelka zostają.

Cienką folię wytnij z płaskiego miejsca butelki według wzornika z eksportu (plik z dopiskiem `wzornik`).

## Drukowane przyciski BOOT, EN i RST

W zakładce **Element**, sekcja **Złącza**, wybierz przy przycisku **Drukowany przycisk**.

- **Cienki** (Ø4,6 mm) mieści się także na ESP32-S3, gdzie BOOT i RST są co 5,2 mm.
- **Gruby** (Ø8 mm) może mieć regulację wkrętem Ø2×10 od dołu trzpienia.
- Główka może wystawać, być zlicowana albo zagłębiona. Zagłębioną trudno wcisnąć przypadkiem, więc pasuje do RST.
- Gdy brakuje wysokości, pojawia się przycisk **Podnieś pokrywę o … mm**.

Montaż: trzpień od zewnątrz, od środka wciśnij pierścień w rowek, ustaw wkręt, zamknij pokrywę. Drukuj na stojąco, z brimem. Przycisk nie jest szczelny.

## Diody widoczne przez pokrywę

Zaznacz płytkę z diodą. W zakładce **Element** jest sekcja **Diody na pokrywie**. Domyślnie diody są zasłonięte.

| Sposób | Jak działa | Kiedy wybrać |
|---|---|---|
| **Prześwit** | Pokrywa nad diodą ma tylko 0,6 mm, lico zostaje gładkie | Jasny materiał, dioda blisko pokrywy |
| **Światłowód** | Pręt prowadzi światło od diody na wierzch | Dioda daleko od pokrywy, np. obok koszyka 18650 |
| **Okienko** | Otwór z przezroczystą wkładką, równo z pokrywą | Gdy ma być widać samą diodę |
| **Otwór** | Zwykły otwór Ø2 | Najprościej, bez ochrony przed pyłem |

Program podaje odległość do pokrywy i radzi, który sposób pasuje.

- Ustawienie dotyczy wszystkich diod płytki. **Ustaw każdą osobno** pozwala je rozdzielić.
- Diody stojące obok siebie dostają wspólną tulejkę z **przegrodą** 0,8 mm, żeby kolory się nie mieszały.
- Pręt to domyślnie odcinek **przezroczystego filamentu 1,75 mm**. Panel i raport podają długość do ucięcia. Drukowany pręt z głową daje większą plamę, ale nie zmieści się przy diodach co 2,6 mm.
- Wkładkę okienka wklejasz od zewnątrz na stopień. Wydrukuj ją z przezroczystego filamentu albo wytnij według DXF.
- **Znak obok**: bateria, błyskawica albo własny napis. Program sam szuka wolnego miejsca.
- Faktura zostawia wokół światła gładkie pole. Jego szerokość to pas **pokręteł**.
- Płaska pokrywa stylu terenowego i pokrywa wsuwana nie mają tulejki. Filament trzyma się wtedy samej pokrywy.

Prześwit jest szczelny z natury. Okienko i światłowód trzeba wkleić.

## Koszyk 18650

W bibliotece, w grupie **Zasilanie**, są koszyki na jedno i dwa ogniwa. Dodatek sam buduje podstawę i dwie obejmy.

1. Na liście **Ogniwo** wybierz rodzaj: bez zabezpieczenia (65 mm) albo z zabezpieczeniem (70 mm). Inną długość wpisz w sekcji „Wymiary”, od 60 do 70 mm.
2. Wydrukuj próbnik **Łoże i obejma koszyka 18650**.
3. Raport z eksportu wymienia wkręty, piankę 2 mm i blaszki stykowe.

Podwójny koszyk jest równoległy.

**Ochrona.** Ogniwo bez zabezpieczenia potrzebuje osobnej płytki ochronnej 1S, a ładowarka TP4056 z bazy jej nie ma. Program przypomina o tym, dopóki nie zaznaczysz **Mam osobną płytkę ochronną**. Miejsce na nią zrobisz, wstawiając „Płytkę własną” z jej wymiarami.

## Napięcie przetwornicy

Zaznacz przetwornicę i wybierz **Napięcie** dla tego projektu.

| Moduł | Do wyboru | Jak się ustawia |
|---|---|---|
| BS01 | 5, 8, 9, 12 V | Zworkami A i B. Panel podaje, które mają być zwarte |
| MT3608 | od 5 do 28 V | Potencjometrem, według miernika |
| 5 V mini | 5 V | Na stałe |

Ustawienie trafia na początek kolejności montażu. Gdy podłączysz przewodem 12 V do wejścia opisanego jako 5 V, zakładka **Kontrola** ostrzeże.

## Wtyczki USB

Otwory są policzone na największą wtyczkę dopuszczoną przez normę: USB-C 12,35 × 6,5 mm, micro-USB 10,6 × 8,5 mm, mini-USB 11 × 8,5 mm, plus 0,3 mm luzu z każdej strony. Grubszą wtyczkę spoza normy zmierz i wpisz w sekcji „Wymiary” płytki.

## Projekt z wcześniejszej wersji

Projekt ma własne kopie podzespołów, więc po aktualizacji dodatku wygląda tak samo. Jeśli biblioteka ma nowszy opis, w zakładce **Element** jest przycisk **Odśwież z biblioteki**. Twoje wymiary i ustawienia zostaną.

## Faktury

Zakładka **Faktura** pokazuje lico obudowy z wzorem w prawdziwej skali.

1. Wybierz powierzchnię: pokrywę, jeden z boków albo dno.
2. Wybierz wzór: molet rombowy, kratka, skóra bydlęca, plaster miodu, żebra pionowe, drobne ziarno, splot techniczny. **Gładka** usuwa fakturę.
3. Ustaw podziałkę i wysokość. Podziałka to wymiar fizyczny, wzór nigdy nie rozciąga się do ścianki.

**Gładkie obramowania** mają osobną szerokość dla obrysu i zaokrągleń, styku z pokrywą, wyświetlacza, pokręteł, złączy, otworów montażowych, napisów i szczelin. Widać tylko te, które na danej powierzchni występują. Obramowanie podąża za prawdziwym kształtem krawędzi.

- **Ramka** może być płaska, wypukła albo zagłębiona.
- **Najwęższy pas wzoru** wygładza wąskie skrawki, na przykład obok wyświetlacza.
- **Jedno pole pod całym napisem** zastępuje obrys wokół każdej litery.
- **Tylko całe pola** nie zostawia obciętych rombów i sześciokątów przy krawędzi.
- **Inny układ** losuje nowy rysunek skóry lub ziarna.
- **Zastosuj ten zestaw** kopiuje ustawienia na boki albo wszędzie poza dnem.

Bryła w dokumencie zostaje gładka i parametryczna, a relief jest osobną siatką. Dzięki temu fakturę można w każdej chwili zmienić lub usunąć. Do druku używaj plików **3MF** albo **STL**. STEP zawsze zawiera gładką bryłę.

W sekcji **Siatka i druk** ustawisz limit trójkątów, dokładność i dyszę. Program ostrzega, gdy wzór jest za drobny dla dyszy.

## Układ automatyczny

Cele: objętość, wysokość, podstawa, montaż, serwis, zadane gabaryty, krótkie przewody, chłodzenie, materiał. Elementy zablokowane w zakładce **Element** nie zmienią miejsca. Złączom można narzucić ściankę.

Gdy zwykłe szukanie nie daje poprawnego układu, program próbuje drugi raz i zostawia więcej miejsca na wsporniki i śruby. Układ z błędem pokazuje tylko wtedy, gdy nie znalazł żadnego poprawnego, i mówi, co przeszkadza.

Czasem w środku brakuje miejsca na śruby pokrywy. Program proponuje wtedy układ ze śrubami na zewnątrz i pisze to na karcie propozycji. Zmienia je dopiero, gdy ją klikniesz.

## Przewody

Zaznacz dwa elementy i wybierz **Połącz przewodem**. Trasa prowadzi się sama: omija płytki i słupki, mieści łuki i poprawia się po przesunięciu elementu. Gdy dodasz lub przesuniesz punkt ręcznie, trasa staje się Twoja i program jej nie zmienia. Panel podaje długość do odcięcia.

## Pokrętła, przyciski, diody

Grupa **Elementy sterujące** w bibliotece. Element można przenieść z pokrywy na dowolną ściankę. Program robi otwór, zagłębienie, gniazdo blokady obrotu, a do osi drukowaną gałkę.

**Wszystkie wymiary tej grupy to założenia.** Zmierz swój element i popraw je w sekcji **Wymiary**, zanim cokolwiek wydrukujesz.

## Wymiary niepewne

Każdy wymiar ma źródło: pomiar, szacunek ze zdjęcia, założenie, wyliczenie albo brak. Te, które decydują o pasowaniu, trzeba zmierzyć i nacisnąć **Potwierdź**. Do tego czasu działa **eksport próbny**, a pliki mają w nazwie `PROBNY`. **Eksport końcowy** odblokuje się po potwierdzeniu.

## Próbniki

Menu **Projekt → Próbniki i próbki faktur…**

| Próbnik | Co dobierasz |
|---|---|
| Otwory Ø2, Ø3 | Średnicę otworu pod wkręt |
| Szyny, zatrzaski | Luz płytki, wysokość zaczepu |
| Uszczelka | Ścisk: cztery rowki i pasek TPU |
| Gwint pod dławik | Luz gwintu: trzy otwory rozmiaru z projektu |
| Drukowane przyciski | Luz prowadnicy: trzy luzy, cienki i gruby trzpień |
| Światła diod | Grubość prześwitu i luz otworu na filament 1,75 mm |
| Łoże i obejma 18650 | Pasowanie ogniwa, otworów i pianki |
| Plaster pokrywy | Położenie okna i otworów |
| Wycinek ścianki | Otwory USB i SMA na prawdziwej ściance |
| Wieża siedmiu faktur | Które wzory Twoja drukarka oddaje dobrze |
| Kawałek pokrywy | Fakturę i ramki z projektu na 60 × 46 mm |

Dobrane wartości wpisz w zakładce **Obudowa**, w sekcji **Drukarka i materiał**, i zapisz jako profil.

## Druk

- **Korpus**: dnem na stole, bez podpór. Faktury boków drukują się dobrze, bo ich kształt rysuje głowica w poziomie.
- **Pokrywa gładka**: licem na stole.
- **Pokrywa z płaskim spodem** (styl terenowy): licem do góry, bez podpór. Jej wzór ma płaskie wierzchołki, więc trzy warstwy wystarczą.
- **Pozostałe pokrywy z fakturą**: na krawędzi, z obramowaniem (brim) i podporami pod listwą zakładki oraz tulejkami diod. Leżąc, miałaby na relief dwie–trzy warstwy. Eksport sam ustawia ją na krawędzi; zmienisz to w sekcji **Siatka i druk**.
- Pokrywa drukowana na krawędzi łatwiej pęka wzdłuż warstw. Nie dokręcaj śrub mocno.
- **Ramka szybki**: licem na stole, bez podpór. Eksport sam ją tak układa.
- **Koszyk 18650**: podstawa dnem na stole, obejmy na boku, PETG albo ABS, 4 obrysy, bez podpór. Eksport tak je układa.
- **Uszczelki z TPU**: w zakładce **Uszczelka** naciśnij **Zapisz same części z TPU (3MF)**. Każda jest w osobnym pliku i leży płaskim spodem na stole. Jeden obrys, rzadkie wypełnienie, bez podpór.
- Obudowę uszczelnianą sprawdź w wodzie pustą, zanim włożysz elektronikę. Projekt nie ma stopnia IP.

## Uszczelka niezależna od obudowy

Polecenie **Uszczelka TPU** tworzy uszczelkę z podanych wymiarów albo z zaznaczonego szkicu z jednym zamkniętym konturem. Razem z nią powstaje bryła rowka, którą można odjąć od dowolnego modelu.

## Własne szablony

**Projekt → Zapisz jako szablon…** odkłada bieżącą obudowę do katalogu użytkownika. Po ponownym uruchomieniu FreeCAD jest w menu **Enclosure Studio**.

## Surface Studio

Nie jest potrzebne. Polecenie **Kopia do Surface Studio** przekazuje niezależną kopię części, gdy chcesz obrobić ją tam. Zmiany z Surface Studio nie wracają do projektu.
