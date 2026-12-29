/**
 * /fendas:teste: uma janela que prepara, num toque, cada coisa que falta testar no jogo (operadores).
 *
 * Antes de mexer no personagem ou de viajar, guarda como estava, no próprio jogador (sobrevive ao reinício). O que já
 * está guardado nunca é sobrescrito: vários testes seguidos voltam todos para o ponto de antes do primeiro.
 */
import { CommandPermissionLevel, CustomCommandStatus, EquipmentSlot, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { SKILLS, learn, semRequisito } from "../build/memory";
import { Destino } from "../build/fontes";
import { missoesDeTeste, testaMissao } from "../quests/moldes/licoes";
import { CATALYSTS, mainhand } from "../build/scaling";
import { desistir, iniciar as iniciaMissao, missaoDe } from "../quests/etapas";
import { magiasDe } from "../magia/onde_aprende";
import { applyVigor, getRT, maxMp, maxSt, setClass } from "../combat/state";
import { PlayerData, getData, markDirty, saveData } from "../core/data";
import { isOverworld, log, msg } from "../core/util";
import { invocaAndarilho } from "../quests/andarilho";
import { spawnMob } from "../realm/mobs";
import { FAMILIARES, Familiar, IDS, chamar, conquista } from "../magia/familiares";
import { encerraForma } from "../races/formas";
import { RACES, RACE_BY_ID } from "../races/defs";
import { poderesDe, trocaDeRaca } from "../races/poderes";
import { conclui, devolveProvacao, iniciar, provacaoGuardada, zera } from "../races/provacoes";
import { TRONO, arqDim, ensureGenerated, toSantuario } from "../realm/arquipelago";
import { ALTOS, CRISTAL } from "../realm/encantador";
import { aplicaCabelo } from "../realm/cabelos";
import { aplicaCorpo } from "../realm/corpos";
import { LAIRS } from "../realm/arquipelago";
import { Janela } from "./janela";
import { INGREDIENTES } from "../magia/alquimia_dados";
import { kitPreparos } from "../magia/preparos_efeitos";
import { GRIMORIO, makePage } from "../magia/grimorio";
import { PAGINAS } from "../magia/grimorio_paginas";
import { CLARAO } from "../combat/clarao";
import { VULTO } from "../combat/vulto";
import { MARCAS } from "../combat/marcas";
import { CEDE } from "../combat/cede";
import { RASTRO_LARGO } from "../combat/rastro_largo";
import { previa, telas } from "./conquistas";
import { PECAS, mostraBrilho, recolheBrilho } from "./brilho_compara";
import { Modo, NOME_MODO, RAINHA, limpa, lua, rainhaTeste } from "../magia/rainha_lua";
import { LUA_CEU, luaCeu } from "../magia/lua_ceu";
import { kitArmaduras } from "../realm/armaduras";
import { CASAS } from "../world/casas_bruxa";
import { ritualFingido } from "../world/coven_ritual";
import { desperta } from "../boss/irmas";
import { experimentoTeste, puxaAlavanca, ponto } from "../boss/experimento";
import { LABORATORIO } from "../world/laboratorio_dados";
import { reitorTeste } from "../boss/reitor";
import { LAB_ID, temArte } from "../world/laboratorio";
import { TAG_GUARDA_COVEN, covens } from "../world/coven";
import { ensureNearest, nearbySites, structureSites, prazoDe, LIMITE_BUSCA } from "../world/placement";
import { type ModoLuz, lugarPerto, modoDe, mudaModo } from "../world/lugares_luz";
import { NOME_FASE, NOME_GRUPO, fingeLua, grupoDaFase, textoDaLua } from "../magia/favores";
import { devolveGuardiao, venceGuardiao } from "../world/lugares_poder";
import { IDS_DE_LUGAR, TIPOS_DE_LUGAR } from "../world/lugares_poder_obra";

const PERSONAGEM = "fendas:teste_antes";
const PROVA = "fendas:teste_prova";
const LUGAR = "fendas:teste_volta";

/** o main liga o mesmo caminho do /fendas:irpara (importar o main daqui daria volta) */
export const testeGanchos: { irPara?: (p: Player, tipo: string, forcar?: boolean) => Promise<void> } = {};

export const temPersonagemGuardado = (p: Player) => p.getDynamicProperty(PERSONAGEM) !== undefined;
export const temLugarGuardado = (p: Player) => p.getDynamicProperty(LUGAR) !== undefined;

/** false = não deu para guardar, e então nada deve ser mudado */
export function guardaPersonagem(p: Player): boolean {
  if (temPersonagemGuardado(p)) return true;
  try {
    p.setDynamicProperty(PROVA, provacaoGuardada(p));
    p.setDynamicProperty(PERSONAGEM, JSON.stringify({ d: getData(p), livre: semRequisito.has(p.id) }));
    return true;
  } catch (e) {
    log("teste: não guardei o personagem", p.name, String(e));
    msg(p, "§cNão deu para guardar o seu personagem, então nada foi mudado.");
    return false;
  }
}

export function guardaLugar(p: Player) {
  if (temLugarGuardado(p)) return;
  const l = p.location;
  p.setDynamicProperty(LUGAR, JSON.stringify({ x: l.x, y: l.y, z: l.z, d: p.dimension.id }));
}

/** corpo, barras e desenho acompanham os dados trocados */
function acerta(p: Player) {
  const d = getData(p);
  const r = getRT(p);
  r.vigorApplied = -1;
  applyVigor(p);
  r.cd.clear();
  r.mp = maxMp(d);
  r.st = maxSt(d);
  aplicaCorpo(p);
  aplicaCabelo(p);
}

export function devolvePersonagem(p: Player): boolean {
  const bruto = p.getDynamicProperty(PERSONAGEM);
  if (typeof bruto !== "string") return false;
  const g = JSON.parse(bruto) as { d: PlayerData; livre: boolean };
  encerraForma(p, "troca");
  const d = getData(p) as unknown as Record<string, unknown>;
  for (const k of Object.keys(d)) delete d[k];
  Object.assign(d, g.d);
  markDirty(p);
  saveData(p);
  devolveProvacao(p, p.getDynamicProperty(PROVA) as string | undefined);
  if (g.livre) semRequisito.add(p.id);
  else semRequisito.delete(p.id);
  p.setDynamicProperty(PERSONAGEM, undefined);
  p.setDynamicProperty(PROVA, undefined);
  acerta(p);
  return true;
}

/** devolve o personagem guardado e leva de volta ao lugar de antes; o que não houver fica como está */
export function voltar(p: Player): boolean {
  const era = devolvePersonagem(p);
  const bruto = p.getDynamicProperty(LUGAR);
  if (typeof bruto === "string") {
    const l = JSON.parse(bruto) as Vector3 & { d: string };
    try {
      p.teleport({ x: l.x, y: l.y, z: l.z }, { dimension: world.getDimension(l.d) });
      p.setDynamicProperty(LUGAR, undefined);
    } catch (e) {
      log("teste: não voltei", p.name, String(e));
      msg(p, "§cNão consegui levar você de volta agora. O lugar continua guardado: tente de novo.");
      return false;
    }
  } else if (!era) {
    msg(p, "§7Não há nada guardado para devolver.");
    return false;
  }
  msg(p, era ? "§aVocê voltou a ser como antes dos testes." : "§aDe volta ao lugar de antes.");
  return true;
}

export function enche(p: Player) {
  const r = getRT(p);
  const d = getData(p);
  r.cd.clear();
  r.mp = maxMp(d);
  r.st = maxSt(d);
  r.exhaustedUntil = 0;
  p.getComponent("minecraft:health")?.resetToMaxValue();
}

function da(p: Player, id: string, n = 1) {
  const sobra = p.getComponent("minecraft:inventory")!.container.addItem(new ItemStack(id, n));
  if (sobra) p.dimension.spawnItem(sobra, p.location);
}

/** ingredientes da alquimia (oito de cada) e, na primeira vez, o que montar um caldeirão pede */
export function kitAlquimia(p: Player, raros: boolean) {
  for (const g of INGREDIENTES) if (!!g.raro === raros) da(p, g.id, 8);
  if (!raros) for (const id of ["minecraft:cauldron", "minecraft:water_bucket", "minecraft:campfire"]) da(p, id);
  msg(p, "§aIngredientes na mochila. §7Caldeirão com água sobre a fogueira, e toque nele de mão vazia.");
}

export function comecaProvacao(p: Player, id: string): boolean {
  if (!guardaPersonagem(p)) return false;
  const d = getData(p);
  d.provas = d.provas?.filter((x) => x !== id);
  markDirty(p);
  const nao = iniciar(p, id, p.location, true);
  if (nao) msg(p, `§c${nao}`);
  return !nao;
}
export function concluiProvacao(p: Player) {
  if (guardaPersonagem(p) && !conclui(p)) msg(p, "§7Não há provação para concluir.");
}
export function zeraProvacoes(p: Player) {
  if (!guardaPersonagem(p)) return;
  zera(p);
  msg(p, "§eProvações zeradas.");
}

export function liberaPoderes(p: Player): boolean {
  if (!getData(p).race) return msg(p, "§7Escolha um povo primeiro, aqui mesmo em Poderes."), false;
  if (!guardaPersonagem(p)) return false;
  getData(p).poderesLivres = true;
  markDirty(p);
  msg(p, "§aTodos os poderes do seu povo estão liberados no Emblema.");
  return true;
}
export function trocaPovo(p: Player, raca: string): boolean {
  if (!RACE_BY_ID.has(raca) || !guardaPersonagem(p)) return false;
  trocaDeRaca(p, raca, true);
  getData(p).poderesLivres = true;
  markDirty(p);
  acerta(p);
  msg(p, `§aAgora você é do povo ${RACE_BY_ID.get(raca)!.name}, com os poderes liberados. §7Seu personagem de antes está guardado.`);
  return true;
}

export function chamaFamiliar(p: Player, k: Familiar): boolean {
  if (!guardaPersonagem(p)) return false;
  semRequisito.add(p.id);
  conquista(p, k);
  delete getData(p).familiares!.caidos[k];
  enche(p);
  return chamar(p, k);
}

export function preparaLuta(p: Player): boolean {
  if (!guardaPersonagem(p)) return false;
  const d = getData(p);
  if (d.lvl < 20) {
    d.lvl = 20;
    d.xp = 0;
    d.pts = Math.max(0, 38 - Object.values(d.bonus).reduce((s, v) => s + v, 0));
    markDirty(p);
    applyVigor(p);
  }
  const eq = p.getComponent("minecraft:equippable")!;
  for (const [vaga, id] of [
    [EquipmentSlot.Head, "minecraft:iron_helmet"],
    [EquipmentSlot.Chest, "minecraft:iron_chestplate"],
    [EquipmentSlot.Legs, "minecraft:iron_leggings"],
    [EquipmentSlot.Feet, "minecraft:iron_boots"],
  ] as const)
    if (!eq.getEquipment(vaga)) eq.setEquipment(vaga, new ItemStack(id, 1));
  for (const [id, n] of [
    ["minecraft:iron_sword", 1],
    ["minecraft:bow", 1],
    ["minecraft:arrow", 64],
    ["minecraft:cooked_beef", 32],
    ["fendas:pocao_cura_2", 4],
    ["fendas:pocao_mana", 4],
    ["fendas:pocao_folego", 4],
  ] as const)
    da(p, id, n);
  enche(p);
  msg(p, "§aPronto para lutar. §7Os pontos de atributo estão livres no Diário.");
  return true;
}

export async function levaAoEncantador(p: Player) {
  if (!guardaPersonagem(p)) return;
  guardaLugar(p);
  msg(p, "§7Indo ao Santuário...");
  await ensureGenerated();
  if (!p.isValid) return;
  await toSantuario(p);
  if (!p.isValid) return;
  p.teleport({ x: -5.5, y: 101, z: 1.5 }, { dimension: arqDim(), facingLocation: { x: -7.5, y: 102, z: 1.5 } });
  semRequisito.add(p.id);
  da(p, "minecraft:iron_sword");
  for (const m of new Set(Object.values(ALTOS).map((a) => a.material))) da(p, m, 4);
  da(p, CRISTAL, 40);
  msg(p, "§aO Encantador está à sua frente. §7Segure a arma e fale com ele. Requisitos de atributo liberados.");
}

export interface Chefe {
  nome: string;
  /** tipo de construção (o mesmo do /fendas:irpara) */
  tipo?: string;
  /** ponto no Arquipélago */
  em?: () => Vector3;
}
const ninho = (id: string) => () => {
  const q = LAIRS.find((l) => l.id === id)!.pos;
  return { x: q.x, y: q.y + 2, z: q.z };
};
export const CHEFES: Chefe[] = [
  { nome: "Capitão Bandido", tipo: "forte_bandidos" },
  { nome: "Guardião de Gelo", tipo: "dungeon_cripta_neve" },
  { nome: "Devorador da Selva", tipo: "dungeon_templo_selva" },
  { nome: "Clériga Corrompida", tipo: "dungeon_cripta_afundada" },
  { nome: "Rei Sitiado", tipo: "castelo_ruinas" },
  { nome: "Matriarca do Ninho", em: ninho("matriarca_ninho") },
  { nome: "Vagoneta Devoradora", em: ninho("vagoneta_devoradora") },
  { nome: "Rainha de Mel-Cristal", em: ninho("rainha_mel_cristal") },
  { nome: "Zéfira", em: () => ({ x: TRONO.c.x, y: TRONO.c.y + 3, z: TRONO.c.z + 12 }) },
];

export async function levaAoChefe(p: Player, c: Chefe) {
  guardaLugar(p);
  if (c.tipo) await testeGanchos.irPara?.(p, c.tipo);
  else {
    await ensureGenerated();
    if (!p.isValid) return;
    // queda lenta: o ponto da arena pode ficar um pouco acima do chão
    p.addEffect("slow_falling", 200, { showParticles: false });
    p.teleport(c.em!(), { dimension: arqDim() });
  }
  if (p.isValid) enche(p);
}

export async function levaAAcademia(p: Player) {
  guardaLugar(p);
  await testeGanchos.irPara?.(p, "academia_magia");
  if (p.isValid) enche(p);
}

/** a casa de bruxa mais próxima, das três; se uma não achar terreno, tenta a seguinte */
export async function levaACasaDeBruxa(p: Player) {
  guardaLugar(p);
  // as já erguidas primeiro (inclusive as de teste), depois a candidata mais próxima
  const erguida = (tipo: string) => structureSites().some((s) => s.type === tipo && s.status === "done");
  const perto = (tipo: string) => (erguida(tipo) ? -1 : Math.min(1e9, ...nearbySites(p.location, { type: tipo, regions: 2 }).map((s) => s.dist)));
  const ordem = CASAS.map((c) => c.tipo).sort((a, b) => perto(a) - perto(b));
  msg(p, "§7Procurando uma casa de bruxa... §8(até 1 min e meio)");
  // um prazo só para as três: cada uma leva um terço dele
  let achou: string | undefined;
  for (const tipo of ordem) {
    if (!p.isValid) return;
    if (await ensureNearest(tipo, p.location, prazoDe(Math.floor(LIMITE_BUSCA / ordem.length)))) {
      achou = tipo;
      break;
    }
  }
  if (!p.isValid) return;
  if (achou) await testeGanchos.irPara?.(p, achou);
  else {
    msg(p, "§cNão achei casa de bruxa por aqui. §7Rode de novo (a busca continua) ou use Construir fora do bioma.");
    return menuForcar(p);
  }
  if (p.isValid) enche(p);
}

/** só teste: ergue no terreno próximo, mesmo sem o bioma (a geração natural não faz isto) */
export function menuForcar(p: Player) {
  const opcoes = [...CASAS.map((c) => [c.tipo, c.tipo.replace("casa_bruxa_", "Casa de bruxa: ")]), ["coven", "Coven"]];
  return escolhe(p, "Construir fora do bioma", "Ergue no melhor terreno perto de você, sem passar por cima de construção. Use só se a busca não achar.", opcoes.map(([tipo, nome]): Opcao => [nome, async () => {
    guardaLugar(p);
    await testeGanchos.irPara?.(p, tipo, true);
    if (p.isValid) enche(p);
  }]));
}

export async function levaAoCoven(p: Player) {
  guardaLugar(p);
  await testeGanchos.irPara?.(p, "coven");
  if (p.isValid) enche(p);
}

/** até a casa alquímica ou o círculo druida mais próximo (constrói se ainda não existir) */
export async function levaAoEnsino(p: Player, tipo: "casa_alquimica" | "circulo_druida") {
  guardaLugar(p);
  await testeGanchos.irPara?.(p, tipo);
  if (p.isValid) enche(p);
}

/** leva ao coven, tira os cultistas e deixa o fogo acordado: falta só agachar junto dele */
export async function preparaIrmas(p: Player) {
  await levaAoCoven(p);
  if (!p.isValid) return;
  const s = covens(true).sort((a, b) => Math.hypot(a.center.x - p.location.x, a.center.z - p.location.z) - Math.hypot(b.center.x - p.location.x, b.center.z - p.location.z))[0];
  if (!s) return msg(p, "§cNão achei um coven. Tente de novo daqui a pouco.");
  for (const e of p.dimension.getEntities({ tags: [TAG_GUARDA_COVEN], location: s.center, maxDistance: 90 })) e.remove();
  desperta(s, true);
  msg(p, "§aCoven limpo e fogo acordado. §7Entre, fique em sobrevivência e agache junto ao fogo verde.");
}

/** arena de teste onde você está (piso plano de 45 x 45 em volta): ele vem de 18 blocos ao sul e a alavanca é puxada por você */
export function chamaExperimento(p: Player) {
  const c = { x: Math.floor(p.location.x) + 0.5, y: Math.floor(p.location.y), z: Math.floor(p.location.z) + 0.5 };
  for (const L of [...experimentoTeste.lutas.values()]) experimentoTeste.acaba(L);
  experimentoTeste.sitios.length = 0;
  const s = { key: "teste", center: c };
  experimentoTeste.sitios.push(s);
  enche(p);
  puxaAlavanca(p, ponto(s, LABORATORIO.alavanca));
}

/** salão de teste no chão plano onde você está: ele fica sentado adiante, com a vela na frente; é tocar nela */
export function chamaReitor(p: Player) {
  const s = { key: "teste", center: { x: Math.floor(p.location.x) + 0.5, y: Math.floor(p.location.y), z: Math.floor(p.location.z) + 9.5 } };
  for (const L of [...reitorTeste.lutas.values()]) reitorTeste.acaba(L);
  reitorTeste.sitios.length = 0;
  reitorTeste.sitios.push(s);
  reitorTeste.quieto.delete(s.key);
  enche(p);
  reitorTeste.cuida();
  msg(p, "§7Ele está sentado logo adiante. Toque a vela para começar.");
}

export async function levaAoLaboratorio(p: Player) {
  msg(p, "§7Procurando um laboratório... §8(pode levar um minuto)");
  await testeGanchos.irPara?.(p, LAB_ID);
}

/** finge noite de ritual no coven (liga e desliga); a lua e a hora do mundo não mudam */
export function fingeRitual(p: Player) {
  ritualFingido.ligado = !ritualFingido.ligado;
  msg(p, ritualFingido.ligado ? "§aNoite de ritual fingida: no coven o fogo cresce e as velas acendem em até 2 segundos." : "§7Acabou o fingimento: o coven volta a seguir a lua.");
}

export async function levaAAbadia(p: Player) {
  guardaLugar(p);
  await testeGanchos.irPara?.(p, "abadia_alagada");
  if (p.isValid) enche(p);
}

/** seis magias da Academia, atributos liberados e um cajado: falta só falar com o Mestre de Feitiços */
export function liberaProva(p: Player): boolean {
  if (!guardaPersonagem(p)) return false;
  semRequisito.add(p.id);
  const d = getData(p);
  d.learned = d.learned?.filter((x) => x !== "meteoro");
  for (const id of magiasDe("academia").slice(0, 6)) learn(p, id);
  d.equip = [...magiasDe("academia").slice(0, 6), ...(d.equip ?? [])].slice(0, Math.max(3, d.equip?.length ?? 0));
  markDirty(p);
  da(p, "fendas:cajado_erudito");
  enche(p);
  msg(p, "§aProva liberada. §7Fale com o Mestre de Feitiços na Academia, com o cajado na mão principal.");
  return true;
}

/** vira Bardo, com os quatro instrumentos, todas as canções e sem exigência de atributo */
export function kitBardo(p: Player): boolean {
  if (!guardaPersonagem(p)) return false;
  semRequisito.add(p.id);
  setClass(p, "bardo");
  const cancoes = ["estrondo", "marcha_trovao", "canto_abrigo", "coro_hipnotico", "acalanto", "grande_final"];
  for (const id of cancoes) learn(p, id);
  const d = getData(p);
  d.equip = [...cancoes];
  markDirty(p);
  for (const id of ["violino_tempestade", "tambores_tempestade", "sinos_carrilhao", "harpa_fiandeira"]) da(p, `fendas:${id}`);
  enche(p);
  msg(p, "§aKit do Bardo. §7Golpear toca; Agachar e golpear prepara o forte; usar lança a canção; Agachar e usar troca.");
  return true;
}

/** a missão de exemplo do motor (travessia com a Trilha de Gelo), aqui mesmo; um segundo operador perto entra junto */
export function testaTravessia(p: Player): boolean {
  if (missaoDe(p)) return desistir(p);
  if (!guardaPersonagem(p)) return false;
  semRequisito.add(p.id);
  const d = getData(p);
  d.learned = d.learned?.filter((x) => x !== "trilha_gelo");
  d.equip = d.equip?.filter((x) => x !== "trilha_gelo");
  d.conquistas = d.conquistas?.filter((x) => x !== "trilha_gelo");
  markDirty(p);
  // o cajado entra na mão sem sumir com o que estava nela
  if (!CATALYSTS[mainhand(p)?.typeId ?? ""]) {
    const eq = p.getComponent("minecraft:equippable")!;
    const tinha = eq.getEquipment(EquipmentSlot.Mainhand);
    eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_aprendiz", 1));
    const sobra = tinha && p.getComponent("minecraft:inventory")!.container.addItem(tinha);
    if (sobra) p.dimension.spawnItem(sobra, p.location);
  }
  enche(p);
  const nao = iniciaMissao(p, "trilha_gelo", { lugar: "teste:travessia", teste: true });
  if (nao) msg(p, `§c${nao}`);
  return !nao;
}

const LUGAR_DE_LICAO: [string, Destino[]][] = [
  ["Academia", ["academia", "prova_final"]],
  ["Abadia", ["abadia"]],
  ["Casa Torta (Zulmira)", ["casa_torta"]],
  ["Casa do Toco (Vó Candeia)", ["casa_toco"]],
  ["Palafita (Taboa)", ["palafita"]],
  ["Coven", ["coven"]],
  ["Alquimista (Silvério)", ["alquimista"]],
  ["Círculo druida (Aroeira)", ["circulo_druida"]],
  ["Mestres de vila", ["vila_shadar", "vila_feerico", "vila_ventano"]],
  ["Guardas de vila", ["guarda"]],
];
const ARMA_DE_TESTE: Record<string, string> = {
  sword: "minecraft:iron_sword", melee: "minecraft:iron_sword", axe: "minecraft:iron_axe", mace: "minecraft:mace", spear: "minecraft:iron_spear", bow: "minecraft:bow",
  trident: "minecraft:trident", dagger: "fendas:adaga_ferro", katana: "fendas:katana_ferro", greatsword: "fendas:espadona_ferro", shortsword: "fendas:espada_curta_ferro", hatchet: "fendas:machadinha_ferro", gauntlet: "fendas:luvas_ferro",
};
const CATALISADOR: Record<string, string> = { milagre: "fendas:selo_sagrado", cancao: "fendas:violino_tempestade" };

/** põe na mão sem sumir com o que estava nela */
function naMao(p: Player, id: string, vaga = EquipmentSlot.Mainhand) {
  const eq = p.getComponent("minecraft:equippable")!;
  const tinha = eq.getEquipment(vaga);
  if (tinha?.typeId === id) return;
  eq.setEquipment(vaga, new ItemStack(id, 1));
  const sobra = tinha && p.getComponent("minecraft:inventory")!.container.addItem(tinha);
  if (sobra) p.dimension.spawnItem(sobra, p.location);
}

/** uma lição aqui mesmo, com a ferramenta na mão; o personagem de antes fica guardado */
export function testaLicao(p: Player, id: string): boolean {
  if (missaoDe(p)) desistir(p);
  if (!guardaPersonagem(p)) return false;
  semRequisito.add(p.id);
  const d = getData(p);
  d.learned = d.learned?.filter((x) => x !== id);
  d.equip = d.equip?.filter((x) => x !== id);
  d.conquistas = d.conquistas?.filter((x) => x !== id);
  markDirty(p);
  const m = SKILLS[id];
  if (m.school === "tecnica") naMao(p, ARMA_DE_TESTE[m.weapon ?? "melee"] ?? "minecraft:iron_sword");
  else if (id === "arma_mudada") {
    naMao(p, "minecraft:iron_sword");
    naMao(p, "fendas:cajado_aprendiz", EquipmentSlot.Offhand);
  } else naMao(p, CATALISADOR[m.school] ?? "fendas:cajado_aprendiz");
  enche(p);
  const nao = testaMissao(p, id);
  if (nao) msg(p, `§c${nao}`);
  return !nao;
}

const menuLicoes = (p: Player) =>
  escolhe(p, "Lições", "Começa aqui mesmo, num lugar aberto. Seu personagem de antes fica guardado: use Voltar para onde estava.", [
    ...(missaoDe(p) ? [["Desistir da lição em curso", () => void desistir(p)] as Opcao] : []),
    ...LUGAR_DE_LICAO.map(([nome, destinos]): Opcao => [nome, () => escolhe(p, nome, "Escolha a lição.", missoesDeTeste().filter((x) => destinos.includes(x.destino)).map((x): Opcao => [
      x.rotulo,
      () => (x.surpresa ? escolhe(p, "Lição surpresa", "§eIsto revela algo que era para descobrir jogando.", [["Começar assim mesmo", () => testaLicao(p, x.id)], ["Voltar", () => menuLicoes(p)]]) : testaLicao(p, x.id)),
    ]))]),
  ]);

/** loja, Diário e fichas como ficarão com a chave ligada, só para quem pediu: nada do personagem nem do mundo muda */
export function previaConquistas(p: Player, liga = !previa.has(p.id)) {
  if (liga) previa.add(p.id);
  else previa.delete(p.id);
  msg(p, liga ? "§ePrévia ligada só para você. §7Mercador, Diário e fichas mostram a regra nova. Comprar gasta Penas de verdade. Aulas, baús e chefes seguem como antes." : "§7Prévia desligada.");
}
const menuPrevia = (p: Player) =>
  escolhe(p, "Conquistar", "Vale só para você, até o mundo fechar.", [
    ["Ver o Mercador novo", () => (previaConquistas(p, true), telas.loja?.(p))],
    ["Ver o Diário novo", () => (previaConquistas(p, true), telas.diario?.(p))],
    [previa.has(p.id) ? "Desligar a prévia" : "Ligar a prévia", () => previaConquistas(p)],
  ]);

const menuBrilho = (p: Player) =>
  escolhe(p, "Comparar brilho", "Cada peça aparece em três versões, A, B e C. Veja à noite, com o Vibrant Visuals, sem luz na mão.", [
    ["Todas em volta de mim", () => mostraBrilho(p)],
    ["Uma peça na minha frente", () => escolhe(p, "Comparar brilho", "Escolha a peça.", Object.entries(PECAS).map(([k, [nome]]): Opcao => [nome, () => mostraBrilho(p, k)]))],
    ["Fazer meia-noite", () => (world.setTimeOfDay(18000), menuBrilho(p))],
    ["Tirar e dizer o que era cada letra", () => recolheBrilho(p)],
  ]);

/** 0.16.0: cada efeito novo do impacto liga e desliga na hora, para comparar com o de antes; vale para todos no servidor */
const IMPACTO_NOVO: [string, { ligado: boolean }][] = [
  ["Clarão branco no alvo", CLARAO],
  ["Corte no cenário", MARCAS],
  ["Vulto na esquiva", VULTO],
  ["Inimigo que cede ao golpe", CEDE],
  ["Rastro largo", RASTRO_LARGO],
];
const menuImpacto = (p: Player): unknown =>
  escolhe(p, "Comparar impacto", "Toque para ligar ou desligar. Vale para todos no servidor, até ele reiniciar.", IMPACTO_NOVO.map(([nome, o]): Opcao => [`${nome}: ${o.ligado ? "ligado" : "desligado"}`, () => {
    o.ligado = !o.ligado;
    return menuImpacto(p);
  }]));

const NOME_LUGAR: Record<string, string> = { castelo: "Castelo", forte: "Forte", acampamento: "Acampamento", cripta_neve: "Cripta da neve", cripta_afundada: "Cripta afundada" };
const MODOS_LUZ: [ModoLuz, string, string][] = [
  ["antes", "Como era antes", "a de antes"],
  ["atual", "Como está hoje", "a de hoje"],
  ["contraste", "Com mais sombra", "a com mais sombra"],
];

/** troca a luz do lugar em que se está, para comparar; a janela volta a cada toque */
export function menuLuz(p: Player): unknown {
  const s = isOverworld(p.dimension) ? lugarPerto(p.location) : undefined;
  if (!s) return msg(p, "§7Você está longe dos lugares que dá para comparar. Chegue perto de um castelo, forte, acampamento, cripta ou vila.");
  const nome = NOME_LUGAR[s.raceId] ?? `Vila ${RACE_BY_ID.get(s.raceId)?.name ?? ""}`;
  const atual = modoDe(s);
  return escolhe(p, "Comparar luz do lugar", `${nome}. Ligada agora: §e${MODOS_LUZ.find((m) => m[0] === atual)![2]}§r. A troca leva alguns segundos e vale para todos neste lugar.`,
    MODOS_LUZ.map(([modo, rotulo]): Opcao => [modo === atual ? `${rotulo} (ligada)` : rotulo, () => {
      mudaModo(s, modo);
      return menuLuz(p);
    }]));
}

/** o Grimório e uma página de cada tipo (combinação, dica e história); o que já houver na mochila não se repete */
export function kitGrimorio(p: Player, tipo?: "c" | "d" | "h") {
  if (!tipo) return void (da(p, GRIMORIO), msg(p, "§aGrimório entregue. §7Use-o para abrir."));
  const pg = PAGINAS.filter((q) => q.id.startsWith(tipo + "_"));
  const falta = pg.find((q) => !getData(p).grimorio?.paginas?.includes(q.id)) ?? pg[0];
  const sobra = p.getComponent("minecraft:inventory")!.container.addItem(makePage(falta.id));
  if (sobra) p.dimension.spawnItem(sobra, p.location);
  msg(p, `§aPágina entregue: §f${falta.titulo}`);
}
const menuGrimorio = (p: Player) =>
  escolhe(p, "Grimório", "As páginas entram no seu Grimório quando usadas.", [
    ["Receber o Grimório", () => kitGrimorio(p)],
    ["Página de combinação", () => kitGrimorio(p, "c")],
    ["Página de dica", () => kitGrimorio(p, "d")],
    ["Página de história", () => kitGrimorio(p, "h")],
  ]);

// ======================= janela =======================
type Opcao = [string, () => unknown];
async function escolhe(p: Player, titulo: string, corpo: string, opcoes: Opcao[]) {
  const f = new Janela().title(titulo).body(corpo).compacta();
  for (const [t] of opcoes) f.button(t);
  const r = await f.show(p);
  if (!r.canceled && r.selection !== undefined && p.isValid) await opcoes[r.selection]?.[1]();
}

function provacoes(p: Player) {
  const d = getData(p);
  if (!d.race) return msg(p, "§7Escolha um povo primeiro, em Poderes.");
  const lista = poderesDe(d.race).filter((q) => q.ordem > 1);
  return escolhe(p, "Provação", "Escolha qual começar. Concluir e zerar valem para a sua provação.", [
    ...lista.map((q): Opcao => [`${q.name}${d.provas?.includes(q.id) ? " (cumprida)" : ""}`, () => comecaProvacao(p, q.id)]),
    ["Concluir a atual", () => concluiProvacao(p)],
    ["Zerar todas", () => zeraProvacoes(p)],
  ]);
}

const poderes = (p: Player) =>
  escolhe(p, "Poderes", "Trocar de povo guarda o seu personagem inteiro antes.", [
    ["Liberar todos do meu povo", () => liberaPoderes(p)],
    ...RACES.map((r): Opcao => [`Virar ${r.name}`, () => trocaPovo(p, r.id)]),
    ["Voltar ao meu personagem", () => void (devolvePersonagem(p) ? msg(p, "§aSeu personagem voltou a ser o de antes.") : msg(p, "§7Não há personagem guardado."))],
  ]);

/** o conjunto da Rainha no modo pedido, com o item para lutar e os descansos zerados */
export function vesteRainha(p: Player, modo: Modo) {
  if (!guardaPersonagem(p)) return;
  const eq = p.getComponent("minecraft:equippable")!;
  const inv = p.getComponent("minecraft:inventory")!.container;
  for (const slot of [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet]) {
    const it = eq.getEquipment(slot);
    if (!it || it.typeId.startsWith("fendas:arm_rainha_lua")) continue;
    const sobra = inv.addItem(it);
    if (sobra) p.dimension.spawnItem(sobra, p.location);
    eq.setEquipment(slot);
  }
  kitArmaduras(p, RAINHA.conjunto);
  getData(p).rainha = modo;
  markDirty(p);
  limpa(p.id);
  rainhaTeste.viradas.delete(p.id);
  rainhaTeste.descansos.delete(p.id);
  da(p, modo === "sangue" ? "minecraft:diamond_sword" : "fendas:cajado_erudito");
  enche(p);
  msg(p, `§e${NOME_MODO[modo]} vestida. §7Virar a Lua está no cajado e, no Sangue, também na arma de perto.`);
}

const faseDoJogo = lua.fase;
/** liga a lua vermelha e acerta o encaixe sobre a lua do jogo; a janela volta a cada toque */
function menuLuaVermelha(p: Player): unknown {
  const n = (v: number) => (Math.round(v * 10) / 10).toString().replace(".", ",");
  const passo = (nome: string, k: "angulo" | "desvio" | "raio" | "distancia", d: number): Opcao => [nome, () => {
    LUA_CEU[k] = Math.round((LUA_CEU[k] + d) * 10) / 10;
    return menuLuaVermelha(p);
  }];
  const cheia = lua.fase !== faseDoJogo;
  return escolhe(p, "Lua vermelha", `Vale até o mundo fechar. Anote os números quando encaixar.\nÂngulo: ${n(LUA_CEU.angulo)}  Lado: ${n(LUA_CEU.desvio)}\nTamanho: ${n(LUA_CEU.raio)}  Distância: ${n(LUA_CEU.distancia)}`, [
    [luaCeu.forcada ? "Desligar a lua vermelha" : "Ligar a lua vermelha", () => {
      luaCeu.forcada = !luaCeu.forcada;
      return menuLuaVermelha(p);
    }],
    ["Fazer meia-noite", () => {
      world.setTimeOfDay(18000);
      return menuLuaVermelha(p);
    }],
    ["Fazer começo da noite", () => {
      world.setTimeOfDay(13800);
      return menuLuaVermelha(p);
    }],
    passo("Mais adiante no céu", "angulo", 1),
    passo("Mais atrás no céu", "angulo", -1),
    passo("Para um lado", "desvio", 1),
    passo("Para o outro", "desvio", -1),
    passo("Maior", "raio", 0.3),
    passo("Menor", "raio", -0.3),
    passo("Mais longe", "distancia", 8),
    passo("Mais perto", "distancia", -8),
    [cheia ? "Parar de fingir lua cheia" : "Fingir lua cheia (reforço)", () => {
      lua.fase = cheia ? faseDoJogo : () => 0;
      return menuLuaVermelha(p);
    }],
  ]);
}

/** finge a fase, de noite, sem mexer na hora do mundo */
function menuFases(p: Player): unknown {
  const volta = (fase?: number) => (fingeLua(fase), msg(p, fase === undefined ? "§7Acabou o fingimento: vale o céu de verdade." : "§aFingindo de noite (a hora do mundo não muda)."), msg(p, textoDaLua(p)));
  return escolhe(p, "Fases da lua", textoDaLua(p), [...NOME_FASE.map((n, i): Opcao => [`${n}: ${NOME_GRUPO[grupoDaFase(i)]}`, () => volta(i)]), ["Desligar o fingimento", () => volta()]]);
}

/** chama um mago à frente; `duelo` põe os dois rivais um diante do outro */
export function chamaMago(p: Player, qual: "mago_andarilho" | "mago_brasa" | "mago_geada" | "duelo") {
  if (qual === "mago_andarilho") return void invocaAndarilho(p);
  const v = p.getViewDirection();
  const L = Math.hypot(v.x, v.z) || 1;
  const a = (d: number, l: number) => ({ x: p.location.x + (v.x / L) * d - (v.z / L) * l, y: p.location.y, z: p.location.z + (v.z / L) * d + (v.x / L) * l });
  if (qual !== "duelo") return void spawnMob(p.dimension, qual, a(10, 0), { tag: "fendas_teste" });
  spawnMob(p.dimension, "mago_brasa", a(16, 6), { tag: "fendas_teste" });
  spawnMob(p.dimension, "mago_geada", a(16, -6), { tag: "fendas_teste" });
}

export function menuTeste(p: Player) {
  const guardado = temPersonagemGuardado(p)
    ? "§bSeu personagem de antes está guardado.§r Voltar o devolve, e o que mudou depois se perde (os itens ficam)."
    : "O que mudar o seu personagem guarda como ele está antes.";
  return escolhe(p, "Testes", guardado, [
    ["Grimório e páginas", () => menuGrimorio(p)],
    ["Comparar impacto (0.16)", () => menuImpacto(p)],
    ["Comparar brilho", () => menuBrilho(p)],
    ["Comparar luz do lugar", () => menuLuz(p)],
    ["Provação", () => provacoes(p)],
    ["Poderes", () => poderes(p)],
    ["Encantador", () => levaAoEncantador(p)],
    ["Familiares", () => escolhe(p, "Familiares", "Chama o escolhido para o seu lado.", IDS.map((k): Opcao => [FAMILIARES[k].nome, () => chamaFamiliar(p, k)]))],
    ["Chefes", () => escolhe(p, "Chefes", "Leva até a arena, com vida, mana e recargas cheias.", CHEFES.map((c): Opcao => [c.nome, () => levaAoChefe(p, c)]))],
    ["Preparar para lutar", () => preparaLuta(p)],
    ["Alquimia (caldeirão)", () => escolhe(p, "Alquimia", "Só entrega coisas; nada do seu personagem muda.", [
      ["Ingredientes comuns", () => kitAlquimia(p, false)],
      ["Ingredientes raros", () => kitAlquimia(p, true)],
    ])],
    ["Rainha da Lua", () => escolhe(p, "Rainha da Lua", "Veste o conjunto no modo escolhido. As peças que você usava vão para a mochila.", (["radiante", "sangue"] as const).map((m): Opcao => [NOME_MODO[m], () => vesteRainha(p, m)]))],
    ["Lua vermelha e lua cheia", () => menuLuaVermelha(p)],
    ["Fases da lua (magias)", () => menuFases(p)],
    ["Lugar de poder mais próximo", () => escolhe(p, "Lugar de poder", "Vale para o lugar construído mais próximo.", [
      ["Vencer o guardião", () => msg(p, venceGuardiao(p))],
      ["Devolver o guardião", () => msg(p, devolveGuardiao(p))],
    ])],
    ["Magos do mundo", () => escolhe(p, "Magos do mundo", "Aparece à sua frente. Para lutar, use antes Preparar para lutar, em sobrevivência.", [
      ["Andarilho (pacífico)", () => chamaMago(p, "mago_andarilho")],
      ["Mago da Brasa", () => chamaMago(p, "mago_brasa")],
      ["Mago da Geada", () => chamaMago(p, "mago_geada")],
      ["Os dois rivais", () => chamaMago(p, "duelo")],
    ])],
    ["Kit do Bardo", () => kitBardo(p)],
    ["Preparos da Alquimia", () => escolhe(p, "Preparos", "Um de cada preparo na mochila.", [1, 2, 3].map((n): Opcao => [`Força ${"I".repeat(n)}`, () => kitPreparos(p, n)]))],
    ["Ir à Academia mais próxima", () => levaAAcademia(p)],
    ["Liberar a prova da Academia", () => liberaProva(p)],
    ["Ir à Abadia mais próxima", () => levaAAbadia(p)],
    ["Ir à casa de bruxa mais próxima", () => levaACasaDeBruxa(p)],
    ["Lugares de poder", () => escolhe(p, "Lugares de poder", "Leva ao mais próximo; se ainda não existir, ele é construído.", IDS_DE_LUGAR.map((id): Opcao => [TIPOS_DE_LUGAR[id].nome, () => {
      guardaLugar(p);
      return testeGanchos.irPara?.(p, id);
    }]))],
    ["Ir ao coven mais próximo", () => levaAoCoven(p)],
    ["Construir fora do bioma", () => menuForcar(p)],
    ["As Três Irmãs (coven pronto)", () => preparaIrmas(p)],
    ["O Experimento (em chão plano, aqui)", () => chamaExperimento(p)],
    ["O Reitor (em chão plano, aqui)", () => chamaReitor(p)],
    ["Ir à Academia (o Reitor fica na ala em ruínas)", () => testeGanchos.irPara?.(p, "academia_magia")],
    ...(temArte() ? [["Ir ao laboratório mais próximo", () => levaAoLaboratorio(p)] as [string, () => unknown]] : []),
    ["Ir ao alquimista mais próximo", () => levaAoEnsino(p, "casa_alquimica")],
    ["Ir ao círculo druida mais próximo", () => levaAoEnsino(p, "circulo_druida")],
    [ritualFingido.ligado ? "Parar de fingir a noite de ritual" : "Fingir noite de ritual", () => fingeRitual(p)],
    [missaoDe(p) ? "Desistir da missão" : "Missão de exemplo: travessia", () => testaTravessia(p)],
    ["Lições (conquistar)", () => menuLicoes(p)],
    ["Prévia: conquistar em vez de comprar", () => menuPrevia(p)],
    ["Voltar para onde estava", () => voltar(p)],
  ]);
}

system.beforeEvents.startup.subscribe((ev) => {
  ev.customCommandRegistry.registerCommand(
    { name: "fendas:teste", description: "Prepara em um toque os testes que faltam (admin)", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) => {
      const p = origin.sourceEntity;
      if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
      system.run(() => void Promise.resolve(menuTeste(p as Player)).catch((e) => log("teste:", String(e))));
      return { status: CustomCommandStatus.Success };
    },
  );
});
