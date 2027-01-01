/** Conquistas da 0.16.19 do começo ao fim: missão, combates, quedas, mochila cheia, caído, saída no meio, segundo jogador
 *  junto e nenhuma entrega em dobro. As construções e a colocação das pistas são da simpistas. scriptevent fendas:simguardadas */
import { BlockVolume, Entity, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { LookDuration, SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { GUARDADAS } from "../build/scaling";
import { getData } from "../core/data";
import { entregaPendentes } from "../core/entregas";
import { health, living, log } from "../core/util";
import { FOICE, LUA_ID, MISSAO, PASSO, PEDRA, PORTAO_ID, REGRA, TAG_LUTA, VOZES, combates, cuidaDoNpc, esperaALua, jaGanhou, premia, responde, segurou, teste } from "../quests/guardadas";
import { activeChainLines, chainState } from "../quests/chains";
import { PISTAS_MUNDO, le, marcaPista, soltaPista } from "../quests/pistas_mundo";
import { recomeca } from "../races/poderes";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function ate(cond: () => boolean, max: number): Promise<boolean> {
  for (let i = 0; i < max && !cond(); i += 2) await wait(2);
  return cond();
}

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simguardadas]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 2600, 180, TEST_ZONE_Z + 2300];
  const c: Vector3 = { x: X + 0.5, y: Y, z: Z + 0.5 };
  const gente: Player[] = [];
  const horaAntes = world.getTimeOfDay();
  const ronda: number[] = [];
  log("----- sim guardadas começou -----");
  const n = (p: Player, id: string) => {
    const inv = p.getComponent("minecraft:inventory")!.container!;
    let q = 0;
    for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === id) q += inv.getItem(i)!.amount;
    return q;
  };
  const passo = (p: Player) => {
    const s = chainState(p, MISSAO);
    return s ? (s.done ? 99 : s.step) : -1;
  };
  const cheia = (p: Player) => {
    const inv = p.getComponent("minecraft:inventory")!.container!;
    for (let i = 0; i < inv.size; i++) if (!inv.getItem(i)) inv.setItem(i, new ItemStack("minecraft:dirt", 64));
  };
  const lutando = () => dim.getEntities({ tags: [TAG_LUTA] }).filter((e) => living(e));
  const vence = async () => {
    await ate(() => {
      for (const e of lutando()) e.kill();
      return !combates.size;
    }, 300);
    await wait(10);
  };
  const solta: Vector3[] = [];
  try {
    await withArea(dim, "simguardadas", { x: X - 80, y: Y - 2, z: Z - 48 }, { x: X + 80, y: Y + 12, z: Z + 48 }, async () => {
      await wait(20);
      for (let x = X - 70; x < X + 70; x += 20) {
        dim.fillBlocks(new BlockVolume({ x, y: Y - 1, z: Z - 20 }, { x: x + 19, y: Y - 1, z: Z + 20 }), "minecraft:stone");
        dim.fillBlocks(new BlockVolume({ x, y: Y, z: Z - 20 }, { x: x + 19, y: Y + 6, z: Z + 20 }), "minecraft:air");
      }
      ronda.push(system.runInterval(() => {
        for (const m of dim.getEntities({ families: ["monster"], location: c, maxDistance: 90 })) if (!m.hasTag(TAG_LUTA) && !m.hasTag("fendas_teste")) m.remove();
        for (const p of gente) if (p.isValid && living(p)) health(p)!.resetToMaxValue();
      }, 2));
      const novo = async (nome: string, dx: number, dz: number) => {
        const p = spawnSimulatedPlayer({ dimension: dim, x: c.x + dx, y: Y, z: c.z + dz }, nome + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
        gente.push(p);
        await wait(25);
        p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
        p.getComponent("minecraft:inventory")!.container!.clearAll();
        return p;
      };
      const marca = (id: string, dx: number, dz: number) => {
        const q = PISTAS_MUNDO.find((v) => v.id === id)!;
        const pos = { x: X + dx, y: Y, z: Z + dz };
        dim.getBlock(pos)!.setType("fendas:" + q.forma);
        marcaPista(pos, q);
        solta.push(pos);
        return pos;
      };
      const A = await novo("Badaladas", 0, 0);
      const B = await novo("Companheira", 2, 1);
      const limpo = (p: Player) => {
        const d = getData(p);
        Object.assign(d, { pistas: [], pistasNovas: [] });
        delete d.chains;
        delete d.guardadas;
        delete d.entregas;
      };
      [A, B].forEach(limpo);

      check("as três saíram das guardadas", [FOICE, PORTAO_ID, LUA_ID].every((id) => !GUARDADAS.has(id)) && GUARDADAS.size === 3, String(GUARDADAS.size));

      // ---------------- missão ----------------
      const pedra = marca(PEDRA, 0, 3);
      le(A, pedra);
      check("a leitura abre a missão, e para quem está junto", passo(A) === PASSO.vozes && passo(B) === PASSO.vozes, `${passo(A)} ${passo(B)}`);
      check("o Diário mostra a missão", activeChainLines(A).some((l) => l.includes("O toque sem resposta")));
      let k = 0;
      for (const v of VOZES) {
        le(A, marca(v, -3 + 3 * k, -4));
        k++;
        await wait(45);
        check(`voz ${k}: conta para os dois`, k < VOZES.length ? chainState(A, MISSAO)!.have === k && chainState(B, MISSAO)!.have === k : passo(A) === PASSO.toque && passo(B) === PASSO.toque, `${passo(A)}/${chainState(A, MISSAO)!.have}`);
      }

      // ---------------- o toque ----------------
      const toque = async () => (le(A, pedra), await wait(REGRA.eco + 10));
      world.setTimeOfDay(6000);
      for (let i = 0; i < 3; i++) await toque();
      check("de dia nada acontece", !combates.size && passo(A) === PASSO.toque);
      world.setTimeOfDay(14000);
      for (let i = 0; i < 3; i++) (le(A, pedra), await wait(10));
      check("sem esperar o eco, nada acontece", !combates.size);
      await wait(REGRA.espera + 20);
      for (let i = 0; i < 3; i++) await toque();
      check("no tempo certo, começa", combates.size === 1 && passo(A) === PASSO.luta && passo(B) === PASSO.luta, `${combates.size} ${passo(A)} ${passo(B)}`);
      check("os adversários aparecem de fato", lutando().length === 3, String(lutando().length));

      // sozinho: sai de perto, o combate se desfaz e dá para chamar de novo
      A.teleport({ x: c.x + 60, y: Y, z: c.z });
      B.teleport({ x: c.x + 60, y: Y, z: c.z + 2 });
      await ate(() => !combates.size, REGRA.abandono + 60);
      await wait(20);
      check("abandonado, desfaz sem sobra e sem perder o passo", !combates.size && !lutando().length && passo(A) === PASSO.luta, `${lutando().length}`);
      A.teleport(c);
      B.teleport({ x: c.x + 2, y: Y, z: c.z + 1 });
      for (let i = 0; i < 3; i++) await toque();
      check("chamado outra vez", combates.size === 1);

      // um terceiro sai no meio
      const C = await novo("Passageiro", -2, 0);
      limpo(C);
      await wait(20);
      (C as unknown as { disconnect(): void }).disconnect();
      await vence();
      check("vencido: os dois passam ao fim", passo(A) === PASSO.fim && passo(B) === PASSO.fim, `${passo(A)} ${passo(B)}`);

      // ---------------- a resposta ----------------
      cuidaDoNpc(pedra);
      await wait(45);
      const npcs = () => dim.getEntities({ type: "fendas:npc", tags: ["fendas_guardada_npc"], location: c, maxDistance: 30 });
      check("quem espera a resposta aparece, um só", npcs().length === 1, String(npcs().length));
      await responde(A, async () => -1);
      check("fechar a conversa não avança", passo(A) === PASSO.fim && !jaGanhou(A, FOICE));
      cheia(A);
      await responde(A, async () => 0);
      check("mochila cheia: fica na fila", passo(A) === 99 && jaGanhou(A, FOICE) && n(A, FOICE) === 0 && !!getData(A).entregas?.includes("item:" + FOICE));
      A.getComponent("minecraft:inventory")!.container!.setItem(5, undefined);
      entregaPendentes(A);
      check("abriu vaga: chega uma", n(A, FOICE) === 1 && !getData(A).entregas, String(n(A, FOICE)));
      await responde(A, async () => 0);
      le(A, pedra);
      premia(A, FOICE);
      entregaPendentes(A);
      check("nada em dobro", n(A, FOICE) === 1 && !getData(A).entregas, String(n(A, FOICE)));
      await responde(B, async () => 1);
      check("a segunda pessoa recebe a dela", n(B, FOICE) === 1 && passo(B) === 99, String(n(B, FOICE)));
      cuidaDoNpc(pedra);
      await wait(45);
      check("depois das duas respostas, ninguém fica esperando", !npcs().length);

      // ---------------- o adversário da porta ----------------
      const adversario = () => {
        const e = spawnMob(dim, "carcereiro_diretor", { x: c.x, y: Y, z: c.z + 4 }, { tag: "fendas_teste" })!;
        e.addEffect("weakness", 2000, { amplifier: 250, showParticles: false });
        e.addEffect("slowness", 2000, { amplifier: 250, showParticles: false });
        return e;
      };
      let d: Entity = adversario();
      await wait(10);
      for (let i = 0; i < REGRA.golpes - 1; i++) (segurou(A, d), await wait(8));
      d.kill();
      await wait(10);
      check("sem segurar o bastante, não entrega", !jaGanhou(A, PORTAO_ID) && !jaGanhou(B, PORTAO_ID));
      d = adversario();
      await wait(10);
      // um golpe pelo escudo de verdade, o resto pelo gancho
      const sim = A as unknown as SimulatedPlayer;
      const eq = A.getComponent("minecraft:equippable")!;
      eq.setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:escudo_cavaleiro", 1));
      A.teleport(c);
      sim.lookAtLocation({ x: c.x, y: Y + 1.5, z: c.z + 4 }, LookDuration.Continuous);
      A.isSneaking = true;
      await wait(20);
      // com a resistência da sim o golpe chega zerado e o escudo nem é consultado
      A.removeEffect("resistance");
      A.applyDamage(4, { cause: "entityAttack" as never, damagingEntity: d });
      await wait(12);
      A.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
      A.isSneaking = false;
      check("o golpe segurado no escudo conta", Number(d.getDynamicProperty("fendas:guardada_golpes") ?? 0) === 1, String(d.getDynamicProperty("fendas:guardada_golpes")));
      for (let i = 1; i < REGRA.golpes; i++) (segurou(A, d), await wait(8));
      cheia(A);
      B.removeEffect("resistance");
      B.kill(); // caída quando o adversário cai
      await wait(5);
      check("a segunda pessoa está caída", !living(B));
      d.kill();
      await wait(10);
      check("os dois ganham: com a mochila cheia e caída, fica na fila", jaGanhou(A, PORTAO_ID) && jaGanhou(B, PORTAO_ID) && n(A, PORTAO_ID) === 0 && n(B, PORTAO_ID) === 0, `${jaGanhou(A, PORTAO_ID)} ${jaGanhou(B, PORTAO_ID)} ${n(A, PORTAO_ID)} ${n(B, PORTAO_ID)}`);
      (B as unknown as SimulatedPlayer).respawn();
      await wait(30);
      A.getComponent("minecraft:inventory")!.container!.setItem(6, undefined);
      entregaPendentes(A);
      entregaPendentes(B);
      check("levantou e abriu vaga: um para cada", n(A, PORTAO_ID) === 1 && n(B, PORTAO_ID) === 1, `${n(A, PORTAO_ID)} ${n(B, PORTAO_ID)}`);
      d = adversario();
      await wait(10);
      for (let i = 0; i < REGRA.golpes; i++) (segurou(A, d), await wait(8));
      d.kill();
      await wait(10);
      check("de novo não dá outro", n(A, PORTAO_ID) === 1 && n(B, PORTAO_ID) === 1 && !getData(A).entregas);

      // ---------------- o lugar da lua ----------------
      B.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
      for (const p of [A, B]) p.getComponent("minecraft:inventory")!.container!.clearAll();
      A.teleport(c);
      B.teleport({ x: c.x + 2, y: Y, z: c.z + 1 });
      const tenta = async () => {
        let r = "nada";
        A.isSneaking = true;
        for (let i = 0; i < REGRA.agachado / 10; i++) r = esperaALua(A, c);
        A.isSneaking = false;
        await wait(2);
        return r;
      };
      eq.setEquipment(EquipmentSlot.Offhand, undefined);
      teste.fase = 2;
      check("sem escudo, nada", (await tenta()) === "nada");
      eq.setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:escudo_madeira", 1));
      teste.fase = 0;
      check("com o céu errado, nada", (await tenta()) === "fora" && !combates.size);
      teste.fase = 6;
      world.setTimeOfDay(6000);
      check("de dia, nada", (await tenta()) === "fora" && !combates.size);
      world.setTimeOfDay(14000);
      check("na hora certa, começa", (await tenta()) === "desceu" && combates.size === 1);
      check("pedir de novo não duplica o combate", (await tenta()) === "nada" && combates.size === 1);
      await vence();
      check("vencido: um para cada", n(A, LUA_ID) === 1 && n(B, LUA_ID) === 1, `${n(A, LUA_ID)} ${n(B, LUA_ID)}`);
      check("quem já tem não chama de novo", (await tenta()) === "nada" && !combates.size);

      // sobra de um combate interrompido pelo servidor
      spawnMob(dim, "procissao_andarilho", { x: c.x + 5, y: Y, z: c.z }, { tag: TAG_LUTA });
      await wait(90);
      check("sobra de combate é varrida", !lutando().length, String(lutando().length));

      recomeca(A);
      check("trocar de povo zera a missão e não repete o prêmio", !chainState(A, MISSAO) && jaGanhou(A, FOICE) && !premia(A, FOICE));
      log("[simguardadas] vaga do fim:", passo(B));
    });
  } catch (e) {
    fails++;
    log("ERRO [simguardadas]", String(e), (e as Error)?.stack ?? "");
  }
  teste.fase = undefined;
  combates.clear();
  ronda.forEach((r) => system.clearRun(r));
  for (const q of solta) {
    try {
      soltaPista(q);
      dim.getBlock(q)?.setType("minecraft:air");
    } catch {}
  }
  for (const e of dim.getEntities({ location: c, maxDistance: 90 })) if (e.typeId !== "minecraft:player" && (e.hasTag(TAG_LUTA) || e.hasTag("fendas_teste") || e.hasTag("fendas_guardada_npc"))) e.remove();
  world.setTimeOfDay(horaAntes);
  for (const p of gente) {
    try {
      if (p.isValid) (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  }
  log(`===== SIM (guardadas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simguardadas") void run();
});
