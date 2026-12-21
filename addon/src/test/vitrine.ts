import { Player, system, world } from "@minecraft/server";
import { COL, FxOpts, anim, fx, up } from "../core/util";

/** Vitrine de efeitos: `/scriptevent fendas:vitrine [nome]` — mostra cada efeito próprio na frente do jogador. */
const SHOW: [string, string, FxOpts, string?][] = [
  ["Círculo mágico", "fendas:circle", { color: COL.arcano, radius: 4, life: 1.5 }, "cast_raise"],
  ["Runas", "fendas:runes", { color: COL.arcano, radius: 1.5, count: 12 }],
  ["Explosão arcana", "fendas:burst", { color: COL.arcano, count: 50, speed: 6 }, "cast_forward"],
  ["Onda de choque", "fendas:ring", { color: COL.sangue, radius: 6, count: 60, size: 0.3 }, "roar"],
  ["Coluna de luz", "fendas:column", { color: COL.sagrado, radius: 1, count: 50, speed: 4 }],
  ["Espiral de vento", "fendas:spiral", { color: COL.vento, radius: 1.5, count: 60, speed: 4 }],
  ["Fumaça sombria", "fendas:smoke", { count: 20, radius: 0.8, size: 0.6 }],
  ["Brasas", "fendas:embers", { count: 40, radius: 0.8 }],
  ["Penas", "fendas:feathers", { color: COL.branco, count: 20, speed: 2.5 }],
  ["Folhas", "fendas:leaves", { color: COL.natureza, count: 25, speed: 2 }],
  ["Pétalas feéricas", "fendas:petals", { color: COL.feerico, count: 30, speed: 2 }],
  ["Cristais", "fendas:shards", { color: COL.cobre, count: 30, speed: 6 }, "slam"],
  ["Flocos", "fendas:flakes", { color: COL.gelo, count: 25, speed: 1.5 }],
  ["Raios", "fendas:bolt", { color: COL.raio, count: 8, size: 0.5 }, "palm"],
  ["Almas", "fendas:wisp", { color: COL.maldicao, count: 8, radius: 0.8 }],
  ["Orbe", "fendas:orb", { color: COL.arcano, size: 1.5, life: 0.8 }],
  ["Alerta de ataque", "fendas:alert", { radius: 5, life: 1.2 }],
];

function show(p: Player, i: number) {
  const [name, id, o, a] = SHOW[i];
  const v = p.getViewDirection();
  const at = { x: p.location.x + v.x * 4, y: p.location.y, z: p.location.z + v.z * 4 };
  const grounded = id === "fendas:circle" || id === "fendas:alert" || id === "fendas:ring" || id === "fendas:column" || id === "fendas:spiral";
  fx(p.dimension, id, grounded ? up(at, 0.1) : up(at, 1.2), o);
  if (a) anim(p, a);
  try {
    p.onScreenDisplay.setActionBar(`§b${name} §7(${id})`);
  } catch {}
}

export function runVitrine(p: Player, want: string) {
  want = want.trim().toLowerCase();
  if (want) {
    const i = SHOW.findIndex(([n, id]) => id.endsWith(want) || n.toLowerCase().includes(want));
    if (i >= 0) show(p, i);
    else p.sendMessage("§7Efeitos: " + SHOW.map(([, id]) => id.replace("fendas:", "")).join(", "));
    return;
  }
  SHOW.forEach((_, i) => system.runTimeout(() => show(p, i), i * 40));
}

export function startVitrine() {
  system.afterEvents.scriptEventReceive.subscribe((ev) => {
    if (ev.id !== "fendas:vitrine") return;
    const ps = ev.sourceEntity instanceof Player ? [ev.sourceEntity] : world.getAllPlayers();
    const want = ev.message.trim().toLowerCase();
    for (const p of ps) {
      if (want) {
        const i = SHOW.findIndex(([n, id]) => id.endsWith(want) || n.toLowerCase().includes(want));
        if (i >= 0) show(p, i);
        continue;
      }
      SHOW.forEach((_, i) => system.runTimeout(() => show(p, i), i * 40));
    }
  });
}
