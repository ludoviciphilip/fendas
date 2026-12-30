/** Anfiteatro no motor: peças, chão livre, entrada única, assento, luz, baú, as três máscaras e nada caído.
 *  scriptevent fendas:simanfiteatro (SÓ no mundo de teste)
 *  scriptevent fendas:simanfiteatrolugar mede, sem construir, em quantas de 12 regiões ele acharia lugar. */
import { Dimension, Entity, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { worldGet } from "../core/data";
import { log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { ACESA, ANFITEATRO_ID, APAGADA, MASCARAS, Mascara, abreBau, acendeMascara, apagaTudo, bauDe, gancho, noAnfiteatro, pontoNoMundo, protegido, sitioDe, tentaPendentes } from "../world/anfiteatro";
import { ANFITEATRO, type Local } from "../world/anfiteatro_dados";
import { clearForceSites, forceGenerateStructure, sampleTerrain, terrenoRuim, tipoDeEstrutura } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
/** nada disso impede o passo */
const VAZIO = /:air$|luz_|vine|short_grass|fern|dry_grass|leaf_litter/;
const R = ANFITEATRO.plano;
/** raio livre pedido pelo contrato */
const LIVRE = 14;

/** células alcançadas a pé: sobe um bloco (cerca e muro têm um e meio), desce o que for, 2 blocos de folga */
async function andar(dim: Dimension, ini: Vector3, c: Vector3, fechado: (x: number, z: number) => boolean): Promise<Vector3[]> {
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
    return chao !== "?" && !VAZIO.test(chao) && !/_wall$|_fence$/.test(chao);
  };
  const visto = new Set<string>([`${ini.x},${ini.y},${ini.z}`]);
  const out = [ini];
  const fila = [ini];
  let i = 0;
  while (fila.length) {
    const p = fila.pop()!;
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const x = p.x + dx, z = p.z + dz;
      if (Math.abs(x - c.x) > R + 2 || Math.abs(z - c.z) > R + 2 || fechado(x - c.x, z - c.z)) continue;
      for (let y = p.y + 1; y >= p.y - 12; y--) {
        if (y > p.y && !livre(p.x, p.y + 2, p.z)) continue;
        if (y < p.y && !livre(x, p.y + 1, z)) break;
        // coluna fechada: não se cai através do piso para a caverna de baixo
        if (y <= p.y && !livre(x, y, z)) break;
        if (!emPe(x, y, z)) continue;
        const k = `${x},${y},${z}`;
        if (!visto.has(k)) {
          visto.add(k);
          out.push({ x, y, z });
          fila.push({ x, y, z });
        }
      }
    }
    if (++i % 200 === 0) await wait(1);
  }
  return out;
}

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simanfiteatro]", n, x ? "— " + x : ""));
  log("===== SIM (anfiteatro) =====");
  const dim = world.getDimension("overworld");
  const gente: Player[] = [];
  const horaAntes = world.getTimeOfDay();
  try {
    const def = tipoDeEstrutura(ANFITEATRO_ID)!;
    const rt = (def.footprint ?? 24) + 8;
    let alvo: { x: number; z: number } | undefined;
    for (let t = 0; t < 40 && !alvo; t++) {
      const q = { x: TEST_ZONE_X + 40000 + (t % 8) * 700, z: TEST_ZONE_Z + 30000 + Math.floor(t / 8) * 700 };
      await withArea(dim, "simanf_p", { x: q.x - rt, y: 0, z: q.z - rt }, { x: q.x + rt, y: 100, z: q.z + rt }, async () => {
        await wait(4);
        const am = /ocean|river|beach|frozen|snow|ice|mountain|peak|hill/.test(dim.getBiome({ x: q.x, y: 64, z: q.z }).id) ? undefined : sampleTerrain(dim, q.x, q.z, rt);
        if (am && !terrenoRuim(def, am)) alvo = q;
      });
    }
    check("achou terreno", !!alvo, JSON.stringify(alvo));
    if (!alvo) throw new Error("sem terreno");
    const t0 = system.currentTick;
    const c = await forceGenerateStructure(ANFITEATRO_ID, { ...alvo, y: 80 });
    check("gerou", !!c, c ? `${c.x},${c.y},${c.z} em ${((system.currentTick - t0) / 20).toFixed(1)} s` : "");
    if (!c) throw new Error("sem anfiteatro");
    const s = sitioDe(c);
    const no = (p: Local) => pontoNoMundo(s, p);
    const tipo = (p: Vector3) => dim.getBlock(p)?.typeId ?? "?";
    const bx = Math.floor(c.x), by = Math.round(c.y), bz = Math.floor(c.z);
    const em = (dx: number, dy: number, dz: number) => ({ x: bx + dx, y: by + dy, z: bz + dz });

    await withArea(dim, "simanf", { x: bx - R - 18, y: by - 8, z: bz - R - 18 }, { x: bx + R + 18, y: by + 40, z: bz + R + 18 }, async () => {
      world.setTimeOfDay(18000);
      await wait(100);
      // ---- peças ----
      const faltam = ANFITEATRO.pecas.filter((p) => !world.structureManager.get("fendas:" + p.id));
      check("as peças existem no pacote", !faltam.length, `${ANFITEATRO.pecas.length - faltam.length}/${ANFITEATRO.pecas.length}`);
      check("arco da entrada de pé", !VAZIO.test(tipo(no({ ...ANFITEATRO.arco, dy: 7 }))), tipo(no({ ...ANFITEATRO.arco, dy: 7 })));
      check("muro do palco de pé", !VAZIO.test(tipo(em(9, 12, 21))), tipo(em(9, 12, 21)));
      // ---- chão livre ----
      const ocupada: string[] = [];
      const sem: string[] = [];
      let n = 0;
      for (let x = -LIVRE; x <= LIVRE; x++) {
        for (let z = -LIVRE; z <= LIVRE; z++) {
          if (Math.hypot(x, z) > LIVRE) continue;
          for (let y = 0; y <= 6; y++) {
            const t = tipo(em(x, y, z));
            if (!VAZIO.test(t) && !(y === 0 && /_slab$/.test(t))) ocupada.push(`${x},${y},${z} ${t}`);
          }
          if (VAZIO.test(tipo(em(x, -1, z)))) sem.push(`${x},${z}`);
        }
        if (++n % 5 === 0) await wait(1);
      }
      check(`chão livre até o raio ${LIVRE}`, !ocupada.length, ocupada.slice(0, 5).join("; "));
      check("chão sem buraco", !sem.length, sem.slice(0, 5).join("; "));
      // ---- entrada única ----
      const ini = em(0, 0, 0);
      const longe = (p: Vector3) => Math.hypot(p.x - bx, p.z - bz) > 33;
      const aberto = await andar(dim, ini, ini, () => false);
      check("entrada: do centro se sai andando", aberto.some(longe), `${aberto.length} células`);
      const vao = (dx: number, dz: number) => Math.abs(dx) <= 2 && dz >= -20 && dz <= -16;
      const fechado = await andar(dim, ini, ini, vao);
      const fugas = fechado.filter(longe);
      check("sem outra travessia (vão fechado)", !fugas.length, fugas.slice(0, 4).map((p) => `${p.x - bx},${p.y - by},${p.z - bz}`).join("; "));
      let largura = 0;
      for (let x = -6; x <= 6; x++) if (VAZIO.test(tipo(em(x, 0, -16))) && VAZIO.test(tipo(em(x, 1, -16)))) largura++;
      check("entrada com 3 a 5 blocos", largura >= 3 && largura <= 5, `${largura}`);
      // ---- assento ----
      const a = ANFITEATRO.assento;
      check("assento: meia laje", /_slab$/.test(tipo(em(a.dx, 0, a.dz))), tipo(em(a.dx, 0, a.dz)));
      const frente: string[] = [];
      for (let k = 0; k <= 3; k++) for (let y = k ? 0 : 1; y <= 3; y++) if (!VAZIO.test(tipo(em(a.dx, y, a.dz - k)))) frente.push(`${y},${k}`);
      check("assento: 3 blocos livres à frente e 3 de altura", !frente.length, frente.join("; "));
      const luzAssento = dim.getLightLevel(em(a.dx, 1, a.dz)) ?? 0;
      check("assento iluminado de noite", luzAssento >= 9, `luz ${luzAssento}`);
      // ---- luz ----
      const escuras: string[] = [];
      let minima = 15;
      n = 0;
      for (const p of aberto) {
        if (Math.hypot(p.x - bx, p.z - bz) > 27 || p.z - bz < -28) continue;
        const l = dim.getLightLevel(p) ?? 0;
        minima = Math.min(minima, l);
        if (l < 7) escuras.push(`${p.x - bx},${p.y - by},${p.z - bz}=${l}`);
        if (++n % 100 === 0) await wait(1);
      }
      check("piso que se alcança com luz 7 ou mais", !escuras.length, `mínima ${minima}; ${escuras.length} escuras ${escuras.slice(0, 5).join("; ")}`);
      const caidas = ANFITEATRO.fontes.filter((p) => !/lantern|campfire/.test(tipo(no(p))));
      check("lanternas e braseiros no lugar", !caidas.length, `${ANFITEATRO.fontes.length - caidas.length}/${ANFITEATRO.fontes.length}`);
      // ---- máscaras ----
      const erradas = (qual: Mascara | undefined) =>
        MASCARAS.flatMap((m) => ANFITEATRO.mascaras[m].filter((p) => tipo(no(p)) !== (m === qual ? ACESA[m] : APAGADA)).map((p) => `${m} ${p.dx},${p.dy},${p.dz} ${tipo(no(p))}`));
      check("máscaras nascem apagadas", !erradas(undefined).length, erradas(undefined).slice(0, 3).join("; "));
      const vizinhos = () => MASCARAS.flatMap((m) => ANFITEATRO.mascaras[m].flatMap((p) => [-1, 1].map((k) => tipo(no({ ...p, dz: p.dz + k }))))).join(",");
      const antes = vizinhos();
      for (const m of MASCARAS) {
        acendeMascara(s, m);
        await wait(2);
        const e = erradas(m);
        check(`máscara ${m} acende sozinha`, !e.length, `${ANFITEATRO.mascaras[m].length} blocos ${e.slice(0, 3).join("; ")}`);
      }
      acendeMascara(s, undefined);
      await wait(2);
      check("undefined apaga todas", !erradas(undefined).length);
      check("só os blocos da máscara mudam", vizinhos() === antes);
      acendeMascara(s, "furia");
      apagaTudo(); // o que o servidor faz ao voltar de uma queda
      tentaPendentes();
      await wait(2);
      check("depois de uma queda nada fica aceso", !erradas(undefined).length && !(s.key in worldGet<Record<string, unknown>>("anf_mascaras", {})));
      check("célula de máscara não se quebra", protegido(no(ANFITEATRO.mascaras.riso[0])) && protegido(bauDe(s)) && !protegido(em(0, -1, 0)));
      // ---- baú ----
      check("baú no fundo do palco", tipo(bauDe(s)) === "minecraft:chest", tipo(bauDe(s)));
      const p = spawnSimulatedPlayer({ dimension: dim, ...em(0, 0, 0) }, "Arena" + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
      gente.push(p);
      await wait(20);
      check("baú fechado para quem não venceu", gancho.podeAbrir(p) === false && abreBau(p, s) === false);
      const antesDoGancho = gancho.podeAbrir;
      gancho.podeAbrir = () => true;
      check("baú entrega uma vez", abreBau(p, s) === true);
      check("e só uma vez por pessoa", abreBau(p, s) === false);
      gancho.podeAbrir = antesDoGancho;
      check("zona sem bandos de fora", noAnfiteatro(c) && !noAnfiteatro({ x: c.x + 200, y: c.y, z: c.z }));
      await wait(60);
      // folha de árvore cortada na borda seca e solta muda, graveto ou maçã, como em qualquer mata: só vale fora da construção
      const daMata = (i: Entity) => /_sapling$|:stick$|:apple$/.test(i.getComponent("minecraft:item")?.itemStack.typeId ?? "") && Math.hypot(i.location.x - bx, i.location.z - bz) > R;
      const itens = dim.getEntities({ type: "minecraft:item", location: c, maxDistance: 70 }).filter((i) => !daMata(i));
      check("nada caído no chão", !itens.length, itens.map((i) => `${i.getComponent("minecraft:item")?.itemStack.typeId} em ${(i.location.x - bx).toFixed(0)},${(i.location.y - by).toFixed(0)},${(i.location.z - bz).toFixed(0)}`).join("; "));
    });
  } catch (e) {
    check("sem erro", false, String((e as Error)?.stack ?? e));
  } finally {
    world.setTimeOfDay(horaAntes);
    for (const p of gente) {
      try {
        (p as unknown as { disconnect(): void }).disconnect();
      } catch {}
    }
    clearForceSites();
  }
  log(`===== SIM (anfiteatro) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

const REGIOES = 12;
async function lugar() {
  const marca = "[simanfiteatrolugar]";
  log("===== SIM (anfiteatrolugar) =====");
  const dim = world.getDimension("overworld");
  const def = tipoDeEstrutura(ANFITEATRO_ID)!;
  const r = (def.footprint ?? 24) + 8;
  let comBioma = 0, regra = 0;
  for (let k = 0; k < REGIOES; k++) {
    const cx = TEST_ZONE_X + 30000 + (k % 4) * 2500, cz = TEST_ZONE_Z + 20000 + Math.floor(k / 4) * 2500;
    const medidas: string[] = [];
    let bom = false, serve = false, biomas = 0;
    const tries = def.tentativas ?? 14;
    for (let i = 0; i < tries && !serve; i++) {
      const e = def.espalha ?? 200;
      const x = cx + (i ? ((i * 7919) % (2 * e)) - e : 0), z = cz + (i ? ((i * 6101 + 337) % (2 * e)) - e : 0);
      try {
        let b = "";
        await withArea(dim, "simanfl_b", { x: x - 4, y: 60, z: z - 4 }, { x: x + 4, y: 70, z: z + 4 }, async () => {
          b = dim.getBiome({ x, y: 64, z }).id;
        });
        if (!def.biomeSomente!.some((s) => b.includes(s)) || def.biomeAvoid?.some((s) => b.includes(s))) continue;
        biomas++;
        await withArea(dim, "simanfl_t", { x: x - r, y: 0, z: z - r }, { x: x + r, y: 100, z: z + r }, async () => {
          await wait(4);
          const t = sampleTerrain(dim, x, z, r);
          if (!t) return void medidas.push("sem amostra");
          medidas.push(`${b.replace("minecraft:", "")} ${t.spread}/${t.miolo}/${t.alto}/${Math.round(t.waterFraction * 100)}%`);
          bom = true;
          if (!terrenoRuim(def, t, false, i < tries / 2)) serve = true;
        });
      } catch (err) {
        medidas.push(String(err).slice(0, 40));
      }
    }
    if (bom) comBioma++;
    if (serve) regra++;
    log(`${marca} região ${k}: ${biomas} pontos no bioma | total/geral/morro/água: ${medidas.join("; ")}`);
  }
  log(regra >= REGIOES / 2 ? "OK  " : "FALHA", `${marca} a regra do jogo acha lugar em metade das regiões — ${regra} de ${REGIOES}, ${comBioma} com bioma`);
  log(`===== SIM (anfiteatrolugar) ${regra >= REGIOES / 2 ? "OK" : "FALHOU (1)"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simanfiteatro") run().catch((e) => log("===== SIM (anfiteatro) FALHOU", String(e)));
  if (ev.id === "fendas:simanfiteatrolugar") lugar().catch((e) => log("===== SIM (anfiteatrolugar) FALHOU", String(e)));
});
