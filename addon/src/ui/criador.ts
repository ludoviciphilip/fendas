/**
 * Criador de personagem (0.14). O povo é escolhido em ui/menu.ts; daqui saem caminho (Fendas ou skin), corpo, pele, rosto, olhos,
 * marca, cabelo, cor e revisão. Cada clique já muda o personagem, que aparece numa câmera livre ao lado da janela.
 *
 * A lógica (abre, tela, clica, encerra) é separada da janela (criador) para o teste, que não consegue responder formulário.
 * `encerra` é a única saída da sessão: devolve câmera, movimento e desenho da armadura. Nunca toca no inventário.
 */
import {
  CommandPermissionLevel, CustomCommandParamType, CustomCommandStatus, EasingType, EntityDamageCause, InputPermissionCategory, Player, system, world,
} from "@minecraft/server";
import { uiManager } from "@minecraft/server-ui";
import { livre } from "../combat/camera_acao";
import { lockTarget } from "../combat/lockon";
import { getRT } from "../combat/state";
import { camAtual, camOcupada, reapplyCameraMode } from "../core/camera";
import { CorpoFendas, getData, markDirty } from "../core/data";
import { enemiesNear, living, log, msg, now } from "../core/util";
import { RACE_BY_ID } from "../races/defs";
import { encerraForma } from "../races/formas";
import { trocaDeRaca } from "../races/poderes";
import { atualiza, semDesenho } from "../realm/armaduras";
import { aplicaCabelo, temCabelo } from "../realm/cabelos";
import { CORES, CORTES } from "../realm/cabelos_dados";
import { CORPO_PADRAO, aplicaCorpo, escolheCorpo, temCorpo } from "../realm/corpos";
import { ALTURAS, PORTES, POVOS_CORPO } from "../realm/corpos_dados";
import { Janela } from "./janela";

export type Etapa = "caminho" | "corpo" | "pele" | "rosto" | "olhos" | "marca" | "cabelo" | "cor" | "revisao";
/** "povo": voltar da primeira etapa na criação; "sai": voltar no Ferreiro */
export type Fim = "fica" | "ok" | "povo" | "sai";
export interface Botao {
  id: string;
  texto: string;
  icone?: string;
}
export interface Sessao {
  p: Player;
  /** onde abriu: trocar de dimensão encerra */
  dim?: string;
  /** primeira criação: a pessoa fica parada e protegida */
  primeira: boolean;
  etapa: Etapa;
  /** frente do personagem quando a janela abriu (graus) */
  yaw: number;
  /** volta da câmera em torno dele: atual e desejada (0 = de frente) */
  giro: number;
  quer: number;
  /** corpo montado antes de experimentar a skin, para não perder as escolhas */
  guardado?: CorpoFendas;
  foco?: number;
}

const PRESO = "fendas:criador_preso";
const FEITO = "fendas:aparencia_ok";
const AVISO = "fendas:aviso_corpo";
const sessoes = new Map<string, Sessao>();
export const criadorTeste = { sessoes, encerra: (p: Player) => encerra(p, "fechou"), esquece: (p: Player) => void (sessoes.delete(p.id), semDesenho.delete(p.id), camOcupada.delete(p.id)) };

/** personagem novo: o criador volta a abrir na criação */
export function esqueceAparencia(p: Player) {
  p.setDynamicProperty(FEITO, undefined);
  p.setDynamicProperty(AVISO, undefined);
}
export const aparenciaFeita = (p: Player) => p.getDynamicProperty(FEITO) === true;

function tenta(oque: string, f: () => void) {
  try {
    f();
  } catch (e) {
    log("criador: falhou", oque, String(e));
  }
}

// ---------------------------------------------------------------- estado do personagem
const corpoProprio = (p: Player) => {
  const d = getData(p);
  return temCorpo(d.race) && d.corpoFendas ? d.corpoFendas : undefined;
};

export function etapas(p: Player): Etapa[] {
  const d = getData(p);
  const out: Etapa[] = ["caminho", "corpo"];
  if (corpoProprio(p)) out.push("pele", "rosto", "olhos", "marca");
  if (temCabelo(p)) out.push("cabelo", ...(d.cabelo ? (["cor"] as Etapa[]) : []));
  out.push("revisao");
  return out;
}

const NOME_ETAPA: Record<Etapa, string> = {
  caminho: "Aparência", corpo: "Corpo", pele: "Pele", rosto: "Rosto", olhos: "Olhos", marca: "Marca", cabelo: "Cabelo", cor: "Cor do cabelo", revisao: "É você?",
};

type CampoFino = "pele" | "rosto" | "olhos" | "tatuagem";
const FINAS: Partial<Record<Etapa, [CampoFino, "peles" | "rostos" | "olhos" | "tatuagens"]>> = {
  pele: ["pele", "peles"], rosto: ["rosto", "rostos"], olhos: ["olhos", "olhos"], marca: ["tatuagem", "tatuagens"],
};

function resumo(p: Player): string {
  const d = getData(p), c = corpoProprio(p), P = POVOS_CORPO[d.race];
  const linhas = [`§6Povo:§r ${RACE_BY_ID.get(d.race)?.name ?? d.race}`, `§6Tipo:§r ${d.corpo === "f" ? "feminino" : "masculino"}`];
  if (c && P) linhas.push(`§6Porte:§r ${PORTES[c.porte]}`, `§6Altura:§r ${ALTURAS[c.altura]}`, `§6Pele:§r ${P.peles[c.pele]}`, `§6Rosto:§r ${P.rostos[c.rosto]}`, `§6Olhos:§r ${P.olhos[c.olhos]}`, `§6Marca:§r ${P.tatuagens[c.tatuagem]}`);
  else linhas.push("§6Aparência:§r a sua skin");
  if (temCabelo(p)) {
    const corte = CORTES.find((x) => x.id === d.cabelo);
    linhas.push(`§6Cabelo:§r ${corte ? `${corte.nome}, ${(CORES.find((x) => x.id === d.cabeloCor) ?? CORES[0]).nome}` : "o da sua skin"}`);
  }
  return linhas.join("\n");
}

/** o que a janela mostra na etapa atual */
export function tela(s: Sessao): { titulo: string; texto: string; botoes: Botao[] } {
  const p = s.p, d = getData(p), c = corpoProprio(p), P = POVOS_CORPO[d.race];
  const botoes: Botao[] = [];
  const op = (id: string, texto: string, atual: boolean, icone?: string) => botoes.push({ id, texto: atual ? `§e${texto}` : texto, icone });
  let texto = "";
  const fina = FINAS[s.etapa];
  if (s.etapa === "caminho") {
    if (temCorpo(d.race)) {
      texto = "§7Como o mundo vai ver você?";
      op("fendas", "Criar no Fendas\n§7Recomendado", !!c);
      op("skin", "Usar a minha skin", !c);
    } else {
      texto = "§7Seu povo ainda não tem corpo pronto por aqui. Você segue com a sua pele de viagem.";
      op("skin", "Usar a minha skin", true);
    }
  } else if (s.etapa === "corpo") {
    texto = c ? "§7Qualquer tipo, porte e altura. Só muda o que se vê." : "§7O tipo decide o corte das armaduras.";
    op("tipo", `Tipo: ${d.corpo === "f" ? "feminino" : "masculino"}`, false);
    if (c) {
      op("porte", `Porte: ${PORTES[c.porte]}`, false);
      op("altura", `Altura: ${ALTURAS[c.altura]}`, false);
    }
  } else if (fina && c && P) {
    const [campo, lista] = fina;
    P[lista].forEach((nome, i) => op(`${campo}:${i}`, nome, c[campo] === i));
  } else if (s.etapa === "cabelo") {
    op("corte:", "O da minha skin", !d.cabelo);
    const cor = (CORES.find((x) => x.id === d.cabeloCor) ?? CORES[0]).id;
    for (const x of CORTES) op(`corte:${x.id}`, x.nome, d.cabelo === x.id, `textures/ui/cabelos/${x.id}_${cor}`);
  } else if (s.etapa === "cor") {
    for (const x of CORES) op(`cor:${x.id}`, x.nome, (d.cabeloCor ?? CORES[0].id) === x.id, `textures/ui/cabelos/cor_${x.id}`);
  } else if (s.etapa === "revisao") {
    texto = resumo(p) + (s.primeira ? "\n\n§7O Ferreiro do Santuário muda tudo isto depois, menos o povo." : "");
  }
  if (s.etapa === "revisao") botoes.push({ id: "pronto", texto: "§aSou eu" });
  else if (s.etapa !== "caminho") botoes.push({ id: "continuar", texto: "§aContinuar" });
  if (s.etapa === "corpo" || s.etapa === "pele" || s.etapa === "cabelo" || s.etapa === "cor") botoes.push({ id: "virar", texto: s.quer % 360 ? "Ver de frente" : "Ver de costas" });
  botoes.push({ id: "sortear", texto: "Sortear" }, { id: "voltar", texto: "§7Voltar" });
  return { titulo: NOME_ETAPA[s.etapa], texto, botoes };
}

const acaso = (n: number) => Math.floor(Math.random() * n);

function defineTipo(p: Player, tipo: "m" | "f") {
  if (corpoProprio(p)) escolheCorpo(p, { tipo });
  else {
    getData(p).corpo = tipo;
    markDirty(p);
  }
  atualiza(p);
}

function defineCabelo(p: Player, corte: string | undefined, cor?: string) {
  const d = getData(p);
  d.cabelo = corte;
  if (cor) d.cabeloCor = cor;
  markDirty(p);
  aplicaCabelo(p);
}

function caminho(s: Sessao, fendas: boolean) {
  const p = s.p, d = getData(p);
  if (fendas && temCorpo(d.race)) {
    // a marca começa em "nenhuma" (índice 0)
    if (!d.corpoFendas) escolheCorpo(p, s.guardado ?? { ...CORPO_PADRAO, tatuagem: 0 });
    // sugestão do povo, só para quem ainda não escolheu cor
    if (d.race === "shadar" && !d.cabeloCor) defineCabelo(p, d.cabelo ?? CORTES[0].id, "prata");
  } else {
    if (d.corpoFendas) s.guardado = { ...d.corpoFendas };
    escolheCorpo(p, "skin");
  }
}

function sorteia(s: Sessao, etapa: Etapa) {
  const p = s.p, d = getData(p), P = POVOS_CORPO[d.race];
  if (etapa === "corpo") {
    defineTipo(p, acaso(2) ? "f" : "m");
    if (corpoProprio(p)) escolheCorpo(p, { porte: acaso(PORTES.length), altura: acaso(ALTURAS.length) });
  }
  const fina = FINAS[etapa];
  if (fina && P && corpoProprio(p)) escolheCorpo(p, { [fina[0]]: acaso(P[fina[1]].length) });
  if (etapa === "cabelo" && temCabelo(p)) defineCabelo(p, CORTES[acaso(CORTES.length)].id);
  if ((etapa === "cabelo" || etapa === "cor") && temCabelo(p)) defineCabelo(p, d.cabelo, CORES[acaso(CORES.length)].id);
}

function vaiPara(s: Sessao, etapa: Etapa) {
  s.etapa = etapa;
  s.foco = undefined;
  if (etapa !== "revisao") s.quer = Math.round(s.giro / 360) * 360;
  enquadra(s);
}

/** um clique na janela */
export function clica(s: Sessao, id: string): Fim {
  const p = s.p;
  if (sessoes.get(p.id) !== s) return "sai";
  const lista = etapas(p);
  const i = lista.indexOf(s.etapa);
  const [campo, valor] = id.split(":");
  if (id === "voltar") {
    if (i <= 0) {
      const fim: Fim = s.primeira ? "povo" : "sai";
      encerra(p, "fechou");
      return fim;
    }
    vaiPara(s, lista[i - 1]);
  } else if (id === "continuar") vaiPara(s, lista[i + 1] ?? "revisao");
  else if (id === "pronto") {
    p.setDynamicProperty(FEITO, true);
    if (temCorpo(getData(p).race)) p.setDynamicProperty(AVISO, true);
    encerra(p, "fechou");
    return "ok";
  } else if (id === "virar") {
    s.quer = s.quer % 360 ? s.quer - 180 : s.quer + 180;
  } else if (id === "sortear") {
    if (s.etapa === "caminho") {
      caminho(s, temCorpo(getData(p).race) && !!acaso(2));
      vaiPara(s, "corpo");
    } else if (s.etapa === "revisao") for (const e of lista) sorteia(s, e);
    else sorteia(s, s.etapa);
  } else if (id === "fendas" || id === "skin") {
    caminho(s, id === "fendas");
    vaiPara(s, "corpo");
  } else if (id === "tipo") defineTipo(p, getData(p).corpo === "f" ? "m" : "f");
  else if (id === "porte" || id === "altura") {
    const c = corpoProprio(p);
    if (c) escolheCorpo(p, { [id]: (c[id] + 1) % (id === "porte" ? PORTES : ALTURAS).length });
  } else if (campo === "corte") defineCabelo(p, valor || undefined);
  else if (campo === "cor") defineCabelo(p, getData(p).cabelo, valor);
  else if (campo === "pele" || campo === "rosto" || campo === "olhos" || campo === "tatuagem") escolheCorpo(p, { [campo]: Number(valor) });
  else log("criador: botão desconhecido", id);
  return "fica";
}

// ---------------------------------------------------------------- câmera
/** distância e altura do olhar (acima dos pés) em cada etapa */
const PLANO: Record<Etapa, [number, number]> = {
  caminho: [3.4, 1.0], corpo: [3.4, 1.0], pele: [2.6, 1.2], rosto: [1.4, 1.55], olhos: [1.2, 1.6], marca: [1.4, 1.55], cabelo: [1.9, 1.45], cor: [1.9, 1.45], revisao: [3.4, 1.0],
};
const rumo = (graus: number) => ({ x: -Math.sin((graus * Math.PI) / 180), y: 0, z: Math.cos((graus * Math.PI) / 180) });

function enquadra(s: Sessao, ease = 0.4) {
  const p = s.p;
  if (!p.isValid) return;
  try {
    const [dist, alt] = PLANO[s.etapa];
    const f = rumo(s.yaw + s.giro);
    const olho = { x: p.location.x, y: p.location.y + alt, z: p.location.z };
    const d = Math.max(1, Math.min(dist, livre(p, olho, f, dist)));
    // olha um pouco à direita do personagem: ele fica na metade esquerda, livre da janela
    const lado = d * 0.42;
    const alvo = { x: olho.x + f.z * lado, y: olho.y, z: olho.z - f.x * lado };
    p.camera.setCamera("minecraft:free", {
      location: { x: alvo.x + f.x * d, y: alvo.y + 0.15, z: alvo.z + f.z * d },
      facingLocation: alvo,
      easeOptions: { easeTime: ease, easeType: EasingType.Linear },
    });
  } catch (e) {
    log("criador: câmera", String(e));
    encerra(p, "erro");
  }
}

// ---------------------------------------------------------------- entrada e saída
/** em arena trancada? o main liga à névoa: importar boss/nevoa daqui mudaria a ordem em que os módulos sobem */
export const arena: { trancada: (p: Player) => boolean } = { trancada: () => false };

/** por que não dá para abrir agora; undefined = pode */
export function recusa(p: Player): string | undefined {
  if (!living(p)) return "§7Agora não.";
  if (!getData(p).race) return "§7Primeiro diga de que povo você é (Emblema).";
  if (arena.trancada(p)) return "§7A névoa está fechada. Não é hora de espelho.";
  if (lockTarget(p) || now() - getRT(p).lastCombat < 200 || enemiesNear(p.dimension, p.location, 10).length) return "§7Há perigo perto demais.";
  if (p.isGliding || p.getComponent("minecraft:riding")) return "§7Ponha os pés no chão antes.";
  if (!p.getDynamicProperty(PRESO) && !p.inputPermissions.isPermissionCategoryEnabled(InputPermissionCategory.Movement)) return "§7Agora não.";
  return undefined;
}

function trava(p: Player, sim: boolean) {
  p.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, !sim);
  p.inputPermissions.setPermissionCategory(InputPermissionCategory.Jump, !sim);
}
/** devolve o movimento de quem o criador prendeu (serve também depois de queda do servidor ou saída) */
export function solta(p: Player) {
  if (!p.getDynamicProperty(PRESO)) return;
  trava(p, false);
  p.setDynamicProperty(PRESO, undefined);
}

/** começa a sessão: armadura some do desenho e a câmera vai para a frente. Devolve o motivo se não puder */
export function abre(p: Player, primeira: boolean): Sessao | string {
  encerra(p, "outra");
  const nao = recusa(p);
  if (nao) return nao;
  encerraForma(p, "vontade");
  const s: Sessao = { p, primeira, etapa: "caminho", yaw: p.getRotation().y, giro: 0, quer: 0 };
  s.dim = p.dimension.id;
  sessoes.set(p.id, s);
  try {
    camOcupada.set(p.id, Number.MAX_SAFE_INTEGER);
    semDesenho.add(p.id);
    atualiza(p);
    if (primeira) {
      p.setDynamicProperty(PRESO, true); // antes de prender
      trava(p, true);
      p.clearVelocity();
    }
    // parede na frente: procura um lado com espaço e vira o corpo para lá
    const cabeca = p.getHeadLocation();
    const lados = [0, 90, -90, 180].map((a) => ({ a, k: livre(p, cabeca, rumo(s.yaw + a), 3.6) }));
    const virada = lados.find((l) => l.k >= 3) ?? lados.sort((x, y) => y.k - x.k)[0];
    s.yaw += virada.a;
    if (virada.a && p.isOnGround) p.teleport(p.location, { rotation: { x: 0, y: s.yaw } });
    enquadra(s, 0.6);
  } catch (e) {
    log("criador: não abriu", p.name, String(e));
    encerra(p, "erro");
  }
  return sessoes.get(p.id) === s ? s : "§7O espelho não abriu. Tente de novo.";
}

export type Motivo = "fechou" | "dano" | "morte" | "saiu" | "dimensao" | "erro" | "outra";
/** a única saída. Pode ser chamada quantas vezes for */
export function encerra(p: Player, motivo: Motivo) {
  if (!sessoes.delete(p.id)) return;
  semDesenho.delete(p.id);
  camOcupada.delete(p.id);
  camAtual.delete(p.id);
  if (!p.isValid) return; // saiu: a volta solta o movimento e redesenha
  tenta("câmera", () => {
    p.camera.clear();
    reapplyCameraMode(p);
  });
  tenta("movimento", () => solta(p));
  tenta("armadura", () => atualiza(p));
  // no meio da troca de dimensão o jogo pode perder o que foi mandado: repete depois de chegar
  if (motivo === "dimensao") system.runTimeout(() => p.isValid && !sessoes.has(p.id) && tenta("movimento", () => (solta(p), atualiza(p))), 20);
  if (motivo !== "fechou" && motivo !== "outra") tenta("fechar janela", () => uiManager.closeAllForms(p));
}

const espera = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

/** a janela: fica aberta a cada clique até terminar, voltar ou fechar */
export async function criador(p: Player, primeira: boolean): Promise<"ok" | "povo" | "fechou"> {
  const s = abre(p, primeira);
  if (typeof s === "string") {
    msg(p, s);
    return "fechou";
  }
  try {
    let ocupado = 0;
    while (sessoes.get(p.id) === s) {
      const t = tela(s);
      const f = new Janela().lateral().title(t.titulo).body(t.texto).foco(s.foco);
      for (const b of t.botoes) f.button(b.texto, b.icone);
      const r = await f.show(p);
      if (sessoes.get(p.id) !== s) break;
      // o chat ainda fechando (comando): tenta de novo
      if (r.ocupado && ocupado++ < 40) {
        await espera(5);
        continue;
      }
      const b = r.selection === undefined ? undefined : t.botoes[r.selection];
      if (r.canceled || !b) break;
      s.foco = r.selection;
      const fim = clica(s, b.id);
      if (fim !== "fica") return fim === "sai" ? "fechou" : fim;
    }
  } catch (e) {
    log("criador: janela interrompida", p.name, String(e));
  } finally {
    if (sessoes.get(p.id) === s) encerra(p, "fechou");
  }
  return "fechou";
}

// ---------------------------------------------------------------- ligação com o resto do jogo
/** novo povo: pele, rosto, olhos e marca eram do outro. Poderes e provações quem apaga é trocaDeRaca */
export function aoTrocarPovo(p: Player) {
  const d = getData(p);
  if (d.corpoFendas) d.corpoFendas = { ...d.corpoFendas, pele: CORPO_PADRAO.pele, rosto: 0, olhos: 0, tatuagem: 0 };
  markDirty(p);
  aplicaCorpo(p);
  aplicaCabelo(p);
}

/** quem já jogava continua com a skin e fica sabendo, uma vez só, que pode ter um corpo */
export function avisaCorpo(p: Player): boolean {
  const d = getData(p);
  if (!d.cls || !temCorpo(d.race) || d.corpoFendas || p.getDynamicProperty(AVISO)) return false;
  p.setDynamicProperty(AVISO, true);
  msg(p, "§6O Ferreiro do Santuário aprendeu um ofício novo. §7Se quiser um corpo feito nas Fendas, peça a ele para §fMudar aparência§7. Sua skin continua como está.");
  return true;
}

/** /fendas:corpo <povo> <m|f> <esguio|medio|forte> */
export function comandoCorpo(p: Player, povo: string, tipo: string, porte: string): boolean {
  const k = povo.toLowerCase(), t = tipo.toLowerCase();
  const i = ["esguio", "medio", "forte"].indexOf(porte.toLowerCase().replace("é", "e"));
  if (!temCorpo(k) || !RACE_BY_ID.has(k) || (t !== "m" && t !== "f") || i < 0) {
    msg(p, `§7Use: /fendas:corpo <${Object.keys(POVOS_CORPO).join("|")}> <m|f> <esguio|medio|forte>`);
    return false;
  }
  const d = getData(p);
  if (d.race !== k) {
    trocaDeRaca(p, k, true);
    aoTrocarPovo(p);
  }
  escolheCorpo(p, { ...(d.corpoFendas ?? { ...CORPO_PADRAO, tatuagem: 0 }), tipo: t, porte: i });
  atualiza(p);
  return true;
}

world.beforeEvents.entityHurt.subscribe((ev) => {
  if (!sessoes.get(ev.hurtEntity.id)?.primeira) return;
  const c = ev.damageSource.cause;
  if (c === EntityDamageCause.override || c === EntityDamageCause.selfDestruct || c === EntityDamageCause.void) return;
  ev.damage = 0;
  ev.cancel = true;
});
world.afterEvents.entityHurt.subscribe((ev) => {
  if (sessoes.has(ev.hurtEntity.id) && ev.damage > 0) encerra(ev.hurtEntity as Player, "dano");
});
world.afterEvents.entityDie.subscribe((ev) => {
  if (sessoes.has(ev.deadEntity.id)) encerra(ev.deadEntity as Player, "morte");
});
world.afterEvents.playerDimensionChange.subscribe((ev) => encerra(ev.player, "dimensao"));
// o evento de saída não deixa mexer no mundo: só esquece; o movimento volta na entrada
world.beforeEvents.playerLeave.subscribe((ev) => criadorTeste.esquece(ev.player));
world.afterEvents.playerSpawn.subscribe((ev) =>
  system.runTimeout(() => {
    const p = ev.player;
    if (p.isValid && !sessoes.has(p.id)) tenta("soltar na volta", () => solta(p));
  }, 2)
);
// giro da câmera; na revisão ela dá a volta devagar, para mostrar as costas
system.runInterval(() => {
  for (const s of sessoes.values()) {
    if (!s.p.isValid || !living(s.p)) {
      encerra(s.p, "morte");
      continue;
    }
    if (s.p.dimension.id !== s.dim) {
      encerra(s.p, "dimensao"); // o evento do jogo pode demorar
      continue;
    }
    if (s.etapa === "revisao") s.quer += 3;
    const falta = s.quer - s.giro;
    if (!falta) continue;
    s.giro += Math.max(-15, Math.min(15, falta));
    enquadra(s, 0.1);
  }
}, 2);

system.beforeEvents.startup.subscribe((ev) => {
  const comando = (name: string, description: string, params: string[], faz: (p: Player, ...a: string[]) => void) =>
    ev.customCommandRegistry.registerCommand(
      { name, description, permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false, mandatoryParameters: params.map((n) => ({ name: n, type: CustomCommandParamType.String })) },
      (origin, ...a: string[]) => {
        const p = origin.sourceEntity;
        if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
        system.run(() => faz(p as Player, ...a));
        return { status: CustomCommandStatus.Success };
      }
    );
  comando("fendas:criador", "Abre o criador de personagem (admin, teste)", [], (p) => void criador(p, false));
  comando("fendas:corpo", "Veste um corpo do Fendas; muda o povo se preciso (admin, teste)", ["povo", "tipo", "porte"], (p, povo, tipo, porte) => void comandoCorpo(p, povo, tipo, porte));
});
