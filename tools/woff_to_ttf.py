#!/usr/bin/env python3
"""Decompress WOFF 1.0 fonts to plain TrueType, stdlib only.

Inkscape cannot render .woff, so fonts/ holds .ttf made with:
    python3 tools/woff_to_ttf.py fonts/ path/to/*.woff
"""
import struct, sys, zlib, math
from pathlib import Path

def convert(src, dst):
    b = Path(src).read_bytes()
    sig, flavor, _len, num, _r, _total = struct.unpack(">4sIIHHI", b[:20])
    assert sig == b"wOFF", src
    entries = [struct.unpack(">4sIIII", b[44 + 20 * i: 64 + 20 * i]) for i in range(num)]
    es = int(math.log2(num)); sr = (2 ** es) * 16
    head = struct.pack(">IHHHH", flavor, num, sr, es, num * 16 - sr)
    off = 12 + 16 * num
    recs, data = b"", b""
    for tag, o, clen, olen, csum in sorted(entries):
        raw = b[o:o + clen]
        if clen < olen:
            raw = zlib.decompress(raw)
        recs += struct.pack(">4sIII", tag, csum, off + len(data), olen)
        data += raw + b"\0" * (-len(raw) % 4)
    Path(dst).write_bytes(head + recs + data)

for src in sys.argv[2:]:
    convert(src, Path(sys.argv[1]) / (Path(src).stem + ".ttf"))
