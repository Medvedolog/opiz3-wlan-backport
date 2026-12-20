## ⚠️ Тестовая сборка r31 — нужны испытания на всех трёх платах

**На железе этот выпуск ещё не проверен.** Возможны потеря Wi-Fi и доступа к плате, зависание при загрузке, перезапуске радио или восстановлении после сбоя, самопроизвольная перезагрузка. Режим AP+STA экспериментальный. Испытания прежних выпусков не подтверждают стабильность r31.

| Плата | Часть имени файла | Загрузчик |
|---|---|---|
| Orange Pi Zero 3, H618 | `orangepi-zero3-` | U-Boot 2026.04 |
| Orange Pi Zero 2W, H618 | `orangepi-zero2w-` | U-Boot 2026.04 |
| Orange Pi Zero 2, H616 | `orangepi-zero2-` | штатный U-Boot OpenWrt |

1. Выберите строго свою плату и один образ. Для первой проверки рекомендуем **squashfs**. Вариант **ext4** удобен для редактирования файлов на компьютере. Сверьте SHA-256 по файлу `sha256sums`.
2. Сохраните рабочую карту и резервную копию настроек. Запишите образ целиком на запасную microSD. Запись уничтожит данные на выбранной карте. Начните с чистой загрузки, без старого overlay, USB-хаба и модемов. Не обновляйте удалённую или единственную рабочую плату.
3. При первой загрузке предусмотрена точка доступа с публичным паролем `12345678test`. В изолированной сети сразу замените пароль Wi-Fi и задайте пароль root. Для Zero 2W заранее подготовьте UART или USB-Ethernet на случай отказа радио.
4. Не смешивайте модули ядра 25.12.5/6 и 25.12.7. Отдельный APK-канал проекта для этого теста не публикуется. Для отката верните прежнюю карту.

### Что изменилось

OpenWrt **25.12.7**, Linux **6.12.122**, mac80211 **6.18.67**. Сохранены 30 патчей проекта и скрипты отложенного запуска, настройки и восстановления Wi-Fi. Три дополнительных исправления из Armbian вошли в UWE5622 r31.

- [340](https://github.com/armbian/uwe5622/commit/3e15ff9514070ddc6880ece092cc94aeee99f0ed) исправляет освобождение памяти при выгрузке SDIO. Это важно при восстановлении после сбоя радиочипа.
- [350](https://github.com/armbian/uwe5622/commit/bd736e5c43b6a4c8a4e997438385fad7a368490d) исключает интерфейс из списка до освобождения памяти. Сохранены блокировки и диагностика проекта.
- [360](https://github.com/armbian/uwe5622/commit/11d0a864d7c92e5694ff304713ae8919365e61a3) устраняет чтение освобождённого буфера при тайм-ауте команды.

Причина прежних зависаний окончательно не установлена. Прошивка радиочипа осталась прежней. RSSI отдельных клиентов в режиме AP недоступен.

### Что проверить и куда прислать отчёт

Просим сообщить и об успешных тестах. Укажите модель, объём ОЗУ, тип образа, питание и подключённые USB-устройства. Проверьте холодный старт и три перезагрузки, Ethernet при наличии, AP на 2,4 и 5 ГГц под нагрузкой, STA после потери аплинка. AP+STA проверяйте отдельно на одном канале при наличии резервного доступа. Затем добавьте один модем.

При сбое приложите шаги воспроизведения, время до отказа, `logread`, `dmesg` и по возможности UART с момента включения. Удалите секреты и персональные данные. [Сохранение лога](https://github.com/Medvedolog/opiz3-wlan-backport/blob/main/docs/REBOOT-LOGGING.ru.md) · [Отчёты в Issues](https://github.com/Medvedolog/opiz3-wlan-backport/issues)

---

**Experimental build, hardware testing required on all three boards.** Wi-Fi loss, hangs and reboots remain possible, especially with concurrent AP+STA. Match the filename to the exact board above. Verify SHA-256 and flash a spare microSD from scratch. Writing the image erases the selected card. Keep your working card for rollback. Change the public AP password and set a root password immediately on an isolated network. Do not mix kernel modules across releases. No separate project APK feed for this test.

The three fixes address SDIO buffer ownership, interface removal and command timeouts. They do not establish the cause of earlier freezes. Please report board, RAM, filesystem, boot and reboot results, Ethernet, 2.4/5 GHz AP, STA reconnects and any hangs with sanitized logs or a UART trace.
