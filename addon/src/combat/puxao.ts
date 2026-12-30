/**
 * Puxão da foice (0.16.2), a exceção dentro do empurrão de peso.ts. O alvo comum vem um pouco na direção de quem golpeou e
 * para a quase 2 blocos: nunca passa pelo jogador nem entra nele. Anda em passos curtos, e cada passo confere parede no
 * caminho e chão embaixo, para não arrastar ninguém através de parede nem para dentro de buraco.
 * O golpe final não puxa: joga para o lado do corte (a lâmina termina à esquerda).
 */
import { Dimension, Entity, Player, system } from "@minecraft/server";
import { altura } from "../core/altura";
import { alive, basisFromYaw, log } from "../core/util";
import { podeMover } from "./pvp";

/** quanto cada golpe puxa, em blocos; o que não está aqui puxa como o leve */
export const PUXA: Record<string, number> = { c1: 1.7, c2: 1.9, dodge: 1.7, run: 1.9, heavy: 3.2, charged: 2.8 };
/** até quantos blocos além do alcance do golpe a foice puxa (sem ferir) */
export const ALEM = 2;
/**
 * distância (entre os centros, no plano) em que o puxão para. A 1,1 o inimigo chegava ao alcance do próprio soco, revidava na
 * hora e jogava o jogador 2 blocos para trás (medido em 29/12); a 1,8 ele fica na ponta da lâmina.
 */
export const PARA_A = 1.8;
const PASSO = 0.5;
/** força do golpe final, para o lado do corte */
const JOGA = 1.25;

/** 1 = alvo comum, 0,3 = mini-chefe, 0 = não sai do lugar */
export function leveza(e: Entity): number {
  try {
    if (e.matches({ families: ["fendas_boss"] }) || e.matches({ families: ["boss"] })) return 0;
    if (e.matches({ families: ["fendas_miniboss"] })) return 0.3;
  } catch {}
  return 1;
}

const celula = (dim: Dimension, x: number, y: number, z: number) => dim.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) });

/** onde o corpo ficaria em (x, z): a altura dos pés, ou undefined se há parede ali ou falta chão */
function apoio(dim: Dimension, x: number, y: number, z: number): number | undefined {
  // chão: o bloco dos pés (laje, degrau) ou até um bloco abaixo
  let chao: number | undefined;
  for (const k of [0, -1]) {
    const b = celula(dim, x, y + k + 0.05, z);
    if (!b) return undefined;
    if (b.isLiquid) return undefined;
    const h = altura(b);
    if (h > 0) {
      chao = b.location.y + h;
      break;
    }
  }
  if (chao === undefined || chao > y + 0.6 || chao < y - 1.05) return undefined;
  const pes = Math.max(chao, y);
  // o corpo tem largura: os quatro cantos livres, dos pés à cabeça
  for (const [dx, dz] of [[0.3, 0.3], [0.3, -0.3], [-0.3, 0.3], [-0.3, -0.3]])
    for (const alto of [0.05, 1.05, 1.7]) {
      const b = celula(dim, x + dx, pes + alto, z + dz);
      if (!b) return undefined;
      if (b.location.y + altura(b) > pes + alto) return undefined;
    }
  return pes;
}

/** um passo do puxão; false = acabou (chegou, parede ou buraco) */
function passo(p: Player, e: Entity, falta: number, maior = PASSO): number {
  const dx = p.location.x - e.location.x, dz = p.location.z - e.location.z;
  const d = Math.hypot(dx, dz);
  const anda = Math.min(maior, falta, d - PARA_A);
  if (anda < 0.05 || Math.abs(p.location.y - e.location.y) > 2.5) return 0;
  const q = { x: e.location.x + (dx / d) * anda, y: e.location.y, z: e.location.z + (dz / d) * anda };
  const y = apoio(e.dimension, q.x, q.y, q.z);
  if (y === undefined) return 0;
  return e.tryTeleport({ x: q.x, y, z: q.z }, { checkForBlocks: true }) ? anda : 0;
}

function puxa(p: Player, e: Entity, blocos: number, maior = PASSO) {
  if (e.typeId === "minecraft:player") {
    // jogador não é teleportado (a câmera dele saltaria): um tranco curto, sem passar do ponto
    const dx = p.location.x - e.location.x, dz = p.location.z - e.location.z, d = Math.hypot(dx, dz);
    const f = Math.min(blocos, d - PARA_A) * 0.3;
    if (f > 0.05) e.applyKnockback({ x: (dx / d) * f, z: (dz / d) * f }, 0.05);
    return;
  }
  let falta = blocos;
  const anda = () => {
    try {
      if (!alive(e) || !p.isValid || e.dimension.id !== p.dimension.id) return;
      const foi = passo(p, e, falta, maior);
      if (!foi) return;
      falta -= foi;
      e.clearVelocity();
      if (falta > 0.05) system.run(anda);
    } catch (err) {
      log("puxão falhou", e.typeId, String(err));
    }
  };
  anda();
}

/** puxa `e` até perto de `p` (arpão a vapor), sem atravessar parede nem cair em buraco; jogador leva só o tranco do PvP */
export function puxaAte(p: Player, e: Entity, blocos: number) {
  if (alive(e) && podeMover(e)) puxa(p, e, blocos, 0.9);
}

/** um inimigo puxa o jogador (âncora do Capitão da Maré): só até onde há chão e não há parede, num tranco que não mexe na
 *  câmera; devolve quantos blocos ele pediu */
export function puxaJogador(e: Entity, p: Player, blocos: number): number {
  const dx = e.location.x - p.location.x, dz = e.location.z - p.location.z, d = Math.hypot(dx, dz);
  const max = Math.min(blocos, d - PARA_A);
  if (max < 0.3) return 0;
  let livre = 0;
  let y = p.location.y;
  while (livre < max) {
    const a = Math.min(max, livre + PASSO);
    const q = apoio(p.dimension, p.location.x + (dx / d) * a, y, p.location.z + (dz / d) * a);
    if (q === undefined) break;
    y = q;
    livre = a;
  }
  if (livre < 0.3) return 0;
  p.applyKnockback({ x: (dx / d) * livre * 0.3, z: (dz / d) * livre * 0.3 }, 0.05);
  return livre;
}

/** o que o golpe `act` da foice faz com o corpo de `alvo`, depois de `espera` ticks de parada */
export function arrasta(p: Player, alvo: Entity, act: string, espera: number, fator = 1) {
  // estacas, velas e outros objetos (família inanimate) a foice não arrasta
  if (!alive(alvo) || !podeMover(alvo) || alvo.matches({ families: ["inanimate"] })) return;
  const g = act.slice(act.indexOf("_") + 1);
  const k = leveza(alvo);
  // o dano do jogo empurra no tick seguinte: a foice nunca empurra assim, chefe incluído
  const para = () => alive(alvo) && alvo.typeId !== "minecraft:player" && alvo.clearVelocity();
  para();
  system.run(para);
  if (!k) return;
  system.runTimeout(() => {
    if (!alive(alvo) || !p.isValid) return;
    try {
      // o puxão dobrou na 0.16.3 só para inimigo comum: mini-chefe continua quase parado
      if (g !== "fin") return puxa(p, alvo, (PUXA[g] ?? PUXA.c1) * (k < 1 ? k * 0.45 : k) * fator);
      const { fwd, right } = basisFromYaw(p.getRotation().y);
      const x = -right.x * 0.95 + fwd.x * 0.3, z = -right.z * 0.95 + fwd.z * 0.3;
      alvo.applyKnockback({ x: x * JOGA * k, z: z * JOGA * k }, 0.3 * Math.min(1, k + 0.3));
    } catch (e) {
      log("puxão falhou", alvo.typeId, String(e));
    }
  }, Math.max(1, espera));
}
