#!/bin/sh
set -eu
cd "$(dirname "$0")"
case "${1:-all}" in
 all) boards='zero3 zero2w zero2';;
 zero3|zero2w|zero2) boards="$1";;
 verify) boards='';;
 *) echo 'Usage: ./build-offline.sh [all|zero3|zero2w|zero2|verify]' >&2; exit 2;;
esac
sha256sum --quiet -c offline/SHA256SUMS
python3 offline/check.py
packages=$(xargs <offline/packages.txt)
for board in $boards; do
 profile=xunlong_orangepi-$board
 make image PROFILE="$profile" PACKAGES="$packages" FILES=files ROOTFS_PARTSIZE=512
 prefix=bin/targets/sunxi/cortexa53/openwrt-25.12.7-sunxi-cortexa53-$profile
 cmp offline/reference.manifest "$prefix.manifest"
 mkdir -p "out/$board"
 for fs in ext4 squashfs; do
   f="$prefix-$fs-sdcard.img.gz"
   gzip -t "$f"
   cp "$f" "out/$board/"
 done
 cp "$prefix.manifest" "out/$board/"
 (cd "out/$board" && sha256sum *.img.gz *.manifest > SHA256SUMS)
done
