/** Os lugares de combate da 0.16.19 nas construções de verdade: onde quem chega nasce, se há caminho até o jogador, se nada os
 *  apaga e se o prêmio sai. E o do lugar B contra um escudo erguido, pela IA do próprio inimigo.
 *  scriptevent fendas:simguardadaslugar (SÓ no mundo de teste). */
import { Dimension, Entity, EntityHurtBeforeEvent, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { LookDuration, SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { estadoDe } from "../combat/guarda";
import { getRT, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { health, living, log } from "../core/util";
import { FOICE, LUA_ID, MISSAO, ONDAS_A, ONDAS_C, PASSO, PEDRA, PORTAO_ID, REGRA, TAG_LUTA, combates, jaGanhou, pontosLivres, responde, teste } from "../quests/guardadas";
import { chainState, passoAdiante, startChain } from "../quests/chains";
import { PISTAS_MUNDO, ancora, garante, le } from "../quests/pistas_mundo";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { ESTRUTURAS } from "../world/castles";
import { clearForceSites, forceGenerateStructure } from "../world/placement";
import { VILA_LAYOUTS } from "../world/vila_layouts";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function ate(cond: () => boolean, max: number): Promise<boolean> {
  for (let i = 0; i < max && !cond(); i += 2) await wait(2);
  return cond();
}
const p1 = (v: Vector3) => `${v.x.toFixed(1)},${v.y.toFixed(1)},${v.z.toFixed(1)}`;
const dist = (a: Vector3, b: Vector3) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
/** 20 s, antes do puxão de 30 s */
const JANELA = 400;

let rodando = false;
async function run() {
  if (rodando) return;
  rodando = true;
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simguardadaslugar]", n, x ? "— " + x : ""));
  const nota = (...x: unknown[]) => log("[simguardadaslugar]", ...x);
  const dim = world.getDimension("overworld");
  const horaAntes = world.getTimeOfDay();
  const gente: Player[] = [];
  const rondas: number[] = [];
  /** quem já acertou o boneco */
  const acertou = new Set<string>();
  const escuta = world.beforeEvents.entityHurt.subscribe((ev: EntityHurtBeforeEvent) => {
    const de = ev.damageSource.damagingEntity;
    if (de && ev.hurtEntity.typeId === "minecraft:player") acertou.add(de.id);
  });
  /** onde o boneco fica enquanto se mede */
  let posto: { p: Player; em: Vector3 } | undefined;
  const lutando = () => dim.getEntities({ tags: [TAG_LUTA] }).filter((e) => living(e));
  const n = (p: Player, id: string) => {
    const inv = p.getComponent("minecraft:inventory")!.container!;
    let q = 0;
    for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === id) q += inv.getItem(i)!.amount;
    return q;
  };
  const novo = async (nome: string, em: Vector3) => {
    const p = spawnSimulatedPlayer({ dimension: dim, x: em.x, y: em.y, z: em.z }, nome + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
    gente.push(p);
    await wait(20);
    p.addEffect("resistance", 20000, { amplifier: 2, showParticles: false });
    p.getComponent("minecraft:inventory")!.container!.clearAll();
    const d = getData(p);
    Object.assign(d, { pistas: [], pistasNovas: [] });
    delete d.chains;
    delete d.guardadas;
    delete d.entregas;
    return p;
  };
  const sai = (p: Player) => {
    posto = undefined;
    try {
      if (p.isValid) (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  };

  /** o pé e a cabeça fora de bloco cheio (meio bloco embaixo não conta) */
  const solto = (v: Vector3) =>
    [0.6, 1.5].every((h) => {
      const b = dim.getBlock({ x: Math.floor(v.x), y: Math.floor(v.y + h), z: Math.floor(v.z) });
      return !!b && (b.isAir || b.isLiquid || /light_block|luz_|carpet|short_grass|fern|vine|torch|lantern|candle|web|petals|snow_layer|fendas:(bilhete|marca)/.test(b.typeId));
    });

  /** mede uma onda já de pé: nascimento, 20 s com o boneco parado, e depois a derruba */
  const onda = async (rot: string, p: Player, quantos: number) => {
    const bando = lutando();
    const inicio = p.location;
    acertou.clear();
    check(`${rot}: todos nasceram`, bando.length === quantos, `${bando.length}/${quantos}`);
    const m = bando.map((e) => ({ e, nome: e.typeId.replace("fendas:", ""), d0: dist(e.location, inicio), min: dist(e.location, inicio), em: { ...e.location } }));
    for (const q of m) nota(`${rot}: ${q.nome} nasceu em ${p1(q.em)}, a ${q.d0.toFixed(1)} do boneco (${p1(inicio)})`);
    const confere = (quando: string) => {
      const vivos = m.filter((q) => q.e.isValid);
      check(`${rot}: ${quando}, ninguém dentro de bloco`, vivos.every((q) => solto(q.e.location)), vivos.filter((q) => !solto(q.e.location)).map((q) => `${q.nome} ${p1(q.e.location)}`).join(" | "));
      check(`${rot}: ${quando}, no piso do jogador (até 3 de altura, fora do telhado)`, vivos.every((q) => Math.abs(q.e.location.y - inicio.y) <= 3), vivos.map((q) => (q.e.location.y - inicio.y).toFixed(1)).join(" "));
    };
    confere("ao nascer");
    for (let t = 0; t < JANELA; t += 2) {
      await wait(2);
      for (const q of m) if (q.e.isValid) q.min = Math.min(q.min, dist(q.e.location, p.location));
    }
    for (const q of m) {
      // quem já nasce a menos de 4 precisa encostar ou acertar, senão a medida não diz nada
      const limite = q.d0 <= 4 ? 2.5 : 4;
      check(`${rot}: ${q.nome} tem caminho`, acertou.has(q.e.id) || q.min <= limite, `mínimo ${q.min.toFixed(1)}, acertou ${acertou.has(q.e.id)}, fim ${q.e.isValid ? p1(q.e.location) : "sumiu"}`);
    }
    check(`${rot}: continuam lá depois de 20 s`, m.every((q) => q.e.isValid && living(q.e)), `${m.filter((q) => q.e.isValid && living(q.e)).length}/${m.length}`);
    confere("depois de 20 s");
    check(`${rot}: o boneco continua de pé`, living(p));
    for (const e of lutando()) e.kill();
  };

  const combate = async (rot: string, p: Player, ondas: { length: number }[]) => {
    for (let i = 0; i < ondas.length; i++) {
      if (!(await ate(() => lutando().length > 0, 100))) return check(`${rot}, onda ${i + 1}: apareceu`, false);
      await onda(`${rot}, onda ${i + 1}`, p, ondas[i].length);
    }
    check(`${rot}: derrotadas as ondas, o combate termina`, await ate(() => !combates.size, 100), String(combates.size));
    await wait(10);
  };

  let X = TEST_ZONE_X + 14000;
  /** gera a construção num ponto seco e mantém a área carregada enquanto se testa */
  const obra = async (rot: string, arte: string, tipo: string, corre: (center: Vector3) => Promise<void>) => {
    const F = VILA_LAYOUTS[arte].footprint;
    let alvo: { x: number; z: number } | undefined;
    for (let k = 0; k < 14 && !alvo; k++) {
      const q = { x: (X += 240), z: TEST_ZONE_Z + 8200 };
      await withArea(dim, "simguardl_p", { x: q.x - F, y: 60, z: q.z - F }, { x: q.x + F, y: 70, z: q.z + F }, async () => {
        await wait(10);
        if ([[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]].every(([a, b]) => {
          const t = dim.getTopmostBlock({ x: q.x + a * F, z: q.z + b * F });
          return !!t && !/water|kelp|seagrass|ice/.test(t.typeId) && t.y > 60;
        })) alvo = q;
      });
    }
    const c = alvo && (await forceGenerateStructure(tipo, { ...alvo, y: 80 }));
    check(`${rot}: construção gerada`, !!c, c ? p1(c) : "");
    if (!c) return;
    await withArea(dim, "simguardl", { x: c.x - 66, y: c.y - 40, z: c.z - 66 }, { x: c.x + 66, y: c.y + 70, z: c.z + 66 }, async () => {
      // os monstros da própria obra não entram na medida
      const limpa = system.runInterval(() => {
        for (const e of dim.getEntities({ location: c, maxDistance: 90 }))
          if (!e.hasTag(TAG_LUTA) && e.typeId !== "minecraft:player" && e.typeId !== "fendas:npc" && (e.hasTag("fendas_mob") || e.matches({ families: ["monster"] }))) e.remove();
      }, 20);
      try {
        await wait(120);
        await corre(c);
      } finally {
        system.clearRun(limpa);
        posto = undefined;
        combates.clear();
        for (const e of dim.getEntities({ location: c, maxDistance: 90 })) if (e.typeId !== "minecraft:player" && (e.hasTag(TAG_LUTA) || e.hasTag("fendas_guardada_npc"))) e.remove();
      }
    });
  };

  try {
    log("----- sim guardadaslugar começou -----");
    clearForceSites();
    teste.semPuxao = true;
    rondas.push(system.runInterval(() => {
      for (const p of gente) if (p.isValid && living(p)) health(p)!.resetToMaxValue();
      // o boneco não é empurrado para longe do posto
      if (posto?.p.isValid && living(posto.p) && dist(posto.p.location, posto.em) > 0.4) posto.p.teleport(posto.em);
    }, 2));
    /** um lugar de pé a um ou dois blocos da pista */
    const aoLado = (pos: Vector3) =>
      pontosLivres(dim, pos)
        .filter((v) => Math.hypot(v.x - pos.x - 0.5, v.z - pos.z - 0.5) <= 2.3)
        .sort((a, b) => Math.abs(a.y - pos.y) - Math.abs(b.y - pos.y))[0];
    /** de onde quer que se chame, há lugar para todos */
    const todoCanto = (rot: string, cantos: Vector3[], quantos: number) => {
      const ruins = cantos.filter((v) => pontosLivres(dim, v).length < quantos);
      check(`${rot}: de qualquer canto há chão para a onda`, cantos.length > 0 && !ruins.length, `${cantos.length} cantos, ruins: ${ruins.slice(0, 5).map(p1).join(" | ")}`);
    };

    // ================= lugar A =================
    await obra("lugar A", "abadia", "abadia_alagada", async (c) => {
      const q = PISTAS_MUNDO.find((v) => v.id === PEDRA)!;
      const pos = garante(dim, q, c);
      const ao = pos && aoLado(pos);
      check("lugar A: pista posta, com chão ao lado", !!ao, pos ? p1(pos) : "");
      if (!pos || !ao) return;
      const p = await novo("LugarA", ao);
      posto = { p, em: ao };
      todoCanto("lugar A", [ao, ...pontosLivres(dim, pos)], ONDAS_A[0].length);
      startChain(p, MISSAO);
      passoAdiante(p, MISSAO);
      world.setTimeOfDay(14000);
      for (let i = 0; i < REGRA.toques; i++) {
        le(p, pos);
        if (i < REGRA.toques - 1) await wait(REGRA.eco + 10);
      }
      check("lugar A: o combate começa", combates.size === 1);
      await combate("lugar A", p, ONDAS_A);
      check("lugar A: o passo chega", chainState(p, MISSAO)?.step === PASSO.fim, String(chainState(p, MISSAO)?.step));
      await responde(p, async () => 0);
      check("lugar A: o prêmio chega", n(p, FOICE) === 1, String(n(p, FOICE)));
      sai(p);
    });

    // ================= lugar C =================
    const tipoC = Object.entries(ESTRUTURAS).find(([, E]) => E.arte === "torre_mago")![0];
    await obra("lugar C", "torre_mago", tipoC, async (c) => {
      const q = PISTAS_MUNDO.find((v) => v.id === "marca_lua")!;
      const a = ancora(q, c)!;
      const pos = garante(dim, q, c);
      const ao = pos && aoLado(pos);
      check("lugar C: pista posta, com chão ao lado", !!ao, pos ? p1(pos) : "");
      if (!pos || !ao) return;
      const p = await novo("LugarC", ao);
      posto = { p, em: ao };
      // os cantos de onde o lugar aceita a chamada (até 7 do ponto, 3 de altura)
      todoCanto("lugar C", [ao, ...pontosLivres(dim, ao).filter((v) => Math.hypot(v.x - a.x, v.z - a.z) <= 7 && Math.abs(v.y - a.y) <= 3)], ONDAS_C[0].length);
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:escudo_madeira", 1));
      teste.fase = 2;
      world.setTimeOfDay(14000);
      await wait(20);
      p.isSneaking = true;
      check("lugar C: o combate começa", await ate(() => combates.size === 1, 300), `${p1(p.location)}, ponto ${p1(a)}`);
      p.isSneaking = false;
      if (combates.size) await combate("lugar C", p, ONDAS_C);
      check("lugar C: o prêmio chega", n(p, LUA_ID) === 1, String(n(p, LUA_ID)));
      sai(p);
    });

    // ================= lugar B: golpes de verdade =================
    const [BX, BY, BZ] = [TEST_ZONE_X + 13000, 180, TEST_ZONE_Z + 8200];
    await withArea(dim, "simguardl_b", { x: BX - 20, y: BY - 2, z: BZ - 20 }, { x: BX + 20, y: BY + 8, z: BZ + 20 }, async () => {
      await wait(20);
      dim.runCommand(`fill ${BX - 16} ${BY - 1} ${BZ - 16} ${BX + 16} ${BY - 1} ${BZ + 16} stone`);
      dim.runCommand(`fill ${BX - 16} ${BY} ${BZ - 16} ${BX + 16} ${BY + 5} ${BZ + 16} air`);
      world.setTimeOfDay(6000);
      const em = { x: BX + 0.5, y: BY, z: BZ + 0.5 };
      const p = await novo("LugarB", em);
      p.removeEffect("resistance"); // o golpe tem de chegar inteiro ao escudo
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:escudo_cavaleiro", 1));
      const e: Entity = spawnMob(dim, "carcereiro_diretor", { ...em, z: em.z + 6 }, { tag: "fendas_teste" })!;
      const golpes = () => Number(e.isValid ? (e.getDynamicProperty("fendas:guardada_golpes") ?? 0) : 0);
      const t0 = system.currentTick;
      const segura = system.runInterval(() => {
        if (!p.isValid || !e.isValid) return;
        // fôlego sempre cheio: aqui se mede o inimigo, não a resistência do boneco
        const r = getRT(p);
        r.st = maxSt(getData(p));
        r.exhaustedUntil = 0;
        estadoDe(p).quebradoAte = 0;
        (p as unknown as SimulatedPlayer).lookAtLocation({ x: e.location.x, y: e.location.y + 1.5, z: e.location.z }, LookDuration.Continuous);
        p.isSneaking = true;
      }, 2);
      let visto = 0;
      const chegou = await ate(() => {
        const g = golpes();
        if (g > visto) nota(`lugar B: golpe segurado ${(visto = g)} aos ${((system.currentTick - t0) / 20).toFixed(1)} s`);
        return g >= REGRA.golpes;
      }, 1800);
      check("lugar B: três golpes de verdade segurados", chegou, `${golpes()} em ${((system.currentTick - t0) / 20).toFixed(1)} s`);
      check("lugar B: nada antes de ele cair", !jaGanhou(p, PORTAO_ID));
      system.clearRun(segura);
      if (e.isValid) e.kill();
      await wait(20);
      check("lugar B: ele cai e o prêmio chega", jaGanhou(p, PORTAO_ID) && n(p, PORTAO_ID) === 1, String(n(p, PORTAO_ID)));
      if (e.isValid) e.remove();
      sai(p);
    });
  } catch (e) {
    fails++;
    log("ERRO [simguardadaslugar]", String(e), (e as Error)?.stack ?? "");
  }
  teste.fase = undefined;
  teste.semPuxao = false;
  world.beforeEvents.entityHurt.unsubscribe(escuta);
  rondas.forEach((r) => system.clearRun(r));
  gente.forEach(sai);
  clearForceSites();
  world.setTimeOfDay(horaAntes);
  rodando = false;
  log(`===== SIM (guardadaslugar) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simguardadaslugar") void run();
});
