/** Lojas: toda linha tem ficha com lore, e toda compra das vilas entrega o item. Disparo: scriptevent fendas:simlojas */
import { GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { SKILLS } from "../build/memory";
import { getData } from "../core/data";
import { DOMINIOS, magiasDeTeste } from "../magia/kit_teste";
import { log } from "../core/util";
import { RACES } from "../races/defs";
import { ficha, temLore } from "../ui/ficha";
import { SHOP_FICHA, countItem, nomesDaLoja } from "../ui/menu";
import { tryBuyRaceShopItem } from "../world/villages";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simlojas]", n, x));
  const p = spawnSimulatedPlayer({ dimension: world.getDimension("overworld"), x: TEST_ZONE_X, y: 200, z: TEST_ZONE_Z }, "Andarilho" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  try {
    await new Promise<void>((r) => system.runTimeout(() => r(), 40));
    const todos = [...SHOP_FICHA, ...Object.keys(SKILLS).map((s) => "skill:" + s), ...RACES.flatMap((r) => r.shop.map((s) => s.item))];
    const ruins = todos.filter((o) => !temLore(o) || /undefined|NaN/.test(ficha(p, o)) || ficha(p, o).length < 40);
    const semNome = nomesDaLoja().filter((n) => /: [a-z0-9_]+$/.test(n));
    check("loja mostra nomes, não ids", !semNome.length, semNome.join(", "));
    check("todas as fichas completas", !ruins.length, `${new Set(todos).size} fichas ${ruins.join(", ")}`);
    log("[simlojas] exemplo", JSON.stringify(ficha(p, "fendas:celeste_sword")), JSON.stringify(ficha(p, "skill:maldicao")));
    const inv = p.getComponent("minecraft:inventory")!.container!;
    const errados = Object.values(DOMINIOS).flat().filter((id) => !SKILLS[id]);
    check("magias de teste: todo id existe", !errados.length, errados.join(", "));
    magiasDeTeste(p, "volta");
    const eraE = JSON.stringify(getData(p).equip ?? []), eraL = JSON.stringify(getData(p).learned ?? []);
    for (const nome of Object.keys(DOMINIOS)) {
      magiasDeTeste(p, nome);
      if (JSON.stringify(getData(p).equip) !== JSON.stringify([...new Set([...DOMINIOS[nome], ...DOMINIOS.barreiras])])) check(`magias de teste: ${nome} na memória`, false, JSON.stringify(getData(p).equip));
    }
    const focos = [...Array(inv.size).keys()].map((i) => inv.getItem(i)?.typeId).filter((t) => t === "fendas:cajado_aprendiz" || t === "fendas:selo_sagrado").length;
    check("magias de teste: um cajado e um selo, sem repetir", focos === 2, `${focos}`);
    magiasDeTeste(p, "volta");
    check("magias de teste: volta devolve a memória", JSON.stringify(getData(p).equip) === eraE && JSON.stringify(getData(p).learned) === eraL);
    const maus: string[] = [];
    for (const r of RACES) {
      getData(p).rep[r.id] = 100;
      r.shop.forEach((s, i) => {
        inv.clearAll();
        inv.addItem(new ItemStack("fendas:pena_celeste", 64));
        const id = s.item.startsWith("chave:") ? "fendas:chave_expedicao" : s.item;
        let res = "";
        try {
          res = tryBuyRaceShopItem(p, r.id, i);
        } catch (e) {
          res = String(e);
        }
        if (res !== "ok" || countItem(p, id) !== s.amount || countItem(p, "fendas:pena_celeste") !== 64 - s.price) maus.push(`${s.name}: ${res}`);
      });
    }
    check("toda compra das vilas entrega e cobra certo", !maus.length, maus.join(" | "));
  } catch (e) {
    fails++;
    log("ERRO [simlojas]", String(e));
  }
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (lojas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simlojas") void run();
});
