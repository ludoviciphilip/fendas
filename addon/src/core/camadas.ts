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
/** magia contínua presa ao corpo: 0 = nada, 1 a 4 = tipo seguindo o olhar, 5 a 8 = o mesmo tipo na direção de `jorro_x/y` */
export const JORRO = "fendas:jorro";

/** barreira desenhada no corpo (véu ou bolha, que não se somam): 0 = nada, 1 a 3 = fitas do Véu, 4 = bolha */
export const BARREIRA = "fendas:barreira";
export const BARREIRA_BOLHA = 4;

/** quem acendeu: a saída de uma barreira não apaga o desenho da que tomou o lugar dela */
const donos = new Map<string, "veu" | "bolha">();
export function barreira(p: Player, dono: "veu" | "bolha", v: number) {
  if (v > 0) donos.set(p.id, dono);
  else if (donos.has(p.id) && donos.get(p.id) !== dono) return;
  else donos.delete(p.id);
  // sem comparar antes: getProperty só muda no tick seguinte, e apagar e acender no mesmo tick perderia o segundo
  try {
    if (p.isValid) p.setProperty(BARREIRA, v);
  } catch {}
}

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
  if (!ev.initialSpawn) return;
  for (const q of [AURA, BENCAO, LAMPEJO, VOO, CONJ, CONJ_T, JORRO]) camada(ev.player, q, 0);
  barreira(ev.player, donos.get(ev.player.id) ?? "veu", 0);
});
