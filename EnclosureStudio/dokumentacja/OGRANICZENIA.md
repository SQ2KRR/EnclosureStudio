# Zakres i ograniczenia wersji 0.5.1

## Czego ta wersja nie robi

| Element | Stan |
|---|---|
| Faktura na zaokrąglonych narożach | Brak. Wzór kończy się przed zaokrągleniem, na płaskiej części ścianki |
| Faktura w pliku STEP | Brak. Relief jest w STL i 3MF, STEP zawiera gładką bryłę |
| Zwrot faktury z Surface Studio | Brak. Surface Studio dostaje niezależną kopię |
| Zawias pokrywy | Brak |
| Uszczelka wargowa i o własnym przekroju | Brak. Są prostokątna, z daszkiem, płaska, okrągła i owalna |
| Nieregularny obrys obudowy | Brak. Obudowa jest prostokątna z zaokrągleniami |
| Dławiki metryczne (M12, M16, M20) | Brak. Są tylko PG7, PG9, PG11, PG13,5 i PG16 |
| Główka przycisku przesunięta względem trzpienia | Brak. Przy krawędzi pokrywy zmieści się tylko mniejsza główka; program podaje największą |
| Światło diody w ściance bocznej | Brak. Prześwit, światłowód i okienko działają tylko w pokrywie |
| Koszyk 2×18650 szeregowy | Brak. Podwójny jest równoległy, bo ładowarka TP4056 obsługuje jedno ogniwo |
| Uszczelka ze sznura | Brak w tej wersji. |
| Płytka ochronna do ogniwa w bibliotece | Brak wymiarów. Wstaw „Płytkę własną” i wpisz je |
| Szczelny drukowany przycisk | Brak. W obudowie z uszczelką program ostrzega |
| Kreator krok po kroku | Brak. Planowane w kolejnych wydaniach. Pierwszą obudowę prowadzi krok po kroku instrukcja PDF |
| Instrukcja w programie | Brak. PDF otwiera się w przeglądarce dokumentów systemu |
| Uchwyty na przewody | Brak. Trasa, długość, łuki i kolizje są liczone |
| Automatyczne piętrowanie na półkach | Brak. Automat wykorzystuje miejsce pod wyświetlaczem, a półkę wybierasz ręcznie |
| Obliczenia cieplne | Brak. Cel „Lepsze chłodzenie” tylko zwiększa odstępy i odsuwa elementy spod innych |
| Obliczenia wytrzymałościowe | Brak. Wzmocnienia to sprawdzone rozwiązania konstrukcyjne bez obliczeń nośności |

## Co działa z zastrzeżeniem

- **Elementy sterujące** (enkoder, potencjometr, przyciski, przełączniki, dioda, światłowód) mają wymiary założone, nie zmierzone. Popraw je przed drukiem.
- **Limit trójkątów** rozrzedza siatkę tylko do kroku 0,4 mm. Bardzo duża ścianka może go przekroczyć i program o tym powie. W wersji 0.2.0 obudowa 200 × 150 × 60 mm z pięcioma fakturami i podniesionym limitem liczyła się ok. 95 s i zajęła ok. 0,9 GB pamięci.
- **Budowa brył** trwa kilka sekund, z fakturami kilkanaście. Pasek pokazuje postęp, a **Przerwij** działa między krokami, więc reakcja może się opóźnić o czas jednego kroku.
- **Układ automatyczny** daje dobre propozycje, ale nie dowodzi, że są najlepsze. W losowej próbie wszystkie 120 zestawów po 3–7 podzespołów dostały układ bez błędów, ale to nie gwarancja dla każdego.
- **Kontrola na planszy** używa prostopadłościanów. Dokładne przenikanie części liczone jest przy przeliczaniu brył.
- **Płytki obrócone o dowolny kąt** ustawisz ręcznie. Automat używa tylko 0, 90, 180 i 270°.
- **Siła docisku i ugięcie pokrywy** to szacunki rzędu wielkości.
- **3MF** zapisuje każdą część osobno, bez kolorów i ustawień druku.
- **Wzory porównano z Surface Studio 1.0.1-beta.4.** Plaster miodu ma tę samą sieć, a splot ten sam przeplot 2/2. Skóra i ziarno są tu dokładniejsze i wyglądają inaczej niż tam.
- **Ramka szybki jest wysoka**, ok. 8 mm nad pokrywą albo 10 mm z podestem, bo ma schować wkręt długości 10 mm. Z krótszym wkrętem program sam ją obniży.
- **Ramka zasłania ekran przy patrzeniu z dużego ukosu.** Jej okno rozchyla się ku górze, ale pełnego kąta nie zachowuje.
- **Płytki z bazy** mają część wymiarów ze zdjęć. Rozstaw otworów uznano za przyjęty, reszta czeka na potwierdzenie.

## Czego nie sprawdzono

- Żadna część nie została wydrukowana ani przymierzona do Twoich płytek.
- Nie wiadomo, jak Twoja drukarka odda najdrobniejsze wzory. Do tego służy wieża faktur.
- Otwór 2,7 mm pod M3×10 bez wkładki to przeliczenie z Twojej praktyki z Ø2, a nie pomiar.
- Szczelności nie badano. Projekt nie ma stopnia IP. Dotyczy to uszczelki, ramki szybki i dławika.
- Gwintu PG nie wkręcano w wydruk. Luz 0,15 mm na stronę to punkt startowy do próbnika.
- Drukowanych przycisków nie sprawdzono na prawdziwym mikroprzycisku. Skok 0,25 mm to wartość typowa.
- Świateł diod nie sprawdzono na wydruku: ani jasności, ani tego, czy kolory się nie mieszają. Grubość 0,6 mm to punkt startowy do próbnika.
- Koszyka 18650 nie wydrukowano. Siła docisku pianki i wysokość sprężyny na blaszkach są nieznane.
- Ładowarki TP4056 i przetwornic nie sprawdzano elektrycznie. Ustawienie zworek podano według nadruku, dlatego zawsze zmierz wyjście.
- Kontrola napięcia porównuje tylko dwa końce przewodu narysowanego wprost od wyjścia przetwornicy do wejścia płytki. Nie zna prądu, spadków ani połączeń przez przełącznik.
- Otworów USB nie sprawdzono z prawdziwą wtyczką. Do tego służy próbnik z wycinkiem ścianki.
- Szybki z butelki nie próbowano. Nie wiadomo, czy wygięty PET ułoży się równo na uszczelce.
- Dodatku nie uruchamiano w prawdziwym Flatpaku, AppImage, Linux Mint ani Windows.
- Wpływu obudowy na zasięg WiFi i odbiór GNSS nie mierzono.
