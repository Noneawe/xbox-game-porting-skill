#!/usr/bin/env python3
"""Functions the disassembler missed: reached only through a pointer (vtables, callback tables, thread starts).

find_seeds.py default.xbe functions.json > seed_functions.json
A candidate is a 32-bit value in the image that points into code, is no known function start, follows
padding or a return or lies in no known function, and disassembles cleanly to a return or a jump.
Meant to give too many rather than too few: a seed too many costs a little code, a missing one stops the game."""
import bisect
import json
import sys

from capstone import CS_ARCH_X86, CS_MODE_32, Cs

from xbe import NOCODE, Xbe, functions

x = Xbe(sys.argv[1])
d, spans = x.d, functions(sys.argv[2])
starts = [s for s, _ in spans]
secs, code = [s[:4] for s in x.secs], [s[:4] for s in x.code]
LO, HI = min(s[1] for s in code), max(s[1] + s[3] for s in code)
md = Cs(CS_ARCH_X86, CS_MODE_32)


def clean(raw, end, va):
    """Runs to a ret/jmp without a bad byte or padding."""
    for k, ins in enumerate(md.disasm(d[raw:min(end, raw + 6000)], va)):
        if ins.mnemonic in ("int3", "in", "out", "hlt", "cli", "sti", "insb", "insd", "outsb", "outsd", "arpl", "lds", "les", "bound"):
            return False
        if ins.bytes[:2] == b"\0\0":
            return False
        if ins.mnemonic.startswith("ret") or ins.mnemonic == "jmp":
            return k > 0 or ins.mnemonic == "jmp" or len(ins.bytes) in (1, 3)
    return False


found = {}
for name, va, ra, rs in secs:
    if name.startswith("$$") or name in ("DOLBY", ".XTLID"):
        continue
    step = 4 if name in NOCODE else 1
    for off in range((-va) % 4 if step == 4 else 0, rs - 3, step):
        p = int.from_bytes(d[ra + off:ra + off + 4], "little")
        if not LO <= p < HI or p in found:
            continue
        s = next((s for s in code if s[1] <= p < s[1] + s[3]), None)
        if not s:
            continue
        i = bisect.bisect_right(starts, p) - 1
        if i >= 0 and starts[i] == p:
            continue
        inside = i >= 0 and p < spans[i][1]
        raw = s[2] + p - s[1]
        prev = d[raw - 1]
        if step == 1 and d[ra + off - 1] not in (0x68, 0xC7, 0xB8, 0xB9, 0xBA, 0xBB, 0xBD, 0xBE, 0xBF) and d[ra + off - 3:ra + off - 1] != b"\xc7\x05" \
                and not any(d[ra + off - k] == 0xC7 for k in (2, 3, 4, 6, 7)):
            continue
        hole = not inside and p % 16 == 0       # behind functions that end in a loop there is no padding, and they come in rows
        if not (hole or prev in (0xCC, 0x90, 0xC3) or d[raw - 3] == 0xC2):
            continue
        if inside and prev != 0xCC:        # a jump table's target or a label
            continue
        if clean(raw, s[2] + s[3], p):
            found[p] = "pointer from %s 0x%08X%s" % (name, va + off, ", inside 0x%08X" % starts[i] if inside else "")
json.dump([{"start": "0x%08X" % p, "note": found[p]} for p in sorted(found)], sys.stdout, indent=1)
print("%d seeds" % len(found), file=sys.stderr)
