/** 0.15.55: os 18 frascos em 3D. Dá os dezoito, usa cada um segurando de verdade e confere efeito, consumo e o frasco no ar.
 * scriptevent fendas:simfrascos (SÓ no mundo de teste; uns 2 minutos). O desenho na mão e os gestos só o cliente mostra. */
import { EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { migrate, semRequisito } from "../build/memory";
import { getRT, maxMp, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { POCOES, pocoesTeste } from "../magia/pocoes";
import { PREPAROS } from "../magia/preparos_dados";
import { estadoDe, oleoDe, preparosTeste, voando, zonas } from "../magia/preparos_efeitos";
import { palco, wait } from "./sim_poderes_shadar";

const TODOS = [...Object.keys(POCOES), ...PREPAROS.map((q) => q.id)];
/** ticks de uso de cada tipo (os mesmos do item); frasco é instantâneo */
const DURA: Record<string, number> = { pocao: 24, elixir: 24, oleo: 32, bruxa: 32, borra: 32 };

async function run() {
  await palco("frascos", "herdeiro", 10100, async (T) => {
    const { check, p, s, dim, C } = T;
    const hora = world.getTimeOfDay();
    const cont = (j: Player) => j.getComponent("minecraft:inventory")!.container;
    const corpo = s as unknown as { useItemInSlot(n: number): boolean; stopUsingItem?: () => void };
    const tipo = (id: string) => (POCOES[id] ? "pocao" : PREPAROS.find((q) => q.id === id)!.tipo);
    const quantos = () => {
      const it = cont(p).getItem(0);
      return it ? it.amount : 0;
    };
    const poe = async (id: string, n = 1) => {
      cont(p).setItem(0, new ItemStack(id, n));
      p.selectedSlotIndex = 0;
      await wait(4);
    };
    /** segura até o fim, como o jogador faz */
    const usaDeVerdade = async (id: string) => {
      corpo.useItemInSlot(0);
      await wait((DURA[tipo(id)] ?? 2) + 8);
      corpo.stopUsingItem?.();
      await wait(3);
    };
    const pronto = async () => {
      preparosTeste.zera(p);
      pocoesTeste.zera(p);
      p.removeEffect("slowness");
      p.removeEffect("jump_boost");
      p.removeEffect("levitation");
      p.removeEffect("nausea");
      health(p)!.resetToMaxValue();
      await T.poe(T.eu, 0, 0);
      await T.olha({ x: C.x, y: C.y + 1.6, z: C.z + 12 });
      await wait(6);
    };

    try {
      semRequisito.add(p.id);
      migrate(p);
      world.setTimeOfDay(15000); // a Lágrima da Lua só responde de noite

      // ---- os dezoito ----
      cont(p).clearAll();
      const faltam: string[] = [];
      for (const id of TODOS) {
        try {
          cont(p).addItem(new ItemStack(id, 1));
        } catch {
          faltam.push(id);
        }
      }
      check("itens: os dezoito existem e cabem na mochila", TODOS.length === 18 && !faltam.length, `${TODOS.length} ${faltam.join(" ")}`);

      // ---- poções ----
      for (const id of Object.keys(POCOES)) {
        cont(p).clearAll();
        await pronto();
        const d = getData(p), r = getRT(p), q = POCOES[id];
        await poe(id, 2);
        if (q.tipo === "cura") health(p)!.setCurrentValue(2);
        if (q.tipo === "mana") r.mp = 0;
        if (q.tipo === "folego") r.st = 0;
        const antes = q.tipo === "cura" ? health(p)!.currentValue : q.tipo === "mana" ? r.mp : r.st;
        const teto = q.tipo === "cura" ? health(p)!.effectiveMax : q.tipo === "mana" ? maxMp(d) : maxSt(d);
        await usaDeVerdade(id);
        const depois = q.tipo === "cura" ? health(p)!.currentValue : q.tipo === "mana" ? r.mp : r.st;
        check(`${id}: beber gasta um`, quantos() === 1, `${quantos()}`);
        check(`${id}: o efeito continua`, depois - antes >= teto * q.parte * 0.8 - 1, `${antes.toFixed(1)} -> ${depois.toFixed(1)} de ${teto.toFixed(0)}`);
      }

      // ---- elixires, bruxaria e borra ----
      for (const q of PREPAROS.filter((x) => x.tipo === "elixir" || x.tipo === "bruxa" || x.tipo === "borra")) {
        cont(p).clearAll();
        await pronto();
        await poe(q.id);
        await usaDeVerdade(q.id);
        check(`${q.id}: beber gasta o frasco`, quantos() === 0, `${quantos()}`);
        if (q.tipo === "elixir") check(`${q.id}: o efeito continua`, estadoDe(p).elixir?.id === q.id, `${estadoDe(p).elixir?.id}`);
        if (q.tipo === "bruxa") check(`${q.id}: o efeito continua`, estadoDe(p).bruxa?.id === q.id, `${estadoDe(p).bruxa?.id}`);
      }

      // ---- óleos ----
      for (const q of PREPAROS.filter((x) => x.tipo === "oleo")) {
        cont(p).clearAll();
        await pronto();
        cont(p).setItem(1, new ItemStack("minecraft:iron_sword", 1));
        await poe(q.id);
        await usaDeVerdade(q.id);
        const el = oleoDe(cont(p).getItem(1))?.el;
        check(`${q.id}: passa na arma e gasta`, quantos() === 0 && el === q.id.replace("fendas:oleo_", ""), `${quantos()} ${el}`);
      }

      // ---- frascos de arremesso ----
      for (const q of PREPAROS.filter((x) => x.tipo === "frasco")) {
        cont(p).clearAll();
        await pronto();
        await wait(35); // a espera entre dois arremessos
        await poe(q.id);
        const nome = q.id.replace("fendas:frasco_", "");
        corpo.useItemInSlot(0);
        await wait(3);
        corpo.stopUsingItem?.();
        const v = voando[0], e = v?.e;
        check(`${q.id}: sai da mão e nasce o frasco 3D`, quantos() === 0 && !!e?.isValid && e.typeId === `fendas:vfx_pr_voa_${nome}`, `${quantos()} ${e?.typeId}`);
        const inclina = e?.isValid ? (e.getProperty("fendas:inclina") as number) : NaN;
        check(`${q.id}: o desenho acompanha o arco`, Number.isFinite(inclina), `${inclina}`);
        for (let i = 0; i < 80 && voando.length; i++) await wait(1);
        await wait(3);
        check(`${q.id}: quebra, o frasco some e a área abre`, !voando.length && !e?.isValid && zonas.some((z) => z.qual === nome), `${voando.length} ${e?.isValid} ${zonas.map((z) => z.qual).join(",")}`);
      }
    } finally {
      world.setTimeOfDay(hora);
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, undefined);
      preparosTeste.zera(p);
      semRequisito.delete(p.id);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simfrascos") run().catch((e) => log("ERRO [simfrascos]", String(e)));
}, { namespaces: ["fendas"] });
