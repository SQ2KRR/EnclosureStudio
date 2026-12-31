<!-- Ten plik tworzy SQ2KRR/standard/zbuduj.py. Zmieniaj dane w SQ2KRR/standard/projekty/GeneratorPudelek.json. -->
<p align="center"><img src="grafiki/naglowek.webp" width="100%" alt="Generator Pudełek"></p>

# Generator Pudełek (Enclosure Generator) 6.0

[Polski](README.md) · **English** · [Русский](README.ru.md)

**3D-printable electronics enclosures, designed around your boards.**

Choose your components and the add-on builds an enclosure with mounts, openings and seals. It works offline. Formerly Enclosure Studio.

| Version | Status | Requires | Licence |
|:---:|:---:|:---:|:---:|
| 6.0 | for testing | FreeCAD 1.1+ | [MIT](LICENSE) |

### [⬇ Download version 6.0](https://github.com/SQ2KRR/GeneratorPudelek/raw/main/wydania/GeneratorPudelek-6.0.zip)

<table>
<tr>
<td width="33%" align="center"><img src="grafiki/prototyp/proba_fix/01_zestaw_fix.webp" alt="TRAWIATOR RTK receiver, field test"><br><sub>TRAWIATOR RTK receiver, field test</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/bs/10_zlozona_marmur.webp" alt="Assembled RTK base station, background replaced"><br><sub>Assembled RTK base station, background replaced</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/montaz/04_obudowa_pokrywa_uszczelka.webp" alt="Electronics and seal assembly"><br><sub>Electronics and seal assembly</sub></td>
</tr>
</table>

## Features

- Boxes, tubes with end caps, and enclosures with drawers inside: up to 10 floors of boards behind one lid
- A radio enclosure for your own TRX: a panel with display and knobs, antenna sockets, speaker, handles and a carrying bail
- A knob generator for encoders and potentiometers, 12 designs
- A library of 215 components: Arduino, ESP32, STM32, Raspberry Pi, displays, sensors, relays, buttons and LEDs, plus your own boards
- Mounts, connectors, TPU seals, lettering, surface patterns and heat-sink style fins
- Compartments for 18650, 26650 and AA/NiMH cells
- Works with Generator Anten

## Installation

**From the FreeCAD Addon Manager.** Remove any copy you installed by hand from the `Mod` folder. In the manager settings, under **Custom repositories**, add `https://github.com/SQ2KRR/GeneratorPudelek` with the branch `main`. Then find the add-on in the list and install it.

**By hand from the package:**

1. Download and extract the package, then close FreeCAD.
2. Linux: run `bash zainstaluj_linux.sh`. Windows: run `zainstaluj_windows.bat`.
3. Start FreeCAD and select the **Generator Pudełek (Enclosure Generator)** workbench.

## First steps

1. Choose **Menu → Enclosure step by step…** or drag components from the library onto the board. Add your own PCB with **New from a photo…**.
2. In **Simple** mode choose a profile such as **Rugged**, then press **Suggest a layout…**.
3. Measure the dimensions marked as estimates and confirm them in **Advanced** mode.
4. Press **Calculate solids**. Print the test pieces first, then the whole enclosure.
5. To look at a finished project first, open **Menu → Gotowe projekty → ESP32 z akumulatorem 18650**.

## Before you use it

- The RTK receiver prototype works, but its sealing has not been tested and it has no confirmed IP rating.
- Most library dimensions come from datasheets or photos, or are typical values. Measure your board before printing. Version 6.0 has not been test-printed. Load-test the carrying bail of the radio before you carry the radio by it.

## Documentation

- [Installation (Polish)](INSTALACJA.md)
- [User guide (Polish)](GeneratorPudelek/README.md)
- [Enclosure with drawers (Polish)](GeneratorPudelek/dokumentacja/SZUFLADY.md)
- [Radio enclosure and knobs (Polish)](GeneratorPudelek/dokumentacja/RADIOSTACJA.md)
- [Limitations (Polish)](GeneratorPudelek/dokumentacja/OGRANICZENIA.md)
- [How to build the RTK base station (Polish)](https://github.com/SQ2KRR/GeneratorAnten/blob/main/QFHStudio/docs/STACJA_BS.md)
- [Base station gallery (Polish)](grafiki/prototyp/bs/README.md)
- [Receiver gallery (Polish)](grafiki/prototyp/odbiornik/README.md)
- [Changelog (Polish)](CHANGELOG.md)
- [Detailed description (Polish)](dokumentacja/OPIS_SZCZEGOLOWY.md)
- [Report a problem](https://github.com/SQ2KRR/GeneratorPudelek/issues)

## Licence

Project code and documentation: [MIT](LICENSE). Third-party libraries and materials keep their own licences.

---

<p align="center"><a href="https://github.com/SQ2KRR">All projects</a> · <a href="https://github.com/SQ2KRR/SQ2KRR/blob/main/KONSTYTUCJA.md">Project standard (Polish)</a></p>
