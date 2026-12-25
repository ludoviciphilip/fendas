/** Habilidades das armaduras de magos, feiticeiros, bruxas e druidas (0.15). Só com as quatro peças vestidas. */
import { Entity, Player, system, world } from "@minecraft/server";
import { getRT, maxMp, total } from "../combat/state";
import { cura } from "../core/cura";
import { getData } from "../core/data";
import { RGBA, alive, dealDamage, enemiesNear, fx, health, living, now, sound, up } from "../core/util";
import { ajustes, aoSoltar, seguraMagia } from "../magia/ajustes";
import { aoQuebrar } from "../magia/barreiras";
import { herdeiro } from "../magia/herdeiro";
import { Sinal, sinalDe } from "../magia/sinais";
import { solto } from "../magia/efeitos";
import { conjuntoDe } from "./armaduras";

const LATAO: RGBA = [0.95, 0.78, 0.4, 1];
const LUAR: RGBA = [0.75, 0.87, 1, 1];
const AMBAR: RGBA = [1, 0.7, 0.25, 1];

/** Astrônomo: magias soltas desde a última conjunção */
const contadas = new Map<string, number>();
export const CONJUNCAO = 3;
/** Pele das Estações: último domínio e quantos diferentes seguidos */
const ciclo = new Map<string, { ultimo: Sinal; n: number; ate: number }>();
export const CICLO_MAX = 4;
/** Coração do Bosque: onde e desde quando está parado; quando o próximo golpe pode ser segurado */
const raiz = new Map<string, { x: number; z: number; desde: number }>();
const segurou = new Map<string, number>();
export const RAIZ_TEMPO = 40;
export const RAIZ_DESCANSO = 400;

const noite = () => {
  const h = world.getTimeOfDay();
  return h >= 13000 && h < 23000;
};
export const cheia = (p: Player) => getRT(p).mp >= maxMp(getData(p)) * (noite() ? 0.5 : 0.7);
const enraizado = (p: Player) => now() - (raiz.get(p.id)?.desde ?? now()) >= RAIZ_TEMPO;

ajustes.push((p, id, a) => {
  switch (conjuntoDe(p)) {
    case "viuva_lua": {
      const h = health(p);
      if (h && h.currentValue <= h.effectiveMax * 0.35) a.mana *= 0.5;
      break;
    }
    case "rainha_lua":
      if (cheia(p)) a.poder *= 1.2;
      break;
    case "astronomo":
      if ((contadas.get(p.id) ?? 0) >= CONJUNCAO) a.tempo *= 0.15;
      break;
    case "pele_estacoes": {
      const c = ciclo.get(p.id);
      if (c && now() < c.ate && c.ultimo !== sinalDe(id)) a.poder *= 1 + 0.06 * c.n;
    }
  }
});

aoSoltar.push((p, id) => {
  const c = conjuntoDe(p);
  if (c === "astronomo") {
    const n = (contadas.get(p.id) ?? 0) + 1;
    contadas.set(p.id, n > CONJUNCAO ? 0 : n);
    if (n !== CONJUNCAO) return;
    fx(p.dimension, "fendas:ring", up(p.location, 2), { color: LATAO, radius: 0.9, count: 24 });
    sound(p.dimension, "block.bell.hit", p.location, 0.4, 1.8);
  } else if (c === "pele_estacoes") {
    const s = sinalDe(id), antes = ciclo.get(p.id);
    const seguiu = !!antes && now() < antes.ate && antes.ultimo !== s;
    ciclo.set(p.id, { ultimo: s, n: seguiu ? Math.min(CICLO_MAX, antes!.n + 1) : 1, ate: now() + 200 });
  }
});

seguraMagia.push((p) => {
  if (conjuntoDe(p) !== "coracao_bosque" || !enraizado(p) || now() < (segurou.get(p.id) ?? 0)) return false;
  segurou.set(p.id, now() + RAIZ_DESCANSO);
  fx(p.dimension, "fendas:burst", up(p.location, 1), { color: AMBAR, count: 16, speed: 3, size: 0.1 });
  sound(p.dimension, "dig.wood", p.location, 0.9, 0.6);
  return true;
});

aoQuebrar.push((p) => {
  if (conjuntoDe(p) !== "vidraca" || !alive(p)) return;
  const d = getData(p);
  const dano = 8 + 0.4 * Math.max(total(d, "int"), total(d, "fe"));
  solto(p.dimension, "mg_vidro", p.location, 1.8);
  sound(p.dimension, "random.glass", p.location, 1, 0.8);
  for (const e of enemiesNear(p.dimension, p.location, 4.5, p)) if (living(e)) dealDamage(e, dano, p, "magic", "arcano");
});

// a maldição de quem morreu procura outro inimigo perto
herdeiro.f = (dono, morto, onde) => {
  if (conjuntoDe(dono) !== "bruxa_pantano") return undefined;
  const o = (enemiesNear(dono.dimension, onde, 8, dono) as Entity[])
    .filter((e) => e.id !== morto && living(e))
    .sort((a, b) => Math.hypot(a.location.x - onde.x, a.location.z - onde.z) - Math.hypot(b.location.x - onde.x, b.location.z - onde.z))[0];
  if (o) fx(o.dimension, "fendas:converge", up(o.location, 1), { color: [0.5, 0.75, 0.3, 1], radius: 1.2, life: 0.4, count: 16 });
  return o;
};

function passo() {
  for (const p of world.getAllPlayers()) {
    const c = conjuntoDe(p);
    if (c === "rainha_lua" && now() % 40 < 10 && cheia(p)) fx(p.dimension, "fendas:mote", up(p.location, 2.2), { color: LUAR, count: 3, speed: 0.3, size: 0.07 });
    if (c !== "coracao_bosque") {
      raiz.delete(p.id);
      continue;
    }
    const l = p.location, r = raiz.get(p.id);
    if (!r || Math.hypot(l.x - r.x, l.z - r.z) > 0.15) raiz.set(p.id, { x: l.x, z: l.z, desde: now() });
    else if (living(p) && enraizado(p) && now() % 20 < 10) {
      const h = health(p);
      if (h && h.currentValue < h.effectiveMax) {
        cura(p, h.effectiveMax * 0.015);
        fx(p.dimension, "fendas:mote", up(l, 0.4), { color: AMBAR, count: 4, speed: 0.5, size: 0.08 });
      }
    }
  }
}
world.afterEvents.worldLoad.subscribe(() => void system.runInterval(passo, 10));
world.afterEvents.playerLeave.subscribe((ev) => {
  for (const m of [contadas, ciclo, raiz, segurou]) m.delete(ev.playerId);
});
export const armMagiaTeste = { contadas, ciclo, raiz, segurou, noite };
