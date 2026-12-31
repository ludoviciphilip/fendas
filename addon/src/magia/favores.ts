/**
 * Fases da lua (docs/MAGIA.md, 0.15.47): de noite, no mundo comum, um grupo de magias fica favorecido: 10% menos mana e
 * 10% mais duração ou alcance/largura. Dano direto não muda e ninguém fica mais fraco.
 * O desconto entra em `ajusteDe` (magia/ajustes.ts), o ponto só por onde passa o custo: conjuração, contínuas, por segundo
 * e canções. A duração e o alcance cada magia pede aqui, com `dura` e `larga`.
 * Magia nova: ponha o id na TABELA ou em SEM_LUA (fendas:simfavores falha se faltar).
 */
import { Player, system, world } from "@minecraft/server";
import { getData } from "../core/data";
import { isOverworld, msg } from "../core/util";
import { ajustes, alargaFoco } from "./ajustes";

export type Grupo = "cheia" | "minguante" | "nova" | "crescente";
/** o que a lua estica: alcance/largura, duração, ou só o desconto */
export type Efeito = "area" | "dura" | "mana";

/** `area` = alcance ou largura; `dura` = duração; `mana` = só o desconto (esticar daria dano ou é arriscado) */
export const TABELA: Record<Grupo, Record<Efeito, string>> = {
  cheia: {
    area: "luz julgamento fogo_juizo lanca_solar coluna_aurora ultimo_canto estrondo marcha_trovao canto_abrigo coro_hipnotico grande_final",
    dura: "escudo_fe espelho_luz farol bencao_forca bencao_amparo bencao_vigilia juramento_luz hino_guerra acalanto",
    mana: "punho_fe constelacao",
  },
  minguante: {
    area: "jato_dagua lanca_gelo jato_glacial mare",
    dura: "bolha chuva_mansa prisao_gelo trilha_gelo tempo_lento apressar",
    mana: "nuvem_estimacao retroceder",
  },
  nova: {
    area: "maldicao garra_sombra poco_sombra sudario_sombra dreno sentenca lamento",
    dura: "maldicao_peso maldicao_silencio maldicao_elo manto_sombra osso_guardiao ultimo_suspiro lua_viuva",
    mana: "sombra_desobediente sapo_brejo erguer_ossos",
  },
  crescente: {
    area: "sarca brasa labareda muralha_chamas meteoro rajada_fogo fogo_fatuo raio_saltador lanca_raios tempestade corrente_raios raizes_vivas dom_vida",
    dura: "bosque",
    mana: "florescer sementes_travessas",
  },
};
/** arcano, realidade, ilusão, transmutação, adivinhação, aprendiz e os poderes de povo */
export const SEM_LUA =
  "orbe teleporte explosao_arcana livro_faminto barreira_arcana veu_aprendiz ponte_mana mao_mana flutuar voar " +
  "miragens veu_esquecido pavor pele_pedra trocar_material arma_mudada fio_destino olho_distante ler_inimigo marca_destino " +
  "encanto_feerico laco_espinhos troca_justa roda_cogumelos promessa costurar_sombra muralha_vento prender_no_ar";

export const NOME_GRUPO: Record<Grupo, string> = {
  cheia: "luz, milagres e canções",
  minguante: "água, gelo e tempo",
  nova: "sombra, necromancia e maldições",
  crescente: "fogo, raio e vida",
};
const info = new Map<string, { grupo: Grupo; efeito: Efeito }>();
for (const [grupo, porEfeito] of Object.entries(TABELA))
  for (const [efeito, ids] of Object.entries(porEfeito))
    for (const id of ids.split(" ")) info.set(id, { grupo: grupo as Grupo, efeito: efeito as Efeito });
export const luaDaMagia = (id: string) => info.get(id);

export const LUA = { inicio: 13000, fim: 23000, desconto: 0.1, estica: 1.1, teto: 0.25 };
/** o que se lê do céu; os testes e o /fendas:teste trocam as funções (a Rainha da Lua usa o mesmo relógio) */
export const lua = {
  fase: (): number => world.getMoonPhase(),
  hora: (): number => world.getTimeOfDay(),
};
/** world.getMoonPhase(): 0 cheia, 1 a 3 minguando, 4 nova, 5 a 7 crescendo */
export const grupoDaFase = (f: number): Grupo => (f === 0 ? "cheia" : f < 4 ? "minguante" : f === 4 ? "nova" : "crescente");
export const NOME_FASE = ["Lua cheia", "Minguante gibosa", "Quarto minguante", "Minguante fina", "Lua nova", "Crescente fina", "Quarto crescente", "Crescente gibosa"];
export const ehNoite = () => {
  const t = lua.hora();
  return t >= LUA.inicio && t < LUA.fim;
};
/** finge uma fase, de noite, sem mexer na hora do mundo; sem argumento volta ao céu de verdade */
const doCeu = { ...lua };
export function fingeLua(fase?: number) {
  lua.fase = fase === undefined ? doCeu.fase : () => fase;
  lua.hora = fase === undefined ? doCeu.hora : () => 18000;
  avisados.clear();
}

export const favorecida = (p: Player, id: string): boolean => {
  const i = info.get(id);
  return !!i && ehNoite() && isOverworld(p.dimension) && i.grupo === grupoDaFase(lua.fase());
};

// ---------------- custo ----------------
/** magia/rainha_lua.ts: o conjunto está reforçado pela lua cheia */
export const reforcoDaRainha: { f?: (p: Player) => boolean } = {};
/** world/lugares_poder.ts: fração de mana que o lugar tira desta magia */
export const descontoDoLugar: { f?: (p: Player, id: string) => number } = {};
/** realm/trajes.ts: a roupa do Astrônomo soma um pouco, dentro do mesmo teto */
export const descontoDaRoupa: { f?: (p: Player, id: string) => number } = {};
/** lua, lugar e roupa somados, até o teto */
export const desconto = (p: Player, id: string): number => Math.min(LUA.teto, (favorecida(p, id) ? LUA.desconto : 0) + (descontoDoLugar.f?.(p, id) ?? 0) + (descontoDaRoupa.f?.(p, id) ?? 0));
ajustes.push((p, id, a) => void (a.mana *= 1 - desconto(p, id)));

// ---------------- duração e alcance ----------------
/** magias feitas com magia/formas.ts, que a área da Rainha já alarga: com o reforço dela, não soma (o dela é maior) */
const DE_FORMA = new Set(["muralha_chamas", "labareda", "brasa", "garra_sombra", "poco_sombra", "raizes_vivas"]);
export const favoresTeste = { consultas: new Set<string>() };
/** alcance, raio ou largura de `id` nas mãos de `p` */
export function larga(p: Player, id: string, v: number): number {
  favoresTeste.consultas.add(id);
  return alargaFoco(p, id, favorecida(p, id) && !(DE_FORMA.has(id) && reforcoDaRainha.f?.(p)) ? v * LUA.estica : v);
}
/** duração em ticks */
export function dura(p: Player, id: string, ticks: number): number {
  favoresTeste.consultas.add(id);
  return favorecida(p, id) ? Math.round(ticks * LUA.estica) : ticks;
}

// ---------------- o que se conta ao jogador ----------------
/** classes/abilities.ts põe o nome das magias */
export const nomeDaMagia: { f?: (id: string) => string | undefined } = {};
const nomes = (ids: string[]) => ids.map((id) => nomeDaMagia.f?.(id) ?? id).join(", ");

/** para o Grimório: a fase de hoje, o que ela favorece e quais magias do jogador ganham */
export function textoDaLua(p: Player): string {
  const fase = lua.fase();
  const g = grupoDaFase(fase);
  const d = getData(p);
  const minhas = [...new Set([...(d.learned ?? []), ...(d.equip ?? [])])].filter((id) => info.get(id)?.grupo === g);
  const quando = !isOverworld(p.dimension) ? "Só vale no mundo comum." : ehNoite() ? "Valendo agora." : "Vale quando anoitecer.";
  return [
    `§fHoje: ${NOME_FASE[fase]}§r`,
    `§7Favorece ${NOME_GRUPO[g]}: 10% menos mana e um pouco mais de duração ou alcance. ${quando}`,
    minhas.length ? `§7Das suas magias ganham: §f${nomes(minhas)}` : "§7Nenhuma das suas magias ganha hoje.",
  ].join("\n");
}

const avisados = new Map<string, number>();
/** ao anoitecer, uma vez por noite, só para quem tem preparada uma magia favorecida */
export function avisaAoAnoitecer() {
  if (!ehNoite()) return;
  const g = grupoDaFase(lua.fase());
  const hoje = world.getDay();
  for (const p of world.getAllPlayers()) {
    if (avisados.get(p.id) === hoje || !isOverworld(p.dimension)) continue;
    const minhas = (getData(p).equip ?? []).filter((id) => info.get(id)?.grupo === g);
    if (!minhas.length) continue;
    avisados.set(p.id, hoje);
    msg(p, `§b${NOME_FASE[lua.fase()]}: §7favorece ${NOME_GRUPO[g]} esta noite.`);
  }
}
export function startFavores() {
  system.runInterval(() => avisaAoAnoitecer(), 100);
}
export const avisadosTeste = avisados;
