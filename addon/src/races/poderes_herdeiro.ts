/**
 * Poderes dos Herdeiros do Chão (docs/PODERES.md): terreno, ferramentas e união. Sem cara de magia: ferro, lona, corda e poeira.
 * Teste: scriptevent fendas:simherdeiro
 */
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, enemiesAlong, rayReach, targetPoint } from "../classes/abilities";
import { chao } from "../classes/golpe_util";
import { playAct } from "../combat/anim";
import { addPostureExt, hurtHooks } from "../combat/combat";
import { naFrente } from "../combat/golpes";
import { aimDir } from "../combat/lockon";
import { getRT, maxSt, total } from "../combat/state";
import { cura } from "../core/cura";
import { getData } from "../core/data";
import { RGBA, add, dealDamage, distXZ, enemiesNear, fx, health, living, log, msg, mul, norm, now, playersNear, sound, sub, up, vidaNoGolpe } from "../core/util";
import { vfx } from "../core/vfx";
import { liberado, poder, poderesDe } from "./poderes";
import { aoPerder, chefe, cruzaNevoa, mantem, tentar } from "./poderes_shadar";
import { efeitoHostil } from "../combat/pvp";

const FERRO: RGBA = [0.66, 0.68, 0.7, 1];
const PO: RGBA = [0.6, 0.5, 0.36, 0.85];
const LONA: RGBA = [0.88, 0.72, 0.42, 1];
const BRASA: RGBA = [1, 0.5, 0.2, 1];
const Z: Vector3 = { x: 0, y: 0, z: 1 };

const plano = (v: Vector3) => norm({ x: v.x, y: 0, z: v.z });
const forcaDe = (p: Player) => {
  const d = getData(p);
  return total(d, "des") + total(d, "for");
};
function arrasta(e: Entity, dir: Vector3, f: number, alto: number) {
  if (chefe(e)) return;
  tentar("empurrar", () => e.applyKnockback({ x: dir.x * f, z: dir.z * f }, alto));
}
function fere(p: Player, e: Entity, dano: number, postura: number): boolean {
  if (cruzaNevoa(p.dimension, p.location, e.location) || !dealDamage(e, dano, p, "magic", "fisico")) return false;
  addPostureExt(e, postura);
  return true;
}
function prende(e: Entity, ticks: number) {
  if (chefe(e)) e.addEffect("slowness", Math.min(30, ticks), { amplifier: 1, showParticles: false });
  else efeitoHostil(e, "slowness", ticks, { amplifier: 250, showParticles: false });
}

// ======================= estado =======================
interface Armadilha {
  dono: string;
  dim: Dimension;
  c: Vector3;
  arma: number;
  ate: number;
  apaga: () => void;
}
interface Estandarte {
  dim: Dimension;
  c: Vector3;
  ate: number;
  apaga: () => void;
}
const armadilhas: Armadilha[] = [];
const estandartes = new Map<string, Estandarte>();
const teimosos = new Map<string, number>();
export type Tipo = "corte" | "investida" | "puxao" | "onda" | "tiro" | "areia" | "espinhos" | "grito" | "cura";
export interface Licao {
  nome: string;
  tipo: Tipo;
}
const licoes = new Map<string, Licao>();
export const herdeiroTeste = { armadilhas, estandartes, teimosos, licoes };

// ======================= Armadilha de Estrada =======================
function desarma(a: Armadilha) {
  const i = armadilhas.indexOf(a);
  if (i >= 0) armadilhas.splice(i, 1);
  a.apaga();
}
function dispara(a: Armadilha) {
  desarma(a);
  const dono = world.getAllPlayers().find((p) => p.id === a.dono);
  if (!dono) return;
  tentar("armadilha", () => {
    vfx(a.dim, "her_onda", up(a.c, 0.15), Z, { tam: 0.45 });
    fx(a.dim, "fendas:shards", up(a.c, 0.4), { color: FERRO, count: 22, speed: 5, size: 0.12 });
    sound(a.dim, "random.anvil_land", a.c, 0.9, 1.6);
    sound(a.dim, "random.break", a.c, 1, 0.7);
    const dano = 12 + 0.4 * total(getData(dono), "des");
    for (const e of enemiesNear(a.dim, a.c, 2.2, dono)) {
      if (cruzaNevoa(a.dim, a.c, e.location) || !dealDamage(e, dano, dono, "magic", "fisico")) continue;
      addPostureExt(e, 40);
      prende(e, 60);
    }
  });
}
poder({
  id: "armadilha_estrada",
  raca: "herdeiro",
  ordem: 2,
  provacao: "provacao_herdeiro_armadilha",
  name: "Armadilha de Estrada",
  desc: "Arma uma armadilha de ferro onde você mira (até 8 blocos), por 30 segundos. Quem pisar fica preso por 3 segundos e leva 12 de dano, mais 0,4 por ponto de Destreza. Até duas por vez. Chefes só tropeçam.",
  st: 25,
  cd: 300,
  cast: (p) => {
    const dim = p.dimension;
    const c = chao(dim, targetPoint(p, 8), 12);
    if (cruzaNevoa(dim, p.location, c)) return false;
    const minhas = armadilhas.filter((a) => a.dono === p.id);
    if (minhas.length >= 2) desarma(minhas[0]);
    armadilhas.push({ dono: p.id, dim, c, arma: now() + 20, ate: now() + 600, apaga: mantem(dim, "her_armadilha", () => up(c, 0.05), 600, 40) });
    playAct(p, "slam");
    fx(dim, "fendas:burst", up(c, 0.2), { color: PO, count: 10, speed: 2, size: 0.1 });
    sound(dim, "random.anvil_use", c, 0.5, 1.6);
    return true;
  },
});

// ======================= Estandarte =======================
export const RAIO_ESTANDARTE = 7;
function fechaEstandarte(id: string) {
  estandartes.get(id)?.apaga();
  estandartes.delete(id);
}
function inspira(q: Player, ticks: number) {
  q.addEffect("strength", ticks, { amplifier: 0, showParticles: false });
  q.addEffect("resistance", ticks, { amplifier: 0, showParticles: false });
}
poder({
  id: "estandarte_povo", // "estandarte" é a Cinza da alabarda
  raca: "herdeiro",
  ordem: 3,
  provacao: "provacao_herdeiro_estandarte",
  name: "Estandarte",
  desc: "Finca um estandarte por 10 segundos. Quem do grupo ficar a até 7 blocos bate mais forte, apanha menos e recupera o fôlego mais depressa.",
  st: 30,
  cd: 900,
  cast: (p) => {
    fechaEstandarte(p.id);
    const dim = p.dimension;
    const c = chao(dim, p.location);
    estandartes.set(p.id, { dim, c, ate: now() + 200, apaga: mantem(dim, "her_estandarte", () => c, 200, 200) });
    playAct(p, "cast_raise");
    vfx(dim, "her_onda", up(c, 0.15), Z, { tam: 1.3 });
    sound(dim, "raid.horn", c, 0.6, 1.3);
    sound(dim, "dig.wood", c, 1, 0.6);
    return true;
  },
});

// ======================= Lição Aprendida =======================
/** o que se vê um chefe fazer: o número de `fendas:acao` do golpe (boss/*.ts) */
export const DE_CHEFE: Record<string, Record<number, Licao>> = {
  "fendas:rei_sitiado": {
    2: { nome: "Cortes do Rei", tipo: "corte" },
    4: { nome: "Corrente do Rei", tipo: "puxao" },
    6: { nome: "Onda do Cerco", tipo: "onda" },
    8: { nome: "Investida do Rei", tipo: "investida" },
  },
  "fendas:capitao_bandido": {
    4: { nome: "Investida do Capitão", tipo: "investida" },
    11: { nome: "Cortes do Capitão", tipo: "corte" },
    13: { nome: "Estocada do Capitão", tipo: "corte" },
    16: { nome: "Areia nos Olhos", tipo: "areia" },
    18: { nome: "Punhal do Capitão", tipo: "tiro" },
  },
  "fendas:cleriga_corrompida": {
    2: { nome: "Estacas da Clériga", tipo: "espinhos" },
    6: { nome: "Lança da Clériga", tipo: "tiro" },
    13: { nome: "Varrida de Cajado", tipo: "corte" },
    19: { nome: "Corrente da Clériga", tipo: "puxao" },
  },
  "fendas:guardiao_gelo": {
    2: { nome: "Sopro Frio", tipo: "areia" },
    7: { nome: "Esmagada do Guardião", tipo: "espinhos" },
    9: { nome: "Varrida do Guardião", tipo: "corte" },
    12: { nome: "Pisão do Guardião", tipo: "onda" },
    17: { nome: "Arremesso do Guardião", tipo: "tiro" },
  },
  "fendas:devorador_selva": {
    2: { nome: "Cipó do Devorador", tipo: "puxao" },
    9: { nome: "Chicote do Devorador", tipo: "onda" },
    11: { nome: "Bote do Devorador", tipo: "investida" },
    16: { nome: "Raízes do Devorador", tipo: "espinhos" },
  },
};
/** golpes dos companheiros (id da habilidade ou técnica) */
export const DE_ALIADO: Record<string, Tipo> = {
  passo_veu: "investida", lufada: "onda", nucleo: "onda", braco_martelo: "corte", braco_canhao: "tiro", orbe: "tiro",
  encanto_feerico: "areia", laco_espinhos: "espinhos", costurar_sombra: "puxao", prender_no_ar: "puxao", olho_tempestade: "onda",
  mil_anos: "onda", brado: "grito", estandarte: "grito", estandarte_povo: "grito", segundo_folego: "cura", luz: "cura", investida: "investida",
  pisotao: "onda", giro_lamina: "onda", lanca_gelo: "tiro", saraivada: "tiro", lanca_raios: "tiro", palma: "corte",
};
const DIZ: Record<Tipo, string> = {
  corte: "um golpe largo à sua frente", investida: "uma arrancada que fere quem está no caminho", puxao: "um laço que puxa o inimigo",
  onda: "uma pancada no chão que afasta todos em volta", tiro: "um arremesso em linha reta", areia: "terra nos olhos de quem está à frente",
  espinhos: "estacas em linha que prendem", grito: "um grito que anima o grupo", cura: "um curativo rápido no grupo",
};
function aprende(p: Player, l: Licao) {
  if (licoes.get(p.id)?.nome === l.nome) return;
  licoes.set(p.id, l);
  p.onScreenDisplay.setActionBar(`§6Lição: §f${l.nome}§7. Você sabe repetir.`);
}
const REPETE: Record<Tipo, (p: Player) => void> = {
  corte: (p) => {
    playAct(p, "slam");
    for (const e of naFrente(p, 4, 75).slice(0, 5)) fere(p, e, 10 + 0.3 * forcaDe(p), 35);
    const d = plano(aimDir(p));
    vfx(p.dimension, "corte_aco", up(add(p.location, mul(d, 1.6)), 1.2), d, { tam: 1.3 });
    sound(p.dimension, "item.trident.throw", p.location, 1, 0.7);
  },
  investida: (p) => {
    const d = plano(aimDir(p));
    const pegos = new Set<string>();
    const dano = 9 + 0.3 * forcaDe(p);
    let k = 0;
    playAct(p, "dash");
    sound(p.dimension, "mob.ravager.step", p.location, 1, 0.8);
    // impulso: o próprio jogo para na parede
    p.applyImpulse({ x: d.x * 1.6, y: 0.15, z: d.z * 1.6 });
    const iv = system.runInterval(() => {
      if (++k > 9 || !p.isValid || !living(p)) return system.clearRun(iv);
      tentar("investida aprendida", () => {
        fx(p.dimension, "fendas:smoke", up(p.location, 0.2), { color: PO, count: 4, radius: 0.5, size: 0.4 });
        for (const e of enemiesNear(p.dimension, p.location, 2.2, p)) {
          if (pegos.has(e.id)) continue;
          pegos.add(e.id);
          if (fere(p, e, dano, 35)) arrasta(e, d, 0.9, 0.3);
        }
      });
    }, 1);
  },
  puxao: (p) => {
    playAct(p, "cast_forward");
    sound(p.dimension, "item.trident.throw", p.location, 1, 0.5);
    const e = naFrente(p, 12, 20)[0];
    const d = plano(aimDir(p));
    const fim = e ? up(e.location, 1) : add(p.getHeadLocation(), mul(d, 10));
    const de = up(p.location, 1.2);
    for (let k = 0.1; k < 1; k += 0.1) fx(p.dimension, "fendas:mote", add(de, mul(sub(fim, de), k)), { color: LONA, size: 0.14, life: 0.3, speed: 0 });
    if (!e || !fere(p, e, 6 + 0.2 * forcaDe(p), 30)) return;
    if (chefe(e)) return prende(e, 30);
    const volta = plano(sub(p.location, e.location));
    arrasta(e, volta, Math.min(2.6, Math.max(0, distXZ(e.location, p.location) - 2) * 0.35), 0.3);
  },
  onda: (p) => {
    playAct(p, "slam");
    vfx(p.dimension, "her_onda", up(p.location, 0.15), Z, { tam: 1 });
    sound(p.dimension, "random.explode", p.location, 0.6, 1.3);
    for (const e of enemiesNear(p.dimension, p.location, 5, p)) if (fere(p, e, 8 + 0.25 * forcaDe(p), 30)) arrasta(e, plano(sub(e.location, p.location)), 1.5, 0.35);
  },
  tiro: (p) => {
    playAct(p, "cast_forward");
    const dim = p.dimension, o = p.getHeadLocation(), dir = aimDir(p);
    const longe = rayReach(p, o, dir, 18);
    const alvo = enemiesAlong(dim, o, dir, longe, 0.9, p).sort((a, b) => distXZ(a.location, p.location) - distXZ(b.location, p.location))[0];
    const ate = alvo ? Math.min(longe, distXZ(alvo.location, p.location)) : longe;
    for (let k = 1; k < ate; k += 0.8) fx(dim, "fendas:streak", add(o, mul(dir, k)), { color: FERRO, dir, radius: 0.8, size: 0.1, life: 0.2 });
    sound(dim, "random.bow", p.location, 1, 0.7);
    if (alvo) fere(p, alvo, 12 + 0.4 * forcaDe(p), 35);
  },
  areia: (p) => {
    playAct(p, "cast_forward");
    const d = plano(aimDir(p));
    for (const k of [1.5, 3, 4.5]) fx(p.dimension, "fendas:burst", up(add(p.location, mul(d, k)), 1.3), { color: PO, count: 16, speed: 3, size: 0.15 });
    sound(p.dimension, "dig.sand", p.location, 1, 1.2);
    for (const e of naFrente(p, 6, 45)) {
      if (!fere(p, e, 3, 20)) continue;
      e.addEffect("slowness", chefe(e) ? 30 : 80, { amplifier: chefe(e) ? 0 : 2, showParticles: false });
      e.addEffect("weakness", chefe(e) ? 30 : 80, { amplifier: 1, showParticles: false });
    }
  },
  espinhos: (p) => {
    playAct(p, "slam");
    const dim = p.dimension, d = plano(aimDir(p)), o = up(p.location, 0.8);
    const longe = rayReach(p, o, d, 9);
    for (let k = 1.5; k < longe; k += 1.2) fx(dim, "fendas:shards", add(p.location, add(mul(d, k), { x: 0, y: 0.3, z: 0 })), { color: LONA, count: 6, speed: 2.5, size: 0.14 });
    sound(dim, "dig.wood", p.location, 1, 0.7);
    for (const e of enemiesAlong(dim, o, d, longe, 1.2, p)) if (fere(p, e, 9 + 0.25 * forcaDe(p), 30)) prende(e, 30);
  },
  grito: (p) => {
    playAct(p, "roar");
    for (const q of playersNear(p.dimension, p.location, 8)) if (!cruzaNevoa(p.dimension, p.location, q.location)) inspira(q, 120);
    vfx(p.dimension, "her_onda", up(p.location, 0.15), Z, { tam: 1.4 });
    sound(p.dimension, "raid.horn", p.location, 0.5, 1.6);
  },
  cura: (p) => {
    playAct(p, "cast_raise");
    for (const q of playersNear(p.dimension, p.location, 5)) {
      if (cruzaNevoa(p.dimension, p.location, q.location) || !living(q)) continue;
      cura(q, 5);
      fx(q.dimension, "fendas:burst", up(q.location, 1), { color: LONA, count: 8, speed: 1.5, size: 0.1 });
    }
    sound(p.dimension, "random.drink", p.location, 1, 0.9);
  },
};
poder({
  id: "licao_aprendida",
  raca: "herdeiro",
  ordem: 4,
  provacao: "provacao_herdeiro_licao",
  name: "Lição Aprendida",
  desc: "Repete, do seu jeito, o último golpe especial que você viu um chefe ou companheiro usar por perto. A tela avisa quando você aprende um.",
  st: 25,
  cd: 500,
  cast: (p) => {
    const l = licoes.get(p.id);
    if (!l) {
      msg(p, "§7Você ainda não viu nenhum golpe para copiar. Observe um chefe ou um companheiro.");
      return false;
    }
    p.onScreenDisplay.setActionBar(`§6${l.nome}: §7${DIZ[l.tipo]}.`);
    REPETE[l.tipo](p);
    return true;
  },
});

// quem tem a lição observa: as poses dos chefes e as recargas que os companheiros acabaram de ganhar
const vistas = new Map<string, number>(); // chefe -> última pose
const recargas = new Map<string, Map<string, number>>();
system.runInterval(() => {
  const todos = world.getAllPlayers();
  const alunos = todos.filter((p) => getData(p).race === "herdeiro" && liberado(p, "licao_aprendida") && living(p));
  if (!alunos.length) return void (recargas.clear(), vistas.clear());
  for (const q of todos) {
    tentar("observar companheiro", () => {
      const cd = getRT(q).cd;
      const antes = recargas.get(q.id);
      if (antes)
        for (const [id, ate] of cd) {
          const tipo = DE_ALIADO[id];
          if (!tipo || ate <= (antes.get(id) ?? 0)) continue;
          for (const p of alunos) if (p.id !== q.id && p.dimension.id === q.dimension.id && distXZ(p.location, q.location) <= 20) aprende(p, { nome: ABILITIES.get(id)?.name ?? id, tipo });
        }
      recargas.set(q.id, new Map(cd));
    });
  }
  const olhados = new Set<string>();
  for (const p of alunos)
    tentar("observar chefe", () => {
      for (const e of p.dimension.getEntities({ location: p.location, maxDistance: 24 })) {
        const tabela = DE_CHEFE[e.typeId];
        if (!tabela) continue;
        const acao = Number(e.getProperty("fendas:acao") ?? 0);
        const l = tabela[acao];
        // só a troca de pose conta: quem chega no meio não "vê" de novo a cada passo
        if (l && vistas.get(p.id + e.id) !== acao) aprende(p, l);
        olhados.add(p.id + e.id);
        vistas.set(p.id + e.id, acao);
      }
    });
  for (const k of vistas.keys()) if (!olhados.has(k)) vistas.delete(k);
}, 2);

// ======================= Teimosia =======================
export const TEIMOSIA = 240;
/** até +80% de dano com a vida no fim */
export const bonusTeimosia = (fracao: number) => 1 + 0.8 * (1 - Math.max(0, Math.min(1, fracao)));
function fimTeimosia(id: string, p?: Player) {
  if (!teimosos.delete(id) || !p?.isValid) return;
  tentar("fim da teimosia", () => p.onScreenDisplay.setActionBar("§7A teimosia passa."));
}
poder({
  id: "teimosia_povo", // "teimosia" é a Cinza da espadona
  raca: "herdeiro",
  ordem: 5,
  provacao: "provacao_herdeiro_teimosia",
  name: "Teimosia",
  desc: "Por 12 segundos você se recusa a cair: a vida não passa do último fio, e quanto menos resta, mais forte você bate. Depois disso, o perigo é o mesmo.",
  st: 30,
  cd: 4800,
  cast: (p) => {
    teimosos.set(p.id, now() + TEIMOSIA);
    playAct(p, "roar");
    vfx(p.dimension, "her_onda", up(p.location, 0.15), Z, { tam: 0.8 });
    fx(p.dimension, "fendas:embers", up(p.location, 1), { color: BRASA, count: 30, radius: 0.8 });
    sound(p.dimension, "mob.ravager.roar", p.location, 0.6, 1.4);
    return true;
  },
});
hurtHooks.push((ev) => {
  const a = ev.damageSource.damagingEntity;
  if (!a || !teimosos.size || !teimosos.has(a.id) || ev.hurtEntity.typeId === "minecraft:player") return;
  const h = health(a);
  if (h) ev.damage *= bonusTeimosia(h.currentValue / h.effectiveMax);
});
// por último entre os ganchos: só aqui o dano já passou por todas as reduções
system.runTimeout(() => {
  hurtHooks.push((ev) => {
    const p = ev.hurtEntity;
    if (p.typeId !== "minecraft:player" || !teimosos.has(p.id)) return;
    const vida = vidaNoGolpe(p);
    if (ev.damage < vida) return;
    if (vida <= 1) ev.cancel = true;
    else ev.damage = vida - 1;
  });
}, 10);
aoPerder(fimTeimosia);
aoPerder((id) => {
  for (const a of [...armadilhas]) if (a.dono === id) desarma(a);
  fechaEstandarte(id);
});
world.afterEvents.playerLeave.subscribe((ev) => {
  licoes.delete(ev.playerId);
  recargas.delete(ev.playerId);
});

// a 1ª já existe em classes/abilities.ts
if (!poderesDe("herdeiro").some((d) => d.id === "segundo_folego")) poder({ ...ABILITIES.get("segundo_folego")!, raca: "herdeiro", ordem: 1 });

// ======================= passo =======================
let ciclo = 0;
system.runInterval(() => {
  const t = now();
  ciclo++;
  for (const a of [...armadilhas]) {
    if (t >= a.ate) desarma(a);
    else if (t >= a.arma)
      tentar("olhar a armadilha", () => {
        if (enemiesNear(a.dim, a.c, 1.5, world.getAllPlayers().find((q) => q.id === a.dono)).some((e) => Math.abs(e.location.y - a.c.y) < 1.5 && !cruzaNevoa(a.dim, a.c, e.location))) dispara(a);
      });
  }
  for (const [id, s] of estandartes) {
    if (t >= s.ate) fechaEstandarte(id);
    else if (ciclo % 5 === 0)
      tentar("estandarte", () => {
        for (const q of playersNear(s.dim, s.c, RAIO_ESTANDARTE)) {
          if (!living(q) || cruzaNevoa(s.dim, s.c, q.location)) continue;
          inspira(q, 30);
          const r = getRT(q);
          r.st = Math.min(maxSt(getData(q)), r.st + 3);
          fx(s.dim, "fendas:mote", up(q.location, 2.1), { color: LONA, count: 2, speed: 0.3, size: 0.12 });
        }
      });
  }
  for (const [id, ate] of teimosos) {
    const p = world.getAllPlayers().find((x) => x.id === id);
    if (t >= ate || !p) fimTeimosia(id, p);
    else if (ciclo % 5 === 0)
      tentar("teimosia", () => {
        const h = health(p);
        if (!h) return;
        const f = h.currentValue / h.effectiveMax;
        if (f < 0.5) p.addEffect("speed", 30, { amplifier: 0, showParticles: false });
        fx(p.dimension, "fendas:embers", up(p.location, 0.8), { color: BRASA, count: Math.round(3 + 14 * (1 - f)), radius: 0.5 });
      });
  }
}, 2);
