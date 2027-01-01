/**
 * Prêmios certos de chefe, fundo de masmorra e estrutura, e o sorteio filtrado (magia/supremas.ts, world/dungeons.ts,
 * world/castles.ts). Liga a chave só durante o teste e a devolve. scriptevent fendas:simpremios (SÓ no mundo de teste)
 */
import { BlockVolume, Entity, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { CONQUISTA, porDestino, sorteaveis } from "../build/fontes";
import { SKILLS, ashSkill, scrollSkill } from "../build/memory";
import { getData, markDirty } from "../core/data";
import { living, log, rng } from "../core/util";
import { cinzasPara, escolheNoBau, listaDoLugar, premioDoBau, premioDoChefe, premioSupremo } from "../magia/supremas";
import { entregaPendentes, temConquista } from "../quests/concede";
import { abreBauDePremio, bausDePremio, marcoPos, pergaminhos } from "../world/castles";
import { abreBauDoFundo, bauDoFundoDe, clearStaleSitesNear, randomRareReward, registerBossSite } from "../world/dungeons";
import { clearForceSites, forceGenerateStructure } from "../world/placement";
import { MARCOS } from "../world/vila_layouts";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const inv = (p: Player) => p.getComponent("minecraft:inventory")!.container!;
const itens = (p: Player) => Array.from({ length: inv(p).size }, (_, i) => inv(p).getItem(i));
const conta = (p: Player, id: string) => itens(p).reduce((n, it) => n + (it?.typeId === id ? it.amount : 0), 0);
const cinzas = (p: Player) => itens(p).map(ashSkill).filter((x): x is string => !!x);
const ganhas = (p: Player, ids: string[]) => ids.filter((id) => temConquista(p, id));

async function run(): Promise<void> {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simpremios]", n, x ? "— " + x : ""));
  log("===== SIM (premios) =====");
  const dim = world.getDimension("overworld");
  const gente: Player[] = [];
  const antes = CONQUISTA.ligada;
  const base = { x: TEST_ZONE_X + 9000, y: 100, z: TEST_ZONE_Z + 3000 };
  const area = "fendas_simpremios";
  const cria = async (nome: string) => {
    const p = spawnSimulatedPlayer({ dimension: dim, x: base.x + 0.5 + gente.length, y: base.y + 1, z: base.z + 6.5 }, nome + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
    gente.push(p);
    await wait(20);
    inv(p).clearAll();
    return p;
  };
  try {
    await world.tickingAreaManager.createTickingArea(area, { dimension: dim, from: { x: base.x - 24, y: 90, z: base.z - 24 }, to: { x: base.x + 24, y: 110, z: base.z + 24 } });
    dim.fillBlocks(new BlockVolume({ x: base.x - 16, y: base.y, z: base.z - 16 }, { x: base.x + 16, y: base.y, z: base.z + 16 }), "minecraft:stone");
    for (let y = 1; y <= 8; y++) dim.fillBlocks(new BlockVolume({ x: base.x - 16, y: base.y + y, z: base.z - 16 }, { x: base.x + 16, y: base.y + y, z: base.z + 16 }), "minecraft:air");
    const A = await cria("Errante"), B = await cria("Parceiro"), C = await cria("Curioso");
    const chefe = porDestino("chefe_guardiao_gelo");

    /** uma sala de chefe de verdade: ele nasce quando há gente, e morre pelo golpe de `quem` */
    let lutas = 0;
    const vence = async (quem: Player[]) => {
      const siteId = `dungeon_cripta_neve:force:premio${system.currentTick}_${lutas++}`;
      const arena: Vector3 = { x: base.x + 0.5, y: base.y + 1, z: base.z + 0.5 };
      clearStaleSitesNear(arena, 30);
      for (const p of gente) {
        p.teleport(quem.includes(p) ? { x: arena.x + gente.indexOf(p), y: arena.y, z: arena.z + 5 } : { x: arena.x + 200, y: arena.y + 40, z: arena.z });
        p.addEffect("resistance", 600, { amplifier: 5, showParticles: false });
        if (!quem.includes(p)) p.addEffect("slow_falling", 600, { showParticles: false });
      }
      registerBossSite({ siteId, kind: "guardiao_gelo", label: "Teste", arena, radius: 9 });
      let e: Entity | undefined;
      for (let i = 0; i < 12 && !e; i++) {
        await wait(20);
        e = dim.getEntities({ location: arena, maxDistance: 20, tags: ["fendas_boss_arena"] }).find(living);
      }
      for (let i = 0; e && i < 60 && living(e); i++) {
        e.applyDamage(9999, { cause: "entityAttack" as any, damagingEntity: quem[0] as unknown as Entity });
        await wait(2);
      }
      await wait(10);
      return { siteId, morreu: !!e && !living(e) };
    };

    // ---- chave desligada: igual a antes ----
    CONQUISTA.ligada = false;
    let r = await vence([C]);
    check("desligada: chefe caiu sem conquista nova nem baú do fundo", r.morreu && !ganhas(C, chefe).length && !bauDoFundoDe(r.siteId), `${r.morreu} ${ganhas(C, chefe)}`);
    check("desligada: a suprema continua em pergaminho", !!premioSupremo(C, "rei_sitiado"));

    // ---- chefe, dois jogadores ----
    CONQUISTA.ligada = true;
    getData(C).conquistas = [];
    r = await vence([A, B]);
    check("primeira vitória: cada um recebe uma do chefe", r.morreu && ganhas(A, chefe).length === 1 && ganhas(B, chefe).length === 1, `${ganhas(A, chefe)} | ${ganhas(B, chefe)}`);
    check("quem está longe no mundo também recebe uma", ganhas(C, chefe).length === 1, `${ganhas(C, chefe)}`);
    const bau = bauDoFundoDe(r.siteId);
    check("o baú do fundo nasce", !!bau && dim.getBlock(bau)?.typeId === "minecraft:chest", JSON.stringify(bau));
    const tema = listaDoLugar("masmorra", "cripta_neve");
    const um = abreBauDoFundo(A, r.siteId), dois = abreBauDoFundo(A, r.siteId), tres = abreBauDoFundo(B, r.siteId);
    check("fundo: uma habilidade do tema por pessoa, sem repetir", um === "habilidade" && dois === "ja" && tres === "habilidade" && ganhas(A, tema).length === 1 && ganhas(B, tema).length === 1, `${um}/${dois}/${tres}`);
    getData(C).premios = []; // como quem entrou no mundo depois da vitória
    check("fundo: quem não estava no mundo não leva", abreBauDoFundo(C, r.siteId) === "fora" && !ganhas(C, tema).length);

    // mochila cheia: a Cinza espera e chega depois
    // a ordem entre a magia e a Cinza é sorteada; aqui a que falta tem de ser a Cinza, que é a que ocupa lugar na mochila
    const cinza = "lanca_relampago";
    getData(B).conquistas = [...(getData(B).conquistas ?? []).filter((id) => !chefe.includes(id)), ...chefe.filter((id) => id !== cinza)];
    check("mochila cheia: falta a Cinza do chefe", chefe.includes(cinza) && !ganhas(B, chefe).includes(cinza) && ganhas(B, chefe).length === chefe.length - 1, `${ganhas(B, chefe)}`);
    for (let i = 0; i < inv(B).size; i++) inv(B).setItem(i, new ItemStack("minecraft:dirt", 64));
    r = await vence([A, B]);
    check("segunda vitória: cada um recebe a que faltava", r.morreu && ganhas(A, chefe).length === chefe.length && ganhas(B, chefe).length === chefe.length, `${ganhas(A, chefe)} | ${ganhas(B, chefe)}`);
    const pendentes = [...(getData(B).entregas ?? [])];
    inv(B).clearAll();
    entregaPendentes(B);
    // a fila guarda Cinzas e, desde a 0.16.15, também a arma especial do chefe
    const chegou = (f: string) => (f.startsWith("item:") ? itens(B).some((it) => it?.typeId === f.slice(5).split("*")[0]) : cinzas(B).includes(f));
    check("mochila cheia: nada se perde", pendentes.length > 0 && pendentes.every(chegou) && !getData(B).entregas?.length, `pendentes ${pendentes.join()}; faltou ${pendentes.filter((f) => !chegou(f)).join() || "nada"}; na fila ${getData(B).entregas?.join() ?? "nada"}`);
    check("terceira vitória: nada repete", premioDoChefe(A, "guardiao_gelo") === undefined);

    // ---- 1º baú de estrutura ----
    const centro = await forceGenerateStructure("acampamento_bandidos", { x: base.x + 400, y: 80, z: base.z });
    check("acampamento gerou", !!centro, JSON.stringify(centro));
    if (centro) {
      const posto = marcoPos(centro, MARCOS.acampamento.chests[0]);
      await world.tickingAreaManager.createTickingArea(area + "_2", { dimension: dim, from: { x: posto.x - 8, y: posto.y - 8, z: posto.z - 8 }, to: { x: posto.x + 8, y: posto.y + 8, z: posto.z + 8 } });
      const q = bausDePremio(true).find((b) => b.pos.x === posto.x && b.pos.y === posto.y && b.pos.z === posto.z);
      check("o baú do acampamento é reconhecido", !!q);
      if (q) {
        const caixa = () => dim.getBlock(q.pos)!.getComponent("minecraft:inventory")!.container!;
        const saque = () => JSON.stringify(Array.from({ length: caixa().size }, (_, i) => [caixa().getItem(i)?.typeId, caixa().getItem(i)?.amount]));
        const lista = listaDoLugar("acampamento");
        for (const p of [A, B, C]) (inv(p).clearAll(), (getData(p).conquistas = []), (getData(p).learned = []), markDirty(p));
        A.selectedSlotIndex = B.selectedSlotIndex = 0;
        inv(A).setItem(0, new ItemStack("minecraft:iron_axe"));
        inv(B).setItem(5, new ItemStack("minecraft:iron_sword"));
        const cheio = saque();
        const a1 = abreBauDePremio(A, q), a2 = abreBauDePremio(A, q);
        check("arma na mão decide; reabrir não duplica", a1 === "habilidade" && a2 === "ja" && ganhas(A, lista).length === 1 && SKILLS[ganhas(A, lista)[0]].weapon === "axe", `${a1}/${a2} ${ganhas(A, lista)}`);
        check("o saque comum fica intacto", saque() === cheio);
        caixa().clearAll();
        const b1 = abreBauDePremio(B, q);
        check("baú já saqueado ainda vale; sem arma na mão olha a mochila", b1 === "habilidade" && ganhas(B, lista).length === 1 && SKILLS[ganhas(B, lista)[0]].weapon === "sword", `${b1} ${ganhas(B, lista)}`);
        const outra = escolheNoBau(A, lista);
        check("sem repetir a que já tem", !!outra && !temConquista(A, outra), String(outra));
        getData(C).conquistas = [...lista];
        const c1 = premioDoBau(C, "simtudo" + system.currentTick, lista);
        check("tudo conquistado: só a compensação", c1 === "compensacao" && conta(C, "fendas:pena_celeste") === 3, c1);
      }
      try {
        world.tickingAreaManager.removeTickingArea(area + "_2");
      } catch {}
    }

    // ---- sorteio ----
    for (const p of [A, C]) (getData(p).conquistas = []), (getData(p).learned = []);
    const pode = new Set(sorteaveis());
    getData(A).conquistas = sorteaveis("cinza").slice(0, 10).concat(sorteaveis("pergaminho").slice(0, 10));
    const saiu = new Set<string>(), repetidas = new Set<string>();
    for (let i = 0; i < 4000; i++) {
      const it = randomRareReward(rng(i * 7919 + 13), A);
      const id = ashSkill(it) ?? scrollSkill(it);
      if (!id) continue;
      saiu.add(id);
      if (temConquista(A, id)) repetidas.add(id);
    }
    for (let i = 0; i < 400; i++) for (const it of pergaminhos(rng(i + 1), 2, true, A)) saiu.add(scrollSkill(it)!);
    const proibidas = [...saiu].filter((id) => !pode.has(id));
    check("sorteio sem proibidas", saiu.size > 30 && !proibidas.length && cinzasPara(A).every((id) => pode.has(id)), `${saiu.size} diferentes, proibidas ${proibidas.length}`);
    check("sorteio prefere o que falta", !repetidas.size, String(repetidas.size));
  } catch (e) {
    fails++;
    log("ERRO [simpremios]", String(e), (e as Error).stack ?? "");
  } finally {
    CONQUISTA.ligada = antes;
  }
  for (const p of gente) {
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  }
  try {
    world.tickingAreaManager.removeTickingArea(area);
  } catch {}
  clearForceSites();
  log(`===== SIM (premios) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpremios") void run();
});
