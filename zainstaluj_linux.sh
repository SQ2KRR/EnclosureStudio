#!/bin/bash
# Znajduje FreeCAD (pakiet systemowy, Flatpak, AppImage) i uruchamia w nim instalator.
# Katalog docelowy podaje sam FreeCAD, więc dodatek trafia dokładnie w jedno miejsce.
#
#   ./zainstaluj_linux.sh                         wyszukuje samodzielnie
#   ./zainstaluj_linux.sh ~/Pobrane/FreeCAD.AppImage   używa wskazanego pliku

tu="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
skrypt="$tu/GeneratorPudelek/instalator/instaluj.py"
[ -f "$skrypt" ] || skrypt="$tu/instaluj.py"
[ -f "$skrypt" ] || { echo "Nie ma pliku instaluj.py. Rozpakuj całe archiwum i spróbuj ponownie."; exit 1; }

# Bez kodowania UTF-8 Python w FreeCAD nie odczyta ścieżek z polskimi literami.
case "${LC_ALL:-${LC_CTYPE:-$LANG}}" in *UTF-8*|*utf8*|*UTF8*) ;; *) export LC_ALL=C.UTF-8 ;; esac

opisy=(); rodzaje=(); cele=()
dodaj() { opisy+=("$1"); rodzaje+=("$2"); cele+=("$3"); }

szukaj_systemowego() {
    local p
    for p in freecadcmd FreeCADCmd freecad.cmd freecadcmd-python3; do
        if command -v "$p" >/dev/null 2>&1; then dodaj "pakiet systemowy ($(command -v "$p"))" systemowy "$(command -v "$p")"; return; fi
    done
}

szukaj_flatpaka() {
    command -v flatpak >/dev/null 2>&1 || return
    local id
    for id in org.freecad.FreeCAD org.freecadweb.FreeCAD; do
        flatpak info "$id" >/dev/null 2>&1 && dodaj "Flatpak ($id)" flatpak "$id"
    done
}

szukaj_appimage() {
    local k plik
    for k in "$HOME/Applications" "$HOME/Aplikacje" "$HOME/Programy" "$HOME/Pobrane" "$HOME/Downloads" "$HOME/Pulpit" "$HOME/Desktop" "$HOME/bin" "$HOME/.local/bin" /opt; do
        [ -d "$k" ] || continue
        while IFS= read -r plik; do dodaj "AppImage ($plik)" appimage "$plik"; done < <(find "$k" -maxdepth 2 -iname "freecad*.appimage" -type f 2>/dev/null | sort)
    done
}

uruchom() {
    case "$1" in
        systemowy) "$2" "$skrypt" </dev/null ;;
        appimage) [ -x "$2" ] || chmod +x "$2"; "$2" freecadcmd "$skrypt" </dev/null ;;
        flatpak)
            local polecenie
            polecenie="$(flatpak run --command=sh "$2" -c 'command -v freecadcmd || command -v FreeCADCmd' </dev/null 2>/dev/null | tail -n 1)"
            [ -n "$polecenie" ] || { echo "W tym Flatpaku nie ma trybu tekstowego FreeCAD. Użyj pliku Zainstaluj.FCMacro."; return 1; }
            flatpak run --filesystem="$tu:ro" --command="$polecenie" "$2" "$skrypt" </dev/null ;;
    esac
}

if [ -n "$1" ]; then
    [ -f "$1" ] || { echo "Nie ma pliku: $1"; exit 1; }
    case "$1" in
        *.AppImage|*.appimage) dodaj "AppImage ($1)" appimage "$(readlink -f "$1")" ;;
        *) dodaj "$1" systemowy "$(readlink -f "$1")" ;;
    esac
else
    szukaj_systemowego; szukaj_flatpaka; szukaj_appimage
fi

ile=${#opisy[@]}
if [ "$ile" -eq 0 ]; then
    echo "Nie znaleziono FreeCAD. Podaj plik AppImage jako parametr albo otwórz Zainstaluj.FCMacro w FreeCAD."
    exit 1
fi

wybor=0
if [ "$ile" -gt 1 ]; then
    echo "Znalezione wersje FreeCAD:"
    for i in "${!opisy[@]}"; do echo "  $((i + 1))) ${opisy[$i]}"; done
    read -r -p "Do której zainstalować? [1-$ile] " odpowiedz
    [[ "$odpowiedz" =~ ^[0-9]+$ ]] && [ "$odpowiedz" -ge 1 ] && [ "$odpowiedz" -le "$ile" ] || { echo "Nie wybrano wersji, niczego nie zmieniono."; exit 1; }
    wybor=$((odpowiedz - 1))
fi

echo "FreeCAD: ${opisy[$wybor]}"
uruchom "${rodzaje[$wybor]}" "${cele[$wybor]}"
