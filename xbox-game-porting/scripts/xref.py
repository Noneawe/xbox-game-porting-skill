#!/usr/bin/env python3
"""xref.py <xbe> <functions.json> <what>...: where an address stands in the image, and in which function.
<what>: 0x<va>, a string of the game ("AIRacers.ini"), or f:<number> for a float/double constant (f:1.3333334)."""
import bisect
import struct
import sys

from xbe import Xbe, functions

x, F = Xbe(sys.argv[1]), functions(sys.argv[2])
A = [a for a, _ in F]


def owner(va):
    i = bisect.bisect_right(A, va) - 1
    return "sub_%08X" % A[i] if i >= 0 and va < F[i][1] else "data"


for w in sys.argv[3:]:
    if w.startswith("0x"):
        targets = [int(w, 16)]
    elif w.startswith("f:"):
        targets = [x.va(o) for t in "fd" for o in x.find(struct.pack("<" + t, float(w[2:])))]
    else:
        targets = {x.va(x.d.rfind(b"\0", 0, o) + 1) for o in x.find(w.encode())}     # the start of the string that holds it
    for t in filter(None, targets):
        print(w, hex(t), "<-", " ".join("%#x(%s)" % (x.va(o), owner(x.va(o))) for o in list(x.find(struct.pack("<I", t)))[:16]) or "nobody")
