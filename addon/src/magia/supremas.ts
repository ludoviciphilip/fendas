/** Prêmios certos: as supremas (pergaminho, uma vez por jogador) e, com CONQUISTA.ligada, o que chefes e baús
 *  entregam pelo registro (build/fontes.ts). Tudo passa por quests/concede.ts, que não repete nem perde nada. */
import { ItemStack, Player } from "@minecraft/server";
import { CONQUISTA, FONTE, porDestino, sorteaveis, type Destino, type Tema } from "../build/fontes";
import { SKILLS, missingReq, weaponOk } from "../build/memory";
import { weaponKind } from "../build/scaling";
import { getData } from "../core/data";
import { msg } from "../core/util";
import { conquista, premioEmPergaminho, primeiraVez, temConquista } from "../quests/concede";

/** primeira vitória contra o chefe */
export const SUPREMA_DO_CHEFE: Record<string, string> = { devorador_selva: "florescer", cleriga_corrompida: "bencao_vigilia", rei_sitiado: "ultimo_canto" };

/** o pergaminho, ou undefined se já recebeu ou já sabe (quem já sabe continua podendo receber depois de recomeçar) */
export const daSuprema = (p: Player, id: string): ItemStack | undefined => premioEmPergaminho(p, id);
/** com a chave ligada o chefe entrega por premioDoChefe, sem pergaminho */
export const premioSupremo = (p: Player, chefe: string) => (!CONQUISTA.ligada && SUPREMA_DO_CHEFE[chefe] ? daSuprema(p, SUPREMA_DO_CHEFE[chefe]) : undefined);

// ---------------- o que a pessoa já tem e o que consegue usar ----------------
export const jaTem = (p: Player, id: string): boolean => temConquista(p, id) || !!getData(p).learned?.includes(id);

/** o que um sorteio pode dar a esta pessoa: primeiro o que ela ainda não tem; esgotado, tudo o que é sorteável */
export function preferidas(p: Player | undefined, ids: string[]): string[] {
  const novas = p ? ids.filter((id) => !jaTem(p, id)) : [];
  return novas.length ? novas : ids;
}
export const cinzasPara = (p?: Player) => preferidas(p, sorteaveis("cinza"));
export const pergaminhosPara = (p?: Player) => preferidas(p, sorteaveis("pergaminho"));

/** a arma da mão e as da mochila, na ordem das casas (a barra de atalhos vem primeiro) */
function armas(p: Player): { mao: string; mochila: string[] } {
  const inv = p.getComponent("minecraft:inventory")?.container;
  const mochila: string[] = [];
  let mao = "";
  for (let i = 0; inv && i < inv.size; i++) {
    const it = inv.getItem(i);
    const k = it ? weaponKind(it) : "";
    if (!k) continue;
    mochila.push(k);
    if (i === p.selectedSlotIndex) mao = k;
  }
  return { mao, mochila };
}

/** das que faltam, a que a pessoa consegue usar já: atributos e arma (na mão, depois na mochila); no empate, a do registro */
export function escolhe(p: Player, ids: string[]): string | undefined {
  const { mao, mochila } = armas(p);
  const nota = (id: string) => {
    const pede = SKILLS[id].weapon;
    const a = !pede ? 1 : mao && weaponOk(pede, mao) ? 0 : mochila.some((k) => weaponOk(pede, k)) ? 1 : 2;
    return ((missingReq(p, id).length ? 1 : 0) + (a === 2 ? 1 : 0)) * 10 + a;
  };
  return ids.filter((id) => !jaTem(p, id)).sort((a, b) => nota(a) - nota(b))[0];
}

/** baú: a técnica da arma na mão (sem arma, a da primeira arma da mochila), depois as que servem em qualquer arma de
 *  perto, e só então outra que falte */
export function escolheNoBau(p: Player, ids: string[]): string | undefined {
  const { mao, mochila } = armas(p);
  const k = mao || mochila[0];
  const faltam = ids.filter((id) => !jaTem(p, id));
  if (k) {
    const daArma = faltam.filter((id) => SKILLS[id].weapon === k);
    if (daArma.length) return escolhe(p, daArma);
    const gerais = faltam.filter((id) => !!SKILLS[id].weapon && weaponOk(SKILLS[id].weapon, k));
    if (gerais.length) return escolhe(p, gerais);
  }
  return escolhe(p, faltam);
}

// ---------------- chefes ----------------
/** uma habilidade por vitória, até não faltar nenhuma; devolve a entregue */
export function premioDoChefe(p: Player, chefe: string): string | undefined {
  const id = escolhe(p, porDestino(`chefe_${chefe}` as Destino));
  return id && conquista(p, id) ? id : undefined;
}

// ---------------- baús ----------------
export const COMPENSACAO = 3;
/** o que o baú de um lugar guarda; na masmorra, o que é do tema ou de qualquer tema */
export function listaDoLugar(destino: Destino, tema?: Tema): string[] {
  return porDestino(destino).filter((id) => destino !== "masmorra" || !FONTE[id].tema || FONTE[id].tema === tema);
}
/** 1º baú de cada lugar, por pessoa. `lugar` é a marca curta do lugar. "ja" = esta pessoa já tinha aberto */
export function premioDoBau(p: Player, lugar: string, ids: string[]): "habilidade" | "compensacao" | "ja" {
  if (!primeiraVez(p, lugar)) return "ja";
  const id = escolheNoBau(p, ids);
  if (id && conquista(p, id)) return "habilidade";
  const it = new ItemStack("fendas:pena_celeste", COMPENSACAO);
  const sobra = p.getComponent("minecraft:inventory")?.container?.addItem(it);
  if (sobra) p.dimension.spawnItem(sobra, p.location);
  msg(p, `§7Nada de novo para você neste baú: só §f${COMPENSACAO} Penas Celestes§7.`);
  return "compensacao";
}
