# Orange Pi Zero 3, Zero 2W and Zero 2: onboard Wi-Fi (AW859A / UWE5622) on OpenWrt 25.12

**[Русская версия / Russian version](README.ru.md)**

**[Download the OpenWrt 25.12.7 r32 test build](https://github.com/Medvedolog/opiz3-wlan-backport/releases/tag/opiz3-25.12.7-test-r32)** · [Previous OpenWrt 25.12.6 build](https://github.com/Medvedolog/opiz3-wlan-backport/releases/tag/opiz3-25.12.6-latest)

> **r32 has build-time checks only.** Hardware testing is needed on Zero 3, Zero 2W and Zero 2. Use a spare microSD for the first test.

[Changelog](CHANGELOG.md) · [Release notes](docs/releases/opiz3-25.12.6-latest.md) · [Signed packages](https://medvedolog.github.io/opiz3-wlan-backport/)

The Orange Pi Zero 3 has an onboard AW859A module (UNISOC UWE5622, SDIO).
Mainline Linux has no driver for it and OpenWrt does not support it. This
repository makes it a working OpenWrt radio on **builds based on OpenWrt 25.12**:
2.4 and 5 GHz, AP and client, configured from LuCI/UCI like any other radio.

What sets it apart from earlier builds:

- **Official OpenWrt kernel.** The image is made with the official
  ImageBuilder. Use `apk` for kmods from the matching OpenWrt release.
  The driver and the few other packages OpenWrt does not ship come from our
  own signed apk repository.
- **The driver is fixed, not just compiled.** The vendor driver is hardened
  against the crashes found so far (30 patches, 010–330). It reports only
  numbers that are actually measured, and it refuses settings that crash
  the firmware.
- **The firmware is understood.** The Wi-Fi firmware was reverse engineered
  far enough to explain its failures. All findings are published in
  [docs/](docs/).

> **25.12.6**: image and package builds passed CI. The hardware results
> below are from **25.12.5 beta2** and earlier builds; a separate detailed
> hardware test for 25.12.6 is not documented. Concurrent AP + client mode
> remains experimental. Per-client RSSI in AP mode is unavailable.

## Кратко по-русски

Полная русская версия: [README.ru.md](README.ru.md).

Встроенный Wi-Fi Orange Pi Zero 3 и Zero 2W (AW859A/UWE5622) на **официальном
OpenWrt 25.12.6**: 2,4 и 5 ГГц, точка доступа и клиент, настройка через LuCI.

- **Официальные kmod ставятся через `apk`.** Образ собран из официального ядра
  через ImageBuilder. Драйвер, прошивка, AmneziaWG и Footstrap лежат в нашем
  подписанном apk-репозитории. Что ещё в образе и зачем —
  [docs/IMAGE-PACKAGES.md](docs/IMAGE-PACKAGES.md).
- **Драйвер исправлен, а не просто собран.** Исправлены переполнения, гонки и
  утечки. Прошивка защищена от режимов, на которых она падает. После её
  падения драйвер перезапускается сам. Статистика клиентов показывает только
  реально измеренное.
- **Прошивка `wcnmodem.bin` разобрана.** Найдено, почему 5 ГГц не поднимались,
  где хранятся скорость и RSSI клиентов и почему прошивка падает. Всё описано
  в [docs/](docs/).
- **Откуда большинство странностей.** Единственная доступная прошивка модуля
  собрана для проекта `sc2355_marlin3_lite_ott` (Marlin3 Lite — это чип,
  OTT — ТВ-приставки), и драйвер вендора тоже собирается с `OTT_UWE`. Модуль
  делался прежде всего как клиент Wi-Fi в приставке; режим точки доступа в
  прошивке минимальный: канал берётся из маяка, на неподходящем канале она
  падает, сигнал клиентов не отдаёт, маяк собирает ПЗУ чипа. Это наш вывод
  из разбора, а не заявление вендора ([§65](docs/WCNMODEM-REVERSE-ENGINEERING.md)).
- **Что работает, что ждёт проверки и что не сделано** — в разделе
  [Status](#status). Скачать образ — в разделе [Download](#download).

## Contents

- [Status](#status)
- [Boards](#boards)
- [Performance](#performance)
- [Download](#download)
- [Background: a TV-box Wi-Fi chip](#background-a-tv-box-wi-fi-chip)
- [Background: earlier attempts](#background-earlier-attempts)
- [What this project adds](#what-this-project-adds)
- [What we are still working on](#what-we-are-still-working-on)
- [Driver patch series](#driver-patch-series)
- [Building](#building)
- [Diagnostics](#diagnostics)
- [Documentation](#documentation)
- [Origin and licenses](#origin-and-licenses)
- [Credits and license](#credits-and-license)

## Status

**The results below are for 25.12.5 beta2 and earlier builds.**

Hardware results on the Zero 3: the table below from 2026-10-06 (r15 image +
r16/r17 fixes), plus the beta 2 release gate of 2026-10-11 (first boot,
Ethernet and the AP after three `reboot`s, a power cycle and `sysupgrade`).
Commands in [docs/TEST-PLAN.md](docs/TEST-PLAN.md). If the board reboots on its own,
see [docs/REBOOT-LOGGING.md](docs/REBOOT-LOGGING.md) for how to keep the log:

| Area | State |
|---|---|
| SDIO bring-up, firmware download | Works (SDIO 50 MHz, 4-bit; firmware MARLIN3_19B_W21.05.3) |
| 5 GHz AP, ch36 VHT80 | **Works, default from r17.** 1 h 14 min, two clients at VHT-MCS 9 / 433 Mbit/s, no firmware assert |
| 2.4 GHz AP, HT20 | Works (phone online through the board) |
| Client (STA) mode | **Works on 2.4 GHz** (phone hotspot): connect, DHCP, internet, reconnect after the uplink returns (~35 s), signal and rate reported |
| AP + client at the same time (repeater) | **Experimental, from beta 2.** Separate MACs, LAN clients online through the uplink. A Wi-Fi restart can hang the board (see the beta 2 notes); put the AP on the uplink's channel |
| LTE modem as uplink, Wi-Fi for clients | Works (QMI modem, ModemManager). The image puts `modem` and `wwan` into the wan zone |
| Client list, per-client bytes/packets | Works (patch 270). TX counts what was queued to the firmware |
| Per-client TX bitrate | Works with `cp_txrate=1` (patch 240): live rate, e.g. 433.3 Mbit/s VHT-MCS 9 80 MHz, changing with conditions. Off by default |
| Per-client RSSI, RX bitrate (AP mode) | Not available: the firmware does not report them (RE §37–§43, §52, §58). LuCI shows the AP as up with its client count, and a client's signal as `---` with a tooltip saying so (`opiz3-luci-nosig`) |
| TX power | Not reported: no firmware command to read it (RE §59) |
| `wifi up` log | Clean: no `-95`/`-12`, real phy MAC (patch 280) |
| Driver name | "Unisoc UWE5622" in LuCI and the `iwinfo` CLI |
| Firmware recovery | Works: `uwe5622-recover` brings Wi-Fi back in ~14 s (SDIO host reset; RE §61) |
| Width chosen in LuCI | Clamped to what the driver allows on every Save & Apply (r17) |
| Scan while the AP runs | Works, no client drop |
| Board panel, CPU frequency page | Work (`luci-app-opiz3-status`) |
| DFS channels (52–144), 160 MHz, 40 MHz on 2.4 GHz | Blocked (untested; unverified settings made the firmware assert, RE §45) |
| Autoload at boot | Delayed load after the network is up, so a stuck SDIO probe cannot block Ethernet ([roadmap](#what-we-are-still-working-on), item 4) |
| Orange Pi Zero 2 | AP works: two boards, two users (beta 2 image, 5 GHz VHT80, no firmware assert) |
| Orange Pi Zero 2W | Boots, AP works (1 GB, user report; from beta 2) |
| Ethernet after `reboot` (Zero 3) | Works from beta 2 (U-Boot resets the PHY again; `opiz3-emac` as fallback) |
| USB2/USB3 on the 13-pin header / Zero 2W expansion board | Enabled from beta 2; controllers come up. First report (Zero 2): USB sticks on the header get power but are not detected (no device on the header buses in `dmesg`); being checked |

Module parameters in `/etc/uwe5622.options`:

```
max_bw_2g=20      # 20 or 40 (40 untested)
max_bw_5g=80      # 20, 40 or 80 (default 80 from r17)
allow_dfs=0
cp_txrate=0       # 1: per-client TX rate from the firmware
```

The driver advertises only these widths and channels, and
`uwe5622-clamp-htmode` lowers `htmode` in the wireless config to match, at
boot and after every wireless config change. Without this, a setting the
firmware cannot handle either keeps hostapd from starting or makes the
firmware assert.

## Boards

| Board | SoC | Image | State |
|---|---|---|---|
| Orange Pi Zero 3 | H618 | `xunlong_orangepi-zero3` | **Tested** on hardware |
| Orange Pi Zero 2 | H616 | `xunlong_orangepi-zero2` | **Wi-Fi works** (two boards, two users, beta 2 image, 2026-10-14/15: AP `OPiZ2` on 5 GHz channel 36 VHT80, phone joins, no firmware assert; U-Boot, console, SSH, LuCI, scan OK). Same Wi-Fi module and wiring as the Zero 3 (shared `sun50i-h616-orangepi-zero.dtsi`, PG18 reset); the DTB change is identical to kernel patch 900. Open: USB on the 13-pin header, Ethernet after repeated `reboot` |
| Orange Pi Zero 2W | H618 | `xunlong_orangepi-zero2w` | **Boots, Wi-Fi works** (1 GB board, test image 2026-10-07: SDIO card found, firmware MARLIN3_19B_W21.05.3 loaded, AP on 5 GHz VHT80, a client joined; from beta 2). The vendor device tree has the same Wi-Fi nodes as its Zero 3 one (`mmc1`, PG18 reset, RTC 32 kHz clock) and the vendor loads the same UWE5622 driver. No Ethernet: use the `OPiZ2W` access point of the first boot |

**1.5 GB boards** (Zero 3, Zero 2W): OpenWrt 25.12.5 and 25.12.6 ship
U-Boot 2025.01, which detects only power-of-2 DRAM sizes and does not boot them. From beta 2 the
Zero 3 and Zero 2W images carry U-Boot 2026.04 (built in CI with TF-A
2.10), which detects 1.5 and 3 GB. Beta 1 does not boot on 1.5 GB boards.

Other boards that carry the AW859A / UWE5622 module (per vendor
specifications, not verified here):

- **Orange Pi 3 LTS** (H6): the board the original OpenWrt package was
  written for; OpenWrt has no separate 3 LTS profile.
- Other boards and TV boxes with this module.

What carries over to any of them:

- the driver patches (010–330) and the packages in the apk repository,
  which are built for `sunxi/cortexa53` (H6, H616, H618);
- the firmware analysis in [docs/](docs/): `wcnmodem.bin` is the same file;
- patch 250 (SDIO driver re-registration) on every Allwinner board.

Per board, what is needed: the Wi-Fi nodes in the device tree (SDIO
controller, power rails, reset GPIO), an image profile in CI, and a test on
hardware. Reports with `scripts/collect-debug.sh` output are welcome.

## Performance

Measured on a Zero 3, 5 GHz ch36, one antenna, Android phone at about 1 m,
old image (patches up to 230):

| Test | Result |
|---|---|
| iperf3 phone → board, 5 streams | 160 Mbit/s (above the ~87 Mbit/s VHT20 PHY ceiling: the link really is 80 MHz) |
| Phone link rate (phone's own statistics) | RX 390 / TX 433 Mbit/s (VHT80 MCS8/9, SGI) |
| Rate control at −69 dBm (`cp_sta_table`) | VHT80 MCS2 |
| Client 1 iperf3 unlimited + client 2 speed test | client 2 ≤ 5 Mbit/s |
| Client 1 iperf3 limited to 50 Mbit/s + client 2 speed test | client 2 76 down / 31 up (internet ceiling ~100) |
| CPU during the load | 85–95 % idle, no core saturated |

Reading: the aggregate ceiling is about 160 Mbit/s and an unlimited TCP
upload from one client takes nearly all of it; below saturation the clients
share fairly. The CPU is idle, the SDIO RX thread waits on I/O, and the
SDIO bus runs in High Speed mode (50 MHz, 4 bit, ~200 Mbit/s raw), which
fits the ceiling. Next experiment: SDIO UHS SDR50 (100 MHz) in the device
tree.

## Download

Each build produces:

- **Image** (`opiz3-image-25.12.6`): squashfs and ext4 SD-card images.
  Flash them like any OpenWrt sunxi image.
  From r18 the board comes up with a Wi-Fi access point on the first boot:
  SSID after the board — **`OPiZ3`**, **`OPiZ2W`** or **`OPiZ2`** — 5 GHz
  channel 36 (VHT80), WPA2, password
  **`12345678test`**. The image then reaches LuCI at http://192.168.1.1 over
  Wi-Fi without a cable.

  > ⚠️ **This password is public. Change it right after the first login**
  > (LuCI → Network → Wireless → Edit → Wireless Security), and set a root
  > password (System → Administration). Until the Wi-Fi password is changed,
  > the "Board" panel on Status → Overview shows a warning.
  >
  > ⚠️ **Пароль Wi-Fi по умолчанию публичный — смените его сразу** после
  > первого входа (LuCI → Network → Wireless → Edit → Wireless Security) и
  > задайте пароль root (System → Administration). Пока пароль не сменён,
  > на главной странице LuCI (блок «Board») висит предупреждение.

- **ImageBuilder** (`opiz3-imagebuilder-25.12.6`): the official ImageBuilder
  with the Wi-Fi device tree already in the kernel, our packages, the key and
  the repository. Build your own package set with it:
  ```
  make image PROFILE=xunlong_orangepi-zero3 PACKAGES="... kmod-uwe5622 uwe5622-firmware ..."
  ```
- **apk repository** on GitHub Pages:
  `https://medvedolog.github.io/opiz3-wlan-backport/25.12.6/sunxi-cortexa53/packages.adb`.
  The image ships its key and repository address, so `apk update`
  and `apk add` work for both the official repositories and ours.

**[OpenWrt 25.12.7 r32](https://github.com/Medvedolog/opiz3-wlan-backport/releases/tag/opiz3-25.12.7-test-r32)** has six images: ext4 and squashfs for Zero 3, Zero 2W and Zero 2. Match the exact board and verify `sha256sums`. This build has build-time checks only, not hardware validation.

- The images use the [matching signed r32 APK feed](https://medvedolog.github.io/opiz3-wlan-backport/25.12.7-r32/sunxi-cortexa53/packages.adb); a [feed archive](https://github.com/Medvedolog/opiz3-wlan-backport/releases/download/opiz3-25.12.7-test-r32/opiz3-25.12.7-r32-signed-feed.tar.gz) is also available.
- The [offline r32 ImageBuilder](https://github.com/Medvedolog/opiz3-wlan-backport/releases/download/opiz3-25.12.7-test-r32/OPiZ-ImageBuilder-25.12.7-r32-offline.tar.zst) contains the required packages. On a prepared Linux x86_64 host, run `./build-offline.sh all` or select one board: `zero3`, `zero2w`, `zero2`.

[25.12.6](https://github.com/Medvedolog/opiz3-wlan-backport/releases/tag/opiz3-25.12.6-latest) and [25.12.5 beta2](../../releases/tag/opiz3-25.12.5-beta2) remain available for comparison and rollback. Do not mix kernel modules or feeds between builds.

The default image includes:
- LuCI with the Footstrap theme (project palette; paw-print background
  available, off by default: `opiz3-pattern paws`). Other colours:
  Footstrap's Appearance menu → Palette (Footstrap, Bootstrap, high
  contrast…) and the colour fields; this choice is kept in the browser and
  overrides the router's defaults;
- AmneziaWG and WireGuard;
- sing-box;
- USB Wi-Fi drivers;
- modem support (ModemManager, QMI with `qmicli`, MBIM, NCM, RNDIS, serial).

> **AmneziaWG web page fixed after beta 2.** The beta 2 image shipped
> the old AWG 1.0 page: importing a `.conf` lost Jc/S/H, and there were
> no fields for the AWG 2.0 options (S3/S4, I1–I5, H1–H4 ranges,
> ContentPaddingAddition, Rekey…). The kernel module already supported
> them. The repo now carries the current page (`luci-proto-amneziawg`
> 3.1, still installed as `luci-app-amneziawg`). Update on the board, no
> reflash, settings kept:
> ```sh
> apk update && apk upgrade luci-app-amneziawg
> ```
> then reload LuCI with Ctrl+F5 and import the `.conf` again.

The full list, with the reason for each package, is in
[docs/IMAGE-PACKAGES.md](docs/IMAGE-PACKAGES.md). Anything else can be
installed with `apk`.

## Background: a TV-box Wi-Fi chip

The only public firmware for the module, `wcnmodem.bin`
`MARLIN3_19B_W21.05.3` (2021-12-15), names its project
`sc2355_marlin3_lite_ott`: Marlin3 Lite is the chip (UWE5622, "M3L" in the
vendor BSP), OTT is the TV-box / set-top-box product line. The vendor host
driver is built with `-DOTT_UWE` too. The module was made first of all as
the Wi-Fi client of a TV box, and the firmware's access point mode is thin:
the AP channel comes from the beacon IEs (§44), an unsupported channel makes
the firmware assert instead of failing the command (§45), no per-client
signal or rate is reported in AP mode (§37–§43), and the beacon is
assembled in ROM (§64). That reading is ours, from the reverse engineering,
not a vendor statement; it explains why most of this project is
workarounds around the firmware. See
[§65](docs/WCNMODEM-REVERSE-ENGINEERING.md).

## Background: earlier attempts

People have been trying to get this Wi-Fi onto OpenWrt for years. This
project builds on their work.

- **OpenWrt upstream.**
  [openwrt/openwrt#18494](https://github.com/openwrt/openwrt/issues/18494)
  ("Wi-Fi (AW859A) not detected on Orange Pi Zero 3", 24.10.0) was closed as
  *not planned*. The only available driver is a large out-of-tree vendor
  driver, and that is not material OpenWrt merges. The board's Wi-Fi is
  therefore unsupported in official images.
- **[armbian/uwe5622](https://github.com/armbian/uwe5622).** The maintained
  vendor driver (UNISOC WCN transport + `sprdwl_ng` cfg80211 driver) for
  Armbian kernels. Our base, pinned at `cc2835a`.
- **[DeepAQ/openwrt-uwe5622-sunxi](https://github.com/DeepAQ/openwrt-uwe5622-sunxi).**
  An early OpenWrt integration. It carries an older driver as a ~13 MB patch
  inside OpenWrt's `mac80211` package. Its key fix, adding the DS Parameter
  Set IE to 5 GHz beacons, is what makes 5 GHz AP mode work at all. We carry
  it as patch 180, and §44 of the reverse-engineering notes explains why it is
  needed.
- **[rizkirmdhnnn/openwrt-orangepi-zero3-wifi](https://github.com/rizkirmdhnnn/openwrt-orangepi-zero3-wifi).**
  OpenWrt packaging used here as the control baseline when the port started.
- **[Anieake/openwrt-orangepi-zero2-zero3-wifi-modem](https://github.com/Anieake/openwrt-orangepi-zero2-zero3-wifi-modem)**
  (the 4PDA forum build). A complete image on OpenWrt 25.12.0 with
  DeepAQ-based Wi-Fi, modem support and Bluetooth. Its README lists the Zero 2
  as working and the Zero 3 as needing verification. It uses its own kernel
  and replaces `mac80211`, so official kmods cannot be installed, and the
  build needs manual `-Werror` edits in `build_dir`.

All of these make the radio come up. None of them changed the driver beyond
building it. The crashes, the hangs, the meaningless client statistics and
the firmware's behaviour stayed as they were.

## What this project adds

| | Vendor driver / earlier builds | This project |
|---|---|---|
| OpenWrt | 24.10 / 25.12.0, custom kernel | 25.12.6, **official kernel** |
| Official kmods via `apk` | No (kernel ABI differs) | **Yes** |
| Driver base | Older vendor source | Current Armbian `cc2835a` + 30 patches |
| 5 GHz AP | Via DeepAQ's DS IE fix | Same fix, root cause found in the firmware |
| Memory safety | Vendor code as is | Fixed: ADDBA array overflow (190), sleeping allocation in atomic context (130), ADDBA/queue race (160), leaked card reference (220), stack VLAs (070) |
| Client list in LuCI | No `dump_station` in the vendor driver | Implemented (060) |
| Client statistics | Vendor driver returns the radio's own values for every client | Only what is really measured: host counters per client (150); no fake RSSI/rate (120, 140) |
| Firmware-crashing settings | Accepted | Blocked in cfg80211 (200) |
| Firmware crash | Vendor driver does not recover: Wi-Fi dead until reboot | Automatic driver reload, rate-limited (`uwe5622-recover`) |
| Name in LuCI | "Generic" | "Unisoc UWE5622" (iwinfo patch; also in the `iwinfo` CLI) |
| Board status | None | LuCI Overview panel: SoC temperatures, CPU frequency, Wi-Fi driver state and firmware, host vs firmware channel width, SDIO bus clock, firmware recoveries (`luci-app-opiz3-status`) |
| CPU frequency | Kernel default "performance" (always the top frequency, 1416 or 1512 MHz depending on the chip's speed bin) | `ondemand` by default; governor and min/max in LuCI System → CPU frequency (`/etc/config/opiz3`). No overclocking: the table stops at the SoC's 1512 MHz / 1.10 V (1416 MHz on some chips, read from the eFuse speed bin), and Wi-Fi is limited by SDIO, not the CPU |
| Firmware internals | Unknown | Reverse engineered, published ([notes](docs/WCNMODEM-REVERSE-ENGINEERING.md)) |
| Build | Manual steps | CI: SDK + ImageBuilder, signed repo, image checks |

The firmware findings explain three long-standing problems:

1. **Why 5 GHz needed DeepAQ's fix.** The firmware takes the AP channel from
   the DS Parameter Set IE in the beacon. hostapd does not put that IE into
   5 GHz beacons (§44).
2. **Why some channel settings kill Wi-Fi until reboot.** The RF code asserts
   instead of rejecting a channel it cannot tune, and the vendor host driver
   does not recover (§45). Patch 200 and `uwe5622-recover` address both
   halves.
3. **Why LuCI shows no signal or rate per client.** No host command or event
   exports them in AP mode (§37–§43, §52). The firmware does track them in a
   per-station rate-control table, and the table index equals the hardware
   station LUT (§46–§49). Patch 230 reads that table over SDIO for diagnosis.

## What we are still working on

After beta 2 (in this order): the repeater stress test again on a clean
image; the country code for the firmware (rules from the kernel's
regulatory database); Wi-Fi recovery that does not wait on a dead firmware
while holding the network lock; the YT8531 PHY fix sent to U-Boot
([draft](docs/upstream/uboot-yt8531-power-down.md)) and U-Boot 2026.04
proposed to OpenWrt ([PR text and instructions](docs/upstream/openwrt-uboot-sunxi-pr.md)).
Longer term:

1. **Hardware confirmation of the latest series.**
   - Patches 240–280 (`cp_txrate=1` against what the phone reports).
   - Crash recovery (driver reload, then SDIO host reset).
   - The channel clamp.
   - VHT80 under heavy sustained load (iperf3 over 12+ hours); 1 h of moderate load passed.
2. **Per-client RSSI and rate.**
   - TX rate: confirm `cp_txrate=1` against the phone's link rate, then make
     it the default.
   - RSSI: diff firmware memory near/far/near (`scripts/cp-mem-diff.sh`).
3. **Power save.** Find which transition (firmware PS, WCN sleep, SDIO wake)
   loses multicast or stalls, before enabling it again.
4. **Normal autoload.** Find why the SDIO probe can hang at boot, so the
   delayed-load workaround can go.
5. **A new driver.**
   - The vendor stack is about 76k lines.
   - A cfg80211 AP/STA driver for this firmware is planned at about 7–8k
     lines, with validation before anything reaches the firmware and
     in-kernel crash recovery.
   - Design and protocol map: [docs/NEW-DRIVER-ARCHITECTURE.md](docs/NEW-DRIVER-ARCHITECTURE.md).
   - This is also the only realistic path towards upstream.

## Driver patch series

Applied on top of `armbian/uwe5622@cc2835a` in
[`package/kernel/uwe5622/patches/`](package/kernel/uwe5622/patches/):

| Patch | Purpose |
|---|---|
| 010, 080 | OpenWrt cfg80211 backport API (`change_beacon`, `set_wiphy_params`) |
| 020 | External Kbuild configuration symbols |
| 030 | cfg80211-aware netdev registration and locking |
| 060 | `dump_station`: associated clients in `iw` and LuCI |
| 070 | Remove the remaining stack VLAs |
| 090 | `get_channel` and station details |
| 110 | Optional lean profile (no IBSS/NAN/RTT) |
| 120, 140 | Report only real per-station data and honest station flags |
| 130 | Non-sleeping TX pool growth; `tx_stats` debugfs |
| 150 | Host-side per-LUT traffic counters; `peer_stats` debugfs |
| 160 | Prepare ADDBA before queueing the data frame |
| 170 | Log the channel IEs of `START_AP` |
| 180 | DS Parameter Set IE for 5 GHz `START_AP` (after DeepAQ) |
| 190 | Fix an out-of-bounds write of per-TID ADDBA timestamps |
| 200 | Advertise only verified widths and channels (`max_bw_2g` default 20, `max_bw_5g` default 80, `allow_dfs`) |
| 210 | `rx_desc_dump` debugfs (RX descriptor survey) |
| 220 | Release the card reference on the `dt_rw_fail` early return |
| 230 | `cp_sta_table` debugfs: firmware per-station rate/RSSI state |
| 240 | Per-client TX rate from the firmware rate-control table (`cp_txrate=1`, off by default) |
| 250 | BSP: unregister the SDIO driver on Allwinner, so a driver reload works (no `-EBUSY`) |
| 260 | `cp_mem` debugfs: read-only dump of the firmware data area (RE) |
| 270 | Per-client bytes and packets (host counters) |
| 280 | Quiet `wifi up`: antenna and TX power "auto" accepted instead of `-95`, distance no longer sent to the firmware as an empty `SET_PARAM` (a possible source of `-12` on a healthy chip; a `-12` after a firmware assert is a dead chip and is not affected); phy MAC (no `00:00:00…`); TCP/UDP checksum features without the "mixed HW and IP checksum" warning |
| 290 | Per-interface MAC: AP and station on one radio (repeater) |
| 300 | `wifi_ram` debugfs: hardware per-LUT tables (RE) |
| 310 | Wait for the firmware's disconnect event before the interface is deleted |
| 320 | Log every interface step (`sprdwl: lc ...`) |
| 330 | Loopcheck: a missed firmware heartbeat no longer blocks its own recovery |

Further pieces:

- **Kernel patch 900:**
  [`target/linux/sunxi/patches-6.12/`](target/linux/sunxi/patches-6.12/)
  adds the Wi-Fi nodes to the Zero 2 / Zero 3 device tree.
  [`scripts/zero3-dtb-add-wifi.py`](scripts/zero3-dtb-add-wifi.py) produces
  the same result on the official DTB.
- **U-Boot patch** ([`uboot/patches/`](uboot/patches/)): soft-reset the
  Ethernet PHY again at boot, as U-Boot did up to 2025.01; without it the
  port stays dead after a warm reboot.
- **USB2/USB3:** the image enables `ehci2/ohci2/ehci3/ohci3` in the DTB next
  to the Wi-Fi nodes.
- **iwinfo patch 900:** identifies platform Wi-Fi devices by modalias.
  The 25.12 `iwinfo` command line tool is a ucode script with its own
  device table; `uwe5622-iwinfo-name` (run at boot) adds the same modalias
  fallback there.
- **`luci-app-opiz3-status`:** a "Board" panel on Status → Overview. Data
  comes from an rpcd ucode plugin (`ubus call luci.opiz3 status`) that only
  reads sysfs/debugfs, never the chip. TX power is not shown anywhere as a
  number: the firmware takes it from its ini file and has no command to
  read it back, so LuCI keeps showing no value rather than an invented one.

## Building

Two workflows in `.github/workflows/`:

- **`build-ib.yml` (main).** Official SDK for the packages, official
  ImageBuilder for the image. It:
  - adds the Wi-Fi DTB to the prebuilt FIT kernel;
  - validates the image (packages, DTB inside the FIT, rootfs files, iwinfo);
  - publishes the signed repository to `gh-pages` and a rolling release.

  Packages are rebuilt only when `package/` or the package job changes.
  Otherwise the last signed repository is reused and a run takes a few
  minutes. Rebuilds start from a cached SDK `build_dir`. Manual-run inputs:
  `rebuild_packages`, `clean_sdk`, and `runner` (`github` or a
  `self-hosted` runner for the package and image jobs).
- **`release-tag.yml`.** Turns the tested rolling build into a fixed release
  with the notes from `docs/releases/<tag>.md`; nothing is rebuilt.
- **`build-image.yml`.** Full source build with kernel patch 900, for
  development. Its kernel is not the official one, so official kmods do not
  install on it.

One-time setup for publishing:

1. Generate a signing key:
   `openssl ecparam -name prime256v1 -genkey -noout -out opiz3-wlan.key`.
2. Store its contents in the secret `APK_SIGN_KEY` (Settings → Secrets →
   Actions).
3. Settings → Pages → Deploy from branch `gh-pages`. The branch appears after
   the first publishing run.

## Diagnostics

On the board:

```sh
dmesg | grep -e sprdwl -e 'channel limits'
cat /sys/module/sprdwl_ng/parameters/max_bw_5g
iw dev; iw dev wlan0 station dump
logread -e uwe5622-recover
cat /sys/kernel/debug/sprdwl_debug/peer_stats     # host per-client counters
cat /sys/kernel/debug/sprdwl_debug/cp_sta_table   # firmware rate/RSSI table
```

On the board, `scripts/collect-debug.sh` collects a full diagnostic bundle
into `/tmp` (passwords and keys masked):

```sh
wget -O /tmp/collect-debug.sh https://raw.githubusercontent.com/Medvedolog/opiz3-wlan-backport/main/scripts/collect-debug.sh
sh /tmp/collect-debug.sh
```

Fetch the archive with `scp -O` and attach it to a report.

## Documentation

| Document | Contents |
|---|---|
| [IMAGE-PACKAGES.md](docs/IMAGE-PACKAGES.md) | What is in the image and why |
| [TEST-PLAN.md](docs/TEST-PLAN.md) | Hardware checks before a release, with commands; client (STA) mode |
| [REBOOT-LOGGING.md](docs/REBOOT-LOGGING.md) | Keeping the log across a spontaneous reboot: what to enable, what to send |
| [WCNMODEM-REVERSE-ENGINEERING.md](docs/WCNMODEM-REVERSE-ENGINEERING.md) | Firmware reverse engineering, including §67 ACK-RSSI static follow-up |
| [NEW-DRIVER-ARCHITECTURE.md](docs/NEW-DRIVER-ARCHITECTURE.md) | New driver design, SDIO/command protocol map, milestones |
| [UWE5622-DRIVER-AUDIT.md](docs/UWE5622-DRIVER-AUDIT.md) | Audit of the vendor driver and the fix plan |
| [TECHNICAL-SPEC.md](docs/TECHNICAL-SPEC.md) | Requirements, acceptance tests, CI and package policy |
| [PORTING-NOTES.md](docs/PORTING-NOTES.md) | Porting decisions for OpenWrt 25.12 / Linux 6.12 |
| [HANDOFF.md](docs/HANDOFF.md) | Historical snapshot (2026-09-30) of the earlier work |
| [UWE5622-ACK-RSSI-STATIC-ANALYSIS.md](docs/UWE5622-ACK-RSSI-STATIC-ANALYSIS.md) | Static disassembly, hypotheses, ACK-RSSI evidence and reproducible method |
| [tools/wcnmodem-re.py](tools/wcnmodem-re.py) | Helper for the firmware analysis |
| [tools/wcnmodem-ack-rssi.py](tools/wcnmodem-ack-rssi.py) | Reproduce the pinned firmware TX-statistics/RSSI disassembly |

## Origin and licenses

| Part | Origin | License |
|---|---|---|
| UWE5622 chip | Spreadtrum, now UNISOC (Marlin3 Lite, SC2355 platform). Part of the Wi-Fi stack is in the chip's ROM | — |
| `wcnmodem.bin` firmware | UNISOC binary `MARLIN3_19B_W21.05.3`, project `sc2355_marlin3_lite_ott` (TV boxes), built 2021-12-15; no newer public build is known. Taken from [armbian/firmware](https://github.com/armbian/firmware) | **Proprietary, no license text published.** armbian/firmware has no LICENSE or WHENCE entry for `uwe5622/`; its README only says proprietary files are under their owners' terms. We redistribute it as Armbian does |
| Host driver (`sprdwl_ng`, `uwe5622_bsp_sdio`) | Spreadtrum code (copyright 2013–2019), shipped in Allwinner's BSP, carried in Orange Pi kernels and as Armbian patches, now [armbian/uwe5622](https://github.com/armbian/uwe5622). Never merged into mainline Linux | **GPL-2.0** (file headers, `MODULE_LICENSE`) |
| Our patches, scripts, LuCI app | This repository | GPL-2.0 |

How Allwinner or Orange Pi licensed the firmware from UNISOC is not public;
nothing here relies on assumptions about it.

## Credits and license

- The UWE5622 driver: UNISOC, maintained by the Armbian project (GPL-2.0).
- The 5 GHz DS IE fix and the first OpenWrt integration: DeepAQ.
- OpenWrt packaging reference: rizkirmdhnnn.
- The forum build that showed what users need: Anieake.
- Footstrap theme: VizzleTF. AmneziaWG packages: 2Grey.

Patch authorship is kept in each patch. Everything in this repository is
GPL-2.0 ([LICENSE](LICENSE)), except the firmware files, which are
proprietary (see [Origin and licenses](#origin-and-licenses)).
