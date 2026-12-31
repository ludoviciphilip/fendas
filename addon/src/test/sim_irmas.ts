/** As Três Irmãs: começo pelo gesto, papéis, trocas, tranca, forma do brejo, volta com vida cheia, reinício, prêmio por
 *  pessoa e nada sobrando. scriptevent fendas:simirmas (SÓ no mundo de teste) */
import { GameMode, ItemStack, Player, system } from "@minecraft/server";
import { BRASA, REGRAS, desperto, desperta, irmasTeste, vidaPara } from "../boss/irmas";
import { nevoaTeste } from "../boss/nevoa";
import { CONQUISTA, porDestino } from "../build/fontes";
import { distXZ, health, living } from "../core/util";
import { temConquista } from "../quests/concede";
import { countItem } from "../ui/menu";
import { ate, cura, derruba, golpeia, irma, palco, wait } from "./irmas_util";

async function run() {
  const chave = CONQUISTA.ligada;
  await palco("irmas", 2400, async ({ dim, s, fogo, novo, check, irmas, velas }) => {
    CONQUISTA.ligada = true;
    irmasTeste.sitios.push(s);
    desperta(s, false);
    const p = await novo("Ronda", 0, -2.5);
    const q = await novo("Vigia", 1.5, -2.5);
    const gente = [p, q];
    const vivos = system.runInterval(() => {
      for (const j of gente) if (living(j)) (health(j)!.resetToMaxValue(), j.addEffect("resistance", 100, { amplifier: 4, showParticles: false }));
    }, 5);
    const agacha = (j: Player, v: boolean) => (j.isSneaking = v);
    const luta = () => irmasTeste.lutas.get(s.key);
    try {
      for (const j of gente) j.getComponent("minecraft:inventory")!.container!.clearAll();
      // ---- o gesto ----
      agacha(p, true);
      await wait(100);
      check("de dia e sem oferenda o fogo não responde", !luta() && irmas().length === 0);
      agacha(p, false);
      p.getComponent("minecraft:inventory")!.container!.setItem(0, new ItemStack("minecraft:golden_apple", 2));
      p.selectedSlotIndex = 0;
      await wait(40);
      check("com a oferenda, em pé não começa", !luta());
      agacha(p, true);
      await ate(() => !!luta(), 200);
      agacha(p, false);
      let L = luta()!;
      check("agachar junto ao fogo começa a luta", !!L);
      check("a oferenda é cobrada uma vez", countItem(p, "minecraft:golden_apple") === 1, String(countItem(p, "minecraft:golden_apple")));
      check("o coven fica acordado", desperto(s));
      const tres = irmas();
      check("três irmãs, com nome", tres.length === 3 && tres.every((e) => e.nameTag.length > 3), tres.map((e) => e.nameTag).join(", "));
      check("cada uma com a própria barra", tres.every((e) => !!e.getComponent("minecraft:health")) && new Set(tres.map((e) => e.typeId)).size === 3);
      check("uma principal, uma no apoio e uma observando", L.irmas.map((i) => i.papel).sort().join() === "apoio,observa,principal", L.irmas.map((i) => i.q + "=" + i.papel).join());
      const solo = Number(irma(L, "maj").e.getDynamicProperty("fendas:hpmul"));
      check("vida cresce com o grupo, sem virar esponja", L.grupo === 2 && vidaPara(2) > 1.5 && vidaPara(5) <= 4.5 && vidaPara(9) === vidaPara(6), `grupo ${L.grupo}, hpmul ${solo.toFixed(2)}, 5 = ${vidaPara(5)}`);
      // ---- papéis ----
      await wait(80);
      const obs = L.irmas.find((i) => i.papel === "observa")!;
      await ate(() => distXZ(obs.e.location, obs.posto) < 1.5, 200);
      check("quem observa fica na pedra", distXZ(obs.e.location, obs.posto) < 1.5 && !obs.golpe, distXZ(obs.e.location, obs.posto).toFixed(1));
      const antes = L.irmas.map((i) => i.papel).join();
      L.trocaEm = system.currentTick;
      await ate(() => L.irmas.map((i) => i.papel).join() !== antes, 300);
      check("os papéis trocam", L.irmas.map((i) => i.papel).join() !== antes && L.irmas.map((i) => i.papel).sort().join() === "apoio,observa,principal", `${antes} -> ${L.irmas.map((i) => i.papel).join()}`);
      // ---- arena trancada ----
      await ate(() => !!nevoaTeste.arenas.get(L.id)?.fechada, 200);
      check("a névoa fecha a arena", !!nevoaTeste.arenas.get(L.id)?.fechada);
      q.teleport({ x: fogo.x, y: fogo.y, z: fogo.z - 19 });
      await wait(20);
      check("quem sai é devolvido", Math.abs(q.location.z - fogo.z) <= 16, (q.location.z - fogo.z).toFixed(1));
      // ---- forma do brejo ----
      const hag = irma(L, "hag");
      irmasTeste.pausa = true;
      await ate(() => system.currentTick > hag.intocavelAte, 100);
      const antiga = hag.e.id;
      health(hag.e)!.setCurrentValue(health(hag.e)!.effectiveMax * REGRAS.brejoEm);
      await ate(() => hag.brejo && hag.e.id !== antiga, 120);
      check("na metade ela vira a do brejo, com a mesma vida", hag.e.typeId === "fendas:irma_hag_brejo" && Math.abs(health(hag.e)!.currentValue / health(hag.e)!.effectiveMax - 0.5) < 0.05 && irmas().length === 3, `${hag.e.typeId}, ${irmas().length}`);
      irmasTeste.pausa = false;
      // ---- todos saem ----
      for (const j of gente) (j.setGameMode(GameMode.Creative), j.teleport({ x: fogo.x, y: fogo.y + 1, z: fogo.z - 38 }));
      await ate(() => !luta(), REGRAS.abandono + 100);
      check("sem ninguém na arena elas voltam para as pedras", !luta() && irmas().length === 0 && velas().length === 0 && !nevoaTeste.arenas.has(L.id), `${irmas().length} irmãs`);
      for (const [k, j] of gente.entries()) (j.teleport({ x: fogo.x + k * 1.5, y: fogo.y, z: fogo.z - 2.5 }), j.setGameMode(GameMode.Survival));
      await wait(20);
      p.getComponent("minecraft:inventory")!.container!.clearAll();
      agacha(p, true);
      await ate(() => !!luta(), 200);
      agacha(p, false);
      L = luta()!;
      check("tentar de novo não pede outra oferenda, e a vida volta cheia", !!L && L.irmas.every((i) => health(i.e)!.currentValue >= health(i.e)!.effectiveMax - 0.01));
      // ---- reinício ----
      irmasTeste.esquece();
      irmasTeste.varre();
      await wait(10);
      check("depois de um reinício nada sobra", irmas().length === 0 && velas().length === 0, `${irmas().length}`);
      nevoaTeste.arenas.delete(L.id);
      // reinício no meio de uma queda: o corpo não fica
      const meio = irmasTeste.comeca(s);
      if (typeof meio !== "string") {
        await wait(40);
        check("uma irmã cai a golpes", await derruba(meio, "triste", p, dim, s));
        irmasTeste.esquece();
        irmasTeste.varre();
        await wait(10);
        check("reinício no meio da queda: nada fica", irmas().length === 0, `${irmas().length}`);
        nevoaTeste.arenas.delete(meio.id);
      }
      // ---- vitória ----
      for (const j of gente) j.getComponent("minecraft:inventory")!.container!.clearAll();
      for (const [volta, ordem] of [["1", ["triste", "hag", "maj"]], ["2", ["maj", "triste", "hag"]]] as const) {
        const r = irmasTeste.comeca(s);
        check(`vitória ${volta}: começa`, typeof r !== "string", String(r));
        if (typeof r === "string") break;
        await wait(40);
        if (volta === "1") {
          // a vida de verdade desce, e um golpe maior que o que resta ainda derruba
          const um = await golpeia(r, ordem[0], p, 20);
          check("um golpe comum tira vida", um.depois < um.antes && um.depois > 0, `${um.antes.toFixed(1)} -> ${um.depois.toFixed(1)}`);
          health(irma(r, ordem[0]).e)!.setCurrentValue(3);
          await wait(14);
          await golpeia(r, ordem[0], p, 40);
          await wait(2);
          check("golpe maior que a vida que resta derruba", irma(r, ordem[0]).caida);
        }
        for (const qual of ordem) {
          check(`vitória ${volta}: ${qual} cai`, await derruba(r, qual, p, dim, s));
          cura(gente);
          const I = irma(r, qual);
          if (I.e.isValid) {
            const antes = health(I.e)!.currentValue;
            I.e.applyDamage(100000, { cause: "magic" as any, damagingEntity: p });
            await wait(20);
            check(`vitória ${volta}: ${qual} caindo não leva golpe`, I.e.isValid && health(I.e)!.currentValue === antes && Number(I.e.getProperty("fendas:estado")) === 11);
            await wait(24);
            check(`vitória ${volta}: ${qual} some depois do clipe`, !I.e.isValid);
          } else check(`vitória ${volta}: ${qual} ainda no clipe ao cair`, false);
        }
        await wait(80);
        check(`vitória ${volta}: nada sobra`, !luta() && irmas().length === 0 && velas().length === 0 && !nevoaTeste.arenas.has(r.id), `${irmas().length} irmãs, ${velas().length} velas`);
        check(`vitória ${volta}: o coven volta a dormir`, !desperto(s));
        const n = Number(volta);
        check(`vitória ${volta}: uma Brasa por pessoa`, gente.every((j) => countItem(j, BRASA) === n), gente.map((j) => countItem(j, BRASA)).join("/"));
        const certos = porDestino("chefe_tres_irmas");
        check(`vitória ${volta}: a habilidade de chefe é de cada um`, certos.length > 0 && gente.every((j) => certos.every((id) => temConquista(j, id))), String(certos.length));
      }
    } finally {
      system.clearRun(vivos);
      desperta(s, false);
    }
  });
  CONQUISTA.ligada = chave;
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simirmas") void run();
});
