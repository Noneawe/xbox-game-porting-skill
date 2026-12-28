#!/usr/bin/env python3
"""xdvdfs.py <image.iso> [out folder]: lists (and extracts) an Xbox disc image, plain or full; marks files cut off by a truncated image."""
import os
import struct
import sys

f = open(sys.argv[1], "rb")
out = sys.argv[2] if len(sys.argv) > 2 else None
size = os.path.getsize(sys.argv[1])
for base in (0, 0x18300000, 0xFD90000, 0x2080000):
    f.seek(base + 0x10000)
    if f.read(20) == b"MICROSOFT*XBOX*MEDIA":
        break
else:
    sys.exit("no Xbox file system in this image")
root, length = struct.unpack("<II", f.read(8))
total = cut = 0


def walk(sector, length, path):
    global total, cut
    if not length:
        return
    f.seek(base + sector * 2048)
    d, todo, seen = f.read(length), [0], set()
    while todo:
        o = todo.pop()
        if o in seen or o + 14 > len(d):
            continue
        seen.add(o)
        left, right, start, n, attr, k = struct.unpack_from("<HHIIBB", d, o)
        if left == 0xFFFF:
            continue
        name = d[o + 14:o + 14 + k].decode("latin1")
        if not name or "/" in name or "\\" in name or "\0" in name or name in ("..", "."):
            sys.exit("bad file name in the image: %r" % name)
        todo += [v * 4 for v in (left, right) if v]
        p = path + "/" + name if path else name
        if attr & 16:
            walk(start, n, p)
            continue
        total += n
        short = base + start * 2048 + n > size
        cut += short
        print(n, p, "TRUNCATED" if short else "")
        if out:
            q = os.path.join(out, p)
            os.makedirs(os.path.dirname(q), exist_ok=True)
            f.seek(base + start * 2048)
            with open(q, "wb") as w:
                while n > 0 and (c := f.read(min(n, 1 << 22))):
                    w.write(c)
                    n -= len(c)


walk(root, length, "")
print("total %d bytes, %d files truncated" % (total, cut))
sys.exit(1 if cut else 0)
