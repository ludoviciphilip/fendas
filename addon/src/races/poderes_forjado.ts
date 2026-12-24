/**
 * Poderes dos Forjados (docs/PODERES.md): pedra, cobre e o Coração de Brisa. Pesado, metálico, literal.
 * As formas só marcam `fendas:forma` (6 martelo, 7 canhão, 8 fortaleza, 9 desmontado); os modelos vêm de fora.
 * Teste: scriptevent fendas:simforjado
 */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, enemiesAlong, rayReach } from "../classes/abilities";
import { isAnimEnabled } from "../combat/anim";
import { addPostureExt, hurtHooks } from "../combat/combat";
import { naFrente } from "../combat/golpes";
import { aimDir } from "../combat/lockon";
import { total } from "../combat/state";
import { getData } from "../core/data";
import { RGBA, add, dealDamage, distXZ, enemiesNear, fx, health, log, msg, mul, norm, now, sound, sub, up } from "../core/util";
import { vfx } from "../core/vfx";
import { Forma, encerraForma, formaDe, registraForma, transforma } from "./formas";
import { liberado, poder, poderesDe } from "./poderes";
import { aoPerder, chefe, cruzaNevoa, tentar } from "./poderes_shadar";

const COBRE: RGBA = [0.85, 0.52, 0.3, 1];
const PEDRA: RGBA = [0.55, 0.56, 0.54, 1];
const BRISA: RGBA = [0.55, 0.92, 1, 1];
const Z: Vector3 = { x: 0, y: 0, z: 1 };
export const VISUAL_FORJADO = { martelo: 6, canhao: 7, fortaleza: 8, desmontado: 9 } as const;

const forca = (p: Player) => total(getData(p), "for");
/** clipes de art/formas (scripts/gen_formas.py): canal próprio, para a postura da arma guardada não os cortar */
function clipe(p: Player, nome: string) {
  if (!isAnimEnabled(p)) return;
  tentar("clipe", () => p.runCommand(`playanimation @s animation.fendas.forma_${nome} none 0.06 "query.any_animation_finished" fendas_forma`));
}
function empurraForte(e: Entity, de: Vector3, f: number, alto: number) {
  if (chefe(e)) return;
  const d = norm({ x: e.location.x - de.x, y: 0, z: e.location.z - de.z });
  tentar("empurrar", () => e.applyKnockback({ x: d.x * f, z: d.z * f }, alto));
}

// ======================= estado =======================
const martelos = new Map<string, { golpes: number; livre: number }>();
const canhoes = new Set<string>(); // já disparou
const fortalezas = new Map<string, Vector3>(); // para onde o Forjado está virado
const desmontando = new Map<string, number>();
export const forjadoTeste = {
  martelos,
  fortalezas,
  desmontando,
  disparos: 0,
  /** zera a recarga do Remontar */
  zera: (p: Player) => void p.setDynamicProperty(REMONTA_EM, undefined),
};

// ======================= 2. Braço Martelo =======================
function bateMartelo(p: Player) {
  const m = martelos.get(p.id);
  if (!m || m.golpes <= 0 || now() < m.livre) return;
  m.livre = now() + 16;
  m.golpes--;
  clipe(p, `martelo_golpe${3 - m.golpes}`); // horizontal, de volta, de cima; o impacto (0,30 s + 1 tick do cliente) cai nos 7 ticks abaixo
  sound(p.dimension, "mob.irongolem.throw", p.location, 1, 0.7);
  system.runTimeout(() => {
    if (!p.isValid || formaDe(p)?.def.id !== "braco_martelo") return;
    tentar("martelada", () => {
      const dim = p.dimension;
      const a = aimDir(p);
      const d = norm({ x: a.x, y: 0, z: a.z });
      const onde = add(p.location, mul(d, 2.2));
      vfx(dim, "for_onda", up(onde, 0.15), Z, { tam: 0.6 });
      fx(dim, "fendas:shards", up(onde, 0.3), { color: PEDRA, count: 20, speed: 6, size: 0.14 });
      sound(dim, "random.anvil_land", onde, 0.8, 0.5);
      for (const e of naFrente(p, 4, 70).slice(0, 5)) {
        if (cruzaNevoa(dim, p.location, e.location)) continue;
        if (!dealDamage(e, 9 + 0.6 * forca(p), p, "magic", "fisico")) continue;
        addPostureExt(e, 85); // três golpes seguidos passam dos 220 dos comuns mais firmes, já contando o que recuperam no meio
        empurraForte(e, p.location, 0.9, 0.2);
      }
    });
    if (m.golpes <= 0) system.runTimeout(() => p.isValid && formaDe(p)?.def.id === "braco_martelo" && encerraForma(p, "tempo"), 8);
    else p.onScreenDisplay.setActionBar(`§6Martelo: §f${m.golpes} §7golpe(s).`);
  }, 7);
}
export const martelo: Forma = registraForma({
  id: "braco_martelo",
  nome: "de braço-martelo",
  visual: VISUAL_FORJADO.martelo,
  dura: 300,
  semArmas: true,
  semTecnicas: true,
  golpe: (p) => {
    system.run(() => bateMartelo(p));
    return true;
  },
  entra: (p) => {
    martelos.set(p.id, { golpes: 3, livre: 0 });
    sound(p.dimension, "random.anvil_use", p.location, 0.8, 0.6);
    fx(p.dimension, "fendas:shards", up(p.location, 1.2), { color: COBRE, count: 18, speed: 3, size: 0.12 });
    p.onScreenDisplay.setActionBar("§6Braço Martelo: ataque três vezes. §7Emblema guarda o braço.");
  },
  sai: (p) => void martelos.delete(p.id),
});

// ======================= 3. Braço Canhão =======================
export const CARGA = 30;
function dispara(p: Player) {
  const dim = p.dimension;
  const o = p.getHeadLocation();
  const dir = aimDir(p);
  let longe = rayReach(p, o, dir, 24);
  const reta = enemiesAlong(dim, o, dir, longe, 1.2).filter((e) => !cruzaNevoa(dim, p.location, e.location));
  const alem = (e: Entity) => Math.hypot(e.location.x - o.x, e.location.z - o.z);
  const primeiro = reta.sort((a, b) => alem(a) - alem(b))[0];
  if (primeiro) longe = Math.min(longe, Math.hypot(primeiro.location.x - o.x, primeiro.location.y + 1 - o.y, primeiro.location.z - o.z));
  const fim = add(o, mul(dir, longe));
  forjadoTeste.disparos++;
  clipe(p, "canhao_disparo");
  vfx(dim, "for_jato", add(o, { x: dir.x, y: dir.y - 0.35, z: dir.z }), dir, { tam: 1.2 });
  for (let k = 1.5; k < longe; k += 1) fx(dim, "fendas:glow", add(o, mul(dir, k)), { color: BRISA, size: 0.7, life: 0.25 });
  vfx(dim, "for_onda", up(fim, -0.6), Z, { tam: 0.9 });
  fx(dim, "fendas:burst", fim, { color: BRISA, count: 36, speed: 8, size: 0.14 });
  sound(dim, "mob.breeze.wind_burst", p.location, 1.2, 0.6);
  sound(dim, "random.explode", fim, 0.8, 1.1);
  const dano = 14 + 0.8 * forca(p);
  for (const e of enemiesNear(dim, fim, 3.5)) {
    if (cruzaNevoa(dim, fim, e.location)) continue;
    if (!dealDamage(e, e.id === primeiro?.id ? dano * 1.4 : dano, p, "magic", "tempestade")) continue;
    addPostureExt(e, 60);
    empurraForte(e, fim, 1.4, 0.35);
  }
  // o coice
  tentar("coice", () => p.applyImpulse({ x: -dir.x * 0.6, y: 0.1, z: -dir.z * 0.6 }));
}
export const canhao: Forma = registraForma({
  id: "braco_canhao",
  nome: "de braço-canhão",
  visual: VISUAL_FORJADO.canhao,
  dura: CARGA + 20,
  semArmas: true,
  semTecnicas: true,
  semAcrobacia: true,
  efeitos: [["slowness", 3]],
  golpe: () => true,
  entra: (p) => {
    canhoes.delete(p.id);
    clipe(p, "canhao_carga"); // 1,5 s = CARGA
    sound(p.dimension, "mob.breeze.inhale", p.location, 1, 0.5);
    p.onScreenDisplay.setActionBar("§bCarregando o Coração de Brisa... §7mire.");
  },
  tick: (p, passou) => {
    if (canhoes.has(p.id)) {
      if (passou >= CARGA + 8) encerraForma(p, "tempo");
      return;
    }
    if (passou >= CARGA) {
      canhoes.add(p.id);
      dispara(p);
      return;
    }
    if (passou % 4) return;
    fx(p.dimension, "fendas:converge", add(p.getHeadLocation(), add(mul(aimDir(p), 1), { x: 0, y: -0.35, z: 0 })), { color: BRISA, count: 14, radius: 1.4, life: 0.3 });
    sound(p.dimension, "block.amethyst_block.chime", p.location, 1, 0.6 + passou / 30);
  },
  sai: (p) => void canhoes.delete(p.id),
});

// ======================= 4. Fortaleza =======================
export const PROTEGE = 6;
function atraiPara(p: Player) {
  const dim = p.dimension;
  let n = 0;
  for (const e of enemiesNear(dim, p.location, 10)) {
    if (n >= 8 || chefe(e) || cruzaNevoa(dim, p.location, e.location)) continue;
    n++;
    tentar("atrair para a fortaleza", () => {
      e.setRotation({ x: 0, y: (Math.atan2(-(p.location.x - e.location.x), p.location.z - e.location.z) * 180) / Math.PI });
      if (distXZ(e.location, p.location) > 2 && e.isOnGround) {
        const v = norm({ x: p.location.x - e.location.x, y: 0, z: p.location.z - e.location.z });
        e.applyImpulse({ x: v.x * 0.2, y: 0.02, z: v.z * 0.2 });
      }
    });
  }
}
export const fortaleza: Forma = registraForma({
  id: "fortaleza",
  nome: "de fortaleza",
  visual: VISUAL_FORJADO.fortaleza,
  dura: 160,
  efeitos: [["slowness", 255]],
  danoRecebido: 0.15,
  semArmas: true,
  semTecnicas: true,
  semAcrobacia: true,
  firme: true,
  golpe: () => true,
  entra: (p) => {
    const v = p.getViewDirection();
    fortalezas.set(p.id, norm({ x: v.x, y: 0, z: v.z }));
    clipe(p, "fortaleza_entra");
    vfx(p.dimension, "for_onda", up(p.location, 0.15), Z, { tam: 0.8 });
    sound(p.dimension, "random.anvil_land", p.location, 1, 0.4);
    sound(p.dimension, "mob.irongolem.repair", p.location, 1, 0.6);
    p.onScreenDisplay.setActionBar("§7Fortaleza: você não sai do lugar. Quem está atrás de você fica protegido. §fEmblema§7 levanta.");
  },
  tick: (p, passou) => {
    if (passou === fortaleza.dura - 10) clipe(p, "fortaleza_sai"); // abre no último meio segundo
    const v = p.getVelocity();
    if (v.y > 0.1) p.clearVelocity(); // pesado demais para pular
    if (passou % 4 === 0) tentar("fortaleza", () => atraiPara(p));
    const d = fortalezas.get(p.id);
    if (d && passou % 10 === 0)
      for (const l of [-1.2, -0.4, 0.4, 1.2]) fx(p.dimension, "fendas:shards", add(p.location, { x: d.x * 1.1 - d.z * l, y: 0.3, z: d.z * 1.1 + d.x * l }), { color: l % 0.8 ? COBRE : PEDRA, count: 3, speed: 0.6, size: 0.12 });
  },
  sai: (p, motivo) => {
    fortalezas.delete(p.id);
    if (motivo === "vontade" || motivo === "tempo") clipe(p, "fortaleza_ergue");
  },
});
hurtHooks.push((ev) => {
  if (!fortalezas.size || ev.hurtEntity.typeId !== "minecraft:player") return;
  const q = ev.hurtEntity, a = ev.damageSource.damagingEntity;
  if (!a || a.typeId === "minecraft:player") return;
  for (const p of world.getAllPlayers()) {
    const d = fortalezas.get(p.id);
    if (!d || p.id === q.id || p.dimension.id !== q.dimension.id || distXZ(p.location, q.location) > PROTEGE) continue;
    const atras = sub(q.location, p.location), frente = sub(a.location, p.location);
    // atrás dele, e o golpe vindo da frente da muralha
    if (atras.x * d.x + atras.z * d.z > -0.3 || frente.x * d.x + frente.z * d.z < -0.3) continue;
    ev.damage *= chefe(a) ? 0.5 : 0.2;
    return;
  }
});

// ======================= 5. Remontar =======================
const REMONTA_EM = "fendas:remontar_em";
/** relógio de verdade: a recarga sobrevive a sair do jogo e a reiniciar o servidor */
export const RECARGA_REMONTAR_MS = 5 * 60 * 1000;
export const DESMONTADO = 80;
const faltaRemontar = (p: Player) => Math.max(0, Number(p.getDynamicProperty(REMONTA_EM) ?? 0) - Date.now());
export const desmontado: Forma = registraForma({
  id: "desmontado",
  nome: "desmontada",
  visual: VISUAL_FORJADO.desmontado,
  dura: DESMONTADO,
  efeitos: [["slowness", 255]],
  semArmas: true,
  semTecnicas: true,
  semAcrobacia: true,
  firme: true,
  golpe: () => true,
  entra: (p) => {
    clipe(p, "desmontado_cai"); // 4 s = DESMONTADO
    vfx(p.dimension, "for_onda", up(p.location, 0.15), Z, { tam: 0.5 });
    fx(p.dimension, "fendas:shards", up(p.location, 1), { color: PEDRA, count: 40, speed: 7, size: 0.18 });
    sound(p.dimension, "random.anvil_break", p.location, 1, 0.6);
    p.onScreenDisplay.setActionBar("§7Desmontado. Remontando as peças...");
  },
  tick: (p, passou) => {
    if (passou % 8 === 0) fx(p.dimension, "fendas:converge", up(p.location, 0.8), { color: COBRE, count: 14, radius: 2, life: 0.4 });
  },
  sai: (p, motivo) => {
    desmontando.delete(p.id);
    if (motivo === "morte") return;
    remonta(p);
  },
});
function remonta(p: Player) {
  const h = health(p);
  if (h) h.setCurrentValue(Math.max(h.currentValue, h.effectiveMax * 0.4));
  sound(p.dimension, "mob.irongolem.repair", p.location, 1.2, 1);
  fx(p.dimension, "fendas:spiral", p.location, { color: BRISA, radius: 1.2, count: 30, speed: 3 });
  p.onScreenDisplay.setActionBar("§bRemontado.");
}
function desmonta(p: Player) {
  tentar("desmontar", () => {
    encerraForma(p, "troca");
    health(p)?.setCurrentValue(1);
    for (const efeito of ["poison", "wither", "fatal_poison"]) p.removeEffect(efeito);
    p.extinguishFire();
    if (transforma(p, desmontado)) return;
    // sem como desmontar (preso, montado, planando): as peças se ajeitam na hora
    remonta(p);
    desmontando.set(p.id, now() + 30);
  });
}
// por último entre os ganchos: só aqui o dano já passou por todas as reduções
system.runTimeout(() => {
  hurtHooks.push((ev) => {
    const p = ev.hurtEntity as Player;
    if (p.typeId !== "minecraft:player") return;
    if (now() < (desmontando.get(p.id) ?? 0)) return void (ev.cancel = true);
    if (ev.damage < (health(p)?.currentValue ?? Infinity) || !liberado(p, "remontar") || faltaRemontar(p) > 0) return;
    ev.cancel = true;
    desmontando.set(p.id, now() + DESMONTADO);
    system.run(() => {
      if (!p.isValid) return;
      try {
        p.setDynamicProperty(REMONTA_EM, Date.now() + RECARGA_REMONTAR_MS);
        desmonta(p);
      } catch (x) {
        log("remontar: falhou", p.name, String(x));
      }
    });
  });
}, 10);
aoPerder((id) => desmontando.delete(id));

// ======================= os poderes =======================
const PROVA = (nome: string) => `provacao_forjado_${nome}`;
poder({
  id: "braco_martelo",
  raca: "forjado",
  ordem: 2,
  provacao: PROVA("martelo"),
  name: "Braço Martelo",
  desc: "O braço vira martelo por até 15 segundos: três golpes pesados que ferem tudo à frente e quebram postura. Cada um causa 9 de dano, mais 0,6 por ponto de Força.",
  st: 30,
  cd: 600,
  cast: (p) => transforma(p, martelo),
});
poder({
  id: "braco_canhao",
  raca: "forjado",
  ordem: 3,
  provacao: PROVA("canhao"),
  name: "Braço Canhão",
  desc: "Você carrega por 1,5 segundo, lento, e dispara o Coração de Brisa em linha: explode no primeiro que acertar. Causa 14 de dano, mais 0,8 por ponto de Força, e mais no alvo atingido em cheio.",
  st: 40,
  cd: 900,
  cast: (p) => transforma(p, canhao),
});
poder({
  id: "fortaleza",
  raca: "forjado",
  ordem: 4,
  provacao: PROVA("fortaleza"),
  name: "Fortaleza",
  desc: "Por 8 segundos você não sai do lugar e quase nada te fere. Inimigos comuns vêm até você, e quem está atrás de você apanha muito menos. Use o Emblema para levantar antes.",
  st: 30,
  cd: 1800,
  cast: (p) => transforma(p, fortaleza),
});
poder({
  id: "remontar",
  raca: "forjado",
  ordem: 5,
  provacao: PROVA("remontar"),
  name: "Remontar",
  desc: "Funciona sozinho: o golpe que derrubaria você só o desmonta. Em 4 segundos, sem que nada te fira, as peças se juntam e você volta com parte da vida. Uma vez a cada 5 minutos.",
  cd: 100,
  cast: (p) => {
    const falta = faltaRemontar(p);
    msg(p, falta ? `§7Remontar é automático. §fAs peças estarão prontas em ${Math.ceil(falta / 60000)} min.` : "§bRemontar é automático e está pronto: o próximo golpe fatal só vai desmontar você.");
    return false;
  },
});

// a 1ª já existe em classes/abilities.ts
if (!poderesDe("forjado").some((d) => d.id === "nucleo")) poder({ ...ABILITIES.get("nucleo")!, raca: "forjado", ordem: 1 });
