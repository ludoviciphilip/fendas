#!/usr/bin/env python3
"""Folhas de revisão dos Carcereiros e checagens.

build_dis_carcereiros_sheets.py [renders|poses|check|clips <id>] [id ...]
Renderiza cópias em $CARC_TMP (um render por vez) com duas âncoras invisíveis para manter a mesma escala.
"""
import copy
import json
import os
import resource
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TMP = Path(os.environ.get("CARC_TMP", "/home/luis/.hermes/cache/scratch/tmp_carcereiros"))
MCP = Path.home() / "Projects/tools/blockbench-mcp-plugin"
IDS = ("carcereiro_corrente", "carcereiro_escudo", "carcereiro_diretor")
BG = (150, 150, 154)


def lift():
    hard = resource.getrlimit(resource.RLIMIT_AS)[1]
    resource.setrlimit(resource.RLIMIT_AS, (hard, hard))


def call(tool, args, root=TMP):
    r = subprocess.run([str(MCP / "node_modules/.bin/bun"), "run", "headless/call.ts", "--root", str(root), tool,
                        json.dumps(args)], cwd=MCP, preexec_fn=lift, capture_output=True, text=True, timeout=150,
                       env={**os.environ, "TMPDIR": str(TMP)})
    if r.returncode:
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    return r.stdout


def anchored(mid, half=26, top=50):
    doc = json.loads((HERE / f"{mid}.bbmodel").read_text())
    root = doc["outliner"][0]
    for n, (x, y, z) in enumerate(((-half, -2, -half), (half, top, half))):
        uid = f"00000000-0000-0000-0000-00000000000{n}"
        doc["elements"].append({"uuid": uid, "name": f"anchor{n}", "type": "cube", "from": [x, y, z],
                                "to": [x + .01, y + .01, z + .01], "origin": [0, 0, 0], "box_uv": False, "faces": {}})
        root["children"].append(uid)
    (TMP / f"{mid}.bbmodel").write_text(json.dumps(doc))


def render(mid, view, clip=None, time=0, size=900):
    out = TMP / "r.png"
    args = {"file": f"{mid}.bbmodel", "view": view, "orthographic": True, "lighting": "flat", "width": size,
            "height": size, "output": "r.png", "overwrite": True, "transparent": True}
    if clip:
        args.update(clip=clip, time=time)
    call("bbmodel_render", args)
    return Image.open(out).convert("RGBA")


def tile(img, box, w, h):
    c = Image.new("RGBA", img.size, BG + (255,))
    c.alpha_composite(img)
    return c.crop(box).resize((w, h), Image.LANCZOS)


def common_box(imgs, pad=8):
    boxes = [i.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox() for i in imgs]
    W = imgs[0].width
    half = max(max(W / 2 - b[0], b[2] - W / 2) for b in boxes) + pad
    top, bot = min(b[1] for b in boxes) - pad, max(b[3] for b in boxes) + pad
    return (int(W / 2 - half), top, int(W / 2 + half), bot)


def grid(rows, labels, out, width=1590):
    """rows: lista de listas de RGBA do mesmo tamanho; cada linha com o mesmo recorte e escala."""
    ncol = max(len(r) for r in rows)
    boxes = [common_box(r) for r in rows]
    bw = max(b[2] - b[0] for b in boxes)
    cw = width // ncol
    sc = cw / bw
    strips = []
    for r, b, lab in zip(rows, boxes, labels):
        W = r[0].width
        b = (int(W / 2 - bw / 2), b[1], int(W / 2 + bw / 2), b[3])
        h = int((b[3] - b[1]) * sc)
        s = Image.new("RGB", (cw * ncol, h + 16), BG)
        for i, im in enumerate(r):
            s.paste(tile(im, b, cw, h).convert("RGB"), (i * cw, 16))
        ImageDraw.Draw(s).text((6, 3), lab, fill=(20, 20, 24))
        strips.append(s)
    sheet = Image.new("RGB", (strips[0].width, sum(s.height for s in strips)), BG)
    y = 0
    for s in strips:
        sheet.paste(s, (0, y))
        y += s.height
    sheet.save(out)
    print(out, sheet.size)


def renders(ids):
    for mid in ids:
        anchored(mid)
    rows = [[render(mid, v, "idle", 0) for v in ("front", "three-quarter", "right", "back")] for mid in ids]
    return rows


def sheet_turn(ids):
    rows = renders(ids)
    out = HERE / "previews" / "dis_carcereiros.png" if len(ids) == 3 else TMP / f"turn_{ids[0]}.png"
    labels = [f"{m}  (frente, 3/4, lado, costas)" for m in ids]
    grid(rows, labels, out)
    if len(ids) == 3:  # turnaround do concept em cima
        cv = Image.open(out)
        refs = [Image.open(ROOT / f"docs/concept/turnaround/hostil_carcereiros_{i}.webp").convert("RGB") for i in range(3)]
        w = cv.width // 3
        h = int(refs[0].height * w / refs[0].width)
        sheet = Image.new("RGB", (cv.width, cv.height + h), BG)
        for i, r in enumerate(refs):
            sheet.paste(r.resize((w, h), Image.LANCZOS), (i * w, 0))
        sheet.paste(cv, (0, h))
        sheet.save(out)
        print(out, sheet.size)


def sheet_poses(ids):
    spec = (("windup", None), ("attack", .5), ("death", None))
    rows = []
    for mid in ids:
        anchored(mid, 38, 52)
        doc = json.loads((HERE / f"{mid}.bbmodel").read_text())
        ln = {a["name"]: a["length"] for a in doc["animations"]}
        row = []
        for clip, frac in spec:
            t = ln[clip] * (frac if frac else 1)
            row.append(render(mid, "three-quarter", clip, round(t, 3)))
        rows.append(row)
    out = HERE / "previews" / "dis_carcereiros_poses.png" if len(ids) == 3 else TMP / f"poses_{ids[0]}.png"
    grid(rows, [f"{m}  (fim do windup, meio do attack, fim da death)" for m in ids], out, 1500)


def sheet_clips(mid, view="three-quarter"):
    """tira de diagnóstico com vários instantes de cada clipe."""
    anchored(mid, 38, 52)
    doc = json.loads((HERE / f"{mid}.bbmodel").read_text())
    ln = {a["name"]: a["length"] for a in doc["animations"]}
    plan = {"idle": (0, .25, .5), "move": (0, .25, .5), "windup": (.25, .55, 1), "attack": (.25, .6, 1),
            "recovery": (.25, .6, 1), "death": (.2, .5, 1), "hit": (0, .27, 1)}
    rows = []
    for names in (("windup", "attack"), ("recovery", "death"), ("move", "hit")):
        rows.append([render(mid, view, c, round(ln[c] * f, 3), 600) for c in names for f in plan[c]])
    grid(rows, ["windup | attack", "recovery | death", "move | hit"], TMP / f"clips_{mid}.png", 1560)


def check(ids):
    """validadores, cubos, altura, fronteiras entre clipes e peças abaixo do chão."""
    import build_dis_desbotados as D
    for mid in ids:
        doc = json.loads((HERE / f"{mid}.bbmodel").read_text())
        anchored(mid)
        (TMP / f"{mid}.bbmodel").write_text((HERE / f"{mid}.bbmodel").read_text())
        print("=====", mid, "cubos", len(doc["elements"]))
        print(call("bbmodel_validate", {"file": f"{mid}.bbmodel"})[:2500])
        print(call("bbmodel_validate_animations", {"file": f"{mid}.bbmodel"})[:3500])
        m = D.Model(mid)
        groups = {g["uuid"]: g for g in doc["groups"]}
        cubes = {e["uuid"]: e for e in doc["elements"]}

        def walk(node, parent):
            g = groups[node["uuid"]]
            m.bone(g["name"], parent, g["origin"], g["rotation"])
            for k in node["children"]:
                if isinstance(k, str):
                    e = cubes[k]
                    m.box(g["name"], e["name"], e["from"], e["to"], None, e.get("rotation"), e["origin"])
                else:
                    walk(k, g["name"])
        walk(doc["outliner"][0], None)
        print("altura repouso: topo", round(max(p[1] for c in m.cubes for p in m.corners(c)), 1),
              "sem arma", round(max(p[1] for c in m.cubes for p in m.corners(c) if c["bone"] != "halberd"), 1))
        anims = {}
        for a in doc["animations"]:
            tr = {}
            for an in a["animators"].values():
                for k in sorted(an["keyframes"], key=lambda k: k["time"]):
                    v = [float(k["data_points"][0][c]) for c in "xyz"]
                    tr.setdefault(an["name"], {}).setdefault(k["channel"][0], []).append((k["time"], v))
            anims[a["name"]] = (a["length"], tr)

        def at(name, i):
            _, tr = anims[name]
            return {b: {c: vals[i][1] for c, vals in ch.items()} for b, ch in tr.items()}

        def verts(pose):
            w = m.world(pose)
            out = []
            for c in m.cubes:
                M, t = w[c["bone"]]
                out.append((c["name"], [[sum(M[i][k] * p[k] for k in range(3)) + t[i] for i in range(3)] for p in m.corners(c)]))
            return out
        for a, ia, b, ib in (("idle", 0, "windup", 0), ("windup", -1, "attack", 0), ("attack", -1, "recovery", 0),
                             ("recovery", -1, "idle", 0), ("hit", -1, "idle", 0), ("death", 0, "idle", 0)):
            va, vb = verts(at(a, ia)), verts(at(b, ib))
            d = max(abs(x - y) for (_, p), (_, q) in zip(va, vb) for u, v in zip(p, q) for x, y in zip(u, v))
            print(f"  fronteira {a}[{ia}] ~ {b}[{ib}]: {d:.2f}")
        for name, (length, tr) in anims.items():
            worst = {}
            for n in range(len(next(iter(tr.values())).get("r", [0] * 9))):
                pass
            times = sorted({t for ch in tr.values() for vals in ch.values() for t, _ in vals})
            for t in times:
                pose = {}
                for bone, ch in tr.items():
                    for c, vals in ch.items():
                        pose.setdefault(bone, {})[c] = min(vals, key=lambda kv: abs(kv[0] - t))[1]
                for cname, pts in verts(pose):
                    low = min(p[1] for p in pts)
                    if low < -.6 and low < worst.get(cname, (0, 0))[0]:
                        worst[cname] = (round(low, 1), t)
            print(f"  {name} {length}s abaixo do chão:", sorted(worst.items(), key=lambda kv: kv[1])[:6] or "nada")


if __name__ == "__main__":
    TMP.mkdir(parents=True, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    ids = sys.argv[2:] or list(IDS)
    if mode in ("renders", "all"):
        sheet_turn(ids)
    if mode in ("poses", "all"):
        sheet_poses(ids)
    if mode == "clips":
        for i in ids:
            sheet_clips(i)
    if mode == "check":
        check(ids)
