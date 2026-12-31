/**
 * Faixas de dificuldade (0.13.28). Regra: o inimigo NÃO acompanha o nível do jogador; quem evolui sente a diferença.
 *   comum     vira banal      perigoso  luta séria que fica tranquila
 *   elite     quase impossível no começo, justo no nível 20      lendário  difícil sempre, melhor em grupo
 * Couraça: desconta um valor fixo de cada golpe. Dano baixo quase não passa, dano alto passa bem. Técnicas e magias furam metade,
 * e ela some enquanto a postura do alvo está quebrada.
 */
import { Entity, Player, system, world } from "@minecraft/server";
import { COL, RGBA, fx, living, now, playersNear, sound } from "../core/util";
import { DISSIDENTES } from "../world/dissidentes_dados";

export type Faixa = "comum" | "perigoso" | "elite" | "lendario";
export const FAIXAS: Record<Faixa, { couraca: number; dano: number; xp: number; cor: string }> = {
  comum: { couraca: 0, dano: 1, xp: 1, cor: "§f" },
  perigoso: { couraca: 2, dano: 1.2, xp: 1.8, cor: "§e" },
  elite: { couraca: 4, dano: 1.35, xp: 2.5, cor: "§c" },
  lendario: { couraca: 6, dano: 1.6, xp: 3, cor: "§5" },
};
/** faixa e vida de quem não é comum; a vida é a de verdade, não a do arquivo da entidade */
export const ALVOS: Record<string, [Faixa, number]> = {
  urso_musgo: ["perigoso", 75],
  sem_volta_chifrudo: ["perigoso", 90],
  carcereiro_escudo: ["perigoso", 65],
  carcereiro_diretor: ["perigoso", 85],
  quebra_jura_enredadeira: ["perigoso", 60],
  harpia_penhasco: ["perigoso", 65],
  guardia_favo: ["perigoso", 70],
  sentinela_marmore: ["perigoso", 75],
  escavador_automato: ["perigoso", 80],
  espectro_vento: ["perigoso", 60],
  capitao_bandido: ["elite", 340],
  cleriga_corrompida: ["elite", 280],
  guardiao_gelo: ["elite", 360],
  devorador_selva: ["elite", 360],
  oco_colosso: ["elite", 220],
  vagoneta_devoradora: ["elite", 200],
  matriarca_ninho: ["elite", 240],
  rainha_mel_cristal: ["elite", 280],
  rei_sitiado: ["lendario", 750],
  zefira: ["lendario", 420],
  mago_brasa: ["elite", 130],
  mago_geada: ["elite", 150],
  // as Três Irmãs: a vida para uma pessoa; o grupo cresce por boss/irmas.ts
  irma_hag: ["elite", 170],
  irma_hag_brejo: ["elite", 170],
  irma_triste: ["elite", 110],
  irma_majestosa: ["elite", 180],
  // para uma pessoa; o grupo cresce por boss/experimento.ts
  experimento: ["elite", 340],
  // o mais duro da magia, para uma pessoa; o grupo cresce por boss/reitor.ts
  reitor: ["elite", 900],
  // para uma pessoa; o grupo cresce por boss/ator.ts
  ator: ["elite", 750],
};
/** 0.16.10: os líderes das famílias; só entram com o modelo (sem ele o bicho não nasce). Vida do contrato x 1,25, como os vizinhos */
for (const [k, v] of Object.entries({ procissao_guia: ["perigoso", 105], mare_capitao: ["perigoso", 110] } as Record<string, [Faixa, number]>)) if (k in DISSIDENTES) ALVOS[k] = v;
export const faixaDoTipo = (kind: string): Faixa => ALVOS[kind]?.[0] ?? "comum";
/** propriedade de quem nasceu numa faixa acima da do seu tipo (o Verme que guarda a sala, world/dungeons.ts) */
export const FAIXA_PROPRIA = "fendas:faixa";
export function faixaDe(e: Entity): Faixa {
  const propria = e.getDynamicProperty(FAIXA_PROPRIA);
  if (typeof propria === "string" && propria in FAIXAS) return propria as Faixa;
  const k = e.getDynamicProperty("fendas:kind");
  return faixaDoTipo(typeof k === "string" ? k : e.typeId.replace("fendas:", ""));
}
/** elite, lendário ou Nomeado: não morre de execução nem congela inteiro */
export const ehForte = (e: Entity) => e.hasTag("fendas_nomeado") || ["elite", "lendario"].includes(faixaDe(e));

/** aplica faixa, vida e couraça a quem acabou de nascer */
export function vesteFaixa(e: Entity, kind: string, hpmul: number, dmgmul: number, couraca?: number) {
  const [faixa, vida] = ALVOS[kind] ?? ["comum", 0];
  const base = e.getComponent("minecraft:health")?.effectiveMax ?? 0;
  // comuns do Fendas: 40% a mais que no arquivo, para o personagem novo precisar de uns 3 golpes
  const comum = !vida && e.typeId.startsWith("fendas:") ? 1.4 : 1;
  e.setDynamicProperty("fendas:hpmul", hpmul * (vida && base ? vida / base : comum));
  e.setDynamicProperty("fendas:dmgmul", dmgmul * FAIXAS[faixa].dano);
  e.setDynamicProperty("fendas:couraca", couraca ?? FAIXAS[faixa].couraca);
  if (faixa === "elite" || faixa === "lendario") e.addTag("fendas_perigo");
}
export function couracaDe(e: Entity): number {
  const c = e.getDynamicProperty("fendas:couraca");
  return typeof c === "number" ? c : FAIXAS[faixaDe(e)].couraca;
}
/** quanto passa pela couraça; um quinto do golpe passa sempre */
export const passa = (dano: number, couraca: number) => Math.max(dano * 0.2, dano - couraca);

const avisado = new Map<string, number>();
/** a couraça segurou boa parte do golpe: faísca, som de metal e, de vez em quando, uma frase */
export function avisaCouraca(p: Player, e: Entity) {
  system.run(() => {
    if (!p.isValid || !living(e)) return;
    const c = { ...e.location, y: e.location.y + 1.1 };
    fx(e.dimension, "fendas:shards", c, { color: [0.72, 0.74, 0.8, 1], count: 7, speed: 4, size: 0.09 });
    sound(e.dimension, "random.anvil_land", c, 0.28, 1.9);
    const t = now();
    if (t < (avisado.get(p.id) ?? 0)) return;
    avisado.set(p.id, t + 160);
    try {
      p.onScreenDisplay.setActionBar("§7A couraça segurou o golpe. §fQuebre a postura dele ou volte mais forte.");
    } catch {}
  });
}

const AURA: Record<string, RGBA> = { elite: [0.95, 0.2, 0.16, 0.9], lendario: [0.62, 0.28, 1, 0.95] };
/** brasas subindo de elites e lendários: dá para reconhecer o perigo de longe */
export function startFaixas() {
  world.afterEvents.playerLeave.subscribe((ev) => avisado.delete(ev.playerId));
  system.runInterval(() => {
    for (const d of new Set(world.getAllPlayers().map((p) => p.dimension.id))) {
      const dim = world.getDimension(d);
      for (const e of dim.getEntities({ tags: ["fendas_perigo"] })) {
        try {
          if (!living(e) || !playersNear(dim, e.location, 56).length) continue;
          const f = faixaDe(e);
          const cor = AURA[f] ?? COL.sangue;
          fx(dim, "fendas:embers", { ...e.location, y: e.location.y + 0.6 }, { color: cor, count: f === "lendario" ? 9 : 6, radius: 0.9, size: 0.12 });
          fx(dim, "fendas:smoke", { ...e.location, y: e.location.y + 0.2 }, { color: [cor[0] * 0.25, cor[1] * 0.2, cor[2] * 0.25, 0.45], count: 2, radius: 0.8, size: 0.5, speed: 0.5 });
        } catch {}
      }
    }
  }, 12);
}
