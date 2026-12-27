/** Lojas: toda linha tem ficha com lore, e toda compra das vilas entrega o item. Disparo: scriptevent fendas:simlojas */
import { GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { SKILLS } from "../build/memory";
import { ABILITIES } from "../classes/abilities";
import { getData } from "../core/data";
import { DOMINIOS, magiasDeTeste } from "../magia/kit_teste";
import { log } from "../core/util";
import { RACES } from "../races/defs";
import { ficha, temLore } from "../ui/ficha";
import { SHOP_FICHA, countItem, nomesDaLoja, BASICO_DA_ORIGEM, prateleiras } from "../ui/menu";
import { CONQUISTA, FONTE, LUGARES, vendidas } from "../build/fontes";
import { abaConquistas, deOnde, pistasDe, previa } from "../ui/conquistas";
import { monta } from "../ui/diario";
import { tryBuyRaceShopItem } from "../world/villages";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

/** a chave nos dois estados: o que a ficha, a loja e o Diário dizem */
function conquistas(p: Player, check: (n: string, ok: boolean, x?: string) => unknown) {
  const d = getData(p);
  const antes = { ligada: CONQUISTA.ligada, cls: d.cls, descobertas: d.discoveries, rep: d.rep, learned: d.learned };
  const surpresas = Object.keys(FONTE).filter((id) => FONTE[id].surpresa);
  const proibido = [...surpresas.map((id) => ABILITIES.get(id)!.name), ...surpresas.map((id) => LUGARES[FONTE[id].destino].nome)];
  const vaza = (t: string) => proibido.filter((n) => new RegExp(`(^|[^A-Za-zÀ-ú])${n}($|[^A-Za-zÀ-ú])`).test(t));
  try {
    CONQUISTA.ligada = false;
    check("desligada: a ficha não muda", !ficha(p, "skill:trilha_gelo").includes("De onde vem"));
    for (const ligada of [false, true]) {
      CONQUISTA.ligada = ligada;
      // desligada, quem pediu a prévia vê o mesmo que a chave ligada
      if (ligada) previa.delete(p.id);
      else previa.add(p.id);
      const nome = ligada ? "ligada" : "prévia";
      d.learned = [];
      d.discoveries = [];
      d.rep = {};
      const itens = SHOP_FICHA.filter((x) => !x.startsWith("skill:"));
      for (const [cls, tres] of Object.entries(BASICO_DA_ORIGEM)) {
        d.cls = cls;
        const g = prateleiras(p);
        const linhas = new Set(g.flatMap((x) => x.linhas).map((i) => SHOP_FICHA[i]));
        const skills = [...linhas].filter((x) => x.startsWith("skill:")).map((x) => x.slice(6));
        if (skills.length !== vendidas().length || skills.some((x) => FONTE[x].destino !== "mercador") || itens.some((x) => !linhas.has(x)) || g[0].linhas.length !== tres.length || tres.some((x) => !vendidas().includes(x)))
          check(`${nome}: loja do ${cls}`, false, `${skills.length} habilidades, ${g.map((x) => `${x.nome} ${x.linhas.length}`).join(", ")}`);
        const q = pistasDe(p);
        const texto = q.map((x) => x.nome + " " + x.texto).join(" | ");
        if (!q.length || q.length > 4 || vaza(texto).length || q.some((x) => FONTE[x.id].destino === "mercador" || x.nome.length > 26) || Object.values(LUGARES).some((l) => l.nome !== "Academia" && texto.includes(`lá: ${l.nome}`)))
          check(`${nome}: pistas do ${cls}`, false, `${q.length} ${vaza(texto).join()} ${q.map((x) => x.id).join()}`);
      }
      check(`${nome}: loja e pistas das dez origens`, true);
      const maus = Object.keys(FONTE).filter((id) => {
        const f = deOnde(p, id);
        return !f || (FONTE[id].destino !== "mercador" && (f.includes(LUGARES[FONTE[id].destino].nome) && !FONTE[id].pista.includes(LUGARES[FONTE[id].destino].nome)));
      });
      check(`${nome}: de onde vem, sem lugar antes de visitar`, !maus.length, maus.join(", "));
      d.discoveries = ["academia_magia:1,1"];
      check(`${nome}: o lugar aparece depois da visita`, deOnde(p, "trilha_gelo").includes("Academia") && !deOnde(p, "teleporte").includes("Academia"));
      check(`${nome}: a ficha diz de onde vem`, ficha(p, "skill:trilha_gelo").includes("De onde vem"));
      d.learned = ["trilha_gelo"];
      check(`${nome}: quem já sabe não lê pista`, !deOnde(p, "trilha_gelo") && !pistasDe(p, 200).some((x) => x.id === "trilha_gelo"));
      const aba = abaConquistas(p, "", async () => {});
      const telas = aba.estrelas.map((_, i) => monta([aba], 0, i, false, 6 + i));
      check(`${nome}: Diário monta as conquistas`, aba.estrelas.length <= 7 && telas.every((t) => t.botoes.length === 23 && !/undefined|NaN/.test(JSON.stringify(t))), `${aba.estrelas.length} estrelas`);
    }
  } finally {
    previa.delete(p.id);
    CONQUISTA.ligada = antes.ligada;
    Object.assign(d, { cls: antes.cls, discoveries: antes.descobertas, rep: antes.rep, learned: antes.learned });
  }
}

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
    conquistas(p, check);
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
