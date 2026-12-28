#!/usr/bin/env python3
"""disasm.py <xbe> <hex va> [instructions]: x86 at an address; goes on past bytes that do not decode."""
import sys

from capstone import CS_ARCH_X86, CS_MODE_32, Cs

from xbe import Xbe

x, va, n = Xbe(sys.argv[1]), int(sys.argv[2], 16), int(sys.argv[3]) if len(sys.argv) > 3 else 60
o = x.raw(va)
if o is None:
    sys.exit("no such address in the file")
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.skipdata = True
for _, i in zip(range(n), md.disasm(x.d[o:o + n * 15], va)):
    print("%08X  %-20s %s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
