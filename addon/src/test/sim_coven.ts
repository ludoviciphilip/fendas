/** Coven das Três Pedras no motor: obra, caminho das entradas, arena, pontos das irmãs, guardas, baú por jogador,
 *  fogo sem dano, noite de ritual, teto de partículas e Diário. scriptevent fendas:simcoven (SÓ no mundo de teste) */
import { CONQUISTA, FONTE, porDestino } from "../build/fontes";
import { temConquista } from "../quests/concede";
import { Dimension, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { living, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { countItem, rumores } from "../ui/menu";
import { COVEN_ID, FOGO, NOME_COVEN, PERTO, Sitio, TAG_COVEN, TAG_GUARDA_COVEN, abreBau, bauDe, efeitos, guardasDePe, luzesDo, noCoven, pontoNoMundo, prendeGuardas } from "../world/coven";
import { COVEN, type Ponto } from "../world/coven_dados";
import { FASES_DE_RITUAL, noiteDeRitual, ritualEm, ritualFingido } from "../world/coven_ritual";
import { clearForceSites, forceGenerateStructure, sampleTerrain, terrenoRuim, tipoDeEstrutura } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
/** nada disso impede o passo nem ocupa a arena */
const VAZIO = /:air$|luz_|short_grass|fern|dry_grass|mushroom$|candle|:web$/;
const NAO_PISA = /_fence$|_wall$/;
const R = COVEN.plano;

/** células alcançadas a pé (degrau 1, queda até 3, 2 blocos de folga) */
async function andar(dim: Dimension, ini: Vector3, c: Vector3): Promise<Set<string>> {
  const tipos = new Map<string, string>();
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
    }
    return t;
  };
  const livre = (x: number, y: number, z: number) => VAZIO.test(tipo(x, y, z));
  const emPe = (x: number, y: number, z: number) => {
    if (!livre(x, y, z) || !livre(x, y + 1, z)) return false;
    const chao = tipo(x, y - 1, z);
    return chao !== "?" && !VAZIO.test(chao) && !NAO_PISA.test(chao);
  };
  const alc = new Set<string>([`${ini.x},${ini.y},${ini.z}`]);
  const fila = [ini];
  let i = 0;
  while (fila.length) {
    const p = fila.pop()!;
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const x = p.x + dx, z = p.z + dz;
      if (Math.abs(x - c.x) > R || Math.abs(z - c.z) > R) continue;
      for (let y = p.y + 1; y >= p.y - 3; y--) {
        if (y > p.y && !livre(p.x, p.y + 2, p.z)) continue;
        if (!emPe(x, y, z)) continue;
        const k = `${x},${y},${z}`;
        if (!alc.has(k)) {
          alc.add(k);
          fila.push({ x, y, z });
        }
      }
    }
    if (++i % 150 === 0) await wait(1);
  }
  return alc;
}

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simcoven]", n, x ? "— " + x : ""));
  log("===== SIM (coven) =====");
  const dim = world.getDimension("overworld");
  const gente: Player[] = [];
  const cria = async (nome: string, p: Vector3, modo = GameMode.Creative) => {
    const s = spawnSimulatedPlayer({ dimension: dim, ...p }, nome + (system.currentTick % 1000), modo) as unknown as Player;
    gente.push(s);
    await wait(30);
    return s;
  };
  const horaAntes = world.getTimeOfDay();
  try {
    let alvo: { x: number; z: number } | undefined;
    const def = tipoDeEstrutura(COVEN_ID)!;
    const rt = (def.footprint ?? 24) + 8;
    for (let t = 0; t < 40 && !alvo; t++) {
      const q = { x: TEST_ZONE_X + 26000 + (t % 8) * 700, z: TEST_ZONE_Z + 14000 + Math.floor(t / 8) * 700 };
      await withArea(dim, "simcov_p", { x: q.x - rt, y: 0, z: q.z - rt }, { x: q.x + rt, y: 100, z: q.z + rt }, async () => {
        await wait(4);
        const am = /ocean|river|beach|frozen|snow|ice|mountain|peak|hill/.test(dim.getBiome({ x: q.x, y: 64, z: q.z }).id) ? undefined : sampleTerrain(dim, q.x, q.z, rt);
        if (am && !terrenoRuim(def, am)) alvo = q;
      });
    }
    check("achou terreno", !!alvo, JSON.stringify(alvo));
    if (!alvo) throw new Error("sem terreno");
    const t0 = system.currentTick;
    const c = await forceGenerateStructure(COVEN_ID, { ...alvo, y: 80 });
    check("gerou", !!c, c ? `${c.x},${c.y},${c.z} em ${((system.currentTick - t0) / 20).toFixed(1)} s` : "");
    if (!c) throw new Error("sem coven");
    const s: Sitio = { key: `${Math.round(c.x)}_${Math.round(c.z)}`, center: c };
    const no = (p: Ponto) => pontoNoMundo(c, p);
    const tipo = (p: Vector3) => dim.getBlock(p)?.typeId ?? "?";
    const centro = no(COVEN.centro);

    await withArea(dim, "simcov", { x: c.x - R - 14, y: c.y - 8, z: c.z - R - 14 }, { x: c.x + R + 14, y: c.y + 40, z: c.z + R + 14 }, async () => {
      ritualFingido.ligado = false;
      world.setTimeOfDay(6000);
      await wait(100);
      // ---- arena e irmãs ----
      const a = COVEN.arena;
      const ocupada: string[] = [];
      const sem: Vector3[] = [];
      let n = 0;
      for (let x = a.x0; x <= a.x1; x++)
        for (let z = a.z0; z <= a.z1; z++) {
          for (let dy = a.y0; dy <= a.y1; dy++) {
            const q = no({ dx: x, dy, dz: z });
            const t = tipo(q);
            // o anel do poço é a única coisa na arena, e tem meio bloco: ninguém tropeça nele
            if (dy === a.y0 && /_slab$/.test(t) && COVEN.anel.some(([i, , k]) => i === x && k === z)) continue;
            if (!VAZIO.test(t) && t !== FOGO) ocupada.push(`${x},${dy},${z} ${t}`);
          }
          const chao = [0, -1].some((h) => !VAZIO.test(tipo(no({ dx: x, dy: COVEN.na + h, dz: z }))));
          if (!chao) sem.push(no({ dx: x, dy: COVEN.na, dz: z }));
          if (++n % 60 === 0) await wait(1);
        }
      check("arena 31x31 livre", a.x1 - a.x0 >= 30 && a.z1 - a.z0 >= 30 && !ocupada.length, `${ocupada.length} ${ocupada.slice(0, 4).join("; ")}`);
      check("arena com chão firme", !sem.length, String(sem.length));
      const semEspaco = COVEN.irmas.filter((p) => {
        const q = no(p);
        const firme = [1, 2].some((h) => !VAZIO.test(tipo({ ...q, y: q.y - h })));
        return !firme || [0, 1, 2].some((h) => !VAZIO.test(tipo({ ...q, y: q.y + h })));
      });
      check("três pontos das irmãs, com piso e espaço", COVEN.irmas.length === 3 && !semEspaco.length, `${COVEN.irmas.length}, ruins ${semEspaco.length}`);

      // ---- caminho ----
      for (let i = 0; i < COVEN.entradas.length; i++) {
        const alc = await andar(dim, no(COVEN.entradas[i]), centro);
        const chega = (p: Vector3) => [0, -1, -2].some((h) => alc.has(`${p.x},${p.y + h},${p.z}`));
        const pontos: [string, Vector3][] = [["ao lado do fogo", { ...centro, x: centro.x + 5 }], ...COVEN.irmas.map((p, k) => [`irmã${k}`, no(p)] as [string, Vector3])];
        const falta = pontos.filter(([, p]) => !chega(p)).map(([k]) => k);
        check(`caminho a pé da entrada ${i + 1}`, !falta.length, `${falta.join(",")} (${alc.size} células)`);
        if (i === 0) {
          const bau = bauDe(s);
          check("baú no lugar e alcançável", tipo(bau) === "minecraft:chest" && [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([x, z]) => chega({ x: bau.x + x, y: bau.y, z: bau.z + z })), tipo(bau));
        }
      }

      // ---- guardas ----
      const guardas = () => dim.getEntities({ tags: [TAG_GUARDA_COVEN], location: c, maxDistance: 90 }).filter(living);
      check("guardas de pé, nenhum a mais", guardas().length === COVEN.guardas.length && guardasDePe(dim, s) === COVEN.guardas.length, `${guardas().length}/${COVEN.guardas.length}`);
      const g0 = guardas()[0];
      if (g0) {
        g0.teleport({ x: c.x + 36, y: c.y + 1, z: c.z });
        const voltou = prendeGuardas(dim, s);
        await wait(2);
        check("guarda que se afasta volta", voltou >= 1 && Math.hypot(g0.location.x - c.x, g0.location.z - c.z) <= 33, String(voltou));
      }
      check("patrulhas de fora não nascem no coven", noCoven(centro) && !noCoven({ x: c.x + 80, y: c.y, z: c.z }));

      // ---- baú por jogador ----
      const sala = no(COVEN.entrada);
      const p = await cria("Errante", { x: sala.x + 0.5, y: sala.y, z: sala.z + 0.5 });
      const q = await cria("Parceiro", { x: sala.x + 1.5, y: sala.y, z: sala.z + 0.5 });
      for (const j of [p, q]) j.getComponent("minecraft:inventory")!.container!.clearAll();
      const cheia = guardas().length;
      check("baú trancado com guardas de pé", cheia > 0 && !abreBau(p, s) && countItem(p, "minecraft:diamond") === 0, `${cheia} guardas`);
      guardas()[0]?.remove();
      await wait(40);
      check("guardas não voltam e o baú segue trancado", guardas().length === cheia - 1 && !abreBau(p, s), `${cheia} -> ${guardas().length}`);
      for (const e of guardas()) e.remove();
      const comoEstava = CONQUISTA.ligada;
      CONQUISTA.ligada = false; // primeiro a regra antiga
      const um = abreBau(p, s), dois = abreBau(p, s), outro = abreBau(q, s);
      check("baú: uma parte por jogador", um && !dois && outro && countItem(p, "minecraft:diamond") >= 2 && countItem(q, "minecraft:diamond") >= 2, `${um}/${dois}/${outro}`);

      // ---- prêmio certo (chave ligada): quem já tinha levado o saque ainda recebe, uma vez ----
      const certos = porDestino("coven").filter((id) => FONTE[id].molde === "nenhum");
      check("desligada: o coven não anota conquista", !certos.some((id) => temConquista(p, id)));
      CONQUISTA.ligada = true;
      try {
        const diamantes = countItem(p, "minecraft:diamond");
        const veio = abreBau(p, s), outra = abreBau(p, s);
        check("ligada: baú já levado ainda entrega o prêmio, sem repetir o saque", veio && !outra && certos.every((id) => temConquista(p, id)) && countItem(p, "minecraft:diamond") === diamantes, `${veio}/${outra}`);
        check("ligada: cada um recebe o seu", abreBau(q, s) && certos.every((id) => temConquista(q, id)));
      } finally {
        CONQUISTA.ligada = comoEstava;
      }

      // ---- fogo ----
      const [fx, fy, fz] = COVEN.fogo[0];
      const f = no({ dx: fx, dy: fy, dz: fz });
      const v = await cria("Curioso", { x: f.x + 0.5, y: f.y, z: f.z + 0.5 }, GameMode.Survival);
      const vida = () => v.getComponent("minecraft:health")!.currentValue;
      const antes = vida();
      let feridas = 0;
      const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
        if (ev.hurtEntity.id === v.id) feridas++;
      });
      await wait(100);
      world.afterEvents.entityHurt.unsubscribe(ouve);
      const onde = tipo({ x: Math.floor(v.location.x), y: Math.floor(v.location.y), z: Math.floor(v.location.z) });
      check("o fogo verde não queima", onde === FOGO && feridas === 0 && vida() >= antes, `em ${onde}, ${feridas} ferimentos, ${antes} -> ${vida()}`);

      // ---- noite de ritual ----
      check("o ritual segue a lua e a hora", ritualEm(18000, FASES_DE_RITUAL[0]) && !ritualEm(6000, FASES_DE_RITUAL[0]) && !ritualEm(18000, 2));
      const acesas = () => COVEN.velas.filter(([dx, dy, dz]) => dim.getBlock(no({ dx, dy, dz }))?.permutation.getState("lit") === true).length;
      const altas = () => COVEN.fogo.filter(([dx, dy, dz, , , n]) => {
        const b = dim.getBlock(no({ dx, dy: dy + n - 1, dz }));
        return b?.typeId === FOGO && b.permutation.getState("fendas:ritual" as any) === true;
      }).length;
      check("de dia: velas apagadas e fogo baixo", !noiteDeRitual() && acesas() === 0 && altas() === 0, `${acesas()} velas, ${altas()} chamas`);
      ritualFingido.ligado = true;
      await wait(60);
      check("noite de ritual liga", acesas() === COVEN.velas.length && altas() === COVEN.fogo.length, `${acesas()}/${COVEN.velas.length} velas, ${altas()}/${COVEN.fogo.length} chamas`);

      // ---- partículas ----
      world.setTimeOfDay(18000); // com o luar, que só existe de noite
      for (const ritual of [false, true]) {
        // cada peça de luz tem duas vivas; brasas 2 e névoa 2
        const vivas = luzesDo(s, v.location, ritual).length * 2 + 4;
        check(`no máximo 20 partículas vivas${ritual ? " no ritual" : ""}`, vivas <= 20, String(vivas));
      }
      let pedidas = 0;
      for (let k = 0; k < 8; k++) pedidas += efeitos(v, s, false, k);
      check("de perto há luz", pedidas > 0, String(pedidas));
      v.teleport({ x: c.x + PERTO.halo + 40, y: c.y + 2, z: c.z });
      await wait(2);
      check("longe não há nada", efeitos(v, s, true, 0) === 0);

      ritualFingido.ligado = false;
      world.setTimeOfDay(6000); // a noite do luar pode cair numa lua de ritual de verdade
      await wait(60);
      check("noite de ritual desliga", acesas() === 0 && altas() === 0, `${acesas()} velas, ${altas()} chamas`);
      check("Diário aponta o coven", rumores(p).includes(NOME_COVEN), rumores(p).split("\n").filter((l) => l.includes(NOME_COVEN)).join());
      for (const e of dim.getEntities({ tags: [TAG_COVEN], location: c, maxDistance: 100 })) e.remove();
    });
  } catch (e) {
    fails++;
    log("ERRO [simcoven]", String(e));
  }
  ritualFingido.ligado = false;
  world.setTimeOfDay(horaAntes);
  for (const p of gente) {
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  }
  clearForceSites();
  log(`===== SIM (coven) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcoven") void run();
});
