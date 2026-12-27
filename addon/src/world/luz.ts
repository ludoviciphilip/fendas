/** Luz por partículas (nasceu na Abadia): pares que se cruzam, orientadas no mundo, por jogador e por distância. */
import { MolangVariableMap, Player, Vector3, system } from "@minecraft/server";

/** partículas só de quem está perto (scripts/gen_abadia_luz.py, gen_casas_luz.py).
 * Cada peça tem duas partículas vivas, que se cruzam: a soma das duas não muda, então não pisca. */
export const ILUMINA = {
  /** ticks entre renovações (múltiplo de 10) e vida em segundos: o dobro */
  passo: 40,
  vida: 4,
  /** distância no plano até a peça, em blocos */
  nave: 64,
  ponte: 80,
  sino: 190,
  dia: 0.35,
  chuva: 1.25,
  /** respiração lenta: quanto e em quantos ticks */
  onda: 0.08,
  periodo: 900,
};
/** força da luz agora: cheia à noite, discreta de dia, um pouco mais na chuva */
export function forcaDaLuz(hora: number, chuva: boolean, tick: number): number {
  const entre = (a: number, b: number) => Math.max(0, Math.min(1, (hora - a) / (b - a)));
  // 0 = nascer do sol; a noite entra no poente e sai antes do sol nascer
  const noite = entre(12000, 13500) * (1 - entre(23000, 24000));
  const base = ILUMINA.dia + (1 - ILUMINA.dia) * noite;
  return Math.min(1.2, base * (chuva ? ILUMINA.chuva : 1)) * (1 + ILUMINA.onda * Math.sin((tick / ILUMINA.periodo) * Math.PI * 2));
}
export interface PecaDeLuz {
  id: string;
  /** onde a peça está no mundo */
  em: Vector3;
  alcance: number;
  alfa: number;
  vars: Record<string, number>;
  /** halo: quanto vem na direção de quem olha, e a partir de que distância aparece */
  frente?: number;
  de?: number;
  /** o deslocamento segue a linha de visão inteira (altura junto, distância em 3D) e o tamanho encolhe na mesma medida: a luz
   * não sai do lugar na tela, vista de cima ou de longe. Sem isto, vale o empurrão só no plano (peças já aprovadas) */
  linha?: boolean;
  /** visível de longe: o emissor nasce nos olhos e o deslocamento (variable.ox/oy/oz) leva a luz até o lugar */
  longe?: boolean;
}
/** último pedido de cada construção a cada jogador, para o teto valer também entre vizinhas */
const pedidos = new Map<string, Map<string, { t: number; n: number }>>();
/** peças que as construções (menos `fora`) têm vivas agora para um jogador */
export function pecasEmUso(jogador: string, fora?: string): number {
  let n = 0;
  for (const [fonte, q] of pedidos.get(jogador) ?? []) if (fonte !== fora && system.currentTick - q.t <= ILUMINA.passo + 10) n += q.n;
  return n;
}
/** desenha para um jogador o que está ao alcance dele; devolve quantas partículas pediu.
 * `fonte`: quem pede (por padrão, o prefixo do id da peça: acad, abadia, casa, coven, alq) */
export function iluminaPara(p: Player, pecas: PecaDeLuz[], forca: number, fonte = pecas[0]?.id.split(/[:_]/)[1] ?? ""): number {
  let n = 0;
  const olho = p.getHeadLocation();
  for (const q of pecas) {
    const longe = Math.hypot(olho.x - q.em.x, olho.z - q.em.z);
    const reto = q.linha ? Math.hypot(longe, olho.y - q.em.y) : longe;
    if (longe > q.alcance || (q.de && reto < q.de)) continue;
    const vem = q.frente ? Math.min(q.linha ? 0.5 : Infinity, q.frente / reto) : 0;
    const em = { x: q.em.x + (olho.x - q.em.x) * vem, y: q.em.y + (q.linha ? (olho.y - q.em.y) * vem : 0), z: q.em.z + (olho.z - q.em.z) * vem };
    const m = new MolangVariableMap();
    for (const [k, v] of Object.entries(q.vars)) m.setFloat(`variable.${k}`, q.linha && (k === "rx" || k === "rz" || k === "meio" || k === "larg") ? v * (1 - vem) : v);
    m.setFloat("variable.alfa", q.alfa * forca);
    m.setFloat("variable.vida", ILUMINA.vida);
    // o sino se vê de longe: o emissor fica nos olhos (sempre carregado) e o deslocamento leva a luz até a torre
    const sino = q.longe || q.id === "fendas:abadia_sino";
    if (sino) {
      m.setFloat("variable.ox", em.x - olho.x);
      m.setFloat("variable.oy", em.y - olho.y);
      m.setFloat("variable.oz", em.z - olho.z);
    }
    try {
      p.spawnParticle(q.id, sino ? olho : em, m);
      n++;
    } catch {}
  }
  if (n) {
    let q = pedidos.get(p.id);
    if (!q) pedidos.set(p.id, (q = new Map()));
    q.set(fonte, { t: system.currentTick, n });
  }
  return n;
}
