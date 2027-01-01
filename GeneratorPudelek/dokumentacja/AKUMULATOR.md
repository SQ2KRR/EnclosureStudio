# Akumulator z tyłu obudowy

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

Komora nie działa razem z uszami do ściany ani z nakładkami TPU na naroża; program sam je wyłącza, gdy wybierasz akumulator.
