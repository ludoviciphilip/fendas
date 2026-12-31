/** Fogos-Fátuos: a segunda magia do Bruxo. Três luzes do brejo caçam inimigos e estouram. É fogo, então serve contra mortos-vivos. */
import { Entity, Player, Vector3, system } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, afterSpell, overchargeMult, potencia } from "../classes/abilities";
import { aimDir, lockTarget } from "../combat/lockon";
import { flash, lightAt } from "../core/light";
import { RGBA, add, alive, enemiesNear, fx, living, mul, norm, sound, sub, up } from "../core/util";
import { vfx } from "../core/vfx";
import { defineConjuracao } from "./conjuracao";
import { alcanca, toca } from "./formas";
import { viajante } from "./vfx_segue";
import { larga } from "./favores";
import { raioBloco } from "../core/raio";

const VERDE: RGBA = [0.45, 1, 0.55, 0.9];
/** ⚖ */
export const FATUO = { quantos: 3, espera: 10, alcance: 18, vel: 0.62, vida: 42, estouro: 2, parte: 0.5 };

/** até três alvos: o travado primeiro, depois quem estiver mais perto do centro da tela */
function alvos(p: Player): Entity[] {
  const olho = p.getHeadLocation(), v = aimDir(p), t = lockTarget(p);
  const nota = (e: Entity) => {
    const d = sub(up(e.location, 1), olho);
    const l = Math.hypot(d.x, d.y, d.z) || 1;
    return { e, l, cos: (d.x * v.x + d.y * v.y + d.z * v.z) / l };
  };
  return enemiesNear(p.dimension, p.location, larga(p, "fogo_fatuo", FATUO.alcance), p)
    .filter((e) => alive(e) && living(e))
    .map(nota)
    .filter((n) => n.e.id === t?.id || (n.cos > 0.6 && alcanca(p.dimension, olho, n.e)))
    .sort((a, b) => Number(b.e.id === t?.id) - Number(a.e.id === t?.id) || (1 - a.cos) * 20 + a.l * 0.3 - ((1 - b.cos) * 20 + b.l * 0.3))
    .slice(0, FATUO.quantos)
    .map((n) => n.e);
}

function solta(p: Player, k: number, alvo: Entity | undefined, dano: number) {
  const dim = p.dimension;
  const frente = aimDir(p);
  const lado = norm({ x: -frente.z, y: 0, z: frente.x });
  let pos: Vector3 = add(add(p.getHeadLocation(), mul(frente, 0.9)), add(mul(lado, (k - 1) * 0.7), { x: 0, y: k === 1 ? 0.35 : -0.1, z: 0 }));
  // saem abertos e se curvam para o alvo
  let rumo = norm(add(frente, mul(lado, (k - 1) * 0.55)));
  const leva = viajante(dim, "mg_fatuo", pos, rumo);
  sound(dim, "mob.vex.ambient", pos, 0.5, 1.3 + k * 0.15);
  let idade = 0;
  // trilha própria: as luzes não engolem os outros golpes do Bruxo nem são engolidas por eles; entre si, vale a regra de sempre
  const trilha = "fatuo";
  const estoura = (direto?: Entity) => {
    system.clearRun(voo);
    vfx(dim, "mg_fatuo_estoura", pos, rumo);
    fx(dim, "fendas:burst", pos, { color: VERDE, count: 8, speed: 3.5, size: 0.1 });
    flash(dim, pos, 13, 5);
    sound(dim, "item.firecharge.use", pos, 0.7, 1.7);
    if (!p.isValid) return;
    if (direto) toca(p, direto, { dominio: "fogo", dano, postura: 8, trilha }, pos);
    for (const e of enemiesNear(dim, pos, FATUO.estouro, p)) if (e.id !== direto?.id && alive(e)) toca(p, e, { dominio: "fogo", dano: dano * FATUO.parte, trilha }, pos);
  };
  const voo = system.runInterval(() => {
    try {
      if (++idade > FATUO.vida || !p.isValid) return estoura();
      if (alvo && alive(alvo)) rumo = norm(add(mul(rumo, 0.72), mul(norm(sub(up(alvo.location, 1), pos)), 0.28 + idade * 0.012)));
      const onda = Math.sin(idade * 0.5 + k * 2) * 0.05;
      const passo = add(mul(rumo, FATUO.vel), { x: 0, y: onda, z: 0 });
      if (raioBloco(dim, pos, passo, FATUO.vel + 0.1, { includePassableBlocks: false, includeLiquidBlocks: false })) return estoura();
      pos = add(pos, passo);
      leva(pos);
      if (idade % 3 === 0) {
        lightAt(dim, pos, 11, 5);
        fx(dim, "fendas:mote", pos, { color: VERDE, count: 1, speed: 0.3, size: 0.07 });
      }
      const tocou = enemiesNear(dim, pos, 2.4, p).find((e) => {
        if (!alive(e)) return false;
        const topo = e.getHeadLocation().y + 0.4;
        return pos.y > e.location.y - 0.4 && pos.y < topo && Math.hypot(pos.x - e.location.x, pos.z - e.location.z) < 0.95;
      });
      if (tocou) estoura(tocou);
    } catch {
      system.clearRun(voo); // saiu da área carregada
    }
  }, 1);
}

defineConjuracao("fogo_fatuo", { tempo: 12, gesto: "cast_forward", cor: VERDE, som: "mob.vex.ambient", tom: 1.2 });
ABILITIES.set("fogo_fatuo", {
  id: "fogo_fatuo",
  name: "Fogos-Fátuos",
  desc: "Três luzes do brejo saem uma depois da outra, perseguem inimigos diferentes e estouram em fogo, ferindo também quem estiver ao lado. Com um inimigo só, as três vão nele. Queimam bem os mortos-vivos.",
  mp: 24,
  cd: 60,
  cast: (p) => {
    const dano = SKILLS.fogo_fatuo.base * potencia() * overchargeMult(p).mult;
    const L = alvos(p);
    for (let k = 0; k < FATUO.quantos; k++)
      system.runTimeout(() => {
        if (!p.isValid || !living(p)) return;
        const vivos = L.filter((e) => alive(e));
        solta(p, k, vivos.length ? vivos[k % vivos.length] : undefined, dano);
      }, k * FATUO.espera); // separadas: golpes com menos de meio segundo no mesmo alvo se perdem
    afterSpell(p);
    return true;
  },
});
