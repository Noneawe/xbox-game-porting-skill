#!/usr/bin/env python3
"""find_d3d.py <xbe>: the D3D library's waits for the GPU and its device pointer, without knowing the XDK version.
KickOff polls bit 16 of register 0x100410 (test dword [reg+0x100410], 0x10000; jne itself). Those loops go into
spin_waits.json; the address most of them load the device from is D3D's device pointer."""
import collections
import re
import struct
import sys

from xbe import Xbe

x = Xbe(sys.argv[1])
votes = collections.Counter()
for m in re.finditer(rb"\xf7[\x80-\x83\x85-\x87]\x10\x04\x10\x00\x00\x00\x01\x00\x75\xf4", x.d, re.S):
    va, before = x.va(m.start()), x.d[max(0, m.start() - 96):m.start()]
    loads = [struct.unpack("<I", g[-4:])[0] for g in re.findall(rb"(?s)\xa1.{4}|\x8b[\x05\x0d\x15\x1d\x25\x2d\x35\x3d].{4}", before)]
    loads = [v for v in loads if x.raw(v) is not None or any(s[1] <= v < s[1] + s[4] for s in x.secs)]
    votes.update(set(loads))
    print("KickOff loop 0x%08X" % va, "loads " + " ".join("0x%08X" % v for v in loads) if loads else "")
if votes:
    print("device pointer, best guess: 0x%08X (%d of the loops)" % votes.most_common(1)[0])
