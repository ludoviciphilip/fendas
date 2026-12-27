// Atmosfera por partícula da casa alquímica e do círculo druida (scripts/gen_alq_luz.py), só para quem está perto:
// poucos pontos fortes de luz, a fumaça e a espuma da casa, e as quatro estações da árvore. Os tempos são em chamadas
// de 0,5 s (`volta`).
import { MolangVariableMap, Player, Vector3, system, world } from "@minecraft/server";
import { ILUMINA, PecaDeLuz, forcaDaLuz, iluminaPara } from "./luz";

/** distâncias no plano: além delas nada é desenhado */
export const PERTO = { luz: 64, ar: 48 };
/** partículas vivas ao mesmo tempo por jogador, no máximo (Switch 2, cinco pessoas) */
export const TETO = 32;

type RGB = [number, number, number];
export interface Cena {
  /** pontos de fumaça e a cor de cada um */
  fumaca: { em: Vector3; cor: RGB }[];
  espuma: Vector3[];
  /** sob a copa de cada estação */
  estacoes?: { primavera: Vector3; verao: Vector3; outono: Vector3; inverno: Vector3 };
  /** halos de pé e poças de luz no chão */
  luzes: { em: Vector3; cor: RGB; raio: number; alfa: number; chao?: true }[];
}

export const pecasDaCena = (c: Cena): PecaDeLuz[] =>
  c.luzes.map((l) => ({ id: l.chao ? "fendas:alq_poca" : "fendas:alq_halo", em: l.em, alcance: PERTO.luz, alfa: l.alfa, vars: { rx: l.raio, rz: l.raio, r: l.cor[0], g: l.cor[1], b: l.cor[2] } }));

/** halo de pé visto de perto vira uma mancha na tela, cortada reta pela parede ou pelo teto: some a um raio e um bloco
 * do centro e só volta inteiro a três raios. A poça no chão não muda. Vale a cada renovação (2 s). */
export function deLonge(pecas: PecaDeLuz[], olho: Vector3): PecaDeLuz[] {
  return pecas.map((q) => {
    if (q.id !== "fendas:alq_halo") return q;
    const some = q.vars.rx + 1;
    const d = Math.hypot(olho.x - q.em.x, olho.y - q.em.y, olho.z - q.em.z);
    return { ...q, alfa: q.alfa * Math.max(0, Math.min(1, (d - some) / (q.vars.rx * 3 - some))) };
  });
}

function solta(p: Player, id: string, em: Vector3, cor: RGB) {
  const m = new MolangVariableMap();
  m.setFloat("variable.r", cor[0]);
  m.setFloat("variable.g", cor[1]);
  m.setFloat("variable.b", cor[2]);
  try {
    p.spawnParticle(id, em, m);
  } catch {}
}

/** as estações: partícula, cor, quantas por pedido e quanto vivem (segundos), iguais às do gerador */
const ESTACOES = [
  { onde: "primavera", id: "fendas:alq_petala", cor: [1, 0.68, 0.84] as RGB, n: 2, vida: 4.5 },
  { onde: "outono", id: "fendas:alq_folha", cor: [0.95, 0.52, 0.14] as RGB, n: 2, vida: 4.5 },
  { onde: "inverno", id: "fendas:alq_neve", cor: [0.95, 0.98, 1] as RGB, n: 2, vida: 4.5 },
] as const;

/** desenha para um jogador; devolve partículas x segundos pedidos (dividido pelo tempo dá as vivas, em média) */
export function efeitos(p: Player, centro: Vector3, c: Cena, volta: number): number {
  const longe = Math.hypot(p.location.x - centro.x, p.location.z - centro.z);
  if (longe > PERTO.luz) return 0;
  let n = 0;
  if (volta % (ILUMINA.passo / 10) === 0) {
    const forca = forcaDaLuz(world.getTimeOfDay(), world.getDynamicProperty("fendas:clima") === true, system.currentTick);
    n += iluminaPara(p, deLonge(pecasDaCena(c), p.getHeadLocation()), forca) * ILUMINA.vida;
  }
  if (longe > PERTO.ar) return n;
  // fumaça: uma baforada por boca a cada segundo
  if (volta % 2 === 0)
    for (const f of c.fumaca) {
      solta(p, "fendas:alq_fumaca", f.em, f.cor);
      n += 3.2;
    }
  // espuma ao pé da queda e da roda
  if (volta % 2 === 1)
    for (const em of c.espuma) {
      solta(p, "fendas:alq_espuma", em, [0.92, 0.97, 1]);
      n += 3 * 0.9;
    }
  const E = c.estacoes;
  if (!E) return n;
  // uma estação por vez, a cada segundo: cada copa solta as suas a cada três
  if (volta % 2 === 0) {
    const e = ESTACOES[(volta / 2) % ESTACOES.length];
    solta(p, e.id, E[e.onde], e.cor);
    solta(p, e.id, { x: E[e.onde].x, y: E[e.onde].y - 3, z: E[e.onde].z }, e.cor);
    n += 2 * e.n * e.vida;
  }
  // vaga-lumes sob a copa do verão, só de noite
  const hora = world.getTimeOfDay();
  if (volta % 2 === 1 && hora > 12500 && hora < 23000) {
    // um de cada vez, ora junto à copa, ora mais para a clareira
    const perto = volta % 4 === 1;
    solta(p, "fendas:alq_vagalume", { x: E.verao.x - (perto ? 0 : 10), y: E.verao.y - (perto ? 6 : 10), z: E.verao.z - (perto ? 4 : 2) }, [0.85, 1, 0.4]);
    n += 4;
  }
  return n;
}
