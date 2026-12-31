<!-- Ten plik tworzy SQ2KRR/standard/zbuduj.py. Zmieniaj dane w SQ2KRR/standard/projekty/GeneratorPudelek.json. -->
<p align="center"><img src="grafiki/naglowek.webp" width="100%" alt="Generator Pudełek"></p>

# Generator Pudełek (Генератор корпусов) 6.0

[Polski](README.md) · [English](README.en.md) · **Русский**

**Корпуса для электроники под 3D-печать, спроектированные вокруг ваших плат.**

Выберите компоненты, и дополнение построит корпус с креплениями, отверстиями и уплотнениями. Работает без интернета. Прежнее название — Enclosure Studio.

| Версия | Состояние | Требования | Лицензия |
|:---:|:---:|:---:|:---:|
| 6.0 | для испытаний | FreeCAD 1.1+ | [MIT](LICENSE) |

### [⬇ Скачать версию 6.0](https://github.com/SQ2KRR/GeneratorPudelek/raw/main/wydania/GeneratorPudelek-6.0.zip)

<table>
<tr>
<td width="33%" align="center"><img src="grafiki/prototyp/proba_fix/01_zestaw_fix.webp" alt="Приёмник TRAWIATOR RTK, полевое испытание"><br><sub>Приёмник TRAWIATOR RTK, полевое испытание</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/bs/10_zlozona_marmur.webp" alt="Собранная базовая станция RTK, фон заменён"><br><sub>Собранная базовая станция RTK, фон заменён</sub></td>
<td width="33%" align="center"><img src="grafiki/prototyp/montaz/04_obudowa_pokrywa_uszczelka.webp" alt="Сборка электроники и уплотнения"><br><sub>Сборка электроники и уплотнения</sub></td>
</tr>
</table>

## Возможности

- Коробки, трубы с крышками и корпуса с ящиками внутри: до 10 этажей плат за одной крышкой
- Корпус радиостанции для собственного трансивера: панель с экраном и ручками, антенные гнёзда, динамик, рукоятки и дуга для переноски
- Генератор ручек для энкодеров и потенциометров, 12 образцов
- Библиотека из 215 компонентов: Arduino, ESP32, STM32, Raspberry Pi, дисплеи, датчики, реле, кнопки и светодиоды, а также собственные платы
- Крепления, разъёмы, уплотнения из TPU, надписи, рельефы и рёбра как у радиатора
- Отсеки для элементов 18650, 26650 и AA/NiMH
- Работает вместе с Generator Anten

## Установка

**Через менеджер дополнений FreeCAD.** Удалите из папки `Mod` копию, установленную вручную. В настройках менеджера, в таблице **Custom repositories**, добавьте адрес `https://github.com/SQ2KRR/GeneratorPudelek` и ветку `main`. Затем найдите дополнение в списке и установите его.

**Вручную из пакета:**

1. Скачайте и распакуйте архив, затем закройте FreeCAD.
2. Linux: запустите `bash zainstaluj_linux.sh`. Windows: запустите `zainstaluj_windows.bat`.
3. Запустите FreeCAD и выберите верстак **Generator Pudełek (Генератор корпусов)**.

## Первые шаги

1. Выберите **Меню → Корпус шаг за шагом…** или перетащите компоненты из библиотеки на поле. Свою плату добавьте кнопкой **Новый по фото…**.
2. В режиме **Простой** выберите профиль, например **Полевой**, и нажмите **Предложить компоновку…**.
3. Измерьте размеры, отмеченные как приблизительные, и подтвердите их в режиме **Расширенный**.
4. Нажмите **Рассчитать тела**. Сначала напечатайте образцы, затем весь корпус.
5. Чтобы сначала посмотреть готовый проект, откройте **Menu → Gotowe projekty → ESP32 z akumulatorem 18650**.

## Перед использованием

- Прототип приёмника RTK работает, но его герметичность не проверена, а класс IP не подтверждён.
- Большинство размеров в библиотеке взято из документации, с фотографий или являются типовыми. Перед печатью измерьте свою плату. Версию 6.0 ещё не печатали. Испытайте дугу радиостанции нагрузкой, прежде чем носить её за дугу.

## Документация

- [Установка (на польском)](INSTALACJA.md)
- [Инструкция (на польском)](GeneratorPudelek/README.md)
- [Корпус с ящиками (на польском)](GeneratorPudelek/dokumentacja/SZUFLADY.md)
- [Радиостанция и ручки (на польском)](GeneratorPudelek/dokumentacja/RADIOSTACJA.md)
- [Ограничения (на польском)](GeneratorPudelek/dokumentacja/OGRANICZENIA.md)
- [Как собрать базовую станцию RTK (на польском)](https://github.com/SQ2KRR/GeneratorAnten/blob/main/QFHStudio/docs/STACJA_BS.md)
- [Галерея базовой станции (на польском)](grafiki/prototyp/bs/README.md)
- [Галерея приёмника (на польском)](grafiki/prototyp/odbiornik/README.md)
- [История изменений (на польском)](CHANGELOG.md)
- [Подробное описание (на польском)](dokumentacja/OPIS_SZCZEGOLOWY.md)
- [Сообщить об ошибке](https://github.com/SQ2KRR/GeneratorPudelek/issues)

## Лицензия

Код и документация проекта: [MIT](LICENSE). Библиотеки и материалы других авторов сохраняют свои лицензии.

---

<p align="center"><a href="https://github.com/SQ2KRR">Все проекты</a> · <a href="https://github.com/SQ2KRR/SQ2KRR/blob/main/KONSTYTUCJA.md">Правила проектов (на польском)</a></p>
