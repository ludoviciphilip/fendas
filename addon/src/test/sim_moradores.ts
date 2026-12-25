/** Magia em aldeões e golems, e o kit com vários domínios. scriptevent fendas:simmoradores (SÓ no mundo de teste) */
import { Entity, EquipmentSlot, ItemStack, system } from "@minecraft/server";
import { ABILITIES } from "../classes/abilities";
import { lockTarget, toggleLock, trocaPeloToque } from "../combat/lockon";
import { getRT, maxMp } from "../combat/state";
import { getData } from "../core/data";
import { enemiesNear, health, isTarget } from "../core/util";
import { podeAfetar } from "../magia/estados";
import { magiasDeTeste } from "../magia/kit_teste";
import { palco, wait } from "./sim_poderes_shadar";

export async function runSimMoradores(): Promise<void> {
  await palco("moradores", "herdeiro", 11900, async (T) => {
    const { check, p, C, dim } = T;
    const poe = async (tipo: string, z: number, nome?: string) => {
      T.limpa();
      const e = dim.spawnEntity(tipo as never, { x: C.x, y: C.y, z: C.z + z });
      e.addTag("fendas_teste");
      if (nome) e.nameTag = nome;
      e.addEffect("slowness", 2000, { amplifier: 255, showParticles: false });
      await T.poe(T.eu, 0, 0);
      await T.olha({ x: C.x, y: C.y + 1.1, z: C.z + z });
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_aprendiz", 1));
      await wait(15);
      Object.assign(getRT(p), { mp: maxMp(getData(p)), exhaustedUntil: 0, livreEm: 0 });
      return e;
    };
    const vida = (e: Entity) => (e.isValid ? health(e)?.currentValue ?? 0 : 0);
    const levou = async (id: string, e: Entity) => {
      const antes = vida(e);
      ABILITIES.get(id)!.cast(p);
      await wait(35);
      return antes - vida(e);
    };
    for (const [tipo, nome] of [["minecraft:iron_golem", "golem"], ["minecraft:villager_v2", "aldeão"]] as const) {
      let e = await poe(tipo, 5);
      let d = await levou("lanca_gelo", e);
      check(`${nome}: projétil fere`, d > 0, d.toFixed(1));
      if (e.isValid) e.remove();
      e = await poe(tipo, 3);
      d = await levou("explosao_arcana", e);
      check(`${nome}: área fere`, d > 0, d.toFixed(1));
      check(`${nome}: estado de magia pega`, !e.isValid || podeAfetar(e, p));
      check(`${nome}: nada o escolhe sem um jogador por trás`, !e.isValid || (!isTarget(e) && !enemiesNear(dim, e.location, 2).some((x) => x.id === e.id)));
      if (!e.isValid) e = await poe(tipo, 3);
      if (lockTarget(p)) toggleLock(p);
      const solta = () => void (lockTarget(p) && toggleLock(p));
      if (e.isValid) e.remove();
      e = await poe(tipo, 6);
      toggleLock(p);
      check(`${nome}: mirando nele, a trava pega`, lockTarget(p)?.id === e.id, lockTarget(p)?.typeId);
      await wait(20);
      check(`${nome}: e continua presa`, lockTarget(p)?.id === e.id);
      solta();
      // de lado, a uns 30 graus: não gruda
      await T.olha({ x: C.x + 3.5, y: C.y + 1.1, z: C.z + 6 });
      toggleLock(p);
      check(`${nome}: de lado não gruda`, !lockTarget(p), lockTarget(p)?.typeId);
      solta();
      // inimigo ao lado dele, os dois perto da mira: o inimigo ganha, e a troca não volta para o pacífico
      const z = dim.spawnEntity("minecraft:husk", { x: C.x + 1.2, y: C.y, z: C.z + 6 });
      z.addTag("fendas_teste");
      z.addEffect("slowness", 400, { amplifier: 255, showParticles: false });
      await T.olha({ x: C.x + 0.4, y: C.y + 1.1, z: C.z + 6 });
      await wait(3);
      toggleLock(p);
      check(`${nome}: com inimigo ao lado, trava no inimigo`, lockTarget(p)?.id === z.id, lockTarget(p)?.typeId);
      trocaPeloToque(p);
      check(`${nome}: trocar de alvo não cai nele`, lockTarget(p)?.id === z.id, lockTarget(p)?.typeId);
      solta();
      z.remove();
      if (e.isValid) e.remove();
    }
    const amigo = await poe("minecraft:wolf", 5, "Rex");
    check("bicho com nome segue protegido", (await levou("lanca_gelo", amigo)) === 0);
    amigo.remove();

    const equip = () => getData(p).equip ?? [];
    check("kit junta domínios", magiasDeTeste(p, "elementos luz") && ["labareda", "farol", "barreira_arcana", "juramento_luz"].every((x) => equip().includes(x)), equip().join());
    check("kit recusa nome errado sem mexer na memória", !magiasDeTeste(p, "elementos xyz") && equip().includes("farol"));
    magiasDeTeste(p, "volta");
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simmoradores") void runSimMoradores();
});
