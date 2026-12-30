#!/bin/bash
# Checks one board's images: the base is the released one, MedveModem is in,
# no secret is. Reads the images themselves, not the build directory.
#   medvemodem/check-image.sh <ImageBuilder directory> <board>
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
. "$here/image.conf"
cd "$1"; board=$2
prefix=bin/targets/sunxi/cortexa53/openwrt-$RELEASE-medvemodem-sunxi-cortexa53-xunlong_orangepi-$board
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
ok() { echo "  OK      $board: $*"; }
die() { echo "  FAIL    $board: $*" >&2; exit 1; }

# every package of the base, in the same version, and only ours besides
sort offline/reference.manifest > "$tmp/base"
sort "$prefix.manifest" > "$tmp/new"
[ -z "$(comm -23 "$tmp/base" "$tmp/new")" ] || { comm -23 "$tmp/base" "$tmp/new"; die "the base changed"; }
comm -13 "$tmp/base" "$tmp/new" | sed 's/ - .*//' | sort > "$tmp/added"
printf '%s\n' $MM_PACKAGES $EXTRA_PACKAGES | sort > "$tmp/want"
diff "$tmp/want" "$tmp/added" || die "other packages than image.conf names"
grep -qx "medvemodem - $MM_VERSION" "$prefix.manifest" || die "medvemodem is not $MM_VERSION"
ok "the base's packages are untouched, $(wc -l < "$tmp/added") added"

kernel=$(find build_dir -maxdepth 3 -name "xunlong_orangepi-$board-kernel.bin" | head -1)
uboot=$(find staging_dir -name "xunlong_orangepi-$board-u-boot-with-spl.bin" | head -1)
[ -s "$kernel" ] && [ -s "$uboot" ] || die "no kernel or U-Boot in the base"

for fs in ext4 squashfs; do
	img=$prefix-$fs-sdcard.img.gz
	gzip -t "$img"
	gunzip -c "$img" > "$tmp/img"
	# the bootloader and the kernel with the Wi-Fi device tree, byte for byte
	cmp -n "$(stat -c %s "$uboot")" -i 8192:0 "$tmp/img" "$uboot" || die "$fs: another U-Boot"
	start=$(sfdisk -J "$tmp/img" | jq '.partitiontable.partitions[0].start * 512')
	mcopy -n -i "$tmp/img@@$start" ::uImage "$tmp/uImage"
	cmp "$tmp/uImage" "$kernel" || die "$fs: another kernel or device tree"
	rm "$tmp/uImage"

	start=$(sfdisk -J "$tmp/img" | jq '.partitiontable.partitions[1].start * 512')
	root=$tmp/root; rm -rf "$root"; mkdir "$root"
	dd if="$tmp/img" of="$tmp/fs" bs=1M iflag=skip_bytes skip="$start" status=none
	if [ "$fs" = ext4 ]; then
		debugfs -R "rdump / $root" "$tmp/fs" 2>/dev/null
	else
		unsquashfs -q -n -no-xattrs -f -d "$root" "$tmp/fs" >/dev/null 2>&1 || true
	fi
	for f in usr/sbin/medvemodemd usr/sbin/medvemodem etc/uci-defaults/zz-medvemodem-bot \
		etc/uci-defaults/zz-opiz3-footstrap-default etc/uci-defaults/zz-opiz3-first-boot \
		www/luci-static/resources/view/medvemodem/dashboard.js \
		usr/share/luci/menu.d/luci-app-medvemodem.json \
		www/luci-static/footstrap usr/sbin/uwe5622-recover usr/sbin/uwe5622-default-ap \
		etc/apk/keys/opiz3-wlan.pem; do
		[ -e "$root/$f" ] || die "$fs: no /$f"
	done
	ls "$root"/etc/rc.d/ | grep -q '^S[0-9]*medvemodemd$' || die "$fs: the engine does not start at boot"
	# nothing that must be a board's own
	for f in etc/config/medvemodem-bot-secret etc/config/medvemodem-secret etc/medvemodem-bot/salt; do
		[ ! -e "$root/$f" ] || die "$fs: /$f is in the image"
	done
	grep -q "option enabled '0'" "$root/etc/config/medvemodem-bot" || die "$fs: the bot is not off"
	ok "$fs: kernel, U-Boot, Wi-Fi, theme, MedveModem; no secrets"
done
