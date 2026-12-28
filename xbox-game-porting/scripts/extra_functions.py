#!/usr/bin/env python3
"""Translate the functions of extra_functions.json only, into src/recomp/gen/recomp_extra.c.

A missed function costs a full regeneration and a long compile when it goes into seed_functions.json.
This writes just those bodies plus recomp_lookup_extra(va), which src/recomp_manual.c asks first.
Run from the toolkit's folder: extra_functions.py <xbe> <xr dir> <extra.json> <out.c>"""
import json
import os
import struct
import sys

sys.path.insert(0, os.getcwd())
from capstone import CS_ARCH_X86, CS_MODE_32, Cs
from capstone.x86 import X86_OP_IMM

xbe, xr, extra, out = sys.argv[1:5]
d = open(xbe, "rb").read()
base, = struct.unpack_from("<I", d, 0x104)
n, h = struct.unpack_from("<II", d, 0x11C)
secs = []
for i in range(n):
    fl, va, vs, ra, rs, nm = struct.unpack_from("<6I", d, h - base + i * 56)
    k = nm - base
    secs.append((d[k:d.index(b"\0", k)].decode(), va, ra, rs))
funcs = json.load(open(xr + "/disasm/functions.json"))
known = {int(f["start"], 16) for f in funcs}
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True
want, todo = [], [int(e["start"], 16) for e in json.load(open(extra))]
seen = set()
while todo:
    va = todo.pop()
    if va in seen or va in known:
        continue
    seen.add(va)
    name, sva, ra, rs = next(s for s in secs if s[1] <= va < s[1] + s[3])
    # Recursive descent: the end is past the last reachable instruction.
    work, done, end, count = [va], set(), va, 0
    while work:
        a = work.pop()
        while a not in done and sva <= a < sva + rs:
            ins = next(md.disasm(d[ra + a - sva:ra + a - sva + 16], a, 1), None)
            if ins is None:
                break
            done.add(a)
            count += 1
            end = max(end, a + ins.size)
            m, op = ins.mnemonic, ins.operands
            tgt = op[0].imm if op and op[0].type == X86_OP_IMM else None
            if m == "call" and tgt and tgt not in known and any(s[1] <= tgt < s[1] + s[3] for s in secs):
                todo.append(tgt)
            if m.startswith("j") and tgt and tgt not in known and va <= tgt < va + 0x4000:
                work.append(tgt)
            if m.startswith("ret") or m == "jmp":
                break
            a += ins.size
            if a in known:
                break
    want.append({"start": "0x%08X" % va, "end": "0x%08X" % end, "size": end - va, "name": "sub_%08X" % va, "section": name,
                 "confidence": 0.9, "detection_method": "call_target", "num_instructions": count, "has_prologue": False,
                 "calls_to": [], "called_by": []})
want.sort(key=lambda f: f["start"])
tmp = xr + "/extra"
os.makedirs(tmp, exist_ok=True)
json.dump(funcs + want, open(tmp + "/functions.json", "w"))

from tools.recomp import __main__ as M
one = M.BatchTranslator.translate_single
bodies = []


def every(self, addr):
    for f in want:
        c = one(self, int(f["start"], 16))
        if c:
            bodies.append(c)
        else:
            print("no translation for", f["start"], file=sys.stderr)
    return "ok"


M.BatchTranslator.translate_single = every
sys.argv = ["recomp", xbe, "-f", want[0]["start"], "--functions", tmp + "/functions.json", "--labels", xr + "/disasm/labels.json",
            "--func-id-dir", xr + "/func_id", "--abi-dir", xr + "/abi", "-o", tmp]
M.main()
with open(out, "w") as o:
    o.write("/* Written by config/extra_functions.py. */\n#define RECOMP_GENERATED_CODE\n#include \"recomp_funcs.h\"\n#include <math.h>\n\n")
    o.writelines("void %s(void);\n" % f["name"] for f in want)
    o.write("\n" + "\n\n".join(bodies) + "\n\nvoid (*recomp_lookup_extra(uint32_t va))(void)\n{\n    switch (va) {\n")
    o.writelines("    case %su: return %s;\n" % (f["start"], f["name"]) for f in want)
    o.write("    }\n    return 0;\n}\n")
print("%d functions: %s" % (len(want), " ".join(f["start"][4:] for f in want)), file=sys.stderr)
