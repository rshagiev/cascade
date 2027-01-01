"""Summarize cascade.frmcheck output. Require every frame in each direction."""
import math
import sys
from collections import defaultdict

rows = defaultdict(list)
for line in sys.stdin:
    name, j, i, nanos, error = line.split()
    rows[name].append((int(i), int(nanos), int(error)))


def stats(name, records):
    times = sorted(n/1e6 for _, n, _ in records)
    print(f'{name:26} {len(times):4} {times[math.ceil(.95*len(times))-1]:7.3f} '
          f'{max(times):7.3f} {sum(x > 1000/60 for x in times):6} {max(e for _, _, e in records):4}')


print('series/direction            req  p95_ms  max_ms >16.67 maxΔ')
counts = {'discovery': 304, 'menu-turn': 91, 'cylinder': 225, 'firmware-orbit': 84, 'firmware-merge': 44}
assert set(rows) == set(counts) | {'return'}
for name, n in counts.items():
    frames = rows[name]
    assert [i for i, _, _ in frames] == list(range(n)) + list(reversed(range(n)))
    for i, _, delta in frames:
        locked = i in (0, n-1, {'discovery': 57, 'cylinder': 176}.get(name))
        assert delta <= (0 if locked else 3)
    stats(name + ' forward', frames[:n])
    stats(name + ' back', frames[n:])
indices = [i for i, _, _ in rows['return']]
assert len(indices) == 96 and indices == sorted(set(indices), reverse=True)
assert indices[0] == 303 and indices[-1] == 0
stats('return 3.2x', rows['return'])
