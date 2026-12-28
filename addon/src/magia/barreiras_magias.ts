/** Barreiras: seguram o dano para a magia longa sair. Saem quase na hora e não se acumulam: a nova toma o lugar. */
import { Player, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, Ability, afterSpell, overchargeMult, potencia } from "../classes/abilities";
import { flash } from "../core/light";
import { vfx, type Vfx } from "../core/vfx";
import { COL, RGBA, fx, living, log, msg, now, playersNear, sound, up, naMira } from "../core/util";
import { aoTrocarBarreira, quebrou, registraBarreira, trocaBarreira } from "./barreiras";
import { defineConjuracao } from "./conjuracao";
import { BARREIRA_ARCANA, BARREIRA_JURA, barreira } from "../core/camadas";
import { registraSinal } from "./sinais";
import { dura } from "./favores";

const def = (a: Ability) => ABILITIES.set(a.id, a);

export type TipoBarreira = "barreira_arcana" | "juramento_luz";
export const BARREIRA_DURA: Record<TipoBarreira, number> = { barreira_arcana: 240, juramento_luz: 320 };
export const JURAMENTO_ALCANCE = 8;
const ARTE: Record<TipoBarreira, { base: number; golpe: Vfx; fim: Vfx; cor: RGBA; nome: string }> = {
  barreira_arcana: { base: BARREIRA_ARCANA, golpe: "mg_barr_golpe", fim: "mg_barr_estoura", cor: COL.arcanoClaro, nome: "Barreira Arcana" },
  juramento_luz: { base: BARREIRA_JURA, golpe: "mg_jura_golpe", fim: "mg_jura_estoura", cor: COL.sagrado, nome: "Juramento da Luz" },
};

interface Escudo {
  p: Player;
  tipo: TipoBarreira;
  max: number;
  resto: number;
  golpes: number;
  ate: number;
  fase: number;
}
const escudos = new Map<string, Escudo>();
export const escudoDe = (p: Player) => escudos.get(p.id);

/** camada no próprio protegido: anda junto com o corpo */
const desenha = (s: Escudo) => barreira(s.p, "placas", ARTE[s.tipo].base + s.fase);

/** tira o escudo; `estoura` = partiu-se, senão só se apaga */
export function desfazBarreira(id: string, estoura = false) {
  const s = escudos.get(id);
  if (!s) return;
  escudos.delete(id);
  try {
    if (!s.p.isValid) return;
    barreira(s.p, "placas", 0);
    const a = ARTE[s.tipo];
    const dim = s.p.dimension;
    if (estoura) {
      vfx(dim, a.fim, s.p.location, { x: 0, y: 0, z: 1 });
      sound(dim, "random.glass", s.p.location, 0.9, 0.8);
      sound(dim, "block.amethyst_block.break", s.p.location, 1, 0.6);
      flash(dim, up(s.p.location, 1), 13, 4);
      msg(s.p, `§7A ${a.nome} se partiu.`);
    } else sound(dim, "beacon.deactivate", s.p.location, 0.3, 1.8);
  } catch (e) {
    log("fim de barreira falhou", String(e));
  }
}

export function ergue(p: Player, tipo: TipoBarreira, forca: number) {
  desfazBarreira(p.id);
  trocaBarreira(p, "placas");
  const s: Escudo = { p, tipo, max: forca, resto: forca, golpes: 0, fase: 0, ate: now() + dura(p, tipo, BARREIRA_DURA[tipo]) };
  escudos.set(p.id, s);
  desenha(s);
}

function rachou(s: Escudo) {
  if (!s.p.isValid) return;
  const a = ARTE[s.tipo];
  const dim = s.p.dimension;
  vfx(dim, a.golpe, s.p.location, s.p.getViewDirection());
  fx(dim, "fendas:burst", up(s.p.location, 0.9), { color: a.cor, count: 6, speed: 2.5, size: 0.07 });
  sound(dim, "block.amethyst_block.hit", s.p.location, 1, 0.7 + s.fase * 0.25);
  // cada golpe racha um pouco mais; o quanto já cedeu pode adiantar a rachadura
  const fase = Math.min(2, Math.max(s.golpes, Math.floor((1 - s.resto / s.max) * 3)));
  if (fase === s.fase || escudos.get(s.p.id) !== s) return;
  s.fase = fase;
  desenha(s);
}

for (const tipo of Object.keys(ARTE) as TipoBarreira[])
  registraBarreira(tipo, (p, dano) => {
    const s = escudos.get(p.id);
    if (!s || s.tipo !== tipo || now() >= s.ate || dano <= 0) return dano;
    const pego = Math.min(s.resto, dano);
    s.resto -= pego;
    s.golpes++;
    system.run(() => {
      if (s.resto > 0) rachou(s);
      else if (escudos.get(p.id) === s) {
        desfazBarreira(p.id, true);
        quebrou(p);
      }
    });
    return dano - pego;
  });

aoTrocarBarreira("placas", (p) => desfazBarreira(p.id));

const forca = (p: Player, id: string) => SKILLS[id].base * potencia() * overchargeMult(p).mult;

defineConjuracao("barreira_arcana", { tempo: 5, gesto: "cast_raise", cor: COL.arcanoClaro, som: "block.amethyst_block.chime", tom: 1.4 });
registraSinal("barreira_arcana", "realidade");
def({
  id: "barreira_arcana",
  name: "Barreira Arcana",
  desc: "Placas de luz giram à sua volta por 12 segundos e seguram os golpes. Racham a cada pancada até estourar. O que elas seguram não desfaz a magia que você estiver conjurando.",
  mp: 20,
  cd: 300,
  cast: (p) => {
    ergue(p, "barreira_arcana", forca(p, "barreira_arcana"));
    sound(p.dimension, "block.amethyst_block.chime", p.location, 1, 0.8);
    flash(p.dimension, up(p.location, 1), 12, 4);
    afterSpell(p);
    return true;
  },
});

/** o amigo na mira, senão o mais próximo */
function companheiro(p: Player): Player | undefined {
  for (const h of naMira(p, JURAMENTO_ALCANCE))
    if (h.entity.typeId === "minecraft:player" && living(h.entity)) return h.entity as Player;
  const d = (q: Player) => Math.hypot(q.location.x - p.location.x, q.location.y - p.location.y, q.location.z - p.location.z);
  return playersNear(p.dimension, p.location, JURAMENTO_ALCANCE)
    .filter((q) => q.id !== p.id && living(q))
    .sort((a, b) => d(a) - d(b))[0];
}

defineConjuracao("juramento_luz", { tempo: 5, gesto: "cast_raise", cor: COL.sagrado, som: "block.bell.hit", tom: 1.2 });
registraSinal("juramento_luz", "bencao");
def({
  id: "juramento_luz",
  name: "Juramento da Luz",
  desc: "Arcos de luz se fecham à sua volta e à volta de um amigo próximo, por 16 segundos. Aguentam muito mais que uma barreira comum antes de ceder.",
  mp: 40,
  cd: 500,
  cast: (p) => {
    const f = forca(p, "juramento_luz");
    const amigo = companheiro(p);
    for (const q of amigo ? [p, amigo] : [p]) {
      ergue(q, "juramento_luz", f);
      flash(q.dimension, up(q.location, 1), 14, 5);
    }
    if (amigo) msg(amigo, `§6${p.name} jurou guardar você.`);
    sound(p.dimension, "block.bell.hit", p.location, 1, 0.7);
    sound(p.dimension, "beacon.activate", p.location, 0.5, 1.6);
    afterSpell(p);
    return true;
  },
});

world.afterEvents.worldLoad.subscribe(() =>
  system.run(() => {
    system.runInterval(() => {
      for (const [id, s] of escudos)
        if (!s.p.isValid || !living(s.p) || now() >= s.ate) desfazBarreira(id);
    }, 5);
    world.afterEvents.entityDie.subscribe((ev) => {
      const e = ev.deadEntity;
      if (e.typeId !== "minecraft:player") return;
      desfazBarreira(e.id);
    });
    world.afterEvents.playerLeave.subscribe((ev) => void escudos.delete(ev.playerId));
    // como o Véu e a Bolha: a troca de dimensão encerra a barreira
    world.afterEvents.playerDimensionChange.subscribe((ev) => desfazBarreira(ev.player.id));
  })
);

export const barreiraTeste = { escudos, limpa: () => [...escudos.keys()].forEach((id) => desfazBarreira(id)) };
