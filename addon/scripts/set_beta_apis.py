#!/usr/bin/python3
"""Liga/desliga o experimento "Beta APIs" (gametest) no level.dat de um mundo Bedrock.
Uso: set_beta_apis.py <pasta do mundo> on|off     — SÓ para o mundo de teste."""
import struct, sys
from pathlib import Path

def r_str(b, i):
    n = struct.unpack_from("<H", b, i)[0]
    return b[i + 2 : i + 2 + n].decode("utf-8", "replace"), i + 2 + n

def r_payload(t, b, i):
    if t == 1: return struct.unpack_from("<b", b, i)[0], i + 1
    if t == 2: return struct.unpack_from("<h", b, i)[0], i + 2
    if t == 3: return struct.unpack_from("<i", b, i)[0], i + 4
    if t == 4: return struct.unpack_from("<q", b, i)[0], i + 8
    if t == 5: return struct.unpack_from("<f", b, i)[0], i + 4
    if t == 6: return struct.unpack_from("<d", b, i)[0], i + 8
    if t == 7:
        n = struct.unpack_from("<i", b, i)[0]; return bytes(b[i + 4 : i + 4 + n]), i + 4 + n
    if t == 8: return r_str(b, i)
    if t == 9:
        et = b[i]; n = struct.unpack_from("<i", b, i + 1)[0]; i += 5; out = []
        for _ in range(n):
            v, i = r_payload(et, b, i); out.append(v)
        return (et, out), i
    if t == 10:
        out = []
        while True:
            tt = b[i]; i += 1
            if tt == 0: return out, i
            name, i = r_str(b, i); v, i = r_payload(tt, b, i); out.append((tt, name, v))
    if t == 11:
        n = struct.unpack_from("<i", b, i)[0]; return list(struct.unpack_from(f"<{n}i", b, i + 4)), i + 4 + 4 * n
    if t == 12:
        n = struct.unpack_from("<i", b, i)[0]; return list(struct.unpack_from(f"<{n}q", b, i + 4)), i + 4 + 8 * n
    raise ValueError(t)

def w_str(s):
    e = s.encode(); return struct.pack("<H", len(e)) + e

def w_payload(t, v):
    if t == 1: return struct.pack("<b", v)
    if t == 2: return struct.pack("<h", v)
    if t == 3: return struct.pack("<i", v)
    if t == 4: return struct.pack("<q", v)
    if t == 5: return struct.pack("<f", v)
    if t == 6: return struct.pack("<d", v)
    if t == 7: return struct.pack("<i", len(v)) + v
    if t == 8: return w_str(v)
    if t == 9:
        et, items = v; return bytes([et]) + struct.pack("<i", len(items)) + b"".join(w_payload(et, x) for x in items)
    if t == 10: return b"".join(bytes([tt]) + w_str(n) + w_payload(tt, vv) for tt, n, vv in v) + b"\x00"
    if t == 11: return struct.pack("<i", len(v)) + struct.pack(f"<{len(v)}i", *v)
    if t == 12: return struct.pack("<i", len(v)) + struct.pack(f"<{len(v)}q", *v)
    raise ValueError(t)

def main():
    world, mode = Path(sys.argv[1]), sys.argv[2]
    f = world / "level.dat"
    raw = f.read_bytes()
    version = raw[:4]
    body = raw[8:]
    t = body[0]; name, i = r_str(body, 1); root, _ = r_payload(t, body, i)
    on = 1 if mode == "on" else 0
    exp = next((e for e in root if e[1] == "experiments"), None)
    if exp is None:
        exp = (10, "experiments", []); root.append(exp)
    items = exp[2]
    def setb(k, v):
        for idx, (tt, n, _) in enumerate(items):
            if n == k:
                items[idx] = (1, k, v); return
        items.append((1, k, v))
    setb("gametest", on)
    if on:
        setb("experiments_ever_used", 1)
        setb("saved_with_toggled_experiments", 1)
    out = bytes([t]) + w_str(name) + w_payload(t, root)
    f.write_bytes(version + struct.pack("<i", len(out)) + out)
    print("experiments:", [(n, v) for _, n, v in items])

main()
