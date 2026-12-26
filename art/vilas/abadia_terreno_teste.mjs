// Roda o terreno da Abadia (addon/src/world/abadia_terreno.ts) em mundos de mentira, põe as peças por cima e
// confere que a água não vaza e que a margem não vira parede.
//   python3 art/vilas/abadia.py despejar /tmp/abadia.json && node art/vilas/abadia_terreno_teste.mjs /tmp/abadia.json <pasta do esbuild> <tmp>
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";
const [, , blocos, modulos, tmp] = process.argv;
const esbuild = createRequire(modulos + "/x.js")("esbuild");
const stub = tmp + "/mc_stub.js";
writeFileSync(stub, "export class BlockVolume { constructor(from, to) { this.from = from; this.to = to; } }");
const saida = tmp + "/abadia_terreno.mjs";
await esbuild.build({ entryPoints: [fileURLToPath(new URL("../../addon/src/world/abadia_terreno.ts", import.meta.url))], bundle: true, format: "esm", outfile: saida, alias: { "@minecraft/server": stub }, logLevel: "warning" });
const { terreno, forma, ALCANCE } = await import(pathToFileURL(saida).href);
const DESENHO = JSON.parse(readFileSync(blocos));
const G = 63, NA = 2, AR = "minecraft:air", AGUA = "minecraft:water";

const casos = {
  "planície": () => G,
  "ladeira de 6": (x) => G + Math.round((x / 60) * 3),
  "morro de um lado": (x, z) => G + (x > 30 ? Math.min(7, Math.floor((x - 30) / 3)) : 0),
  "encosta de 14": (x) => G + Math.round((x / 60) * 7),
  "morro de 18 na beira": (x, z) => G + (x > 34 ? Math.min(18, Math.floor((x - 34) / 1.5)) : 0),
  "buraco de caverna": (x, z) => G - (Math.hypot(x - 58, z) < 4 || Math.hypot(x + 20, z - 20) < 4 ? 20 : 0),
  "vala seca": (x, z) => G - (z > 35 ? Math.min(4, Math.floor((z - 35) / 2)) : 0),
  "pântano com poças": (x, z) => G - (Math.sin(x / 7) + Math.cos(z / 9) > 0.6 ? 2 : 0),
};
let erros = 0;
for (const [nome, chao] of Object.entries(casos)) {
  const mapa = new Map();
  const k = (x, y, z) => `${x},${y},${z}`;
  const natural = (x, y, z) => (y <= chao(x, z) - 1 ? "minecraft:dirt" : y === chao(x, z) ? "minecraft:grass_block" : y <= G && nome.startsWith("pântano") ? AGUA : AR);
  const tipo = (x, y, z) => mapa.get(k(x, y, z)) ?? natural(x, y, z);
  const bloco = (p) => ({ get typeId() { return tipo(p.x, p.y, p.z); }, y: p.y, setType: (t) => mapa.set(k(p.x, p.y, p.z), t) });
  const dim = {
    getBlock: bloco,
    getTopmostBlock: ({ x, z }) => { for (let y = G + 30; y > G - 30; y--) if (tipo(x, y, z) !== AR) return bloco({ x, y, z }); },
    fillBlocks: (v, t) => { for (let y = v.from.y; y <= v.to.y; y++) mapa.set(k(v.from.x, y, v.from.z), t); },
  };
  for (const _ of terreno(dim, { x: 0, y: G - NA, z: 0 }, G));
  for (const [x, y, z, n] of DESENHO) mapa.set(k(x, G - NA + y, z), n);
  let vaza = 0, parede = 0;
  const topo = (x, z) => { for (let y = G + 12; y > G - 20; y--) { const t = tipo(x, y, z); if (t !== AR && t !== AGUA && !/dark_oak|grass$|fern|lily|reeds|dry_grass/.test(t)) return y; } return G - 20; };
  for (let x = -ALCANCE - 3; x <= ALCANCE + 3; x++)
    for (let z = -ALCANCE - 3; z <= ALCANCE + 3; z++) {
      for (let y = G - 6; y <= G + 2; y++) {
        if (tipo(x, y, z) !== AGUA) continue;
        if ([[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, -1, 0]].some(([a, b, c]) => tipo(x + a, y + b, z + c) === AR)) vaza++;
      }
      // margem (fora das peças): degrau de mais de 2 entre vizinhas é parede
      if (forma(x, z) > 1.03 && forma(x, z) < 1.4)
        for (const [a, b] of [[1, 0], [0, 1]])
          if (forma(x + a, z + b) > 1.03 && Math.abs(topo(x, z) - topo(x + a, z + b)) > 2) parede++;
    }
  console.log(`${vaza || parede ? "FALHA" : "OK   "} ${nome}: água com ar ao lado ${vaza}, paredes na margem ${parede}`);
  erros += vaza + parede;
}
process.exit(erros ? 1 : 0);
