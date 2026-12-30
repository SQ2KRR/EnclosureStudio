<!-- Ten plik tworzy SQ2KRR/standard/zbuduj.py. Zmieniaj dane w SQ2KRR/standard/projekty/GeneratorPudelek.json. -->
<p align="center"><img src="grafiki/naglowek.webp" width="100%" alt="Generator Pudełek"></p>

# Generator Pudełek 3.2

[Polski](README.md) · **English** · [Русский](README.ru.md)

**3D-printable electronics enclosures, designed around your boards.**

Choose your components and the add-on builds an enclosure with mounts, openings and seals. It works offline. Formerly Enclosure Studio.

| Version | Status | Requires | Licence |
|:---:|:---:|:---:|:---:|
| 3.2 | for testing | FreeCAD 1.1+ | [MIT](LICENSE) |

### [⬇ Download version 3.2](https://github.com/SQ2KRR/GeneratorPudelek/raw/main/wydania/GeneratorPudelek-3.2.zip)

<table>
<tr>
<td width="33%" align="center"><img src="grafiki/prototyp/proba_fix/01_zestaw_fix.webp" alt="TRAWIATOR RTK receiver, field test"><br><sub>TRAWIATOR RTK receiver, field test</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/bs/01_widok_rozstrzelony.webp" alt="RTK base station, prototype"><br><sub>RTK base station, prototype</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/montaz/04_obudowa_pokrywa_uszczelka.webp" alt="Electronics and seal assembly"><br><sub>Electronics and seal assembly</sub></td>
</tr>
</table>

## Features

- Boxes, and tubular enclosures with a sliding tray and end caps
- Manual and automatic component layout, a parts library and custom boards
- Mounts, connectors, openings, TPU seals, lettering and surface patterns
- Compartments for 18650, 26650 and AA/NiMH cells
- Works with Generator Anten

## Installation

**From the FreeCAD Addon Manager.** Remove any copy you installed by hand from the `Mod` folder. In the manager settings, under **Custom repositories**, add `https://github.com/SQ2KRR/GeneratorPudelek` with the branch `main`. Then find the add-on in the list and install it.

**By hand from the package:**

1. Download and extract the package, then close FreeCAD.
2. Linux: run `bash zainstaluj_linux.sh`. Windows: run `zainstaluj_windows.bat`.
3. Start FreeCAD and select the **Generator Pudełek** workbench.

## First steps

1. Choose **Menu → Obudowa krok po kroku…** (enclosure step by step) or drag components from the library onto the board. Add your own PCB with **Nowy ze zdjęcia…** (new from photo).
2. In **Prosty** (simple) mode choose a profile such as **Terenowa** (rugged), then press **Zaproponuj układ…** (suggest layout).
3. Measure the dimensions marked as estimates and confirm them in **Zaawansowany** (advanced) mode.
4. Press **Przelicz bryły** (rebuild solids). Print the test pieces first, then the whole enclosure.
5. To look at a finished project first, open **Menu → Gotowe projekty → ESP32 z akumulatorem 18650**.

## Before you use it

- The RTK receiver prototype works, but its sealing has not been tested and it has no confirmed IP rating.
- Version 3.1 has not been fully tested in the FreeCAD 1.1 interface. The new caps and battery compartments still need test prints.

## Documentation

- [Installation (Polish)](INSTALACJA.md)
- [User guide (Polish)](GeneratorPudelek/README.md)
- [Limitations (Polish)](GeneratorPudelek/dokumentacja/OGRANICZENIA.md)
- [How to build the RTK base station (Polish)](https://github.com/SQ2KRR/GeneratorAnten/blob/main/QFHStudio/docs/STACJA_BS.md)
- [Base station gallery (Polish)](grafiki/prototyp/bs/README.md)
- [Changelog (Polish)](CHANGELOG.md)
- [Detailed description (Polish)](dokumentacja/OPIS_SZCZEGOLOWY.md)
- [Report a problem](https://github.com/SQ2KRR/GeneratorPudelek/issues)

## Licence

Project code and documentation: [MIT](LICENSE). Third-party libraries and materials keep their own licences.

---

<p align="center"><a href="https://github.com/SQ2KRR">All projects</a> · <a href="https://github.com/SQ2KRR/SQ2KRR/blob/main/KONSTYTUCJA.md">Project standard (Polish)</a></p>
