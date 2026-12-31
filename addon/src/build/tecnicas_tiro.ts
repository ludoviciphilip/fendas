// ======================= TÉCNICAS PRÓPRIAS DAS ARMAS À DISTÂNCIA (0.16.13) =======================
// Uma por arma, com agachar + usar. Não ocupam a vaga da Cinza e não entram em PROPRIAS (LAR_ESPECIAIS, o prêmio raro dos
// chefes e simartes dependem dela, e as armas de receita seguem no sorteio comum). As de receita só saem depois de aprendidas.
// Esta tabela é a fonte de nome, custo e recarga: os módulos classes/tiro_*.ts só escrevem descrição e efeito.
import { Player, system } from "@minecraft/server";
import { getData, markDirty, saveData } from "../core/data";
import { msg, showTitle } from "../core/util";
import { semRequisito } from "./memory";
import { CUSTOM_WEAPONS } from "./scaling";

export interface TecnicaTiro {
  id: string;
  /** id do item */
  arma: string;
  nome: string;
  /** soma do dano em um alvo, antes do escalonamento da arma */
  base: number;
  st: number;
  /** recarga em ticks */
  cd: number;
  /** precisa ser aprendida (armas com receita); as outras já vêm com a arma */
  aprende: boolean;
}

const t = (id: string, arma: string, nome: string, base: number, st: number, cd: number, aprende = true): TecnicaTiro => ({ id, arma: `fendas:${arma}`, nome, base, st, cd, aprende });

export const TECNICAS_TIRO: Record<string, TecnicaTiro> = Object.fromEntries(
  [
    t("revoo_curto", "arco_curto", "Recuo da Andorinha", 14, 26, 240),
    t("prego_longo", "arco_longo", "Prego do Mundo", 22, 36, 320),
    // o contrato chama de "ricochete", mas esse id já é a Cinza da machadinha: ids de habilidade são globais
    t("quatro_voltas", "arco_roldanas", "Quatro Voltas", 20, 36, 320, false),
    t("sentinela_manivela", "besta_manivela", "Vigia de Corda", 18, 32, 440),
    t("baioneta", "mosquete", "Baioneta Calada", 24, 36, 300),
    t("coice_chao", "bacamarte", "Chão de Pólvora", 18, 34, 320),
    t("tiro_quebra", "pistola", "Palavra Final", 10, 18, 200),
    t("seis_nomes", "revolver_engrenagens", "Seis Nomes", 26, 38, 400),
    t("bobina_presa", "rifle_bobina", "Bobina Presa", 6, 30, 440),
    t("caldeira", "repetidor", "Caldeira no Vermelho", 26, 42, 440),
    t("arrastao", "arpao_vapor", "Arrastão", 16, 36, 320, false),
    t("tres_passos", "morteiro_mao", "Três Passos", 30, 40, 440, false),
  ].map((x) => [x.id, x])
);

export const tecnicaDaArma = (item: string | undefined): TecnicaTiro | undefined => (item ? Object.values(TECNICAS_TIRO).find((x) => x.arma === item) : undefined);

/** a técnica já sai nas mãos de `p`? (`semRequisito`: kits de teste e /fendas:livre) */
export function sabeTecnica(p: Player, id: string): boolean {
  const x = TECNICAS_TIRO[id];
  return !!x && (!x.aprende || semRequisito.has(p.id) || !!getData(p).tecTiro?.includes(id));
}

/** o que a ficha diz enquanto não se aprende: uma direção, nunca o lugar */
export const PISTA_TECNICA: Record<string, string> = {
  revoo_curto: "Só quem já soltou a corda com o inimigo em cima sabe para onde ir depois.",
  prego_longo: "Onde o frio não passa, alguém ainda está preso ao posto que jurou guardar.",
  sentinela_manivela: "Homens que não confiavam uns nos outros deixavam uma corda vigiando o portão.",
  baioneta: "Uma guarda que já não protege ninguém treinava este avanço entre muros caídos.",
  coice_chao: "Quem dorme ao relento e vive do que toma sabe sair de um cerco.",
  tiro_quebra: "Todo golpe começa antes de ferir. É nesse instante que esta arma quer falar.",
  seis_nomes: "O tambor tem seis lugares. Nenhum quer ouvir o mesmo nome duas vezes.",
  bobina_presa: "O raio preso aqui é só um resto. A tempestade inteira ainda tem voz, lá no alto.",
  caldeira: "Debaixo da areia, quem cavava deixou o fogo aceso e não voltou para apagar.",
};

/** ensina uma vez: salva na hora e avisa. `atraso`: ticks até o título, para não cobrir o de outro prêmio. false = não
 *  existe, já vem na arma ou já sabia */
export function aprendeTecnica(p: Player, id: string, atraso = 0): boolean {
  const x = TECNICAS_TIRO[id];
  const d = getData(p);
  if (!x?.aprende || d.tecTiro?.includes(id)) return false;
  d.tecTiro = [...(d.tecTiro ?? []), id];
  markDirty(p);
  saveData(p);
  const arma = CUSTOM_WEAPONS[x.arma]?.name ?? x.arma;
  msg(p, `§6Técnica nova: §f${x.nome}§7, da arma §f${arma}§7. Com ela na mão: agachar + usar.`);
  const titulo = () => {
    if (p.isValid) showTitle(p, "§6Técnica nova", { subtitle: `§f${x.nome} §7(${arma})`, fadeInDuration: 5, stayDuration: 50, fadeOutDuration: 10 });
  };
  if (atraso > 0) system.runTimeout(titulo, atraso);
  else titulo();
  return true;
}

const DO_CHEFE: Record<string, string> = { guardiao_gelo: "prego_longo", verme_dunas: "caldeira", zefira: "bobina_presa" };
const DO_BAU: Record<string, string> = { acampamento: "coice_chao", forte: "sentinela_manivela", castelo: "baioneta" };
/** quem venceu o chefe (world/dungeons.ts, boss/zefira.ts); vale em toda vitória, não só na primeira */
export const ensinaDoChefe = (p: Player, chefe: string, atraso = 0): boolean => aprendeTecnica(p, DO_CHEFE[chefe] ?? "", atraso);
/** quem abriu o baú de um lugar (world/castles.ts); vale também num baú já aberto antes */
export const ensinaDoBau = (p: Player, destino: string, atraso = 0): boolean => aprendeTecnica(p, DO_BAU[destino] ?? "", atraso);
