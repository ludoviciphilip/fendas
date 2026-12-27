/**
 * /fendas:teste → Comparar brilho: cada peça da amostra em três versões lado a lado, com A, B e C por cima: como era,
 * só com o MER novo (Vibrant Visuals) e com MER e alpha novos. Os manequins (fendas:brilho_<peça>_a/_b/_c, gerados por
 * scripts/brilho.py) não têm IA, física nem dano. Nenhum bloco muda. Somem pelo botão, depois de 5 minutos, quando quem
 * pediu sai, e qualquer sobra de antes de um reinício sai ao carregar.
 */
import { Entity, Player, system, world } from "@minecraft/server";
import { log, msg } from "../core/util";

/** nome, o que é cada letra (igual à ORDEM do brilho.py: v antes, m só MER, n MER e alpha) e a distância entre elas */
export const PECAS: Record<string, [string, string, number]> = {
  cleriga: ["Clériga", "vnm", 2],
  experimento: ["Experimento", "nvm", 2],
  forjado: ["Morador forjado", "mvn", 1.5],
  guardiao: ["Guardião de gelo", "nmv", 3.2],
  cajado: ["Cajado erudito", "vmn", 1.4],
  armadura: ["Armadura Sol Morto", "mnv", 1.7],
  nova: ["Magia: nova", "nvm", 2.3],
  raio: ["Magia: raio", "vnm", 1.4],
};
export const LETRAS = ["a", "b", "c"] as const;
export const DURA = 6000;
const FAMILIA = "fendas_brilho";
const VERSAO: Record<string, string> = { v: "como era", m: "só Vibrant", n: "Vibrant e alpha" };

const postos = new Map<string, { ids: Entity[]; some: number }>();
const vivos = new Set<string>();

export function tiraBrilho(dono: string): number {
  const g = postos.get(dono);
  if (!g) return 0;
  postos.delete(dono);
  system.clearRun(g.some);
  let n = 0;
  for (const e of g.ids) {
    // o que estiver num pedaço descarregado sai pela varredura quando voltar
    vivos.delete(e.id);
    if (e.isValid) (e.remove(), n++);
  }
  return n;
}

/** todas em roda, ou só uma peça logo à frente */
export function poeBrilho(p: Player, so?: string, dura = DURA): Entity[] {
  tiraBrilho(p.id);
  const nomes = so ? [so] : Object.keys(PECAS);
  const guinada = (p.getRotation().y * Math.PI) / 180;
  const o = { x: p.location.x, y: p.location.y, z: p.location.z };
  const ids: Entity[] = [];
  nomes.forEach((peca, i) => {
    const [nome, , passo] = PECAS[peca];
    const g = guinada + (i * 2 * Math.PI) / nomes.length;
    const longe = so ? 2.5 + passo : 12;
    LETRAS.forEach((letra, j) => {
      const lado = (j - 1) * passo;
      // frente = (-sin, cos); a direita de quem olha = (-cos, -sin)
      const q = {
        x: o.x - Math.sin(g) * longe - Math.cos(g) * lado,
        y: o.y,
        z: o.z + Math.cos(g) * longe - Math.sin(g) * lado,
      };
      try {
        const e = p.dimension.spawnEntity(`fendas:brilho_${peca}_${letra}` as never, q);
        vivos.add(e.id);
        ids.push(e);
        e.nameTag = `§7${nome}\n§e§l${letra.toUpperCase()}`;
        e.teleport(q, { rotation: { x: 0, y: (Math.atan2(q.x - o.x, -(q.z - o.z)) * 180) / Math.PI } });
      } catch (err) {
        log("brilho: não coloquei", peca, letra, String(err));
      }
    });
  });
  const dono = p.id;
  postos.set(dono, { ids, some: system.runTimeout(() => void tiraBrilho(dono), dura) });
  return ids;
}

export function chaveBrilho(so?: string): string[] {
  return (so ? [so] : Object.keys(PECAS)).map((k) => `§e${PECAS[k][0]}§r §7${[...PECAS[k][1]].map((v, j) => `${LETRAS[j].toUpperCase()} ${VERSAO[v]}`).join(", ")}`);
}

export function mostraBrilho(p: Player, so?: string) {
  const n = poeBrilho(p, so).length;
  if (n < (so ? 1 : Object.keys(PECAS).length) * LETRAS.length) return msg(p, "§cNem tudo apareceu. Tente num lugar aberto.");
  msg(p, "§aColocado. §7Olhe de noite, num lugar escuro e sem luz na mão. Em cada peça: quais letras acendem, e qual está melhor? Somem sozinhos em 5 minutos.");
}

export function recolheBrilho(p: Player) {
  msg(p, tiraBrilho(p.id) ? "§aTirado." : "§7Não havia comparação sua posta.");
  for (const l of chaveBrilho()) msg(p, l);
}

/** sobra de um reinício ou de um pedaço que estava descarregado: ninguém a colocou nesta sessão */
export function varreBrilho(): number {
  let n = 0;
  for (const d of ["overworld", "nether", "the_end"])
    for (const e of world.getDimension(d).getEntities({ families: [FAMILIA] }))
      if (!vivos.has(e.id)) (e.remove(), n++);
  return n;
}
/** o teste esquece o que colocou, como depois de um reinício */
export function esqueceBrilho() {
  for (const g of postos.values()) system.clearRun(g.some);
  postos.clear();
  vivos.clear();
}

world.afterEvents.entityLoad.subscribe(({ entity }) => {
  if (entity.isValid && entity.typeId.startsWith("fendas:brilho_") && !vivos.has(entity.id)) entity.remove();
});
world.afterEvents.worldLoad.subscribe(() => void system.run(() => varreBrilho()));
world.afterEvents.playerLeave.subscribe(({ playerId }) => void tiraBrilho(playerId));
