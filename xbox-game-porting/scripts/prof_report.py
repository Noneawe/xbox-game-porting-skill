#!/usr/bin/env python3
"""prof_report.py <prof.bin> <maps.txt> <binary> [last seconds] [lines]: the hottest functions of each thread, from prof.c's samples."""
import bisect
import collections
import os
import struct
import subprocess
import sys

raw, exe = open(sys.argv[1], "rb").read(), os.path.realpath(sys.argv[3])
secs, lines = float(sys.argv[4]) if len(sys.argv) > 4 else 25, int(sys.argv[5]) if len(sys.argv) > 5 else 20
rec = [r for r in struct.iter_unpack("<QQQ16s", raw[:len(raw) // 40 * 40]) if r[0]]
if not rec:
    sys.exit("no samples")
end = max(r[0] for r in rec)
rec = [r for r in rec if r[0] > end - secs * 1e9]
maps = []
for l in open(sys.argv[2]):
    p = l.split()
    a, b = (int(v, 16) for v in p[0].split("-"))
    maps.append((a, b, p[5] if len(p) > 5 else "?"))
base = min((a for a, _, n in maps if n == exe), default=0)
sym = sorted((int(p[0], 16), p[2]) for p in (l.split() for l in subprocess.check_output(["nm", "-C", exe], text=True).splitlines())
             if len(p) >= 3 and p[1] in "tTwW")
if sym and sym[0][0] >= base > 0:
    base = 0                                # not a position independent program
adr = [a for a, _ in sym]


def name(ip):
    n = next((n for a, b, n in maps if a <= ip < b), "a library loaded later")
    return sym[bisect.bisect(adr, ip - base) - 1][1] if n == exe else os.path.basename(n)


threads = collections.defaultdict(collections.Counter)
for _, ip, _, t in rec:
    threads[t.split(b"\0")[0].decode()][name(ip)] += 1
for t, c in sorted(threads.items(), key=lambda k: -sum(k[1].values()))[:12]:
    n = sum(c.values())
    print("== %s: %.0f%% of a core" % (t, n / secs / 10))
    for s, k in c.most_common(lines):
        print("  %5.1f%% %s" % (100 * k / n, s))
