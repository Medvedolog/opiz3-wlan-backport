# OpenWrt 25.12.7 · Orange Pi Zero 3, Zero 2W и Zero 2 · UWE5622 r32

Распакуйте архив на Linux x86_64 в каталог без пробелов. Оставьте 4 ГиБ свободного места. Заранее установите зависимости ImageBuilder. Например, на Debian 13

    sudo apt install build-essential bash gawk git rsync wget unzip zstd file gettext libncurses-dev zlib1g-dev python3 python3-setuptools perl patch bzip2 xz-utils libssl-dev

Из каталога ImageBuilder выполните от обычного пользователя

    ./build-offline.sh verify
    ./build-offline.sh all

Для отдельной платы вместо all укажите zero3, zero2w или zero2. Готовые образы ext4 и squashfs, манифест и контрольные суммы появятся в out/имя-платы. Включите локальный интерфейс lo для fakeroot. Интернет для сборки не нужен. При первом запуске ImageBuilder создаёт локальный ключ и индекс пакетов.

Штатный сценарий проверяет подписанные индексы и сравнивает состав образа с offline/reference.manifest. Для изменения состава запустите make напрямую в отдельной копии. Например

    make image PROFILE=xunlong_orangepi-zero3 PACKAGES="$(grep -vx htop offline/packages.txt | xargs)" FILES=files ROOTFS_PARTSIZE=512

Результат ищите в bin/targets/sunxi/cortexa53/. Для новых пакетов добавьте их APK вместе с зависимостями в packages/. В самих образах включены сетевые репозитории OpenWrt и отдельный фид r32.

Это предварительная сборка. Проверена на сборочном стенде. Используйте запасную карту, задайте пароль root и смените стандартный пароль Wi-Fi.
