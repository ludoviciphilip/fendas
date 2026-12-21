// ======================= REAÇÕES DOS INIMIGOS (v0.6) =======================
// Todo golpe do jogador faz o alvo recuar (flinch), golpes fortes o jogam para trás, e quebrar a
// postura o deixa cambaleando. Mais um impacto visual no ponto do golpe (clarão + faíscas na cor da arma).
import { Entity, EntityDamageCause, EquipmentSlot, Player, system, world } from "@minecraft/server";
import { COL, RGBA, fx, now } from "../core/util";
import { getRT } from "./state";
import { weaponStyle } from "./weaponfx";
import { flash } from "../core/light";

const stagUntil = new Map<string, number>();
export function react(e: Entity, kind: "flinch" | "heavy" | "stagger") {
  try {
    if (!e.isValid || e.typeId === "minecraft:player") return;
    const t = now();
    if (kind !== "stagger" && (stagUntil.get(e.id) ?? 0) > t) return; // não corta o cambaleio
    if (kind === "stagger") stagUntil.set(e.id, t + 28);
    e.playAnimation(`animation.fendas.react_${kind}`, { controller: "fendas_react", blendOutTime: 0.12, stopExpression: "query.any_animation_finished" });
  } catch {}
}

export function impactFx(attacker: Player, target: Entity, color: RGBA, big: boolean) {
  try {
    const eye = attacker.getHeadLocation();
    const c = { x: target.location.x, y: target.location.y + 1.1, z: target.location.z };
    // um pouco para o lado do atacante: o clarão fica na superfície do alvo
    const dx = eye.x - c.x;
    const dz = eye.z - c.z;
    const l = Math.hypot(dx, dz) || 1;
    const at = { x: c.x + (dx / l) * 0.45, y: c.y, z: c.z + (dz / l) * 0.45 };
    const dim = target.dimension;
    fx(dim, "fendas:glow", at, { color: [1, 1, 1, 0.9], size: big ? 1.3 : 0.8, life: 0.08 });
    fx(dim, "fendas:glow", at, { color: [color[0], color[1], color[2], 0.6], size: big ? 2 : 1.3, life: 0.14 });
    fx(dim, "fendas:burst", at, { color, count: big ? 22 : 10, speed: big ? 6 : 4.5, size: big ? 0.11 : 0.08 });
    flash(dim, at, big ? 13 : 9, big ? 4 : 2);
    if (big) fx(dim, "fendas:ring", { ...target.location, y: target.location.y + 0.15 }, { color, radius: 1.6, count: 24 });
  } catch {}
}

export function startReactions() {
  world.afterEvents.entityHurt.subscribe((ev) => {
    const src = ev.damageSource.damagingEntity;
    const tgt = ev.hurtEntity;
    if (!(src instanceof Player) || tgt.typeId === "minecraft:player") return;
    const melee = ev.damageSource.cause === EntityDamageCause.entityAttack;
    const r = getRT(src);
    const big = (melee && now() < r.heavyUntil) || ev.damage >= 9;
    react(tgt, big ? "heavy" : "flinch");
    if (!melee) return;
    let col: RGBA = COL.branco;
    try {
      const { st } = weaponStyle(src.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand));
      if (st) col = st.color;
    } catch {}
    impactFx(src, tgt, col, big);
  });
  world.afterEvents.entityDie.subscribe((ev) => stagUntil.delete(ev.deadEntity.id));
  void system;
}
