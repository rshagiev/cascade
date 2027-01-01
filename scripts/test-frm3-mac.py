"""Check the delivered bundle offline, using the same executable for UI and CLI."""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import tempfile
import zipfile

app = Path(sys.argv[1]).resolve()
exe = app / 'Contents/MacOS/Cascade'
assets = app / 'Contents/Resources/assets'
subprocess.run(['codesign', '--verify', '--strict', app], check=True)
info = plistlib.loads((app / 'Contents/Info.plist').read_bytes())
assert info['CFBundleIdentifier'] == 'xyz.cascade.test.frm3-agent'
assert info['NSHighResolutionCapable'] and 'CFBundleDocumentTypes' not in info
manifest = Path(__file__).resolve().parents[1] / 'packaging/frm3.sha256'
for line in manifest.read_text().splitlines():
    digest, name = line.split()
    assert hashlib.sha256((assets / name).read_bytes()).hexdigest() == digest
archive = app.with_suffix('.zip')
files = [p for p in app.rglob('*') if p.is_file()]
with zipfile.ZipFile(archive) as z:
    names = {p.relative_to(app.parent).as_posix() for p in files}
    assert names == {n for n in z.namelist() if not n.endswith('/')}
    for p in files:
        assert z.read(p.relative_to(app.parent).as_posix()) == p.read_bytes()
print('app_bytes', sum(p.stat().st_size for p in files), 'zip_bytes', archive.stat().st_size)
with tempfile.TemporaryDirectory() as home:
    env = dict(os.environ, HOME=home, CASCADE_OFFSCREEN_SMOKE='1')
    def run(*args, expected=0):
        proc = subprocess.run(['/usr/bin/time', '-l', exe, *args], env=env, cwd=home,
                              capture_output=True, text=True, timeout=15)
        assert proc.returncode == expected, (args, proc.returncode)
        rss = re.search(r'(\d+)\s+maximum resident set size', proc.stderr)
        print(' '.join(args) or 'Finder-default', 'exit', proc.returncode, 'rss_bytes', rss[1])
        return proc.stdout
    for cmd in ('', 'welcome', 'discovery', 'choice', 'profile', 'profile-selected',
                'setup', 'setup-key', 'setup-picked', 'setup-services', 'setup-flash',
                'setup-lost', 'setup-rollback', 'routes', 'routes-telegram', 'audit', 'update', 'zoom'):
        run(*(['--preview-' + cmd] if cmd else []))
    run('--preview-invalid', expected=2)
    run('--invalid', expected=2)
    for args in [('help',), ('services', 'Telegram')]:
        raw = run('--agent', *args)
        assert len(raw.splitlines()) == 1
        data = json.loads(raw)
        assert data['schema'] == 'cascade.agent.v1' and data['code'] == args[0]
        if args[0] == 'services':
            assert any('Global/Telegram' in row for row in data['info'])
    assert not list(Path(home).glob('.cascade*'))
print('Offline candidate OK')
