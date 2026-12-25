/**
 * O parry do mago: barreira erguida no último instante reflete.
 * Tiro inimigo volta para quem lançou; golpe de perto não fere e quebra a postura do atacante. Devolve parte da mana.
 * ⚖ JANELA, MANA_VOLTA e danoReflexo são as contas a equilibrar.
 */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { addPostureExt, hurtHooks } from "../combat/combat";
import { launch, rebate } from "../combat/projectiles";
import { getRT, maxMp, total } from "../combat/state";
import { getData } from "../core/data";
import { flash } from "../core/light";
import { RGBA, add, alive, dealDamage, fx, isEnemy, living, log, mul, norm, now, sound, sub, up } from "../core/util";
import { ajusteDe, aoSoltar } from "./ajustes";
import { absorveu } from "./barreiras";
import { solto } from "./efeitos";
import { forte } from "./estados";

export const JANELA = 8;
export const MANA_VOLTA = 15;
const REFLETEM = new Set(["barreira_arcana", "juramento_luz", "bolha", "escudo_fe"]);
const PRATA: RGBA = [0.8, 0.92, 1, 1];
const abertas = new Map<string, { p: Player; id: string; ate: number; pago: boolean }>();

export const danoReflexo = (p: Player, id: string) => {
  const d = getData(p);
  return (12 + 0.5 * Math.max(total(d, "int"), total(d, "fe"))) * ajusteDe(p, id).poder;
};

function premia(j: { p: Player; pago: boolean }, onde: Vector3) {
  const { p } = j;
  if (!p.isValid) return;
  solto(p.dimension, "mg_vidro", p.location, 1.2);
  fx(p.dimension, "fendas:ring", onde, { color: PRATA, radius: 1.3, count: 26 });
  flash(p.dimension, onde, 15, 5);
  sound(p.dimension, "block.bell.hit", p.location, 1, 1.9);
  sound(p.dimension, "random.anvil_land", p.location, 0.4, 1.9);
  if (j.pago) return;
  j.pago = true;
  const r = getRT(p);
  r.mp = Math.min(maxMp(getData(p)), r.mp + MANA_VOLTA);
  p.onScreenDisplay.setActionBar("§b§lRefletido!");
}

function devolve(p: Player, id: string, pos: Vector3, dono?: Entity) {
  const dano = danoReflexo(p, id);
  const alvo = dono && alive(dono) ? up(dono.location, 1) : add(pos, mul(p.getViewDirection(), 8));
  launch({
    dim: p.dimension,
    pos,
    vel: mul(norm(sub(alvo, pos)), 1.3),
    owner: p,
    ttl: 40,
    radius: 0.7,
    particle: "",
    trail: (q) => fx(p.dimension, "fendas:mote", q, { color: PRATA, count: 3, speed: 0.3, size: 0.12 }),
    hits: "inimigos",
    onHit: (q, e) => {
      fx(p.dimension, "fendas:burst", q, { color: PRATA, count: 18, speed: 4, size: 0.1 });
      if (e && dealDamage(e, dano, p, "magic", "arcano") && living(e)) addPostureExt(e, forte(e) ? 20 : 45);
    },
  });
}

aoSoltar.push((p, id) => {
  if (REFLETEM.has(id)) abertas.set(p.id, { p, id, ate: now() + JANELA, pago: false });
});

function passo() {
  for (const [k, j] of abertas) {
    if (now() > j.ate || !j.p.isValid || !living(j.p)) {
      abertas.delete(k);
      continue;
    }
    try {
      if (rebate(j.p, 1.4, (pos, dono) => devolve(j.p, j.id, pos, dono))) premia(j, up(j.p.location, 1));
    } catch (e) {
      log("reflexo falhou", String(e));
      abertas.delete(k);
    }
  }
}

world.afterEvents.worldLoad.subscribe(() =>
  system.run(() => {
    system.runInterval(passo, 1);
    // o primeiro da fila: o golpe refletido não gasta a barreira, nem bênção, nem armadura
    hurtHooks.unshift((ev) => {
      const j = abertas.get(ev.hurtEntity.id);
      const e = ev.damageSource.damagingEntity;
      if (!j || now() > j.ate || !e || ev.damage <= 0 || !(isEnemy(e) || (e.typeId === "minecraft:player" && e.id !== ev.hurtEntity.id))) return;
      ev.cancel = true;
      absorveu(j.p);
      system.run(() => {
        premia(j, up(j.p.location, 1));
        if (alive(e) && living(e)) addPostureExt(e, forte(e) ? 20 : 45);
      });
    });
  })
);
export const reflexoTeste = { abertas };
