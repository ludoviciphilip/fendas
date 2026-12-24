/** Magia da 0.15: Transmutação e Adivinhação.
 *  scriptevent fendas:simtransmuta (SÓ no mundo de teste) */
import { EnchantmentType, EquipmentSlot, ItemStack, system } from "@minecraft/server";
import { semRequisito } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { getRT, maxMp } from "../combat/state";
import { camOcupada } from "../core/camera";
import { getData } from "../core/data";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { adivinhaTeste, destino, leitura } from "../magia/adivinhacao";
import { conjuracaoDe } from "../magia/conjuracao";
import { paraEfeitos } from "../magia/formas";
import { ganchos } from "../magia/ganchos_adivinha";
import { GRUPOS, POR_VEZ, rende, tipoMudado, transmutaTeste } from "../magia/transmutacao";
import { nomades } from "../quests/nomades";
import { iniciar, provaTeste, zera } from "../races/provacoes";
import { spawnMob } from "../realm/mobs";
import { palco, wait } from "./sim_poderes_shadar";

const MAGIAS = ["trocar_material", "pele_pedra", "arma_mudada", "fio_destino", "olho_distante", "ler_inimigo"];
/** o que nunca pode entrar nem sair de uma troca */
const PROIBIDO = /diamond|netherite|emerald|gold|iron|copper|coal|lapis|redstone|quartz|amethyst|ingot|nugget|_ore|fendas:|nether_star|echo|totem|elytra|dragon|heavy_core|wither|shulker|apple/;

async function run() {
  await palco("transmuta", "herdeiro", 7700, async (T) => {
    const { check, p, s, dim, C, amigo } = T;
    semRequisito.add(p.id);
    const inv = p.getComponent("minecraft:inventory")!.container!;
    const eq = () => p.getComponent("minecraft:equippable")!;
    const d0 = getData(p);
    const guardado = { chains: d0.chains, home: d0.home, discoveries: d0.discoveries };
    const modelo = { x: Math.floor(C.x), y: C.y + 1, z: Math.floor(C.z) + 3 };

    const lanca = async (id: string, extra = 4, conjunto = "cajado") => {
      const d = getData(p),
        r = getRT(p);
      d.equip = [...MAGIAS];
      d.abilSel = { ...(d.abilSel ?? {}), [conjunto]: id };
      r.mp = maxMp(d);
      r.cd.delete(id);
      const antes = r.mp;
      castSelected(p);
      await wait(conjuracaoDe(id).tempo + extra);
      return antes - r.mp;
    };
    const cajado = () => {
      p.selectedSlotIndex = 0;
      eq().setEquipment(EquipmentSlot.Offhand, undefined);
      eq().setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_aprendiz", 1));
    };
    const limpa = async () => {
      T.limpa();
      paraEfeitos();
      transmutaTeste.pedras.clear();
      p.removeEffect("slowness");
      inv.clearAll();
      s.isSneaking = false;
      await T.poe(T.eu, 0, 0);
      adivinhaTeste.briga.clear();
      await wait(12);
    };
    const longe = () => T.olha({ x: C.x, y: C.y + 1.6, z: C.z + 15 });
    /** inimigo parado e que não bate, para não sujar a medida */
    const manso = async (z: number) => {
      const e = spawnMob(dim, "bandido_raso", T.em(0, z), { tag: "fendas_teste", hpmul: 10 })!;
      e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
      e.addEffect("weakness", 4000, { amplifier: 10, showParticles: false });
      await wait(10);
      return e;
    };
    const total = (id: string) => {
      let n = 0;
      for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === id) n += inv.getItem(i)!.amount;
      return n;
    };
    const poeModelo = async (id: string) => {
      dim.getBlock(modelo)!.setType(id);
      await T.olha({ x: modelo.x + 0.5, y: modelo.y + 0.5, z: modelo.z + 0.5 });
    };

    try {
      await T.poe(amigo, -12, -12);

      // ---- a tabela: cada grupo é fechado e toda troca perde, então não existe ciclo que renda ----
      const todos = GRUPOS.flat();
      check("troca: nenhum item em dois grupos", new Set(todos).size === todos.length);
      check("troca: nada raro, metal ou moeda", !todos.some((i) => PROIBIDO.test(i)), todos.filter((i) => PROIBIDO.test(i)).join(","));
      let perde = true;
      for (let n = 1; n <= 64; n++) if (rende(Math.min(n, POR_VEZ)) >= Math.min(n, POR_VEZ)) perde = false;
      check("troca: sempre sai menos do que entra", perde);
      check("troca: todos os itens existem", todos.every((i) => !!new ItemStack(i, 1)));

      // ---- trocar material ----
      await limpa();
      cajado();
      inv.setItem(1, new ItemStack("minecraft:oak_log", 16));
      await poeModelo("minecraft:spruce_log");
      let gasto = await lanca("trocar_material");
      check("troca: 16 toras viram 12 de outra", inv.getItem(1)?.typeId === "minecraft:spruce_log" && inv.getItem(1)?.amount === 12, `${inv.getItem(1)?.typeId} ${inv.getItem(1)?.amount}`);
      check("troca: cobra mana", gasto > 5, gasto.toFixed(1));

      inv.clearAll();
      cajado();
      inv.setItem(1, new ItemStack("minecraft:oak_log", 40));
      await lanca("trocar_material");
      check("troca: pilha grande troca só um punhado e guarda o resto", total("minecraft:oak_log") === 40 - POR_VEZ && total("minecraft:spruce_log") === rende(POR_VEZ), `${total("minecraft:oak_log")} ${total("minecraft:spruce_log")}`);

      await poeModelo("minecraft:sand");
      gasto = await lanca("trocar_material");
      check("troca: outro grupo é recusado, sem custo", total("minecraft:oak_log") === 24 && gasto < 1, gasto.toFixed(1));
      const nomeada = new ItemStack("minecraft:oak_log", 8);
      nomeada.nameTag = "Lembrança";
      for (const [nome, item] of [
        ["diamante", new ItemStack("minecraft:diamond", 8)],
        ["moeda", new ItemStack("fendas:pena_celeste", 8)],
        ["pilha com nome", nomeada],
        ["uma unidade só", new ItemStack("minecraft:oak_log", 1)],
      ] as const) {
        inv.clearAll();
        cajado();
        inv.setItem(1, item);
        await poeModelo("minecraft:spruce_log");
        gasto = await lanca("trocar_material");
        const fica = inv.getItem(1);
        check(`troca: ${nome} fica como está`, fica?.typeId === item.typeId && fica.amount === item.amount && gasto < 1, `${fica?.typeId} ${fica?.amount}`);
      }
      dim.getBlock(modelo)!.setType("minecraft:air");

      // ---- pele de pedra ----
      await limpa();
      cajado();
      const bruto = await manso(8);
      const golpe = async () => {
        await T.poe(T.eu, 0, 0);
        await wait(15);
        health(p)!.resetToMaxValue();
        const h = health(p)!.currentValue;
        const de = { ...p.location };
        dealDamage(p, 8, bruto, "entityAttack");
        await wait(12);
        return { dano: h - health(p)!.currentValue, longe: distXZ(p.location, de) };
      };
      const antes = await golpe();
      await T.poe(T.eu, 0, 0);
      await lanca("pele_pedra");
      check("pele: fica mais lento", p.getEffect("slowness") !== undefined);
      const depois = await golpe();
      check("pele: o golpe dói menos", depois.dano < antes.dano * 0.85, `${antes.dano.toFixed(2)} -> ${depois.dano.toFixed(2)}`);
      check("pele: empurra menos", antes.longe > 0.2 && depois.longe < antes.longe * 0.7, `${antes.longe.toFixed(2)} -> ${depois.longe.toFixed(2)}`);
      await wait(170);
      check("pele: passa sozinha", !transmutaTeste.pedras.has(p.id));

      // ---- arma mudada ----
      await limpa();
      const espada = new ItemStack("minecraft:iron_sword", 1);
      espada.getComponent("minecraft:enchantable")!.addEnchantment({ type: new EnchantmentType("unbreaking"), level: 2 });
      p.selectedSlotIndex = 0;
      eq().setEquipment(EquipmentSlot.Mainhand, espada);
      eq().setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:cajado_aprendiz", 1));
      const bandido = await manso(7);
      const normal = await T.fere(bandido, p, 20);
      await lanca("arma_mudada", 6, "arma");
      check("arma: ganha fogo", tipoMudado(p) === "fogo", String(tipoMudado(p)));
      const comFogo = await T.fere(bandido, p, 20);
      check("arma: fere mais quem é fraco a fogo", comFogo > normal * 1.15, `${normal.toFixed(2)} -> ${comFogo.toFixed(2)}`);
      await lanca("arma_mudada", 6, "arma");
      check("arma: usar de novo muda o elemento", tipoMudado(p) === "gelo", String(tipoMudado(p)));
      const na = eq().getEquipment(EquipmentSlot.Mainhand)!;
      check("arma: o item não muda", na.typeId === "minecraft:iron_sword" && !na.getLore().length && !na.nameTag && na.getComponent("minecraft:enchantable")!.getEnchantments().length === 1);
      p.selectedSlotIndex = 3;
      check("arma: outro espaço da barra não herda", tipoMudado(p) === undefined);
      p.selectedSlotIndex = 0;
      eq().setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_axe", 1));
      check("arma: outra arma não herda", tipoMudado(p) === undefined);
      cajado();
      gasto = await lanca("arma_mudada");
      check("arma: o cajado não é arma", gasto < 1);

      // ---- ler o inimigo ----
      await limpa();
      cajado();
      const lido = spawnMob(dim, "bandido_raso", T.em(0, 5), { tag: "fendas_teste", hpmul: 10 })!;
      await wait(5);
      const linhas = leitura(lido).join(" | ");
      check("ler: vida e fraqueza", /Vida/.test(linhas) && /Fraqueza: §cFogo/.test(linhas), linhas);
      let preparou = false;
      for (let i = 0; i < 80 && !preparou; i++) {
        health(p)!.resetToMaxValue();
        preparou = !!ganchos.preparo?.(lido);
        await wait(2);
      }
      check("ler: percebe o ataque sendo preparado", preparou);
      await T.olha(lido);
      gasto = await lanca("ler_inimigo");
      check("ler: cobra e guarda o que foi lido", gasto > 5 && !!getData(p).afin?.bandido_raso?.includes("+fogo"), gasto.toFixed(1));

      // ---- olho distante ----
      await limpa();
      cajado();
      await longe();
      const aberto = () => adivinhaTeste.olhos.has(p.id) && camOcupada.has(p.id);
      const fechado = () => !adivinhaTeste.olhos.has(p.id) && !camOcupada.has(p.id);
      await lanca("olho_distante");
      check("olho: abre", aberto());
      await wait(90);
      check("olho: volta sozinho", fechado());
      await lanca("olho_distante");
      dealDamage(p, 2, undefined, "magic");
      await wait(3);
      check("olho: o golpe traz de volta", fechado());
      adivinhaTeste.briga.clear();
      health(p)!.resetToMaxValue();
      await lanca("olho_distante");
      check("olho: reabre", aberto());
      p.teleport(T.em(3, 0));
      await wait(5);
      check("olho: mover traz de volta", fechado());
      await T.poe(T.eu, 0, 0);
      await longe();
      await lanca("olho_distante");
      await manso(6);
      check("olho: inimigo perto traz de volta", fechado());
      gasto = await lanca("olho_distante");
      check("olho: não abre em perigo", fechado() && gasto < 1);
      await limpa();
      cajado();
      await longe();
      await lanca("olho_distante");
      check("olho: abre antes da morte", aberto());
      p.runCommand("kill @s");
      await wait(5);
      check("olho: a morte devolve a câmera", !living(p) && fechado());
      await T.renasce(T.eu, 0, 0);

      // ---- fio do destino ----
      await limpa();
      cajado();
      const d = getData(p);
      d.chains = {};
      d.home = undefined;
      d.discoveries = [];
      check("fio: sem nada conhecido, recusa", "recusa" in destino(p), JSON.stringify(destino(p)));
      gasto = await lanca("fio_destino");
      check("fio: a recusa não cobra", gasto < 1);
      d.home = { x: C.x + 100, y: C.y, z: C.z, d: p.dimension.id };
      let q = destino(p);
      check("fio: sem missão, leva a um lugar conhecido", "pos" in q && q.pos.x === d.home.x, JSON.stringify(q));
      d.chains = { "herdeiro:carroca": { step: 1, have: 0, done: false, loc: { x: C.x, y: C.y, z: C.z + 60 } } as never };
      q = destino(p);
      check("fio: leva à missão em curso", "pos" in q && Math.abs(q.pos.z - (C.z + 60)) < 1, JSON.stringify(q));
      gasto = await lanca("fio_destino");
      check("fio: cobra e desenha", gasto > 5 && adivinhaTeste.fios.has(p.id), gasto.toFixed(1));
      d.chains = {};
      const falso = { id: "sim_fio", donos: [p.id], estado: "busca", alvo: { x: C.x, y: C.y, z: C.z + 40 }, pos: { ...C }, nome: "teste" };
      nomades().push(falso as never);
      try {
        q = destino(p);
        check("fio: o que é para procurar ele não aponta", "recusa" in q, JSON.stringify(q));
      } finally {
        nomades().splice(nomades().indexOf(falso as never), 1);
      }
      provaTeste.parado.add(p.id);
      check("fio: provação de teste começa", iniciar(p, "armadilha_estrada", p.location, true) === undefined);
      q = destino(p);
      check("fio: tarefa sem lugar é recusada", "recusa" in q, JSON.stringify(q));
      check("fim: nada preso", !adivinhaTeste.olhos.size);
    } finally {
      s.isSneaking = false;
      semRequisito.delete(p.id);
      zera(p);
      provaTeste.parado.delete(p.id);
      Object.assign(getData(p), guardado);
      paraEfeitos();
      dim.getBlock(modelo)?.setType("minecraft:air");
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simtransmuta") void run().catch((e) => log("ERRO [simtransmuta]", String(e), (e as Error).stack ?? ""));
});
