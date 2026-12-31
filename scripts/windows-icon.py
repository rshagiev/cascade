"""Supply the missing RT_ICON group in Blood 0.0.25's --emit ir .res."""
from pathlib import Path
from struct import pack, unpack_from
import sys

ico = (Path(__file__).resolve().parents[1] / 'assets/cascade.ico').read_bytes()
base = Path(sys.argv[1]).read_bytes()
dest = Path(sys.argv[2])
reserved, kind, count = unpack_from('<HHH', ico)
if reserved or kind != 1 or not 1 <= count <= 64:
    raise SystemExit('Invalid Cascade ICO')

def resource(kind, index, body):
    # Win32 ordinal resource header, en-US as in the original .res.
    return (pack('<IIHHHHIHHII', len(body), 32, 0xffff, kind, 0xffff, index,
                 0, 0x1030, 0x409, 0, 0) + body + bytes(-len(body) % 4))

group = bytearray(ico[:6])
icons = bytearray()
for i in range(count):
    entry = 6 + 16*i
    size, offset = unpack_from('<II', ico, entry+8)
    image = ico[offset:offset+size]
    if len(image) != size or not image.startswith(b'\x89PNG\r\n\x1a\n'):
        raise SystemExit('Invalid Cascade icon entry')
    group.extend(ico[entry:entry+12] + pack('<H', i+1))
    icons.extend(resource(3, i+1, image))

# Preserve the manifest, version and null header. Fail on an unexpected
# existing icon rather than silently linking two conflicting group IDs.
pos = 0
while pos < len(base):
    length, header, tag, kind = unpack_from('<IIHH', base, pos)
    if header < 12 or pos+header+length > len(base):
        raise SystemExit('Malformed Blood resource')
    if tag == 0xffff and kind in (3, 14):
        raise SystemExit('Blood now emits icons. Review the cross-link step.')
    pos += (header + length + 3) & ~3
if not base or pos != len(base):
    raise SystemExit('Invalid Blood resource alignment')
dest.write_bytes(base + icons + resource(14, 1, group))
