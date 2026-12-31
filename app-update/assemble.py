"""Pack only an isolated build tree. Never patch an installed app."""
from pathlib import Path
import shutil, subprocess as sp,sys,plistlib,os,tarfile,zipfile,platform
here=Path(__file__).resolve().parent
def run(*a):sp.run(a,check=True)
if len(sys.argv)!=7:
 raise SystemExit('assemble.py <version> <darwin|windows|linux> <arm64|amd64> <binary> <compact-assets> <new-output-dir>')
version,target,cpu=sys.argv[1:4]
binary,art,out=map(lambda p:Path(p).resolve(),sys.argv[4:])
for name in ('welcome.ink','profile-cylinder-14.delta','menu-turn.spans','discovery-giga.ink'):
 if not (art/name).is_file():raise SystemExit('Missing compact asset '+name)
if target=='darwin' and platform.system()!='Darwin':raise SystemExit('macOS signing requires a Mac')
win,mac=target=='windows',target=='darwin'
out.mkdir(parents=True,exist_ok=False)
folder=out/('Cascade.app' if mac else 'Cascade')
bin_dir=folder/'Contents/MacOS' if mac else folder
bin_dir.mkdir(parents=True)
res=folder/'Contents/Resources' if mac else folder
shutil.copytree(art,res/'assets',ignore=shutil.ignore_patterns('.*','route-catalog-cache*'))
shutil.copyfile(here.parent/'packaging/THIRD-PARTY-NOTICES.txt',res/'assets/THIRD-PARTY-NOTICES.txt')
ext='.exe' if win else ''
app=bin_dir/('Cascade'+ext)
worker=bin_dir/('CascadeUpdate'+ext)
shutil.copyfile(binary,app);app.chmod(0o755)
run('bash',here/'helper.sh',version,target,cpu,worker)
arch='x64' if cpu=='amd64' else cpu
if mac:
 root=here.parent
 with (root/'packaging/macos/Info.plist').open('rb') as f:info=plistlib.load(f)
 info.update(CFBundleShortVersionString=version,CFBundleVersion=version)
 with (folder/'Contents/Info.plist').open('wb') as f:plistlib.dump(info,f)
 shutil.copyfile(root/'assets/cascade.icns',res/'Cascade.icns')
 identity=os.environ.get('CASCADE_SIGN_IDENTITY','-')
 for part in (worker,folder):
  run('codesign','--force','--sign',identity,*(['--options','runtime','--timestamp'] if identity!='-' else []),part)
 run('codesign','--verify','--deep','--strict',folder)
 arch=cpu
if target=='linux':
 run('bash',here.parent/'scripts/linux-icon.sh',folder)
 shutil.copytree(binary.parent/'lib',folder/'lib')
 def public_header(member):
  member.uid=member.gid=0
  member.uname=member.gname=''
  return member
 with tarfile.open(out/f'Cascade-Linux-{arch}.tar.gz','w:gz') as f:f.add(folder,arcname=folder.name,filter=public_header)
else:
 name='macOS' if mac else 'Windows'
 with zipfile.ZipFile(out/f'Cascade-{name}-{arch}.zip','x',zipfile.ZIP_DEFLATED) as z:
  for f in sorted(folder.rglob('*')):
   if f.is_file():z.write(f,f.relative_to(out))
