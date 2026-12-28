# Komory bateryjne i kompaktowe dekielki — 3.0

## Dekielki
W edytorze wybierz Rura. Dla lewego i prawego końca niezależnie wybierz:
- Na wkręty — szeroki kołnierz (dotychczasowe rozwiązanie).
- Na wkręty — kompaktowy płaski.
- Na wkręty — stożek.
- Na wkręty — końcówka sondy.
- Na wkręty — półkulisty.

Kompaktowe warianty zachowują średnicę korpusu; osiowe otwory i wgłębienia pod łeb korzystają z wkręta pokrywy wybranego w projekcie. Materiał na gwint znajduje się w lokalnych słupkach, po wewnętrznej stronie rury. Program próbuje wydłużyć rurę i znaleźć obrót, dla którego słupki nie zasłonią przekroju elektroniki i szyn. Jeśli nie znajdzie, pokazuje ostrzeżenie — trzeba sprawdzić drogę wsuwania, wybrać inne wkręty lub zwiększyć średnicę. Gdy w stożku ma znaleźć się złącze, program informuje, że użyje płaskiego wariantu. W sondzie domyślnie końcówka Ø8 mm, długość 8 mm i ślepa kieszeń Ø5 mm; wszystkie te wymiary oraz długość stożka można regulować w trybie zaawansowanym (sekcja Stożek i sonda). Program ogranicza średnice, by ominąć wkręty i zachować ściankę, oraz zgłasza korektę. Uszczelka płaska z TPU jest opcjonalna; śruby pozostają wewnątrz jej obwodu.

Wzory powierzchni rury nadal nie są liczone przez ten generator. Gładkie bryły można przekazać do edycji powierzchni w FreeCAD, ale pasowanie fakturowanego elementu trzeba sprawdzić oddzielnie.

## Komora
W górnym menu Generator Pudełek albo w menu narzędzi edytora wybierz „Komora bateryjna…”.
1. Wybierz 18650, 26650 albo AA (również NiMH) i 1–3 ogniwa ułożone osiowo.
2. Zmierz średnicę i długość posiadanych ogniw; w razie potrzeby zmień wymiary nominalne.
3. Ustaw luz średnicowy i wymiary posiadanych metalowych styków oraz sprężyny po ściśnięciu. Wpisz 0 dla samej blaszki, ale sprawdź wówczas zapewnienie docisku — płaski styk sam nie kompensuje rozrzutu długości ogniw.
4. Wybierz gwint 2 mm lub bagnet 45°, monetę, uchwyt lub żłobki. Zmień luz zamka stosownie do wydruku.
5. Ustaw przekrój O-ringu i nominalny ścisk (0 mm wyłącza rowek). Średnica wewnętrzna podana przez kreator jest wymiarem orientacyjnym, wymagającym doboru faktycznego pierścienia i sprawdzenia według danych producenta.
6. Zapisz JSON, aby ponownie edytować parametry. Przyciskiem Utwórz bryły otwórz osobny dokument FreeCAD z korpusem, korkiem i krążkiem izolacyjnym. Zapisz FCStd; części eksportuj pojedynczo standardową funkcją FreeCAD (STL, STEP itp.). Zmontowane bryły leżą na osi Z; można przesunąć kopie na stół drukarki. Krążek jest osobną wkładką, nie metalowym stykiem.

## Montaż i bezpieczeństwo
- W dnie osadź blaszkę lub sprężynę z przewodem przeprowadzonym przez otwór. Korpus zawiera drugi wzdłużny kanał w ściance, z wylotem poniżej zamka. Oba przewody wychodzą przez dno.
- Drugi styk osadź w kieszeni krążka izolacyjnego i poprowadź izolowany przewód na bok w jego rowku. Krążek jest osobny, dzięki czemu nie obraca się wraz z korkiem. Pozostaw odpowiedni zapas przewodu do wyjęcia krążka i wymiany ogniw; zabezpiecz przed przetarciem. Nie przyklejaj krążka do obracającego się korka.
- Włóż ogniwa bez wciskania. Sprawdź biegunowość, docisk i brak zwarcia. W przypadku Li-ion stosuj ogniwa odpowiednie do łączenia szeregowego, właściwy układ ochrony i ładowania dobrany do liczby ogniw. Nie ładuj baterii jednorazowych. Komora nie zastępuje zabezpieczeń elektrycznych.
- O-ring jest uszczelnieniem zamknięcia, nie zapewnia szczelności całego urządzenia. Wyprowadzenia pozostają otwarte; nie uszczelniaj ich w sposób tworzący zamknięty zbiornik ciśnieniowy. Przewody nie stanowią certyfikowanego odpowietrznika ogniw. Bagnet ma opór końcowy, ale bez dodatkowego zatrzasku; do urządzeń narażonych na wibracje najpierw sprawdź odporność na samoodkręcenie.
- Sprawdź gwint i bagnet na pustej komorze, bez ogniw. Do prób drukuj skrócony fragment zamka, dopiero potem cały korpus. Nie potwierdzono żadnego stopnia IP ani trwałości elementów.
