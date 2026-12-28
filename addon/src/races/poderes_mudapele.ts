/**
 * Os cinco poderes do Mudapele (docs/PODERES.md). Os modelos vêm de fora: aqui cada forma só marca `fendas:forma`.
 */
import { Entity, InputButton, ButtonState, Player, system, world } from "@minecraft/server";
import { nevoaTeste } from "../boss/nevoa";
import { isAnimEnabled, playAct } from "../combat/anim";
import { addPostureExt, hurtHooks } from "../combat/combat";
import { naFrente } from "../combat/golpes";
import { aimDir } from "../combat/lockon";
import { react } from "../combat/reactions";
import { exhausted, getRT, spendSt, total } from "../combat/state";
import { getData } from "../core/data";
import { COL, RGBA, basisFromYaw, dealDamage, enemiesNear, fx, log, msg, norm, now, sound, sub, up } from "../core/util";
import { ehForte } from "../realm/faixas";
import { Forma, Motivo, VISUAL, encerraForma, formaDe, registraForma, transforma } from "./formas";
import { poder } from "./poderes";
import { efeitoHostil } from "../combat/pvp";

const PELE: RGBA = [0.45, 0.8, 0.35, 1];

/** clipes de art/formas (scripts/gen_formas.py): canal próprio, para a postura da arma guardada não os cortar */
function clipe(p: Player, nome: string) {
  if (!isAnimEnabled(p)) return;
  try {
    p.runCommand(`playanimation @s animation.fendas.forma_${nome} none 0.06 "query.any_animation_finished" fendas_forma`);
  } catch (e) {
    log("forma: clipe não tocou", nome, String(e));
  }
}
/** prefixo dos clipes de garra da forma em uso */
const fera_ou_mae = (p: Player) => (formaDe(p)?.def.visual === VISUAL.peleMae ? "mae" : "fera");

function muda(p: Player, tom: number) {
  fx(p.dimension, "fendas:spiral", p.location, { color: PELE, radius: 1.2, count: 40, speed: 2.5 });
  fx(p.dimension, "fendas:leaves", up(p.location, 1), { color: COL.natureza, count: 16, speed: 2 });
  sound(p.dimension, "mob.wolf.growl", p.location, 1, tom);
}
/** fala ao sair, e o efeito de voltar à forma de gente */
function volta(p: Player, motivo: Motivo) {
  if (motivo === "morte") return;
  fx(p.dimension, "fendas:leaves", up(p.location, 1), { color: COL.natureza, count: 12, speed: 1.5 });
  sound(p.dimension, "mob.wolf.shake", p.location, 0.8, 1);
  p.onScreenDisplay.setActionBar("§2Você volta à forma de gente.");
}

// ------------------------------------------------------------------ garras
export interface Garras {
  /** dano do 1º golpe antes dos atributos, e o quanto cada ponto de Força e cada nível somam */
  base: number;
  porForca: number;
  porNivel: number;
  alcance: number;
  /** todo golpe pega todos na frente, e não só o terceiro */
  varre: boolean;
}
export const FERA: Garras = { base: 8, porForca: 0.6, porNivel: 0.35, alcance: 3.2, varre: false };
export const MAE: Garras = { base: 13, porForca: 0.9, porNivel: 0.5, alcance: 4.4, varre: true };
/** os três golpes do combo, e o bote */
export const COMBO = [1, 1.15, 1.7];
export const BOTE = 1.6;
/** menos de meio segundo entre dois golpes e o jogo descarta o segundo */
const ENTRE = 10;
const JANELA = 26;

interface Ritmo {
  passo: number;
  livre: number;
  ate: number;
}
const ritmo = new Map<string, Ritmo>();

export function danoDeGarra(p: Player, g: Garras): number {
  const d = getData(p);
  return g.base + g.porForca * total(d, "for") + g.porNivel * (Math.min(d.lvl, 35) + 0.25 * Math.max(0, d.lvl - 35));
}
/** dano de script, "físico": arma na mão, encantamento e escalonamento não contam */
function rasga(p: Player, e: Entity, dano: number, postura: number, empurra: number) {
  if (!dealDamage(e, dano, p, "magic", "fisico")) return;
  addPostureExt(e, postura);
  const d = norm(sub(e.location, p.location));
  try {
    e.applyKnockback({ x: d.x * empurra, z: d.z * empurra }, 0.15);
  } catch (x) {
    log("garra: este alvo não se empurra", e.typeId, String(x));
  }
  fx(e.dimension, "fendas:burst", up(e.location, 1), { color: COL.sangue, count: 10, speed: 3, size: 0.1 });
  sound(e.dimension, "mob.wolf.hurt", e.location, 0.4, 0.6);
}
function golpeDeGarra(p: Player, g: Garras, pesado: boolean) {
  const t = now();
  const r = ritmo.get(p.id) ?? { passo: 0, livre: 0, ate: 0 };
  if (t < r.livre || exhausted(p)) return;
  if (pesado) return bote(p, g, r);
  r.passo = t <= r.ate ? (r.passo % 3) + 1 : 1;
  r.livre = t + ENTRE;
  r.ate = t + JANELA;
  ritmo.set(p.id, r);
  spendSt(p, 12);
  const fim = r.passo === 3;
  const passo = r.passo;
  system.run(() => {
    if (!p.isValid) return;
    clipe(p, `${fera_ou_mae(p)}_golpe${passo}`);
    sound(p.dimension, "mob.wolf.growl", p.location, 0.4, 1.2 + passo * 0.1);
  });
  system.runTimeout(() => {
    if (!p.isValid || !formaDe(p)) return;
    const alvos = naFrente(p, g.alcance, fim || g.varre ? 80 : 45);
    const dano = danoDeGarra(p, g) * COMBO[passo - 1];
    for (const e of fim || g.varre ? alvos.slice(0, 6) : alvos.slice(0, 1)) rasga(p, e, dano, fim ? 34 : 14, fim ? 0.9 : 0.25);
    const a = aimDir(p);
    for (const k of [-0.3, 0, 0.3]) fx(p.dimension, "fendas:streak", { x: p.location.x + a.x * 1.5 + k * a.z, y: p.location.y + 1.2 + k * 0.4, z: p.location.z + a.z * 1.5 - k * a.x }, { color: PELE, dir: { x: a.z, y: -0.6, z: -a.x }, radius: 1.1, size: 0.08, life: 0.16 });
  }, 3);
}
/** salto para a frente que rasga o primeiro que encontra no caminho */
function bote(p: Player, g: Garras, r: Ritmo) {
  r.passo = 0;
  r.livre = now() + 24;
  ritmo.set(p.id, r);
  spendSt(p, 28);
  system.run(() => {
    if (!p.isValid) return;
    const a = aimDir(p);
    const l = Math.hypot(a.x, a.z) || 1;
    clipe(p, `${fera_ou_mae(p)}_bote`);
    sound(p.dimension, "mob.ravager.roar", p.location, 0.5, 1.5);
    p.clearVelocity();
    p.applyImpulse({ x: (a.x / l) * 1.3, y: 0.3, z: (a.z / l) * 1.3 });
    let k = 0;
    const iv = system.runInterval(() => {
      k++;
      const alvo = p.isValid && formaDe(p) ? naFrente(p, 2.2, 70)[0] : undefined;
      if (alvo) {
        rasga(p, alvo, danoDeGarra(p, g) * BOTE, 45, 1.1);
        p.clearVelocity();
      }
      if (alvo || k >= 10) system.clearRun(iv);
    }, 1);
  });
}
function garras(g: Garras) {
  return (p: Player, pesado: boolean) => {
    golpeDeGarra(p, g, pesado);
    return true;
  };
}

// ------------------------------------------------------------------ 1. fera
export const fera: Forma = registraForma({
  id: "forma_bestial",
  nome: "de fera",
  visual: VISUAL.fera,
  dura: 300,
  efeitos: [["speed", 0], ["jump_boost", 1]],
  vida: 0.8,
  semArmas: true,
  semTecnicas: true,
  golpe: garras(FERA),
  entra: (p) => {
    muda(p, 0.6);
    clipe(p, "fera_rugido");
    p.onScreenDisplay.setActionBar("§2Fera: ataque para rasgar, agache e ataque para o bote. §7Emblema volta ao normal.");
  },
  sai: volta,
});

// ------------------------------------------------------------------ 2. asas
const POUSO = "fendas:pouso";
/** quem desce sem dano: até quando */
const pousando = new Map<string, { ate: number; chao: number; antes?: [number, number] }>();
export const voo = { teto: tetoDaArena, pousando };

/** dentro de uma arena trancada, a altura de onde não se passa */
function tetoDaArena(p: Player): number | undefined {
  for (const A of nevoaTeste.arenas.values()) if (A.fechada && A.dentro.has(p.id)) return A.forma.y1 - 2.5;
  return undefined;
}

function pousa(p: Player, ticks: number) {
  p.setDynamicProperty(POUSO, true);
  const antes = p.getEffect("slow_falling");
  p.addEffect("slow_falling", ticks, { amplifier: 0, showParticles: false });
  pousando.set(p.id, { ate: now() + ticks, chao: 0, antes: antes && antes.duration > ticks ? [antes.amplifier, antes.duration] : undefined });
}

/**
 * O voo: a altura vem de efeitos (levitação para subir, queda lenta para planar), que o cliente calcula sozinho e por
 * isso não tremem; o avanço vem de impulsos pequenos somados à velocidade, que mantêm o embalo e o controle do jogador.
 * applyKnockback foi descartado: ele troca a velocidade inteira a cada chamada, briga com o que a pessoa está apertando.
 */
function voa(p: Player, passou: number) {
  const pulo = p.inputInfo.getButtonState(InputButton.Jump) === ButtonState.Pressed;
  const olhar = p.getRotation();
  const teto = tetoDaArena(p);
  const y = p.location.y;
  const v = p.getVelocity();
  const sobe = (passou < 18 || pulo || olhar.x < -25) && (teto === undefined || y < teto - 2);
  const mergulha = !sobe && olhar.x > 35;
  const lev = p.getEffect("levitation");
  const queda = p.getEffect("slow_falling");
  if (sobe) {
    if (!lev || lev.duration < 8) p.addEffect("levitation", 40, { amplifier: 3, showParticles: false });
  } else if (lev) p.removeEffect("levitation");
  if (mergulha) {
    if (queda) p.removeEffect("slow_falling");
  } else if (!sobe && (!queda || queda.duration < 10)) p.addEffect("slow_falling", 60, { amplifier: 0, showParticles: false });
  if (teto !== undefined && y > teto && v.y > -0.1) p.applyImpulse({ x: 0, y: -v.y - 0.15, z: 0 });

  const mv = p.inputInfo.getMovementVector();
  if (mv.y < -0.3) {
    // para trás: freia no ar
    p.applyImpulse({ x: -v.x * 0.15, y: 0, z: -v.z * 0.15 });
  } else {
    const { fwd } = basisFromYaw(olhar.y);
    if (v.x * fwd.x + v.z * fwd.z < 0.5) p.applyImpulse({ x: fwd.x * 0.04, y: 0, z: fwd.z * 0.04 });
  }
  if (passou % 6 === 0) {
    fx(p.dimension, "fendas:feathers", up(p.location, 1), { color: COL.branco, count: 3, speed: 1 });
    if (passou % 18 === 0) sound(p.dimension, "mob.phantom.flap", p.location, 0.6, 1);
  }
}

export const asas: Forma = registraForma({
  id: "pele_rapina",
  nome: "de rapina",
  visual: VISUAL.asas,
  dura: 300,
  guarda: ["levitation", "slow_falling"],
  danoRecebido: 1.3,
  semTecnicas: true,
  semAcrobacia: true,
  entra: (p) => {
    muda(p, 1.4);
    pousando.delete(p.id);
    p.setDynamicProperty(POUSO, true); // quem cair do mundo ou sair voando volta protegido da queda
    if (p.isOnGround) p.applyImpulse({ x: 0, y: 0.6, z: 0 });
    p.onScreenDisplay.setActionBar("§bAsas: pule ou olhe para cima para subir, olhe para baixo para mergulhar, para trás freia.");
  },
  tick: (p, passou) => {
    voa(p, passou);
    if (passou === 240) p.onScreenDisplay.setActionBar("§eAs asas estão cansando.");
  },
  sai: (p, motivo) => {
    if (motivo === "morte") return void p.setDynamicProperty(POUSO, undefined);
    volta(p, motivo);
    pousa(p, 900);
  },
});

system.runInterval(() => {
  if (!pousando.size) return;
  for (const p of world.getAllPlayers()) {
    const q = pousando.get(p.id);
    if (!q) continue;
    try {
      if (p.isOnGround || p.isInWater) q.chao++;
      else q.chao = 0;
      if (q.chao < 5 && now() < q.ate) continue;
      pousando.delete(p.id);
      p.removeEffect("slow_falling");
      if (q.antes) p.addEffect("slow_falling", q.antes[1], { amplifier: q.antes[0], showParticles: false });
      p.setDynamicProperty(POUSO, undefined);
    } catch (e) {
      log("asas: pouso falhou", p.name, String(e));
      pousando.delete(p.id);
    }
  }
}, 2);
system.run(() =>
  hurtHooks.push((ev) => {
    const p = ev.hurtEntity;
    if (ev.damageSource.cause !== "fall" && ev.damageSource.cause !== "flyIntoWall") return;
    if (pousando.has(p.id) || (p.typeId === "minecraft:player" && formaDe(p as Player)?.def.id === "pele_rapina")) ev.cancel = true;
  })
);
world.afterEvents.entityDie.subscribe((ev) => {
  const p = ev.deadEntity;
  if (p?.typeId !== "minecraft:player") return;
  pousando.delete(p.id);
  (p as Player).setDynamicProperty(POUSO, undefined);
});
world.afterEvents.playerLeave.subscribe((ev) => {
  pousando.delete(ev.playerId);
  ritmo.delete(ev.playerId);
});
// quem saiu (ou o servidor reiniciou) no ar: a volta desce devagar
world.afterEvents.playerSpawn.subscribe((ev) => {
  if (!ev.initialSpawn) return;
  system.runTimeout(() => {
    const p = ev.player;
    if (p.isValid && p.getDynamicProperty(POUSO) && !formaDe(p)) pousa(p, 900);
  }, 4);
});

// ------------------------------------------------------------------ 3. miúda
/** world/enemies.ts não mira quem tem esta marca */
export const SUMIDO = "fendas_sumido";
export const miuda: Forma = registraForma({
  id: "pele_miuda",
  nome: "miúda",
  visual: VISUAL.miuda,
  dura: 240,
  // sem invisibilidade: ela esconderia a raposa também (gen_formas.py é quem tira o corpo de gente de cena)
  efeitos: [["speed", 2], ["jump_boost", 1]],
  danoRecebido: 1.5,
  semArmas: true,
  semTecnicas: true,
  golpe: (p) => {
    system.run(() => encerraForma(p, "ataque"));
    return true;
  },
  entra: (p) => {
    muda(p, 1.8);
    p.addTag(SUMIDO);
    p.onScreenDisplay.setActionBar("§aPele miúda: corra. §7Atacar devolve a sua forma.");
  },
  sai: (p, motivo) => {
    p.removeTag(SUMIDO);
    volta(p, motivo);
  },
});

// ------------------------------------------------------------------ 4. couraça
export const INVESTIDA = { base: 7, porForca: 0.5, espera: 160, stamina: 20 };
const proximaInvestida = new Map<string, number>();

/** corre para a frente e derruba quem estiver no caminho; os fortes só perdem postura */
export function investida(p: Player) {
  proximaInvestida.set(p.id, now() + INVESTIDA.espera);
  const a = aimDir(p);
  const dir = norm({ x: a.x, y: 0, z: a.z });
  const dano = INVESTIDA.base + INVESTIDA.porForca * total(getData(p), "for");
  const pegos = new Set<string>();
  let k = 0;
  playAct(p, "dash");
  clipe(p, "couraca_investida");
  sound(p.dimension, "mob.ravager.roar", p.location, 0.7, 1);
  const iv = system.runInterval(() => {
    if (++k > 10 || !p.isValid || !formaDe(p)) return system.clearRun(iv);
    try {
      const v = p.getVelocity();
      if (v.x * dir.x + v.z * dir.z < 0.8) p.applyImpulse({ x: dir.x * 0.35, y: 0, z: dir.z * 0.35 });
      for (const e of enemiesNear(p.dimension, { x: p.location.x + dir.x, y: p.location.y, z: p.location.z + dir.z }, 2, p)) {
        if (pegos.has(e.id) || !dealDamage(e, dano, p, "magic", "fisico")) continue;
        pegos.add(e.id);
        addPostureExt(e, 60);
        const forte = ehForte(e);
        e.applyKnockback({ x: dir.x * (forte ? 0.4 : 1.4), z: dir.z * (forte ? 0.4 : 1.4) }, forte ? 0.1 : 0.55);
        if (!forte) {
          efeitoHostil(e, "slowness", 40, { amplifier: 250, showParticles: false });
          efeitoHostil(e, "weakness", 40, { amplifier: 250, showParticles: false });
          react(e, "stagger");
        }
        sound(e.dimension, "random.anvil_land", e.location, 0.4, 0.7);
      }
      fx(p.dimension, "fendas:smoke", up(p.location, 0.2), { color: [0.5, 0.45, 0.35, 0.6], count: 4, radius: 0.5, size: 0.4 });
    } catch (e) {
      log("couraça: investida falhou", String(e));
      system.clearRun(iv);
    }
  }, 1);
}
export const couraca: Forma = registraForma({
  id: "pele_couraca",
  nome: "de couraça",
  visual: VISUAL.couraca,
  dura: 240,
  efeitos: [["resistance", 1], ["slowness", 0]],
  semAcrobacia: true,
  firme: true,
  golpe: (p, pesado) => {
    if (!pesado || now() < (proximaInvestida.get(p.id) ?? 0) || exhausted(p)) return false;
    proximaInvestida.set(p.id, now() + INVESTIDA.espera);
    system.run(() => {
      if (!p.isValid || !formaDe(p)) return;
      spendSt(p, INVESTIDA.stamina);
      investida(p);
    });
    return true;
  },
  entra: (p) => {
    muda(p, 0.5);
    investida(p);
    p.onScreenDisplay.setActionBar("§6Couraça: agache e ataque para investir de novo. §7Pesado demais para esquivar.");
  },
  sai: (p, motivo) => {
    proximaInvestida.delete(p.id);
    volta(p, motivo);
  },
});

// ------------------------------------------------------------------ 5. pele-mãe
export const peleMae: Forma = registraForma({
  id: "pele_mae",
  nome: "da pele-mãe",
  visual: VISUAL.peleMae,
  dura: 400,
  efeitos: [["resistance", 0], ["speed", 0], ["jump_boost", 1]],
  vida: 1.5,
  semArmas: true,
  semTecnicas: true,
  semAcrobacia: true,
  firme: true,
  golpe: garras(MAE),
  entra: (p) => {
    muda(p, 0.35);
    clipe(p, "mae_rugido");
    for (const e of enemiesNear(p.dimension, p.location, 7, p)) {
      const d = norm(sub(e.location, p.location));
      try {
        e.applyKnockback({ x: d.x * 2, z: d.z * 2 }, 0.6);
        e.addEffect("slowness", 60, { amplifier: 2 });
      } catch (x) {
        log("pele-mãe: este alvo não se empurra", e.typeId, String(x));
      }
      addPostureExt(e, 40);
    }
    fx(p.dimension, "fendas:ring", up(p.location, 0.2), { color: PELE, radius: 7, count: 70, size: 0.35 });
    sound(p.dimension, "mob.ravager.roar", p.location, 1.2, 0.6);
    msg(p, "§2§lA pele-mãe acorda.§r §7Garras e bote em tudo à sua frente. Quando ela dormir, você fica exausto.");
  },
  sai: (p, motivo) => {
    volta(p, motivo);
    // o preço: exausto por alguns segundos
    if (motivo !== "tempo" && motivo !== "vontade") return;
    getRT(p).st = 0;
    p.addEffect("slowness", 160, { amplifier: 1, showParticles: false });
  },
});

// ------------------------------------------------------------------ os poderes
const PROVA = (nome: string) => `provacao_mudapele_${nome}`;
poder({
  id: "forma_bestial",
  raca: "mudapele",
  ordem: 1,
  name: "Forma Bestial",
  desc: "Vira fera por 15 segundos: muito mais vida e garras com três golpes e um bote. Sem armas, Cinzas nem magias. Use o Emblema para voltar.",
  cd: 1200,
  cast: (p) => transforma(p, fera),
});
poder({
  id: "pele_rapina",
  raca: "mudapele",
  ordem: 2,
  provacao: PROVA("asas"),
  name: "Pele de Rapina",
  desc: "Asas por 15 segundos: pule ou olhe para cima para subir. Voando, você apanha mais e não usa Cinzas nem magias.",
  st: 20,
  cd: 2400,
  cast: (p) => transforma(p, asas),
});
poder({
  id: "pele_miuda",
  raca: "mudapele",
  ordem: 3,
  provacao: PROVA("miuda"),
  name: "Pele Miúda",
  desc: "Pequeno e veloz por 12 segundos, e os inimigos perdem você de vista. Frágil, e atacar devolve a sua forma.",
  cd: 900,
  cast: (p) => transforma(p, miuda),
});
poder({
  id: "pele_couraca",
  raca: "mudapele",
  ordem: 4,
  provacao: PROVA("couraca"),
  name: "Pele de Couraça",
  desc: "Chifres e placas por 12 segundos: uma investida derruba quem está na frente e quase nada move você. Lento e sem esquiva.",
  st: 30,
  cd: 1500,
  cast: (p) => transforma(p, couraca),
});
poder({
  id: "pele_mae",
  raca: "mudapele",
  ordem: 5,
  provacao: PROVA("mae"),
  name: "Pele-Mãe",
  desc: "O animal que sonhou você, por 20 segundos: enorme em vida e força. Sem armas, magias nem esquiva, e depois você fica exausto.",
  st: 40,
  cd: 4800,
  cast: (p) => transforma(p, peleMae),
});
