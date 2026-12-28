#!/usr/bin/env python3
"""gen_thunks.py <xbe> > thunks.h: the title's kernel imports in table order, and the bytes of arguments each call pops."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from xbe import Xbe

ARGS = {    # ordinal: bytes; data exports and fastcalls are left out, a call of one of those stops run32 with a signal
    1: 0, 2: 16, 3: 24, 4: 4, 8: 0, 14: 4, 15: 8, 17: 4, 23: 4, 24: 20, 44: 8, 46: 24, 47: 8, 49: 4, 65: 24, 67: 8,
    69: 4, 74: 8, 81: 8, 83: 16, 87: 0, 91: 4, 95: 4, 97: 4, 98: 4, 99: 12, 100: 4, 107: 12, 109: 28, 113: 8,
    119: 12, 125: 0, 128: 4, 129: 0, 137: 4, 139: 4, 142: 4, 143: 8, 145: 12, 149: 16, 150: 20, 151: 4, 153: 12,
    158: 32, 159: 20, 160: 0, 161: 0, 165: 4, 166: 20, 167: 8, 168: 8, 171: 4, 172: 8, 173: 4, 175: 12, 176: 8,
    178: 12, 179: 4, 180: 4, 182: 12, 184: 20, 186: 4, 187: 4, 189: 16, 190: 36, 196: 40, 198: 8, 199: 12, 200: 40,
    202: 24, 203: 8, 205: 8, 207: 40, 211: 20, 215: 12, 217: 8, 218: 20, 219: 32, 224: 8, 225: 8, 226: 20, 233: 12,
    234: 16, 236: 32, 238: 0, 246: 12, 250: 0, 255: 40, 258: 4, 269: 12, 277: 4, 279: 12, 289: 8, 291: 4, 294: 4,
    301: 4, 302: 4, 308: 12, 312: 16, 327: 4, 328: 4, 335: 4, 336: 12, 337: 8, 358: 0, 359: 4, 360: 0,
}
o = Xbe(sys.argv[1]).imports
missing = [i for i in o if i not in ARGS]
print("static const unsigned short ord[]={%s};static const signed char args[]={%s};" % (",".join(map(str, o)), ",".join(str(ARGS.get(i, -1)) for i in o)))
if missing:
    print("no argument size known for ordinals", *missing, file=sys.stderr)
