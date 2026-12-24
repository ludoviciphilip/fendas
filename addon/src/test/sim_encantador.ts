/** Encantador: Inteligência, custo só no sucesso, item preservado, incompatíveis, gravar para outro e o limite da mesa e da bigorna.
 *  scriptevent fendas:simencantador */
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { EnchantmentType, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { total } from "../combat/state";
import { getData } from "../core/data";
import { log, now } from "../core/util";
import { abreOficina, aceite, CRISTAL, encantadorTeste, grava, gravaParaOutro, opcoes, PRECOS } from "../realm/encantador";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const FERRO = "fendas:ferro_coroado";
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x: unknown = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simencantador]", n, String(x)));
  const dim = world.getDimension("overworld"), X = TEST_ZONE_X + 2100, Y = 200, Z = TEST_ZONE_Z;
  dim.runCommand(`tickingarea add circle ${X} ${Y} ${Z} 2 simenc true`);
  await wait(60);
  dim.runCommand(`fill ${X - 12} ${Y - 1} ${Z - 4} ${X + 12} ${Y - 1} ${Z + 4} stone`);
  const n = now() % 1000;
  const novo = (nome: string, x: number) => spawnSimulatedPlayer({ dimension: dim, x, y: Y, z: Z }, nome + n, GameMode.Survival) as unknown as Player;
  const p = novo("Sabia", X), q = novo("Amigo", X + 2);
  const pergunta = aceite.pergunta;
  try {
    await wait(40);
    const inv = (a: Player) => a.getComponent("minecraft:inventory")!.container!;
    const conta = (a: Player, id: string) => {
      let s = 0;
      for (let i = 0; i < inv(a).size; i++) if (inv(a).getItem(i)?.typeId === id) s += inv(a).getItem(i)!.amount;
      return s;
    };
    const intel = (a: Player, v: number) => {
      const d = getData(a);
      d.bonus.int += v - total(d, "int");
    };
    const item = (id: string, encantos: [string, number][] = []) => {
      const it = new ItemStack(id, 1);
      for (const [t, level] of encantos) it.getComponent("minecraft:enchantable")!.addEnchantment({ type: new EnchantmentType(t), level });
      return it;
    };
    const nivel = (it: ItemStack | undefined, t: string) => it?.getComponent("minecraft:enchantable")?.getEnchantment(new EnchantmentType(t))?.level ?? 0;
    const espada = () => {
      const it = item("minecraft:iron_sword", [["sharpness", 3], ["looting", 2]]);
      it.nameTag = "§bVigília";
      it.setLore(["§6Cinza: Corte Lunar", "§0art:corte_lunar"]);
      it.getComponent("minecraft:durability")!.damage = 17;
      return it;
    };
    const arruma = (a: Player, it: ItemStack, ferro = 4, cristais = 30) => {
      inv(a).clearAll();
      inv(a).setItem(0, it);
      a.selectedSlotIndex = 0;
      if (ferro) inv(a).setItem(1, new ItemStack(FERRO, ferro));
      if (cristais) inv(a).setItem(2, new ItemStack(CRISTAL, cristais));
    };
    const intacto = (a: Player, ferro = 4, cristais = 30) => nivel(inv(a).getItem(0), "sharpness") === 3 && conta(a, FERRO) === ferro && conta(a, CRISTAL) === cristais;

    // ---- para si
    arruma(p, espada());
    intel(p, PRECOS[4].si.int - 1);
    let r = grava(p, p, 0, "sharpness", 4);
    check("sem Inteligência é recusado e nada se cobra", r.includes("Inteligência") && intacto(p), r);
    intel(p, PRECOS[4].si.int);
    arruma(p, espada(), 0);
    r = grava(p, p, 0, "sharpness", 4);
    check("sem material é recusado e nada se cobra", r !== "ok" && intacto(p, 0), r);
    arruma(p, espada());
    r = grava(p, p, 0, "smite", 4);
    check("incompatível é recusado", r !== "ok" && intacto(p) && nivel(inv(p).getItem(0), "smite") === 0, r);
    r = grava(p, p, 0, "protection", 4);
    check("encantamento que não serve no item é recusado", r !== "ok" && intacto(p), r);
    r = grava(p, p, 0, "sharpness", 4);
    const e = inv(p).getItem(0);
    check("grava o nível IV", r === "ok" && nivel(e, "sharpness") === 4, r);
    check("cobra o preço certo", conta(p, FERRO) === 4 - PRECOS[4].si.material && conta(p, CRISTAL) === 30 - PRECOS[4].si.cristais, `${conta(p, FERRO)}/${conta(p, CRISTAL)}`);
    check("nome, Cinza, desgaste e outros encantos ficam", e?.nameTag === "§bVigília" && e.getLore().join("|") === "§6Cinza: Corte Lunar|§0art:corte_lunar" && e.getComponent("minecraft:durability")!.damage === 17 && nivel(e, "looting") === 2, `${e?.nameTag} ${e?.getLore()}`);
    const antes = conta(p, CRISTAL);
    r = grava(p, p, 0, "sharpness", 4);
    check("repetir o nível não cobra", r !== "ok" && conta(p, CRISTAL) === antes, r);
    r = grava(p, p, 0, "sharpness", 5);
    check("o nível V pede mais Inteligência", r.includes("Inteligência") && conta(p, CRISTAL) === antes, r);
    check("a lista do item só traz o que cabe", opcoes(p, 0).some((o) => o.id === "sharpness" && o.nivel === 5) && !opcoes(p, 0).some((o) => o.id === "smite" || o.id === "protection"), opcoes(p, 0).map((o) => `${o.id}${o.nivel}`).join(","));

    // ---- para outra pessoa
    intel(p, PRECOS[4].grupo.int);
    intel(q, 1);
    arruma(q, espada());
    let resposta = false, perguntas = 0;
    aceite.pergunta = async () => (perguntas++, resposta);
    r = await gravaParaOutro(p, q, "sharpness", 4);
    check("recusa de quem recebe não muda nada", r.includes("recusou") && perguntas === 1 && intacto(q), r);
    resposta = true;
    intel(p, PRECOS[4].grupo.int - 1);
    r = await gravaParaOutro(p, q, "sharpness", 4);
    check("para o grupo pede mais Inteligência", r.includes("Inteligência") && perguntas === 1 && intacto(q), r);
    intel(p, PRECOS[4].grupo.int);
    aceite.pergunta = async () => {
      const it = inv(q).getItem(0)!;
      it.nameTag = "§cOutra";
      inv(q).setItem(0, it);
      return true;
    };
    r = await gravaParaOutro(p, q, "sharpness", 4);
    check("item trocado durante a pergunta cancela sem cobrar", r !== "ok" && intacto(q), r);
    arruma(q, espada());
    aceite.pergunta = async () => true;
    r = await gravaParaOutro(p, q, "sharpness", 4);
    check("com aceite, o companheiro sem Inteligência recebe", r === "ok" && nivel(inv(q).getItem(0), "sharpness") === 4, r);
    check("e paga o preço menor", conta(q, FERRO) === 4 - PRECOS[4].grupo.material && conta(q, CRISTAL) === 30 - PRECOS[4].grupo.cristais, `${conta(q, FERRO)}/${conta(q, CRISTAL)}`);
    arruma(q, espada());
    q.teleport({ x: X + 11, y: Y, z: Z });
    await wait(10);
    r = await gravaParaOutro(p, q, "sharpness", 4);
    check("longe não grava", r !== "ok" && intacto(q), r);

    // ---- mesa e bigorna: aqui a janela é imitada, o resto é o código do jogo
    const pos = p.location;
    const rodada = async (tipo: "mesa" | "bigorna", antesDe: (ItemStack | undefined)[], depois: (ItemStack | undefined)[], gasta = true) => {
      encantadorTeste.fecha(p);
      inv(p).clearAll();
      antesDe.forEach((it, i) => inv(p).setItem(i, it));
      p.addLevels(30 - p.level);
      abreOficina(p, tipo, pos);
      inv(p).clearAll();
      depois.forEach((it, i) => inv(p).setItem(i, it));
      if (gasta) p.addLevels(-3);
      encantadorTeste.vigia(p);
      await wait(2);
    };
    const s = (i = 0) => nivel(inv(p).getItem(i), "sharpness");
    await rodada("mesa", [item("minecraft:iron_sword")], [item("minecraft:iron_sword", [["sharpness", 4], ["looting", 2]])]);
    check("a mesa não passa do III, e o resto fica", s() === 3 && nivel(inv(p).getItem(0), "looting") === 2, s());
    await rodada("mesa", [item("minecraft:iron_sword"), item("minecraft:diamond_sword", [["sharpness", 5]])], [item("minecraft:iron_sword", [["sharpness", 3]]), item("minecraft:diamond_sword", [["sharpness", 5]])]);
    check("o que já era alto continua como estava", s(0) === 3 && s(1) === 5, `${s(0)}/${s(1)}`);
    await rodada("mesa", [item("minecraft:iron_sword")], [item("minecraft:iron_sword"), item("minecraft:iron_sword", [["sharpness", 5]])]);
    check("item que só chegou à mochila não é tocado", s(1) === 5, s(1));
    await rodada("mesa", [item("minecraft:iron_sword")], [item("minecraft:iron_sword", [["sharpness", 4]])], false);
    check("sem níveis gastos, nada é mexido", s() === 4, s());
    await rodada("mesa", [item("minecraft:book")], [item("minecraft:enchanted_book", [["sharpness", 4]])]);
    check("livro feito na mesa também para no III", s() === 3, s());
    const tres = () => item("minecraft:iron_sword", [["sharpness", 3]]);
    await rodada("bigorna", [tres(), item("minecraft:enchanted_book", [["sharpness", 3]])], [item("minecraft:iron_sword", [["sharpness", 4]])]);
    check("a bigorna não soma III com III", s() === 3, s());
    check("e devolve a metade em livro", inv(p).getItem(1)?.typeId === "minecraft:enchanted_book" && s(1) === 3, `${inv(p).getItem(1)?.typeId} ${s(1)}`);
    await rodada("bigorna", [item("minecraft:iron_sword"), item("minecraft:enchanted_book", [["sharpness", 5]])], [item("minecraft:iron_sword", [["sharpness", 5]])]);
    check("livro alto achado no mundo continua valendo na bigorna", s() === 5, s());
  } catch (e) {
    fails++;
    log("ERRO [simencantador]", String(e), (e as Error)?.stack ?? "");
  }
  aceite.pergunta = pergunta;
  encantadorTeste.fecha(p);
  try {
    dim.runCommand("tickingarea remove simenc");
  } catch (e) {
    log("[simencantador] área", String(e));
  }
  for (const a of [p, q]) (a as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (encantador) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simencantador") void run();
});
