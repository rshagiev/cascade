#!/usr/bin/env python3
"""Regenerate Cascade packaging artwork on macOS, with no external packages."""
import hashlib
from pathlib import Path
import struct
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
master = root / 'assets/cascade-icon.png'
source = master.read_bytes()
if hashlib.sha256(source).hexdigest() != 'b488f8e7c2cd487989addde605f7cbad201a1a64e54010ce24af5d46e99f088e':
    raise SystemExit('Unexpected Cascade master. Check assets/cascade-icon.png.')

with tempfile.TemporaryDirectory() as work:
    folder = Path(work) / 'Cascade.iconset'
    folder.mkdir()
    sizes = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
    images = {1024: source}
    for size in (*sizes, 512):
        dest = Path(work) / f'{size}.png'
        subprocess.run(['sips', '-z', str(size), str(size), master, '--out', dest],
                       check=True, stdout=subprocess.DEVNULL)
        images[size] = dest.read_bytes()
        if struct.unpack_from('>II', images[size], 16) != (size, size):
            raise SystemExit(f'Bad size for {dest}')
    for size in (16, 32, 128, 256, 512):
        for scale, suffix in [(1, ''), (2, '@2x')]:
            (folder / f'icon_{size}x{size}{suffix}.png').write_bytes(images[size*scale])
    icns = Path(work) / 'Cascade.icns'
    subprocess.run(['iconutil', '-c', 'icns', folder, '-o', icns], check=True)

    # ICO stores 256 as zero and each entry points to its own PNG.
    directory = bytearray(struct.pack('<HHH', 0, 1, len(sizes)))
    offset = 6 + 16 * len(sizes)
    for size in sizes:
        length = len(images[size])
        directory.extend(struct.pack('<BBBBHHII', size % 256, size % 256, 0, 0,
                                     1, 32, length, offset))
        offset += length
    assets = root / 'assets'
    (assets / 'cascade.ico').write_bytes(directory + b''.join(images[n] for n in sizes))
    # Keep the original PNG verbatim in the largest slot. iconutil otherwise
    # re-encodes it with a round trip through premultiplied alpha.
    data = icns.read_bytes()
    pos = 8
    while pos < len(data):
        tag, length = struct.unpack_from('>4sI', data, pos)
        if length < 8 or pos + length > len(data):
            raise SystemExit('Bad iconutil chunk')
        if tag == b'ic10':
            chunk = struct.pack('>4sI', tag, 8 + len(source)) + source
            body = data[8:pos] + chunk + data[pos+length:]
            (assets / 'cascade.icns').write_bytes(struct.pack('>4sI', b'icns', 8+len(body)) + body)
            break
        pos += length
    else:
        raise SystemExit('Missing ic10 slot')
    for name in ('cascade-icon.png', 'cascade-macos-icon.png'):
        (assets / name).write_bytes(source)
