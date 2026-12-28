#!/usr/bin/env python3
"""sig.py <known.xbe> <new.xbe> <hex va>...: finds in a new game the library code known from another one.
Absolute operands are masked and printed, so a matched D3D function also gives the address of the new game's device
pointer. The best match is the one with one hit and many instructions."""
import re
import struct
import sys

from capstone import CS_ARCH_X86, CS_MODE_32, Cs

from xbe import Xbe

old, new = Xbe(sys.argv[1]), Xbe(sys.argv[2])
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True
for a in sys.argv[3:]:
    a = int(a, 16)
    o, pat, n, best = old.raw(a), b"", 0, None
    for i in md.disasm(old.d[o:o + 160], a):
        m, e = [re.escape(bytes([c])) for c in i.bytes], i.encoding
        for off, size in ((e.disp_offset, e.disp_size), (e.imm_offset, e.imm_size)):
            if size == 4 and off and (struct.unpack_from("<I", i.bytes, off)[0] >= 0x10000 or i.mnemonic == "call" or i.mnemonic[0] == "j"):
                m[off:off + 4] = [b"(.{4})"]
        pat += b"".join(m)
        n += 1
        hits = list(re.finditer(pat, new.d, re.S))
        if not hits:
            break
        best = n, hits
        if len(hits) == 1 and n >= 14:
            break
    if not best:
        print("%#x: nothing" % a)
        continue
    print("%#x: %d instructions, %d hits: %s" % (a, best[0], len(best[1]), "; ".join(
        "%#x [%s]" % (new.va(h.start()), " ".join("%x" % struct.unpack("<I", g)[0] for g in h.groups()[:5])) for h in best[1][:4])))
