/**
 * Canções do Bardo (escola "cancao": só com instrumento). Passam pela conjuração comum (magia/conjuracao.ts).
 * As sustentadas são uma por vez, gastam mana por segundo e param com golpe forte, morte, saída ou troca de item.
 * ⚖ os números estão em CANCOES; o dano é SKILLS[id].base vezes o instrumento.
 */
import { Entity, Player, system, world } from "@minecraft/server";
import { ABILITIES, Ability, afterSpell, potencia } from "../classes/abilities";
import { SKILLS } from "../build/memory";
import { hurtHooks } from "../combat/combat";
import { CONJ } from "../core/camadas";
import { COL, add, fx, health, living, mul, norm, now, playersNear, sound, sub, up } from "../core/util";
import { getRT, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { adormece, alvos, atordoa, atrai, fereSom } from "./bardo_controle";
import { tocaEfeito } from "./bardo_efeitos";
import { brilha } from "./brilho";
import { aura, defineConjuracao, encerraSustentada, estaConjurando, semAura, sustenta, sustentando } from "./conjuracao";
import { dura, larga } from "./favores";
import { coroDe } from "./passivas";

export const CANCOES = {
  alcance: 12,
  /** fôlego por segundo que a Marcha devolve a cada um */
  folego: 7,
  /** parte do dano que o Canto do Abrigo tira */
  abrigo: 0.15,
  /** golpe que tira esta parte da vida máxima cala a canção */
  golpeForte: 0.15,
  mana: { marcha_trovao: 4, canto_abrigo: 5 } as Record<string, number>,
};
/** bônus de conjunto (magia/bardo.ts preenche: este módulo não importa realm/armaduras) */
export const bardoGanchos: { conjunto: (p: Player) => string } = { conjunto: () => "" };
export const danoDoSom = (p: Player) => (bardoGanchos.conjunto(p) === "opera_tempestade" ? 1.15 : 1);
export const posturaDoSom = (p: Player) => (bardoGanchos.conjunto(p) === "carrilhao" ? 1.35 : 1);
export const controleDoSom = (p: Player) => (bardoGanchos.conjunto(p) === "fiandeira" ? 1.3 : 1) * coroDe(p);
const manaDaCancao = (p: Player) => (bardoGanchos.conjunto(p) === "fiandeira" ? 0.75 : 1) * (2 - coroDe(p));

const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (p: Player, id: string) => SKILLS[id].base * potencia() * danoDoSom(p);
const frente = (p: Player) => {
  const v = p.getViewDirection();
  return norm({ x: v.x, y: 0, z: v.z });
};

// ======================= sustentadas =======================
/** quem está sob o Abrigo, e até quando; um mapa só, então duas canções iguais não somam */
const abrigados = new Map<string, number>();
/** quando cada um volta a receber o fôlego da Marcha */
const marchou = new Map<string, number>();
export const abrigado = (p: Player) => (abrigados.get(p.id) ?? 0) > now();

function canta(p: Player, id: string, nome: string, ouve: (aliado: Player) => void): boolean {
  let t0 = 0;
  const ok = sustenta(p, id, {
    nome,
    mana: (q) => CANCOES.mana[id] * manaDaCancao(q),
    cada: 2,
    golpeEncerra: false,
    passo: (q) => {
      // a conjuração de outra magia apaga a aura: ela volta enquanto a canção durar
      if (!estaConjurando(q) && q.getProperty(CONJ) === 0) {
        aura(q, id, "media");
        brilha(q, Infinity);
      }
      if (now() < t0) return;
      t0 = now() + 20;
      for (const a of playersNear(q.dimension, q.location, larga(q, id, CANCOES.alcance))) if (living(a)) ouve(a);
      tocaEfeito(q.dimension, "mg_pauta", q.location, frente(q));
      sound(q.dimension, "note.harp", q.location, 0.5, id === "marcha_trovao" ? 1.2 : 0.8);
    },
    aoTerminar: (q, motivo) => {
      if (motivo !== "saida" && q.isValid) semAura(q);
    },
  });
  if (ok) aura(p, id, "media");
  return ok;
}

defineConjuracao("marcha_trovao", { cor: COL.raio, som: "note.pling", tom: 1.2 });
def({
  id: "marcha_trovao",
  name: "Marcha do Trovão",
  desc: "Boa para correr e para lutas longas. Enquanto toca, você e os amigos por perto recuperam stamina sem parar e andam mais depressa. Gasta mana aos poucos. Use de novo para parar; um golpe forte cala a canção.",
  mp: 8,
  cd: 60,
  cast: (p) => {
    const ok = canta(p, "marcha_trovao", "Marcha do Trovão", (a) => {
      if (now() < (marchou.get(a.id) ?? 0)) return;
      marchou.set(a.id, now() + 19);
      const r = getRT(a);
      r.st = Math.min(maxSt(getData(a)), r.st + CANCOES.folego);
      a.addEffect("speed", 30, { amplifier: 0, showParticles: false });
      fx(a.dimension, "fendas:mote", up(a.location, 2), { color: COL.raio, count: 3, speed: 0.4, size: 0.1 });
    });
    if (ok) afterSpell(p);
    return ok;
  },
});

defineConjuracao("canto_abrigo", { cor: COL.sagrado, som: "note.bell", tom: 0.9 });
def({
  id: "canto_abrigo",
  name: "Canto do Abrigo",
  desc: "Boa para aguentar um chefe. Enquanto toca, você e os amigos por perto sofrem menos dano. Gasta mana aos poucos e não soma com outro igual. Use de novo para parar; um golpe forte cala a canção.",
  mp: 12,
  cd: 100,
  cast: (p) => {
    const ok = canta(p, "canto_abrigo", "Canto do Abrigo", (a) => {
      abrigados.set(a.id, now() + 30);
      fx(a.dimension, "fendas:mote", up(a.location, 1.2), { color: COL.sagrado, count: 3, speed: 0.3, size: 0.1 });
    });
    if (ok) afterSpell(p);
    return ok;
  },
});

// ======================= de uma vez =======================
defineConjuracao("estrondo", { cor: COL.raio, som: "note.bass", tom: 0.8 });
def({
  id: "estrondo",
  name: "Estrondo",
  desc: "Um acorde que estoura à frente: dano de Tempestade em área, abala a postura e empurra os comuns.",
  mp: 15,
  cd: 160,
  cast: (p) => {
    const d = frente(p);
    const centro = add(p.location, mul(d, 3));
    tocaEfeito(p.dimension, "mg_onda_tambor", centro, d);
    sound(p.dimension, "random.explode", centro, 0.5, 1.5);
    for (const e of alvos(p, centro, larga(p, "estrondo", 3.2))) {
      if (!fereSom(p, e, dano(p, "estrondo"), 25 * posturaDoSom(p))) continue;
      empurra(e, p, 0.9);
    }
    afterSpell(p);
    return true;
  },
});

function empurra(e: Entity, p: Player, forca: number) {
  if (e.typeId === "minecraft:player") return;
  const q = sub(e.location, p.location);
  const d = norm({ x: q.x, y: 0, z: q.z });
  try {
    e.applyKnockback({ x: d.x * forca, z: d.z * forca }, 0.25);
  } catch {} // chefes e alguns bichos não aceitam empurrão
}

defineConjuracao("coro_hipnotico", { cor: COL.arcano, som: "note.flute", tom: 1.4 });
def({
  id: "coro_hipnotico",
  name: "Coro Hipnótico",
  desc: "Uma voz chama de um ponto à sua frente: os inimigos comuns por perto largam a luta e andam até ela, sem atacar, por alguns segundos. Chefes só perdem postura.",
  mp: 25,
  cd: 400,
  cast: (p) => {
    const d = frente(p);
    const centro = add(p.location, mul(d, 7));
    tocaEfeito(p.dimension, "mg_pauta", centro, d);
    sound(p.dimension, "note.flute", centro, 1, 1.4);
    for (const e of alvos(p, centro, larga(p, "coro_hipnotico", 8))) atrai(p, e, centro, Math.round(100 * controleDoSom(p)), 25 * posturaDoSom(p));
    afterSpell(p);
    return true;
  },
});

defineConjuracao("acalanto", { cor: [0.6, 0.7, 1, 1], som: "note.harp", tom: 0.6 });
def({
  id: "acalanto",
  name: "Acalanto",
  desc: "Uma cantiga que adormece os inimigos comuns em volta. Quem leva dano acorda. Chefes só perdem postura.",
  mp: 30,
  cd: 500,
  cast: (p) => {
    tocaEfeito(p.dimension, "mg_pauta", p.location, frente(p));
    sound(p.dimension, "note.chime", p.location, 1, 0.6);
    for (const e of alvos(p, p.location, 7)) adormece(p, e, dura(p, "acalanto", Math.round(120 * controleDoSom(p))), 30 * posturaDoSom(p));
    afterSpell(p);
    return true;
  },
});

export const FINAL = { ondas: 3, entre: 12, raio: 7 };
defineConjuracao("grande_final", { cor: COL.raio, som: "ambient.weather.thunder", tom: 1.2 });
def({
  id: "grande_final",
  name: "Grande Final",
  desc: "Três trovões em volta de você, cada um mais longe. Abalam a postura, e o último derruba os comuns e os joga para trás.",
  mp: 50,
  cd: 600,
  cast: (p) => {
    const forca = dano(p, "grande_final");
    const fim = larga(p, "grande_final", FINAL.raio);
    const dim = p.dimension.id;
    for (let i = 0; i < FINAL.ondas; i++)
      system.runTimeout(() => {
        if (!p.isValid || !living(p) || p.dimension.id !== dim) return;
        const raio = (fim * (i + 2)) / (FINAL.ondas + 1);
        const ultima = i === FINAL.ondas - 1;
        tocaEfeito(p.dimension, "mg_onda_tambor", p.location, frente(p), 1 + i * 0.6);
        sound(p.dimension, "random.explode", p.location, 0.7, 1.3 - i * 0.2);
        for (const e of alvos(p, p.location, raio)) {
          if (!fereSom(p, e, forca, 20 * posturaDoSom(p)) || !ultima) continue;
          atordoa(p, e, Math.round(30 * controleDoSom(p)));
          empurra(e, p, 1.2);
        }
      }, 1 + i * FINAL.entre);
    afterSpell(p);
    return true;
  },
});

/** um golpe contra quem está sob o Abrigo */
world.afterEvents.worldLoad.subscribe(() => {
  hurtHooks.push((ev) => {
    const e = ev.hurtEntity;
    if (e.typeId !== "minecraft:player" || !abrigado(e as Player)) return;
    const causa = ev.damageSource.cause as string;
    if (causa !== "selfDestruct" && causa !== "void" && causa !== "override") ev.damage *= 1 - CANCOES.abrigo;
  });
  world.afterEvents.entityHurt.subscribe((ev) => {
    const e = ev.hurtEntity;
    if (e.typeId !== "minecraft:player" || !CANCOES.mana[sustentando(e as Player) ?? ""]) return;
    const max = health(e)?.effectiveMax ?? 20;
    if (ev.damage >= max * CANCOES.golpeForte) encerraSustentada(e as Player, "golpe");
  });
  world.afterEvents.playerLeave.subscribe((ev) => {
    abrigados.delete(ev.playerId);
    marchou.delete(ev.playerId);
  });
});

export const cancoesTeste = { abrigados, marchou };
