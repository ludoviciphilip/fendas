// ======================= PARTÍCULAS AMBIENTE DO OVERWORLD (v0.11) =======================
// Clima/atmosfera por bioma, só visível para quem está perto (fxFor = Player.spawnParticle,
// nunca Dimension.spawnParticle) e em densidade baixa: não é efeito de habilidade, é só
// "o mundo respirando" — por isso roda devagar (a cada ~40 ticks) e manda no máximo 1-2
// partículas por jogador por tick de verificação. Liga/desliga por jogador em Opções
// (PlayerData.ambient, ver ui/menu.ts) e por padrão vem ligado.
import { Player, system, world } from "@minecraft/server";
import { getData } from "../core/data";
import { COL, RGBA, fxFor, rand } from "../core/util";

type BiomeCategory = "plains" | "forest" | "desert" | "snow" | "swamp";

/** categoriza o bioma pelo id (dimension.getBiome(loc).id) por substring — mesma técnica
 *  já usada em world/placement.ts e world/enemies.ts para biomePrefer/biomeAvoid. */
function categoryOf(biomeId: string): BiomeCategory | undefined {
  if (/swamp|mangrove|lush/.test(biomeId)) return "swamp";
  if (/desert|badlands|mesa/.test(biomeId)) return "desert";
  if (/snow|ice|frozen|cold/.test(biomeId)) return "snow";
  if (/forest|jungle|taiga|grove/.test(biomeId)) return "forest";
  if (/plains|meadow|savanna|sunflower/.test(biomeId)) return "plains";
  return undefined;
}

function isNight(): boolean {
  try {
    const t = world.getTimeOfDay();
    return t > 13000 && t < 23000;
  } catch {
    return false;
  }
}

const DUST_COLOR: RGBA = [0.85, 0.7, 0.45, 0.8];
const FIREFLY_COLOR: RGBA = [1, 0.92, 0.5, 1];

/** 1 pedido de partícula perto (não EM cima) do jogador, só para ele (client-friendly) */
function near(p: Player, id: string, color: RGBA, opts: { count?: number; speed?: number; life?: number; radius?: number; yOff?: [number, number] } = {}) {
  const r = opts.radius ?? 5;
  const a = rand.next() * Math.PI * 2;
  const rad = rand.next() * r;
  const [yLo, yHi] = opts.yOff ?? [0.5, 2.5];
  const loc = {
    x: p.location.x + Math.cos(a) * rad,
    y: p.location.y + yLo + rand.next() * (yHi - yLo),
    z: p.location.z + Math.sin(a) * rad,
  };
  fxFor([p], id, loc, { color, count: opts.count ?? 1, speed: opts.speed ?? 0.08, life: opts.life ?? 50 });
}

function tickPlayer(p: Player) {
  const d = getData(p);
  if (d.ambient === false) return;
  let biomeId = "";
  try {
    biomeId = p.dimension.getBiome(p.location).id;
  } catch {
    return;
  }
  const cat = categoryOf(biomeId);
  if (!cat) return;
  const night = isNight();
  switch (cat) {
    case "plains":
      // vagalumes à noite em campos/pradarias/savanas
      if (night && rand.chance(0.5)) near(p, "fendas:mote", FIREFLY_COLOR, { count: 1, speed: 0.04, life: 60, radius: 6 });
      break;
    case "forest":
      // folhas caindo sempre + vagalumes à noite (floresta também conta pro gancho de fireflies)
      if (rand.chance(0.6)) near(p, "fendas:leaves", COL.natureza, { count: 1, speed: 0.15, life: 55, radius: 5, yOff: [2, 4] });
      if (night && rand.chance(0.35)) near(p, "fendas:mote", FIREFLY_COLOR, { count: 1, speed: 0.04, life: 60, radius: 6 });
      break;
    case "desert":
      // poeira fina sempre (deserto/badlands)
      if (rand.chance(0.6)) near(p, "fendas:drift", DUST_COLOR, { count: 1, speed: 0.05, life: 45, radius: 4, yOff: [0.2, 1.2] });
      break;
    case "snow":
      // neve fina sempre (biomas nevados)
      if (rand.chance(0.6)) near(p, "fendas:flakes", COL.gelo, { count: 1, speed: 0.06, life: 60, radius: 5, yOff: [2, 4] });
      break;
    case "swamp":
      // esporos sempre (pântano/mangue/lush)
      if (rand.chance(0.5)) near(p, "fendas:mist", COL.natureza, { count: 1, speed: 0.03, life: 70, radius: 4, yOff: [0.5, 2] });
      break;
  }
}

export function startAmbient() {
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) {
      try {
        tickPlayer(p);
      } catch {
        /* bioma indisponível (chunk descarregando) — ignora este tick */
      }
    }
  }, 40);
}
