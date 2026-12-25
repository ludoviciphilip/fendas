/** Poderes dos Feéricos (docs/PODERES.md): orvalho, pétalas e ouro pálido. Teste: scriptevent fendas:simfeerico */
import { Dimension, Entity, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES } from "../classes/abilities";
import { playAct } from "../combat/anim";
import { getMarks, hurtHooks } from "../combat/combat";
import { lockTarget } from "../combat/lockon";
import { RGBA, distXZ, fx, isTarget, living, log, msg, norm, now, sound, up, vidaNoGolpe } from "../core/util";
import { vfx } from "../core/vfx";
import { poder, poderesDe } from "./poderes";
import { aoPerder, chefe, cruzaNevoa, mantem, tentar } from "./poderes_shadar";

export const ORVALHO: RGBA = [0.78, 0.95, 0.98, 1];
export const PETALA: RGBA = [1, 0.72, 0.86, 1];
export const OURO: RGBA = [1, 0.92, 0.62, 1];

// ======================= ponto livre =======================
const PASSA = /:air$|structure_void|candle|vine|carpet|hanging_roots|short_grass|tall_grass|fern|snow_layer|light_block|^fendas:luz_|deadbush|flower|mushroom$/;
/** cabe um corpo de `alto` blocos em q, com chão a até `fundo` blocos abaixo */
export function pontoLivre(dim: Dimension, q: Vector3, alto = 1.8, fundo = 6): boolean {
  try {
    const x = Math.floor(q.x), y = Math.floor(q.y + 0.1), z = Math.floor(q.z);
    for (let k = 0; k < Math.ceil(alto - 0.05); k++) {
      const b = dim.getBlock({ x, y: y + k, z });
      // o bloco dos pés pode ser um degrau: lajes e afins contam como pé firme
      if (!b || (!PASSA.test(b.typeId) && !(k === 0 && /slab|snow|path|farmland|soul_sand|mud$/.test(b.typeId)))) return false;
    }
    for (let k = 0; k <= fundo; k++) {
      const b = dim.getBlock({ x, y: y - k, z });
      if (!b) return false;
      if (b.isLiquid) return false;
      if (!PASSA.test(b.typeId)) return true;
    }
    return false;
  } catch (e) {
    log("feérico: não li o bloco do destino", String(e));
    return false;
  }
}
const alturaDe = (e: Entity) => {
  try {
    return Math.max(0.5, e.getAABB().extent.y * 2);
  } catch (x) {
    log("feérico: não li o tamanho", String(x));
    return 1.8;
  }
};
/** engolido pelo Devorador (ou sem controle do corpo): não se tira de lá trocando */
const preso = (e: Entity) => !!e.getDynamicProperty("fendas:engolido");
const jogavel = (p: Player) => living(p) && p.getGameMode() !== GameMode.Spectator;
/** quem está na mira, amigo ou inimigo */
function naMira(p: Player, alcance: number, serve: (e: Entity) => boolean): Entity | undefined {
  const perto = (e: Entity) => Math.hypot(e.location.x - p.location.x, e.location.y - p.location.y, e.location.z - p.location.z) <= alcance + 1;
  const lt = lockTarget(p);
  if (lt && living(lt) && serve(lt) && perto(lt)) return lt;
  try {
    for (const h of p.getEntitiesFromViewDirection({ maxDistance: alcance })) if (h.entity.id !== p.id && living(h.entity) && serve(h.entity)) return h.entity;
  } catch (x) {
    log("feérico: mira falhou", String(x));
  }
  return undefined;
}
const petalas = (dim: Dimension, q: Vector3, tam = 1) => {
  vfx(dim, "fee_petalas", up(q, 0.9), { x: 0, y: 0, z: 1 }, { tam });
  fx(dim, "fendas:petals", up(q, 1.2), { color: PETALA, count: 16, speed: 1.4, radius: 0.6 });
  fx(dim, "fendas:twinkle", up(q, 1.2), { color: OURO, count: 6, radius: 0.7, size: 0.16, life: 0.6 });
};

// ======================= estado =======================
interface Roda {
  dim: Dimension;
  pos: Vector3;
}
interface Par {
  dim: Dimension;
  a: Vector3;
  b: Vector3;
  ate: number;
  apaga: (() => void)[];
}
interface Promessa {
  ate: number;
  dono: string;
  salvou: boolean;
}
const primeiras = new Map<string, Roda & { ate: number; apaga: () => void }>();
const pares = new Map<string, Par>();
/** jogador -> roda em que está pisando: desde quando, e se já usou (precisa sair antes de voltar) */
const pisando = new Map<string, { chave: string; desde: number; usou: boolean }>();
const promessas = new Map<string, Promessa>();
export const feericoTeste = { primeiras, pares, promessas };

// ======================= Troca Justa =======================
poder({
  id: "troca_justa",
  raca: "feerico",
  ordem: 3,
  name: "Troca Justa",
  desc: "Você troca de lugar com quem está na mira, a até 20 blocos. Um amigo e você se refazem um pouco; um inimigo fica tonto. Com um chefe a troca não acontece: ele se atrapalha e você recua num passo.",
  mp: 30,
  cd: 500,
  cast: (p) => {
    const t = naMira(p, 20, (e) => e.typeId === "minecraft:player" || isTarget(e));
    if (!t || (t.typeId === "minecraft:player" && !jogavel(t as Player))) {
      msg(p, "§7Com quem? Olhe para alguém.");
      return false;
    }
    const dim = p.dimension;
    const a = { ...p.location }, b = { ...t.location };
    if (chefe(t)) {
      playAct(p, "cast_forward");
      t.addEffect("slowness", 40, { amplifier: 0, showParticles: false });
      getMarks(t).markedUntil = now() + 60;
      const d = norm({ x: a.x - b.x, y: 0, z: a.z - b.z });
      for (const r of [3, 2, 1]) {
        const q = { x: a.x + d.x * r, y: a.y, z: a.z + d.z * r };
        if (!pontoLivre(dim, q) || cruzaNevoa(dim, a, q)) continue;
        p.teleport(q, { keepVelocity: false });
        break;
      }
      petalas(dim, a, 0.8);
      petalas(dim, b);
      sound(dim, "mob.allay.item_thrown", b, 1, 0.7);
      return true;
    }
    if (preso(p) || preso(t) || cruzaNevoa(dim, a, b) || !pontoLivre(dim, b) || !pontoLivre(dim, a, alturaDe(t), 8)) {
      msg(p, "§7Não há lugar justo para essa troca.");
      return false;
    }
    playAct(p, "cast_forward");
    if (!t.tryTeleport(a)) {
      msg(p, "§7Não há lugar justo para essa troca.");
      return false;
    }
    p.teleport(b, { keepVelocity: false });
    if (t.typeId === "minecraft:player") for (const x of [p, t]) x.addEffect("regeneration", 60, { amplifier: 1, showParticles: false });
    else {
      t.clearVelocity();
      t.addEffect("slowness", 40, { amplifier: 1, showParticles: false });
    }
    petalas(dim, a);
    petalas(dim, b);
    for (let k = 0.1; k < 1; k += 0.1) fx(dim, "fendas:mote", { x: a.x + (b.x - a.x) * k, y: a.y + 1 + (b.y - a.y) * k + Math.sin(k * Math.PI), z: a.z + (b.z - a.z) * k }, { color: OURO, size: 0.14, life: 0.6, speed: 0 });
    sound(dim, "mob.allay.item_taken", b, 1, 1.3);
    return true;
  },
});

// ======================= Roda de Cogumelos =======================
function desfazRodas(id: string) {
  const um = primeiras.get(id);
  if (um) {
    primeiras.delete(id);
    um.apaga();
  }
  const par = pares.get(id);
  if (par) {
    pares.delete(id);
    par.apaga.forEach((f) => f());
  }
}
aoPerder((id) => {
  desfazRodas(id);
  pisando.delete(id);
});

poder({
  id: "roda_cogumelos",
  raca: "feerico",
  ordem: 4,
  name: "Roda de Cogumelos",
  desc: "Use uma vez para plantar a primeira roda e, em até 30 segundos, outra vez para plantar a segunda (a até 40 blocos). Por 2 minutos, quem do grupo parar um instante numa sai na outra. Só a segunda roda gasta mana.",
  mp: 40,
  cd: 1800,
  cast: (p) => {
    const dim = p.dimension;
    const pos = { ...p.location };
    if (!p.isOnGround || !pontoLivre(dim, pos, 1.8, 2)) {
      msg(p, "§7Os cogumelos precisam de chão firme e espaço.");
      return false;
    }
    let um = primeiras.get(p.id);
    if (um && um.dim.id !== dim.id) {
      um.apaga();
      primeiras.delete(p.id);
      um = undefined;
    }
    if (!um) {
      desfazRodas(p.id);
      primeiras.set(p.id, { dim, pos, ate: now() + 600, apaga: mantem(dim, "fee_roda", () => up(pos, 0.05), 600, 100) });
      petalas(dim, pos, 0.8);
      sound(dim, "block.azalea_leaves.place", pos, 1, 0.9);
      msg(p, "§dPrimeira roda plantada. Plante a segunda onde quer chegar.");
      return false; // a primeira não cobra nada
    }
    const d = Math.hypot(pos.x - um.pos.x, pos.y - um.pos.y, pos.z - um.pos.z);
    if (d < 4 || d > 40 || cruzaNevoa(dim, um.pos, pos)) {
      msg(p, cruzaNevoa(dim, um.pos, pos) ? "§7A névoa não deixa as rodas se encontrarem." : "§7A segunda roda vai de 4 a 40 blocos da primeira.");
      return false;
    }
    um.apaga();
    primeiras.delete(p.id);
    const a = um.pos;
    pares.set(p.id, { dim, a, b: pos, ate: now() + 2400, apaga: [a, pos].map((q) => mantem(dim, "fee_roda", () => up(q, 0.05), 2400, 100)) });
    pisando.set(p.id, { chave: p.id + ":b", desde: now(), usou: true }); // quem planta já está em cima da segunda
    petalas(dim, pos);
    petalas(dim, a);
    sound(dim, "mob.allay.idle_holding", pos, 1, 1.2);
    return true;
  },
});

function passaPelaRoda(p: Player, chave: string, par: Par, de: Vector3, para: Vector3) {
  const e = pisando.get(p.id);
  if (!e || e.chave !== chave) return void pisando.set(p.id, { chave, desde: now(), usou: false });
  if (e.usou || now() - e.desde < 20) {
    if (!e.usou) fx(par.dim, "fendas:spiral", de, { color: OURO, radius: 0.8, count: 6, speed: 2 });
    return;
  }
  e.usou = true;
  if (preso(p) || cruzaNevoa(par.dim, de, para) || !pontoLivre(par.dim, para)) return msg(p, "§7A outra roda está fechada agora.");
  petalas(par.dim, p.location);
  p.teleport(para, { keepVelocity: false });
  // chega marcado: só volta depois de sair de cima
  pisando.set(p.id, { chave: chave.slice(0, -1) + (chave.endsWith("a") ? "b" : "a"), desde: now(), usou: true });
  petalas(par.dim, para);
  sound(par.dim, "mob.allay.item_taken", para, 1, 0.9);
}

// ======================= Promessa =======================
export const PROMESSA_DESCANSO = 300_000; // ms: uma promessa por pessoa a cada 5 minutos, mesmo relogando
const DESCANSO = "fendas:promessa_ate";

function cumpre(id: string) {
  const pr = promessas.get(id);
  if (!pr) return;
  promessas.delete(id);
  const p = world.getAllPlayers().find((x) => x.id === id);
  if (!p) return;
  tentar("fim da promessa", () => {
    // prometer a si mesmo se paga depois
    if (pr.salvou && pr.dono === id && living(p)) p.addEffect("weakness", 200, { amplifier: 1 });
    fx(p.dimension, "fendas:petals", up(p.location, 2), { color: PETALA, count: 10, speed: 0.6, radius: 0.4 });
  });
}
aoPerder((id) => {
  for (const [alvo, pr] of promessas) if (alvo === id || pr.dono === id) promessas.delete(alvo);
});

poder({
  id: "promessa",
  raca: "feerico",
  ordem: 5,
  name: "Promessa",
  desc: "Promete a vida do amigo na mira (ou a sua): por 10 segundos a morte não acontece. Se precisar ser cumprida, você paga um quarto da sua vida (se prometeu a si, fica fraco depois). Cada pessoa só pode receber uma a cada 5 minutos.",
  mp: 50,
  cd: 6000,
  cast: (p) => {
    const t = (naMira(p, 16, (e) => e.typeId === "minecraft:player" && jogavel(e as Player)) as Player | undefined) ?? p;
    const ate = t.getDynamicProperty(DESCANSO);
    if (typeof ate === "number" && Date.now() < ate) {
      msg(p, `§7${t.id === p.id ? "Você já recebeu" : t.name + " já recebeu"} uma promessa há pouco.`);
      return false;
    }
    t.setDynamicProperty(DESCANSO, Date.now() + PROMESSA_DESCANSO);
    promessas.set(t.id, { ate: now() + 200, dono: p.id, salvou: false });
    playAct(p, "cast_raise");
    const dim = p.dimension;
    vfx(dim, "fee_promessa", up(t.location, 2.3), { x: 0, y: 0, z: 1 }, {});
    fx(dim, "fendas:circle", up(t.location, 0.05), { color: OURO, radius: 3, life: 1.2 });
    fx(dim, "fendas:spiral", t.location, { color: ORVALHO, radius: 0.8, count: 30, speed: 2 });
    sound(dim, "block.bell.hit", t.location, 0.8, 1.6);
    if (t.id !== p.id) msg(t, `§d${p.name} prometeu: você não morre pelos próximos 10 segundos.`);
    return true;
  },
});

// entra por último na fila: outros ganchos podem aumentar o dano, e a promessa precisa ver o valor final
system.runTimeout(() => {
  hurtHooks.push((ev) => {
    const pr = promessas.get(ev.hurtEntity.id);
    if (!pr || now() >= pr.ate || ev.hurtEntity.typeId !== "minecraft:player") return;
    const p = ev.hurtEntity as Player;
    const hp = p.getComponent("minecraft:health");
    if (!hp || ev.damage < vidaNoGolpe(p)) return;
    ev.cancel = true;
    const primeira = !pr.salvou;
    pr.salvou = true;
    system.run(() =>
      tentar("cumprir a promessa", () => {
        if (!p.isValid) return;
        petalas(p.dimension, p.location, 1.3);
        sound(p.dimension, "random.totem", p.location, 0.6, 1.5);
        if (!primeira || pr.dono === p.id) return;
        const dono = world.getAllPlayers().find((x) => x.id === pr.dono);
        const vida = dono?.getComponent("minecraft:health");
        if (!dono || !vida || vida.currentValue <= 0) return;
        vida.setCurrentValue(Math.max(1, vida.currentValue - vida.effectiveMax * 0.25));
        msg(dono, "§dVocê pagou pela promessa.");
        petalas(dono.dimension, dono.location, 0.8);
      }),
    );
  });
}, 1);

// a 1ª e a 2ª já existem em classes/abilities.ts
for (const [id, ordem] of [["encanto_feerico", 1], ["laco_espinhos", 2]] as const)
  if (!poderesDe("feerico").some((d) => d.id === id)) poder({ ...ABILITIES.get(id)!, raca: "feerico", ordem });

system.runInterval(() => {
  const t = now();
  for (const [id, pr] of promessas) if (t >= pr.ate) cumpre(id);
  for (const [id, um] of primeiras)
    if (t >= um.ate) {
      primeiras.delete(id);
      um.apaga();
    }
  const emCima = new Set<string>();
  for (const [id, par] of pares) {
    if (t >= par.ate) {
      desfazRodas(id);
      continue;
    }
    tentar("rodas", () => {
      for (const p of par.dim.getPlayers()) {
        if (emCima.has(p.id) || !jogavel(p)) continue;
        for (const [k, de, para] of [["a", par.a, par.b], ["b", par.b, par.a]] as const) {
          if (distXZ(p.location, de) > 1.1 || Math.abs(p.location.y - de.y) > 1.5) continue;
          emCima.add(p.id);
          passaPelaRoda(p, id + ":" + k, par, de, para);
          break;
        }
      }
    });
  }
  for (const id of pisando.keys()) if (!emCima.has(id)) pisando.delete(id);
}, 4);
