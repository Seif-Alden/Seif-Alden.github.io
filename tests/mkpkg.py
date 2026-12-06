"""Synthetic PS4-like PKG generator (matches the layout pkg_tool parses). For testing only."""
import struct, zlib, hashlib, random, sys

def sha(b): return hashlib.sha256(b).digest()

def png(w, h, fn):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw += bytes(fn(x, y))
    def ch(t, d):
        c = t + d
        return struct.pack('>I', len(d)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)
    ih = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', ih) + ch(b'IDAT', zlib.compress(bytes(raw), 9)) + ch(b'IEND', b'')

def sfo(title):
    keys = [(b'TITLE', title.encode(), 128), (b'TITLE_01', title.encode(), 128), (b'TITLE_ID', b'CUSA00000', 16)]
    ktab = b''; ents = b''; dtab = b''
    for k, v, mx in keys:
        ents += struct.pack('<HHIII', len(ktab), 0x204 if k != b'TITLE_ID' else 0x204, len(v) + 1, mx, len(dtab))
        ktab += k + b'\0'
        dtab += v + b'\0' + b'\0' * (mx - len(v) - 1)
    ko = 20 + 16 * len(keys); do = ko + len(ktab)
    do = (do + 3) & ~3; ktab = ktab.ljust(do - ko, b'\0')
    return b'\0PSF' + struct.pack('<IIII', 0x101, ko, do, len(keys)) + ents + ktab + dtab

def dds(w, h, seed=1):
    rnd = random.Random(seed)
    hd = bytearray(128); hd[0:4] = b'DDS '
    struct.pack_into('<I', hd, 4, 124); struct.pack_into('<I', hd, 12, h); struct.pack_into('<I', hd, 16, w)
    hd[84:88] = b'DXT1'
    return bytes(hd) + bytes(rnd.randrange(256) for _ in range((w // 4) * (h // 4) * 8))

def build(path, bad_entry_id=None, tail_mb=6, enc_odd=True, seed=7):
    rnd = random.Random(seed)
    icon = png(256, 256, lambda x, y: ((x * 255 // 255) & 255, (y) & 255, ((x ^ y) + rnd.randrange(8)) & 255))
    pic0 = png(320, 180, lambda x, y: (x * 255 // 320, y * 255 // 180, 120))
    pic1 = png(320, 180, lambda x, y: (30, x * 255 // 320, y * 255 // 180))
    # make slots roomy so a simple replacement image fits; tail pad with tEXt-free zeros is not valid PNG,
    # so slot == original png length (like real PKGs)
    entries = [
        (0x0001, None, 0, b''),                 # digests (filled later)
        (0x0200, None, 0, b''),                 # names (filled later)
        (0x1000, 'param.sfo', 0, sfo('Original Game Title')),
        (0x1200, 'icon0.png', 0, icon),
        (0x1220, 'pic0.png', 0, pic0),
        (0x1006, 'pic1.png', 0, pic1),
        (0x1280, 'icon0.dds', 0, dds(64, 64)),
        (0x0403, 'npbind.dat', 0x80000000 if enc_odd else 0, bytes(rnd.randrange(256) for _ in range(100))),
    ]
    n = len(entries); to = 0x2000
    names = b'\0'; noff = {}
    for i, (eid, nm, f1, d) in enumerate(entries):
        if nm: noff[i] = len(names); names += nm.encode() + b'\0'
    pos = to + 32 * n
    layout = []
    for i, (eid, nm, f1, d) in enumerate(entries):
        if eid == 0x0001: size = 32 * n
        elif eid == 0x0200: size = len(names)
        else: size = len(d)
        padded = (size + 15) & ~15
        layout.append((pos, size)); pos += (padded + 15) & ~15
    bo = 0x2000; bs = pos - bo
    P = bytearray(bo + bs)
    for i, (eid, nm, f1, d) in enumerate(entries):
        off, size = layout[i]
        if eid == 0x0200: P[off:off + size] = names
        elif eid != 0x0001: P[off:off + len(d)] = d
        if eid == 0x403:  # encrypted-looking, random pad bytes inside the 16-byte padded window
            for j in range(size, (size + 15) & ~15): P[off + j] = rnd.randrange(256)
    for i, (eid, nm, f1, d) in enumerate(entries):
        off, size = layout[i]
        struct.pack_into('>IIIIII', P, to + 32 * i, eid, noff.get(i, 0), f1, 0, off, size)
    dg_i = 0; dg_off, dg_size = layout[0]
    nt_off = layout[1][0]
    # fix name offsets: tool reads e.no relative to names-entry offset
    for i, (eid, nm, f1, d) in enumerate(entries):
        pass
    for i, (eid, nm, f1, d) in enumerate(entries):
        if eid == 1: continue
        off, size = layout[i]
        sz = ((size + 15) & ~15) if (f1 & 0x80000000) else size
        h = sha(bytes(P[off:off + sz]))
        if bad_entry_id == eid: h = bytes(b ^ 0xff for b in h)
        P[dg_off + 32 * i: dg_off + 32 * i + 32] = h
    struct.pack_into('>I', P, 0, 0x7F434E54)
    struct.pack_into('>I', P, 0x10, n); struct.pack_into('>H', P, 0x14, n); struct.pack_into('>I', P, 0x18, to)
    struct.pack_into('>I', P, 0x24, bo); struct.pack_into('>I', P, 0x2C, bs)
    P[0x100:0x120] = sha(bytes(P[bo:dg_off + dg_size]))
    P[0x120:0x140] = sha(bytes(P[bo:to + n * 32]))
    P[0x140:0x160] = sha(bytes(P[dg_off:dg_off + dg_size]))
    P[0x160:0x180] = sha(bytes(P[bo:bo + bs]))
    P[0xfe0:0x1000] = sha(bytes(P[0:0xfe0]))
    from pkgsig import hdr_sig; P[0x1000:0x1100] = hdr_sig(bytes(P[0:0x1000]))
    tail = bytes(random.Random(99).randrange(256) for _ in range(1 << 16)) * (tail_mb * 16)
    open(path, 'wb').write(bytes(P) + tail)
    return layout

if __name__ == '__main__':
    build(sys.argv[1], bad_entry_id=int(sys.argv[2], 0) if len(sys.argv) > 2 else None)
