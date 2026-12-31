/**
 * Lugares de poder (docs/MAGIA.md, 0.15.50). A obra é de world/lugares_poder_dados.ts e placement.ts; aqui estão o
 * guardião, o estado de cada lugar (gravado no mundo, por lugar) e a bênção. Vencido o guardião, o lugar fica ativo por
 * dois dias do jogo e quem lutou leva a bênção do elemento em qualquer lugar e dimensão: 12% menos mana nas magias dele e
 * mana voltando 15% mais depressa; a até `raio` de um lugar ativo do elemento, 20% e 50%. Lutou quem feriu o guardião
 * (direto ou por criatura sua) ou lançou magia perto durante a luta. A bênção vem só do estado do mundo: sobrevive a
 * morte, saída e reinício, e acaba na mesma hora para todos. O feixe é de world/lugares_poder_feixe.ts.
 * Nada aqui toca em bloco. Teste: fendas:simlugarespoder
 */
import { Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { getRT } from "../combat/state";
import { worldGet, worldSet } from "../core/data";
import { alive, distXZ, isOverworld, living, log, msg, now, rand } from "../core/util";
import { aoSoltar, regenMana } from "../magia/ajustes";
import { descontoDoLugar } from "../magia/favores";
import type { Dominio } from "../magia/formas";
import { Sinal, sinalDe } from "../magia/sinais";
import { rewardItems, spawnMob } from "../realm/mobs";
import { PROP_POSTO, TAG_GUARDA, eventoDeGuarda } from "./guardioes";
import { LUGARES_PODER } from "./lugares_poder_dados";
import { passoDosFeixes } from "./lugares_poder_feixe";
import { SiteRecord, nearbySites, structureSites } from "./placement";

export const LUGAR = {
  /** junto de um lugar ativo do elemento */
  desconto: 0.2,
  regen: 1.5,
  /** no resto do mundo */
  descontoLonge: 0.12,
  regenLonge: 1.15,
  /** até onde lançar magia durante a luta conta como lutar */
  apoio: 24,
  /** dois dias do jogo */
  livre: 48000,
  /** o guardião aparece com alguém a até isto do centro */
  chega: 48,
  /** e só volta sem ninguém a menos disto */
  folga: 24,
  /** acima ou abaixo do centro, o efeito ainda vale */
  altura: 12,
  /** quanto o guardião pode se afastar do posto */
  corrente: 14,
  /** voltas de 1 s sem achar o guardião, com o posto carregado, até dar por sumido */
  sumico: 10,
  /** passos desde o último golpe para alguém ainda estar em luta */
  luta: 200,
};
export { TAG_GUARDA };
const PROP = "fendas:lugar";

/** quem guarda cada elemento; raio e sombra reaproveitam o inimigo que mais combina (não há modelo próprio). O hpmul
 * leva os dois a uns 130 de vida, perto dos magos (realm/faixas.ts) */
export const GUARDIAO: Partial<Record<Dominio, { kind: string; hpmul?: number; dmgmul?: number; nome?: string; premio?: string }>> = {
  fogo: { kind: "mago_brasa" },
  gelo: { kind: "mago_geada" },
  raio: { kind: "espectro_vento", hpmul: 2.2, dmgmul: 1.2, nome: "§6Guardião da Tormenta", premio: "minecraft:amethyst_shard" },
  sombra: { kind: "desbotado_pranteadora", hpmul: 4.5, dmgmul: 1.5, nome: "§6Guardiã da Sombra", premio: "minecraft:ender_pearl" },
};
const ELEMENTO: Partial<Record<Dominio, string>> = { fogo: "fogo", gelo: "gelo", raio: "raio", sombra: "sombra" };
/** as magias que cada bênção alivia; na de sombra, maldições e necromancia também */
export const CONTA: Partial<Record<Dominio, Sinal[]>> = { fogo: ["fogo"], gelo: ["gelo"], raio: ["raio"], sombra: ["sombra", "maldicao", "necromancia"] };

/** relógio trocável: os testes adiantam os dois dias */
export const relogio = { agora: (): number => world.getAbsoluteTime() };

export interface Sitio {
  chave: string;
  tipo: string;
  centro: Vector3;
}
interface Estado {
  guarda?: string;
  livreAte?: number;
  /** já apareceu alguma vez: daí em diante só volta com folga e fora de luta */
  visto?: boolean;
  /** ids de quem está lutando contra o guardião de agora */
  lutou?: string[];
  /** ids com a bênção deste lugar (e, vencido o prazo, quem falta avisar) */
  quem?: string[];
  tipo?: string;
  centro?: Vector3;
}

let cache: { t: number; v: Sitio[] } | undefined;
export function sitios(): Sitio[] {
  if (cache && now() - cache.t < 100) return cache.v;
  const v = new Map<string, Sitio>();
  for (const s of structureSites({ includeForce: true }) as SiteRecord[]) {
    if (s.status !== "done" || !s.center || !LUGARES_PODER[s.type]) continue;
    const chave = `${s.type}@${Math.round(s.center.x)},${Math.round(s.center.z)}`;
    v.set(chave, { chave, tipo: s.type, centro: s.center });
  }
  cache = { t: now(), v: [...v.values()] };
  return cache.v;
}

let estados: Record<string, Estado> | undefined;
const todos = () => (estados ??= worldGet<Record<string, Estado>>("lugares_poder", {}));
export const estadoDoLugar = (chave: string): Estado => todos()[chave] ?? {};
function grava(chave: string, e: Estado) {
  todos()[chave] = e;
  worldSet("lugares_poder", todos());
}

export function livre(chave: string): boolean {
  const e = estadoDoLugar(chave);
  if (e.livreAte === undefined) return false;
  const falta = e.livreAte - relogio.agora();
  // `/time set` pode voltar o relógio: nunca mais que os dois dias pela frente
  if (falta > LUGAR.livre) grava(chave, { ...e, livreAte: relogio.agora() + LUGAR.livre });
  return falta > 0;
}

const dentro = (q: Vector3, tipo: string, c: Vector3) => distXZ(q, c) <= LUGARES_PODER[tipo].raio && Math.abs(q.y - c.y) <= LUGAR.altura;

export interface Bencao {
  dom: Dominio;
  /** junto de um lugar ativo do elemento: valem os números maiores */
  perto: boolean;
  /** ticks até o guardião voltar */
  falta: number;
}
/** as bênçãos de `p`, uma por elemento */
export function bencaosDe(p: Player): Bencao[] {
  const ativos = Object.entries(todos()).filter(([chave, e]) => e.tipo && e.centro && livre(chave));
  const minhas = new Map<Dominio, Bencao>();
  for (const [, e] of ativos) {
    if (!e.quem?.includes(p.id)) continue;
    const dom = LUGARES_PODER[e.tipo!].dominio;
    const falta = Math.max(e.livreAte! - relogio.agora(), minhas.get(dom)?.falta ?? 0);
    minhas.set(dom, { dom, falta, perto: false });
  }
  if (minhas.size && isOverworld(p.dimension))
    for (const [, e] of ativos) {
      const b = minhas.get(LUGARES_PODER[e.tipo!].dominio);
      if (b && dentro(p.location, e.tipo!, e.centro!)) b.perto = true;
    }
  return [...minhas.values()];
}
/** o lugar ativo em que `p` está, se tem a bênção do elemento dele */
export function lugarDe(p: Player): Sitio | undefined {
  if (!isOverworld(p.dimension)) return undefined;
  const doms = new Set(bencaosDe(p).map((b) => b.dom));
  return sitios().find((s) => doms.has(LUGARES_PODER[s.tipo].dominio) && dentro(p.location, s.tipo, s.centro) && livre(s.chave));
}

/** minutos de jogo até o guardião voltar */
const minutos = (ticks: number) => {
  const n = Math.max(1, Math.ceil(ticks / 1200));
  return n === 1 ? "falta 1 minuto" : `faltam ${n} minutos`;
};
/** a linha do Diário; vazia sem bênção */
export function textoDasBencaos(p: Player): string {
  return bencaosDe(p)
    .map((b) => `§d${ELEMENTO[b.dom]}§7 (${minutos(b.falta)} de jogo${b.perto ? ", forte aqui" : ""})`)
    .join("  ");
}

const porCento = (n: number) => `${Math.round(n * 100)}%`;
/** as páginas do Grimório: uma por bênção, com o que ela dá agora, e o que vale para todas; vazia sem bênção */
export function paginasDasBencaos(p: Player): string[] {
  const minhas = bencaosDe(p);
  if (!minhas.length) return [];
  const forte = minhas.some((b) => b.perto);
  return [
    ...minhas.map((b) => {
      const n = ELEMENTO[b.dom] ?? b.dom;
      const vale = b.dom === "sombra" ? "Magias de sombra, maldição e necromancia" : `Magias de ${n}`;
      const onde = b.perto ? "\n§aMais forte: você está no lugar de poder.§r" : "";
      return `§d${n[0].toUpperCase()}${n.slice(1)}§r  §8${minutos(b.falta)}§r\n§7${vale} gastam §f${porCento(b.perto ? LUGAR.desconto : LUGAR.descontoLonge)}§7 menos mana.${onde}`;
    }),
    `§bSua mana§r\n§7Volta §f${porCento((forte ? LUGAR.regen : LUGAR.regenLonge) - 1)}§7 mais depressa. Ter várias bênçãos não soma aqui.`,
    ...(forte ? [] : ["§8Perto do lugar de poder, a bênção fica mais forte."]),
  ];
}

descontoDoLugar.f = (p, id) => {
  const s = sinalDe(id);
  const b = bencaosDe(p).find((b) => CONTA[b.dom]?.includes(s));
  return b ? (b.perto ? LUGAR.desconto : LUGAR.descontoLonge) : 0;
};
// não soma entre bênçãos: vale a melhor
regenMana.push((p) => {
  const b = bencaosDe(p);
  return b.some((x) => x.perto) ? LUGAR.regen : b.length ? LUGAR.regenLonge : 1;
});

export const postoDe = (s: Sitio): Vector3 => {
  const g = LUGARES_PODER[s.tipo].guarda;
  return { x: s.centro.x + g.dx, y: s.centro.y + g.dy, z: s.centro.z + g.dz };
};

const jogadores = () => world.getAllPlayers().filter((p) => p.isValid && isOverworld(p.dimension));
const emLuta = (p: Player) => {
  const t = getRT(p).lastCombat;
  return t > 0 && now() - t < LUGAR.luta;
};
const dono = (e: Entity) => {
  try {
    const k = e.getDynamicProperty(PROP);
    return typeof k === "string" ? k : undefined;
  } catch {
    return undefined;
  }
};
const caindo = (e: Entity) => !!e.getDynamicProperty("fendas:morrendo");
const sumico = new Map<string, number>();

function chama(s: Sitio): Entity | undefined {
  const g = GUARDIAO[LUGARES_PODER[s.tipo].dominio];
  if (!g) return undefined;
  const e = spawnMob(world.getDimension("overworld"), g.kind, postoDe(s), { tag: TAG_GUARDA, hpmul: g.hpmul, dmgmul: g.dmgmul, name: g.nome, couraca: g.premio ? 3 : undefined, evento: eventoDeGuarda(g.kind) });
  e?.setDynamicProperty(PROP, s.chave);
  e?.setDynamicProperty(PROP_POSTO, postoDe(s));
  return e;
}

/** o último golpe em cada guardião: só durante a luta lançar magia conta */
const golpeEm = new Map<string, number>();
function marcaLuta(chave: string, id: string) {
  const e = estadoDoLugar(chave);
  if (e.lutou?.includes(id)) return;
  todos()[chave] = { ...e, lutou: [...(e.lutou ?? []), id] };
  // pode estar dentro de um beforeEvents: a gravação fica para depois
  system.run(() => worldSet("lugares_poder", todos()));
}
/** quem está por trás do golpe: o jogador ou o dono da criatura */
function jogadorDe(e: Entity | undefined): string | undefined {
  try {
    if (!e) return undefined;
    if (e.typeId === "minecraft:player") return e.id;
    const d = e.getComponent("minecraft:tameable")?.tamedToPlayerId ?? e.getDynamicProperty("fendas:dono");
    return typeof d === "string" ? d : undefined;
  } catch {
    return undefined;
  }
}
/** suporte: quem lança magia perto do guardião, com a luta acontecendo, também lutou */
function apoiou(p: Player) {
  if (!isOverworld(p.dimension)) return;
  for (const [chave, e] of Object.entries(todos())) {
    if (!e.guarda || now() - (golpeEm.get(chave) ?? -1e9) > LUGAR.luta) continue;
    const g = world.getEntity(e.guarda);
    if (g?.isValid && distXZ(g.location, p.location) <= LUGAR.apoio) marcaLuta(chave, p.id);
  }
}

/** quem lutou e venceu um lugar de poder (realm/trajes.ts) */
export const aoVencerLugar: ((quem: Player[], s: Sitio) => void)[] = [];
/** a vitória: dois dias de lugar ativo, a bênção de quem lutou e um prêmio para cada um por perto */
function venceu(s: Sitio) {
  const quem = estadoDoLugar(s.chave).lutou ?? [];
  grava(s.chave, { visto: true, livreAte: relogio.agora() + LUGAR.livre, quem, tipo: s.tipo, centro: s.centro });
  sumico.delete(s.chave);
  golpeEm.delete(s.chave);
  const dom = LUGARES_PODER[s.tipo].dominio;
  const g = GUARDIAO[dom];
  for (const p of world.getAllPlayers()) {
    const perto = p.isValid && isOverworld(p.dimension) && distXZ(p.location, s.centro) <= 32;
    if (quem.includes(p.id)) msg(p, `§dBênção do ${ELEMENTO[dom]}: §7vale em qualquer lugar até o guardião voltar.`);
    else if (perto) msg(p, "§7O guardião caiu. A bênção é de quem lutou contra ele.");
    // os magos do mundo já entregam o próprio prêmio (world/magos.ts)
    if (perto && g?.premio) rewardItems(p, [new ItemStack("fendas:pena_celeste", rand.int(3, 5)), new ItemStack(g.premio, rand.int(1, 2))]);
  }
  passoDosFeixes(jogadores());
  const lutaram = world.getAllPlayers().filter((p) => p.isValid && quem.includes(p.id));
  for (const f of aoVencerLugar)
    try {
      f(lutaram, s);
    } catch (e) {
      log("lugar de poder: prêmio", String(e));
    }
  log("lugar de poder vencido", s.chave, "bênção para", quem.length);
}

/** passado o prazo, avisa quem tinha a bênção; quem está fora ouve quando voltar */
function avisaOFim() {
  for (const [chave, e] of Object.entries(todos())) {
    if (!e.quem?.length || !e.tipo || livre(chave)) continue;
    const dom = LUGARES_PODER[e.tipo].dominio;
    const resta = e.quem.filter((id) => {
      const p = world.getAllPlayers().find((x) => x.id === id);
      if (!p?.isValid) return true;
      if (!bencaosDe(p).some((b) => b.dom === dom)) msg(p, `§7A bênção do ${ELEMENTO[dom]} acabou: o guardião voltou.`);
      return false;
    });
    if (resta.length !== e.quem.length) grava(chave, { ...estadoDoLugar(chave), quem: resta });
  }
}

function cuida(s: Sitio, ps: Player[]) {
  const perto = Math.min(...ps.map((p) => distXZ(p.location, s.centro)));
  if (!(perto <= 96)) return;
  const dim = world.getDimension("overworld");
  const posto = postoDe(s);
  try {
    if (!dim.getBlock(posto)) return; // pedaço não carregado: não se julga nada
  } catch {
    return;
  }
  const achados = dim.getEntities({ tags: [TAG_GUARDA], location: s.centro, maxDistance: 96 }).filter((e) => dono(e) === s.chave && living(e));
  if (livre(s.chave)) {
    for (const e of achados) if (!caindo(e)) e.remove();
    return;
  }
  const E = estadoDoLugar(s.chave);
  const salvo = E.guarda ? (achados.find((e) => e.id === E.guarda) ?? world.getEntity(E.guarda)) : undefined;
  const guarda = salvo && alive(salvo) && living(salvo) ? salvo : E.guarda ? undefined : achados[0];
  // nunca dois: o que sobrar (mundo que caiu no meio, pedaço que voltou) sai
  if (guarda) for (const e of achados) if (e.id !== guarda.id && !caindo(e)) e.remove();
  if (guarda) {
    sumico.delete(s.chave);
    if (E.guarda !== guarda.id) grava(s.chave, { ...E, guarda: guarda.id, visto: true });
    if (caindo(guarda)) return venceu(s);
    // guardião que nasceu antes da corrente existir
    if (!guarda.getDynamicProperty(PROP_POSTO)) guarda.setDynamicProperty(PROP_POSTO, posto);
    if (distXZ(guarda.location, posto) > LUGAR.corrente || Math.abs(guarda.location.y - posto.y) > 8) guarda.tryTeleport(posto);
    return;
  }
  if (E.guarda) {
    if (perto > LUGAR.chega) return;
    const n = (sumico.get(s.chave) ?? 0) + 1;
    sumico.set(s.chave, n);
    if (n >= LUGAR.sumico) {
      sumico.delete(s.chave);
      grava(s.chave, { ...estadoDoLugar(s.chave), guarda: undefined, lutou: [], visto: true });
    }
    return;
  }
  if (perto > LUGAR.chega) return;
  if (E.visto && (perto < LUGAR.folga || ps.some((p) => distXZ(p.location, s.centro) <= LUGAR.chega && emLuta(p)))) return;
  const novo = chama(s);
  if (novo) grava(s.chave, { ...E, livreAte: undefined, lutou: [], visto: true, guarda: novo.id });
}

const onde = new Map<string, string>();
function avisa(p: Player) {
  const s = lugarDe(p);
  const antes = onde.get(p.id);
  if (s?.chave === antes) return;
  if (s) onde.set(p.id, s.chave);
  else onde.delete(p.id);
  if (!s && !bencaosDe(p).length) return; // a bênção acabou: o aviso do fim já disse
  try {
    p.onScreenDisplay.setActionBar(s ? "§dLugar ativo: §7aqui a sua bênção é mais forte." : "§7Longe do lugar, a bênção fica mais fraca.");
  } catch {}
}

export function passoDosLugares() {
  const ps = jogadores();
  if (ps.length)
    for (const s of sitios()) {
      try {
        cuida(s, ps);
      } catch (e) {
        log("lugar de poder:", s.chave, String(e));
      }
    }
  avisaOFim();
  passoDosFeixes(ps);
  for (const p of world.getAllPlayers()) avisa(p);
}

export function startLugaresPoder() {
  world.beforeEvents.entityHurt.subscribe((ev) => {
    if (ev.damage <= 0) return;
    const chave = dono(ev.hurtEntity);
    const id = chave && jogadorDe(ev.damageSource.damagingEntity);
    if (!chave || !id || estadoDoLugar(chave).guarda !== ev.hurtEntity.id) return;
    golpeEm.set(chave, now());
    marcaLuta(chave, id);
  });
  aoSoltar.push(apoiou);
  world.afterEvents.entityDie.subscribe((ev) => {
    const e = ev.deadEntity;
    const chave = dono(e);
    if (!chave || estadoDoLugar(chave).guarda !== e.id) return;
    const s = sitios().find((x) => x.chave === chave);
    if (!s) return;
    // morto sem ninguém ter lutado nem estar por perto (queda, /kill) não é vitória: volta pela regra de sempre
    if (estadoDoLugar(chave).lutou?.length || jogadores().some((p) => distXZ(p.location, s.centro) <= LUGAR.chega)) venceu(s);
    else grava(chave, { visto: true });
  });
  system.runInterval(() => void (lugaresTeste.parado || passoDosLugares()), 20);
}

/** world/lugares_poder_feixe.ts: os lugares ativos agora */
export const lugaresAtivos = (): { chave: string; tipo: string; centro: Vector3 }[] =>
  Object.entries(todos()).flatMap(([chave, e]) => (e.tipo && e.centro && livre(chave) ? [{ chave, tipo: e.tipo, centro: e.centro }] : []));

// ---------------- Diário ----------------
const BOATO: Partial<Record<Dominio, string>> = {
  fogo: "dizem que ali o chão nunca esfria",
  gelo: "dizem que o gelo ali não derrete nem ao sol",
  raio: "dizem que ali o ar estala sem nuvem no céu",
  sombra: "dizem que ali a sombra não acompanha o sol",
};
/** a linha dos rumores para o lugar mais próximo; a direção e a distância arredondada ficam por conta do Diário */
export function lugarMaisProximo(loc: Vector3): { cx: number; cz: number; dist: number; boato: string } | undefined {
  return Object.entries(LUGARES_PODER)
    .flatMap(([tipo, d]) =>
      nearbySites(loc, { type: tipo, regions: 2 })
        .filter((s) => s.type === tipo)
        .map((s) => ({ ...s, boato: BOATO[d.dominio] ?? "" })),
    )
    .sort((a, b) => a.dist - b.dist)[0];
}

// ---------------- /fendas:teste ----------------
const maisPerto = (p: Player) => sitios().sort((a, b) => distXZ(a.centro, p.location) - distXZ(b.centro, p.location))[0];
function tiraGuarda(s: Sitio) {
  for (const e of world.getDimension("overworld").getEntities({ tags: [TAG_GUARDA] })) if (dono(e) === s.chave) e.remove();
}
export function venceGuardiao(p: Player): string {
  const s = maisPerto(p);
  if (!s) return "§7Nenhum lugar de poder construído. Use /fendas:irpara lugar_fogo (ou gelo, raio, sombra).";
  marcaLuta(s.chave, p.id); // quem aperta o botão conta como quem lutou
  tiraGuarda(s);
  venceu(s);
  return `§aGuardião de ${s.chave} vencido: lugar ativo por dois dias do jogo.`;
}
export function devolveGuardiao(p: Player): string {
  const s = maisPerto(p);
  if (!s) return "§7Nenhum lugar de poder construído.";
  tiraGuarda(s);
  const e = estadoDoLugar(s.chave);
  grava(s.chave, { quem: e.quem, tipo: e.tipo, centro: e.centro });
  avisaOFim();
  passoDosFeixes(jogadores());
  return `§aGuardião de ${s.chave} devolvido: aparece em 1 s se você estiver a até ${LUGAR.chega} blocos.`;
}

/** só para os sims: `reinicia` esquece a memória como um reinício do servidor */
export const lugaresTeste = {
  /** o sim dá os passos na mão */
  parado: false,
  reinicia: () => {
    cache = undefined;
    estados = undefined;
    sumico.clear();
    golpeEm.clear();
    onde.clear();
  },
  esquece: (chave: string) => {
    delete todos()[chave];
    worldSet("lugares_poder", todos());
  },
};
