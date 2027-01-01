"""Reproduce the locked FRM3 set from this checkout, streaming two passes per scene."""
from pathlib import Path
import hashlib
import struct
import subprocess
import sys
import tempfile
import zlib

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
SHAPES = {  # width, height, channels, playable frames, anchor group
    'discovery': (864, 556, 1, 304, 5),
    'menu-turn': (490, 284, 4, 91, 5),
    'firmware-orbit': (427, 338, 4, 84, 1),
    'firmware-merge': (642, 330, 4, 44, 7),
    'cylinder': (594, 384, 4, 225, 11),
}
HOLDS = {'discovery': 57, 'cylinder': 176}


def graymap():
    # Keep levels 0..8 literal, then group brightness values within 3 RGB units
    # after the engraved plate's warm tint is restored.
    y = np.arange(256)
    rgb = np.stack((np.minimum(255, y+y//50), y, y-y//18), axis=-1)
    lut = y.copy()
    i = 9
    while i < 256:
        center = i
        while center < 255 and np.max(rgb[center+1]-rgb[i]) <= 3:
            center += 1
        end = center
        while end < 255 and np.max(rgb[end+1]-rgb[center]) <= 3:
            end += 1
        lut[i:end+1] = center
        i = end+1
    return lut.astype('u1').tobytes()


def plates(w, h, count):
    lut = graymap()
    with (ASSETS / 'discovery-giga.ink').open('rb') as f:
        offsets = struct.unpack(f'<{count+1}I', f.read(4*(count+1)))
        for i, (start, end) in enumerate(zip(offsets, offsets[1:])):
            assert start == f.tell()
            packet = f.read(end-start)
            gray = bytearray(w*h)
            pos = 0
            while pos < len(packet):
                lo, hi = struct.unpack_from('<II', packet, pos)
                pos += 8
                assert lo < hi <= w*h and pos+hi-lo <= len(packet)
                gray[lo:hi] = packet[pos:pos+hi-lo]
                pos += hi-lo
            yield gray if i in (0, count-1, HOLDS['discovery']) else gray.translate(lut)


def frames(name, shape):
    w, h, channels, count, _ = shape
    if channels == 1:
        yield from plates(w, h, count)
        return
    for i in range(count):
        raw, j = (f'profile-cylinder-{i//15}', i%15) if name == 'cylinder' else (name, i)
        with (ASSETS / (raw+'.rgba')).open('rb') as f:
            f.seek(j*w*h*4)
            buf = f.read(w*h*4)
        assert len(buf) == w*h*4
        if i in (0, count-1, HOLDS.get(name)):
            yield buf
            continue
        a = np.frombuffer(buf, dtype='u1').reshape(h, w, 4)
        rgb = a[:, :, :3].astype('i2')
        center = np.clip(((rgb[:, :, 1]+4)//7)*7-1, 0, 255)
        base = np.stack((np.minimum(255, center+center//50), center, center-(center+9)//18), 2)
        b = a.copy()
        b[:, :, :3] = np.clip(base+((rgb-base+3)//7)*7, 0, 255)
        b[a[:, :, 3] == 0] = a[a[:, :, 3] == 0]
        yield b.tobytes()


def seal(data):
    return data + struct.pack('<I', zlib.adler32(data))


def finish(temp, path, shape):
    # The encoder writes an unsealed index. Add an Adler checksum to the
    # header and each packet, shifting the absolute offsets accordingly.
    with temp.open('rb') as f, path.open('xb') as out:
        assert struct.unpack('<4s5I', f.read(24)) == (b'FRM2', *shape)
        n = shape[3]+1
        offsets = struct.unpack(f'<{n}I', f.read(n*4))
        assert offsets[-1] == temp.stat().st_size and f.tell() <= offsets[0] <= 262140
        sealed = [x+4+4*i for i, x in enumerate(offsets)]
        header = struct.pack('<4s5I', b'FRM3', *shape) + struct.pack(f'<{n}I', *sealed)
        out.write(seal(header+f.read(offsets[0]-f.tell())))
        for lo, hi in zip(offsets, offsets[1:]):
            assert 4 <= hi-lo <= 524284
            out.write(seal(f.read(hi-lo)))
        assert out.tell() == sealed[-1]


def main(dest):
    if not __debug__:
        raise RuntimeError('Run without -O')
    dest.mkdir()
    with tempfile.TemporaryDirectory(dir=dest) as scratch:
        exe = Path(scratch) / 'encode'
        tmp = Path(scratch) / 'block'
        subprocess.run(['clang', '-O3', '-DENCODE', ROOT / 'packaging/codec.c', '-o', exe], check=True)
        for line in (ROOT / 'packaging/frm3.sha256').read_text().splitlines():
            expected, filename = line.split()
            path = dest / filename
            shape = SHAPES.get(path.stem, (1320, 440, 4, 1, 1))
            with tmp.open('wb') as output, subprocess.Popen(
                    [exe, *map(str, shape)], stdin=subprocess.PIPE, stdout=output) as worker:
                for step in (0, 1):
                    digest = hashlib.sha256()
                    for packet in frames(path.stem, shape):
                        digest.update(packet)
                        worker.stdin.write(packet)
                    if step:
                        assert first == digest.digest()
                    else:
                        first = digest.digest()
                worker.stdin.close()
                assert worker.wait() == 0
            finish(tmp, path, shape)
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            print(filename, actual, flush=True)
            assert actual == expected, filename


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
