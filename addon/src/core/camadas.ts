/**
 * O que as camadas de luz do jogador mostram (scripts/gen_aura.py as desenha no cliente, presas aos ossos).
 * Só visual, por propriedades com client_sync. Nunca chamar de dentro de um evento "before".
 */
import { Player, system, world } from "@minecraft/server";
import { AURA_CLASSES, AURA_ESTILOS, AURA_ITENS, AURA_PADRAO } from "./aura_dados";

export const AURA = "fendas:aura_arma";
export const BENCAO = "fendas:bencao";
export const LAMPEJO = "fendas:bencao_age";
export const VOO = "fendas:voo";
/** aura de conjuração: 0 = nada, 1 + domínio * 5 + força (barreira, rápida, média, forte, suprema) */
export const CONJ = "fendas:conj";
/** ticks da conjuração em curso (o cliente mede o avanço); 201 + domínio * 5 + força = acabou de soltar */
export const CONJ_T = "fendas:conj_t";
/** magia contínua presa ao corpo: 0 = nada, 1 a 4 = tipo seguindo o olhar, 5 a 8 = o mesmo tipo na direção de `jorro_x/y`;
 * 9 e 10 = o sopro da Goela (scripts/gen_goela.py), seguindo o olhar ou na direção de `jorro_y` */
export const JORRO = "fendas:jorro";

/** barreira desenhada no corpo (não se somam): 0 = nada, 1 a 3 = fitas do Véu, 4 = bolha, 5 a 7 = Barreira Arcana, 8 a 10 = Juramento */
export const BARREIRA = "fendas:barreira";
export const BARREIRA_BOLHA = 4;
export const BARREIRA_ARCANA = 5;
export const BARREIRA_JURA = 8;

/** quem acendeu: a saída de uma barreira não apaga o desenho da que tomou o lugar dela */
type Dono = "veu" | "bolha" | "placas";
const donos = new Map<string, Dono>();
export function barreira(p: Player, dono: Dono, v: number) {
  if (v > 0) donos.set(p.id, dono);
  else if (donos.has(p.id) && donos.get(p.id) !== dono) return;
  else donos.delete(p.id);
  // sem comparar antes: getProperty só muda no tick seguinte, e apagar e acender no mesmo tick perderia o segundo
  try {
    if (p.isValid) p.setProperty(BARREIRA, v);
  } catch {}
}

/**
 * Efeitos longos presos ao corpo (scripts/efeitos_camada.py): vários ao mesmo tempo numa propriedade só.
 *
 * `peso` é o lugar de cada um no número; ossos, hino e o Trinco no ombro (magia/passaro.ts) guardam uma contagem (até 7).
 */
export const EFEITOS = "fendas:efeitos";
export const EFEITOS_CORPO = { ossos: 1, hino: 8, pedrinhas: 64, forca: 128, amparo: 256, asas: 512, halo: 1024, egide: 2048, pressa: 4096, passaro: 8192 } as const;
export type EfeitoCorpo = keyof typeof EFEITOS_CORPO;

interface Aceso {
  v: number;
  ate: number;
  /** tick a partir do qual aparece: quem acende de novo apaga por um tick, para o desenho recomeçar */
  desde: number;
  enquanto?: () => boolean;
}
const noCorpo = new Map<string, { p: Player; m: Map<EfeitoCorpo, Aceso> }>();

/** o número que o jogador mostra agora */
export function valorNoCorpo(id: string): number {
  let v = 0;
  for (const [n, a] of noCorpo.get(id)?.m ?? []) if (system.currentTick >= a.desde) v += EFEITOS_CORPO[n] * a.v;
  return v;
}
function mostra(p: Player) {
  camada(p, EFEITOS, valorNoCorpo(p.id));
}
/** grava sem comparar: getProperty só muda no tick seguinte */
function grava(p: Player) {
  try {
    if (p.isValid) p.setProperty(EFEITOS, valorNoCorpo(p.id));
  } catch {}
}

export function acende(p: Player, nome: EfeitoCorpo, ticks: number, o: { valor?: number; enquanto?: () => boolean } = {}) {
  if (!p.isValid) return;
  let q = noCorpo.get(p.id);
  if (!q) noCorpo.set(p.id, (q = { p, m: new Map() }));
  const t = system.currentTick;
  q.m.set(nome, { v: Math.max(0, Math.min(7, o.valor ?? 1)), ate: t + ticks, desde: q.m.has(nome) ? t + 1 : t, enquanto: o.enquanto });
  grava(p);
}
/** muda a contagem sem recomeçar o desenho */
export function conta(p: Player, nome: "ossos" | "hino" | "passaro", valor: number) {
  const a = noCorpo.get(p.id)?.m.get(nome);
  if (!a) return;
  a.v = Math.max(0, Math.min(7, valor));
  grava(p);
}
export function apaga(p: Player, nome: EfeitoCorpo) {
  if (noCorpo.get(p.id)?.m.delete(nome)) grava(p);
}
/** morte, dimensão e volta ao mundo: o corpo fica limpo */
export function limpaCorpo(p: Player) {
  noCorpo.delete(p.id);
  grava(p);
}

system.runInterval(() => {
  for (const [id, q] of noCorpo) {
    if (!q.p.isValid) {
      noCorpo.delete(id);
      continue;
    }
    for (const [n, a] of q.m) {
      let fica = system.currentTick < a.ate;
      try {
        fica &&= a.enquanto?.() ?? true;
      } catch {
        fica = false;
      }
      if (!fica) q.m.delete(n);
    }
    mostra(q.p);
    // sai da lista no tick seguinte ao último apagar, quando a propriedade já foi gravada
    if (!q.m.size) noCorpo.delete(id);
  }
}, 1);
world.afterEvents.playerDimensionChange.subscribe((ev) => limpaCorpo(ev.player));
world.afterEvents.entityDie.subscribe((ev) => {
  if (ev.deadEntity?.typeId === "minecraft:player") system.run(() => limpaCorpo(ev.deadEntity as Player));
});
world.afterEvents.playerLeave.subscribe((ev) => noCorpo.delete(ev.playerId));
// scripts recarregados com gente dentro: ninguém mais sabe o que estava aceso
world.afterEvents.worldLoad.subscribe(() =>
  system.run(() => {
    for (const p of world.getAllPlayers()) {
      limpaCorpo(p);
      camada(p, JORRO, 0);
      barreira(p, donos.get(p.id) ?? "veu", 0);
    }
  }),
);

export function camada(p: Player, prop: string, v: number) {
  try {
    if (p.isValid && p.getProperty(prop) !== v) p.setProperty(prop, v);
  } catch {}
}

/** valor da aura da arma: estilo do encantamento + comprimento do tipo de arma na mão; 0 = nada */
export function valorDaAura(estilo: string | undefined, item: string | undefined): number {
  const e = estilo ? AURA_ESTILOS.indexOf(estilo) : -1;
  if (e < 0 || !item) return 0;
  return 1 + e * AURA_CLASSES + (AURA_ITENS[item] ?? AURA_PADRAO);
}

/** bits acesos agora, com o prazo de cada um */
const acesos = new Map<string, { p: Player; bits: Map<number, number> }>();
export function lampejo(p: Player, bit: number, ticks = 10) {
  if (!p.isValid) return;
  let a = acesos.get(p.id);
  if (!a) acesos.set(p.id, (a = { p, bits: new Map() }));
  a.bits.set(bit, system.currentTick + ticks);
  camada(p, LAMPEJO, [...a.bits.keys()].reduce((s, b) => s | b, 0));
}

system.runInterval(() => {
  const t = system.currentTick;
  for (const [id, a] of acesos) {
    let mudou = false;
    for (const [b, ate] of a.bits) if (t >= ate) mudou = a.bits.delete(b);
    if (mudou) camada(a.p, LAMPEJO, [...a.bits.keys()].reduce((s, b) => s | b, 0));
    if (!a.bits.size || !a.p.isValid) acesos.delete(id);
  }
}, 1);

// as propriedades ficam salvas no jogador: quem saiu (ou o servidor caiu) com algo aceso volta apagado
world.afterEvents.playerSpawn.subscribe((ev) => {
  limpaCorpo(ev.player); // também ao renascer: a propriedade fica salva no jogador
  if (!ev.initialSpawn) return;
  for (const q of [AURA, BENCAO, LAMPEJO, VOO, CONJ, CONJ_T, JORRO]) camada(ev.player, q, 0);
  barreira(ev.player, donos.get(ev.player.id) ?? "veu", 0);
});
