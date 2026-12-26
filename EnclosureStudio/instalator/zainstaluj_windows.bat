@echo off
rem Znajduje FreeCAD w typowych katalogach Windows i uruchamia w nim instalator.
rem Katalog docelowy podaje sam FreeCAD.
chcp 65001 >nul
setlocal enabledelayedexpansion
set "SKRYPT=%~dp0EnclosureStudio\instalator\instaluj.py"
if not exist "%SKRYPT%" set "SKRYPT=%~dp0instaluj.py"
if not exist "%SKRYPT%" (
    echo Nie ma pliku instaluj.py. Rozpakuj cale archiwum i sprobuj ponownie.
    pause
    exit /b 1
)
set "PROGRAM="
if not "%~1"=="" set "PROGRAM=%~1"
if not defined PROGRAM for %%K in ("%ProgramFiles%" "%LOCALAPPDATA%\Programs" "%ProgramFiles(x86)%") do (
    for /d %%D in ("%%~K\FreeCAD*") do if exist "%%~D\bin\freecadcmd.exe" set "PROGRAM=%%~D\bin\freecadcmd.exe"
)
if not defined PROGRAM (
    echo Nie znaleziono FreeCAD. Podaj sciezke do freecadcmd.exe jako parametr
    echo albo otworz w FreeCAD plik Zainstaluj.FCMacro i nacisnij "Wykonaj makro".
    pause
    exit /b 1
)
echo FreeCAD: %PROGRAM%
"%PROGRAM%" "%SKRYPT%" <nul
pause
