/**
 * Vilas com a chave CONQUISTA ligada: o Mestre não vende mais pergaminho, ensina por lição a quem é Amigo; o guarda de
 * qualquer povo ensina por imitação um golpe que combine com a arma na mão. Quem não é de confiança ouve do trabalho
 * que a vila tem, na mesma conversa.
 */
import { Player } from "@minecraft/server";
import { Destino, porDestino } from "../build/fontes";
import { SKILLS, WEAPON_NAMES, migrate, weaponOk } from "../build/memory";
import { mainhand, weaponKind } from "../build/scaling";
import { log } from "../core/util";
import { RACE_BY_ID } from "../races/defs";
import { MISSOES } from "../quests/etapas";
import { Mostra, Onde, Trabalho, Voz, conversaLicoes, jaTem, licaoDe, licoesEm, oferece } from "../quests/ensino";
import { QuemFala, ganchos, papelDe, trabalhoDaVila } from "../quests/vila_conversa";
import { conversa, retratoNpc } from "../ui/dialogo";

const aqui = (p: Player, q: QuemFala): Onde => {
  const v = p.getViewDirection();
  return { key: `vila:${q.tag}`, origem: { ...p.location }, frente: { x: v.x, z: v.z }, raca: q.raceId };
};
const conversaDe = (p: Player, q: QuemFala, titulo: string): Mostra => (fala, resp) => conversa(p, `${q.name}, ${titulo}`, fala, resp, retratoNpc(RACE_BY_ID.get(q.raceId)!.idx, papelDe(q.role, q.tag)));

const trabalho = (p: Player, q: QuemFala, m: Mostra): Trabalho => ({
  fala: "§7Ajude a vila e a conversa muda.",
  botao: "Que trabalho a vila tem?",
  abre: () => trabalhoDaVila(p, { ...q, role: "missoes" }, m),
});

/** Mestres dos povos que ensinam: a voz de cada um */
export const MESTRES: Record<string, { destino: Destino; voz: Voz }> = {
  shadar: { destino: "vila_shadar", voz: { oi: "\"Não vendo sombra em papel. Quem quer, faz.\"", nada: "\"Não sobrou sombra minha que você não saiba.\"", cedo: "\"Ainda não.\"", vai: "§7\"Então olhe.\"" } },
  feerico: { destino: "vila_feerico", voz: { oi: "\"Cantiga não se compra. Se aprende de ouvido.\"", nada: "\"Você já sabe tudo o que eu cantaria.\"", cedo: "\"A clareira ainda não canta para você.\"", vai: "§7\"Devagar, e com carinho.\"" } },
  ventano: { destino: "vila_ventano", voz: { oi: "\"Pergaminho o vento leva. O que se faz, fica.\"", nada: "\"O que o vento tinha, você já levou.\"", cedo: "\"Ainda não sopra para o seu lado.\"", vai: "§7\"Siga o vento.\"" } },
};
/** os outros povos não têm lição própria: mandam procurar o guarda */
const SEM_LICAO: Record<string, string> = {
  herdeiro: "\"Aqui ninguém vende saber em rolo. O que a vila sabe está no braço: peça ao guarda para mostrar um golpe, com a arma na mão.\"",
  mudapele: "\"Pergaminho é pele morta. Vá ao guarda com a sua arma e peça para ver um golpe: isso se aprende no corpo.\"",
  forjado: "\"Registro de vendas encerrado. Recomendação: procurar o guarda, com a arma empunhada, e copiar o movimento.\"",
};

export async function licoesDoMestre(p: Player, q: QuemFala, mostra?: Mostra): Promise<void> {
  const m = mostra ?? conversaDe(p, q, "Mestre");
  const k = MESTRES[q.raceId];
  if (!k) return void (await m(SEM_LICAO[q.raceId] ?? SEM_LICAO.herdeiro, ["Vou procurar o guarda"]));
  await conversaLicoes(p, m, () => licoesEm(p, [k.destino], q.raceId), k.voz, aqui(p, q), trabalho(p, q, m));
}

export const VOZ_GUARDA: Voz = { oi: "\"Qual deles?\"", nada: "\"Você já viu tudo o que eu sei fazer com isso.\"", cedo: "\"Esse ainda não.\"", vai: "§7\"Olhe bem, que eu só faço devagar uma vez. Mentira: repito.\"" };

/** o guarda mostra um golpe que combine com a arma na mão e que falte à pessoa */
export async function golpeDoGuarda(p: Player, q: QuemFala, mostra: Mostra): Promise<void> {
  migrate(p);
  const faltam = porDestino("guarda").filter((id) => MISSOES.has(id) && !jaTem(p, id));
  const arma = weaponKind(mainhand(p));
  const servem = faltam
    .filter((id) => weaponOk(SKILLS[id].weapon, arma))
    .map((id) => licaoDe(p, id, q.raceId))
    .sort((a, b) => a.falta.length - b.falta.length);
  if (!servem.length) {
    const armas = [...new Set(faltam.map((id) => WEAPON_NAMES[SKILLS[id].weapon!] ?? SKILLS[id].weapon))];
    await mostra(armas.length ? `"Com isso na mão não tenho o que mostrar. Volte empunhando: ${armas.join(", ")}."` : "\"Já mostrei tudo o que sei. Agora é treinar.\"", ["Entendi"]);
    return;
  }
  const t = trabalho(p, q, mostra);
  if (servem.length === 1) await oferece(p, mostra, servem[0], VOZ_GUARDA, aqui(p, q), t);
  else await conversaLicoes(p, mostra, () => servem, VOZ_GUARDA, aqui(p, q), t);
}

ganchos.golpe = (p, q, m) => golpeDoGuarda(p, q, m).catch((e) => log("vila: golpe do guarda", String(e)));
