/**
 * XP de luta (0.15.51). Só ganha quem participou: feriu, ou lançou magia perto de uma luta em andamento, há pouco.
 * Inimigo muito abaixo rende quase nada, quem está bem abaixo do grupo ganha mais, e há freio para gerador, para matar
 * sem parar no mesmo ponto e para repetir o mesmo chefe. Tudo em memória, com limite de tamanho, apagado ao sair.
 * Teste: fendas:simnivel
 */
import { BlockVolume, Entity, EntityInitializationCause, Player, Vector3, world } from "@minecraft/server";
import { getData } from "../core/data";
import { donoDoGolpe, distXZ, log, msg, now } from "../core/util";
import { aoSoltar } from "../magia/ajustes";
import { DISSIDENTES } from "../world/dissidentes_dados";
import { addXp } from "./state";

export const XP = {
  /** quanto tempo um golpe ou apoio conta, em inimigo comum e em chefe (10 min: quem caiu cedo na luta também lutou) */
  janela: 400,
  janelaChefe: 12000,
  /** magia lançada a até isto de uma luta em andamento é apoio */
  apoio: 24,
  alcance: 48,
  /** parte de quem lutou mas não deu o golpe final */
  grupo: 0.7,
  /** níveis acima do inimigo sem perda, e o mínimo que sobra */
  folga: 5,
  piso: 0.03,
  gerador: 0.15,
  /** mortes no mesmo ponto antes de render menos, onde chega ao mínimo, e o tempo para esquecer uma */
  ponto: { raio: 24, livres: 30, fim: 50, volta: 300, min: 0.1, guarda: 6 },
  chefe: { volta: 24000, passo: 0.3, min: 0.25 },
  inimigos: 200,
};
export const GERADOR = "fendas:gerador";
/** trocáveis nos testes */
export const xpMundo = { agora: (): number => now(), jogadores: (): Player[] => world.getAllPlayers() };

/** nível de referência dos chefes e dos fortes; o resto sai da vida, do dano e da região */
export const NIVEL_CHEFE: Record<string, number> = {
  reitor: 18, ator: 16, irma_hag: 18, irma_hag_brejo: 18, irma_triste: 18, irma_majestosa: 18, cleriga_corrompida: 15, devorador_selva: 18,
  experimento: 16, capitao_bandido: 12, guardiao_gelo: 16, rei_sitiado: 20, mago_brasa: 12, mago_geada: 14, matriarca_ninho: 22,
  vagoneta_devoradora: 20, rainha_mel_cristal: 24, zefira: 25,
  "minecraft:ender_dragon": 30, "minecraft:wither": 28, "minecraft:warden": 30, "minecraft:elder_guardian": 20,
};
/** quanto cada dimensão soma ao nível calculado */
const REGIAO: Record<string, number> = { "fendas:arquipelago": 8, "fendas:expedicoes": 4, "minecraft:nether": 8, "minecraft:the_end": 12 };
/** as três Irmãs são o mesmo chefe para a repetição */
const comoChefe = (kind: string) => (kind.startsWith("irma_") ? "tres_irmas" : kind);
export const ehChefe = (kind: string) => kind in NIVEL_CHEFE;

export function nivelDoInimigo(e: Entity, kind: string): number {
  const fixo = NIVEL_CHEFE[kind] ?? NIVEL_CHEFE[e.typeId];
  if (fixo) return fixo;
  const hpmul = e.getDynamicProperty("fendas:hpmul");
  const dmgmul = e.getDynamicProperty("fendas:dmgmul");
  const vida = (e.getComponent("minecraft:health")?.effectiveMax ?? 20) * (typeof hpmul === "number" ? hpmul : 1);
  const dano = (DISSIDENTES[kind]?.dmg ?? 4) * (typeof dmgmul === "number" ? dmgmul : 1);
  return Math.max(1, Math.min(30, Math.round(1 + vida / 16 + dano / 3)) + (REGIAO[e.dimension.id] ?? 0));
}
/** 1 até 5 níveis acima do inimigo; 10 acima, metade; 20 acima, um décimo; nunca abaixo do piso */
export function fatorNivel(lvl: number, inimigo: number): number {
  const d = lvl - inimigo - XP.folga;
  return d <= 0 ? 1 : Math.max(XP.piso, 1 / (1 + (d / 5) ** 2));
}
/** quem está 5 níveis ou mais abaixo do maior do grupo ganha extra, até o dobro */
export const fatorAlcance = (lvl: number, maior: number) => 1 + Math.max(0, Math.min(1, (maior - lvl - 4) / 8));

// ---------------- quem lutou ----------------
/** inimigo -> jogador -> último golpe ou apoio */
const lutas = new Map<string, { e: Entity; t: number; quem: Map<string, number> }>();
/** jogador -> último golpe ou apoio em qualquer luta (chefes e expedições) */
const ativo = new Map<string, number>();

export function participa(id: string, inimigo: Entity) {
  let L = lutas.get(inimigo.id);
  if (!L) {
    if (lutas.size >= XP.inimigos) lutas.delete(lutas.keys().next().value!);
    lutas.set(inimigo.id, (L = { e: inimigo, t: 0, quem: new Map() }));
  }
  const t = xpMundo.agora();
  L.t = t;
  L.quem.set(id, t);
  ativo.set(id, t);
}
/** os últimos chefes que caíram: a ordem entre quem paga a XP e quem entrega o prêmio não é garantida */
const caidos = new Map<string, Set<string>>();
/** quem feriu ou apoiou contra este inimigo, também logo depois da morte dele */
export const quemLutou = (inimigo: string): Set<string> => new Set(lutas.get(inimigo)?.quem.keys() ?? caidos.get(inimigo) ?? []);
export const lutou = (p: Player, janela = XP.janelaChefe) => xpMundo.agora() - (ativo.get(p.id) ?? -1e9) <= janela;

export const jogadorDe = donoDoGolpe;
/** um golpe em inimigo conta para quem o deu; apanhar ou bater em bicho manso não conta */
export function feriu(alvo: Entity, autor: Entity | undefined, dano: number) {
  if (dano <= 0 || !alvo.isValid || alvo.typeId === "minecraft:player") return;
  const id = jogadorDe(autor);
  if (id && (alvo.typeId.startsWith("fendas:") || alvo.getDynamicProperty("fendas:kind") || alvo.matches({ families: ["monster"] }))) participa(id, alvo);
}
/** magia lançada perto de uma luta em andamento: cura, proteção ou reforço também é lutar */
export function apoiou(p: Player) {
  for (const L of lutas.values()) {
    if (xpMundo.agora() - L.t > XP.janela || !L.e.isValid || L.e.dimension.id !== p.dimension.id) continue;
    if (distXZ(L.e.location, p.location) <= XP.apoio) {
      // o apoio não renova a luta: sem golpes, ela esfria
      L.quem.set(p.id, xpMundo.agora());
      ativo.set(p.id, xpMundo.agora());
    }
  }
}

// ---------------- freios ----------------
interface Ponto {
  dim: string;
  x: number;
  z: number;
  n: number;
  t: number;
  avisado?: boolean;
}
const pontos = new Map<string, Ponto[]>();
const chefes = new Map<string, Map<string, { n: number; t: number }>>();

/** conta uma morte no ponto e diz quanto ela rende */
export function freioDoPonto(p: Player, dim: string, loc: Vector3): number {
  if (dim === "fendas:expedicoes") return 1; // masmorra é gerada uma vez e acaba
  const C = XP.ponto;
  const t = xpMundo.agora();
  let lista = pontos.get(p.id);
  if (!lista) pontos.set(p.id, (lista = []));
  let q = lista.find((s) => s.dim === dim && Math.hypot(s.x - loc.x, s.z - loc.z) <= C.raio);
  if (!q) {
    lista.push((q = { dim, x: loc.x, z: loc.z, n: 0, t }));
    if (lista.length > C.guarda) lista.splice(lista.indexOf(lista.reduce((a, b) => (a.t <= b.t ? a : b))), 1);
  }
  q.n = Math.max(0, q.n - (t - q.t) / C.volta) + 1;
  q.t = t;
  if (q.n <= C.livres) {
    q.avisado = false;
    return 1;
  }
  const f = Math.max(C.min, 1 - ((q.n - C.livres) / (C.fim - C.livres)) * (1 - C.min));
  if (f <= 0.25 && !q.avisado) {
    q.avisado = true;
    msg(p, "§7Este lugar quase não rende mais experiência. Siga adiante.");
  }
  return f;
}
/** conta uma vitória sobre o chefe e diz quanto ela rende */
export function freioDoChefe(p: Player, kind: string): number {
  const C = XP.chefe;
  const t = xpMundo.agora();
  let m = chefes.get(p.id);
  if (!m) chefes.set(p.id, (m = new Map()));
  const k = comoChefe(kind);
  const a = m.get(k);
  const n = a ? Math.max(0, a.n - (t - a.t) / C.volta) : 0;
  m.set(k, { n: n + 1, t });
  return Math.max(C.min, 1 - C.passo * n);
}
export function esquece(id: string) {
  ativo.delete(id);
  pontos.delete(id);
  chefes.delete(id);
  for (const L of lutas.values()) L.quem.delete(id);
}

// ---------------- entrega ----------------
const maiorNivel = (ps: Player[]) => ps.reduce((m, p) => Math.max(m, getData(p).lvl), 1);
const paga = (p: Player, valor: number, motivo = "") => addXp(p, Math.max(1, Math.round(valor)), motivo);

/** XP de um inimigo que caiu; `matador` pode faltar (queda, fogo): quem lutou recebe do mesmo jeito */
export function xpDaMorte(morto: Entity, matador: Player | undefined, kind: string, base: number) {
  const L = lutas.get(morto.id);
  if (L && ehChefe(kind)) {
    caidos.set(morto.id, new Set(L.quem.keys()));
    if (caidos.size > 8) caidos.delete(caidos.keys().next().value!);
  }
  lutas.delete(morto.id);
  if (base <= 0) return;
  const dim = morto.dimension;
  const loc = morto.location;
  const nivel = nivelDoInimigo(morto, kind);
  const chefe = ehChefe(kind);
  const janela = chefe ? XP.janelaChefe : XP.janela;
  const gente = xpMundo.jogadores().filter((p) => {
    if (!p.isValid) return false;
    const t = L?.quem.get(p.id);
    const lutouAqui = t !== undefined && xpMundo.agora() - t <= janela;
    // chefe: quem lutou recebe onde estiver, porque pode ter caído e renascido longe
    if (chefe && lutouAqui) return true;
    if (p.dimension.id !== dim.id) return false;
    if (p.id === matador?.id) return true;
    return lutouAqui && distXZ(p.location, loc) <= XP.alcance;
  });
  const maior = maiorNivel(gente);
  const gerado = !!morto.getDynamicProperty(GERADOR);
  for (const p of gente) {
    const lvl = getData(p).lvl;
    let m = fatorNivel(lvl, nivel) * fatorAlcance(lvl, maior) * (p.id === matador?.id || gente.length === 1 ? 1 : XP.grupo);
    if (gerado) m *= XP.gerador;
    m *= chefe ? freioDoChefe(p, kind) : freioDoPonto(p, dim.id, loc);
    paga(p, base * m);
  }
}
/** prêmio dos chefes com luta própria; `gente` é quem a luta contou */
export function xpDeChefe(gente: Player[], kind: string, base: number, motivo: string) {
  const lutaram = gente.filter((p) => p.isValid && lutou(p));
  const maior = maiorNivel(lutaram);
  for (const p of lutaram) {
    const lvl = getData(p).lvl;
    paga(p, base * fatorNivel(lvl, NIVEL_CHEFE[kind] ?? 18) * fatorAlcance(lvl, maior) * freioDoChefe(p, kind), motivo);
  }
}

/** nascido de gerador: marca na hora, porque depois ele sai andando */
export function marcaGerador(e: Entity, causa: string) {
  try {
    if (causa !== EntityInitializationCause.Spawned || !e.isValid || e.typeId.startsWith("fendas:") || !e.matches({ families: ["monster"] })) return;
    const c = e.location;
    const volta = new BlockVolume({ x: c.x - 4, y: c.y - 2, z: c.z - 4 }, { x: c.x + 4, y: c.y + 2, z: c.z + 4 });
    if (e.dimension.containsBlock(volta, { includeTypes: ["minecraft:mob_spawner"] }, true)) e.setDynamicProperty(GERADOR, true);
  } catch (x) {
    log("xp: gerador", String(x));
  }
}

export function startXp() {
  world.afterEvents.entityHurt.subscribe((ev) => feriu(ev.hurtEntity, ev.damageSource.damagingEntity, ev.damage));
  aoSoltar.push(apoiou);
  world.afterEvents.entitySpawn.subscribe((ev) => marcaGerador(ev.entity, ev.cause));
  world.afterEvents.playerLeave.subscribe((ev) => esquece(ev.playerId));
}

export const xpTeste = { lutas, ativo, pontos, chefes };
