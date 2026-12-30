// ======================= REAÇÕES DOS INIMIGOS (v0.6) =======================
// Todo golpe do jogador faz o alvo recuar (flinch), golpes fortes o jogam para trás, e quebrar a
// postura o deixa cambaleando. Mais um impacto visual no ponto do golpe (clarão + faíscas na cor da arma).
import { Entity, EntityDamageCause, EquipmentSlot, Player, system, world } from "@minecraft/server";
import { COL, RGBA, fx, now } from "../core/util";
import { getRT } from "./state";
import { hitFeel } from "./feel";
import { TIPOS, mao } from "./golpes";
import { weaponKind } from "../build/scaling";
import { weaponStyle } from "./weaponfx";
import { flash } from "../core/light";
import { cede, golpeForte, startCede } from "./cede";

/** dano a partir do qual uma magia joga o alvo para trás; o tiro de artefato fica abaixo */
export const MAGIA_FORTE = 12;
const stagUntil = new Map<string, number>();
/** para o teste: os últimos recuos antigos (react) tocados */
export const reactTeste = { tocadas: [] as { alvo: string; kind: string }[] };
export function react(e: Entity, kind: "flinch" | "heavy" | "stagger") {
  try {
    if (!e.isValid || e.typeId === "minecraft:player") return;
    const t = now();
    if (kind !== "stagger" && (stagUntil.get(e.id) ?? 0) > t) return; // não corta o cambaleio
    if (kind === "stagger") stagUntil.set(e.id, t + 28);
    e.playAnimation(`animation.fendas.react_${kind}`, { controller: "fendas_react", blendOutTime: 0.12, stopExpression: "query.any_animation_finished" });
    reactTeste.tocadas.push({ alvo: e.id, kind });
    if (reactTeste.tocadas.length > 40) reactTeste.tocadas.shift();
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
    // v0.13.11: um clarão curto e poucas faíscas; o peso vem da parada, não do brilho
    fx(dim, "fendas:glow", at, { color: [1, 1, 1, 0.85], size: big ? 1.1 : 0.6, life: 0.07 });
    fx(dim, "fendas:burst", at, { color, count: big ? 11 : 5, speed: big ? 5.5 : 4, size: big ? 0.09 : 0.07 });
    flash(dim, at, big ? 13 : 9, big ? 4 : 2);
  } catch {}
}

export function startReactions() {
  startCede();
  world.afterEvents.entityHurt.subscribe((ev) => {
    const src = ev.damageSource.damagingEntity;
    const tgt = ev.hurtEntity;
    if (!(src instanceof Player) || tgt.typeId === "minecraft:player") return;
    const melee = ev.damageSource.cause === EntityDamageCause.entityAttack;
    const r = getRT(src);
    // o que joga o corpo para trás: golpe pesado ou magia forte. Só o dano alto fazia golpe comum parecer quebra (0.16.7)
    const big = (melee && now() < r.heavyUntil) || (ev.damageSource.cause === EntityDamageCause.magic && ev.damage >= MAGIA_FORTE);
    // o corpo cede pelo lado do golpe (cede.ts); cambaleando, ou sem clipe próprio, fica o recuo de sempre
    if ((stagUntil.get(tgt.id) ?? 0) > now() || !cede(src, tgt, ev.damageSource.cause, big)) react(tgt, golpeForte(src, ev.damageSource.cause, big) || now() <= (r.finalAte ?? 0) ? "heavy" : "flinch");
    if (!melee) return;
    // lança, tridente e punhos ainda acertam no clique: sem parada, mas com o som e o tremor do acerto
    if (!r.doMod && !TIPOS[weaponKind(mao(src))]) hitFeel(src, big ? "heavy" : "light");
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
