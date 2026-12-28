#!/usr/bin/env python3
"""cmp.py <pre> <post> <native> [lines]: words where the port (post) and the original code (native) disagree about one call."""
import struct
import sys

LOW, HIGH = (64 << 20) - 0x10000, 64 << 20
pre, post, nat = (open(p, "rb").read() for p in sys.argv[1:4])
nat = nat[0x10000:]                                     # run32 leaves 64 KB in front, so that file and address line up
left = int(sys.argv[4]) if len(sys.argv) > 4 else 60
names = "eax ecx edx ebx esp ebp esi edi".split()
regs = lambda b: struct.unpack_from("<8I", b, LOW + HIGH)
print("registers that differ (ecx and edx may hold rubbish after a call):", ", ".join(
    "%s original %08X port %08X" % (r, b, a) for r, a, b in zip(names, regs(post), regs(nat)) if a != b) or "none")
num = lambda b: struct.unpack("<f", b)[0]
count, rows = 0, []
for page in range(0, LOW + HIGH, 4096):
    if post[page:page + 4096] == nat[page:page + 4096]:
        continue
    for i in range(page, page + 4096, 4):
        o, p = nat[i:i + 4], post[i:i + 4]
        if o == p:
            continue
        a, b = num(o), num(p)
        if abs(a - b) <= 1e-5 * max(abs(a), abs(b)) and abs(a) > 1e-30:     # the last bits of an x87 result
            continue
        count += 1
        if len(rows) < left:
            va = 0x10000 + i if i < LOW else 0x80000000 + i - LOW
            rows.append("%08X  before %08X  original %08X (%g)  port %08X (%g)" % (
                va, *(struct.unpack("<I", v)[0] for v in (pre[i:i + 4], o)), a, struct.unpack("<I", p)[0], b))
print("%d words disagree" % count)
print("\n".join(rows))
