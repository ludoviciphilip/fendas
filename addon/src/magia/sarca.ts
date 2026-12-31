/**
 * Sarça: a magia fraca de ataque do começo do Druida. Espinhos rompem o chão numa linha curta à frente, um depois do outro,
 * ferem quem está em cima e atrasam um pouco. Não prende ninguém (isso é das Raízes Vivas e do Laço de Espinhos).
 * Efeito dr_espinhos (scripts/vfx_sarca.py), sim fendas:simespinhos.
 */
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, Ability, afterSpell, enemiesAlong, overchargeMult, potencia } from "../classes/abilities";
import { SKILLS } from "../build/memory";
import { aimDir } from "../combat/lockon";
import { alturaVista, altura } from "../core/altura";
import { lightAt } from "../core/light";
import { raioBloco } from "../core/raio";
import { efeitoHostil } from "../combat/pvp";
import { JANELA_GOLPE, add, alive, dealDamage, golpeEm, janelaGuardada, living, marcaGolpe, morador, mul, now, semEmpurrao, sound, up } from "../core/util";
import { vfx } from "../core/vfx";
import { defineConjuracao } from "./conjuracao";
import { forte } from "./estados";
import { larga } from "./favores";

export const SARCA_ID = "sarca";
export const SARCA = {
  /** distância de cada touceira, a partir dos pés: uma depois da outra */
  passos: [1.4, 2.4, 3.4, 4.4, 5.4, 6.4],
  /** ticks entre uma touceira e a seguinte */
  cada: 2,
  /** meia largura da linha, além do corpo de quem é pego */
  largura: 0.7,
  lento: 30,
  dura: 24,
  /** o máximo que o dano espera a janela de outro golpe abrir */
  espera: 30,
};
// golpe de fora do mod (braço, bicho) também fecha a janela
world.afterEvents.entityHurt.subscribe((ev) => marcaGolpe(ev.hurtEntity));

/** topo do chão na coluna de `q`, no máximo um degrau acima ou abaixo de `y`; undefined = muro ou buraco */
export function degrau(dim: Dimension, q: Vector3, y: number): number | undefined {
  const x = Math.floor(q.x), z = Math.floor(q.z);
  for (let by = Math.floor(y + 1.05); by >= Math.floor(y - 1.55); by--) {
    let b;
    try {
      b = dim.getBlock({ x, y: by, z });
    } catch {
      return undefined;
    }
    if (!b || b.isLiquid) return undefined;
    const h = alturaVista(b);
    if (h <= 0) continue;
    const topo = by + (altura(b) > 1 ? altura(b) : h);
    if (topo - y > 1.05 || y - topo > 1.05) return undefined;
    const cima = b.above();
    return cima && altura(cima) === 0 ? topo : undefined;
  }
  return undefined;
}

/** os pontos do chão onde a sarça rompe: para na parede, no muro alto e no barranco */
export function caminho(p: Player, dir: Vector3, alcance: number): Vector3[] {
  const dim = p.dimension;
  const de = p.location;
  const out: Vector3[] = [];
  // no ar (pulo), a linha sai do chão logo abaixo
  let y = de.y;
  for (let k = 0; k < 3 && degrau(dim, de, y) === undefined; k++) y -= 1;
  let antes: Vector3 = { x: de.x, y: degrau(dim, de, y) ?? de.y, z: de.z };
  for (const base of SARCA.passos) {
    const d = (base * alcance) / SARCA.passos[SARCA.passos.length - 1]; // a lua crescente estica a linha
    const q = add(de, mul(dir, d));
    const chao = degrau(dim, q, antes.y);
    if (chao === undefined) break;
    const ponto = { x: q.x, y: chao, z: q.z };
    // parede fina entre uma touceira e a outra: o raio passa acima de um degrau
    const alto = Math.max(antes.y, chao) + 0.4;
    const a = { x: antes.x, y: alto, z: antes.z };
    const v = { x: ponto.x - antes.x, y: 0, z: ponto.z - antes.z };
    try {
      if (raioBloco(dim, a, v, Math.hypot(v.x, v.z), { includePassableBlocks: false, includeLiquidBlocks: false })) break;
    } catch {
      break;
    }
    out.push(ponto);
    antes = ponto;
  }
  return out;
}

/** o espinho vale inteiro: entra quando o alvo não está no meio segundo de outro golpe (o tiro da Centelha) e
 * guarda o seu, para o próximo tiro esperar em vez de sumir */
function entrega(p: Player, e: Entity, dano: number, desde: number) {
  if (!p.isValid || !alive(e) || !living(e)) return;
  const falta = (golpeEm.get(e.id) ?? -99) + JANELA_GOLPE - now();
  if (falta > 0 && now() - desde < SARCA.espera) return void system.runTimeout(() => entrega(p, e, dano, desde), falta);
  if (!dealDamage(e, dano, p, "magic", "fisico")) return;
  if (janelaGuardada.size > 300) janelaGuardada.clear();
  janelaGuardada.set(e.id, now() + JANELA_GOLPE);
  semEmpurrao(e);
  efeitoHostil(e, "slowness", SARCA.lento, { amplifier: forte(e) ? 0 : 1, showParticles: false });
}

function solta(p: Player, dano: number): boolean {
  const dim = p.dimension;
  const a = aimDir(p);
  const l = Math.hypot(a.x, a.z);
  const v = p.getViewDirection();
  const lv = Math.hypot(v.x, v.z) || 1;
  const dir = l > 0.05 ? { x: a.x / l, y: 0, z: a.z / l } : { x: v.x / lv, y: 0, z: v.z / lv };
  const alcance = larga(p, SARCA_ID, SARCA.passos[SARCA.passos.length - 1]);
  const pontos = caminho(p, dir, alcance);
  if (!pontos.length) {
    p.onScreenDisplay.setActionBar("§7A sarça não acha chão aí.");
    return false;
  }
  const pegos = new Set<string>();
  let antes: Vector3 = { x: p.location.x, y: pontos[0].y, z: p.location.z };
  pontos.forEach((q, i) => {
    const de = antes;
    antes = q;
    system.runTimeout(() => {
      if (!p.isValid || p.dimension.id !== dim.id) return;
      // uma torta para cada lado, para a linha não sair carimbada
      const g = (i % 2 ? 1 : -1) * (i ? 0.35 : 0.15);
      const rumo = { x: dir.x * Math.cos(g) - dir.z * Math.sin(g), y: 0, z: dir.x * Math.sin(g) + dir.z * Math.cos(g) };
      vfx(dim, "dr_espinhos", q, rumo, { tam: [0.9, 1.05, 0.95, 1.15, 1.05, 1.2][i] });
      const trecho = { x: q.x - de.x, y: 0, z: q.z - de.z };
      const n = Math.hypot(trecho.x, trecho.z) || 1;
      for (const e of enemiesAlong(dim, up({ ...de, y: q.y }, 0.6), mul(trecho, 1 / n), n, SARCA.largura, p)) {
        // morador e golem não são alvo daqui: a linha pega o que estiver em cima dela, sem escolher
        if (pegos.has(e.id) || morador(e) || Math.abs(e.location.y - q.y) > 1.3) continue;
        pegos.add(e.id);
        entrega(p, e, dano, now());
      }
      if (i % 2 === 0) sound(dim, "dig.grass", q, 0.9, 0.55);
      sound(dim, "block.sweet_berry_bush.hurt", q, 0.6, 0.6 + i * 0.05);
      lightAt(dim, up(q, 0.6), 7, 6);
    }, 1 + i * SARCA.cada);
  });
  sound(dim, "dig.wood", p.location, 0.8, 0.5);
  return true;
}

defineConjuracao(SARCA_ID, { gesto: "cast_forward", cor: [0.35, 0.55, 0.2, 1], som: "dig.grass", tom: 0.8 });
ABILITIES.set(SARCA_ID, {
  id: SARCA_ID,
  name: "Sarça",
  desc: "Use quando o inimigo vem de frente, sozinho ou em fila. Espinhos rompem o chão numa linha curta, ferem um pouco quem está em cima e atrasam o passo. Parede segura a sarça.",
  mp: 14,
  cd: 50,
  cast: (p) => {
    if (!solta(p, SKILLS[SARCA_ID].base * potencia() * overchargeMult(p).mult)) return false;
    afterSpell(p);
    return true;
  },
} as Ability);
