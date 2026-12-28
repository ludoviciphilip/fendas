/** Começo de jogo (0.15.20): Bruxo, penas do mundo comum e mira pelo olhar. scriptevent fendas:siminicio (SÓ no mundo de teste) */
import { Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { ORIGIN_EXTRA, canUse, migrate } from "../build/memory";
import { ABILITIES, eyeRay } from "../classes/abilities";
import { setClass } from "../combat/state";
import { getMarks } from "../combat/combat";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getRT, maxMp } from "../combat/state";
import { getData } from "../core/data";
import { log } from "../core/util";
import { FATUO } from "../magia/fatuo";
import { MOBS, spawnMob } from "../realm/mobs";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("inicio", "herdeiro", 10200, async (T) => {
    const { check, p, amigo, C } = T;
    const frente = () => T.olha({ x: C.x, y: C.y + 1.4, z: C.z + 12 });
    const pronto = async () => {
      T.limpa();
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, -12, -12);
      if (lockTarget(p)) toggleLock(p);
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:varinha_aprendiz", 1));
      await frente();
      await wait(6);
      Object.assign(getRT(p), { mp: maxMp(getData(p)), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0 });
    };
    type Alvo = { e: Entity; h: number };
    const poe = async (x: number, z: number): Promise<Alvo> => {
      const e = await T.alvo(x, z);
      return { e, h: T.vida(e) };
    };
    const mede = (...L: Alvo[]) => L.forEach((a) => (a.h = T.vida(a.e)));
    const perdeu = (a: Alvo) => a.h - T.vida(a.e);

    // ---- Maldição em área ----
    await pronto();
    const a = await poe(0, 8), b = await poe(2.5, 9), c = await poe(0, 15);
    await frente();
    mede(a, b, c);
    // golpes no alvo: um golpe avulso no fim já reprovou a rodada sem dizer de quem era
    const golpes: string[] = [];
    let ultimaMagia = 0;
    // o alvo às vezes cai no fim (28/12): anota quando sai do lugar e quem está perto dele
    const onde = { ...a.e.location };
    const rota: string[] = [];
    const segue = system.runInterval(() => {
      if (!a.e.isValid || rota.length > 24) return;
      const l = a.e.location;
      if (Math.hypot(l.x - onde.x, l.z - onde.z) < 0.6 && Math.abs(l.y - onde.y) < 0.4) return;
      const perto = a.e.dimension.getEntities({ location: l, maxDistance: 5 }).filter((e) => e.id !== a.e.id).map((e) => e.typeId.split(":")[1]);
      const piso = a.e.dimension.getBlock({ x: l.x, y: C.y - 1, z: l.z })?.typeId ?? "?";
      rota.push(`${system.currentTick} ${(l.x - C.x).toFixed(1)},${(l.y - C.y).toFixed(1)},${(l.z - C.z).toFixed(1)} piso ${piso} perto ${perto.join("+") || "-"}`);
    }, 2);
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id !== a.e.id) return;
      const q = ev.damageSource;
      if (q.cause === "magic") ultimaMagia = system.currentTick;
      golpes.push(`${system.currentTick}:${ev.damage.toFixed(2)} ${q.cause} ${q.damagingEntity?.typeId ?? "-"} ${q.damagingProjectile?.typeId ?? "-"}`);
    });
    check("maldição: lança", !!ABILITIES.get("maldicao")!.cast(p));
    await wait(2);
    check("maldição: marca quem está perto e poupa longe", [a, b, c].map((x) => getMarks(x.e).cursedUntil > system.currentTick).join() === "true,true,false", [a, b, c].map((x) => `${getMarks(x.e).cursedUntil > system.currentTick} a ${(x.e.location.z - C.z).toFixed(1)}`).join(", "));
    await wait(60);
    const cedo = perdeu(a);
    await wait(125);
    const total = perdeu(a), medido = system.currentTick;
    check("maldição: fere os dois ao longo do tempo", cedo > 0 && total > cedo * 1.8 && perdeu(b) > 0 && perdeu(c) === 0, `${cedo} ${total} ${perdeu(b)} ${perdeu(c)}`);
    await wait(30);
    world.afterEvents.entityHurt.unsubscribe(ouve);
    system.clearRun(segue);
    if (rota.length) log("[siminicio] ALVO SAIU DO LUGAR", rota.join(" | "));
    const andou = a.e.isValid ? Math.hypot(a.e.location.x - onde.x, a.e.location.z - onde.z) : 99;
    check("maldição: não empurra", andou < 1.2, `${andou.toFixed(2)} blocos em ${golpes.length} pulsos`);
    // só dano mágico é da Maldição: queda ou intruso aparece na lista, mas não é ela que não acabou
    check("maldição: acaba", ultimaMagia > 0 && ultimaMagia <= medido && getMarks(a.e).cursedUntil <= system.currentTick, `${perdeu(a)} golpes no alvo: ${golpes.join(" | ")}`);

    // inimigo do mod nasce sempre adulto
    await pronto();
    let bebes = 0;
    const NASCE = 160;
    for (let k = 0; k < NASCE; k++) {
      const e = spawnMob(p.dimension, k % 2 ? "sentinela" : "morto_ruina", { x: C.x, y: C.y, z: C.z + 8 }, { tag: "fendas_teste" })!;
      await wait(1);
      if (e.getComponent("minecraft:is_baby") || e.getAABB().extent.y < 0.7) bebes++;
      e.remove();
    }
    check("inimigo do mod nunca nasce filhote", bebes === 0, `${bebes}/${NASCE}`);

    // dois na mesma linha: vale o da frente, em qualquer ordem que o jogo devolva a lista
    let certos = 0, trocadas = 0;
    const quem: string[] = [];
    const VEZES = 10;
    for (let k = 0; k < VEZES; k++) {
      await pronto();
      const tras = k % 2 ? await poe(0, 15) : undefined; // nas ímpares, o de trás nasce primeiro
      const frentes = await poe(0, 8);
      const fundo = tras ?? (await poe(0, 15));
      await frente();
      await wait(4);
      const crua = p.getEntitiesFromViewDirection({ maxDistance: 16 }).map((h) => h.distance);
      if (crua.some((d, i) => i > 0 && d < crua[i - 1])) trocadas++;
      const t = eyeRay(p, 16);
      if (t?.id === frentes.e.id) certos++;
      else {
        // onde ele está, para onde o jogador olha e por quantos ticks a falha dura
        const cx = frentes.e.getAABB(), o = p.getHeadLocation(), v = p.getViewDirection(), l = frentes.e.location;
        const q = (cx.center.z - o.z) / v.z;
        const desvio = `${(o.x + v.x * q - cx.center.x).toFixed(2)},${(o.y + v.y * q - cx.center.y).toFixed(2)}`;
        const depois: string[] = [];
        for (let n = 0; n < 8; n++) {
          await wait(2);
          depois.push(p.getEntitiesFromViewDirection({ maxDistance: 16 }).some((h) => h.entity.id === frentes.e.id) ? "s" : "n");
        }
        quem.push(`${k}: ${t?.id === fundo.e.id ? "o de trás" : t?.typeId ?? "ninguém"} [${crua.map((d) => d.toFixed(1)).join("/")}] frente em ${(l.x - C.x).toFixed(2)},${(l.y - C.y).toFixed(2)},${(l.z - C.z).toFixed(2)} caixa ${cx.extent.x.toFixed(2)}x${cx.extent.y.toFixed(2)} desvio ${desvio} depois ${depois.join("")}`);
      }
    }
    check("mira solta: dois em fila, escolhe o da frente", certos === VEZES, `${certos}/${VEZES}, lista fora de ordem ${trocadas}x ${quem.join("; ")}`);

    // ---- Fogos-Fátuos ----
    await pronto();
    const f = [await poe(-3, 8), await poe(0, 9), await poe(3, 8)];
    await frente();
    mede(...f);
    const antes = T.vida(amigo.p);
    check("fátuos: lança", !!ABILITIES.get("fogo_fatuo")!.cast(p));
    await wait(FATUO.vida + FATUO.espera * 3);
    check("fátuos: cada um acha um inimigo", f.every((x) => perdeu(x) > 0), f.map(perdeu).join(" "));
    check("fátuos: poupam o amigo", T.vida(amigo.p) >= antes);
    await pronto();
    const so = await poe(0, 9);
    await frente();
    mede(so);
    const passos: number[] = [];
    ABILITIES.get("fogo_fatuo")!.cast(p);
    for (let i = 0; i < 80; i++) {
      await wait(1);
      const q = perdeu(so);
      if (q > (passos[passos.length - 1] ?? 0) + 0.01) passos.push(q);
    }
    check("fátuos: sozinho, leva os três", passos.length >= 3, passos.map((x) => x.toFixed(2)).join(" "));
    await pronto();
    check("fátuos: sem ninguém à frente não falha", !!ABILITIES.get("fogo_fatuo")!.cast(p));
    await wait(70);

    // ---- a origem ----
    setClass(p, "bruxo");
    const d = getData(p);
    d.learned = ["maldicao"];
    d.equip = ["maldicao"];
    migrate(p);
    check("Bruxo antigo recebe a segunda magia, uma vez só", (migrate(p), d.learned.join() === "maldicao,fogo_fatuo,veu_aprendiz" && d.equip.join() === "maldicao,fogo_fatuo,veu_aprendiz"), `${d.learned} / ${d.equip}`);
    check("a origem consegue usar as duas", !canUse(p, "maldicao").why && !canUse(p, ORIGIN_EXTRA.bruxo[0]).why, `${canUse(p, "maldicao").why} ${canUse(p, "fogo_fatuo").why}`);

    // ---- penas ----
    const MUNDO = ["bandido_raso", "bandido_arqueiro", "cultista_iniciado", "fanatico_adaga", "alcateia_sombra", "verme_dunas", "urso_musgo", "aranha_mata", "capitao_bandido", "cleriga_corrompida", "guardiao_gelo", "devorador_selva", "rei_sitiado"];
    const sem = MUNDO.filter((k) => !MOBS[k].drops?.some(([it, ch]) => it === "fendas:pena_celeste" && ch > 0));
    check("todo inimigo do mundo comum solta penas", !sem.length, sem.join());

    // ---- mira pelo olhar ----
    await pronto();
    const m1 = await poe(0, 8), m2 = await poe(6, 6);
    await T.olha(m1.e);
    if (!lockTarget(p)) toggleLock(p);
    check("mira: prende no da frente", lockTarget(p)?.id === m1.e.id);
    await wait(12);
    check("mira: olhando para ele, não pula", lockTarget(p)?.id === m1.e.id);
    await T.olha(m2.e);
    await wait(12);
    check("mira: virou para o outro, troca", lockTarget(p)?.id === m2.e.id);
    await T.olha({ x: C.x - 10, y: C.y + 1.4, z: C.z - 4 });
    await wait(12);
    check("mira: olhando para o vazio, fica no último", lockTarget(p)?.id === m2.e.id);
    if (lockTarget(p)) toggleLock(p);
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:siminicio") void run().catch((e) => log("ERRO [siminicio]", String(e), (e as Error).stack ?? ""));
});
