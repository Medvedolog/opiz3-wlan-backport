#!/bin/bash
# Builds the MedveModem images over a finished ImageBuilder of this repository.
#   medvemodem/build.sh <work directory> [zero3|zero2w|zero2 ...]
# The images are in <work directory>/out.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
. "$here/image.conf"
work=${1:?work directory}; shift
boards=${*:-$BOARDS}
mkdir -p "$work/mm" "$work/out"
work=$(cd "$work" && pwd)

fetch() { # url file sha256
	[ -f "$2" ] || curl -fsSL --retry 5 --retry-all-errors -o "$2" "$1"
	echo "$3  $2" | sha256sum -c -
}
fetch "https://github.com/Medvedolog/opiz3-wlan-backport/releases/download/$BASE_TAG/$BASE_FILE" \
	"$work/$BASE_FILE" "$BASE_SHA256"
fetch "$MM_URL" "$work/medvemodem.tar.gz" "$MM_SHA256"

rm -rf "$work/ib"
mkdir "$work/ib"
tar --zstd -xf "$work/$BASE_FILE" -C "$work/ib" --strip-components=1
tar -xzf "$work/medvemodem.tar.gz" -C "$work/mm"
cd "$work/ib"

# the base as it was released, before anything is added
./build-offline.sh verify
# the packages from OpenWrt's feeds match the feeds' signed index
python3 "$here/fetch-extra.py" $EXTRA_PACKAGES
python3 offline/check.py
# MedveModem's are covered by the archive's checksum
for p in $MM_PACKAGES; do
	cp "$work/mm/$p"-[0-9]*.apk packages/
done
cp -a "$here/files/." files/

for b in $boards; do
	make image PROFILE="xunlong_orangepi-$b" EXTRA_IMAGE_NAME=medvemodem \
		PACKAGES="$(xargs < offline/packages.txt) $MM_PACKAGES $EXTRA_PACKAGES" \
		FILES=files ROOTFS_PARTSIZE=512
	"$here/check-image.sh" "$work/ib" "$b"
	cp bin/targets/sunxi/cortexa53/*-medvemodem-*"orangepi-$b"[-.]* "$work/out/"
done
(cd "$work/out" && sha256sum *.img.gz *.manifest > SHA256SUMS && cat SHA256SUMS)
