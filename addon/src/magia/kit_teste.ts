/** /fendas:magias: aprende e memoriza um domínio inteiro para testar, e devolve a memória de antes. */
import { ItemStack, Player } from "@minecraft/server";
import { SKILLS, migrate, semRequisito } from "../build/memory";
import { getData, markDirty } from "../core/data";
import { msg } from "../core/util";
import { ARTEFATOS, makeArtefato } from "./artefatos_dados";
import { VARINHAS } from "./varinhas_dados";
import { daVassouras } from "./vassouras_dados";

export const DOMINIOS: Record<string, string[]> = {
  brejo: ["sapo_brejo", "fogo_fatuo", "maldicao"],
  ceu: ["nuvem_estimacao", "constelacao"],
  travessas: ["livro_faminto", "sementes_travessas", "sombra_desobediente"],
  elementos: ["labareda", "muralha_chamas", "brasa", "jato_dagua", "bolha", "chuva_mansa", "trilha_gelo", "raio_saltador"],
  continuas: ["rajada_fogo", "jato_glacial", "corrente_raios", "mare", "coluna_aurora"],
  realidade: ["ponte_mana", "mao_mana", "flutuar", "voar"],
  luz: ["lanca_solar", "espelho_luz", "farol", "garra_sombra", "manto_sombra", "poco_sombra"],
  bencaos: ["bencao_forca", "bencao_amparo", "bencao_vigilia", "maldicao_peso", "maldicao_silencio", "maldicao_elo"],
  barreiras: ["barreira_arcana", "juramento_luz", "veu_aprendiz"],
  selos: ["coluna_aurora", "sudario_sombra", "hino_guerra", "sentenca", "lamento", "ultimo_canto"],
  necromancia: ["erguer_ossos", "osso_guardiao", "ultimo_suspiro"],
  tempo: ["tempo_lento", "retroceder", "apressar"],
  vida: ["raizes_vivas", "dom_vida", "florescer"],
  ilusao: ["miragens", "veu_esquecido", "pavor"],
  transmutacao: ["pele_pedra", "trocar_material", "arma_mudada"],
  adivinhacao: ["fio_destino", "olho_distante", "ler_inimigo"],
};
// guardado no jogador: a memória de antes sobrevive ao reinício do servidor
const ANTES = "fendas:magias_antes";

export function magiasDeTeste(p: Player, dominio = ""): boolean {
  const d = getData(p);
  migrate(p);
  const nome = dominio.toLowerCase();
  if (nome === "volta") {
    const cru = p.getDynamicProperty(ANTES);
    if (typeof cru !== "string") return msg(p, "§7Não há memória guardada para devolver."), false;
    const a = JSON.parse(cru) as { learned: string[]; equip: string[] };
    d.learned = a.learned;
    d.equip = a.equip;
    p.setDynamicProperty(ANTES, undefined);
    semRequisito.delete(p.id);
    markDirty(p);
    msg(p, "§aSua memória voltou a ser a de antes do teste.");
    return true;
  }
  // vários de uma vez: "barreiras elementos"; as barreiras vêm sempre, para testar a defesa junto
  const nomes = nome.split(/[\s,+]+/).filter(Boolean);
  const vale = nomes.length > 0 && nomes.every((n) => DOMINIOS[n]);
  const ids = vale ? [...new Set([...nomes, "barreiras"].flatMap((n) => DOMINIOS[n]))].filter((id) => SKILLS[id]) : undefined;
  if (!ids) return msg(p, `§eDomínios: §f${Object.keys(DOMINIOS).join(", ")}§e. Para desfazer: §fvolta`), false;
  if (p.getDynamicProperty(ANTES) === undefined) p.setDynamicProperty(ANTES, JSON.stringify({ learned: d.learned, equip: d.equip }));
  d.learned = [...new Set([...d.learned!, ...ids])];
  d.equip = [...ids];
  semRequisito.add(p.id);
  markDirty(p);
  const inv = p.getComponent("minecraft:inventory")?.container;
  for (const id of ["fendas:cajado_aprendiz", "fendas:selo_sagrado", ...VARINHAS.map((v) => v.id), ...ARTEFATOS.map((a) => a.id)]) {
    let tem = p.getComponent("minecraft:equippable")?.getEquipment("Offhand" as never)?.typeId === id;
    for (let i = 0; inv && i < inv.size && !tem; i++) tem = inv.getItem(i)?.typeId === id;
    if (tem) continue;
    const item = id.startsWith("fendas:artefato_") ? makeArtefato(id) : new ItemStack(id, 1);
    const sobra = item && inv?.addItem(item);
    if (sobra) p.dimension.spawnItem(sobra, p.location);
  }
  daVassouras(p);
  msg(p, `§a${ids.length} magias na memória, sem exigir atributos. §7Para voltar ao normal: §f/fendas:magias volta`);
  return true;
}
