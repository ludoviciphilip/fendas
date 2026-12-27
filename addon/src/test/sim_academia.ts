/** Academia de magia no motor: obra inteira, marcos livres, baús, moradores, luz, caminho a pé, retomada
 *  depois de reinício, guardas presos à ruína, zona pacífica e espaço da arena. scriptevent fendas:simacademia */
import { BlockVolume, Dimension, Vector3, system, world } from "@minecraft/server";
import { living, log } from "../core/util";
import { spawnMob } from "../realm/mobs";
import { withArea } from "../realm/arquipelago";
import { ACADEMIA_ID, MORADORES, TAG_ACADEMIA, TAG_GUARDA, areaPacifica, cuidaMoradores, naCaixa, pontoNoMundo, prendeGuardas } from "../world/academia";
import { ACADEMIA, type Caixa } from "../world/academia_dados";
import { clearForceSites, forceGenerateStructure, testaRetomada } from "../world/placement";
import { MARCOS, VILA_LAYOUTS } from "../world/vila_layouts";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";
import { acendeAcademia, blocosDeLuz, ondeFica, pecasDaAcademia } from "../world/academia_luz";
import { LUZ_PECAS } from "../world/academia_luz_dados";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const [W, H, D] = ACADEMIA.tamanho;
const PASSA = /:air$|luz_|carpet|short_grass|fern|allium|orchid|azalea|poppy|bluet|cornflower|candle|pressure_plate|button|ladder|vine/;
const NAO_PISA = /_fence$|_wall$|campfire/;

/** células alcançadas a pé a partir da entrada (degrau 1, queda até 3, 2 blocos de folga) */
function* andar(dim: Dimension, ini: Vector3, c: Vector3, alc: Map<string, Vector3>): Generator<void, void, void> {
  const tipos = new Map<string, string>();
  let lidos = 0;
  const tipo = (x: number, y: number, z: number) => {
    const k = `${x},${y},${z}`;
    let t = tipos.get(k);
    if (t === undefined) {
      try {
        t = dim.getBlock({ x, y, z })?.typeId ?? "?";
      } catch {
        t = "?";
      }
      tipos.set(k, t);
      lidos++;
    }
    return t;
  };
  const livre = (x: number, y: number, z: number) => PASSA.test(tipo(x, y, z));
  const emPe = (x: number, y: number, z: number) => {
    if (!livre(x, y, z) || !livre(x, y + 1, z)) return false;
    const chao = tipo(x, y - 1, z);
    return chao !== "?" && !PASSA.test(chao) && !NAO_PISA.test(chao);
  };
  const fila: Vector3[] = [ini];
  alc.set(`${ini.x},${ini.y},${ini.z}`, ini);
  let marca = 0;
  while (fila.length) {
    const p = fila.pop()!;
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const x = p.x + dx, z = p.z + dz;
      if (Math.abs(x - c.x) > W / 2 + 2 || Math.abs(z - c.z) > D / 2 + 2) continue;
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
    if (lidos - marca > 600) (marca = lidos), yield;
  }
}
const corre = (g: Generator<void, void, void>) =>
  new Promise<void>((resolve, reject) => {
    system.runJob(
      (function* () {
        try {
          yield* g;
          resolve();
        } catch (e) {
          reject(e);
        }
      })()
    );
  });

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simacademia]", n, x ? "— " + x : ""));
  log("===== SIM (academia) =====");
  const dim = world.getDimension("overworld");
  const F = VILA_LAYOUTS.academia.footprint;
  // forceGenerateStructure ignora bioma: procura terra firme antes
  let alvo: { x: number; z: number } | undefined;
  for (let t = 0; t < 16 && !alvo; t++) {
    const q = { x: TEST_ZONE_X + 14000 + t * 320, z: TEST_ZONE_Z + 6000 };
    await withArea(dim, "simacad_p", { x: q.x - F, y: 60, z: q.z - F }, { x: q.x + F, y: 70, z: q.z + F }, async () => {
      await wait(10);
      const ys = [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1]].map(([a, b]) => {
        const top = dim.getTopmostBlock({ x: q.x + a * 40, z: q.z + b * 40 });
        return top && !/water|kelp|seagrass|ice/.test(top.typeId) && top.y > 60 && top.y < 200 ? top.y : NaN;
      });
      if (ys.every((y) => !Number.isNaN(y)) && Math.max(...ys) - Math.min(...ys) < 24) alvo = q;
    });
  }
  check("achou terra firme", !!alvo, JSON.stringify(alvo));
  if (!alvo) return log(`===== SIM (academia) FALHOU (${fails}) =====`);
  let t0 = system.currentTick;
  const c = await forceGenerateStructure(ACADEMIA_ID, { ...alvo, y: 80 });
  check("gerou", !!c, c ? `${c.x},${c.y},${c.z} em ${system.currentTick - t0} ticks (${((system.currentTick - t0) / 20).toFixed(1)} s)` : "");
  if (!c) return log(`===== SIM (academia) FALHOU (${fails}) =====`);
  const base = { x: Math.floor(c.x), y: Math.round(c.y) - 1, z: Math.floor(c.z) };
  const sitio = { key: `${Math.round(c.x)}_${Math.round(c.z)}`, center: c };
  const M = MARCOS.academia;
  const de = { x: base.x - W / 2 - 4, y: base.y, z: base.z - D / 2 - 4 }, ate = { x: base.x + W / 2 + 4, y: base.y + H, z: base.z + D / 2 + 4 };
  const tipo = (p: Vector3) => dim.getBlock(p)?.typeId ?? "?";
  const celulas = (cx: Caixa) => {
    const out: Vector3[] = [];
    for (let x = cx.x0; x <= cx.x1; x++) for (let y = cx.y0; y <= cx.y1; y++) for (let z = cx.z0; z <= cx.z1; z++) out.push({ x: base.x + x, y: base.y + y, z: base.z + z });
    return out;
  };
  const moradores = () => dim.getEntities({ tags: [TAG_ACADEMIA], location: c, maxDistance: 100 }).filter((e) => e.typeId === "fendas:npc");
  const guardas = () => dim.getEntities({ tags: [TAG_GUARDA], location: c, maxDistance: 100 }).filter(living);

    // ---- luz da Academia (0.15.32): blocos no lugar, reflexos sobre piso, pontos no ar e teto de partículas ----
    const confereLuz = (fase: string) => {
      acendeAcademia(dim, sitio);
      const blocos = blocosDeLuz(c);
      const apagados = blocos.filter((p) => !tipo(p).startsWith("fendas:luz_"));
      check(`${fase}: blocos de luz novos no lugar`, !apagados.length, `${blocos.length - apagados.length}/${blocos.length} ${apagados.slice(0, 3).map((p) => `${tipo(p)}@${p.x},${p.y},${p.z}`).join(" ")}`);
      const semPiso: string[] = [], tapados: string[] = [];
      for (const q of LUZ_PECAS) {
        const em = ondeFica(c, q);
        if (q.chao) {
          const y = Math.floor(em.y);
          for (let x = Math.floor(em.x - q.vars.rx + 0.01); x <= Math.floor(em.x + q.vars.rx - 0.01); x++)
            for (let z = Math.floor(em.z - q.vars.rz + 0.01); z <= Math.floor(em.z + q.vars.rz - 0.01); z++) {
              const chao = tipo({ x, y: y - 1, z }), cima = tipo({ x, y, z });
              if (PASSA.test(chao) || NAO_PISA.test(chao) || !PASSA.test(cima)) semPiso.push(`${q.nome}:${chao}/${cima}`);
            }
        } else if (!q.aro) {
          const p = { x: Math.floor(em.x), y: Math.floor(em.y), z: Math.floor(em.z) };
          if (!/:air$|luz_/.test(tipo(p))) tapados.push(`${q.nome}:${tipo(p)}`);
        }
      }
      check(`${fase}: reflexos sobre piso`, !semPiso.length, `${semPiso.length} ${semPiso.slice(0, 4).join(" ")}`);
      check(`${fase}: pontos de luz no ar`, !tapados.length, tapados.join(" "));
    };
    const confereTeto = () => {
      let maior = 0, onde = "";
      for (let dx = -110; dx <= 110; dx += 5)
        for (let dz = -110; dz <= 110; dz += 5)
          for (const dy of [2, ACADEMIA.piso + 2, ACADEMIA.centroObservatorio.dy + 1]) {
            const loc = { x: base.x + dx + 0.5, y: base.y + dy, z: base.z + dz + 0.5 };
            const n = pecasDaAcademia(c, loc).length * 2;
            if (n > maior) (maior = n), (onde = `${dx},${dy},${dz}`);
          }
      check("no máximo 24 partículas vivas da luz por jogador", maior <= 24 && maior > 0, `${maior} em ${onde}`);
      const nomes = (loc: Vector3) => pecasDaAcademia(c, loc).map((q) => q.q.nome);
      const longe = nomes({ x: base.x, y: base.y + 60, z: base.z - 150 });
      check("de longe: cúpula, anel e estufa", ["cupula_halo", "cupula_coluna", "anel_aro", "estufa_tubo", "estufa_tubo_alto", "estufa_ponta0"].every((n) => longe.includes(n)), longe.join(","));
      const salao = pontoNoMundo(c, ACADEMIA.centroObservatorio);
      const dentro = nomes({ x: salao.x + 2, y: salao.y, z: salao.z });
      check("no observatório: três feixes e o luar no chão", ["salao_feixe0", "salao_feixe1", "salao_feixe2", "salao_luar"].every((n) => dentro.includes(n)), dentro.join(","));
      const ponte = nomes(ondeFica(c, LUZ_PECAS.find((q) => q.nome === "ponte_pe1")!));
      check("na ponte: as três poças ao pé das lanternas", ["ponte_pe0", "ponte_pe1", "ponte_pe2"].every((n) => ponte.includes(n)), ponte.join(","));
      check("nada quando longe", !pecasDaAcademia(c, { x: c.x + 400, y: c.y + 20, z: c.z }).length);
    };

    const confere = async (fase: string) => {
    cuidaMoradores(dim, sitio);
    await wait(10);
    const alc = new Map<string, Vector3>();
    const ent = pontoNoMundo(c, ACADEMIA.entrada);
    t0 = system.currentTick;
    await corre(andar(dim, ent, base, alc));
    const chegou = (p: Vector3) => alc.has(`${p.x},${p.y},${p.z}`);
    const lado = (p: Vector3) => [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => [0, -1].some((h) => chegou({ x: p.x + a, y: p.y + h, z: p.z + b })));
    log("[simacademia]", fase, "caminho:", alc.size, "células em", system.currentTick - t0, "ticks");
    const pontos: [string, Vector3][] = [
      ...Object.entries(ACADEMIA.npcs).map(([k, p]) => [k, pontoNoMundo(c, p)] as [string, Vector3]),
      ...M.guards.map((m, i) => [`guarda${i}`, pontoNoMundo(c, m)] as [string, Vector3]),
      ["observatório", pontoNoMundo(c, ACADEMIA.centroObservatorio)],
      ["mezanino", pontoNoMundo(c, ACADEMIA.andar2)],
      ["ponte", pontoNoMundo(c, ACADEMIA.passagem)],
    ];
    const falta = pontos.filter(([, p]) => !chegou(p)).map(([k]) => k);
    check(`${fase}: a pé do portão a cada marco`, !falta.length, falta.join(","));
    const presos = pontos.filter(([, p]) => !PASSA.test(tipo(p)) || !PASSA.test(tipo({ ...p, y: p.y + 1 })) || PASSA.test(tipo({ ...p, y: p.y - 1 })));
    check(`${fase}: marcos com piso e 2 livres`, !presos.length, presos.map(([k, p]) => `${k}:${tipo(p)}/${tipo({ ...p, y: p.y - 1 })}`).join(" "));
    const baus = M.chests.map((m) => pontoNoMundo(c, m));
    const cheios = baus.filter((p) => {
      const inv = dim.getBlock(p)?.getComponent("minecraft:inventory")?.container;
      return !!inv && inv.emptySlotsCount < inv.size;
    });
    check(`${fase}: baús com itens`, cheios.length === baus.length, `${cheios.length}/${baus.length}`);
    check(`${fase}: baús alcançáveis e destampados`, baus.every((p) => lado(p) && PASSA.test(tipo({ ...p, y: p.y + 1 }))), baus.filter((p) => !lado(p)).map((p) => JSON.stringify(p)).join(" "));
    const melhor = dim.getBlock(baus[0])?.getComponent("minecraft:inventory")?.container;
    let pergaminho = false;
    for (let i = 0; melhor && i < melhor.size; i++) {
      const it = melhor.getItem(i);
      if (it?.typeId === "fendas:pergaminho" && it.getLore().some((l) => l.includes("sk:"))) pergaminho = true;
    }
    check(`${fase}: pergaminho com habilidade no baú do fundo`, pergaminho);

    // luz: nenhum chão pacífico alcançável longe de uma fonte; sob teto o motor confirma o nível
    const fontes: Vector3[] = [];
    for (let y = de.y; y <= ate.y; y += 16) {
      const v = new BlockVolume({ x: de.x, y, z: de.z }, { x: ate.x, y: Math.min(ate.y, y + 15), z: ate.z });
      const achou = dim.getBlocks(v, { includeTypes: ["fendas:luz_ambar", "fendas:luz_fria", "fendas:luz_violeta", "minecraft:lantern", "minecraft:shroomlight", "minecraft:campfire", "minecraft:ochre_froglight"] }, true);
      fontes.push(...achou.getBlockLocationIterator());
      await wait(1);
    }
    // do pátio para cima: o chão natural em volta do penhasco é do mundo
    const pacificas = [...alc.values()].filter((p) => p.y > base.y + ACADEMIA.piso && areaPacifica(p) && naCaixa(c, { x0: -W / 2, y0: 0, z0: -D / 2, x1: W / 2, y1: H, z1: D / 2 }, p));
    const escuras = pacificas.filter((p) => !fontes.some((f) => Math.abs(f.x - p.x) + Math.abs(f.y - p.y) + Math.abs(f.z - p.z) <= 13));
    check(`${fase}: nenhuma área pacífica longe de luz`, !escuras.length, `${escuras.length}/${pacificas.length} ${JSON.stringify(escuras.slice(0, 4))}`);
    let cobertas = 0;
    const fracas = pacificas.filter((p) => {
      if (dim.getSkyLightLevel(p) > 3) return false;
      cobertas++;
      return dim.getLightLevel(p) < 7;
    });
    check(`${fase}: sob teto a luz é 7 ou mais`, !fracas.length, `${fracas.length}/${cobertas} ${JSON.stringify(fracas.slice(0, 4))}`);

    const npcs = moradores();
    check(`${fase}: moradores, um por posto, com nome`, npcs.length === Object.keys(MORADORES).length && npcs.every((e) => e.nameTag.includes("—")), `${npcs.length} ${npcs.map((e) => e.nameTag.split("— ")[1]).join(", ")}`);
    const g = guardas();
    check(`${fase}: guardas vivos, sem sobras`, g.length === M.guards.length, `${g.length}/${M.guards.length}`);
    check(`${fase}: guardas dentro da ruína`, g.every((e) => naCaixa(c, ACADEMIA.ruina, e.location)), g.map((e) => `${Math.round(e.location.x - base.x)},${Math.round(e.location.y - base.y)},${Math.round(e.location.z - base.z)}`).join(" "));
    const ocupada = celulas(ACADEMIA.arena).filter((p) => !/:air$|luz_/.test(tipo(p)));
    const a = ACADEMIA.arena;
    check(`${fase}: arena livre`, !ocupada.length, `${a.x1 - a.x0 + 1}x${a.z1 - a.z0 + 1}x${a.y1 - a.y0 + 1}, ocupados ${ocupada.length} ${ocupada.slice(0, 4).map(tipo).join(",")}`);
    const semPiso = celulas({ ...a, y0: a.y0 - 1, y1: a.y0 - 1 }).filter((p) => PASSA.test(tipo(p)));
    check(`${fase}: piso da arena inteiro`, !semPiso.length, String(semPiso.length));
    const o = ACADEMIA.centroObservatorio;
    const vazio = celulas({ x0: o.dx - 2, x1: o.dx + 2, z0: o.dz - 2, z1: o.dz + 2, y0: o.dy, y1: o.dy + 3 }).filter((p) => !/:air$|luz_/.test(tipo(p)));
    check(`${fase}: 5x5 vazio no observatório`, !vazio.length, vazio.slice(0, 4).map(tipo).join(","));
    const itens = dim.getEntities({ type: "minecraft:item", location: c, maxDistance: 70 });
    check(`${fase}: sem itens caídos`, !itens.length, itens.slice(0, 6).map((e) => (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId).join(","));
  };

  await withArea(dim, "simacad", de, ate, async () => {
    await wait(60);
    await confere("obra");
    confereLuz("obra");
    confereTeto();

    // ---- guardas presos e zona pacífica ----
    const g = guardas()[0];
    if (g) {
      g.teleport(pontoNoMundo(c, ACADEMIA.npcs.aluno1));
      const voltou = prendeGuardas(dim, sitio);
      await wait(2);
      check("guarda que sai da ruína volta", voltou >= 1 && naCaixa(c, ACADEMIA.ruina, g.location), String(voltou));
    } else check("guarda que sai da ruína volta", false, "sem guarda");
    const paz = pontoNoMundo(c, ACADEMIA.npcs.aluno1), dentro = pontoNoMundo(c, ACADEMIA.guardas.length ? M.guards[0] : ACADEMIA.passagem);
    const z = dim.spawnEntity("minecraft:zombie", paz);
    const cultista = spawnMob(dim, "cultista_iniciado", paz);
    const lobo = dim.spawnEntity("minecraft:zombie", dentro);
    await wait(10);
    check("monstro e inimigo do mod não nascem na área pacífica", !z.isValid && !cultista?.isValid, `zumbi ${z.isValid} cultista ${cultista?.isValid}`);
    check("na ala em ruínas o monstro fica", lobo.isValid);
    if (lobo.isValid) lobo.remove();

    // ---- reinício no meio da obra: estraga um trecho, marca a obra como em andamento e retoma ----
    const estrago = pontoNoMundo(c, ACADEMIA.npcs.mestre);
    dim.fillBlocks(new BlockVolume({ x: estrago.x - 3, y: estrago.y - 1, z: estrago.z - 3 }, { x: estrago.x + 3, y: estrago.y + 3, z: estrago.z + 3 }), "minecraft:air");
  });
  t0 = system.currentTick;
  const rec = await testaRetomada(ACADEMIA_ID, c);
  check("retoma a obra no mesmo lugar depois de reinício", rec?.status === "done" && rec.center?.x === c.x && rec.center?.y === c.y && rec.center?.z === c.z, `${rec?.status} ${JSON.stringify(rec?.center)} em ${system.currentTick - t0} ticks`);
  await withArea(dim, "simacad", de, ate, async () => {
    await wait(60);
    await confere("retomada");
    confereLuz("retomada");
    for (const e of dim.getEntities({ tags: [TAG_ACADEMIA], location: c, maxDistance: 100 })) e.remove();
  });
  clearForceSites();
  log(`===== SIM (academia) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simacademia") run().catch((e) => log("===== SIM (academia) FALHOU", String(e)));
});
