"""Download EXTRA_PACKAGES into packages/, as the base's signed indexes list them.

Run in the ImageBuilder's directory with the names as arguments. offline/check.py
then compares every file with the index records.
"""
import sys
from pathlib import Path

sys.path.insert(0, 'offline')
from check import sp, verify  # noqa: E402

wanted = set(sys.argv[1:])
# prepare.py kept the feeds' addresses in the order of the index files
urls = Path('offline/sources.txt').read_text().splitlines()
for i, index in enumerate(sorted(Path('offline/indexes').glob('openwrt-*.adb'))):
    base = urls[i].rsplit('/', 1)[0]
    for name, version, _ in verify(index):
        if name in wanted:
            apk = '%s-%s.apk' % (name, version)
            sp.check_call(['curl', '-fsSL', '--retry', '5', '--retry-all-errors',
                           base + '/' + apk, '-o', 'packages/' + apk])
            wanted.remove(name)
if wanted:
    raise SystemExit('Not in the feeds: ' + ' '.join(sorted(wanted)))
