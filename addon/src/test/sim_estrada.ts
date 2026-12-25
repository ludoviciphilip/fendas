/** Chefes fora da estrada e câmera pela arma (0.15.22). scriptevent fendas:simestrada (SÓ no mundo de teste) */
import { EquipmentSlot, ItemStack, system } from "@minecraft/server";
import { FIRME, cameraDoItem, cameraPelaArma, setCameraPelaArma } from "../combat/camera_arma";
import { emPrimeira, getCameraMode, setCameraMode } from "../core/camera";
import { log } from "../core/util";
import { spawnMob } from "../realm/mobs";
import { BANDOS, bandosPara, estradaTeste, spawnBando } from "../world/enemies";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("estrada", "herdeiro", 10500, async (T) => {
    const { check, p, C } = T;
    const dim = p.dimension;
    const tipo = (e: { getDynamicProperty(k: string): unknown }) => String(e.getDynamicProperty("fendas:kind"));

    // ---- estrada ----
    const biomas = ["minecraft:plains", "minecraft:ice_plains", "minecraft:forest", "minecraft:cold_taiga", "minecraft:jungle", "minecraft:swamp", "minecraft:desert", "minecraft:savanna"];
    const possiveis = new Set(biomas.flatMap((b) => [true, false].flatMap((n) => bandosPara(b, n))).flatMap((id) => [...BANDOS[id].comuns, BANDOS[id].forte]));
    check("nenhum chefe entre os encontros da estrada", !estradaTeste.CHEFES.some((k) => possiveis.has(k)), [...possiveis].join());
    let fortes = 0, pior = 0, colosso = 0;
    for (let i = 0; i < 40; i++) {
      const id = Object.keys(BANDOS)[i % 5];
      const L = spawnBando(dim, id, { x: C.x, y: C.y, z: C.z + 8 }, "fendas_teste");
      const f = L.filter((e) => estradaTeste.FORTES.includes(tipo(e))).length;
      fortes += f;
      pior = Math.max(pior, f);
      colosso += L.filter((e) => tipo(e) === "oco_colosso").length;
      for (const e of L) e.remove();
      await wait(1);
    }
    check("bandos trazem no máximo um forte", pior <= 1 && fortes < 24, `${fortes} em 40, Colosso ${colosso}`);
    const primeiro = spawnMob(dim, "sem_volta_chifrudo", { x: C.x + 6, y: C.y, z: C.z }, { tag: "fendas_teste" })!;
    await wait(2);
    let outro = 0;
    for (let i = 0; i < 25; i++) {
      const L = spawnBando(dim, "sem_volta", { x: C.x, y: C.y, z: C.z + 8 }, "fendas_teste");
      outro += L.filter((e) => estradaTeste.FORTES.includes(tipo(e))).length;
      for (const e of L) e.remove();
    }
    check("com um forte por perto não vem outro", outro === 0, `${outro}`);
    primeiro.remove();
    const solto = spawnMob(dim, "capitao_bandido", { x: C.x + 5, y: C.y, z: C.z + 5 }, { tag: "fendas_miniboss" })!;
    solto.addTag("fendas_teste");
    const lar = spawnMob(dim, "capitao_bandido", { x: C.x - 5, y: C.y, z: C.z + 5 }, { tag: "fendas_teste" })!;
    await wait(2);
    estradaTeste.varre();
    await wait(2);
    check("chefe solto antigo some; o do lar fica", !solto.isValid && lar.isValid);
    lar.remove();

    // ---- câmera pela arma ----
    const mao = async (id?: string) => {
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, id ? new ItemStack(id, 1) : undefined);
      await wait(FIRME + 6);
    };
    const de = (id: string) => cameraDoItem(new ItemStack(id, 1));
    check("o que cada item pede", ["fendas:cajado_aprendiz", "fendas:varinha_aprendiz", "fendas:selo_sagrado", "minecraft:bow", "minecraft:crossbow", "fendas:arco_curto", "fendas:mosquete"].every((i) => de(i) === "primeira") &&
      ["minecraft:iron_sword", "minecraft:iron_axe", "fendas:adaga_ferro", "fendas:luvas_ferro", "minecraft:trident"].every((i) => de(i) === "acao") && !de("minecraft:bread") && !de("minecraft:stone"));
    setCameraMode(p, "acao");
    await mao("fendas:cajado_aprendiz");
    check("desligada, não mexe", !cameraPelaArma(p) && getCameraMode(p) === "acao" && !emPrimeira(p));
    setCameraPelaArma(p, true);
    await wait(FIRME + 6);
    check("cajado: primeira pessoa", emPrimeira(p) && getCameraMode(p) === "vanilla");
    await mao("minecraft:bread");
    check("comida não muda", emPrimeira(p));
    await mao("minecraft:iron_sword");
    check("espada: câmera de ação", !emPrimeira(p) && getCameraMode(p) === "acao");
    setCameraMode(p, "vanilla");
    await wait(FIRME + 6);
    check("trocada à mão, fica", getCameraMode(p) === "vanilla" && !emPrimeira(p));
    await mao("minecraft:bow");
    check("arco: volta a valer a arma", emPrimeira(p));
    setCameraPelaArma(p, false);
    await wait(4);
    check("desligar devolve a escolhida", !emPrimeira(p) && getCameraMode(p) === "vanilla");
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simestrada") void run().catch((e) => log("ERRO [simestrada]", String(e), (e as Error).stack ?? ""));
});
