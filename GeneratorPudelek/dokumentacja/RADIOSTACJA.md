# Radiostacja i gałki

Obudowa do własnego TRX-a, odbiornika albo wzmacniacza: prostokątny profil z szynami, z przodu ekran i pokrętła, z tyłu anteny i zasilanie, a w środku płytki na szufladach. Takiej obudowy jeszcze nie drukowano. Zacznij od próbników i jednej gałki.

![Radiostacja z pałąkiem jako podstawką i jako rękojeścią](obrazy/radiostacja.webp)

*Model z programu, nie zdjęcie wydruku. Z lewej rączki moletowane i pałąk jako podstawka, z prawej rączki gładkie i pałąk podniesiony.*

## Pierwsza radiostacja

1. Wybierz **Menu → Obudowa krok po kroku…**, kształt **Radiostacja**, a w następnym kroku **Wstaw przykładowy zestaw TRX**. Liczby elementów zmienisz plusem i minusem.
2. Nad planszą wybierasz ściankę: **Przód, Tył, Góra, Spód, Lewy bok, Prawy bok**, numer szuflady albo **Całość**.
3. Element przeniesiesz na inną ściankę w zakładce **Element**, w polu **Ścianka albo szuflada**. Zero planszy to środek ścianki.
4. **Rozłóż wszystko od nowa** układa całość, a **Ułóż tylko tę ściankę** jedną stronę. Zablokowane elementy zostają na miejscu.
5. Zmierz suwmiarką wymiary oznaczone jako założenie, zwłaszcza otwory gniazd i osie.
6. Naciśnij **Przelicz bryły**, a potem **Eksport**. Z pałąkiem i moletowanymi rączkami liczy się to ok. 1–2 minut.

## Co wybierasz

| Ustawienie | Wybór |
|---|---|
| Pod spodem | składana podpórka i nóżki, przykręcane nóżki TPU, miejsce na nóżki samoprzylepne, gładki spód |
| Uchwyt na bokach | bez uchwytu, pałąk (podstawka i rękojeść), kabłąk do przykręcenia |
| Rączki z przodu | bez rączek, moletowane, gładkie |
| Otwory na bokach | M4, M5, M6, M8; jeden albo dwa na bok |
| Gwint | nakrętka od środka, mosiężna wkładka, otwór do nagwintowania |
| Wentylacja | brak, góra i boki, góra i spód; tylko bez uszczelnienia |
| Szuflady | od 1 do 10 |

Profil **Terenowa**, **Wzmocniona** albo **Uszczelniana** daje słupy śrub na narożach, żebra i uszczelki TPU obu paneli, gniazd, gałek, szybki ekranu i głośnika.

## Pałąk: podstawka i rękojeść

Pałąk obraca się na bokach co 15°. Na dole podpiera przód, u góry jest rękojeścią. Położenia pilnują zęby na tarczach, a śruba tylko je dociska, więc nie złoży się pod ciężarem.

- **Zdejmowanie:** odkręć dwa pokrętła i rozchyl ramiona.
- **Zmiana położenia:** poluzuj oba pokrętła o dwa obroty, przestaw i dokręć, aż zęby wejdą do końca.
- **Stal w rękojeści:** pręt gwintowany M6 albo M8 skręca oba ramiona. Gdy tworzywo pęknie, radiostacja dalej wisi na stali. Zostaw go włączonego.
- **Masa:** wpisz ją w polu **Masa gotowej radiostacji**. Program sprawdza rękojeść dla trzykrotnie większego obciążenia. To szacunek, a nie dowód wytrzymałości.

> **Zanim podniesiesz radiostację,** obciąż pałąk na próbę trzykrotnością jej masy, nad miękkim podłożem. Powtórz próbę po upadku i po lecie w nagrzanym samochodzie: PETG mięknie ok. 70–80 °C, PLA ok. 55–60 °C.

## Rączki z przodu

Dwie grube rączki po bokach panelu, jak w sprzęcie do szafy rack. Trzymają je śruby M5 od środka panelu i nakrętki schowane w słupkach. Rączki wystają dalej niż gałki, więc chronią je przy upadku.

## Generator gałek

Otwórz **Narzędzia → Generator gałek…** albo w zakładce **Element** naciśnij **Zaprojektuj gałkę…**. Generator działa też bez obudowy.

![Dwanaście wzorów gałek](obrazy/galki.webp)

- **12 gotowych wzorów:** strojenie z oponą TPU albo korbką, moletowana, ze skalą 0–10, mała z kołnierzem, klasyczna, zwężana, strzałka, gwiazda, sześciokąt, krata, gładka.
- **Osie:** 6 mm ze ścięciem, okrągła albo z 18 rowkami, 6,35 mm, 4 mm i własna.
- **Trzymanie:** na wcisk, wcisk z żeberkami, śruba M3 z nakrętką, śruba M3 w tworzywie.
- **Dodatki:** wskaźnik w innym kolorze, dołek na palec, komora na obciążnik, dzięki której duża gałka kręci się dalej sama.

Najpierw wydrukuj jedną gałkę i załóż ją na oś. Gdy wchodzi za ciasno, powiększ **Luz osi na stronę** o 0,05 mm.

## Druk

Zacznij od próbnika: **Narzędzia → Próbniki i próbki faktur… → Zęby pałąka i gwint na boku radiostacji**. Wciśnij nakrętkę, przyłóż ramię i skręć je pokrętłem. Zęby mają wejść do końca, a ramię nie może się kiwać. Poprawkę wpisz w polu **Luz zębów pałąka**. Próbka boku stoi na wąskiej krawędzi, więc włącz w slicerze obrzeże.

Program sam obraca części do eksportu. Największe w przykładowym TRX-ie: profil 228 × 150 × 142 mm i pałąk 254 × 192 × 36 mm. Na stole 256 mm pałąk mieści się na styk, więc sprawdź w slicerze, czy nie wchodzi w strefę czyszczenia dyszy.

| Część | Ułożenie | Podpory |
|---|---|---|
| Profil | na tylnym końcu | nie |
| Panel tylny | licem na stole | nie |
| Panel z ekranem w ramce | licem do góry | tak, od stołu |
| Pałąk | na płaskim boku rękojeści i ramion | nie |
| Rączki | na płaskim boku | nie |
| Gałki | czołem albo podstawą na stole, program wybiera lepszą stronę | nie |

Pałąk, rączki i ich pokrętła drukuj z PETG albo ASA, z co najmniej 5 obrysami i wypełnieniem 40%. Płaskie ułożenie jest celowe: warstwy biegną wzdłuż ramion, a nie w poprzek siły.

## Składanie

Kolejność kroków z listą śrub, nakrętek i pręta program zapisuje przy eksporcie. W skrócie: nakrętki w boki profilu, uszczelka i tylny panel, szuflady od przodu do oporu, przewody, uszczelka i przedni panel, na końcu uchwyty.

## Gdy czegoś brakuje

- **Element zachodzi na szyny szuflad:** odsuń go od boku panelu albo wpisz większą szerokość radiostacji.
- **Podpórka się nie mieści:** zmniejsz kąt albo wybierz same nóżki.
- **Za mało miejsca na dłoń:** podwyższ radiostację albo powiększ wysięg rączek.
- **Woda:** głośnik za kratką przepuszcza wodę. Wklej za nią membranę akustyczną. Stopnia IP nikt nie potwierdził.
