# Enclosure Studio 0.6.1

Dodatek do FreeCAD 1.1 i nowszych, który projektuje obudowy elektroniki do druku 3D. Rozstawiasz płytki na planszy, a dodatek buduje korpus, pokrywę, mocowania, otwory złączy, faktury powierzchni i uszczelki TPU. Działa bez internetu i bez innych dodatków.

## Pierwsza obudowa

1. Zainstaluj dodatek (`dokumentacja/INSTALACJA.md`) i uruchom FreeCAD ponownie.
2. Wybierz środowisko **Enclosure Studio** i otwórz edytor pierwszą ikoną paska.
3. Przeciągnij podzespoły z biblioteki na planszę.
4. W zakładce **Obudowa** wybierz profil, na przykład **Terenowa**: grube ścianki, żebra i uszczelka.
5. W zakładce **Układ** wybierz automatyczne rozmieszczenie.
6. Zmierz wymiary oznaczone jako szacunek i potwierdź je w zakładce **Element**.
7. Naciśnij **Przelicz bryły**, wydrukuj próbniki, a potem całą obudowę.

Na początek możesz też otworzyć z menu dodatku gotowy projekt **ESP32 z akumulatorem 18650**.

Dostępne są również dwa przykłady TRAWIATOR RTK: odbiornik terenowy EA i stacja bazowa BS; wybierz je w menu dodatku. Wymiary i szczelność wymagają potwierdzenia przed drukiem.

Gotowy projekt zapiszesz jako własny szablon. Pojawi się w menu dodatku.

## Dokumentacja

| Plik | Zawartość |
|---|---|
| `dokumentacja/INSTALACJA.md` | Linux Mint, Ubuntu, Flatpak, AppImage, Windows |
| **`dokumentacja/INSTRUKCJA.pdf`** | Instrukcja obsługi: pierwsza obudowa krok po kroku, opis każdej zakładki, próbniki i druk. Otworzysz ją też z menu dodatku |
| `dokumentacja/OGRANICZENIA.md` | Czego ta wersja nie robi i czego nie sprawdzono |
| `dokumentacja/BIBLIOTEKA.md` | Jak dodać podzespół lub element sterujący |
| `dokumentacja/DOKUMENTACJA_TECHNICZNA.md` | Budowa programu, format danych, dodawanie wzorów |

Kod: LGPL-2.1-or-later. Czcionki IBM Plex i Saira Stencil One: SIL Open Font License 1.1 (licencje w `zasoby/czcionki/`).
