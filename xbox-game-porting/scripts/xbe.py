#!/usr/bin/env python3
"""xbe.py <default.xbe>: title, XDK library versions, sections and kernel imports. The other scripts import it."""
import json
import struct
import sys

NOCODE = {".rdata", ".data", "XON_RD", ".data1", "BINKDATA", "DOLBY", "$$XTIMAGE", "$$XSIMAGE", ".XTLID"}


class Xbe:
    def __init__(self, path):
        d = self.d = open(path, "rb").read()
        if d[:4] != b"XBEH":
            sys.exit(path + ": not an XBE")
        u = lambda o: struct.unpack_from("<I", d, o)[0]
        self.base, n, h = u(0x104), u(0x11C), u(0x120)
        self.secs = []                                  # name, va, raw offset, raw size, virtual size
        for i in range(n):
            _, va, vs, ra, rs, nm = struct.unpack_from("<6I", d, h - self.base + i * 56)
            k = nm - self.base
            self.secs.append((d[k:d.index(b"\0", k)].decode("latin1"), va, ra, rs, vs))
        self.code = [s for s in self.secs if s[0] not in NOCODE and not s[0].startswith("$$")]
        cert = u(0x118) - self.base
        self.title_id = u(cert + 8)
        self.title = d[cert + 12:cert + 92].decode("utf-16-le").split("\0")[0]
        self.region = u(cert + 0xA0)
        self.libs = []
        for i in range(u(0x160)):
            o = u(0x164) - self.base + i * 16
            a, b, c = struct.unpack_from("<3H", d, o + 8)
            self.libs.append((d[o:o + 8].rstrip(b"\0").decode("latin1"), "%d.%d.%d" % (a, b, c)))
        inside = lambda v: any(s[1] <= v < s[1] + s[4] for s in self.secs)
        self.entry = next((u(0x128) ^ k for k in (0xA8FC57AB, 0x94859D4B) if inside(u(0x128) ^ k)), 0)
        self.thunks = next((u(0x158) ^ k for k in (0x5B6D40B6, 0xEFB1F152) if inside(u(0x158) ^ k)), 0)
        self.imports, o = [], self.raw(self.thunks)     # kernel ordinals in table order
        while o and u(o):
            self.imports.append(u(o) & 0x7FFFFFFF)
            o += 4

    def raw(self, va, code=False):
        """File offset of an address, or None."""
        return next((s[2] + va - s[1] for s in (self.code if code else self.secs) if s[1] <= va < s[1] + s[3]), None)

    def va(self, off):
        return next((s[1] + off - s[2] for s in self.secs if s[2] <= off < s[2] + s[3]), 0)

    def find(self, pat):
        i = self.d.find(pat)
        while i >= 0:
            yield i
            i = self.d.find(pat, i + 1)


def functions(path):
    """Sorted (start, end) of the toolkit's functions.json."""
    f = json.load(open(path))
    f = f if isinstance(f, list) else f.get("functions", list(f.values()))
    num = lambda v: int(v, 16) if isinstance(v, str) else v
    return sorted((num(x["start"]), num(x["end"])) for x in f)


if __name__ == "__main__":
    x = Xbe(sys.argv[1])
    print("%s  title id %08X  region %X  entry 0x%08X  base 0x%08X" % (x.title, x.title_id, x.region, x.entry, x.base))
    print("libraries: " + "  ".join("%s %s" % l for l in x.libs))
    for s in x.secs:
        print("  %-10s 0x%08X  file 0x%X  size 0x%X (memory 0x%X)" % s)
    print("%d kernel imports at 0x%08X: %s" % (len(x.imports), x.thunks, " ".join(map(str, x.imports))))
