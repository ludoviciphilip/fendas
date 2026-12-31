/** Poderes dos Shadar-kai, e o palco comum das três raças. scriptevent fendas:simshadar */
import { BlockVolume, Entity, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { LookDuration, SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { capTeste } from "../boss/capitao";
import { castSelected } from "../classes/abilities";
import { getMarks } from "../combat/combat";
import { getRT, maxMp, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { shadarTeste } from "../races/poderes_shadar";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

export const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

export interface Boneco {
  p: Player;
  s: SimulatedPlayer;
}

/** plataforma longe de tudo, dois jogadores simulados, bonecos parados e a conta de acertos */
export async function palco(nome: string, raca: string, dx: number, corpo: (T: Awaited<ReturnType<typeof monta>>) => Promise<void>) {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", `[sim${nome}]`, n, x));
  const dim = world.getDimension("overworld");
  const C = { x: TEST_ZONE_X + dx + 0.5, y: 220, z: TEST_ZONE_Z + 500.5 };
  const X = Math.floor(C.x), Y = C.y, Z = Math.floor(C.z);
  const pausaAntes = capTeste.pausa;
  let parar = () => {};
  capTeste.pausa = true; // o Capitão aqui é só um chefe parado
  try {
    await withArea(dim, "sim" + nome, { x: X - 22, y: Y - 2, z: Z - 22 }, { x: X + 22, y: Y + 14, z: Z + 22 }, async () => {
      await wait(30);
      dim.fillBlocks(new BlockVolume({ x: X - 20, y: Y, z: Z - 20 }, { x: X + 20, y: Y + 12, z: Z + 20 }), "minecraft:air");
      dim.fillBlocks(new BlockVolume({ x: X - 20, y: Y - 1, z: Z - 20 }, { x: X + 20, y: Y - 1, z: Z + 20 }), "minecraft:stone");
      // de noite nascem monstros na plataforma e estragam a medida
      const varre = system.runInterval(() => {
        for (const e of dim.getEntities({ families: ["monster"], location: C, maxDistance: 60 })) if (!e.hasTag("fendas_teste") && !e.hasTag("fendas_missao") && !e.hasTag("fendas_boss_arena")) e.remove();
      }, 2);
      parar = () => system.clearRun(varre);
      await corpo(await monta(nome, raca, C, check));
    });
  } catch (x) {
    fails++;
    log(`ERRO [sim${nome}]`, String(x), (x as Error).stack ?? "");
  }
  capTeste.pausa = pausaAntes;
  parar();
  try {
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: C, maxDistance: 80 })) e.remove();
    for (const q of world.getAllPlayers()) if (q.name.startsWith("Sim_")) (q as unknown as SimulatedPlayer).disconnect();
  } catch (x) {
    log(`[sim${nome}] limpeza falhou`, String(x));
  }
  log(`===== SIM (${nome}) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

async function monta(nome: string, raca: string, C: Vector3, check: (n: string, ok: boolean, x?: string) => void) {
  const dim = world.getDimension("overworld");
  const em = (x: number, z: number, y = 0) => ({ x: C.x + x, y: C.y + y, z: C.z + z });
  const cria = async (apelido: string, x: number, z: number): Promise<Boneco> => {
    const s = spawnSimulatedPlayer({ dimension: dim, ...em(x, z) }, `Sim_${apelido}${system.currentTick % 1000}`, GameMode.Survival);
    const p = s as unknown as Player;
    await wait(15);
    setClass(p, "guerreiro");
    const d = getData(p);
    d.race = raca;
    d.poderesLivres = true; // abilitiesFor só oferece o que liberado() aceita
    for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 20;
    return { p, s };
  };
  const eu = await cria("Um", 0, 0);
  const amigo = await cria("Dois", -10, -10);
  const { p, s } = eu;
  const mao = () => p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:emblema", 1));
  const cura = () => {
    for (const q of [p, amigo.p]) if (q.isValid && living(q)) health(q)!.resetToMaxValue();
  };
  const limpa = () => {
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: C, maxDistance: 60 })) e.remove();
    cura();
  };
  const alvo = async (x: number, z: number, chefe = false): Promise<Entity> => {
    const e = spawnMob(dim, chefe ? "capitao_bandido" : "sentinela", em(x, z), { tag: "fendas_teste", hpmul: 10 })!;
    if (!e.nameTag) e.nameTag = "Boneco"; // sem nome, o jogo pode recolher o bicho no meio do teste
    for (const k of ["head", "chest", "legs", "feet"]) e.runCommand(`replaceitem entity @s slot.armor.${k} 0 air`);
    e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
    e.addEffect("weakness", 4000, { amplifier: 10, showParticles: false });
    await wait(10);
    return e;
  };
  const vida = (e: Entity) => (e.isValid ? (health(e)?.currentValue ?? 0) : 0);
  const poe = async (q: Boneco, x: number, z: number) => {
    q.p.teleport(em(x, z), { keepVelocity: false });
    await wait(5);
  };
  const olha = async (alvoOuPonto: Entity | Vector3) => {
    const l = "location" in alvoOuPonto ? { ...alvoOuPonto.location, y: alvoOuPonto.location.y + 1 } : alvoOuPonto;
    s.lookAtLocation(l, LookDuration.Continuous);
    await wait(5);
  };
  /** solta o poder pelo caminho de verdade (custo, ritual e recarga) e diz o que foi cobrado */
  const usa = async (id: string, guardaRecarga = false) => {
    const d = getData(p), r = getRT(p);
    mao();
    d.abilSel = { ...(d.abilSel ?? {}), emblema: id };
    if (!guardaRecarga) r.cd.delete(id);
    Object.assign(r, { st: maxSt(d), mp: maxMp(d), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0 });
    const st = r.st, mp = r.mp;
    castSelected(p);
    const stGasto = st - r.st;
    await wait(10); // magia sai depois do ritual
    return { st: stGasto, mp: Math.max(0, mp - r.mp), cd: Math.max(0, (r.cd.get(id) ?? 0) - system.currentTick) };
  };
  const cobrou = (n: string, c: { st: number; mp: number; cd: number }, st: number, mp: number, cd: number) =>
    check(`${n}: cobra e entra em recarga`, Math.abs(c.st - st) < 1 && Math.abs(c.mp - mp) < 2 && c.cd > cd - 15 && c.cd <= cd, JSON.stringify(c));
  /** golpe de `de` em `em_`, com o intervalo entre golpes respeitado; devolve a vida perdida */
  const fere = async (em_: Entity, de: Entity, dano: number) => {
    await wait(12);
    health(em_)!.resetToMaxValue();
    const h = vida(em_);
    dealDamage(em_, dano, de, "entityAttack");
    await wait(1);
    return h - vida(em_);
  };
  /** quantas vezes `p` feriu o amigo enquanto `f` rodava */
  const ferido = async (f: () => Promise<void>) => {
    let n = 0;
    const h = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id === amigo.p.id && ev.damageSource.damagingEntity?.id === p.id) n++;
    });
    await f();
    world.afterEvents.entityHurt.unsubscribe(h);
    return n;
  };
  const renasce = async (q: Boneco, x: number, z: number) => {
    q.s.respawn();
    await wait(20);
    await poe(q, x, z);
    cura();
  };
  check(`preparo (${nome})`, p.isValid && amigo.p.isValid && living(p));
  return { check, dim, C, em, eu, amigo, p, s, alvo, limpa, cura, vida, poe, olha, usa, cobrou, fere, ferido, renasce };
}

async function run() {
  await palco("shadar", "shadar", 4100, async (T) => {
    const { check, p, amigo, C } = T;
    const q = amigo.p;

    // ---- Duplo Desbotado ----
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, -2, 1);
    let e = await T.alvo(0, 3);
    let chefe = await T.alvo(3, 0, true);
    let c = await T.usa("duplo_desbotado");
    T.cobrou("duplo", c, 30, 0, 600);
    check("duplo: nasce onde você estava", shadarTeste.duplos.has(p.id));
    const onde = { ...shadarTeste.duplos.get(p.id)!.pos };
    await T.poe(T.eu, 0, -8);
    e.teleport(T.em(0, 4.5));
    const d0 = distXZ(e.location, onde);
    await wait(30);
    check("duplo: inimigo comum vai atrás dele", distXZ(e.location, onde) < d0 - 1, `${d0.toFixed(1)} -> ${distXZ(e.location, onde).toFixed(1)}`);
    check("duplo: golpe do enganado não chega no amigo", (await T.fere(q, e, 5)) === 0);
    check("duplo: chefe não se engana", (await T.fere(q, chefe, 5)) > 0);
    T.cura();
    const he = T.vida(e), hc = T.vida(chefe);
    chefe.teleport({ x: onde.x + 2, y: onde.y, z: onde.z });
    const n = await T.ferido(async () => void (await wait(90)));
    check("duplo: estoura e fere comum e chefe", !shadarTeste.duplos.has(p.id) && T.vida(e) < he && T.vida(chefe) < hc, `${he - T.vida(e)} / ${hc - T.vida(chefe)}`);
    check("duplo: o estouro não fere o amigo", n === 0);
    check("duplo: depois do fim o golpe volta a valer", (await T.fere(q, e, 5)) > 0);
    c = await T.usa("duplo_desbotado");
    c = await T.usa("duplo_desbotado", true);
    check("duplo: recarga segura o segundo uso", c.st === 0, JSON.stringify(c));
    await wait(130);

    // ---- Costurar a Sombra ----
    T.limpa();
    await T.poe(T.eu, 0, 0);
    e = await T.alvo(0, 6);
    await T.olha(e);
    c = await T.usa("costurar_sombra");
    T.cobrou("costurar", c, 0, 25, 400);
    const ancora = { ...e.location };
    e.teleport(T.em(3, 6));
    await wait(4);
    check("costurar: o comum não sai do lugar", distXZ(e.location, ancora) < 0.5, distXZ(e.location, ancora).toFixed(2));
    check("costurar: fica exposto ao grupo", getMarks(e).markedUntil > system.currentTick);
    await wait(90);
    e.teleport(T.em(3, 6));
    await wait(4);
    check("costurar: solta e limpa no fim", !shadarTeste.costuras.size && distXZ(e.location, ancora) > 2);
    T.limpa();
    chefe = await T.alvo(0, 6, true);
    await T.olha(chefe);
    await T.usa("costurar_sombra");
    const antes = { ...chefe.location };
    chefe.teleport(T.em(3, 6));
    await wait(4);
    check("costurar: chefe não é preso, só atrasado", distXZ(chefe.location, antes) > 2 && !!chefe.getEffect("slowness") && !shadarTeste.costuras.size);

    // ---- Virar Sombra ----
    T.limpa();
    await T.poe(T.eu, 0, 0);
    e = await T.alvo(0, 2);
    c = await T.usa("virar_sombra");
    T.cobrou("virar sombra", c, 40, 0, 900);
    check("virar sombra: nada te fere", (await T.fere(p, e, 8)) === 0);
    check("virar sombra: você não fere", (await T.fere(e, p, 8)) === 0);
    await wait(70);
    check("virar sombra: acaba e tudo volta", !shadarTeste.sombras.size && (await T.fere(p, e, 8)) > 0 && (await T.fere(e, p, 8)) > 0);

    // ---- Mil Anos ----
    T.limpa();
    shadarTeste.feridas.clear();
    e = await T.alvo(0, 4);
    chefe = await T.alvo(4, 0, true);
    await T.poe(amigo, -3, 0);
    shadarTeste.feridas.clear(); // o boneco pode ter acertado sozinho
    c = await T.usa("mil_anos");
    check("mil anos: sem ferida recente não gasta nada", c.st === 0 && c.cd === 0, JSON.stringify(c));
    const sofreu = await T.fere(p, e, 9);
    await wait(12);
    const mul = (x: Entity) => Number(x.getDynamicProperty("fendas:hpmul") ?? 1);
    await T.poe(T.eu, 0, 0); // o golpe empurrou você para mais de 8 blocos dele
    e.teleport(T.em(0, 4));
    chefe.teleport(T.em(4, 0));
    await wait(2);
    const h1 = T.vida(e), h2 = T.vida(chefe);
    const amigoFerido = await T.ferido(async () => void (c = await T.usa("mil_anos")));
    T.cobrou("mil anos", c, 40, 0, 4800);
    const comum = (h1 - T.vida(e)) * mul(e), grande = (h2 - T.vida(chefe)) * mul(chefe);
    check("mil anos: cobra dos inimigos à volta", sofreu > 0 && comum > 0, `sofreu ${sofreu.toFixed(1)}, comum ${comum.toFixed(1)}, vida ${h1} > ${T.vida(e)}, vivo ${living(e)}, a ${Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z).toFixed(1)}, y ${(e.location.y - p.location.y).toFixed(1)}`);
    check("mil anos: chefe paga menos, mas paga", grande > 0 && grande < comum, `chefe ${grande.toFixed(1)}`);
    check("mil anos: amigo fica de fora e a conta zera", amigoFerido === 0 && !shadarTeste.feridas.has(p.id));

    // ---- morte e saída limpam tudo ----
    const planta = async () => {
      T.limpa();
      await T.poe(T.eu, 0, 0);
      e = await T.alvo(0, 6);
      await T.olha(e);
      await T.usa("costurar_sombra");
      await T.usa("duplo_desbotado");
      await T.usa("virar_sombra");
    };
    const vazio = () => !shadarTeste.duplos.size && !shadarTeste.costuras.size && !shadarTeste.sombras.size;
    await planta();
    check("limpeza: havia o que limpar", shadarTeste.duplos.size === 1 && shadarTeste.costuras.size === 1 && shadarTeste.sombras.size === 1);
    p.kill();
    await wait(5);
    check("limpeza: morte apaga tudo", vazio());
    await T.renasce(T.eu, 0, 0);
    await planta();
    T.s.disconnect();
    await wait(10);
    check("limpeza: saída apaga tudo", vazio());
    log("[simshadar] fim", C.x, C.z);
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simshadar") void run();
});
