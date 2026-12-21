"""Verify every local package against the archived, signed indexes."""
from pathlib import Path
import subprocess as sp
import tempfile
import json

apk = 'staging_dir/host/bin/apk'
def records(index):
    raw = sp.check_output([apk, 'adbdump', '--format', 'json', index])
    return {(p['name'], p['version'], p['hashes']) for p in json.loads(raw)['packages']}

def verify(index):
    sp.check_call([apk, '--keys-dir', str(Path('keys').resolve()), 'verify', index])
    return records(index)

if __name__ == '__main__':
    trusted = set()
    for index in sorted(Path('offline/indexes').glob('*.adb')):
        trusted.update(verify(index))
    files = sorted(Path('packages').glob('*.apk'))
    with tempfile.TemporaryDirectory() as tmp:
        local = Path(tmp) / 'local.adb'
        sp.check_call([apk, 'mkndx', '--allow-untrusted', '--output', local, *files])
        bundle = records(local)
    if len(files) != len(bundle) or bundle - trusted:
        raise SystemExit('APK metadata mismatch: ' + str(bundle - trusted))
    print('Verified', len(bundle), 'local APKs')
