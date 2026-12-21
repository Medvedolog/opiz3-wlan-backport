from check import Path, sp, verify
from concurrent.futures import ThreadPoolExecutor
from shutil import copyfile

def get(url, dest):
    sp.check_call(['curl','-fsSL','--retry','5','--retry-all-errors',url,'-o',dest])

indexes = Path('offline/indexes')
indexes.mkdir()
copyfile('../apk-repo/repo/packages.adb', indexes / 'project.adb')
verify(indexes / 'project.adb')
repos = Path('repositories')
urls = repos.read_text().splitlines()[:5]
repos.rename('offline/sources.txt')
repos.write_text('# Local packages only\n')
make = Path('Makefile')
src = make.read_text()
assert '--repositories-file $(TOPDIR)/repositories' in src
make.write_text(src.replace('--repositories-file $(TOPDIR)/repositories', '--no-network --repositories-file $(TOPDIR)/repositories'))
wanted = {line.replace(' - ', '-')+'.apk' for line in Path('offline/reference.manifest').read_text().splitlines()}
needed = wanted - {p.name for p in Path('packages').glob('*.apk')}
sources = {}
for i, url in enumerate(urls, 1):
    index = indexes / ('openwrt-%s.adb' % i)
    get(url, index)
    for n,v,h in verify(index):
        name = n+'-'+v+'.apk'
        if name in needed:
            sources.setdefault(name, url.rsplit('/',1)[0]+'/'+name)
if needed - sources.keys():
    raise SystemExit('Missing APKs: '+str(needed-sources.keys()))
with ThreadPoolExecutor(8) as pool:
    list(pool.map(lambda n: get(sources[n], Path('packages')/n), sources))
