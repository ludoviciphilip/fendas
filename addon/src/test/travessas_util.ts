/** Apoio comum de simlivro, simsementes e simsombra: registro de golpes, lançamento pelo caminho de verdade e limpeza. */
import { CAJADO } from "../magia/varinhas_dados";
import { Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getRT, maxMp, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { now } from "../core/util";
import { noRitmo, cancela, conjuracaoDe } from "../magia/conjuracao";
import { limpaEstados } from "../magia/estados";
import { paraEfeitos } from "../magia/formas";
import { palco, wait } from "./sim_poderes_shadar";

export type Palco = Parameters<Parameters<typeof palco>[3]>[0];
export interface Golpe {
  t: number;
  dano: number;
  de?: string;
}

export function bancada(T: Palco, id: string, encerra: (dono: string) => void, existe: () => unknown) {
  const { p, C } = T;
  const eq = p.getComponent("minecraft:equippable")!;
  const golpes = new Map<string, Golpe[]>();
  const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
    const L = golpes.get(ev.hurtEntity.id) ?? [];
    L.push({ t: system.currentTick, dano: ev.damage, de: ev.damageSource.damagingEntity?.id });
    golpes.set(ev.hurtEntity.id, L);
  });
  const de = (e: Entity) => golpes.get(e.id) ?? [];
  const soma = (e: Entity) => de(e).reduce((s, g) => s + g.dano, 0);
  const ate = async (f: () => boolean, max: number) => {
    for (let i = 0; i < max; i += 2) {
      if (f()) return true;
      await wait(2);
    }
    return f();
  };
  const limpa = async () => {
    cancela(p, "esquiva");
    encerra(p.id);
    paraEfeitos();
    if (lockTarget(p)) toggleLock(p);
    limpaEstados(p.id);
    T.limpa();
    await T.poe(T.eu, 0, 0);
    await T.poe(T.amigo, -14, -14);
    await T.olha({ x: C.x, y: C.y + 1.2, z: C.z + 12 });
    await wait(10);
    golpes.clear();
  };
  const prepara = () => {
    const d = getData(p),
      r = getRT(p);
    const selo = SKILLS[id].school === "milagre";
    eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(selo ? "fendas:selo_sagrado" : "fendas:cajado_erudito", 1));
    d.learned = [...new Set([...(d.learned ?? []), id])];
    d.equip = [id];
    d.abilSel = { ...(d.abilSel ?? {}), [selo ? "selo" : "cajado"]: id };
    Object.assign(r, { mp: maxMp(d), st: maxSt(d), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0 });
    return r;
  };
  /** lança pelo caminho de verdade; `pronto` diz quando a magia saiu */
  const lanca = async (pronto: () => boolean = () => !!existe()) => {
    const r = prepara();
    r.cd.delete(id);
    const antes = r.mp;
    castSelected(p);
    await ate(pronto, noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + 16);
    await wait(2);
    return { mana: antes - r.mp, cd: (r.cd.get(id) ?? 0) - now(), t: now() };
  };
  return { golpes, de, soma, ate, limpa, lanca, prepara, fecha: () => world.afterEvents.entityHurt.unsubscribe(ouve) };
}
