"""Download EXTRA_PACKAGES into packages/ from the feeds the base was built from.

Run in the ImageBuilder's directory with the names as arguments. OpenWrt's feeds
of a release are updated in place and keep no old versions, so the version the
base's archived index names may be gone: today's index is taken. It has to carry
OpenWrt's signature, and it is put beside the archived ones, so that
offline/check.py then compares every downloaded file with it. The packages of
the base itself stay as they are.
"""
import sys
from pathlib import Path

sys.path.insert(0, 'offline')
from check import records, sp, verify  # noqa: E402


def fetch(url, path):
    sp.check_call(['curl', '-fsSL', '--retry', '5', '--retry-all-errors',
                   url, '-o', str(path)])


wanted = set(sys.argv[1:])
# prepare.py kept the feeds' addresses in the order of the index files
urls = Path('offline/sources.txt').read_text().splitlines()
for i, index in enumerate(sorted(Path('offline/indexes').glob('openwrt-*.adb'))):
    here = wanted & {name for name, _, _ in records(index)}
    if not here:
        continue
    today = index.with_name('today-' + index.name)
    fetch(urls[i], today)
    for name, version, _ in sorted(verify(today)):
        if name in here:
            apk = '%s-%s.apk' % (name, version)
            fetch(urls[i].rsplit('/', 1)[0] + '/' + apk, 'packages/' + apk)
            print('Fetched', apk)
            wanted.remove(name)
if wanted:
    raise SystemExit('Not in the feeds: ' + ' '.join(sorted(wanted)))
