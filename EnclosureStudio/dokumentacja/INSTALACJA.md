# Instalacja

Potrzebny jest FreeCAD 1.1 lub nowszy. Dodatek nie pobiera niczego z sieci. Korzysta z biblioteki numpy; gdyby jej zabrakło, program to powie. W systemowym FreeCAD na Linux Mint i Ubuntu jest w pakiecie `python3-numpy`. Instalowanie tego pakietu w systemie nie udostępnia go automatycznie w Flatpaku ani AppImage.

Instalator działa wewnątrz FreeCAD i pyta go o katalog danych użytkownika. Dodatek trafia więc w jedno miejsce, to, z którego Twój FreeCAD naprawdę korzysta.

## Linux Mint i Ubuntu

1. Rozpakuj cały ZIP (także archiwum źródłowe wydania z GitHuba).
2. Zamknij FreeCAD.
3. Otwórz terminal w folderze zawierającym `zainstaluj_linux.sh` oraz podfolder `EnclosureStudio` i wpisz:

```bash
bash zainstaluj_linux.sh
```

Skrypt szuka pakietu systemowego, Flatpaka i plików AppImage. Gdy znajdzie kilka wersji, zapyta, którą wybrać. Plik AppImage z innego miejsca podaj wprost:

```bash
bash zainstaluj_linux.sh "$HOME/Programy/FreeCAD.AppImage"
```

## Windows

1. Rozpakuj całe archiwum. Nie uruchamiaj plików z podglądu ZIP.
2. Zamknij FreeCAD.
3. Kliknij dwukrotnie `zainstaluj_windows.bat`.

## Każdy system: makro

Gdy skrypt nie znajdzie FreeCAD albo Flatpak nie ma trybu tekstowego:

1. Uruchom FreeCAD i otwórz w nim plik `Zainstaluj.FCMacro` z rozpakowanego folderu.
2. Wybierz **Makrodefinicje → Wykonaj makrodefinicję**. Okno pokaże katalog instalacji.
3. Uruchom FreeCAD ponownie.

## Ręcznie

Otwórz **Widok → Panele → Konsola Pythona** i wpisz:

```python
App.getUserAppDataDir()
```

Zamknij FreeCAD. Jeśli istnieje poprzedni `Mod/EnclosureStudio`, przenieś go do kopii zapasowej **poza Mod** (nie nakładaj plików nowej wersji na stare). Do podanego katalogu, do folderu `Mod`, skopiuj folder `EnclosureStudio` z rozpakowanego ZIP. Zwykle są to:

| Wersja FreeCAD 1.1 | Katalog |
|---|---|
| Pakiet systemowy, AppImage | `~/.local/share/FreeCAD/v1-1/Mod/` |
| Flatpak | `~/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/` |
| Windows | `%APPDATA%\FreeCAD\v1-1\Mod\` |

### Przykład: FreeCAD 26.3 w Flatpaku

Jeśli konsola Pythona rzeczywiście wskazuje katalog `~/.var/app/org.freecad.FreeCAD/data/FreeCAD/v26-3/`, przejdź w terminalu do folderu rozpakowanego ZIP. Zamknij FreeCAD i przenieś poprzednią kopię poza `Mod`, a następnie:

```bash
mod="$HOME/.var/app/org.freecad.FreeCAD/data/FreeCAD/v26-3/Mod"
mkdir -p "$mod" && cp -a EnclosureStudio "$mod/"
```

Nie wykonuj kopiowania na istniejący folder dodatku. Dla innej wersji FreeCAD użyj ścieżki odczytanej z konsoli. Uruchom FreeCAD ponownie.

## Aktualizacja

Uruchom instalator nowej wersji. Poprzednia trafi do `EnclosureStudio/kopie_dodatku` w katalogu danych FreeCAD. Żeby do niej wrócić, usuń `Mod/EnclosureStudio` i przenieś tam kopię pod tą samą nazwą.

Własne podzespoły i profile drukarki leżą w katalogu danych, w folderze `EnclosureStudio`. Instalator ich nie rusza.

Projekty z wersji 0.1.x otwierają się z tymi samymi wymiarami. Zmienia się tylko skos pod zewnętrznymi uszami śrub, bo stary dawał wadliwą siatkę. Stara faza jest zamieniana na dwie niezależne krawędzie, podstawy i pokrywy. Projekty z 0.2.0 dają te same bryły; wyjątkiem jest drukowany przycisk BOOT lub RST, który ma nową budowę. Projekty z 0.3.0, 0.4.0 i 0.5.0 można otworzyć w nowszej wersji. Projekty 0.6.0 i 0.6.1 używają schematu 5 i nie otworzą się w 0.5.1 ani starszej (schemat 4 lub niższy). Wersja 0.6.1 pokazuje komunikat o wymaganej wersji dodatku. Przed aktualizacją zachowaj kopię ważnych plików.

## Odinstalowanie

Usuń folder `EnclosureStudio` z katalogu `Mod`. Zapisane pliki FCStd otworzą się dalej z gotowymi bryłami, tylko bez możliwości edycji.

## Co sprawdzono

Instalator uruchomiono w FreeCAD 1.1.3 i 26.3 na Ubuntu 24.04. Ścieżki Flatpaka i AppImage przećwiczono na podstawionych programach o takich samych poleceniach. Automatyczny instalator nie został potwierdzony na rzeczywistym Flatpaku, AppImage, Linux Mint ani Windows. Ręczna instalacja w katalogu v26-3/Mod sprawdziła się przy wcześniejszych wersjach na Linux Mint/Flatpak. Jeśli skrypt nie zadziała, użyj makra lub metody ręcznej.
