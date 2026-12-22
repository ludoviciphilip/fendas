#!/usr/bin/env python3
"""Medidas dos clipes das bestas: maior giro por quadro, costura dos loops, chao e patas."""
import json, sys
import build_bestas as B
from build_dis_semvolta import corners, posed_bounds, world
got = {}
B.save = lambda m, clips, vbox: got.update(m=m, clips=clips)
for name in sys.argv[1:]:
    B.BUILD[name]()
    m, clips = got["m"], got["clips"]
    print("==", name, len(m.cubes), "cubos; base repouso %.3f" % posed_bounds(m, {})[0][1])
    paws = sorted(b for b in m.bones if b.startswith("paw"))
    for cn, c in clips.items():
        fr = c["frames"]
        worst = (0, "", 0)
        for (t0, a), (t1, b) in zip(fr, fr[1:]):
            for bone in set(a) | set(b):
                x, y = a.get(bone, {}).get("r", (0, 0, 0)), b.get(bone, {}).get("r", (0, 0, 0))
                d = max(abs(y[i] - x[i]) for i in range(3))
                if d > worst[0]:
                    worst = (d, bone, t1)
        low = min(posed_bounds(m, p)[0][1] for _, p in fr)
        seam = ""
        if c["loop"] == "loop":
            a, b = fr[0][1], fr[-1][1]
            seam = " costura %.4f" % max([abs(a[k][ch][i] - b[k][ch][i]) for k in a for ch in a[k] for i in range(3)] or [0])
        line = "%-9s L=%.4f quadros=%d giro_max=%.1f (%s t=%.3f) y_min=%.2f%s" % (cn, c["length"], len(fr), worst[0], worst[1], worst[2], low, seam)
        if cn == "move" and paws:
            stats = []
            for paw in paws:
                cubes = [q for q in m.cubes if q["bone"] == paw]
                ank = m.bones[paw][1]
                seq = []
                for t, p in fr:
                    lo = min(world(m, p, paw, v)[1] for q in cubes for v in corners(q))
                    seq.append((t, lo, world(m, p, paw, ank)[2]))
                vel = [(z1 - z0) / (t1 - t0) for (t0, l0, z0), (t1, l1, z1) in zip(seq, seq[1:]) if abs(l0) < .1 and abs(l1) < .1]
                stats.append("%s apoio %d/%d v=%.1f..%.1f px/s y=%.2f..%.2f" % (paw, len(vel), len(seq) - 1, min(vel), max(vel),
                             min(l for _, l, _ in seq if abs(l) < .1), max(l for _, l, _ in seq if abs(l) < .1)))
            line += "\n          " + "\n          ".join(stats)
        elif paws:
            drift = []
            for paw in paws:
                if paw[3] == "B" and cn != "death":
                    ank = m.bones[paw][1]
                    zs = [world(m, p, paw, ank)[2] for _, p in fr]
                    ys = [min(world(m, p, paw, v)[1] for q in m.cubes if q["bone"] == paw for v in corners(q)) for _, p in fr]
                    drift.append("%s dz=%.1f y=%.2f..%.2f" % (paw, max(zs) - min(zs), min(ys), max(ys)))
            line += "  " + "; ".join(drift)
        print(line)
    if name == "verme_dunas":
        p = dict(clips["attack"]["frames"])
        for t in sorted(p)[2:4]:
            q = world(m, p[t], "head", m.bones["head"][1])
            front = posed_bounds(m, p[t])[0][2]
            print("impacto t=%.3f: centro da cabeca z=%.1f, ponta z=%.1f (%.2f blocos)" % (t, q[2], front, -front / 16))
