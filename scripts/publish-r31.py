"""Stage and verify replacement assets before updating the existing r31 prerelease."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

repo = os.environ["GITHUB_REPOSITORY"]
run = os.environ["GITHUB_RUN_ID"] + "-" + os.environ["GITHUB_RUN_ATTEMPT"]
tag = "opiz3-25.12.7-test-r31"
api = f"repos/{repo}/releases"
release = f"{api}/490492014"

def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)

def read():
    data = json.loads(gh("api", release))
    if data["tag_name"] != tag or data["draft"] or not data["prerelease"]:
        raise RuntimeError("Unexpected release")
    return {a["name"]: a for a in data["assets"]}

def rename(asset, name):
    gh("api", "-X", "PATCH", f"{api}/assets/{asset['id']}", "-f", "name=" + name)

def digest(path):
    with path.open("rb") as f:
        return "sha256:" + hashlib.file_digest(f, "sha256").hexdigest()

paths = sorted(Path("up").iterdir(), key=lambda p: (p.name == "sha256sums", p.name))
assert len(paths) == 12 and len(list(Path("up").glob("*.img.gz"))) == 6
wanted = {p.name: digest(p) for p in paths}
old = read()
staged = {}
for path in paths:
    name = path.name
    if old.get(name, {}).get("digest") == wanted[name]:
        continue
    tmp = path.with_name("stage-" + run + "-" + name)
    path.rename(tmp)
    gh("release", "upload", tag, str(tmp), "-R", repo)
    staged[name] = tmp.name

current = read()
for name, tmp in staged.items():
    if current[tmp]["digest"] != wanted[name] or current.get(name, {}).get("id") != old.get(name, {}).get("id"):
        raise RuntimeError(f"Digest or release changed: {name}")

saved = {}
changed = []
try:
    for name, tmp in staged.items():
        if name in old:
            rename(old[name], "previous-" + run + "-" + name)
            saved[name] = old[name]
        rename(current[tmp], name)
        changed.append(name)
    final = read()
    for name, expected in wanted.items():
        if final[name]["digest"] != expected:
            raise RuntimeError(f"Verification failed: {name}")
        print("Verified", name, expected)
except Exception:
    for name in reversed(changed):
        rename(current[staged[name]], staged[name])
    for name, asset in saved.items():
        rename(asset, name)
    raise

for asset in saved.values():
    gh("api", "-X", "DELETE", f"{api}/assets/{asset['id']}")

# Preserve the existing release text and append the build references once.
data = json.loads(gh("api", release))
if "25.12.7/sunxi-cortexa53/packages.adb" not in data["body"]:
    links = (
        f"[ImageBuilder](https://github.com/{repo}/releases/download/{tag}/openwrt-imagebuilder-25.12.7-sunxi-cortexa53.Linux-x86_64-opiz3.tar.zst)"
        " · [APK feed 25.12.7](https://medvedolog.github.io/opiz3-wlan-backport/25.12.7/sunxi-cortexa53/packages.adb)"
        f" · [Исходники сборки / Build source](https://github.com/{repo}/tree/{os.environ['GITHUB_SHA']})"
    )
    gh("api", "-X", "PATCH", release, "-f", "body=" + data["body"].rstrip() + "\n\n" + links + "\n")
