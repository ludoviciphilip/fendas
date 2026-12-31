/**
 * Instrumentos do Bardo, na mão principal: o clique toca um acorde e Agachar + clique prepara o golpe forte.
 * Ritmo: logo depois de cada acorde abre uma janela (aviso com som e uma nota na tela). Tocar nela fortalece
 * o acorde; fora dela não há punição. ⚖ os números estão no topo.
 */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { CATALYSTS, mainhand, potenciaDe } from "../build/scaling";
import { COST, cliqueHooks } from "../combat/combat";
import { type ActName, actNow, playAct, sinalDoGesto } from "../combat/anim";
import { viraParaAlvo } from "../combat/camera_acao";
import { aimDir, lockTarget } from "../combat/lockon";
import { exhausted, getRT, semFolego, spendSt } from "../combat/state";
import { COL, add, alive, fx, isEnemy, living, log, mul, norm, now, sound, sub, up } from "../core/util";
import { conjuntoDe } from "../realm/armaduras";
import { adormece, alvos, atordoa, dormindo, fereSom, liga } from "./bardo_controle";
import { corda, tocaEfeito } from "./bardo_efeitos";
import { bardoGanchos, controleDoSom, danoDoSom, posturaDoSom } from "./bardo_cancoes";
import { estaConjurando } from "./conjuracao";
import { raioBloco } from "../core/raio";

bardoGanchos.conjunto = conjuntoDe;

export type Instrumento = "violino" | "tambores" | "sinos" | "harpa";
export const ITEM_DO_INSTRUMENTO: Record<Instrumento, string> = {
  violino: "fendas:violino_tempestade",
  tambores: "fendas:tambores_tempestade",
  sinos: "fendas:sinos_carrilhao",
  harpa: "fendas:harpa_fiandeira",
};
const DE_ITEM = new Map(Object.entries(ITEM_DO_INSTRUMENTO).map(([k, v]) => [v, k as Instrumento]));
export const instrumentoDe = (p: Player) => DE_ITEM.get(mainhand(p)?.typeId ?? "");

/** `ciclo` = ticks até a janela do ritmo abrir; `dano` antes do instrumento */
export const ACORDE: Record<Instrumento, { ciclo: number; dano: number; postura: number; mana: number; alcance: number }> = {
  violino: { ciclo: 15, dano: 4.2, postura: 7, mana: 2, alcance: 7 },
  tambores: { ciclo: 26, dano: 6, postura: 14, mana: 5, alcance: 4 },
  sinos: { ciclo: 30, dano: 7.5, postura: 30, mana: 5, alcance: 5 },
  harpa: { ciclo: 22, dano: 4, postura: 6, mana: 4, alcance: 10 },
};
/** janela larga, por causa do atraso de rede: um pouco antes do aviso e bastante depois */
export const RITMO = { antes: 3, depois: 14, bonus: 1.2, semMana: 0.5 };
/** o dano sai no toque do gesto */
export const TOQUE = 3;
export const FORTE_SOM = { mana: 18, preparo: 18, descanso: 100, dano: { violino: 11, tambores: 10, sinos: 12, harpa: 8 } as Record<Instrumento, number> };

/** último acorde de cada um: instrumento, instante e quantos seguidos no ritmo */
const compasso = new Map<string, { i: Instrumento; t: number; seq: number }>();
const descanso = new Map<string, number>();
const preparando = new Set<string>();

function aviso(p: Player, texto: string) {
  try {
    p.onScreenDisplay.setActionBar(texto);
  } catch {}
}
function impedido(p: Player): boolean {
  const r = getRT(p);
  return !living(p) || exhausted(p) || semFolego(p) || estaConjurando(p) || preparando.has(p.id) || now() < r.dodgeUntil || now() < r.livreEm || (p.getEffect("slowness")?.amplifier ?? 0) >= 3;
}
const plano = (v: Vector3) => norm({ x: v.x, y: 0, z: v.z });
/** para onde o acorde vai: o alvo travado ou o olhar */
const rumo = (p: Player) => {
  const t = lockTarget(p);
  return plano(t && alive(t) && t.dimension.id === p.dimension.id ? sub(t.location, p.location) : aimDir(p));
};
const poder = (p: Player, i: Instrumento) => potenciaDe(p, CATALYSTS[ITEM_DO_INSTRUMENTO[i]]) * danoDoSom(p);

/** o gesto recomeça a cada clique, mesmo com o anterior ainda no ar */
function gesto(p: Player, nome: ActName) {
  sinalDoGesto(p, nome);
  const a = actNow.get(p.id);
  if (a?.name !== nome || a.until <= now()) return playAct(p, nome);
  try {
    p.runCommand(`playanimation @s animation.fendas.clear none 0.05 "query.any_animation_finished" fendas_act`);
  } catch {}
  system.run(() => p.isValid && playAct(p, nome));
}

/** quem está à frente, dentro de `graus` para cada lado; o colado vale sempre */
function naFrente(p: Player, dir: Vector3, alcance: number, graus: number): Entity[] {
  const min = Math.cos((graus * Math.PI) / 180);
  return alvos(p, p.location, alcance)
    .filter((e) => {
      const q = sub(e.location, p.location);
      const l = Math.hypot(q.x, q.z);
      return Math.abs(q.y) <= 3 && (l < 1.3 || (q.x * dir.x + q.z * dir.z) / l >= min);
    })
    .sort((a, b) => dist(p, a) - dist(p, b));
}
const dist = (p: Player, e: Entity) => Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z);

function empurra(p: Player, e: Entity, forca: number) {
  if (e.typeId === "minecraft:player" || !alive(e)) return;
  const d = plano(sub(e.location, p.location));
  try {
    e.applyKnockback({ x: d.x * forca, z: d.z * forca }, 0.25);
  } catch {}
}

/** o que cada instrumento faz quando o gesto toca; `k` multiplica o dano */
function soa(p: Player, i: Instrumento, dir: Vector3, dano: number, o: { ritmo: boolean; terceiro: boolean; forte: boolean; cheio: boolean }) {
  const dim = p.dimension;
  const A = ACORDE[i];
  const post = (o.forte ? A.postura * 2 : A.postura) * posturaDoSom(p);
  const ctl = controleDoSom(p);
  const boca = up(p.location, 1.2);
  if (i === "violino") {
    tocaEfeito(dim, "mg_acorde", add(p.location, mul(dir, 1.2)), dir, o.forte ? 1.6 : 1);
    sound(dim, "note.harp", boca, 0.7, o.ritmo ? 1.6 : 1.3);
    const pegos = naFrente(p, dir, A.alcance + (o.forte ? 2 : 0), o.forte ? 50 : 32);
    for (const e of pegos) fereSom(p, e, dano, post);
    if (!o.terceiro || !pegos.length) return;
    // o terceiro no ritmo salta para quem está perto do primeiro
    const de = up(pegos[0].location, 1);
    for (const e of alvos(p, pegos[0].location, 5).filter((e) => !pegos.some((x) => x.id === e.id)).slice(0, 3)) {
      corda(dim, de, up(e.location, 1));
      fereSom(p, e, dano * 0.7, post);
    }
  } else if (i === "tambores") {
    tocaEfeito(dim, "mg_onda_tambor", p.location, dir, o.forte ? 1.7 : 1);
    sound(dim, "note.bd", boca, 1, o.ritmo ? 0.9 : 0.7);
    for (const e of alvos(p, p.location, A.alcance + (o.forte ? 2 : 0))) {
      if (!fereSom(p, e, dano, post)) continue;
      empurra(p, e, o.forte ? 1.2 : 0.7);
      if ((o.ritmo || o.forte) && o.cheio) atordoa(p, e, Math.round(20 * ctl));
    }
  } else if (i === "sinos") {
    tocaEfeito(dim, "mg_sino", add(p.location, mul(dir, 2.5)), dir, o.forte ? 1.6 : 1);
    sound(dim, "note.bell", boca, 1, o.ritmo ? 1 : 0.8);
    for (const e of naFrente(p, dir, A.alcance + (o.forte ? 1.5 : 0), 55)) {
      if (fereSom(p, e, dano, post) && o.cheio) atordoa(p, e, Math.round((o.forte ? 40 : o.ritmo ? 24 : 14) * ctl));
    }
  } else {
    sound(dim, "note.harp", boca, 0.8, o.ritmo ? 2 : 1.7);
    // os fios não acordam quem já dorme
    const pegos = naFrente(p, dir, A.alcance, o.forte ? 60 : 30).filter((e) => !dormindo(e)).slice(0, o.forte ? 6 : 4);
    let de = boca;
    for (const e of pegos) {
      corda(dim, de, up(e.location, 1));
      de = up(e.location, 1);
      if (fereSom(p, e, dano, post) && o.cheio) e.addEffect("slowness", Math.round(40 * ctl), { amplifier: 1, showParticles: false });
    }
    if (!o.cheio || !pegos.length) return;
    if (pegos.length > 1) liga(p, pegos);
    // o sono vem depois do dano do próprio acorde, senão ele mesmo acordaria
    let dorme = o.forte ? 2 : o.ritmo ? 1 : 0;
    system.runTimeout(() => {
      // de trás para a frente: o mais perto continua de pé para ser o alvo
      for (let k = pegos.length - 1; k >= 0 && dorme > 0 && p.isValid; k--) if (isEnemy(pegos[k]) && adormece(p, pegos[k], Math.round(80 * ctl))) dorme--;
    }, 4);
  }
}

/** sem ninguém à vista e olhando um bloco perto: está quebrando, não tocando */
function quebrando(p: Player, dir: Vector3, alcance: number) {
  return !naFrente(p, dir, alcance, 75).length && !!raioBloco(p.dimension, p.getHeadLocation(), p.getViewDirection(), 5);
}

function acorde(p: Player, i: Instrumento) {
  const A = ACORDE[i];
  const t = now();
  const ultimo = compasso.get(p.id);
  const dt = ultimo?.i === i ? t - ultimo.t : Infinity;
  // cedo demais: o acorde anterior ainda soa
  if (dt < A.ciclo - RITMO.antes) return;
  const dir = rumo(p);
  if (quebrando(p, dir, A.alcance)) return;
  const ritmo = dt <= A.ciclo + RITMO.depois;
  const seq = ritmo ? ultimo!.seq + 1 : 1;
  const c = { i, t, seq };
  compasso.set(p.id, c);
  const r = getRT(p);
  const cheio = r.mp >= A.mana;
  if (cheio) r.mp -= A.mana;
  else aviso(p, "§9Sem mana: acorde fraco.");
  r.lastCombat = t;
  spendSt(p, COST.light);
  viraParaAlvo(p);
  gesto(p, `toca_${i}`);
  const dano = A.dano * poder(p, i) * (ritmo ? RITMO.bonus : 1) * (cheio ? 1 : RITMO.semMana);
  const dim = p.dimension.id;
  system.runTimeout(() => {
    try {
      if (p.isValid && living(p) && p.dimension.id === dim && instrumentoDe(p) === i)
        soa(p, i, dir, dano, { ritmo, terceiro: ritmo && seq % 3 === 0 && cheio, forte: false, cheio });
    } catch (e) {
      log("acorde falhou", i, String(e));
    }
  }, TOQUE);
  // o aviso da janela: um tique e uma nota, só para quem toca
  system.runTimeout(() => {
    if (compasso.get(p.id) !== c || !p.isValid || instrumentoDe(p) !== i) return;
    p.playSound("note.hat", { volume: 0.6, pitch: 2 });
    aviso(p, seq % 3 === 2 && i === "violino" ? "§b§l♪§r" : "§b♪");
    fx(p.dimension, "fendas:mote", up(p.location, 2.2), { color: COL.raio, count: 3, speed: 0.3, size: 0.1 });
  }, A.ciclo);
}

function forte(p: Player, i: Instrumento) {
  const falta = (descanso.get(p.id) ?? 0) - now();
  if (falta > 0) return aviso(p, `§7Golpe forte descansando: ${Math.ceil(falta / 20)} s.`);
  const r = getRT(p);
  if (r.mp < FORTE_SOM.mana) return aviso(p, `§9Falta mana: o golpe forte pede ${FORTE_SOM.mana}.`);
  preparando.add(p.id);
  compasso.delete(p.id);
  viraParaAlvo(p);
  gesto(p, `forte_${i}`);
  const t0 = now();
  const dim = p.dimension.id;
  const passo = system.runInterval(() => {
    // esquivar, ser atordoado, cair ou trocar de item desiste, sem cobrar nada
    const desistiu = !p.isValid || !living(p) || p.dimension.id !== dim || instrumentoDe(p) !== i || r.dodgeUntil > now() || (p.getEffect("slowness")?.amplifier ?? 0) >= 3 || r.mp < FORTE_SOM.mana;
    if (!desistiu && now() - t0 < FORTE_SOM.preparo) {
      const g = (now() - t0) * 0.5;
      const k = 1.4 * (1 - (now() - t0) / FORTE_SOM.preparo);
      fx(p.dimension, "fendas:mote", add(up(p.location, 1.2), { x: Math.cos(g) * k, y: 0, z: Math.sin(g) * k }), { color: COL.raio, count: 3, speed: 0.1, size: 0.14 });
      sound(p.dimension, "note.pling", p.location, 0.4, 0.7 + (now() - t0) * 0.05);
      return;
    }
    system.clearRun(passo);
    preparando.delete(p.id);
    if (desistiu) return void (p.isValid && sinalDoGesto(p));
    r.mp -= FORTE_SOM.mana;
    r.lastCombat = now();
    spendSt(p, COST.heavy);
    descanso.set(p.id, now() + FORTE_SOM.descanso);
    try {
      soa(p, i, rumo(p), FORTE_SOM.dano[i] * poder(p, i), { ritmo: true, terceiro: i === "violino", forte: true, cheio: true });
    } catch (e) {
      log("golpe forte do instrumento falhou", i, String(e));
    }
  }, 2);
}

/** o clique esquerdo com um instrumento; roda fora do evento */
export function tocar(p: Player, agachado: boolean) {
  if (!p.isValid || impedido(p)) return;
  const i = instrumentoDe(p);
  if (i) agachado ? forte(p, i) : acorde(p, i);
}

// o clique pode chegar de dentro do evento de dano: aqui só se lê; o golpe nativo é engolido por combat.ts
cliqueHooks.push((p) => {
  if (!instrumentoDe(p)) return false;
  const agachado = p.isSneaking;
  system.run(() => {
    try {
      tocar(p, agachado);
    } catch (e) {
      log("instrumento falhou", String(e));
    }
  });
  return true;
});

world.afterEvents.worldLoad.subscribe(() => {
  const limpa = (id: string) => {
    compasso.delete(id);
    descanso.delete(id);
  };
  world.afterEvents.playerLeave.subscribe((ev) => limpa(ev.playerId));
  world.afterEvents.playerDimensionChange.subscribe((ev) => void compasso.delete(ev.player.id));
  world.afterEvents.entityDie.subscribe((ev) => void compasso.delete(ev.deadEntity.id));
});

export const bardoTeste = { compasso, descanso, preparando };
