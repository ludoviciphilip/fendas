/**
 * Segunda etapa das elementais fortes: o fogo deixa brasa, o raio marca. Cada golpe extra espera mais
 * de meio segundo, ou o jogo o descarta.
 */
import { Entity, Player, system } from "@minecraft/server";
import { forcaDeEfeito } from "../combat/pressagio";
import { flash } from "../core/light";
import { alive, dealDamage, living, sound, up } from "../core/util";
import { liga, segue, solto } from "./efeitos";

const vale = (p: Player, e: Entity) => p.isValid && alive(e) && living(e);
const emCurso = new Set<string>();
/** uma etapa de cada tipo por alvo de cada vez: golpes seguidos não empilham */
function reserva(chave: string, ticks: number): boolean {
  if (emCurso.has(chave)) return false;
  emCurso.add(chave);
  system.runTimeout(() => emCurso.delete(chave), ticks);
  return true;
}

/** brasa presa no alvo: `vezes` queimaduras de `dano` */
export function queima(p: Player, e: Entity, dano: number, vezes = 3) {
  if (!vale(p, e) || !reserva(`${p.id}|${e.id}|brasa`, vezes * 15)) return;
  dano *= forcaDeEfeito(p);
  segue(solto(e.dimension, "mg_brasa", e.location, 0.8), () => (alive(e) ? e.location : undefined), vezes * 15);
  for (let k = 1; k <= vezes; k++)
    system.runTimeout(() => {
      if (vale(p, e)) dealDamage(e, dano, p, "magic", "fogo");
    }, k * 15);
}

/** a marca do raio: um instante depois, um segundo choque desce nela */
export function marcaRaio(p: Player, e: Entity, dano: number) {
  if (!vale(p, e) || !reserva(`${p.id}|${e.id}|marca`, 22)) return;
  segue(solto(e.dimension, "mg_choque", e.location), () => (alive(e) ? e.location : undefined), 18);
  system.runTimeout(() => {
    if (!vale(p, e)) return;
    const dim = e.dimension;
    liga(dim, "mg_raio_liga", up(e.location, 6), up(e.location, 0.8));
    solto(dim, "mg_choque", e.location, 1.6);
    flash(dim, up(e.location, 1), 15, 4);
    sound(dim, "ambient.weather.lightning.impact", e.location, 0.5, 1.4);
    dealDamage(e, dano, p, "magic", "tempestade");
  }, 20);
}
