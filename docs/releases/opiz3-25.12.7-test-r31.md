Собрали OpenWrt 25.12.7 для Orange Pi Zero 3, Zero 2W и Zero 2. В драйвер UWE5622 r31 добавили три исправления, которые могут помочь с зависаниями при перезапуске Wi-Fi.

**Пока сборку проверили только на сборочном стенде. Нужны тесты на всех трёх платах.**

Если у вас есть одна из этих плат и запасная microSD, попробуйте образ для своей модели. Особенно интересно, как работает Wi-Fi на 2,4 и 5 ГГц, поднимается ли он после перезагрузки и не зависает ли плата в режиме репитера (AP+STA).

[Напишите в Issues](https://github.com/Medvedolog/opiz3-wlan-backport/issues), какая у вас плата, сколько оперативной памяти и какой образ пробовали — ext4 или squashfs. Если всё работает, тоже напишите. Это поможет понять, на каких платах сборку уже проверили.

---

**Build checks passed. We still need hardware tests on the Orange Pi Zero 3, Zero 2W and Zero 2.** UWE5622 r31 includes three fixes that may help with Wi-Fi freezes. Please try the image for your board on a spare microSD and [let us know](https://github.com/Medvedolog/opiz3-wlan-backport/issues) how 2.4 and 5 GHz Wi-Fi, reboots and repeater mode (AP+STA) work. Please include your board, RAM size and image type, even if everything works.
