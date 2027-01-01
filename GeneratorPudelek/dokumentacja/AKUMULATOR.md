# Akumulator z tyłu obudowy

Są dwa układy: **pudełko**, w którym akumulator siedzi pod całym dnem, i [płaska radiostacja](#płaska-radiostacja), w której leży w tylnym narożu.

> Komory nikt jeszcze nie wydrukował ani nie obciążył. Pasuje w programie, a z prawdziwym akumulatorem zacznij od kasety ze wsuwkami.

![Trzy gotowe obudowy z akumulatorem](obrazy/akumulatory.webp)

Akumulator wsuwa się w osobną komorę przykręconą pod dno pudełka, czyli po przeciwnej stronie niż pokrywa z ekranem. Komora ma ten sam obrys co obudowa. Tył akumulatora kończy się równo ze ścianką, a spód chowa się 0,5 mm w komorze, więc obudowa stoi na komorze, a nie na akumulatorze.

## Jak zacząć

- **Gotowa obudowa:** naciśnij **Z akumulatorem** na górze panelu i kliknij obrazek.
- **Własna obudowa:** w kroku **Akumulator z tyłu** kliknij swój akumulator. Obudowa urośnie do jego wielkości. Potem użyj **Zaproponuj układ…**, bo płytki muszą ominąć okno na przewody w dnie.

| Gotowa obudowa | Akumulator | Wymiary |
|---|---|---|
| Sterownik z DeWaltem | DCB182, 4 Ah | 87 × 131 × 113 mm |
| Zasilacz przenośny X20V | PAP 20 B3, 4 Ah | 97 × 137 × 133 mm |
| Terenowa X20V | PAP 204 A1, 4 Ah | 107 × 132 × 143 mm |

## Najpierw zmierz

W zakładce **Element** potwierdź wymiary oznaczone jako szacunek.

- **DeWalt:** A, B, C i D na szynie oraz długość, szerokość i wysokość akumulatora.
- **Parkside:** długość akumulatora, wysokość od płyty szyny do spodu i miejsce, w którym podnosi się obudowa przycisku. W PAP 204 A1 także szerokość.

Przed pomiarem zaklej styki taśmą. Dwa styki zwarte suwmiarką to zwarcie akumulatora.

## Druk

| Część | Ułożenie | Materiał |
|---|---|---|
| Komora | zamkniętym końcem na stole, otwarciem do góry | PETG, ABS albo ASA, co najmniej 4 obrysy |
| Kaseta | kołnierzem na stole | jak komora |
| Klamra | tak, jak ją zapisuje program | jak komora |
| Dwie uszczelki | płasko | TPU |

Program zapisuje części już ułożone. Komora ma na stole ok. 131–137 mm wysokości, więc daj jej brim. Zaprojektowano ją bez podpór; najdłuższy most ma ok. 31 mm.

**Kolejność:** kaseta z klamrą, przymiarka do akumulatora, potem komora, a na końcu obudowa.

## Składanie

1. Zaciśnij przewody w dwóch męskich wsuwkach 6,3 × 0,8 mm i wciśnij je w kasetę.
2. Załóż klamrę i zalej szczeliny wsuwek neutralnym silikonem.
3. Połóż uszczelkę w rowku komory i przykręć kasetę: 6× M3×10.
4. Połóż uszczelkę na kasecie, przełóż przewody przez okno w dnie i przykręć komorę od środka obudowy śrubami M3×10. Ich liczbę podaje zakładka **Kontrola**.
5. Dopiero teraz włóż płytki.
6. Zmierz bieguny miernikiem, zanim cokolwiek podłączysz.

## Bezpieczeństwo

- **Bezpiecznik** tuż za stykami, dobrany do poboru prądu.
- **Odcięcie** przy ok. 15 V. Akumulator może nie mieć własnego zabezpieczenia przed rozładowaniem.
- **Bieguny:** DeWalt i Parkside mają plus po przeciwnych stronach. Znaki są wygrawerowane na kasecie.
- **DeWalt:** używaj tylko skrajnych styków. W środkowych szczelinach są po dwa styki jeden nad drugim i wsuwka zwarłaby ogniwo.
- Pierwszą próbę zrób przy 5 A przez 10 minut i sprawdź, czy styki się nie grzeją.

## Płaska radiostacja

![Trzy płaskie zestawy, z przodu i z tyłu](obrazy/plaskie.webp)

Akumulator leży na boku w tylnym narożu i kończy się równo z bokiem, górą i tyłem. Obok stoi **skrzynka tylna** z panelem na gniazda i radiator.

| Zestaw | Akumulator | Szerokość × wysokość × głębokość |
|---|---|---|
| Płaska | Parkside PAP 20 B3 | 229 × 97 × 167 mm |
| Płaska terenowa | Parkside PAP 204 A1 | 229 × 93 × 167 mm |
| Płaski zasilacz | DeWalt DCB182 | 229 × 87 × 153 mm |

To wymiary bez pałąka, radiatora i brzegu przedniego panelu. Z tym brzegiem przód jest o ok. 20 mm szerszy i wyższy.

- **Gotowa:** naciśnij **Z akumulatorem** i wybierz obrazek z górnego rzędu.
- **Własna:** w kroku **Akumulator z tyłu** kliknij akumulator i stronę. Radiostacja urośnie, gdy będzie za mała.

**Druk:** profil stoi na tylnej ścianie i ma 252 mm szerokości, więc na stole 256 mm ustaw go dokładnie pośrodku. Skrzynka stoi na dnie, otwarta do góry, a komora na boku, zamkniętym końcem na stole. Przedni panel z ekranem w ramce leży licem do góry i potrzebuje podpór od stołu.

**Kolejność składania:**

1. Złóż kasetę ze wsuwkami i przykręć ją do komory.
2. Przykręć komorę i skrzynkę od środka pustego profilu. Potrzebny jest wkrętak z ostrzem co najmniej 120 mm.
3. Zamocuj gniazda i radiator na panelu tylnym, przeciągnij przewody przez okno i zamknij panel. Pod łby śrub daj podkładki gumowe M3.
4. Wsuń szuflady od przodu, połącz przewody i zamknij przód.
5. Przyklej nóżki: dwie pod profilem, jedną pod komorą i jedną pod skrzynką.

**Radiator** jest prawdziwy, aluminiowy, do kupienia. Zmierz swój i wpisz wymiary w zakładce **Element**. Panel z PETG mięknie przy ok. 70 °C.

**Zanim podniesiesz radiostację za pałąk,** obciąż go na próbę. Sam akumulator waży ok. 0,6–0,7 kg i siedzi z tyłu, więc sprawdź też, czy całość nie przechyla się na nóżkach.

---

Komora pod pudełkiem nie działa razem z uszami do ściany ani z nakładkami TPU na naroża; program sam je wyłącza, gdy wybierasz akumulator.
