/**
 * Resposta dos chefes a quem voa: o voo é liberado em arena de chefe (decisão do dono), mas não é de graça.
 * Todo golpe aéreo avisa, trava a mira antes de sair e tem saída: mudar de rumo no ar ou esquivar.
 * Quem é pego não despenca: fica "pesado" (não sobe) e desce devagar, sem dano de queda. Quem está no chão não vê nada disto.
 * Teste: scriptevent fendas:simantiaereo
 */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { cinzasTeste } from "../classes/cinzas2";
import { getMarks, hurtHooks } from "../combat/combat";
import { getRT } from "../combat/state";
import { somemJunto, RGBA, add, dealDamage, fx, living, log, mul, norm, now, playersNear, sound, sub, up } from "../core/util";
import { vfx, Vfx } from "../core/vfx";

export type Chefe = "rei" | "capitao" | "cleriga" | "guardiao" | "devorador" | "verme";
interface Golpe {
  aviso: string;
  som: [string, number];
  /** fendas:acao no preparo e na hora de soltar */
  acao: [number, number];
  cor: RGBA;
  malha?: Vfx;
  tam?: number;
  /** quem tem efeitos próprios: clarão ao soltar e impacto em quem é pego */
  clarao?: Vfx;
  impacto?: Vfx;
  dano: number;
  /** ticks sem conseguir subir */
  peso: number;
  /** puxa na direção do chefe (força por bloco de distância) */
  puxa: number;
  /** velocidade de descida enquanto pesado, em blocos por tick */
  desce: number;
  prende?: boolean;
  /** de onde sai, à frente e acima dos pés (sem isto, de 2 blocos acima dele) */
  boca?: { frente: number; alto: number };
  /** sem partículas de brilho nem batida de ferro: aviso e acerto são só os desenhos dele */
  seco?: boolean;
}
export const GOLPES: Record<Chefe, Golpe> = {
  rei: { aviso: "§cA corrente do Rei sobe! §eMude de rumo ou esquive", som: ["random.anvil_land", 1.7], acao: [3, 4], cor: [0.72, 0.74, 0.78, 1], dano: 8, peso: 50, puxa: 0.16, desce: 0.22 },
  capitao: { aviso: "§6O Capitão joga a sacola de areia! §eMude de rumo ou esquive", som: ["dig.sand", 0.7], acao: [15, 16], cor: [0.62, 0.52, 0.36, 1], dano: 4, peso: 40, puxa: 0, desce: 0.18 },
  cleriga: { aviso: "§dA Clériga lança a corrente! §eMude de rumo ou esquive", som: ["random.anvil_land", 0.7], acao: [18, 19], cor: [0.86, 0.68, 0.3, 1], malha: "cle_corrente", clarao: "cl_clarao", impacto: "cl_impacto", dano: 8, peso: 100, puxa: 0, desce: 0.28, prende: true },
  guardiao: { aviso: "§bGelo nas suas asas! §eMude de rumo ou esquive", som: ["random.glass", 0.4], acao: [16, 17], cor: [0.7, 0.93, 1, 1], malha: "gua_bloco", tam: 1.2, dano: 8, peso: 80, puxa: 0, desce: 0.24 },
  devorador: { aviso: "§aO cipó alcança o ar! §eMude de rumo ou esquive", som: ["mob.ravager.ambient", 1.2], acao: [1, 2], cor: [0.45, 0.85, 0.25, 1], malha: "dev_cipo", tam: 1.2, clarao: "dv_clarao", impacto: "dv_impacto", dano: 8, peso: 50, puxa: 0.14, desce: 0.22 },
  // o cuspe sai da boca (a cabeça fica a 1,85 de altura, um bloco à frente) com o mesmo dano da mordida
  verme: { aviso: "§eO Verme puxa areia para cuspir! Mude de rumo ou esquive", som: ["dig.sand", 0.5], acao: [1, 2], cor: [0.79, 0.68, 0.45, 1], malha: "vm_jorro", clarao: "vm_sopro", impacto: "vm_estouro", dano: 7, peso: 40, puxa: 0, desce: 0.2, boca: { frente: 1, alto: 1.85 }, seco: true },
};
/** tempo do aviso, quanto antes de soltar a mira trava, velocidade, folga de acerto, intervalo entre tentativas e tempo de voo antes da 1ª */
export const AR = { aviso: 22, trava: 6, vel: 1.4, raio: 1.5, recarga: 90, carencia: 20, alcance: 28, altura: 2.5 };

/** o que aconteceu, para o teste */
export const arTeste = { feitos: [] as string[], desde: new Map<string, number>(), pesados: new Map<string, Peso>() };
const conta = (s: string) => void (arTeste.feitos.length < 400 && arTeste.feitos.push(s));

/** no ar de verdade: alto do chão e por asas, planagem ou efeito. Um pulo ou um empurrão não contam. */
export function voando(p: Player): boolean {
  try {
    if (!living(p) || p.isInWater) return false; // o chão é medido abaixo, em blocos: isOnGround falha em quem é levado por script
    const asas = p.getProperty("fendas:forma") === 2;
    if (!asas && !p.hasTag("fendas_na_vassoura") && !p.isGliding && !p.getEffect("slow_falling") && !p.getEffect("levitation")) return false;
    return !p.dimension.getBlockFromRay(p.location, { x: 0, y: -1, z: 0 }, { maxDistance: AR.altura, includePassableBlocks: false, includeLiquidBlocks: true });
  } catch (x) {
    log("antiaéreo: não li o jogador", String(x));
    return false;
  }
}
/** há quanto tempo cada um está no ar */
system.runInterval(() => {
  const t = now();
  for (const p of world.getAllPlayers()) {
    if (!voando(p)) arTeste.desde.delete(p.id);
    else if (!arTeste.desde.has(p.id)) arTeste.desde.set(p.id, t);
  }
}, 4);
/** quem está voando há tempo bastante perto do chefe, o mais perto primeiro */
export function voadores(e: Entity, r = AR.alcance): Player[] {
  const t = now();
  const d = (p: Player) => Math.hypot(p.location.x - e.location.x, p.location.z - e.location.z);
  return playersNear(e.dimension, e.location, r)
    .filter((p) => t - (arTeste.desde.get(p.id) ?? Infinity) >= AR.carencia && voando(p))
    .sort((a, b) => d(a) - d(b));
}

// ================================ o peso nas asas ================================
interface Peso {
  ate: number;
  desce: number;
  chao: number;
}
const safou = (p: Player) => now() < getRT(p).dodgeUntil || now() < (cinzasTeste.espera.get(p.id)?.ate ?? 0);
/** não sobe e desce devagar. Dura `ticks` no ar; a proteção contra a queda vai até pousar. */
export function pesa(p: Player, ticks: number, desce = 0.2) {
  const q = arTeste.pesados.get(p.id);
  arTeste.pesados.set(p.id, { ate: Math.max(q?.ate ?? 0, now() + ticks), desce: Math.max(q?.desce ?? 0, desce), chao: 0 });
  conta("peso");
}
// registrado um tick depois, para rodar depois das formas (senão a levitação das asas volta no mesmo tick)
system.run(() => system.runInterval(() => {
  if (!arTeste.pesados.size) return;
  const t = now();
  for (const p of world.getAllPlayers()) {
    const q = arTeste.pesados.get(p.id);
    if (!q) continue;
    try {
      if (!living(p)) {
        arTeste.pesados.delete(p.id);
        continue;
      }
      if (p.isOnGround || p.isInWater) q.chao++;
      else q.chao = 0;
      // passado o peso, a proteção da queda fica até pousar
      if (q.chao >= 4 || t > q.ate + 600) {
        arTeste.pesados.delete(p.id);
        continue;
      }
      // as asas e a corrente ascendente repõem a levitação a cada tick: este roda depois e tira
      if (t < q.ate && p.getEffect("levitation")) p.removeEffect("levitation");
      const lenta = p.getEffect("slow_falling");
      if (!lenta || lenta.duration < 10) p.addEffect("slow_falling", 40, { amplifier: 0, showParticles: false });
      if (t < q.ate && !p.isOnGround) {
        const v = p.getVelocity();
        if (v.y > -q.desce) p.applyImpulse({ x: 0, y: -Math.min(0.12, v.y + q.desce), z: 0 });
        if (t % 6 === 0) fx(p.dimension, "fendas:shards", up(p.location, 1), { color: [0.7, 0.72, 0.75, 1], count: 3, speed: 1, size: 0.1 });
      }
    } catch (x) {
      log("antiaéreo: peso falhou", p.name, String(x));
      arTeste.pesados.delete(p.id);
    }
  }
}, 1));
system.run(() =>
  hurtHooks.push((ev) => {
    const causa = ev.damageSource.cause;
    if ((causa === "fall" || causa === "flyIntoWall") && arTeste.pesados.has(ev.hurtEntity.id)) ev.cancel = true;
  }),
);
world.afterEvents.playerLeave.subscribe((ev) => {
  arTeste.pesados.delete(ev.playerId);
  arTeste.desde.delete(ev.playerId);
});
// a flecha do vigia e o punhal do Capitão que pegam quem voa também pesam (a mira é escolhida em capitao.ts)
world.afterEvents.entityHurt.subscribe((ev) => {
  const p = ev.hurtEntity, a = ev.damageSource.damagingEntity;
  if (p.typeId !== "minecraft:player" || !a?.isValid) return;
  if (a.typeId !== "fendas:capitao_bandido" && !(a.typeId === "fendas:bandido_arqueiro" && a.hasTag("fendas_boss_add"))) return;
  if (!arTeste.pesados.has(p.id) && voando(p as Player)) pesa(p as Player, 30, 0.15);
});

// ================================ o golpe ================================
const proxima = somemJunto(new Map<string, number>()); // chefe -> quando pode tentar de novo
function poe(e: Entity, n: number) {
  try {
    e.setProperty("fendas:acao", n);
  } catch (x) {
    log("antiaéreo: ação recusada", e.typeId, n, String(x));
  }
}
/** o ponto de onde o golpe sai, virado para `para` */
export function saidaDe(e: Entity, g: Golpe, para: Vector3): Vector3 {
  if (!g.boca) return up(e.location, 2);
  const x = para.x - e.location.x, z = para.z - e.location.z, l = Math.hypot(x, z) || 1;
  return add(up(e.location, g.boca.alto), { x: (x / l) * g.boca.frente, y: 0, z: (z / l) * g.boca.frente });
}
function acerta(e: Entity, p: Player, g: Golpe, chefe: Chefe, dir: Vector3) {
  if (safou(p) || !dealDamage(p, g.dano, e, "entityAttack")) return;
  conta("acerto:" + chefe);
  if (g.impacto) vfx(p.dimension, g.impacto, up(p.location, 1), dir);
  pesa(p, g.peso, g.desce);
  p.clearVelocity();
  if (g.puxa) {
    const volta = sub(e.location, p.location);
    const l = Math.hypot(volta.x, volta.z) || 1;
    const f = Math.min(2.4, Math.max(0, l - 3) * g.puxa);
    p.applyKnockback({ x: (volta.x / l) * f, z: (volta.z / l) * f }, 0.05);
  } else p.applyImpulse({ x: dir.x * 0.15, y: -g.desce, z: dir.z * 0.15 });
  if (g.prende) p.addEffect("slowness", 30, { amplifier: 3, showParticles: false });
  if (g.seco) return void sound(p.dimension, "dig.sand", p.location, 1, 0.8);
  fx(p.dimension, "fendas:burst", up(p.location, 1), { color: g.cor, count: 24, speed: 4, size: 0.12 });
  sound(p.dimension, "random.anvil_land", p.location, 0.6, 1.2);
}
function lanca(e: Entity, p: Player, g: Golpe, chefe: Chefe, para: Vector3) {
  const dim = e.dimension;
  let pos = saidaDe(e, g, para);
  const dir = norm(sub(para, pos));
  let andou = 0;
  const bola = g.malha ? vfx(dim, g.malha, pos, dir, { tam: g.tam }) : undefined;
  try {
    bola?.setProperty("fendas:inclina", (-Math.atan2(dir.y, Math.hypot(dir.x, dir.z)) * 180) / Math.PI);
  } catch (x) {
    log("antiaéreo: não inclinei o projétil", String(x));
  }
  conta("solta:" + chefe);
  if (g.clarao) vfx(dim, g.clarao, pos, dir, { tam: 1.5 });
  sound(dim, "item.trident.throw", pos, 1, 0.6);
  const fim = () => {
    system.clearRun(id);
    try {
      if (bola?.isValid) bola.remove();
    } catch (x) {
      log("antiaéreo: não removi o projétil", String(x));
    }
  };
  const id = system.runInterval(() => {
    try {
      andou += AR.vel;
      if (!e.isValid || andou > AR.alcance + 6) return fim();
      for (const f of [0.5, 1]) {
        const m = add(pos, mul(dir, AR.vel * f));
        const b = dim.getBlock(m);
        if (b && !b.isAir && !b.isLiquid && !/light_block|^fendas:luz_/.test(b.typeId)) return fim();
        if (!g.seco) fx(dim, "fendas:mote", m, { color: g.cor, size: 0.22, life: 0.3, speed: 0 });
        if (living(p) && Math.hypot(p.location.x - m.x, p.location.y + 0.9 - m.y, p.location.z - m.z) <= AR.raio) {
          acerta(e, p, g, chefe, dir);
          return fim();
        }
      }
      pos = add(pos, mul(dir, AR.vel));
      if (bola?.isValid) bola.teleport(pos);
    } catch (x) {
      log("antiaéreo: projétil falhou", chefe, String(x));
      fim();
    }
  }, 1);
}
/**
 * Um golpe contra quem está no ar. Devolve quantos ticks o chefe fica ocupado, ou 0 (ninguém voando, ou recarregando).
 * `L.vez` é a linha do tempo do chefe: se ela mudar (fase, postura, morte), o golpe não sai.
 */
export function antiaereo(e: Entity, chefe: Chefe, L: { vez: number }): number {
  const t = now();
  if (t < (proxima.get(e.id) ?? 0)) return 0;
  const alvo = voadores(e)[0];
  if (!alvo) return 0;
  const g = GOLPES[chefe];
  const vez = ++L.vez;
  const vale = () => L.vez === vez && living(e) && living(alvo) && now() >= getMarks(e).stunUntil && alvo.dimension.id === e.dimension.id;
  proxima.set(e.id, t + AR.recarga);
  conta("usa:" + chefe);
  poe(e, g.acao[0]);
  e.addEffect("slowness", AR.aviso + 8, { amplifier: 9, showParticles: false });
  alvo.onScreenDisplay.setActionBar(g.aviso);
  sound(e.dimension, g.som[0], e.location, 1.2, g.som[1]);
  sound(alvo.dimension, g.som[0], alvo.location, 0.8, g.som[1]);
  let para = up(alvo.location, 0.9);
  const passo = (k: number, f: () => void) =>
    system.runTimeout(() => {
      if (!vale()) return;
      try {
        f();
      } catch (x) {
        log("antiaéreo: passo falhou", chefe, String(x));
      }
    }, k);
  for (let k = 1; k <= AR.aviso - AR.trava; k += 3)
    passo(k, () => {
      const d = sub(alvo.location, e.location);
      e.setRotation({ x: 0, y: (Math.atan2(-d.x, d.z) * 180) / Math.PI });
      if (g.seco) {
        // areia juntando na boca, virada para quem vai levar
        if (g.clarao) vfx(e.dimension, g.clarao, saidaDe(e, g, alvo.location), sub(alvo.location, e.location), { tam: 0.6 + (0.6 * k) / AR.aviso });
        return void sound(alvo.dimension, g.som[0], e.location, 1, g.som[1] + k / 40);
      }
      fx(e.dimension, "fendas:converge", up(e.location, 2), { color: g.cor, count: 14, radius: 1.4, life: 0.25 });
      // a linha do golpe, do chefe até quem voa
      const de = up(e.location, 2);
      for (let i = 0.15; i < 1; i += 0.14) fx(e.dimension, "fendas:mote", add(de, mul(sub(up(alvo.location, 0.9), de), i)), { color: g.cor, size: 0.1, life: 0.15, speed: 0 });
    });
  passo(AR.aviso - AR.trava, () => {
    // trava onde a pessoa vai estar se não mudar de rumo
    const v = alvo.getVelocity();
    const q = up(alvo.location, 0.9);
    const de = saidaDe(e, g, q);
    const chega = AR.trava + Math.hypot(q.x - de.x, q.y - de.y, q.z - de.z) / AR.vel;
    para = add(q, { x: v.x * chega, y: Math.max(-0.4, Math.min(0.3, v.y)) * chega, z: v.z * chega });
    if (!g.seco) fx(e.dimension, "fendas:twinkle", up(e.location, 2.2), { color: g.cor, count: 1, size: 0.5, life: 0.25 });
    conta("trava:" + chefe);
    sound(alvo.dimension, "random.orb", alvo.location, 0.8, 0.5);
  });
  passo(AR.aviso, () => {
    poe(e, g.acao[1]);
    lanca(e, alvo, g, chefe, para);
  });
  passo(AR.aviso + 8, () => poe(e, 0));
  return AR.aviso + 10;
}
