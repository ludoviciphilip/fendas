/** Os quatro lugares de poder no motor: constrói na zona de teste e confere peças, luzes, arena livre, ponto do
 *  guardião, nada solto, nada caído, registro e teto de partículas. scriptevent fendas:simlugaresobra (SÓ no mundo de teste).
 *  scriptevent fendas:simlugaresregra mede, sem construir, em quantas de 12 regiões cada um acharia lugar. */
import { Dimension, Vector3, system, world } from "@minecraft/server";
import { log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { IDS_DE_LUGAR, TETO, TIPOS_DE_LUGAR, chegadaDoLugar, defDoLugar, lugaresDePoder, luzesDoLugar, pontoDoLugar } from "../world/lugares_poder_obra";
import { LUGARES_PODER } from "../world/lugares_poder_dados";
import { OBRAS } from "../world/lugares_poder_obra_dados";
import { ALCANCE } from "../world/lugares_poder_terreno";
import { clearForceSites, forceGenerateStructure, sampleTerrain, terrenoRuim } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const VAZIO = /:air$|luz_|water/;
let falhas = 0;
function check(nome: string, ok: boolean, extra = "") {
  if (!ok) falhas++;
  log(ok ? "OK  " : "FALHA", `[simlugaresobra] ${nome}${extra ? " — " + extra : ""}`);
}

const tipoEm = (dim: Dimension, p: Vector3) => {
  try {
    return dim.getBlock(p)?.typeId ?? "?";
  } catch {
    return "?";
  }
};

async function confere(dim: Dimension, tipo: string, center: Vector3) {
  const obra = OBRAS[tipo];
  const no = (dx: number, dy: number, dz: number) => pontoDoLugar(center, dx, dy, dz);

  const apagadas = obra.luzes.filter(([dx, dy, dz, id]) => tipoEm(dim, no(+dx, +dy, +dz)) !== id);
  check(`${tipo}: ${obra.luzes.length} focos de luz acesos`, !apagadas.length, JSON.stringify(apagadas.slice(0, 4)));

  const ocupados: string[] = [];
  let semChao = 0;
  const a = obra.arena;
  for (let dx = a.dx - a.meia; dx <= a.dx + a.meia; dx++)
    for (let dz = a.dz - a.meia; dz <= a.dz + a.meia; dz++) {
      if (VAZIO.test(tipoEm(dim, no(dx, -1, dz)))) semChao++;
      for (let dy = 0; dy < 5; dy++) {
        const t = tipoEm(dim, no(dx, dy, dz));
        if (!VAZIO.test(t) && !(dy === 0 && /_slab$/.test(t) && !/double/.test(t))) ocupados.push(`${dx},${dy},${dz} ${t}`);
      }
    }
  check(`${tipo}: arena 21x21 livre e com piso`, !ocupados.length && !semChao, `${ocupados.length} ocupados ${ocupados.slice(0, 5).join("; ")}, ${semChao} sem piso`);

  const g = LUGARES_PODER[tipo].guarda;
  const [sob, pe, cabeca] = [-1, 0, 1].map((k) => tipoEm(dim, no(g.dx, g.dy + k, g.dz)));
  check(`${tipo}: o guardião fica em pé no ponto dele`, !VAZIO.test(sob) && VAZIO.test(pe) && VAZIO.test(cabeca), `${sob} / ${pe} / ${cabeca}`);
  check(`${tipo}: guardião dentro do raio`, Math.hypot(g.dx, g.dz) <= LUGARES_PODER[tipo].raio);

  // nada solto: tudo o que é sólido liga, por face, à camada do chão (menos as pedras que flutuam de propósito)
  const flutua = new Set(obra.soltos.map(([x, y, z]) => `${x},${y},${z}`));
  const solidos = new Set<string>();
  const fila: number[][] = [];
  const C = obra.caixa;
  let n = 0;
  for (let dx = C.x0; dx <= C.x1; dx++)
    for (let dz = C.z0; dz <= C.z1; dz++)
      for (let dy = -1; dy <= C.y1; dy++) {
        if (!VAZIO.test(tipoEm(dim, no(dx, dy, dz)))) {
          solidos.add(`${dx},${dy},${dz}`);
          if (dy === -1) fila.push([dx, dy, dz]);
        }
        if (++n % 3000 === 0) await wait(1);
      }
  const visto = new Set(fila.map((p) => p.join(",")));
  while (fila.length) {
    const [x, y, z] = fila.pop()!;
    for (const [i, j, k] of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) {
      const q = `${x + i},${y + j},${z + k}`;
      if (!solidos.has(q) || visto.has(q)) continue;
      visto.add(q);
      fila.push([x + i, y + j, z + k]);
    }
  }
  // nenhuma obra tem folhas: as que aparecem são da copa de uma árvore do mundo, de fora da caixa ou murchando
  const nome = (k: string) => tipoEm(dim, no(...(k.split(",").map(Number) as [number, number, number])));
  const soltos = [...solidos].filter((k) => !visto.has(k) && !flutua.has(k) && !/leaves|vine/.test(nome(k)));
  check(`${tipo}: nada solto`, !soltos.length, `${soltos.length} ${soltos.slice(0, 6).map((k) => `${k} ${nome(k)}`).join("; ")}`);
  const sumiram = obra.soltos.filter(([x, y, z]) => VAZIO.test(tipoEm(dim, no(x, y, z))));
  check(`${tipo}: ${obra.soltos.length} pedras flutuando no lugar`, !sumiram.length);

  const itens = dim.getEntities({ type: "minecraft:item", location: center, maxDistance: 45 });
  const nomes = itens.map((e) => (e.getComponent("minecraft:item") as { itemStack?: { typeId: string } } | undefined)?.itemStack?.typeId);
  check(`${tipo}: sem itens caídos`, !itens.length, JSON.stringify(nomes.slice(0, 6)));

  const chegada = chegadaDoLugar(tipo, center);
  const pe2 = { x: Math.floor(chegada.x), y: Math.floor(chegada.y), z: Math.floor(chegada.z) };
  check(`${tipo}: a chegada do irpara está livre e tem chão`, VAZIO.test(tipoEm(dim, pe2)) && VAZIO.test(tipoEm(dim, { ...pe2, y: pe2.y + 1 })) && !VAZIO.test(tipoEm(dim, { ...pe2, y: pe2.y - 1 })));

  const s = { tipo, center };
  const vivas = 2 * luzesDoLugar(s, chegada).length + obra.efeitos.reduce((v, e) => v + e.vida / (e.cada * 0.5), 0);
  check(`${tipo}: teto de partículas`, vivas <= TETO, `~${vivas.toFixed(1)} vivas`);
  check(`${tipo}: entra na lista dos prontos`, lugaresDePoder(true).some((q) => q.tipo === tipo && Math.hypot(q.center.x - center.x, q.center.z - center.z) < 2));
}

async function obras() {
  falhas = 0;
  log("===== SIM (lugaresobra) =====");
  const dim = world.getDimension("overworld");
  const ritmo = world.gameRules.randomTickSpeed;
  world.gameRules.randomTickSpeed = 0;
  try {
    for (let i = 0; i < IDS_DE_LUGAR.length; i++) {
      const tipo = IDS_DE_LUGAR[i];
      const alvo = { x: TEST_ZONE_X + 4000 + i * 320, y: 80, z: TEST_ZONE_Z + 4000 };
      try {
        const center = await forceGenerateStructure(tipo, alvo);
        check(`${tipo}: construiu`, !!center);
        if (!center) continue;
        const r = ALCANCE;
        await withArea(dim, "simlugares", { x: center.x - r, y: center.y - 20, z: center.z - r }, { x: center.x + r, y: center.y + 45, z: center.z + r }, async () => {
          await wait(120); // o capim arrancado solta itens depois; a limpeza da obra já passou
          await confere(dim, tipo, center);
        });
      } catch (e) {
        check(`${tipo}: sem erro`, false, String(e));
      }
    }
  } finally {
    world.gameRules.randomTickSpeed = ritmo;
    try {
      world.tickingAreaManager.removeTickingArea("simlugares");
    } catch {}
    clearForceSites();
  }
  log(`===== SIM (lugaresobra) ${falhas ? `FALHOU (${falhas})` : "OK"} =====`);
}

/** a regra de nascimento medida no terreno de verdade, sem construir */
async function regra() {
  falhas = 0;
  log("===== SIM (lugaresregra) =====");
  const dim = world.getDimension("overworld");
  const REGIOES = 12;
  for (const tipo of IDS_DE_LUGAR) {
    const def = defDoLugar(tipo);
    const r = def.footprint! + 8;
    let serve = 0, comBioma = 0;
    for (let k = 0; k < REGIOES; k++) {
      const cx = TEST_ZONE_X + 30000 + (k % 4) * 2500, cz = TEST_ZONE_Z + 20000 + Math.floor(k / 4) * 2500;
      let bom = false, biomas = 0;
      const tries = def.tentativas!;
      for (let i = 0; i < tries && !bom; i++) {
        const e = def.espalha!;
        const x = cx + (i ? ((i * 7919) % (2 * e)) - e : 0), z = cz + (i ? ((i * 6101 + 337) % (2 * e)) - e : 0);
        try {
          let b = "";
          await withArea(dim, "simlug_b", { x: x - 4, y: 60, z: z - 4 }, { x: x + 4, y: 70, z: z + 4 }, async () => {
            b = dim.getBiome({ x, y: 64, z }).id;
          });
          if (!def.biomeSomente!.some((q) => b.includes(q)) || def.biomeAvoid?.some((q) => b.includes(q))) continue;
          biomas++;
          await withArea(dim, "simlug_t", { x: x - r, y: 0, z: z - r }, { x: x + r, y: 100, z: z + r }, async () => {
            await wait(4);
            const t = sampleTerrain(dim, x, z, r);
            if (t && !terrenoRuim(def, t, false, i < tries / 2)) bom = true;
          });
        } catch (err) {
          log(`[simlugaresregra] ${tipo} ${k}: ${String(err).slice(0, 50)}`);
        }
      }
      if (biomas) comBioma++;
      if (bom) serve++;
    }
    log(`[simlugaresregra] ${tipo} (${TIPOS_DE_LUGAR[tipo].nome}): lugar em ${serve} de ${REGIOES} regiões, ${comBioma} com o bioma`);
    check(`${tipo}: a regra acha lugar em metade das regiões que têm o bioma`, serve * 2 >= comBioma && serve > 0);
  }
  for (const id of ["simlug_b", "simlug_t"])
    try {
      world.tickingAreaManager.removeTickingArea(id);
    } catch {}
  log(`===== SIM (lugaresregra) ${falhas ? `FALHOU (${falhas})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simlugaresobra") obras().catch((e) => log("===== SIM (lugaresobra) FALHOU", String(e)));
  if (ev.id === "fendas:simlugaresregra") regra().catch((e) => log("===== SIM (lugaresregra) FALHOU", String(e)));
});
