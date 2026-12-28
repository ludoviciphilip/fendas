/**
 * Lugares de poder (docs/MAGIA.md, 0.15.47). A obra é de world/lugares_poder_dados.ts e placement.ts; aqui estão o
 * guardião, o estado de cada lugar (gravado no mundo, por lugar) e o efeito de quem o venceu: por dois dias do jogo, a até
 * `raio` do centro, a mana volta 50% mais depressa e a magia do elemento gasta 20% menos, para todos, também em duelo.
 * Nada aqui toca em bloco. Teste: fendas:simlugarespoder
 */
import { Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { getRT } from "../combat/state";
import { worldGet, worldSet } from "../core/data";
import { alive, distXZ, isOverworld, living, log, msg, now, rand } from "../core/util";
import { regenMana } from "../magia/ajustes";
import { descontoDoLugar } from "../magia/favores";
import type { Dominio } from "../magia/formas";
import { sinalDe } from "../magia/sinais";
import { rewardItems, spawnMob } from "../realm/mobs";
import { PROP_POSTO, TAG_GUARDA } from "./guardioes";
import { LUGARES_PODER } from "./lugares_poder_dados";
import { SiteRecord, nearbySites, structureSites } from "./placement";

export const LUGAR = {
  desconto: 0.2,
  regen: 1.5,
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

const dentro = (q: Vector3, s: Sitio) => distXZ(q, s.centro) <= LUGARES_PODER[s.tipo].raio && Math.abs(q.y - s.centro.y) <= LUGAR.altura;
/** o lugar vencido em que `p` está */
export const lugarDe = (p: Player): Sitio | undefined => (isOverworld(p.dimension) ? sitios().find((s) => dentro(p.location, s) && livre(s.chave)) : undefined);

descontoDoLugar.f = (p, id) => {
  const s = lugarDe(p);
  return s && sinalDe(id) === LUGARES_PODER[s.tipo].dominio ? LUGAR.desconto : 0;
};
regenMana.push((p) => (lugarDe(p) ? LUGAR.regen : 1));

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
  const e = spawnMob(world.getDimension("overworld"), g.kind, postoDe(s), { tag: TAG_GUARDA, hpmul: g.hpmul, dmgmul: g.dmgmul, name: g.nome, couraca: g.premio ? 3 : undefined });
  e?.setDynamicProperty(PROP, s.chave);
  e?.setDynamicProperty(PROP_POSTO, postoDe(s));
  return e;
}

/** a vitória: dois dias de lugar livre e um prêmio para cada um por perto */
function venceu(s: Sitio) {
  grava(s.chave, { visto: true, livreAte: relogio.agora() + LUGAR.livre });
  sumico.delete(s.chave);
  const g = GUARDIAO[LUGARES_PODER[s.tipo].dominio];
  for (const p of jogadores()) {
    if (distXZ(p.location, s.centro) > 32) continue;
    msg(p, "§dO guardião caiu. O lugar é de vocês por dois dias.");
    // os magos do mundo já entregam o próprio prêmio (world/magos.ts)
    if (g?.premio) rewardItems(p, [new ItemStack("fendas:pena_celeste", rand.int(3, 5)), new ItemStack(g.premio, rand.int(1, 2))]);
  }
  log("lugar de poder vencido", s.chave);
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
  const E = estadoDoLugar(s.chave);
  if (livre(s.chave)) {
    for (const e of achados) if (!caindo(e)) e.remove();
    return;
  }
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
      grava(s.chave, { visto: true });
    }
    return;
  }
  if (perto > LUGAR.chega) return;
  if (E.visto && (perto < LUGAR.folga || ps.some((p) => distXZ(p.location, s.centro) <= LUGAR.chega && emLuta(p)))) return;
  const novo = chama(s);
  if (novo) grava(s.chave, { visto: true, guarda: novo.id });
}

const onde = new Map<string, string>();
function avisa(p: Player) {
  const s = lugarDe(p);
  const antes = onde.get(p.id);
  if (s?.chave === antes) return;
  if (s) onde.set(p.id, s.chave);
  else onde.delete(p.id);
  try {
    p.onScreenDisplay.setActionBar(s ? `§dLugar de poder: §7a mana volta mais depressa e a magia de ${ELEMENTO[LUGARES_PODER[s.tipo].dominio]} pesa menos.` : "§7Você deixou o lugar de poder.");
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
  for (const p of world.getAllPlayers()) avisa(p);
}

export function startLugaresPoder() {
  world.afterEvents.entityDie.subscribe((ev) => {
    const e = ev.deadEntity;
    const chave = dono(e);
    if (!chave || estadoDoLugar(chave).guarda !== e.id) return;
    const s = sitios().find((x) => x.chave === chave);
    if (!s) return;
    // morto sem ninguém por perto (queda, /kill) não é vitória: volta pela regra de sempre
    if (jogadores().some((p) => distXZ(p.location, s.centro) <= LUGAR.chega)) venceu(s);
    else grava(chave, { visto: true });
  });
  system.runInterval(() => void (lugaresTeste.parado || passoDosLugares()), 20);
}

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
  grava(s.chave, { visto: true });
  tiraGuarda(s);
  venceu(s);
  return `§aGuardião de ${s.chave} vencido: livre por dois dias do jogo.`;
}
export function devolveGuardiao(p: Player): string {
  const s = maisPerto(p);
  if (!s) return "§7Nenhum lugar de poder construído.";
  tiraGuarda(s);
  grava(s.chave, {});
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
    onde.clear();
  },
  esquece: (chave: string) => {
    delete todos()[chave];
    worldSet("lugares_poder", todos());
  },
};
