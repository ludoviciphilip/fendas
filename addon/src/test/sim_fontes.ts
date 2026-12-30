import { PREMIO_MAGO } from "../world/magos";
/**
 * Registro de onde se conquista cada habilidade (build/fontes.ts) e a chave que liga a regra nova.
 * scriptevent fendas:simfontes (não precisa de jogador; mexe na chave e a devolve)
 */
import { system } from "@minecraft/server";
import { ARTEFATOS } from "../magia/artefatos_dados";
import { CONQUISTA, FONTE, LUGARES, porDestino, porMolde, sorteaveis, vendidas } from "../build/fontes";
import { ORIGIN_EXTRA, ORIGIN_SKILL, SKILLS } from "../build/memory";
import { ABILITIES } from "../classes/abilities";
import { CLASS_BY_ID } from "../classes/defs";
import { log } from "../core/util";
import { FORCA_DE } from "../magia/forcas";
import { magiasDe, ondeAprende, precoDaMagia, saiEmPergaminho } from "../magia/onde_aprende";
import { MISSOES } from "../quests/etapas";

/** o que cada origem tem para atacar, defender e variar sem sair do começo e do Mercador */
const BASICO: Record<string, [string, string, string]> = {
  guerreiro: ["investida", "brado", "grito_guerra"],
  mago: ["orbe", "veu_aprendiz", "brasa"],
  paladino: ["investida", "escudo_fe", "luz"],
  arqueiro: ["saraivada", "salto_falcao", "leque_flechas"],
  assassino: ["leque_punhais", "veu_fumaca", "passo_sombrio"],
  druida: ["fogo_fatuo", "veu_aprendiz", "bosque"],
  monge: ["palma", "ossos_ferro", "gancho_ceu"],
  bruxo: ["maldicao", "veu_aprendiz", "fogo_fatuo"],
  feiticeiro: ["lanca_raios", "veu_aprendiz", "brasa"],
  bardo: ["estrondo", "veu_aprendiz", "marcha_trovao"],
};

/** a regra de antes, escrita de novo aqui: com a chave desligada nada pode mudar */
const MAGICAS = ["feitico", "encantamento", "milagre", "cancao", "aprendiz"];
function deAntes(id: string): string | undefined {
  const m = SKILLS[id];
  if (!MAGICAS.includes(m.school)) return undefined;
  if (FORCA_DE[id] === "suprema") return "suprema";
  if (["barreira_arcana", "escudo_fe"].includes(id) || Math.max(0, ...Object.values(m.req)) <= 10) return "mercador";
  return m.school === "milagre" ? "milagre" : "academia";
}
const precoDeAntes = (id: string) => (id === "veu_aprendiz" ? 8 : 15 + Math.max(0, Math.max(0, ...Object.values(SKILLS[id].req)) - 8) * 2);
/** contagens de hoje */
const HOJE = { suprema: 5, mercador: 19, milagre: 13, academia: 48 };

export function simFontes() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simfontes]", n, x));
  const antes = CONQUISTA.ligada;
  try {
    const skills = Object.keys(SKILLS);
    const fontes = Object.keys(FONTE);
    const forte = (id: string) => FORCA_DE[id] === "forte" || FORCA_DE[id] === "suprema";
    const chefe = (id: string) => FONTE[id].destino.startsWith("chefe_");

    check("toda habilidade tem uma fonte, e nenhuma fonte sobra", skills.every((id) => FONTE[id]) && fontes.every((id) => SKILLS[id]), `${skills.length} x ${fontes.length}`);
    check("toda habilidade tem nome", skills.every((id) => ABILITIES.get(id)));
    check("todo lugar citado tem nome", fontes.every((id) => LUGARES[FONTE[id].destino] && LUGARES[FONTE[id].destinoFinal ?? FONTE[id].destino]));
    check("tarefa em toda fonte, pista no que não se compra", fontes.every((id) => FONTE[id].tarefa && (FONTE[id].destino === "mercador" || FONTE[id].pista)), fontes.filter((id) => !FONTE[id].tarefa || (FONTE[id].destino !== "mercador" && !FONTE[id].pista)).join());
    check("preço só no Mercador, igual ao de hoje", fontes.every((id) => (FONTE[id].preco !== undefined) === (FONTE[id].destino === "mercador") && (FONTE[id].preco === undefined || FONTE[id].preco === precoDeAntes(id))));
    check("provisório sempre diz o destino final", fontes.every((id) => !!FONTE[id].provisorio === !!FONTE[id].destinoFinal));
    check("consultas por destino e por molde", porDestino("mercador").length === 26 && vendidas().length === 26 && porMolde("travessia").includes("trilha_gelo"));
    // o que sai de baú ou de chefe tem molde "nenhum"; todo o resto precisa de missão e de quem a ofereça
    const semMissao = fontes.filter((id) => FONTE[id].molde !== "nenhum" && !MISSOES.has(id));
    check("toda habilidade com molde tem missão", !semMissao.length, `${semMissao.length}`);
    const oferecem = ["academia", "prova_final", "observatorio", "abadia", "casa_torta", "casa_toco", "palafita", "alquimista", "circulo_druida", "coven", "vila_shadar", "vila_feerico", "vila_ventano", "guarda"];
    const orfas = [...MISSOES.keys()].filter((id) => !oferecem.includes(FONTE[id]?.destino));
    check("toda missão tem quem a ofereça", !orfas.length, `${orfas.length}`);
    // sem missão, só o que tem lugar próprio: loja, baú ou chefe
    const lugares = ["mercador", "acampamento", "forte", "castelo", "masmorra", "torre", "ala_ruinas", "coven"];
    const semFonte = skills.filter((id) => !MISSOES.has(id) && !lugares.includes(FONTE[id]?.destino) && !FONTE[id]?.destino.startsWith("chefe_"));
    check("toda habilidade tem missão ou lugar", !semFonte.length, `${semFonte.length}`);
    for (const M of MISSOES.values()) check(`missão pronta bate com o registro: ${M.id}`, FONTE[M.id]?.molde === M.molde.id);

    for (const [origem, tres] of Object.entries(BASICO)) {
      const comeco = [ORIGIN_SKILL[origem], ...(ORIGIN_EXTRA[origem] ?? [])];
      const attrs = CLASS_BY_ID.get(origem)!.attrs as Record<string, number>;
      const pede: Record<string, number> = {};
      for (const id of tres) for (const [k, v] of Object.entries(SKILLS[id].req)) pede[k] = Math.max(pede[k] ?? 0, v);
      const nivel = 1 + Math.ceil(Object.entries(pede).reduce((s, [k, v]) => s + Math.max(0, v - 1 - (attrs[k] ?? 0)), 0) / 2);
      check(`${origem}: ataque, defesa e segunda opção`, tres.every((id) => comeco.includes(id) || FONTE[id].destino === "mercador") && nivel <= 8, `nível ${nivel}`);
    }

    check("o chefe que muda de elemento entrega as três que o esperavam", porDestino("chefe_experimento").length === 3 && fontes.every((id) => FONTE[id].destinoFinal !== "experimento"), `${porDestino("chefe_experimento").length}`);

    check("o Reitor entrega as três que o esperavam", porDestino("chefe_reitor").length === 3, `${porDestino("chefe_reitor").length}`);

    // 0.16.11: o Rosto do Último Ato saiu do castelo e é do Ator; o baú do castelo continua com as habilidades dele
    const rosto = ARTEFATOS.find((a) => a.id === "fendas:artefato_mascara");
    check("o Rosto do Último Ato é prêmio do Ator, e de mais ninguém", rosto?.lugar === "ator" && !ARTEFATOS.some((a) => a.lugar === "castelo") && ARTEFATOS.filter((a) => a.lugar === "ator").length === 1, `${rosto?.lugar}`);
    check("o castelo não ficou sem o que dar", porDestino("castelo").length > 0, `${porDestino("castelo").length}`);

    // o que é de um chefe só sai dele: nem missão, nem sorteio, nem mago, nem origem
    const fixas = [...Object.values(PREMIO_MAGO).map((m) => m.habilidade), ...Object.values(ORIGIN_SKILL), ...Object.values(ORIGIN_EXTRA).flat(), "meteoro"];
    const vaza = skills.filter((id) => chefe(id) && (MISSOES.has(id) || FONTE[id].molde !== "nenhum" || FONTE[id].sorteio || !!FONTE[id].destinoFinal || fixas.includes(id)));
    check("o que é reservado a um chefe não tem outro lugar", !vaza.length, `${vaza.length}`);
    check("os magos continuam ensinando alguma coisa", Object.values(PREMIO_MAGO).every((m) => SKILLS[m.habilidade] && !chefe(m.habilidade)));

    const sorte = sorteaveis();
    check("sorteio nunca dá forte, suprema nem prêmio de chefe", !sorte.some((id) => forte(id) || chefe(id)), sorte.filter((id) => forte(id) || chefe(id)).join());
    check("sorteio dá todo o resto", skills.every((id) => sorte.includes(id) || forte(id) || chefe(id)), skills.filter((id) => !sorte.includes(id) && !forte(id) && !chefe(id)).join());
    check("Cinzas e pergaminhos sorteáveis se separam", sorteaveis("cinza").every((id) => SKILLS[id].art) && sorteaveis("pergaminho").every((id) => !SKILLS[id].art) && sorteaveis("cinza").length + sorteaveis("pergaminho").length === sorte.length);

    // ---- chave desligada: nada muda ----
    CONQUISTA.ligada = false;
    check("desligada: onde se aprende é o de hoje", skills.every((id) => ondeAprende(id) === deAntes(id)), skills.filter((id) => ondeAprende(id) !== deAntes(id)).join());
    const conta = (o: keyof typeof HOJE) => magiasDe(o).length;
    check("desligada: contagens de hoje", (Object.keys(HOJE) as (keyof typeof HOJE)[]).every((o) => conta(o) === HOJE[o]), (Object.keys(HOJE) as (keyof typeof HOJE)[]).map((o) => `${o} ${conta(o)}`).join(", "));
    check("desligada: pergaminho e preço de hoje", skills.every((id) => precoDaMagia(id) === precoDeAntes(id) && saiEmPergaminho(id) === (deAntes(id) !== "suprema" && !(FORCA_DE[id] === "forte" && deAntes(id) === "academia"))));

    // ---- chave ligada ----
    CONQUISTA.ligada = true;
    const loja = skills.filter((id) => (ondeAprende(id) ?? "mercador") === "mercador");
    check("ligada: o Mercador vende só o básico", loja.length === 26 && loja.every((id) => FONTE[id].destino === "mercador"), `${loja.length}`);
    check("ligada: sorteio pelo registro, mesmo na ala em ruínas", skills.every((id) => saiEmPergaminho(id) === FONTE[id].sorteio && saiEmPergaminho(id, true) === FONTE[id].sorteio));
    check("ligada: o sapo sai da Academia", ondeAprende("sapo_brejo") === "missao" && FONTE.sapo_brejo.destino === "palafita");
    check("ligada: aulas só do que é da Academia e da Abadia", magiasDe("academia").every((id) => FONTE[id].destino === "academia") && magiasDe("milagre").every((id) => FONTE[id].destino === "abadia"), `${magiasDe("academia").length}/${magiasDe("milagre").length}`);
  } catch (e) {
    fails++;
    log("ERRO [simfontes]", String(e), (e as Error).stack ?? "");
  } finally {
    CONQUISTA.ligada = antes;
  }
  log(`===== SIM (fontes) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simfontes") simFontes();
});
