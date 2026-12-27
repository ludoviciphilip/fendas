/** Casas de bruxa no motor: cada casa gera, porta e caminho livres, luz, moradora no lugar, casa segura,
 *  loja, o preço em vida (avisado e sem matar) e o pedido de cada moradora. scriptevent fendas:simcasas (SÓ no mundo de teste) */
import { Dimension, EntityDamageCause, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { CONQUISTA } from "../build/fontes";
import { living, log } from "../core/util";
import { LOJAS, PEDIDOS, PENA, VELAS_POR_DIA, VIDA_MINIMA, VOZES, compra, custoEmVida, falaComBruxa, impede, magiasDaBruxa, velasRestantes } from "../quests/bruxas";
import { chainSpawnTag, chainState, startChain } from "../quests/chains";
import { withArea } from "../realm/arquipelago";
import { countItem } from "../ui/menu";
import { CASAS, Casa, Sitio, TAG_MORADORA, cuidaMoradora, dentroDe, expulsa, varreNeve, meio, naCaixa, pecasDaCasa, pontoNoMundo } from "../world/casas_bruxa";
import { NA, PLANTAS } from "../world/casas_bruxa_dados";
import { clearForceSites, forceGenerateStructure } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const PASSA = /:air$|snow_layer|water|luz_|carpet|_door|short_grass|fern|deadbush|hanging_roots|waterlily|lily_pad|candle|_mushroom$|orchid|allium/;
const NAO_PISA = /_fence$|_wall$/;
const LUZ = /lantern|shroomlight|candle|campfire|fendas:luz_/;

/** células alcançadas a pé da entrada (degrau 1, queda até 3, 2 blocos de folga) */
async function andar(dim: Dimension, ini: Vector3): Promise<Map<string, Vector3>> {
  const tipo = (x: number, y: number, z: number) => dim.getBlock({ x, y, z })?.typeId ?? "?";
  const livre = (x: number, y: number, z: number) => PASSA.test(tipo(x, y, z));
  const emPe = (x: number, y: number, z: number) => {
    if (!livre(x, y, z) || !livre(x, y + 1, z)) return false;
    const chao = tipo(x, y - 1, z);
    return chao !== "?" && !PASSA.test(chao) && !NAO_PISA.test(chao);
  };
  const alc = new Map<string, Vector3>([[`${ini.x},${ini.y},${ini.z}`, ini]]);
  const fila = [ini];
  let i = 0;
  while (fila.length) {
    const p = fila.pop()!;
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const x = p.x + dx, z = p.z + dz;
      if (Math.abs(x - ini.x) > 24 || Math.abs(z - ini.z - 14) > 24) continue;
      for (let y = p.y + 1; y >= p.y - 3; y--) {
        if (y > p.y && !livre(p.x, p.y + 2, p.z)) continue;
        if (!emPe(x, y, z)) continue;
        const k = `${x},${y},${z}`;
        if (!alc.has(k)) {
          const q = { x, y, z };
          alc.set(k, q);
          fila.push(q);
        }
      }
    }
    if (++i % 100 === 0) await wait(1);
  }
  return alc;
}

type Check = (n: string, ok: boolean, x?: string) => void;

async function umaCasa(dim: Dimension, casa: Casa, k: number, check: Check, cria: (nome: string, at: Vector3) => Promise<Player>) {
  const P = PLANTAS[casa.id];
  const alvo = { x: TEST_ZONE_X + 26000 + k * 400, z: TEST_ZONE_Z + 9000 };
  const c = await forceGenerateStructure(casa.tipo, { ...alvo, y: 80 });
  check(`${casa.id}: gerou`, !!c, c ? `${c.x},${c.y},${c.z}` : "");
  if (!c) return;
  const s: Sitio = { casa, key: `${Math.round(c.x)}_${Math.round(c.z)}`, center: c };
  const no = (q: { dx: number; dy: number; dz: number }) => pontoNoMundo(c, q);
  const g = no({ dx: 0, dy: NA, dz: 0 }).y;
  const tipo = (q: Vector3) => dim.getBlock(q)?.typeId ?? "?";
  await withArea(dim, `simcasa_${casa.id}`, { x: c.x - 40, y: g - 4, z: c.z - 40 }, { x: c.x + 40, y: g + 40, z: c.z + 40 }, async () => {
    await wait(160); // a água, se fosse vazar, já teria corrido
    check(`${casa.id}: chão nunca abaixo do nível do mar`, g >= 62, String(g));
    check(`${casa.id}: porta e caldeirão no lugar`, tipo(no(P.porta)).endsWith("_door") && tipo(no(P.caldeirao)).endsWith("cauldron"), `${tipo(no(P.porta))} ${tipo(no(P.caldeirao))}`);
    const porta = no(P.porta);
    const tapada = [-1, 1].flatMap((d) => [0, 1].map((h) => tipo({ x: porta.x, y: porta.y + h, z: porta.z + d }))).filter((t) => !PASSA.test(t));
    check(`${casa.id}: porta livre dos dois lados`, !tapada.length, tapada.join());
    const alc = await andar(dim, no(P.entrada));
    const chegou = (q: Vector3) => alc.has(`${q.x},${q.y},${q.z}`);
    check(`${casa.id}: caminho a pé até a porta e a moradora`, chegou(porta) && chegou(no(P.moradora)), `${alc.size} células, porta ${chegou(porta)}, moradora ${chegou(no(P.moradora))}`);

    // ---- luz ----
    const d = P.dentro;
    const fontes: Vector3[] = [];
    for (let x = 0; x < P.tamanho[0]; x++)
      for (let y = d.y0 - 2; y <= d.y1 + 2; y++)
        for (let z = 0; z < P.tamanho[2]; z++) {
          const q = no({ dx: x, dy: y, dz: z });
          if (LUZ.test(tipo(q))) fontes.push(q);
        }
    const chao = [...alc.values()].filter((q) => naCaixa(c, d, q));
    const escuras = chao.filter((q) => !fontes.some((f) => Math.abs(f.x - q.x) + Math.abs(f.y - q.y) + Math.abs(f.z - q.z) <= 7));
    check(`${casa.id}: interior com luz`, chao.length >= 20 && !escuras.length, `${escuras.length} escuras de ${chao.length}`);
    check(`${casa.id}: no máximo 16 partículas de luz por jogador`, pecasDaCasa(s).length * 2 <= 16, String(pecasDaCasa(s).length * 2));
    if (casa.id === "palafita") {
      let agua = 0, soltas = 0;
      for (let x = 0; x < P.tamanho[0]; x++)
        for (let z = 0; z < P.tamanho[2]; z++) {
          const q = no({ dx: x, dy: NA, dz: z });
          if (!tipo(q).endsWith("water")) continue;
          agua++;
          if ([[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, -1, 0]].some(([a, h, b]) => dim.getBlock({ x: q.x + a, y: q.y + h, z: q.z + b })?.isAir)) soltas++;
        }
      check("palafita: traz a própria água, sem vazar", agua > 150 && !soltas, `${agua} de água, ${soltas} soltas`);
    }

    // ---- moradora e casa segura ----
    cuidaMoradora(dim, s);
    await wait(10);
    const todas = () => dim.getEntities({ type: casa.entidade, location: c, maxDistance: 40 }).filter(living);
    const e = cuidaMoradora(dim, s);
    check(`${casa.id}: uma moradora, no lugar e com nome`, todas().length === 1 && !!e && e.nameTag.includes(casa.moradora) && dentroDe(s, e.location), `${todas().length} ${e?.nameTag}`);
    if (e) {
      const vida = () => e.getComponent("minecraft:health")!.currentValue;
      const antes = vida();
      e.applyDamage(100);
      e.applyKnockback({ x: 3, z: 0 }, 1);
      await wait(10);
      check(`${casa.id}: moradora não morre`, e.isValid && vida() === antes, String(e.isValid && vida()));
      cuidaMoradora(dim, s);
      await wait(2);
      const posto = meio(no(P.moradora));
      check(`${casa.id}: moradora não sai do lugar`, Math.hypot(e.location.x - posto.x, e.location.z - posto.z) < 0.5);
    }
    // com jogador no mundo mas longe, o jogo some com qualquer monstro: o do teste fica por perto
    const sala = no(P.moradora);
    const p = await cria("Sabia", meio({ x: sala.x - 1, y: sala.y, z: sala.z }));
    const canto = { x: sala.x - 1, y: sala.y, z: sala.z };
    const antesDaNeve = tipo(canto);
    dim.setBlockType(canto, "minecraft:snow_layer");
    varreNeve(dim, s);
    check(`${casa.id}: neve não fica dentro de casa`, !tipo(canto).endsWith("snow_layer"), `${antesDaNeve} -> ${tipo(canto)}`);
    const nasce = dim.spawnEntity("minecraft:zombie", meio(no(P.moradora)));
    await wait(10);
    check(`${casa.id}: nada de monstro nasce dentro`, !nasce.isValid);
    const fora = dim.spawnEntity("minecraft:zombie", meio(no(P.entrada)));
    await wait(5);
    check(`${casa.id}: fora, o brejo segue normal`, fora.isValid);
    if (fora.isValid) {
      fora.teleport(meio(no(P.moradora)));
      expulsa(dim, s);
      await wait(2);
      check(`${casa.id}: quem entra volta para fora, sem morrer`, fora.isValid && !dentroDe(s, fora.location));
      if (fora.isValid) fora.remove();
    }

    // ---- loja ----
    const artigos = LOJAS[casa.id]();
    const ruins = artigos.filter((a) => {
      try {
        return !a.entrega();
      } catch {
        return true;
      }
    });
    check(`${casa.id}: tudo o que se vende existe`, artigos.length >= 4 && !ruins.length, `${artigos.length} artigos; faltam ${ruins.map((a) => a.nome).join()}`);
    const inv = p.getComponent("minecraft:inventory")!.container!;
    inv.clearAll();
    const vida = () => p.getComponent("minecraft:health")!.currentValue;
    if (casa.id === "toco") {
      check("toco: sem poção de cura à venda por vida", !artigos.some((a) => a.ficha.includes("cura")));
      const a = artigos[0];
      const cheia = vida(), custo = custoEmVida(p, a);
      check("toco: preço em vida avisado antes", custo > 0 && custo < cheia && !impede(p, s, a), `custo ${custo} de ${cheia}`);
      for (let i = 0; i < VELAS_POR_DIA; i++) {
        (p.getComponent("minecraft:health") as unknown as { setCurrentValue(v: number): void }).setCurrentValue(cheia);
        check(`toco: troca ${i + 1} cobra vida e entrega`, !compra(p, s, a) && vida() === cheia - custo && countItem(p, a.ficha) === i + 1, `vida ${vida()}`);
      }
      check("toco: limite por dia", velasRestantes(p, s) === 0 && !!compra(p, s, a) && countItem(p, a.ficha) === VELAS_POR_DIA);
      const q = await cria("Isca", meio({ x: sala.x - 2, y: sala.y, z: sala.z }));
      const hp = q.getComponent("minecraft:health") as unknown as { currentValue: number; setCurrentValue(v: number): void };
      hp.setCurrentValue(VIDA_MINIMA + 1);
      check("toco: vida baixa recusa sem cobrar", !!compra(q, s, a) && hp.currentValue === VIDA_MINIMA + 1 && living(q), String(hp.currentValue));
      hp.setCurrentValue(VIDA_MINIMA + custo);
      check("toco: nunca desce de dois corações", !compra(q, s, a) && hp.currentValue === VIDA_MINIMA && living(q), String(hp.currentValue));
    } else {
      const a = artigos.find((x) => x.ficha === (casa.id === "torta" ? "fendas:pocao_mana" : "fendas:pocao_folego"))!;
      check(`${casa.id}: sem penas não vende`, !!compra(p, s, a) && countItem(p, a.ficha) === 0);
      inv.addItem(new ItemStack(PENA, 20));
      const antes = vida();
      check(`${casa.id}: vende por penas, sem tirar vida`, !compra(p, s, a) && countItem(p, a.ficha) === 1 && countItem(p, PENA) === 20 - a.penas! && vida() === antes);
      if (casa.id === "torta") check("torta: vende as magias da Bruxa do Mercador", magiasDaBruxa().length >= 2 && magiasDaBruxa().every((id) => artigos.some((x) => x.ficha === "skill:" + id)), magiasDaBruxa().join());
    }

    // ---- lições: o botão só existe com a chave ligada ----
    const chave = CONQUISTA.ligada;
    for (const liga of [false, true]) {
      CONQUISTA.ligada = liga;
      let botoes: string[] = [];
      await falaComBruxa(p, s, async (_f, r) => ((botoes = r), -1));
      check(`${casa.id}: chave ${liga ? "ligada oferece a lição" : "desligada não muda a conversa"}`, botoes.includes(VOZES[casa.id].botao) === liga && botoes.includes("Ver o que você tem"), botoes.join(" / "));
    }
    CONQUISTA.ligada = chave;

    // ---- pedido ----
    const pedido = PEDIDOS[casa.id];
    inv.clearAll();
    p.teleport(meio(no(P.entrada)));
    await wait(5);
    if (casa.id === "palafita") {
      let n = 0;
      await falaComBruxa(p, s, async () => [1, 0, -1][n++] ?? -1);
      check("palafita: pedido aceito na conversa", !!chainState(p, pedido.id));
      startChain(p, pedido.id, no(P.entrada));
      for (let t = 0; t < 60 && !chainState(p, pedido.id)!.done; t++) {
        await wait(20);
        for (const m of dim.getEntities({ tags: [chainSpawnTag(pedido.id)] })) {
          try {
            m.applyDamage(1000, { cause: EntityDamageCause.entityAttack, damagingEntity: p });
          } catch {}
        }
      }
      check("palafita: vencer as aranhas conclui e paga", !!chainState(p, pedido.id)?.done && countItem(p, PENA) >= 6, `${chainState(p, pedido.id)?.have}`);
    } else {
      let n = 0;
      await falaComBruxa(p, s, async () => [1, 0, -1][n++] ?? -1);
      check(`${casa.id}: pedido aceito na conversa`, !!chainState(p, pedido.id));
      inv.addItem(new ItemStack(casa.id === "torta" ? "minecraft:spider_eye" : "minecraft:string", casa.id === "torta" ? 4 : 6));
      n = 0;
      await falaComBruxa(p, s, async () => [1, -1][n++] ?? -1);
      check(`${casa.id}: entrega conclui e paga`, !!chainState(p, pedido.id)?.done && countItem(p, PENA) === 8, String(countItem(p, PENA)));
    }
    for (const m of dim.getEntities({ tags: [TAG_MORADORA], location: c, maxDistance: 60 })) m.remove();
  });
}

async function run() {
  let fails = 0;
  const check: Check = (n, ok, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simcasas]", n, x ? "— " + x : ""));
  log("===== SIM (casas) =====");
  const dim = world.getDimension("overworld");
  const gente: Player[] = [];
  const cria = async (nome: string, at: Vector3) => {
    const p = spawnSimulatedPlayer({ dimension: dim, ...at }, nome + ((system.currentTick + gente.length) % 1000), GameMode.Survival) as unknown as Player;
    gente.push(p);
    await wait(30);
    return p;
  };
  for (const [k, casa] of CASAS.entries()) {
    try {
      await umaCasa(dim, casa, k, check, cria);
    } catch (e) {
      fails++;
      log("ERRO [simcasas]", casa.id, String(e));
    }
  }
  for (const p of gente) {
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  }
  clearForceSites();
  log(`===== SIM (casas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcasas") void run();
});
