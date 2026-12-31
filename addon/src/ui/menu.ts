import { botaoMiraDe, defineBotaoMira } from "../combat/lockon";
import { NOME_ABADIA } from "../world/abadia_nome";
import { NOME_COVEN } from "../world/coven_ritual";
import { opcoesExtras } from "../magia/ajustes";
import { definePvp, pvpLigado } from "../combat/pvp";
import { EquipmentSlot, ItemStack, Player, system } from "@minecraft/server";
import { Janela } from "./janela";
import { confirmaCompra } from "./ficha";
import { Linha, escolhe } from "./escolha";
import { Estrela, diario } from "./diario";
import { abaAlquimia } from "./diario_alquimia";
import { abaConquistas, comChave, telas } from "./conquistas";
import { vendidas } from "../build/fontes";
import { diarioMissao } from "../quests/etapas";
import { ATTR_KEYS, ATTR_NAMES, AttrKey, getData, markDirty } from "../core/data";
import { DIM_ARQ, distXZ, msg, playersNear, showTitle } from "../core/util";
import { CLASSES, CLASS_BY_ID, UNLOCK_LEVELS, vidaDaOrigem } from "../classes/defs";
import { ABILITIES, FUTURE_NAMES } from "../classes/abilities";
import "../magia/elementos"; // a loja lê os nomes ao carregar
import "../magia/bardo_cancoes";
import "../magia/luz_sombra";
import "../magia/bencaos";
import "../magia/barreiras_magias";
import "../magia/veu";
import "../magia/selos";
import "../magia/transmutacao";
import "../magia/adivinhacao";
import "../magia/necromancia";
import "../magia/tempo";
import "../magia/vida";
import "../magia/ilusao";
import { paginaFamiliares } from "./gancho_familiares";
import { applyVigor, getRT, maxMp, maxSt, setClass, total, xpToNext } from "../combat/state";
import { ATTR_MAX } from "../combat/curva";
import { claimQuest, ensureDaily, questProgressText, rerollQuest } from "../quests/quests";
import { KeyInfo, MODIFIERS, makeKey, readKey } from "../core/items";
import { SANT } from "../realm/arquipelago";
import { startExpedition } from "../dungeon/expedicao";
import { RACES, RACE_BY_ID, RaceDef } from "../races/defs";
import { oficiosMenu } from "./oficios_menu";
import { cameraTrava, setCameraTrava } from "../combat/camera_acao";
import { danoReal } from "../combat/combat";
import { CAMERA_LABEL, getCameraMode, setCameraMode } from "../core/camera";
import { cameraPelaArma, setCameraPelaArma } from "../combat/camera_arma";
import { feelEnabled, setFeelEnabled } from "../combat/feel";
import { isAnimEnabled, setAnimEnabled } from "../combat/anim";
import { ato1Text } from "../quests/ato1";
import { activeChainLines } from "../quests/chains";
import { notasEstrada } from "../quests/nomades";
import { repBar } from "../races/reputation";
import { falta, poderesDe, trocaDeRaca } from "../races/poderes";
import { nearbySites } from "../world/placement";
import { LAB_ID, LAB_NOME, temArte } from "../world/laboratorio";
import { ondeAprende, precoDaMagia } from "../magia/onde_aprende";
import { maestriaMenu } from "./maestria";
import { recargaInicial } from "../magia/maestria";
import { ashSkill, engrave, makeAsh, weaponArt, weaponOk, MAX_STONES, ORIGIN_EXTRA, ORIGIN_KIT, ORIGIN_SKILL, SKILLS, WEAPON_NAMES, atRestPlace, learn, makeScroll, migrate, missingReq, originKit, slots } from "../build/memory";
import { VARINHAS } from "../magia/varinhas_dados";
import { CATALYSTS, SCHOOL_NAME, bonusArma, catalystFor, fmtScaling, mainhand, weaponKind, weaponScaling } from "../build/scaling";
import { ARTEFATOS, CENTELHA, PRECO_ARTEFATO, makeArtefato } from "../magia/artefatos_dados";
import { aoTrocarPovo, aparenciaFeita, criador } from "./criador";
import { VASSOURAS, makeVassoura, vassouraDoItem } from "../magia/vassouras_dados";
import { custoMana } from "../classes/abilities";
import { lugarMaisProximo, textoDasBencaos } from "../world/lugares_poder";

// ---------------- paleta § (storm blues / branco / dourado) ----------------
// Mantemos texto curto e consistente: §b título/realce frio, §e/§6 destaque quente,
// §f corpo principal, §7 secundário/apagado, §a positivo, §c negativo ou custo.
const T = (s: string) => `§l§b${s}§r`; // cabeçalho de seção
const HL = (s: string) => `§e${s}§r`; // destaque dourado

// ---------------- ícones (vanilla + próprios) ----------------
const CLASS_ICON: Record<string, string> = {
  guerreiro: "textures/items/diamond_sword",
  mago: "textures/items/blaze_rod",
  paladino: "textures/items/iron_chestplate",
  arqueiro: "textures/items/bow_standby",
  assassino: "textures/items/iron_sword",
  druida: "textures/blocks/sapling_oak",
  monge: "textures/items/stick",
  bruxo: "textures/items/spider_eye",
  feiticeiro: "textures/items/nether_star",
  bardo: "textures/items/violino_tempestade",
};
const RACE_ICON: Record<string, string> = {
  herdeiro: "textures/items/compass_item",
  shadar: "textures/items/amethyst_shard",
  mudapele: "textures/items/rabbit_foot",
  feerico: "textures/items/glow_berries",
  ventano: "textures/items/feather",
  forjado: "textures/items/copper_ingot",
};
const ICON = {
  atributos: "textures/items/book_enchanted",
  missoes: "textures/items/book_writable",
  opcoes: "textures/items/clock_item",
  ajuda: "textures/items/map_filled",
  chave: "textures/items/chave_expedicao",
  fragmento: "textures/items/fragmento_fenda",
  cristal: "textures/items/cristal_brisa",
  dourada: "textures/items/apple_golden",
  perola: "textures/items/ender_pearl",
  emblema: "textures/items/emblema",
  coracao: "textures/items/coracao_tempestade",
};

// ---------------- inventário ----------------
export function countItem(p: Player, id: string) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  let n = 0;
  if (inv)
    for (let i = 0; i < inv.size; i++) {
      const it = inv.getItem(i);
      if (it?.typeId === id) n += it.amount;
    }
  return n;
}
export function takeItem(p: Player, id: string, n: number) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv || countItem(p, id) < n) return false;
  let left = n;
  for (let i = 0; i < inv.size && left > 0; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== id) continue;
    const take = Math.min(left, it.amount);
    left -= take;
    if (take >= it.amount) inv.setItem(i, undefined);
    else {
      it.amount -= take;
      inv.setItem(i, it);
    }
  }
  return true;
}
function give(p: Player, it: ItemStack) {
  const left = p.getComponent("minecraft:inventory")?.container?.addItem(it);
  if (left) p.dimension.spawnItem(left, p.location);
}

// ---------------- raça: aplicar escolha ----------------
export function applyRace(p: Player, id: string) {
  const d = getData(p);
  const antes = d.race;
  trocaDeRaca(p, id);
  if (antes && antes !== id) aoTrocarPovo(p);
  const r = getRT(p);
  const ms = maxSt(d);
  const mm = maxMp(d);
  if (r.st > ms) r.st = ms;
  if (r.mp > mm) r.mp = mm;
  applyVigor(p);
}

function raceBody(r: RaceDef): string {
  const a = ABILITIES.get(r.ability);
  const attrs = Object.entries(r.attrs)
    .map(([k, v]) => `${ATTR_NAMES[k as keyof typeof ATTR_NAMES]} ${v! >= 0 ? "+" : ""}${v}`)
    .join(", ");
  const lines = [
    `§o${r.tagline}§r`,
    "",
    r.lore,
    "",
    `${T("Atributos")} ${attrs}`,
    "",
    T("Traços"),
    ...r.traits.map(([n, desc]) => `§6${n}:§r ${desc}`),
  ];
  if (a) lines.push("", `${T("Habilidade racial")} ${HL(a.name)}`, `§7${a.desc}`, `§7Custo: ${a.mp ? a.mp + " mana" : a.st ? a.st + " stamina" : "passiva"} · Recarga ${(a.cd / 20).toFixed(0)} s`);
  lines.push("", `§7Onde vivem: §f${r.home}`);
  return lines.join("\n");
}

interface RacePickOpts {
  free: boolean;
  afterPick?: () => Promise<void>;
}

/** Escolha de povo no primeiro uso do Emblema (grátis, obrigatória antes da classe). */
export async function firstRaceMenu(p: Player): Promise<void> {
  return racePicker(p, { free: true, afterPick: () => aposPovo(p) });
}

/** depois do povo: a aparência (se ainda não foi feita) e a origem. Também retoma quem parou no meio */
export async function aposPovo(p: Player): Promise<void> {
  const d = getData(p);
  if (!aparenciaFeita(p)) {
    const r = await criador(p, !d.cls);
    if (r === "povo") return firstRaceMenu(p);
    if (r !== "ok") return;
  }
  if (p.isValid && !d.cls) await classMenu(p);
}

/** Troca de povo grátis (comando de admin para testes). */
export async function adminRaceMenu(p: Player): Promise<void> {
  return racePicker(p, { free: true });
}

/** Troca de povo paga, chamada pela NPC Oráculo Ventana (custo: 1 Coração da Tempestade). */
export async function raceChangeMenu(p: Player): Promise<void> {
  const d = getData(p);
  if (!d.race) return firstRaceMenu(p);
  if (countItem(p, "fendas:coracao_tempestade") < 1) {
    msg(p, "§7Trocar de povo exige §b1 Coração da Tempestade§7.");
    return;
  }
  return racePicker(p, { free: false });
}

/** quem representa cada povo na tela, na ordem de RACES (scripts/gen_figuras.py) */
const FIGURA_POVO = ["r0p1", "r1p0", "r2p2", "r3p0", "r4p3", "r5p4"];
const OURO = (s: string) => `§6${s}§r`;
const custoDe = (a: { mp?: number; st?: number; cd: number }) => `§7${a.mp ? a.mp + " de mana" : a.st ? a.st + " de stamina" : "Sem custo"}. Recarga de ${String(a.cd / 20).replace(".", ",")} segundos.`;

async function racePicker(p: Player, opts: RacePickOpts): Promise<void> {
  const d = getData(p);
  if (!d.uiPadrao) {
    const i = await escolhe(p, "povo", Math.max(0, RACES.findIndex((r) => r.id === d.race)), (n, pagina) => {
      const r = RACES[n];
      const a = ABILITIES.get(r.ability);
      return {
        figura: FIGURA_POVO[n],
        nome: r.name,
        pagina: 0,
        paginas: 3,
        corpo: pagina === 2 ? `${r.lore}\n${OURO("Onde vivem:")} ${r.home}` : pagina === 1 ? `§o${r.tagline}§r\n\n` + (a ? `${OURO(a.name)}\n${a.desc}\n\n${custoDe(a)}` : "Sem habilidade do povo.") : [
          Object.entries(r.attrs).map(([k, v]) => `${OURO(ATTR_NAMES[k as AttrKey])} ${v! >= 0 ? "§a+" : "§c"}${v}§r`).join("   "),
          r.traits.map(([t, desc]) => `${OURO(t)}\n${desc}`).join("\n"),
        ].join("\n"),
        linhas: RACES.map((q, k): Linha => [q.name.split(" ")[0], `textures/ui/fendas/ret_${FIGURA_POVO[k]}`]),
        confirmar: opts.free ? "Confirmar" : r.id === d.race ? "Este já é o seu povo" : "Confirmar (1 Coração)",
        voltar: opts.free ? "Decidir depois" : "Voltar",
        dados: [
          [["Habilidade", "História", "Traços"][pagina]],
          ["-"],
          ["-"],
        ],
      };
    });
    if (i < 0 || !p.isValid) return;
    if (!opts.free && RACES[i].id === d.race) return msg(p, "§7Você continua como está.");
    return confirmaPovo(p, RACES[i], opts);
  }
  const cur = RACE_BY_ID.get(d.race);
  const f = new Janela()
    .title(opts.free ? "Escolha seu Povo" : "Oráculo Ventana")
    .retrato(opts.free ? "" : "r4p1")
    .body(
      opts.free
        ? "§7Antes de escolher sua classe, escolha de onde você vem.\n§7Cada povo dá atributos, traços e §b1 habilidade racial§7.\n§7(dá para trocar depois com a Oráculo Ventana, custa 1 Coração da Tempestade)"
        : `§7Povo atual: ${cur ? cur.color + cur.name : "§7nenhum"}\n§cCusto: 1 Coração da Tempestade§7. Trocar de povo é começar do zero.`
    );
  for (const r of RACES) f.button(`${r.color}${r.name}\n§8${r.tagline}`, RACE_ICON[r.id]);
  if (!opts.free) f.button("§7Cancelar");
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  if (!opts.free && res.selection === RACES.length) return;
  return raceDetail(p, RACES[res.selection], opts);
}

async function raceDetail(p: Player, r: RaceDef, opts: RacePickOpts): Promise<void> {
  const conf = await new Janela()
    .title(r.color + r.name)
    .retrato(`r${r.idx}p3`)
    .body(raceBody(r))
    .button1("§aConfirmar")
    .button2("§7Voltar")
    .show(p);
  if (conf.canceled) return;
  if (conf.selection === 1) return racePicker(p, opts);
  return confirmaPovo(p, r, opts);
}

async function confirmaPovo(p: Player, r: RaceDef, opts: RacePickOpts): Promise<void> {
  const antes = RACE_BY_ID.get(getData(p).race);
  // na primeira criação ainda não há o que perder
  if (antes && antes.id !== r.id && (!opts.free || getData(p).cls)) {
    const res = await new Janela()
      .title("Deixar o povo")
      .body(`§cVocê vai deixar os ${antes.plural} e começar do zero, como outra pessoa.\n\n§7Perde §cnível, atributos, origem, reputação, habilidades, ofícios, missões e provações§7.\n\n§7Ficam seus itens, sua casa, os lugares que conheceu e as aparências de armadura.`)
      .button1(`§cVirar ${r.name}`)
      .button2("§aFicar como estou")
      .show(p);
    if (res.canceled || res.selection !== 0 || !p.isValid) return msg(p, "§7Você continua como está.");
  }
  if (!opts.free && !takeItem(p, "fendas:coracao_tempestade", 1)) {
    msg(p, "§cVocê não tem mais o Coração da Tempestade.");
    return;
  }
  applyRace(p, r.id);
  msg(p, `${r.color}§lAgora você é ${r.name}.§r §7(${opts.free ? "escolha inicial" : "trocado na Oráculo Ventana"})`);
  try {
    showTitle(p, `${r.color}${r.name}`, { subtitle: "§7Novo povo, novos traços", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 15 });
  } catch {}
  if (opts.afterPick) await opts.afterPick();
  // trocou na Oráculo: o povo novo tem pele e rosto próprios
  else if (!opts.free && antes && antes.id !== r.id && p.isValid) {
    await criador(p, false);
    if (p.isValid && !getData(p).cls) await classMenu(p);
  }
}

// ---------------- Diário ----------------
function ficha(p: Player) {
  const d = getData(p);
  const c = CLASS_BY_ID.get(d.cls);
  const r = getRT(p);
  const race = RACE_BY_ID.get(d.race);
  const lines = [
    `${T("Povo")} ${race ? race.color + race.name : "§7nenhum (use o Emblema)"}`,
    `${T("Origem")} ${c ? c.color + c.name : "§7nenhuma (use o Emblema)"}   ${T("Memória")} ${(d.equip ?? []).length}/${slots(d)}`,
    weaponLine(p),
    `${T("Nível")} ${d.lvl}   §eFaltam ${Math.max(1, Math.ceil(xpToNext(d.lvl) - d.xp))} XP§r para o nível ${d.lvl + 1} §7(${Math.floor(d.xp)}/${xpToNext(d.lvl)})${d.rest > 0 ? `   §d(descanso: +${Math.floor(d.rest)})` : ""}`,
    `${T("Recursos")} §cVida §7— §lST§r ${Math.floor(r.st)}/${maxSt(d)}   §lMP§r ${Math.floor(r.mp)}/${maxMp(d)}`,
    "",
    ATTR_KEYS.map((k) => `§7${ATTR_NAMES[k]}: §f${total(d, k)}`).join("  "),
    d.pts > 0 ? `\n${HL(d.pts + " ponto(s) de atributo para distribuir!")}` : "",
    `\n§7Missões concluídas: §f${d.questsDone}`,
  ];
  const bencaos = textoDasBencaos(p);
  if (bencaos) lines.splice(5, 0, `${T("Bênção")} ${bencaos}`);
  const chains = activeChainLines(p);
  if (chains.length) lines.push("", T("Cadeias de missões"), ...chains);
  return lines.join("\n");
}

/** primeira aba do Diário: a ficha na direita e um menu em cada estrela */
function paginaEu(p: Player) {
  const d = getData(p);
  const texto = ficha(p);
  const item = (nome: string, abre: () => Promise<void>, luz: Estrela["luz"] = "acesa"): Estrela => ({ nome, luz, figura: "dcc2", texto, abre });
  return {
    nome: "Diário do Andarilho",
    estrelas: [
      item(d.pts > 0 ? `Atributos (${d.pts})` : "Atributos", () => attrMenu(p), d.pts > 0 ? "nova" : "acesa"),
      item(d.cls ? "Habilidades e Memória" : "Escolher Origem", () => (d.cls ? memoryMenu(p) : classMenu(p)), d.cls ? "acesa" : "nova"),
      comChave(p)
        ? { nome: "Missões e conquistas", luz: (diarioMissao(p) ? "nova" : "acesa") as Estrela["luz"], figura: "dcc2", texto, secao: () => abaConquistas(p, diarioMissao(p), () => questList(p, false)) }
        : item("Missões do Quadro", () => questList(p, false)),
      item("Povos e reputação", () => povosMenu(p)),
      { nome: "Ofícios e Alquimia", luz: (d.mestre ? "acesa" : "nova") as Estrela["luz"], figura: "dcc2", texto, secao: () => abaAlquimia(p, () => oficiosMenu(p, () => openDiario(p))) },
      item("Opções", () => optionsMenu(p)),
      item("Como jogar", () => helpMenu(p)),
    ],
  };
}

export async function openDiario(p: Player): Promise<void> {
  const d = getData(p);
  if (!d.uiPadrao) return diario(p, () => paginaEu(p));
  const f = new Janela()
    .title("Diário do Andarilho")
    .body(ficha(p))
    .button(d.pts > 0 ? `§eAtributos (${d.pts})` : "Atributos", ICON.atributos)
    .button(d.cls ? "Habilidades e Memória" : "§eEscolher Origem", d.cls ? CLASS_ICON[d.cls] : ICON.emblema)
    .button("§6Ato I §8— próximo passo", "textures/items/map_filled")
    .button("Missões", ICON.missoes)
    .button("Povos §8(reputação)", ICON.emblema)
    .button(d.mestre ? "Ofícios" : "§eOfícios §8(novo!)", "textures/items/iron_axe")
    .button("Opções", ICON.opcoes)
    .button("Como jogar", ICON.ajuda)
    .button("Gente da estrada", "textures/items/book_writable");
  if (comChave(p)) f.button("Conquistas", "textures/items/book_writable");
  f.button("Alquimia", "textures/items/cauldron");
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  if (res.selection === (comChave(p) ? 10 : 9)) {
    const a = abaAlquimia(p, async () => {});
    await new Janela().title(a.nome).body(a.estrelas.filter((e) => !e.abre).map((e) => `§e${e.nome}§r\n${e.texto}`).join("\n\n")).button("§7Voltar").show(p);
    return openDiario(p);
  }
  switch (res.selection) {
    case 0:
      return attrMenu(p);
    case 1:
      return d.cls ? memoryMenu(p) : classMenu(p);
    case 2: {
      await new Janela().title("Ato I — A Fenda").body(ato1Text(p)).button("§7Voltar").show(p);
      return openDiario(p);
    }
    case 3:
      return questList(p, false);
    case 4:
      return povosMenu(p);
    case 5:
      return oficiosMenu(p, () => openDiario(p));
    case 6:
      return optionsMenu(p);
    case 7:
      return helpMenu(p);
    case 8:
      await new Janela().title("Gente da estrada").body(notasEstrada(p)).button("§7Voltar").show(p);
      return openDiario(p);
    case 9: {
      const c = abaConquistas(p, diarioMissao(p), async () => {});
      await new Janela().title(c.nome).body(c.estrelas.filter((e) => !e.abre).map((e) => `§e${e.nome}§r\n${e.texto}`).join("\n\n")).button("§7Voltar").show(p);
      return openDiario(p);
    }
  }
}

/** races/provacoes.ts escreve aqui; importá-lo deste arquivo fecharia um ciclo */
export const paginaPoderes: { provacao?: (p: Player) => string } = {};

/** os cinco poderes do povo: os liberados e, nos outros, o que falta */
export function textoPoderes(p: Player): string {
  const lista = poderesDe(getData(p).race);
  if (!lista.length) return "§7Escolha seu povo primeiro (use o Emblema).";
  const prova = paginaPoderes.provacao?.(p);
  return (prova ? prova + "\n\n" : "") + lista
    .map((q) => {
      const resta = falta(p, q.id);
      return resta ? `§8${q.ordem}. ${q.name}§r\n§7${q.desc}\n§c${resta}` : `§a${q.ordem}. ${q.name}§r\n§7${q.desc}\n§aNo Emblema.`;
    })
    .join("\n\n");
}
async function poderesMenu(p: Player): Promise<void> {
  const res = await new Janela().title("Poderes do povo").body(textoPoderes(p)).button("§7Voltar").show(p);
  if (!res.canceled) return povosMenu(p);
}

/** v0.11.8: rumores de viajantes — direção e distância aproximada dos vilarejos mais próximos. */
export function rumores(p: Player): string {
  if (p.dimension.id !== "minecraft:overworld") return "§8(Rumores de vilarejos só chegam no mundo normal.)\n\n";
  const near = nearbySites(p.location, { group: "vila", regions: 2 }).slice(0, 3);
  const escola = nearbySites(p.location, { type: "academia_magia", regions: 2 }).sort((a, b) => a.dist - b.dist)[0];
  const abadia = nearbySites(p.location, { type: "abadia_alagada", regions: 2 })[0];
  const coven = nearbySites(p.location, { type: "coven", regions: 2 }).sort((a, b) => a.dist - b.dist)[0];
  const alquimista = nearbySites(p.location, { type: "casa_alquimica", regions: 2 })[0];
  const circulo = nearbySites(p.location, { type: "circulo_druida", regions: 2 })[0];
  const lab = temArte() ? nearbySites(p.location, { type: LAB_ID, regions: 2 }).sort((a, b) => a.dist - b.dist)[0] : undefined;
  const poder = lugarMaisProximo(p.location);
  if (!near.length && !escola && !abadia && !coven && !alquimista && !circulo && !lab && !poder) return "";
  const rumo = (dx: number, dz: number) => {
    const a = (Math.atan2(dx, -dz) * 180) / Math.PI;
    const n = ["norte", "nordeste", "leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste"];
    return n[Math.round(((a + 360) % 360) / 45) % 8];
  };
  const out = near.map((s) => {
    const race = s.type ? RACES.find((r) => s.type === "vila_" + r.id) : undefined;
    const who = race ? `${race.color}vilarejo ${race.name}§7` : "§7um vilarejo";
    const dist = s.dist < 200 ? "aqui perto" : `~${Math.round(s.dist / 100) * 100} blocos`;
    return `§7• ${who} — ${dist} ao §f${rumo(s.cx - p.location.x, s.cz - p.location.z)}§7, perto de §fX ${Math.round(s.cx / 10) * 10} Z ${Math.round(s.cz / 10) * 10}§7${s.status === "done" ? " §8(visitado)" : ""}`;
  });
  if (escola) out.push(`§7• §dAcademia de Magia§7 — ${escola.dist < 200 ? "aqui perto" : `~${Math.round(escola.dist / 100) * 100} blocos`} ao §f${rumo(escola.cx - p.location.x, escola.cz - p.location.z)}`);
  if (abadia) out.push(`§7• §b${NOME_ABADIA}§7 — dizem que um sino toca sobre a água, ${abadia.dist < 200 ? "aqui perto" : `a ~${Math.round(abadia.dist / 100) * 100} blocos`} ao §f${rumo(abadia.cx - p.location.x, abadia.cz - p.location.z)}`);
  if (coven) out.push(`§7• §2${NOME_COVEN}§7 — dizem que há fogo verde entre as árvores, ${coven.dist < 200 ? "aqui perto" : `a ~${Math.round(coven.dist / 100) * 100} blocos`} ao §f${rumo(coven.cx - p.location.x, coven.cz - p.location.z)}`);
  const ate = (s: { cx: number; cz: number; dist: number }) => `${s.dist < 200 ? "aqui perto" : `a ~${Math.round(s.dist / 100) * 100} blocos`} ao §f${rumo(s.cx - p.location.x, s.cz - p.location.z)}`;
  if (alquimista) out.push(`§7• §aCasa alquímica§7 — dizem que há fumaça colorida e uma roda d'água na mata, ${ate(alquimista)}`);
  if (circulo) out.push(`§7• §2Círculo druida§7 — dizem que uma árvore vive as quatro estações de uma vez, ${ate(circulo)}`);
  if (lab) out.push(`§7• §3${LAB_NOME}§7 — dizem que três chaminés ainda fumegam num morro sem ninguém, ${ate(lab)}`);
  if (poder) out.push(`§7• §5Lugar de poder§7 — ${poder.boato}, ${ate(poder)}`);
  return "§6Rumores de viajantes§r\n" + out.join("\n") + "\n\n";
}

/** página "Povos" do Diário: reputação por raça com barra + tier, pedido na task do v0.11. */
async function povosMenu(p: Player): Promise<void> {
  const d = getData(p);
  const lines = RACES.map((r) => `${r.color}${r.name}§r\n${repBar(d.rep[r.id] ?? 0)}`);
  const res = await new Janela()
    .title("Povos — Reputação")
    .body(rumores(p) + lines.join("\n\n") + "\n\n§8Tiers: Desconhecido (0) · Conhecido (20) · Amigo (40) · Honrado (70) · Exaltado (100)\n§8Reputação sobe com cadeias de missões das vilas (fala com o Posto de Missões).")
    .button("§7Voltar")
    .button("Poderes do meu povo", ICON.emblema)
    .show(p);
  if (!res.canceled && res.selection === 1) return poderesMenu(p);
  return openDiario(p);
}

const ATTR_EFEITO: Record<AttrKey, string> = {
  vig: "+2 de vida, -1% de dano",
  fol: "+8 de stamina",
  men: "+10 de mana",
  for: "armas pesadas",
  des: "armas leves e arcos",
  int: "feitiços",
  fe: "milagres",
  pre: "maldições e invocações",
};
const num = (x: number) => x.toFixed(1).replace(".", ",");
/** o que o atributo faz; se a arma na mão escala com ele, o dano de agora e o do próximo ponto */
function efeitoAttr(p: Player, k: AttrKey): string {
  const mh = mainhand(p);
  const a = weaponScaling(mh)?.sc[k] ? danoReal(p, mh) : undefined;
  const b = a && danoReal(p, mh, k);
  return a && b ? `dano §f${a.toFixed(2).replace(".", ",")} §7> §a${b.toFixed(2).replace(".", ",")}` : ATTR_EFEITO[k];
}
/** gasta 1 ponto livre no atributo; false se não há ponto */
export function gastaPonto(p: Player, k: AttrKey): boolean {
  const d = getData(p);
  if (d.pts <= 0 || total(d, k) >= ATTR_MAX) return false;
  d.pts--;
  d.bonus[k]++;
  markDirty(p);
  if (k === "vig") applyVigor(p);
  return true;
}
/** devolve 1 ponto do atributo; só é oferecido para o que foi gasto com a janela aberta */
export function devolvePonto(p: Player, k: AttrKey): boolean {
  const d = getData(p);
  if (d.bonus[k] <= 0) return false;
  d.pts++;
  d.bonus[k]--;
  markDirty(p);
  if (k === "vig") applyVigor(p);
  return true;
}
/** um clique = um ponto. O jogo fecha a janela a cada clique: ela reabre igual, com o mesmo botão selecionado, até o jogador fechar */
async function attrMenu(p: Player): Promise<void> {
  const feitos: AttrKey[] = [];
  let foco = 0;
  for (;;) {
    const d = getData(p);
    const f = new Janela().compacta().foco(foco).title(d.pts > 0 ? `Atributos: ${d.pts} ${d.pts === 1 ? "ponto" : "pontos"}` : "Atributos: sem pontos");
    for (const k of ATTR_KEYS) {
      const n = feitos.filter((q) => q === k).length;
      f.button(`${ATTR_NAMES[k]} §e${total(d, k)}${n ? ` §a(+${n})` : ""}§7  ${total(d, k) >= ATTR_MAX ? "no máximo" : efeitoAttr(p, k)}`);
    }
    const ult = feitos[feitos.length - 1];
    f.button(ult ? `Desfazer: ${ATTR_NAMES[ult]} -1` : "§7Desfazer").button("§7Voltar ao Diário");
    const res = await f.show(p);
    if (!p.isValid) return;
    const s = res.canceled ? undefined : res.selection;
    if (s === undefined || s > ATTR_KEYS.length) {
      if (feitos.length) msg(p, `§aAtributos: ${ATTR_KEYS.filter((k) => feitos.includes(k)).map((k) => `${ATTR_NAMES[k]} +${feitos.filter((q) => q === k).length}`).join(", ")}`);
      return s === undefined ? undefined : openDiario(p);
    }
    foco = s;
    if (s === ATTR_KEYS.length) {
      if (ult && devolvePonto(p, ult)) feitos.pop();
    } else if (gastaPonto(p, ATTR_KEYS[s])) feitos.push(ATTR_KEYS[s]);
  }
}

const KIT_ICONE: Record<string, string> = {
  "minecraft:iron_sword": "textures/items/iron_sword",
  "minecraft:shield": "textures/ui/fendas/kit_escudo",
  "minecraft:bow": "textures/items/bow_standby",
  "minecraft:arrow": "textures/items/arrow",
  "minecraft:bread": "textures/items/bread",
};
export async function classMenu(p: Player, free = false): Promise<void> {
  const d = getData(p);
  const changing = !!d.cls && !free;
  if (changing) {
    const inSant = p.dimension.id === DIM_ARQ && distXZ(p.location, SANT.c) < 30;
    if (!inSant || countItem(p, "fendas:cristal_brisa") < 1) {
      msg(p, "§7Trocar de origem exige estar no §bSantuário dos Ventos§7 e pagar §b1 Cristal de Brisa§7.");
      return;
    }
  }
  if (!d.uiPadrao) {
    const i = await escolhe(p, "origem", Math.max(0, CLASSES.findIndex((q) => q.id === d.cls)), (n, pagina) => {
      const q = CLASSES[n];
      const ab = ABILITIES.get(q.abilities[0]);
      const kit = ORIGIN_KIT[q.id] ?? [];
      return {
        figura: `org${n}`,
        nome: q.name,
        pagina: 6,
        paginas: 2,
        corpo: pagina && ab ? `§7Primeira habilidade§r\n${OURO(ab.name)}\n${ab.desc}\n${custoDe(ab)}` : [
          [`§cVida ${vidaDaOrigem(q)}§r`, ...Object.entries(q.attrs).map(([k, v]) => `${OURO(ATTR_NAMES[k as AttrKey])} §a+${v}§r`)].join("   "),
          `${OURO(q.passive.split(": ")[0])}\n${q.passive.slice(q.passive.indexOf(":") + 2)}`,
        ].join("\n"),
        linhas: CLASSES.map((c2, k): Linha => [c2.name, `textures/ui/fendas/fig_org${k}`]),
        confirmar: changing ? "Trocar (1 Cristal)" : "Confirmar",
        voltar: changing ? "Voltar" : "Decidir depois",
        dados: [
          ["-"],
          ...[0, 1, 2, 3].map((k): Linha => (kit[k] ? ["item", KIT_ICONE[kit[k]] ?? kit[k].replace("fendas:", "textures/items/")] : ["-"])),
          [`§o${q.fantasy}§r\n§7${q.role}`],
          [pagina ? "Traços" : "Habilidade"],
        ],
      };
    });
    if (i < 0 || !p.isValid) return;
    return confirmaOrigem(p, CLASSES[i], changing);
  }
  const f = new Janela()
    .title(changing ? "Trocar de Origem" : "Escolha sua Origem")
    .body(
      (changing ? "§7Custo: 1 Cristal de Brisa. Nível, pontos distribuídos e habilidades aprendidas são mantidos.\n\n" : "") +
        "§7A origem só define seus §fatributos iniciais§7, o kit e a primeira habilidade. Depois, qualquer um aprende qualquer habilidade — basta ter os atributos (e o §9cajado§7/§6selo§7 nas magias)."
    );
  for (const c of CLASSES) f.button(`${c.color}${c.name}\n§8${c.role}`, CLASS_ICON[c.id]);
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  const c = CLASSES[res.selection];
  const a = ABILITIES.get(c.abilities[0]);
  const conf = await new Janela()
    .title(c.color + c.name)
    .body(
      `§o${c.fantasy}§r\n\n${T("Papel")} ${c.role}\n${T("Vida inicial")} ${vidaDaOrigem(c)}\n${T("Atributos iniciais")} ${Object.entries(c.attrs)
        .map(([k, v]) => `${ATTR_NAMES[k as keyof typeof ATTR_NAMES]} +${v}`)
        .join(", ")}\n\n${T("Passiva")} ${c.passive}\n\n${T("Habilidade inicial")} ${HL(a?.name ?? "")}\n§7${a?.desc}${(ORIGIN_EXTRA[c.id] ?? []).length ? `\n§7Também começa com: §f${ORIGIN_EXTRA[c.id].map((x) => ABILITIES.get(x)?.name ?? x).join(", ")}` : ""}\n§7Kit: ${(ORIGIN_KIT[c.id] ?? []).map((x) => x.replace(/^\w+:/, "")).join(", ") || "mãos vazias"}\n§7Custo: ${a?.mp ? a.mp + " mana" : a?.st + " stamina"} · Recarga ${((a!.cd * (a!.mp ? recargaInicial(a!.id) : 1)) / 20).toFixed(0)} s`
    )
    .button1("§aEscolher")
    .button2("§7Voltar")
    .show(p);
  if (conf.canceled || conf.selection !== 0) return classMenu(p, free);
  return confirmaOrigem(p, c, changing);
}

async function confirmaOrigem(p: Player, c: (typeof CLASSES)[number], changing: boolean): Promise<void> {
  const d = getData(p);
  if (changing && !takeItem(p, "fendas:cristal_brisa", 1)) return;
  setClass(p, c.id);
  learn(p, ORIGIN_SKILL[c.id]);
  for (const id of ORIGIN_EXTRA[c.id] ?? []) learn(p, id);
  if (!changing && !d.originKit) {
    d.originKit = true;
    markDirty(p);
    const eq = p.getComponent("minecraft:equippable");
    for (const it of originKit(c.id)) {
      // artefato e escudo já vão para a mão certa: na mochila não fazem nada
      if ((it.typeId === CENTELHA || it.typeId.startsWith("fendas:escudo_")) && eq && !eq.getEquipment(EquipmentSlot.Offhand)) eq.setEquipment(EquipmentSlot.Offhand, it);
      else give(p, it);
    }
  }
  try {
    showTitle(p, `${c.color}${c.name}`, { subtitle: "§7Use o item da sua escola (arma, cajado ou selo) para lançar", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 15 });
  } catch {}
}

function weaponLine(p: Player): string {
  const mh = mainhand(p);
  const ws = weaponScaling(mh);
  const dano = danoReal(p, mh);
  const parts: string[] = [];
  if (ws) parts.push(`${T("Arma")} ${ws.name} ${fmtScaling(ws.sc)} §7(+${Math.round(bonusArma(p, ws.sc) * 100)}%)${dano ? `, dano §f${num(dano)}` : ""}`);
  for (const sch of ["feitico", "milagre"] as const) {
    const c = catalystFor(p, sch);
    if (c && !parts.some((x) => x.includes(c.cat.name))) parts.push(`${T("Catalisador")} ${c.cat.name} ${fmtScaling(c.cat.sc)} §7(potência ×${c.mult.toFixed(2)})`);
  }
  return parts.join("\n");
}

function skillLine(p: Player, id: string): string {
  const a = ABILITIES.get(id);
  const meta = SKILLS[id];
  if (!a || !meta) return id;
  const miss = missingReq(p, id);
  const req = Object.entries(meta.req).map(([k, v]) => `${ATTR_NAMES[k as keyof typeof ATTR_NAMES]} ${v}`).join(", ");
  return `${miss.length ? "§c" : "§a"}${a.name}§r  ${SCHOOL_NAME[meta.school]}§r\n§8Requer ${req || "nada"}${meta.weapon ? " · " + (WEAPON_NAMES[meta.weapon] ?? meta.weapon) : ""} · ${a.mp ? Math.round(custoMana(p, a) * 10) / 10 + " mana" : a.st + " stamina"}`;
}

/** v0.9: gravar Cinza de Guerra numa arma da barra rápida */
export async function ashMenu(p: Player, skill: string): Promise<void> {
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return;
  const meta = SKILLS[skill];
  const name = ABILITIES.get(skill)?.name ?? skill;
  const opts: number[] = [];
  for (let i = 0; i < 9; i++) {
    const it = inv.getItem(i);
    if (it && weaponOk(meta?.weapon, weaponKind(it)) && weaponArt(it) !== skill) opts.push(i);
  }
  if (!opts.length) {
    msg(p, `§7Nenhuma arma compatível (${WEAPON_NAMES[meta?.weapon ?? ""] ?? meta?.weapon}) na barra rápida.`);
    return;
  }
  const f = new Janela().title("Gravar Cinza de Guerra").body(`§7Em qual arma gravar §e${name}§7? Cada arma leva uma por vez. Se já houver outra, ela volta para você.`);
  for (const i of opts) {
    const it = inv.getItem(i)!;
    const cur = weaponArt(it);
    f.button(`${it.nameTag ?? it.typeId.replace(/^\w+:/, "")}${cur ? `\n§8atual: ${ABILITIES.get(cur)?.name ?? cur}` : ""}`);
  }
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  const slot = opts[res.selection];
  const weapon = inv.getItem(slot);
  if (!weapon) return;
  // consome a cinza (em qualquer slot)
  let used = false;
  for (let i = 0; i < inv.size && !used; i++) {
    const it = inv.getItem(i);
    if (ashSkill(it) === skill) {
      if (it!.amount > 1) {
        it!.amount--;
        inv.setItem(i, it);
      } else inv.setItem(i, undefined);
      used = true;
    }
  }
  if (!used) return;
  const antiga = weaponArt(weapon);
  engrave(weapon, skill, name);
  inv.setItem(slot, weapon);
  if (antiga && SKILLS[antiga]?.art) give(p, makeAsh(antiga, ABILITIES.get(antiga)?.name ?? antiga));
  showTitle(p, "§6Cinza gravada", { subtitle: `§e${name}`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
  const miss = missingReq(p, skill);
  if (miss.length) msg(p, `§7Para usar: §c${miss.join(", ")}`);
  else msg(p, "§7Com essa arma na mão, a técnica aparece primeiro no Emblema.");
}

export async function memoryMenu(p: Player): Promise<void> {
  const d = getData(p);
  migrate(p);
  const n = slots(d);
  const rest = atRestPlace(p);
  const f = new Janela()
    .title("Memória")
    .body(
      `§7Habilidades ativas: §f${d.equip!.length}/${n}§7 · aprendidas: §f${d.learned!.length}\n` +
        `§7Vagas: 3 + níveis 10/20/30/40 + Pedras da Memória (${d.memStones ?? 0}/${MAX_STONES}).\n` +
        (rest ? "§aVocê está num lugar de descanso: pode trocar." : "§eTrocar habilidades só no §bSantuário§e ou perto de uma §fcama§e.") +
        (weaponArt(mainhand(p)) ? `\n§6Cinza na arma da mão: §e${ABILITIES.get(weaponArt(mainhand(p))!)?.name ?? "?"} §7(extra, não ocupa vaga)` : "")
    );
  const btns: (() => Promise<void>)[] = [];
  for (let i = 0; i < n; i++) {
    const id = d.equip![i];
    f.button(id ? `§l${i + 1}.§r ${skillLine(p, id).split("\n")[0]}` : `§l${i + 1}.§r §8(vazio)`, id ? "textures/items/pergaminho" : undefined);
    btns.push(() => slotMenu(p, i));
  }
  f.button("Habilidades aprendidas", "textures/items/book_writable");
  btns.push(() => learnedMenu(p));
  f.button("Origem", CLASS_ICON[d.cls] ?? ICON.emblema);
  btns.push(() => classInfo(p));
  f.button("Maestria", "textures/items/pergaminho");
  btns.push(async () => {
    await maestriaMenu(p);
    if (p.isValid) return memoryMenu(p);
  });
  f.button("Familiares", "textures/items/lead");
  btns.push(async () => paginaFamiliares.abre?.(p));
  f.button("§7Voltar");
  btns.push(() => openDiario(p));
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  return btns[res.selection]();
}

async function slotMenu(p: Player, i: number): Promise<void> {
  const d = getData(p);
  if (!atRestPlace(p)) {
    msg(p, "§eTrocar habilidades só no §bSantuário dos Ventos§e ou perto de uma §fcama§e.");
    return memoryMenu(p);
  }
  const opts = d.learned!.filter((id) => !d.equip!.includes(id) || d.equip![i] === id);
  const f = new Janela().title(`Vaga ${i + 1}`).body("§7Escolha a habilidade desta vaga. Em vermelho: faltam atributos (dá para equipar, mas só usa quando cumprir).");
  for (const id of opts) f.button(skillLine(p, id));
  f.button("§8(esvaziar vaga)");
  f.button("§7Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return memoryMenu(p);
  if (res.selection === opts.length + 1) return memoryMenu(p);
  const eq = d.equip!;
  if (res.selection === opts.length) {
    if (i < eq.length) eq.splice(i, 1);
  } else {
    const id = opts[res.selection];
    if (i < eq.length) eq[i] = id;
    else eq.push(id);
  }
  d.abil = 0;
  markDirty(p);
  return memoryMenu(p);
}

async function learnedMenu(p: Player): Promise<void> {
  const d = getData(p);
  const lines = d.learned!.map((id) => {
    const a = ABILITIES.get(id);
    return `${skillLine(p, id)}\n§7${a?.desc ?? ""}`;
  });
  const res = await new Janela()
    .title("Habilidades aprendidas")
    .body((lines.length ? lines.join("\n\n") : "§7Nenhuma ainda.") + (comChave(p) ? "\n\n§8O Mercador só tem o começo. O resto se conquista pelo mundo: veja as pistas no Diário." : "\n\n§8Novas habilidades: Mercador do Santuário, Mestres das vilas, a Academia, missões e chefes."))
    .button("§7Voltar")
    .show(p);
  void res;
  return memoryMenu(p);
}

async function classInfo(p: Player): Promise<void> {
  const d = getData(p);
  const c = CLASS_BY_ID.get(d.cls)!;
  const lines = c.abilities.map((id, i) => {
    const a = ABILITIES.get(id);
    const lvl = UNLOCK_LEVELS[i];
    if (a) return `${d.lvl >= lvl ? "§a" : "§8"}Nv${lvl} — ${a.name}§r\n§7${a.desc}`;
    return `§8Nv${lvl} — ${FUTURE_NAMES.get(id) ?? id} (em breve)`;
  });
  const res = await new Janela()
    .title(c.color + c.name)
    .body(`§o${c.fantasy}§r\n\n${T("Passiva")} ${c.passive}\n\n${lines.join("\n\n")}`)
    .button("Trocar de origem", ICON.cristal)
    .button("§7Voltar")
    .show(p);
  if (res.selection === 0) return classMenu(p);
  if (res.selection === 1) return openDiario(p);
}

/** cada clique muda a opção na hora e a janela continua aberta */
async function optionsMenu(p: Player): Promise<void> {
  let foco = 0;
  for (;;) {
    const d = getData(p);
    const cam = getCameraMode(p);
    const lig = (v: boolean) => (v ? "§aligado" : "§cdesligado");
    const linhas: [string, () => void][] = [
      [`Esquiva: §e${d.dodge === "sj" ? "Agachar + Pular" : "Agachar 2x rápido"}`, () => (d.dodge = d.dodge === "sj" ? "dd" : "sj")],
      [`Câmera: §e${CAMERA_LABEL[cam]}`, () => setCameraMode(p, cam === "acao" ? "vanilla" : "acao")],
      [`Câmera pela arma: ${lig(cameraPelaArma(p))}`, () => (setCameraPelaArma(p, !cameraPelaArma(p)), msg(p, cameraPelaArma(p) ? "§7Magia, arco e arma de fogo na mão: §eprimeira pessoa§7. Corpo a corpo: §ecâmera de ação§7." : "§7A câmera volta a ser a que você escolheu."))],
      [`Câmera presa no alvo: ${lig(cameraTrava(p))}`, () => setCameraTrava(p, !cameraTrava(p))],
      // cada toque passa ao espaço seguinte da barra; depois do 9, desliga
      [`Botão da mira: §e${botaoMiraDe(p) ? `espaço ${botaoMiraDe(p)} da barra` : "§cdesligado"}`, () => defineBotaoMira(p, (botaoMiraDe(p) + 1) % 10)],
      [`PvP entre jogadores: ${lig(pvpLigado(p))}`, () => void definePvp(p)],
      [`HUD do Fendas: ${lig(d.hud)}`, () => (d.hud = !d.hud)],
      [`Bússola no alto: ${lig(d.bussola !== false)}`, () => (d.bussola = d.bussola === false)],
      [`Tremor e impacto: ${lig(feelEnabled(p))}`, () => setFeelEnabled(p, !feelEnabled(p))],
      [`Animações de combate: ${lig(isAnimEnabled(p))}`, () => setAnimEnabled(p, !isAnimEnabled(p))],
      [`Partículas de bioma: ${lig(d.ambient !== false)}`, () => (d.ambient = d.ambient === false)],
      [`Janelas do Fendas: ${lig(!d.uiPadrao)}`, () => (d.uiPadrao = !d.uiPadrao)],
    ];
    for (const extra of opcoesExtras) {
      const linha = extra(p);
      if (linha) linhas.push(linha);
    }
    const f = new Janela().compacta().foco(foco).title("Opções");
    for (const [t] of linhas) f.button(t);
    f.button("§7Voltar ao Diário");
    const res = await f.show(p);
    if (!p.isValid || res.canceled || res.selection === undefined) return;
    if (res.selection >= linhas.length) return openDiario(p);
    foco = res.selection;
    linhas[foco][1]();
    markDirty(p);
  }
}

async function helpMenu(p: Player): Promise<void> {
  await new Janela()
    .title("Como jogar")
    .body(
      [
        T("Combate"),
        "§7• Atacar = golpe leve (12 stamina; machado, 16)",
        "§7• Agachar + Atacar = golpe pesado (28 stamina; machado, 36), mais forte e abala mais a postura",
        "§7• Agachar + Pular = esquiva com invencibilidade (25 stamina); no começo dela = esquiva perfeita",
        "§7• Golpes no ritmo encadeiam um combo; o último é um finalizador em área",
        "§7• Pular duas vezes = dash (no ar também) · Agachar correndo = deslizar",
        "§7• Agachar 2× rápido = trava a mira no inimigo (3× se a esquiva for \"agachar duas vezes\")",
        "§7• Mira travada: andando, um toque em Agachar passa ao inimigo mais perto; parado, puxe a câmera para o lado",
        "§7• Zerar a stamina faz você parar para recuperar o fôlego: sem atacar nem esquivar, e levando mais dano",
        "§7• Golpes pelas costas são críticos",
        "",
        T("Povo, Origem e Habilidades"),
        "§7• 1º uso do Emblema = escolhe seu Povo (raça), depois a Origem (atributos e kit iniciais)",
        "§7• Cada item lança as SUAS habilidades: §9cajado§7 = feitiços, §6selo§7 = milagres (os dois = encantamentos), §farma§7 = técnicas dela, §fEmblema§7 = habilidade da raça",
        "§7• Usar = lança a selecionada · Agachar + Usar = troca (cada item lembra a sua)",
        "§7• Espada, machado e maça: use mirando o chão ou o inimigo · Arco, lança e tridente: agachar + usar",
        "§7• Catalisador na mão secundária também lança, se a mão principal estiver vazia",
        comChave(p) ? "§7• Sem classes: qualquer um aprende qualquer habilidade, conquistando pelo mundo" : "§7• Sem classes: qualquer um aprende qualquer habilidade (Mercador, Mestres, Academia, chefes)",
        "§7• Para usar: atributos pedidos + §9cajado§7 (feitiços), §6selo§7 (milagres) ou qualquer um (encantamentos)",
        "§7• Memória: 3 vagas ativas (+1 nos níveis 10/20/30/40 e com Pedras da Memória); troque no Santuário ou perto de uma cama",
        "§7• Armas e catalisadores têm escalonamento E–S: veja no Diário",
        "§7• Agachar + usar o Diário = troca entre a câmera clássica e a de ação",
        "§7• Trocar de Povo: Oráculo Ventana no Santuário, custa 1 Coração da Tempestade",
        "",
        T("Arquipélago Celeste"),
        "§7• Use o Fragmento de Fenda para ir e voltar",
        "§7• Agache sobre os ladrilhos azuis para viajar entre ilhas",
        "§7• Cair no vazio ou ser derrubado não mata: você volta ao Santuário e perde parte do XP do nível",
        "§7• Púlpito = Quadro de Missões · Magnetita = Altar de Expedição · Barril = Mercador",
        "§7• Ilha do Trono: toque o sino para invocar Zéfira (fiquem todos na arena).",
      ].join("\n")
    )
    .button("§7Voltar")
    .show(p);
  return openDiario(p);
}

// ---------------- Quadro de Missões ----------------
export async function questList(p: Player, atBoard: boolean): Promise<void> {
  ensureDaily(p);
  const d = getData(p);
  const f = new Janela()
    .title(atBoard ? "Quadro de Missões" : "Missões")
    .body(atBoard ? "§7Missões renovam a cada dia. Você pode trocar 1 por dia." : "§7Para resgatar recompensas, vá ao Quadro (púlpito) no Santuário.");
  for (const q of d.quests) f.button(questProgressText(q), ICON.missoes);
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  const q = d.quests[res.selection];
  if (!q) return;
  const lines = [`§7Pedido por: §f${q.giver}`, "", q.desc, "", `${T("Progresso")} ${q.have}/${q.need}`, `${T("Recompensa")} ${q.rewardXp} XP, ${q.rewardPenas} Penas${q.rewardKey ? `, Chave Nv ${q.rewardKey}` : ""}`];
  const g = new Janela().title(q.title).body(lines.join("\n"));
  const opts: string[] = [];
  if (atBoard && (q.done || q.type === "coleta")) {
    g.button(q.type === "coleta" && !q.done ? "§aEntregar itens" : "§aResgatar recompensa", ICON.dourada);
    opts.push("claim");
  }
  if (atBoard && !q.done) {
    g.button(`Trocar missão §8(${d.rerolls} restante)`);
    opts.push("reroll");
  }
  g.button("§7Voltar");
  opts.push("back");
  const r2 = await g.show(p);
  if (r2.canceled || r2.selection === undefined) return;
  const op = opts[r2.selection];
  if (op === "claim") msg(p, claimQuest(p, res.selection));
  if (op === "reroll") msg(p, rerollQuest(p, res.selection));
  return questList(p, atBoard);
}

// ---------------- Mercador ----------------
type LinhaLoja = [string, number, string, () => ItemStack];
/** também as casas de bruxa (quests/bruxas.ts) */
export function vende(id: string): LinhaLoja {
  const meta = SKILLS[id];
  const name = ABILITIES.get(id)?.name ?? id;
  const price = precoDaMagia(id);
  return meta.art
    ? [`Cinza de Guerra: ${name}`, price + 10, "textures/items/cinza_guerra", () => makeAsh(id, name)]
    : [`Pergaminho: ${name}`, price, "textures/items/pergaminho", () => makeScroll(id, name)];
}
/** o Mercador do Santuário: técnicas, Cinzas e as magias básicas; o resto se aprende mundo afora */
const LOJA_IDS = Object.keys(SKILLS).filter((id) => (ondeAprende(id) ?? "mercador") === "mercador");
const SHOP: LinhaLoja[] = [
  ["Cajado do Aprendiz §8(feitiços, INT C)", 10, "textures/items/cajado_aprendiz", () => new ItemStack("fendas:cajado_aprendiz", 1)],
  ["Selo Sagrado §8(milagres, FÉ C)", 10, "textures/items/selo_sagrado", () => new ItemStack("fendas:selo_sagrado", 1)],
  ["Cajado do Erudito §8(INT A)", 45, "textures/items/cajado_erudito", () => new ItemStack("fendas:cajado_erudito", 1)],
  ["Cajado da Tormenta §8(INT B, FÉ B)", 45, "textures/items/cajado_tormenta", () => new ItemStack("fendas:cajado_tormenta", 1)],
  ["Cajado dos Ossos §8(INT B, FÉ B)", 45, "textures/items/cajado_ossos", () => new ItemStack("fendas:cajado_ossos", 1)],
  ["Cajado dos Companheiros §8(FÉ B, INT D)", 45, "textures/items/cajado_familiares", () => new ItemStack("fendas:cajado_familiares", 1)],
  ["Selo da Aurora §8(FÉ A)", 45, "textures/items/selo_aurora", () => new ItemStack("fendas:selo_aurora", 1)],
  ["Selo do Eclipse §8(FÉ B, INT B)", 45, "textures/items/selo_eclipse", () => new ItemStack("fendas:selo_eclipse", 1)],
  ...([["violino_tempestade", "Violino da Tempestade", 10], ["tambores_tempestade", "Tambores da Tempestade", 25], ["sinos_carrilhao", "Sinos do Carrilhão", 40], ["harpa_fiandeira", "Harpa da Fiandeira", 40]] as const).map(
    ([id, n, preco]): LinhaLoja => [`${n} §8(instrumento)`, preco, `textures/items/${id}`, () => new ItemStack(`fendas:${id}`, 1)]
  ),
  ...VARINHAS.map((v): LinhaLoja => [`${v.name} §8(uma mão, ${fmtScaling(v.sc).replace(/§./g, "")})`, v.price, v.id.replace("fendas:", "textures/items/"), () => new ItemStack(v.id, 1)]),
  // artefatos: o nível de preço dos cajados de elite
  ...ARTEFATOS.filter((a) => !a.historia).map((a): LinhaLoja => [`${a.nome} §8(mão secundária, com ${a.id === CENTELHA ? "cajado, varinha ou selo" : "cajado ou varinha"})`, a.preco ?? PRECO_ARTEFATO, a.id.replace("fendas:", "textures/items/"), () => makeArtefato(a.id)!]),
  ...VASSOURAS.map((v): LinhaLoja => [`${v.nome} §8(montaria${v.nivel > 1 ? `, nível ${v.nivel}` : ""})`, v.preco, v.item.replace("fendas:", "textures/items/"), () => makeVassoura(v.tipo)!]),
  ...LOJA_IDS.map(vende),
  // só o Mercador da Academia vende (linhasDaAcademia); a de Cura Maior continua só na bancada
  ...([["cura_1", "Poção de Cura Menor", 2], ["cura_2", "Poção de Cura", 4], ["mana", "Poção de Mana", 3], ["folego", "Poção de Fôlego", 2]] as const).map(
    ([t, n, q]): LinhaLoja => [n, q, `textures/items/pocao_${t}`, () => new ItemStack(`fendas:pocao_${t}`, 1)]
  ),
  ["Chave de Expedição Nv 1", 8, ICON.chave, () => makeKey(1)],
  ["Chave de Expedição Nv 2", 14, ICON.chave, () => makeKey(2)],
  ["Chave de Expedição Nv 3", 22, ICON.chave, () => makeKey(3)],
  ["Fragmento de Fenda", 15, ICON.fragmento, () => new ItemStack("fendas:fragmento_fenda", 1)],
  ["Cristal de Brisa", 6, ICON.cristal, () => new ItemStack("fendas:cristal_brisa", 1)],
  ["Maçã Dourada", 12, ICON.dourada, () => new ItemStack("minecraft:golden_apple", 1)],
  ["Pérola do Fim", 5, ICON.perola, () => new ItemStack("minecraft:ender_pearl", 1)],
];

/** a linha da loja que vende este item: preço e o que sai da compra */
export function linhaDaLoja(id: string): { preco: number; vezes: number; entrega: () => ItemStack } | undefined {
  const i = SHOP_FICHA.indexOf(id);
  return i < 0 ? undefined : { preco: SHOP[i][1], vezes: SHOP_FICHA.filter((x) => x === id).length, entrega: SHOP[i][3] };
}
/** Carrilhão e Harpa são de nível médio */
export const NIVEL_INSTRUMENTO: Record<string, number> = { "fendas:sinos_carrilhao": 6, "fendas:harpa_fiandeira": 6 };
/** onde começam as linhas das magias */
const PRIMEIRA_MAGIA = SHOP.findIndex(([n]) => /^(Pergaminho|Cinza de Guerra):/.test(n));
/** o que a ficha mostra para cada linha da loja (mesma ordem de SHOP) */
export const SHOP_FICHA: string[] = SHOP.map(([, , icon]) => (icon === "textures/items/apple_golden" ? "minecraft:golden_apple" : icon === ICON.perola ? "minecraft:ender_pearl" : icon.replace("textures/items/", "fendas:")));
LOJA_IDS.forEach((id, k) => (SHOP_FICHA[PRIMEIRA_MAGIA + k] = "skill:" + id));

/** este arquivo sobe antes de alguns módulos de habilidade, e a linha deles sairia com o id no lugar do nome */
export function nomesDaLoja(): string[] {
  LOJA_IDS.forEach((id, k) => (SHOP[PRIMEIRA_MAGIA + k] = vende(id)));
  return SHOP.map(([n]) => n);
}
const ehPocao = (id: string) => id.startsWith("fendas:pocao_");
/** linhas do Santuário: tudo, menos as poções */
export const linhasDoSantuario = () => SHOP_FICHA.map((id, i) => (ehPocao(id) ? -1 : i)).filter((i) => i >= 0);
/** linhas do Mercador da Academia: poções primeiro, depois os catalisadores do Santuário, aos mesmos preços */
export const linhasDaAcademia = () => SHOP_FICHA.map((id, i) => (CATALYSTS[id] || ehPocao(id) ? i : -1)).filter((i) => i >= 0).sort((a, b) => Number(ehPocao(SHOP_FICHA[b])) - Number(ehPocao(SHOP_FICHA[a])));
/** ataque, defesa e segunda opção de cada origem: o que o Mercador põe na frente com a chave ligada */
export const BASICO_DA_ORIGEM: Record<string, string[]> = {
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
export const FALA_DO_MERCADOR = "\"Guardo só o começo de cada caminho. O resto não se vende: está pelo mundo, com quem ainda sabe fazer. Repare no que dizem.\"";

export interface Prateleira {
  nome: string;
  icone: string;
  linhas: number[];
}
/** com a chave ligada: só o básico em habilidades, todos os itens e as poções, separados por uso */
export function prateleiras(p: Player): Prateleira[] {
  nomesDaLoja();
  const basicas = new Set(vendidas().map((id) => "skill:" + id));
  const todas = SHOP_FICHA.map((_, i) => i).filter((i) => !SHOP_FICHA[i].startsWith("skill:") || basicas.has(SHOP_FICHA[i]));
  const skill = (i: number) => (SHOP_FICHA[i].startsWith("skill:") ? SHOP_FICHA[i].slice(6) : "");
  const cls = getData(p).cls;
  const meu = (BASICO_DA_ORIGEM[cls] ?? []).map((id) => SHOP_FICHA.indexOf("skill:" + id)).filter((i) => i >= 0);
  const vara = new Set<string>([...VARINHAS.map((v) => v.id), ...ARTEFATOS.map((a) => a.id)]);
  const grupos: [string, string, (i: number) => boolean][] = [
    ["Golpes e técnicas", "textures/items/cinza_guerra", (i) => SKILLS[skill(i)]?.school === "tecnica"],
    ["Magias e canções", "textures/items/pergaminho", (i) => !!skill(i) && SKILLS[skill(i)].school !== "tecnica"],
    ["Cajados e instrumentos", "textures/items/cajado_aprendiz", (i) => !!CATALYSTS[SHOP_FICHA[i]] && !vara.has(SHOP_FICHA[i])],
    ["Varinhas e artefatos", "textures/items/varinha_aprendiz", (i) => vara.has(SHOP_FICHA[i])],
    ["Vassouras", VASSOURAS[0].item.replace("fendas:", "textures/items/"), (i) => !!vassouraDoItem(SHOP_FICHA[i])],
  ];
  const resto = new Set(todas);
  const out: Prateleira[] = meu.length ? [{ nome: `§eO começo do ${CLASS_BY_ID.get(cls)!.name}`, icone: CLASS_ICON[cls], linhas: meu }] : [];
  for (const [nome, icone, e] of grupos) {
    const linhas = todas.filter(e);
    for (const i of linhas) resto.delete(i);
    if (linhas.length) out.push({ nome, icone, linhas });
  }
  out.push({ nome: "Poções e viagem", icone: "textures/items/pocao_cura_1", linhas: [...resto].sort((a, b) => Number(ehPocao(SHOP_FICHA[b])) - Number(ehPocao(SHOP_FICHA[a]))) });
  return out;
}

async function mercadorEnxuto(p: Player): Promise<void> {
  let escolhida = 0;
  for (;;) {
    const grupos = prateleiras(p);
    const f = new Janela()
      .title("Mercador do Santuário")
      .retrato("r0p0")
      .foco(escolhida)
      .body(`§f${FALA_DO_MERCADOR}§r\n\n§7Você tem ${HL(countItem(p, "fendas:pena_celeste") + " Penas Celestes")}§7.`);
    for (const g of grupos) f.button(g.nome, g.icone);
    const res = await f.show(p);
    if (res.canceled || res.selection === undefined || !p.isValid) return;
    escolhida = res.selection;
    const g = grupos[escolhida];
    let foco: number | undefined;
    for (;;) {
      const penas = countItem(p, "fendas:pena_celeste");
      const j = new Janela().title(g.nome.replace(/§./g, "")).retrato("r0p0").foco(foco).body(`§7Você tem ${HL(penas + " Penas Celestes")}§7.`);
      for (const [name, cost, icon] of g.linhas.map((i) => SHOP[i])) j.button(`${name}\n${penas >= cost ? "§2" : "§4"}${cost} penas`, icon);
      j.button("§7Voltar");
      const r = await j.show(p);
      if (r.canceled || r.selection === undefined || !p.isValid) return;
      if (r.selection >= g.linhas.length) break;
      foco = r.selection;
      await compra(p, g.linhas[foco]);
      if (!p.isValid) return;
    }
  }
}

/** ficha, confirmação e entrega de uma linha da loja */
async function compra(p: Player, i: number): Promise<void> {
  const penas = countItem(p, "fendas:pena_celeste");
  const [name, cost, , make] = SHOP[i];
  const nv = vassouraDoItem(SHOP_FICHA[i])?.nivel ?? 0;
  const nvInst = NIVEL_INSTRUMENTO[SHOP_FICHA[i]] ?? 0;
  const cedo = getData(p).lvl < nv ? `Esta vassoura só obedece a quem chegou ao nível ${nv}.` : getData(p).lvl < nvInst ? `Este instrumento pede o nível ${nvInst}.` : "";
  if (!(await confirmaCompra(p, name.replace(/ §8.*/, ""), SHOP_FICHA[i], cost, penas, cedo))) return;
  let comprado: ItemStack | undefined;
  try {
    comprado = make(); // item que ainda não existe no pacote não pode custar penas
  } catch {}
  if (!comprado) return msg(p, "§7Este item ainda não está à venda.");
  if (!takeItem(p, "fendas:pena_celeste", cost)) return msg(p, "§cPenas insuficientes.");
  give(p, comprado);
  msg(p, `§aComprou: ${name}`);
}

export async function shopMenu(p: Player, foco?: number, academia = false): Promise<void> {
  if (!academia && comChave(p)) return mercadorEnxuto(p);
  nomesDaLoja();
  const linhas = academia ? linhasDaAcademia() : linhasDoSantuario();
  for (;;) {
    const penas = countItem(p, "fendas:pena_celeste");
    const f = new Janela().title(academia ? "Mercador de Magia" : "Mercador do Santuário").retrato(academia ? `r${RACE_BY_ID.get("ventano")!.idx}p0` : "r0p0").foco(foco).body(`§7Você tem ${HL(penas + " Penas Celestes")}§7. Escolha um item para ver o que ele faz.`);
    for (const [name, cost, icon] of linhas.map((i) => SHOP[i])) f.button(`${name}\n${penas >= cost ? "§2" : "§4"}${cost} penas`, icon);
    const res = await f.show(p);
    if (res.canceled || res.selection === undefined) return;
    foco = res.selection;
    await compra(p, linhas[foco]);
    if (!p.isValid) return;
  }
}

telas.loja = (p) => shopMenu(p);
telas.diario = (p) => openDiario(p);

// ---------------- Altar ----------------
export async function altarMenu(p: Player) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  const slot = p.selectedSlotIndex;
  const item = inv?.getItem(slot);
  const info: KeyInfo | undefined = readKey(item);
  if (!info) {
    await new Janela()
      .title("Altar de Expedição")
      .body("§7Segure uma §bChave de Expedição§7 e use o Altar.\n\nTodos a até 8 blocos entram juntos.\nChaves vêm de missões, do Mercador e de expedições concluídas (a próxima chave é sempre um nível acima).")
      .button("Ok")
      .show(p);
    return;
  }
  const party = playersNear(p.dimension, p.location, 8);
  const res = await new Janela()
    .title(`Expedição Nv ${info.lvl}`)
    .body(
      `${T("Modificadores")} ${info.mods.length ? info.mods.map((m) => `\n§c• ${MODIFIERS[m].name}§7 — ${MODIFIERS[m].desc} (+${Math.round(MODIFIERS[m].bonus * 100)}%)`).join("") : "nenhum"}\n\n${T("Grupo")} (${party.length}): ${party.map((x) => x.name).join(", ")}\n\n§7A chave será consumida.`
    )
    .button1("§aEntrar")
    .button2("§7Cancelar")
    .show(p);
  if (res.canceled || res.selection !== 0) return;
  // consome a chave (confere que ainda está na mão)
  const now = inv?.getItem(slot);
  if (!readKey(now)) return;
  inv!.setItem(slot, undefined);
  for (const x of party) msg(x, "§bO Altar desperta… as ruínas se montam.");
  const ok = await startExpedition(party, info);
  if (!ok) {
    give(p, makeKey(info.lvl, info.mods, info.seed));
    msg(p, "§cA expedição falhou ao se formar. Sua chave foi devolvida.");
  }
}

export function starterKit(p: Player) {
  const d = getData(p);
  if (d.kit) return;
  d.kit = true;
  markDirty(p);
  system.runTimeout(() => {
    give(p, new ItemStack("fendas:emblema", 1));
    give(p, new ItemStack("fendas:diario", 1));
    give(p, new ItemStack("fendas:grimorio", 1));
    give(p, new ItemStack("fendas:fragmento_fenda", 1));
    give(p, makeKey(1));
    msg(p, "§b§lBem-vindo às Fendas.§r §7Você recebeu o §fEmblema§7 (povo, classe e habilidades), o §fDiário§7 (ficha e missões), um §fFragmento de Fenda§7 (viagem ao Arquipélago) e uma §fChave de Expedição§7.");
    msg(p, "§7Comece usando o §fEmblema§7 para escolher seu povo e sua classe.");
  }, 40);
}
