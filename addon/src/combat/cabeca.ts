/**
 * Tiro na cabeça (0.16.9): onde fica a cabeça de cada criatura e se a linha do tiro passa por ela. Só tem cabeça quem está na
 * lista: bicho de quatro patas, gosma, inseto, construto sem rosto e afins não dão bônus.
 */
import { Entity, Vector3 } from "@minecraft/server";
import { ALTURA_MOD } from "./alturas";

/** [de, até] em fração da altura do desenho. Quem tem chifre, coroa ou arma passando da cabeça usa uma faixa mais baixa */
const PADRAO: [number, number] = [0.72, 1.02];
const FAIXAS: [string, [number, number]][] = [
  ["bandido_raso bandido_arqueiro arqueiro_partido cultista_iniciado fanatico_adaga desbotado_lamina desbotado_pranteadora atirador_quartzo quebra_jura_trapaceiro carcereiro_corrente carcereiro_escudo oco_sentinela servo_ossos sentinela sentinela_marmore andarilho desbotado_manto quebra_jura_casulo carcereiro_besteiro procissao_andarilho procissao_carregador mare_marujo mare_arpoador mare_casco", PADRAO],
  ["desbotado_lanceiro quebra_jura_arqueiro quebra_jura_enredadeira", [0.6, 0.86]],
  ["capitao_bandido carcereiro_diretor cleriga_corrompida rei_sitiado sem_volta_chifrudo procissao_guia procissao_lanterneiro mare_capitao", [0.62, 0.88]],
  // curvado (abutre) e braço da funda por cima (catapulta)
  ["sem_volta_abutre oco_catapulta", [0.6, 0.9]],
];
const MOD: Record<string, [number, number]> = {};
for (const [ids, f] of FAIXAS) for (const id of ids.split(" ")) MOD["fendas:" + id] = f;
/** magos, irmãs e reitor não entram em alturas.ts: altura aproximada do desenho */
const SEM_ALTURA: Record<string, number> = { "fendas:mago_brasa": 2, "fendas:mago_geada": 2, "fendas:irma_hag": 2, "fendas:irma_hag_brejo": 2, "fendas:irma_triste": 2, "fendas:irma_majestosa": 2.2, "fendas:reitor": 2.6, "fendas:ator": 3 };
const JOGO: Record<string, number> = Object.fromEntries(
  (
    [
      [["zombie", "husk", "drowned", "zombie_villager_v2", "zombie_villager", "villager", "villager_v2", "wandering_trader", "witch", "pillager", "vindicator", "evocation_illager", "piglin", "piglin_brute", "zombie_pigman", "skeleton", "stray", "bogged", "player"], 1.9],
      [["wither_skeleton"], 2.4],
      [["enderman"], 2.9],
      [["creeper"], 1.7],
    ] as [string[], number][]
  ).flatMap(([ids, h]) => ids.map((id) => ["minecraft:" + id, h]))
);

/** famílias da 0.16.10: a altura do contrato, até o gen_alturas.py medir o modelo (o que ele medir vale mais) */
const CONTRATO: Record<string, number> = Object.fromEntries(
  Object.entries({ desbotado_manto: 2.3, sem_volta_abutre: 2, quebra_jura_casulo: 2.3, carcereiro_besteiro: 2, oco_catapulta: 2.2, procissao_andarilho: 1.9, procissao_lanterneiro: 2, procissao_carregador: 2.3, procissao_guia: 2.5, mare_marujo: 1.9, mare_arpoador: 2, mare_casco: 2.3, mare_capitao: 2.5 }).map(([k, v]) => ["fendas:" + k, v]),
);
/** faixa da cabeça em blocos acima dos pés e meia largura dela; undefined = sem cabeça clara */
export function cabecaDe(e: Entity): { de: number; ate: number; meia: number } | undefined {
  try {
    const id = e.typeId;
    let alto = JOGO[id];
    let faixa: [number, number] = id === "minecraft:enderman" ? [0.8, 1.02] : PADRAO;
    if (alto === undefined) {
      const f = MOD[id] ?? (id in SEM_ALTURA ? PADRAO : undefined);
      if (!f) return undefined;
      faixa = f;
      alto = SEM_ALTURA[id] ?? ALTURA_MOD[id] ?? CONTRATO[id];
    }
    if (!alto) return undefined;
    if (e.getComponent("minecraft:is_baby")) alto *= 0.5;
    // jogador agachado encolhe
    if (id === "minecraft:player" && (e as unknown as { isSneaking: boolean }).isSneaking) alto -= 0.3;
    return { de: alto * faixa[0], ate: alto * faixa[1], meia: Math.max(0.3, alto * 0.15) };
  } catch {
    return undefined;
  }
}

/** a linha que sai de `de` no rumo `dir` atravessa a cabeça de `e`? */
export function cabecaNaLinha(e: Entity, de: Vector3, dir: Vector3): boolean {
  const c = cabecaDe(e);
  const plano = Math.hypot(dir.x, dir.z);
  if (!c || plano < 0.05) return false;
  const rx = e.location.x - de.x, rz = e.location.z - de.z;
  const t = (rx * dir.x + rz * dir.z) / (plano * plano);
  if (t <= 0) return false;
  if (Math.hypot(rx - dir.x * t, rz - dir.z * t) > c.meia) return false;
  const y = de.y + dir.y * t - e.location.y;
  return y >= c.de && y <= c.ate;
}
