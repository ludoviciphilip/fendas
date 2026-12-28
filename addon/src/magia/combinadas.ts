/**
 * Magias combinadas: dois jogadores próximos soltam essências que se completam quase juntos, e nasce uma terceira magia
 * onde o segundo mira. As duas originais saem normalmente. ⚖ JUNTOS, PERTO, DESCANSO e forcaDe são as contas a equilibrar.
 */
import { Dimension, Entity, Player, Vector3, world } from "@minecraft/server";
import { targetPoint } from "../classes/abilities";
import { total } from "../combat/state";
import { getData } from "../core/data";
import { flash } from "../core/light";
import { alive, dist, enemiesNear, fx, living, log, msg, mul, norm, now, sound, sub, up } from "../core/util";
import { ajusteDe, aoSoltar } from "./ajustes";
import { solto } from "./efeitos";
import { congela, forte } from "./estados";
import { Dominio, pulso, toca } from "./formas";
import { sinalDe } from "./sinais";

/** ticks entre uma magia e a outra */
export const JUNTOS = 40;
/** blocos entre os dois magos */
export const PERTO = 12;
export const DESCANSO = 240;
/** até o décimo tick o jogo descarta um golpe igual ao anterior */
const CADA = 12;

interface Combinada {
  nome: string;
  de: [Dominio, Dominio];
  solta: (p: Player, c: Vector3, dir: Vector3, dano: number, par: string) => boolean;
}
const ESSENCIAS = new Set<string>(["fogo", "agua", "gelo", "raio", "luz", "sombra"]);

/** leva o alvo para `c`; chefes e fortes não saem do lugar */
function puxa(e: Entity, c: Vector3, forca: number) {
  if (forte(e)) return;
  const d = norm({ ...sub(c, e.location), y: 0 });
  try {
    e.applyKnockback({ x: d.x * forca, z: d.z * forca }, 0.1);
  } catch {} // há bicho que não aceita empurrão
}
/** quem a combinada alcança: nunca quem lançou, nem o par dela */
const vivosPerto = (p: Player, par: string, dim: Dimension, c: Vector3, r: number) => enemiesNear(dim, c, r, p).filter((e) => e.id !== par && living(e));

export const COMBINADAS: Combinada[] = [
  {
    nome: "Tornado em Chamas",
    de: ["fogo", "raio"],
    solta: (p, c, dir, dano, par) => {
      const dim = p.dimension;
      let q = { ...c };
      return !!pulso(p, 120, 4, (t) => {
        // anda devagar para onde o segundo mago olhava, se houver ar à frente
        const prox = { x: q.x + dir.x * 0.35, y: q.y, z: q.z + dir.z * 0.35 };
        if (dim.getBlock(up(prox, 0.5))?.isAir) q = prox;
        if (t % 16 === 0) {
          solto(dim, "funil", q, 2.6);
          solto(dim, "mg_erupcao", q, 1.6);
          sound(dim, "mob.blaze.breathe", q, 1, 0.5);
        }
        fx(dim, "fendas:embers", up(q, 1.5), { count: 10, radius: 1.6 });
        if (t % 20 === 0) flash(dim, up(q, 1), 14, 6);
        for (const e of vivosPerto(p, par, dim, q, 6)) if (dist(e.location, q) > 1.5) puxa(e, q, 0.5);
        if (t % CADA === 0) for (const e of vivosPerto(p, par, dim, q, 3.2)) toca(p, e, { dominio: "fogo", dano: dano * 0.3, miudo: true }, q);
      });
    },
  },
  {
    nome: "Tempestade Viva",
    de: ["agua", "raio"],
    solta: (p, c, _dir, dano, par) => {
      const dim = p.dimension;
      let n = 0;
      return !!pulso(p, 110, 10, (t) => {
        if (t % 70 === 0) solto(dim, "mg_nuvem_raio", up(c, 12.6), 1.4);
        const alvos = vivosPerto(p, par, dim, c, 7);
        const a = Math.random() * Math.PI * 2, r = Math.sqrt(Math.random()) * 6;
        const at = alvos.length ? { ...alvos[n++ % alvos.length].location } : { x: c.x + Math.cos(a) * r, y: c.y, z: c.z + Math.sin(a) * r };
        solto(dim, "relampago", at, 2.2);
        solto(dim, "mg_jato_bate", at, 1.6);
        sound(dim, "ambient.weather.lightning.impact", at, 0.6, 1);
        flash(dim, up(at, 1), 15, 4);
        for (const e of vivosPerto(p, par, dim, at, 2)) {
          toca(p, e, { dominio: "agua", dano: 0 }, at);
          toca(p, e, { dominio: "raio", dano: dano * 0.55 }, at);
        }
      });
    },
  },
  {
    nome: "Eclipse",
    de: ["luz", "sombra"],
    solta: (p, c, _dir, dano, par) => {
      const dim = p.dimension;
      solto(dim, "mg_poco", c, 1.6);
      sound(dim, "mob.wither.spawn", c, 0.4, 1.6);
      // o sol se apaga e puxa todos; depois a luz volta de uma vez
      return !!pulso(p, 60, 4, (t) => {
        if (t < 48) {
          for (const e of vivosPerto(p, par, dim, c, 9)) puxa(e, c, 0.45);
          fx(dim, "fendas:converge", up(c, 1.5), { color: [0.5, 0.3, 0.75, 1], radius: 5, life: 0.4, count: 16 });
          return;
        }
        solto(dim, "mg_julgamento", c, 2);
        solto(dim, "mg_nova", up(c, 0.5), 2.2);
        flash(dim, up(c, 1), 15, 8);
        sound(dim, "random.explode", c, 1, 0.7);
        for (const e of vivosPerto(p, par, dim, c, 7)) {
          toca(p, e, { dominio: "luz", dano: dano * 1.8, postura: 60 }, c);
          if (alive(e)) e.addEffect("slowness", forte(e) ? 40 : 100, { amplifier: 2, showParticles: false });
        }
        return false;
      });
    },
  },
  {
    nome: "Nevasca",
    de: ["agua", "gelo"],
    solta: (p, c, _dir, dano, par) => {
      const dim = p.dimension;
      return !!pulso(p, 100, 4, (t) => {
        fx(dim, "fendas:mote", up(c, 2.5), { color: [0.85, 0.95, 1, 1], count: 18, speed: 5, size: 0.12 });
        if (t % 16 === 0) solto(dim, "mg_cristais", { x: c.x + Math.random() * 8 - 4, y: c.y, z: c.z + Math.random() * 8 - 4 }, 1.4);
        if (t % 20 === 0) sound(dim, "mob.player.hurt_freeze", c, 0.8, 0.6);
        if (t % CADA) return;
        for (const e of vivosPerto(p, par, dim, c, 6)) {
          toca(p, e, { dominio: "gelo", dano: dano * 0.25, miudo: true }, c);
          if (t === CADA * 3 && alive(e) && living(e)) congela(e, p);
        }
      });
    },
  },
  {
    nome: "Choque Térmico",
    de: ["fogo", "gelo"],
    solta: (p, c, _dir, dano, par) => {
      const dim = p.dimension;
      solto(dim, "mg_cristais", c, 2.2);
      sound(dim, "random.glass", c, 1, 0.5);
      return !!pulso(p, 20, 10, (t) => {
        if (t < 10) return;
        solto(dim, "mg_erupcao", c, 2.2);
        solto(dim, "mg_vapor", up(c, 0.5), 2.4);
        flash(dim, up(c, 1), 15, 7);
        sound(dim, "random.explode", c, 1, 1.1);
        for (const e of vivosPerto(p, par, dim, c, 5)) toca(p, e, { dominio: "fogo", dano: dano * 1.5, postura: 90, semReacao: true }, c);
        return false;
      });
    },
  },
  {
    nome: "Gêiser",
    de: ["agua", "fogo"],
    solta: (p, c, _dir, dano, par) => {
      const dim = p.dimension;
      return !!pulso(p, 48, 16, () => {
        solto(dim, "mg_vapor", c, 2.4);
        solto(dim, "mg_jato_bate", c, 2.4);
        sound(dim, "random.fizz", c, 1, 0.5);
        for (const e of vivosPerto(p, par, dim, c, 4)) {
          toca(p, e, { dominio: "agua", dano: dano * 0.6 }, c);
          if (alive(e) && !forte(e))
            try {
              e.applyKnockback({ x: 0, z: 0 }, 0.9);
            } catch {} // idem
        }
      });
    },
  },
];
/** quem quer saber que este jogador acabou de fazer uma combinação (o Grimório a escreve) */
export const aoCombinar: ((q: Player, nome: string) => void)[] = [];
export const combina = (a: string, b: string) => COMBINADAS.find((x) => (x.de[0] === a && x.de[1] === b) || (x.de[0] === b && x.de[1] === a));

const soltas = new Map<string, { p: Player; id: string; essencia: string; t: number }>();
const descansa = new Map<string, number>();
const mente = (p: Player) => {
  const d = getData(p);
  return Math.max(total(d, "int"), total(d, "fe"));
};
/** média dos dois magos, com a maestria de cada um na magia que trouxe */
const forcaDe = (a: Player, ia: string, b: Player, ib: string) => 14 + (0.35 * (mente(a) + mente(b)) * (ajusteDe(a, ia).poder + ajusteDe(b, ib).poder)) / 2;

aoSoltar.push((p, id) => {
  const essencia = sinalDe(id);
  if (!ESSENCIAS.has(essencia)) return;
  const eu = { p, id, essencia, t: now() };
  soltas.set(p.id, eu);
  if (now() < (descansa.get(p.id) ?? 0)) return;
  for (const [k, o] of soltas) {
    if (k === p.id || !o.p.isValid || now() - o.t > JUNTOS || now() < (descansa.get(k) ?? 0)) continue;
    if (o.p.dimension.id !== p.dimension.id || dist(o.p.location, p.location) > PERTO) continue;
    const c = combina(essencia, o.essencia);
    if (!c) continue;
    const onde = targetPoint(p, 18);
    const v = p.getViewDirection();
    if (!c.solta(p, onde, mul(norm({ x: v.x, y: 0, z: v.z }), 1), forcaDe(p, id, o.p, o.id), k)) return;
    log("magia combinada:", c.nome, p.name, o.p.name);
    for (const q of [p, o.p]) {
      soltas.delete(q.id);
      descansa.set(q.id, now() + DESCANSO);
      flash(q.dimension, up(q.location, 1), 15, 5);
      fx(q.dimension, "fendas:ring", up(q.location, 1), { color: [1, 0.9, 0.6, 1], radius: 1.6, count: 30 });
      msg(q, `§6§l${c.nome}!§r §7Você e ${q === p ? o.p.name : p.name} uniram suas magias.`);
      for (const f of aoCombinar) f(q, c.nome);
    }
    return;
  }
});
world.afterEvents.playerLeave.subscribe((ev) => {
  soltas.delete(ev.playerId);
  descansa.delete(ev.playerId);
});
export const combinadasTeste = { soltas, descansa };
