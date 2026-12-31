/** Consertos da revisão (0.16.15): preço do Bruxo, varredura do golpe final, conta de grupo; mede armas rápidas. scriptevent fendas:simconsertos */
import { Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { vidaPara as vidaExperimento } from "../boss/experimento";
import { vidaPara as vidaIrmas } from "../boss/irmas";
import { vidaPara as vidaReitor } from "../boss/reitor";
import { vidaDoGrupo } from "../boss/coop";
import { ABILITIES, castSelected, custoMana } from "../classes/abilities";
import { VARREDURA } from "../combat/combat";
import { getRT, maxMp, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, health, log, now } from "../core/util";
import { cancela, estaConjurando } from "../magia/conjuracao";
import { spawnMob } from "../realm/mobs";
import { MAGOS, TAG_NATURAL, magosTeste, varreMagos } from "../world/magos";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("consertos", "", 17900, async (T) => {
    const { check, p, s, C } = T;
    const d = () => getData(p), r = () => getRT(p);
    const eq = () => p.getComponent("minecraft:equippable")!;
    const na = (id?: string) => eq().setEquipment(EquipmentSlot.Mainhand, id ? new ItemStack(id, 1) : undefined);
    const classe = (cls: string) => {
      setClass(p, cls);
      d().race = "";
      for (const k of Object.keys(d().attr)) (d().attr as Record<string, number>)[k] = 20;
    };

    // ---- o preço do Bruxo ----
    const ID = "maldicao";
    const tenta = async (cls: string, mp: number, vida: number, antes?: () => void) => {
      cancela(p, "item");
      T.limpa();
      await T.poe(T.eu, 0, 0);
      classe(cls);
      const alvo = await T.alvo(0, 6);
      await T.olha(alvo);
      d().learned = [...new Set([...(d().learned ?? []), ID])];
      d().equip = [ID];
      d().abilSel = { cajado: ID, selo: ID, instrumento: ID };
      na("fendas:cajado_aprendiz");
      await wait(12);
      r().cd.delete(ID);
      Object.assign(r(), { mp, st: maxSt(d()), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0 });
      health(p)!.setCurrentValue(vida);
      const custo = custoMana(p, ABILITIES.get(ID)!);
      const t0 = now();
      castSelected(p);
      while (estaConjurando(p) && now() - t0 < 120) {
        await wait(1);
        if (mp === 0) r().mp = 0; // a mana que volta sozinha durante o ritual mudaria a conta
        if (antes && now() - t0 === 4) antes();
      }
      await wait(1);
      const saiu = (r().cd.get(ID) ?? 0) - now() > 25;
      return { saiu, vida: health(p)!.currentValue, custo, preco: Math.ceil((custo / 10) * 2) };
    };
    const cheio = await tenta("bruxo", maxMp(d()), 14);
    check("bruxo com mana: sai e não custa vida", cheio.saiu && cheio.vida >= 14, JSON.stringify(cheio));
    const paga = await tenta("bruxo", 0, 18);
    check("bruxo sem mana: paga com a vida", paga.saiu && Math.abs(18 - paga.vida - paga.preco) <= 1, JSON.stringify(paga));
    const seco = await tenta("bruxo", 0, 3);
    check("bruxo sem mana e sem vida: a magia não sai", !seco.saiu && seco.vida >= 3, JSON.stringify(seco));
    const mago = await tenta("mago", 0, 18);
    check("mago sem mana: não sai nem custa vida", !mago.saiu && mago.vida >= 18, JSON.stringify(mago));

    // ---- a varredura do golpe final ----
    for (const [cls, item, fam, passo] of [["guerreiro", "minecraft:iron_sword", "sword", 4], ["guerreiro", "minecraft:iron_axe", "axe", 3], ["guerreiro", "fendas:maca_ferro", "mace", 3], ["monge", undefined, "fists", 4]] as [string, string | undefined, string, number][]) {
      T.limpa();
      await T.poe(T.eu, 0, 0);
      classe(cls);
      na(item);
      const a = await T.alvo(0, 2.4), b = await T.alvo(0, 3.9);
      for (const e of [a, b]) e.setDynamicProperty("fendas:couraca", 0);
      await wait(14);
      const [a0, b0] = [T.vida(a), T.vida(b)];
      Object.assign(r(), { st: maxSt(d()), exhaustedUntil: 0, weakUntil: 0, heavyUntil: 0, especial: undefined, perfectBonusUntil: 0, pendingFamily: fam, pendingStep: passo, pendingExpiry: now() + 5, doMod: true });
      try {
        dealDamage(a, 10, p, "entityAttack");
      } finally {
        r().doMod = false;
      }
      await wait(5);
      const [da, db] = [a0 - T.vida(a), b0 - T.vida(b)];
      check(`varredura (${fam}): ${VARREDURA} do golpe final`, da > 0 && Math.abs(db / da - VARREDURA) < 0.05, `${da.toFixed(2)} e ${db.toFixed(2)} = ${(db / da).toFixed(2)}`);
    }

    // ---- grupo ----
    for (const [n, f] of [["irmãs", vidaIrmas], ["reitor", vidaReitor], ["experimento", vidaExperimento]] as [string, (n: number) => number][])
      check(`grupo: ${n} segue a regra de todos`, [1, 2, 3, 5].every((k) => Math.abs(f(k) - vidaDoGrupo(k)) < 0.001), [1, 2, 3, 5].map((k) => f(k).toFixed(2)).join(" "));
    T.limpa();
    await T.poe(T.eu, 0, 0);
    const m = spawnMob(T.dim, MAGOS[0], T.em(6, 6), { tag: TAG_NATURAL })!;
    m.addTag("fendas_teste");
    const hp = Number(m.getDynamicProperty("fendas:hpmul") ?? 1);
    varreMagos();
    const razao = Number(m.getDynamicProperty("fendas:hpmul") ?? 1) / hp;
    check("grupo: o mago da estrada cresce com dois jogadores", Math.abs(razao - vidaDoGrupo(2)) < 0.01, razao.toFixed(2));
    magosTeste.esquece(m.id);
    m.remove();

    // ---- medida: clicando sem parar, quantos golpes de fato ferem? ----
    for (const arma of ["minecraft:iron_sword", "fendas:adaga_ferro", "fendas:espada_curta_ferro", "fendas:luvas_ferro"]) {
      T.limpa();
      await T.poe(T.eu, 0, 0);
      classe("guerreiro");
      na(arma);
      const e: Entity = await T.alvo(0, 2.2);
      e.setDynamicProperty("fendas:couraca", 0);
      await T.olha(e);
      await wait(14);
      const casa = { ...e.location }, eu = { ...p.location };
      const quando: number[] = [], valor: number[] = [];
      const h = world.afterEvents.entityHurt.subscribe((ev) => {
        if (ev.hurtEntity.id !== e.id || ev.damageSource.damagingEntity?.id !== p.id) return;
        quando.push(system.currentTick);
        valor.push(ev.damage);
      });
      const n0 = r().golpe;
      for (let i = 0; i < 160; i++) {
        Object.assign(r(), { st: maxSt(d()), exhaustedUntil: 0, weakUntil: 0 });
        if (i % 2 === 0) s.attack();
        if (i % 4 === 0) {
          e.teleport(casa); // o tranco afastaria o alvo e a falta seria de alcance
          p.teleport(eu, { keepVelocity: false, rotation: p.getRotation() });
          health(e)!.resetToMaxValue();
        }
        await wait(1);
      }
      await wait(12);
      world.afterEvents.entityHurt.unsubscribe(h);
      const golpes = r().golpe - n0;
      const vaos = quando.slice(1).map((t, i) => t - quando[i]);
      log(`[simconsertos] MEDIDA ${arma}: ${golpes} golpes, ${quando.length} feriram; intervalos ${vaos.join(" ")}; dano ${valor.map((v) => v.toFixed(1)).join(" ")}`);
      // o último pode ainda estar a caminho quando a contagem acaba
      check(`clicando sem parar, todo golpe fere: ${arma}`, golpes > 5 && quando.length >= golpes - 1 && vaos.every((v) => v >= 10), `${quando.length} de ${golpes}, menor intervalo ${Math.min(...vaos)}`);
    }
    void C;
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simconsertos") void run();
});
