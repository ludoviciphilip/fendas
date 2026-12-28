/** As 4 dungeons no motor: dá para ir A PÉ da porta até a arena do chefe, e o chefe aparece? scriptevent fendas:simmasmorras */
import { GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { living, log } from "../core/util";
import { awaitJob, withArea } from "../realm/arquipelago";
import { marcoPos } from "../world/castles";
import { THEMES, bossSiteNearXZ , plantas } from "../world/dungeons";
import { forceGenerateStructure } from "../world/placement";
import { MARCOS, VILA_LAYOUTS } from "../world/vila_layouts";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const PASSA = /air$|carpet|grass$|fern|bush|vine|luz_|torch|rail|snow_layer|pressure_plate|flower|orchid|mushroom$|web|lichen|roots$|sculk_vein/;

/** alcance a pé (sobe 1, cai até 3, escada de mão nos dois sentidos) */
function* anda(ini: Vector3, alvo: Vector3, raio: number, out: { ok: boolean; vistos: number; fundo: number; perto: number; ondeY: Vector3 }): Generator<void, void, void> {
  const dim = world.getDimension("overworld");
  const mem = new Map<string, number>(); // 0 sólido, 1 livre, 2 escada
  const tipo = (x: number, y: number, z: number): number => {
    const k = `${x},${y},${z}`;
    let v = mem.get(k);
    if (v === undefined) {
      const id = dim.getBlock({ x, y, z })?.typeId ?? "x";
      mem.set(k, (v = id === "minecraft:ladder" ? 2 : PASSA.test(id) ? 1 : 0));
    }
    return v;
  };
  const cabe = (x: number, y: number, z: number) => tipo(x, y, z) > 0 && tipo(x, y + 1, z) > 0;
  const visto = new Set<string>([`${ini.x},${ini.y},${ini.z}`]);
  const fila = [ini];
  for (let i = 0; i < fila.length && i < 60000; i++) {
    const p = fila[i];
    out.vistos = i;
    if (p.y < out.fundo) out.fundo = p.y;
    const d = Math.hypot(p.x - alvo.x, p.y - alvo.y, p.z - alvo.z);
    if (d < out.perto) (out.perto = d), (out.ondeY = p);
    if (d < 1.5) return void (out.ok = true);
    const prox: Vector3[] = [];
    if (tipo(p.x, p.y, p.z) === 2 || tipo(p.x, p.y - 1, p.z) === 2) {
      if (cabe(p.x, p.y + 1, p.z)) prox.push({ x: p.x, y: p.y + 1, z: p.z });
      if (cabe(p.x, p.y - 1, p.z)) prox.push({ x: p.x, y: p.y - 1, z: p.z });
    }
    for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const x = p.x + a, z = p.z + b;
      if (cabe(x, p.y, z)) {
        for (let q = 0; q <= 3; q++) {
          if (tipo(x, p.y - q, z) === 0) break;
          if (tipo(x, p.y - q, z) === 2 || tipo(x, p.y - q - 1, z) !== 1) {
            prox.push({ x, y: p.y - q, z });
            break;
          }
        }
      } else if (cabe(x, p.y + 1, z) && tipo(p.x, p.y + 2, p.z) > 0) prox.push({ x, y: p.y + 1, z });
    }
    for (const q of prox) {
      const k = `${q.x},${q.y},${q.z}`;
      if (visto.has(k) || Math.abs(q.x - ini.x) > raio || Math.abs(q.z - ini.z) > raio) continue;
      visto.add(k);
      fila.push(q);
    }
    if (i % 60 === 0) yield;
  }
}

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simmasmorras]", n, x ? "— " + x : ""));
  log("===== SIM (masmorras) =====");
  const dim = world.getDimension("overworld");
  let k = 0;
  for (const T of THEMES) {
    const arte = T.id.slice("dungeon_".length), F = VILA_LAYOUTS[arte].footprint, M = MARCOS[arte];
    let alvo: { x: number; z: number } | undefined;
    for (let t = 0; t < 14 && !alvo; t++) {
      const q = { x: TEST_ZONE_X + 9000 + k++ * 220, z: TEST_ZONE_Z + 5200 };
      await withArea(dim, "simmas_p", { x: q.x - F, y: 60, z: q.z - F }, { x: q.x + F, y: 70, z: q.z + F }, async () => {
        await wait(10);
        if ([[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]].every(([a, b]) => {
          const t = dim.getTopmostBlock({ x: q.x + a * F, z: q.z + b * F });
          return !!t && !/water|kelp|seagrass|ice/.test(t.typeId) && t.y > 60;
        })) alvo = q;
      });
    }
    const t0 = system.currentTick;
    const c = alvo && (await forceGenerateStructure(T.id, { ...alvo, y: 80 }));
    check(`${arte}: gerou`, !!c, c ? `${c.x},${c.y},${c.z} em ${Math.round((system.currentTick - t0) / 20)} s` : "sem terra firme");
    if (!c) continue;
    await withArea(dim, "simmas", { x: c.x - 66, y: c.y - 40, z: c.z - 66 }, { x: c.x + 66, y: c.y + 30, z: c.z + 66 }, async () => {
      await wait(60);
      const baus = M.chests.filter((m) => {
        const inv = dim.getBlock(marcoPos(c, m))?.getComponent("minecraft:inventory")?.container;
        return !!inv && inv.emptySlotsCount < inv.size;
      });
      check(`${arte}: baú escondido com itens`, baus.length === M.chests.length);
      const site = bossSiteNearXZ(c.x, c.z, 130); // o salão pode ficar a uns 85 blocos do centro em cada eixo
      const longe = site ?? bossSiteNearXZ(c.x, c.z, 400);
      check(`${arte}: chefe registrado`, site?.kind === T.miniboss, longe ? `${longe.kind} a ${Math.round(Math.hypot(longe.arena.x - c.x, longe.arena.z - c.z))} blocos (${longe.siteId})` : "nenhum por perto");
      if (!site) return;
      // planta comprida demais para a área carregada pelo teste: o caminho a pé fica para outra planta
      if (Math.max(Math.abs(site.arena.x - c.x), Math.abs(site.arena.z - c.z)) > 50) return log("AVISO [simmasmorras]", arte, "salão longe demais para medir o caminho nesta planta");
      const fl = (v: Vector3) => ({ x: Math.floor(v.x), y: Math.floor(v.y), z: Math.floor(v.z) });
      const land = marcoPos(c, M.landing!);
      const fora = marcoPos(c, { ...M.entrance, dz: M.entrance.dz - 2 });
      const novo = () => ({ ok: false, vistos: 0, fundo: 999, perto: 999, ondeY: fora });
      const a = novo(), b = novo(), v = novo();
      await awaitJob(anda(fora, land, 40, a));
      check(`${arte}: da porta ao patamar`, a.ok, `perto ${a.perto.toFixed(1)} @ ${JSON.stringify(a.ondeY)} de ${JSON.stringify(land)}`);
      await awaitJob(anda(land, fl(site.arena), 70, b));
      check(`${arte}: do patamar à arena do chefe`, b.ok, `perto ${b.perto.toFixed(1)}, ${b.vistos} células, desceu ${land.y - b.fundo}`);
      await awaitJob(anda(fl(site.arena), fora, 90, v));
      check(`${arte}: volta da arena para a rua`, v.ok, `perto ${v.perto.toFixed(1)}`);
      const bot = spawnSimulatedPlayer({ dimension: dim, ...site.arena }, "Andarilho" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
      let boss = 0;
      for (let t = 0; t < 8 && !boss; t++) {
        await wait(30);
        bot.teleport(site.arena, { dimension: dim });
        boss = dim.getEntities({ location: site.arena, maxDistance: site.radius + 6 }).filter((e) => living(e) && e.getTags().some((q) => q.startsWith("bossof_"))).length;
      }
      check(`${arte}: chefe aparece na arena`, boss === 1, String(boss));
      (bot as unknown as { disconnect(): void }).disconnect();
      const it = dim.getEntities({ type: "minecraft:item", location: c, maxDistance: F })
        .filter((e) => !/bone|arrow|rotten_flesh|string|gunpowder|spider_eye|bow$|soul_lantern$/.test((e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId ?? "")); // saque de monstro não é defeito da estrutura
      check(`${arte}: sem itens caídos`, !it.length, it.slice(0, 8).map((e) => `${(e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId}@${[e.location.x - c.x, e.location.y - c.y, e.location.z - c.z].map(Math.round).join("/")}`).join(", "));
      // de onde veio: os blocos em volta (até 4) e a sala mais próxima dizem se é obra nossa ou do mundo
      for (const e of it.slice(0, 4)) {
        const l = fl(e.location), conta = new Map<string, number>();
        for (let x = -4; x <= 4; x++) for (let y = -2; y <= 6; y++) for (let z = -4; z <= 4; z++) {
          const t = dim.getBlock({ x: l.x + x, y: l.y + y, z: l.z + z })?.typeId.replace("minecraft:", "") ?? "?";
          conta.set(t, (conta.get(t) ?? 0) + 1);
        }
        const salas = (plantas.get(site.siteId)?.salas ?? []).map((q) => `${q.x - Math.floor(c.x)}/${q.y - c.y}/${q.z - Math.floor(c.z)}`);
        log("ITEM [simmasmorras]", arte, JSON.stringify(l), [...conta].sort((m, n) => n[1] - m[1]).slice(0, 14).map(([t, n]) => `${t} ${n}`).join(", "), "| salas", salas.join(" "));
      }
      for (const e of it) e.remove(); // o teste repete o lugar: item antigo congela com a área e acusaria de novo
    });
  }
  log(`===== SIM (masmorras) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simmasmorras") run().catch((e) => log("===== SIM (masmorras) FALHOU", String(e)));
});
