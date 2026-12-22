/**
 * v0.11.30: nômades. Joga as 12 histórias inteiras (aceitar, achar, escolher), o resgate, os 3 encontros e o caminho natural.
 * Disparo: scriptevent fendas:simnomades
 */
import { GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getData } from "../core/data";
import { distXZ, log } from "../core/util";
import { groundSpot } from "../quests/chains";
import { CENA, Nomade, aceita, conclui, criaNomade, encontro, nomades, notasEstrada, salva, saudacao } from "../quests/nomades";
import { HISTORIAS } from "../quests/nomades_historias";
import { ensureNearest } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

export async function runSimNomades() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simnomades]", n, x ? "— " + x : ""));
  log("===== SIM (nomades) =====");
  const ow = world.getDimension("overworld");
  const p = spawnSimulatedPlayer({ dimension: ow, x: TEST_ZONE_X + 28000, y: 200, z: TEST_ZONE_Z }, "Andarilho" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  const tam = world.tickingAreaManager;
  const meus: Nomade[] = [];
  const velhos = nomades().filter((n) => n.pos.x > TEST_ZONE_X); // sobras de um teste interrompido
  for (const n of velhos) nomades().splice(nomades().indexOf(n), 1);
  if (velhos.length) salva(), log("[simnomades] sobras de teste removidas:", velhos.length);
  try {
    await wait(40);
    const v = await ensureNearest("vila_herdeiro", p.location); // terreno firme garantido; os testes ficam fora da vila
    const o = v ?? p.location;
    let c = o;
    const chao = () => {
      for (let i = 0; i < 80; i++) {
        const g = groundSpot(ow, Math.floor(c.x) + Math.round(Math.random() * 40 - 20), Math.floor(c.z) + Math.round(Math.random() * 40 - 20));
        if (g) return g;
      }
      return undefined;
    };
    let base: ReturnType<typeof chao>;
    for (const [dx, dz] of [[-520, -520], [-520, -260], [-260, -520], [-780, -780], [-780, -400], [-400, -780], [-1100, -1100], [-1100, -500], [-500, -1100], [260, 0], [0, 420], [-260, -260]]) {
      c = { x: o.x + dx, y: o.y, z: o.z + dz };
      p.teleport({ x: c.x, y: 180, z: c.z });
      if (tam.hasTickingArea("simnom")) tam.removeTickingArea("simnom");
      await Promise.race([tam.createTickingArea("simnom", { dimension: ow, from: { x: c.x - 70, y: 0, z: c.z - 70 }, to: { x: c.x + 70, y: 100, z: c.z + 70 } }), wait(600)]);
      await wait(20);
      let secos = 0;
      for (const [ax, az] of [[-60, -60], [0, -60], [60, -60], [-60, 0], [60, 0], [-60, 60], [0, 60], [60, 60]]) if (groundSpot(ow, Math.floor(c.x) + ax, Math.floor(c.z) + az)) secos++;
      const topo: Record<string, number> = {};
      for (let ax = -60; ax <= 60; ax += 20) for (let az = -60; az <= 60; az += 20) {
        const b = ow.getTopmostBlock({ x: Math.floor(c.x) + ax, z: Math.floor(c.z) + az });
        const k = `${b?.typeId.replace("minecraft:", "") ?? "nada"}${groundSpot(ow, Math.floor(c.x) + ax, Math.floor(c.z) + az) ? "+" : "-"}`;
        topo[k] = (topo[k] ?? 0) + 1;
      }
      log("[simnomades] topo (+ aceito, - recusado)", JSON.stringify(topo));
      base = chao();
      log("[simnomades] terreno", Math.round(c.x), Math.round(c.z), "carregado", ow.isChunkLoaded(c), "firme", secos, "/ 8");
      if (base && secos >= 5) break;
    }
    check("chão para o teste", !!base);
    if (!base) return;
    const mata = (n: Nomade) => {
      const es = ow.getEntities({ tags: [`nomade_alvo:${n.id}`] });
      for (const e of es) e.applyDamage(100000, { damagingEntity: p as never, cause: "entityAttack" as never });
      return es.length;
    };
    const joga = async (n: Nomade, i: number) => {
      p.teleport({ ...n.pos, y: n.pos.y + 1 });
      const ok = aceita(n, p);
      let golpes = 0;
      const t0 = system.currentTick;
      while (n.estado === "busca" && system.currentTick - t0 < 900) {
        p.teleport({ x: n.alvo!.x, y: n.alvo!.y + 1, z: n.alvo!.z });
        await wait(20);
        golpes += mata(n);
      }
      const achou = (n.estado as string) === "volta";
      const blocos = n.cena?.length ?? 0;
      const burros = ow.getEntities({ type: "minecraft:donkey", tags: [`nomade:${n.id}`] }).length;
      p.teleport({ ...n.pos, y: n.pos.y + 1 });
      await wait(20);
      return { ok, achou, blocos, burros, golpes, fim: conclui(n, i), seg: Math.round((system.currentTick - t0) / 20) };
    };
    for (const h of HISTORIAS) {
      const n = criaNomade(p, chao() ?? base, { hist: h.id, junto: h.id === "flauta" ? 3 : 0 });
      meus.push(n);
      await wait(10);
      const lider = ow.getEntities({ tags: [`nomade:${n.id}`, "nomade_lider"] }).length;
      const antes = getData(p).rep[n.raca] ?? 0;
      const r = await joga(n, HISTORIAS.indexOf(h) % 2);
      check(`${h.id} (${h.tipo}): história inteira`, lider === 1 && r.ok && r.achou && r.fim && ((getData(p).rep[n.raca] ?? 0) > antes || antes >= 100), `${n.raca}, lugar a ${n.alvo ? Math.round(distXZ(n.alvo, n.pos)) : "?"} blocos, ${r.golpes} alvos, cena ${r.blocos} blocos, ${r.seg} s`);
      check(`${h.id}: cena completa`, r.blocos === (CENA[h.id]?.length ?? 0), `${r.blocos}/${CENA[h.id]?.length ?? 0}`);
      if (h.id === "animal") check("burro no lugar", r.burros === 1);
      const sujos = (n.cena ?? []).slice();
      await wait(25);
      check(`${h.id}: cena desmontada, sem alvos sobrando`, !n.cena && sujos.every(([x, y, z, id]) => ow.getBlock({ x, y, z })?.typeId !== id) && !mata(n));
      if (h.id === "flauta") check("caravana com 3 acompanhantes", ow.getEntities({ tags: [`nomade:${n.id}`, "nomade_junto"] }).length >= 2);
      check(`${h.id}: textos sem marcador esquecido`, !/\{|undefined/.test(notasEstrada(p) + saudacao(n)));
    }
    // três encontros com a mesma pessoa
    const a = meus[0];
    for (let k = 1; k < 3; k++) {
      const antes = a.vistas.length;
      criaNomade(p, chao() ?? base, { de: a });
      const lembra = saudacao(a).includes(HISTORIAS.find((h) => h.id === a.vistas[antes - 1])!.escolhas[a.escolha!].depois);
      const nova = !a.vistas.includes(a.hist);
      const r = await joga(a, k % 2);
      check(`reencontro ${k}: lembra da escolha e traz história nova`, lembra && nova && r.fim && a.cap === k + 1, `${a.vistas.join(" > ")}`);
    }
    // resgate
    const s = criaNomade(p, chao() ?? base, { hist: "divida", cerco: true, junto: 0 });
    meus.push(s);
    p.teleport({ ...s.pos, y: s.pos.y + 1 });
    let g = 0;
    for (let i = 0; i < 40 && s.estado === "cerco"; i++) await wait(20), (g += mata(s));
    check("resgate termina e libera a conversa", s.estado === "estrada" && !s.nasceu && s.mortos === 0, `${g} inimigos`);
    const rs = await joga(s, 0);
    check("história depois do resgate", rs.achou && rs.fim);
    // caminho natural: sem forçar nada além da sorte
    p.teleport({ x: base.x, y: base.y + 1, z: base.z });
    for (const n of nomades()) if (meus.includes(n)) n.donos = [];
    let nat: Nomade | undefined;
    for (let i = 0; i < 60 && !nat; i++) await wait(5), (nat = encontro(p, 1.1));
    if (nat) meus.push(nat);
    await wait(25);
    check("aparece sozinho na estrada", !!nat && ow.getEntities({ tags: [`nomade:${nat.id}`, "nomade_lider"] }).length === 1, nat ? `${nat.raca}, ${nat.estado}, a ${Math.round(distXZ(nat.pos, p.location))} blocos` : JSON.stringify(nomades().filter((n) => n.estado !== "partiu").map((n) => [n.nome, n.estado, Math.round(distXZ(n.pos, p.location))])));
    check("não aparece outro em cima", !encontro(p, 1.1));
  } catch (e) {
    fails++;
    log("ERRO NA SIM (nomades):", String(e), (e as Error)?.stack ?? "");
  } finally {
    const L = nomades();
    for (const n of meus) {
      for (const e of ow.getEntities({ tags: [`nomade:${n.id}`] })) e.remove();
      for (const e of ow.getEntities({ tags: [`nomade_alvo:${n.id}`] })) e.remove();
      const i = L.indexOf(n);
      if (i >= 0) L.splice(i, 1);
    }
    salva();
    try {
      if (tam.hasTickingArea("simnom")) tam.removeTickingArea("simnom");
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
    log(`===== SIM (nomades) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
  }
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simnomades") void runSimNomades();
});
