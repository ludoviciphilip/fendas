import { lockTarget } from "./lockon";
import { fatorProjetil } from "../magia/ajustes";
import { Dimension, Entity, Player, Vector3, system } from "@minecraft/server";
import { add, alive, dist, isEnemy, isTarget, mul, norm, particle, sub } from "../core/util";

export interface Proj {
  dim: Dimension;
  pos: Vector3;
  vel: Vector3; // blocos/tick
  owner?: Entity;
  ttl: number;
  radius: number;
  particle: string;
  trailEvery?: number;
  /** rastro customizado (substitui `particle`) */
  trail?: (pos: Vector3, age: number) => void;
  /** "inimigos" = mobs hostis (projétil de jogador); "jogadores" = jogadores (projétil de boss) */
  hits: "inimigos" | "jogadores";
  /** além dos jogadores, um tiro inimigo pode acertar este (o companheiro que o atirador escolheu) */
  tambem?: string;
  homing?: number; // força de curva por tick (0..1)
  pierce?: boolean;
  onHit: (pos: Vector3, target?: Entity) => void;
  hitSet?: Set<string>;
  age?: number;
}

const list: Proj[] = [];

/** esferas onde o tempo corre devagar para os tiros inimigos (magia/tempo.ts) */
export const zonasLentas = new Set<{ dim: string; c: Vector3; r: number; fator: (p: Proj) => number }>();
function ritmo(p: Proj): number {
  let f = 1;
  if (p.hits === "jogadores") for (const z of zonasLentas) if (z.dim === p.dim.id && dist(z.c, p.pos) <= z.r) f = Math.min(f, z.fator(p));
  return f;
}

/** quem quer saber que um tiro saiu (a guarda dos protetores) */
export const aoLancar: ((p: Proj) => void)[] = [];

export function launch(p: Proj) {
  p.age = 0;
  p.hitSet = new Set();
  const rapido = fatorProjetil(p.owner);
  if (rapido !== 1) (p.vel = mul(p.vel, rapido)), (p.ttl /= rapido); // chega antes, à mesma distância
  list.push(p);
  for (const f of aoLancar) f(p);
}

function findTarget(p: Proj): Entity | undefined {
  try {
    const cands = p.dim.getEntities({ location: p.pos, maxDistance: p.radius + 3 });
    let best: Entity | undefined;
    let bd = 1e9;
    for (const e of cands) {
      if (!alive(e)) continue;
      if (p.owner && e.id === p.owner.id) continue;
      if (p.hitSet!.has(e.id)) continue;
      if (p.hits === "inimigos" && !isTarget(e, p.owner)) continue;
      if (p.hits === "jogadores" && e.typeId !== "minecraft:player" && e.id !== p.tambem) continue;
      // cilindro aproximado: pés → cabeça
      const feet = e.location;
      let top = feet.y + 1.8;
      try {
        top = e.getHeadLocation().y + 0.3;
      } catch {}
      if (p.pos.y < feet.y - 0.3 || p.pos.y > top) continue;
      const h = Math.hypot(p.pos.x - feet.x, p.pos.z - feet.z);
      if (h > p.radius + 0.45) continue;
      if (h < bd) {
        bd = h;
        best = e;
      }
    }
    return best;
  } catch {}
  return undefined;
}

function homingTarget(p: Proj): Entity | undefined {
  try {
    if (p.owner && p.hits !== "jogadores") {
      const lt = lockTarget(p.owner as Player);
      if (lt && lt.isValid) return lt;
    }
    const opts = { location: p.pos, maxDistance: 10 };
    const cands =
      p.hits === "jogadores"
        ? p.dim.getPlayers(opts)
        : p.dim.getEntities(opts).filter((e) => isEnemy(e));
    let best: Entity | undefined;
    let bd = 1e9;
    for (const e of cands) {
      const d = dist(e.location, p.pos);
      if (d < bd) {
        bd = d;
        best = e;
      }
    }
    return best;
  } catch {
    return undefined;
  }
}

export function startProjectiles() {
  system.runInterval(() => {
    for (let i = list.length - 1; i >= 0; i--) {
      const p = list[i];
      p.age!++;
      const lento = ritmo(p);
      p.ttl -= lento; // devagar, mas chega à mesma distância
      let dead = p.ttl <= 0;
      if (!dead && p.homing) {
        const t = homingTarget(p);
        if (t) {
          const speed = Math.hypot(p.vel.x, p.vel.y, p.vel.z);
          const want = mul(norm(sub({ ...t.location, y: t.location.y + 1 }, p.pos)), speed);
          p.vel = add(mul(p.vel, 1 - p.homing), mul(want, p.homing));
        }
      }
      // sub-passos de 0,5 bloco
      const speed = Math.hypot(p.vel.x, p.vel.y, p.vel.z);
      const steps = Math.max(1, Math.ceil(speed / 0.5));
      const step = mul(p.vel, lento / steps);
      for (let s = 0; s < steps && !dead; s++) {
        p.pos = add(p.pos, step);
        let block;
        try {
          block = p.dim.getBlock(p.pos);
        } catch {
          block = undefined;
        }
        if (!block) {
          dead = true; // fora do mundo carregado
          break;
        }
        // (blocos de luz da luz dinâmica são ar para projéteis)
        if (!block.isAir && !block.isLiquid && !block.typeId.startsWith("minecraft:light_block") && !block.typeId.startsWith("fendas:luz_") && !block.typeId.includes("grass") && !block.typeId.includes("flower")) {
          p.onHit(p.pos);
          dead = true;
          break;
        }
        const t = findTarget(p);
        if (t) {
          p.hitSet!.add(t.id);
          p.onHit(p.pos, t);
          if (!p.pierce) {
            dead = true;
            break;
          }
        }
      }
      if (!dead && (!p.trailEvery || p.age! % p.trailEvery === 0)) {
        if (p.trail) {
          try {
            p.trail(p.pos, p.age!);
          } catch {}
        } else if (p.particle) particle(p.dim, p.particle, p.pos);
      }
      if (dead) list.splice(i, 1);
    }
  }, 1);
}

/** devolve os tiros de inimigo que chegam a `raio` do jogador; `dono` recebe cada um de volta */
export function rebate(p: Player, raio: number, devolve: (pos: Vector3, dono?: Entity) => void): number {
  let n = 0;
  const peito = add(p.location, { x: 0, y: 1, z: 0 });
  for (let i = list.length - 1; i >= 0; i--) {
    const q = list[i];
    if (q.hits !== "jogadores" || q.dim.id !== p.dimension.id || dist(q.pos, peito) > raio + Math.hypot(q.vel.x, q.vel.y, q.vel.z)) continue;
    list.splice(i, 1);
    devolve(q.pos, q.owner);
    n++;
  }
  return n;
}

export const activeProjectiles = () => list.length;
/** tira do ar os tiros de um atirador que morreu ou sumiu */
export function cancelaTiros(dono: string) {
  for (let i = list.length - 1; i >= 0; i--) if (list[i].owner?.id === dono) list.splice(i, 1);
}
