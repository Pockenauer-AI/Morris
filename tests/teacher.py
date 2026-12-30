"""Download gates. An independent Python framing check and the pinned C++ reader."""
import ctypes as c
from math import comb
from pathlib import Path
import random
import struct
import sys
import json

from reference import State, WIRE_INDEX, NEAR, TRIPLES, Game
from test_rules import automorphisms
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import egwy
from count_positions import orbits

if not __debug__:
    raise RuntimeError("run without -O")
BIN = egwy.ROOT / "build/teacher"
U64, U32, I = c.c_uint64, c.c_uint32, c.c_int


def setup():
    ref = c.CDLL(str(BIN / "egwy_ref.dll"))
    ref.ref_open.restype = c.c_void_p
    ref.ref_close.argtypes = [c.c_void_p]
    ref.ref_probe.argtypes = [c.c_void_p,U32,U32,I,I,c.POINTER(U64),c.c_char_p]
    ref.db = ref.ref_open(bytes(egwy.DB))
    assert ref.db
    return ref


def probe(ref, p):
    def mask(side):
        return sum(1 << i for i,v in enumerate(p.board) if v == side)
    a, b = mask(p.player), mask(p.enemy)
    h, k = p.reserve(p.player), p.reserve(p.enemy)
    out = (U64*4)()
    name = c.create_string_buffer(64)
    rc = ref.ref_probe(ref.db, a, b, h, k, out, name)
    expected = (f"placing_{h}_{k}_" if h else "moving_") + f"{a.bit_count()}_{b.bit_count()}.mtb"
    assert not rc and name.value.decode() == expected, (p.text(), expected, rc)
    slot, raw, wdl, distance = out
    assert (wdl, distance) == ((1,65535) if not raw else (2 if raw%2==0 else 0,raw-1))
    return slot, raw


def structure(file, expected, z):
    with file.open("rb") as f:
        tag, width, n, blocks, over = struct.unpack("<4sIQQQ", f.read(32))
        assert (tag, width, n, blocks) == (b"MTB1",65536,expected,(expected+65535)//65536)
        assert over <= min(n, 100000)
        offsets = struct.unpack(f"<{blocks+1}Q", f.read(8*(blocks+1)))
        ix = struct.unpack(f"<{over}Q", f.read(8*over))
        vals = struct.unpack(f"<{over}H", f.read(2*over))
        assert list(ix) == sorted(set(ix)) and all(i < n for i in ix) and all(v>=255 for v in vals)
        assert offsets[0] == 0 and offsets[-1] + f.tell() == file.stat().st_size
        dest = c.create_string_buffer(width)
        first = None
        escapes = []
        for i,(l,r) in enumerate(zip(offsets,offsets[1:])):
            assert 0 < r-l <= 66000
            buf = f.read(r-l)
            got = z.ZSTD_decompress(dest,width,buf,len(buf))
            assert got == min(n-width*i,width)
            if first is None:
                first = dest.raw[0]
            block = dest.raw[:got]
            if 255 in block:
                escapes.extend(i*width+j for j,v in enumerate(block) if v==255)
                assert len(escapes) <= over
        assert tuple(escapes) == ix
        return first if first!=255 else vals[0]


def stage(which):
    ref = setup()
    adj, lines, maps = (U32*24)(), (U32*16)(), (I*384)()
    ref.ref_geometry(adj,lines,maps)
    assert list(adj) == [sum(1<<j for j in row) for row in NEAR]
    assert set(lines) == {sum(1<<j for j in row) for row in TRIPLES}
    translate = {tuple(WIRE_INDEX[maps[j+WIRE_INDEX.index(i)]] for i in range(24)) for j in range(0,384,24)}
    assert automorphisms() == translate
    z = c.CDLL(str(BIN / "zstd.dll"))
    z.ZSTD_decompress.restype = c.c_size_t
    orbs = orbits()
    names = egwy.selected(which)
    for i,name in enumerate(names):
        if i and i%32==0:
            ref.ref_close(ref.db)
            ref=setup()
        parts = list(map(int,Path(name).stem.split("_")[1:]))
        h,k,a,b = parts if len(parts)==4 else [0,0,*parts]
        first = structure(egwy.DB/name, orbs[a,0] * comb(24-a,b), z)
        # Lexicographically smallest masks occupy the lowest contiguous bits.
        s = "b" if h!=k else "w"
        p = State(s*a+("w" if s=="b" else "b")*b+"."*(24-a-b), k,h,s).validate()
        assert probe(ref,p)==(0, first), name
    start = State()
    assert probe(ref,start)==(0,0)
    opening = [probe(ref,start.after(m)) for m in start.turns()]
    assert len(opening)==24 and min(v for i,v in opening)==0
    assert all(v==0 or v%2==0 for i,v in opening)
    assert max(i for i,v in opening)<24
    assert probe(ref,State.parse("000006/10a000/00/w"))[1]==1
    rng = random.Random(273)
    roots = 0
    for sector in ([(3,3,0,0)] if which=="A" else
                   [(3,3,0,0),(3,4,0,0),(4,3,0,0),(4,4,0,0),(9,9,0,0),
                    (3,9,0,0),(9,3,0,0),(2,3,1,0),(3,3,1,0),(3,4,1,0),(2,3,1,1)]):
        a,b,h,k = sector
        for _ in range(32):
            # Only zero hands permit swapping the physical side freely.
            side = ("b" if h!=k else "w") if h else rng.choice("wb")
            cells = list(side*a+("b" if side=="w" else "w")*b+"."*(24-a-b))
            rng.shuffle(cells)
            p = State("".join(cells),k,h,side).validate()
            children = [probe(ref,p.after(m))[1] for m in p.turns()]
            losses = [v for v in children if v%2]
            expected = (1 if not children else min(losses)+1 if losses else
                        0 if 0 in children else max(children)+1)
            assert probe(ref,p)[1] == expected, (p.text(),expected)
            roots += 1
    ref.ref_close(ref.db)
    print(json.dumps(dict(stage=which,files=len(names),seed=273,backups=roots,opening=opening)))


if __name__=="__main__":
    if sys.argv[1]=="stage":
        stage(sys.argv[2])
