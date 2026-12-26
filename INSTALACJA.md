# Instalacja

Potrzebny jest FreeCAD 1.1 lub nowszy. Dodatek nie pobiera niczego z sieci. Korzysta z biblioteki numpy; gdyby jej zabrakło, program to powie. W Linux Mint i Ubuntu jest w pakiecie `python3-numpy`.

Instalator działa wewnątrz FreeCAD i pyta go o katalog danych użytkownika. Dodatek trafia więc w jedno miejsce, to, z którego Twój FreeCAD naprawdę korzysta.

## Linux Mint i Ubuntu

1. Rozpakuj całe archiwum `EnclosureStudio.zip`.
2. Zamknij FreeCAD.
3. Otwórz terminal w rozpakowanym folderze i wpisz:

```bash
bash zainstaluj_linux.sh
```

Skrypt szuka pakietu systemowego, Flatpaka i plików AppImage. Gdy znajdzie kilka wersji, zapyta, którą wybrać. Plik AppImage z innego miejsca podaj wprost:

```bash
bash zainstaluj_linux.sh ~/Programy/FreeCAD.AppImage
```

## Windows

1. Rozpakuj całe archiwum. Nie uruchamiaj plików z podglądu ZIP.
2. Zamknij FreeCAD.
3. Kliknij dwukrotnie `zainstaluj_windows.bat`.

## Każdy system: makro

Gdy skrypt nie znajdzie FreeCAD albo Flatpak nie ma trybu tekstowego:

1. Uruchom FreeCAD i otwórz w nim plik `Zainstaluj.FCMacro` z rozpakowanego folderu.
2. Naciśnij **Wykonaj makro**. Okno pokaże katalog instalacji.
3. Uruchom FreeCAD ponownie.

## Ręcznie

Otwórz **Widok → Panele → Konsola Pythona** i wpisz:

```python
App.getUserAppDataDir()
```

Do podanego katalogu, do folderu `Mod`, skopiuj folder `EnclosureStudio`. Zwykle są to:

| Wersja FreeCAD 1.1 | Katalog |
|---|---|
| Pakiet systemowy, AppImage | `~/.local/share/FreeCAD/v1-1/Mod/` |
| Flatpak | `~/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/` |
| Windows | `%APPDATA%\FreeCAD\v1-1\Mod\` |

## Aktualizacja

Uruchom instalator nowej wersji. Poprzednia trafi do `EnclosureStudio/kopie_dodatku` w katalogu danych FreeCAD. Żeby do niej wrócić, usuń `Mod/EnclosureStudio` i przenieś tam kopię pod tą samą nazwą.

Własne podzespoły i profile drukarki leżą w katalogu danych, w folderze `EnclosureStudio`. Instalator ich nie rusza.

Projekty z wersji 0.1.x otwierają się z tymi samymi wymiarami. Zmienia się tylko skos pod zewnętrznymi uszami śrub, bo stary dawał wadliwą siatkę. Stara faza jest zamieniana na dwie niezależne krawędzie, podstawy i pokrywy. Projekty z 0.2.0 dają te same bryły; wyjątkiem jest drukowany przycisk BOOT lub RST, który ma nową budowę. Projekty z 0.3.0 i 0.4.0 otwierają się bez zmian. Projekt z 0.4.0 lub 0.5.0 nie otworzy się w wersji starszej niż 0.4.0, więc przed aktualizacją zachowaj kopię ważnych plików.

## Odinstalowanie

Usuń folder `EnclosureStudio` z katalogu `Mod`. Zapisane pliki FCStd otworzą się dalej z gotowymi bryłami, tylko bez możliwości edycji.

## Co sprawdzono

Instalator uruchomiono w FreeCAD 1.1.3 i 26.3 na Ubuntu 24.04. Ścieżki Flatpaka i AppImage przećwiczono na podstawionych programach o takich samych poleceniach. Prawdziwego Flatpaka, prawdziwego AppImage, Linux Mint i Windows nie miałem do dyspozycji. Jeśli coś tam nie zadziała, użyj makra.
