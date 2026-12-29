/**
 * As cenas do trailer, na ordem do contrato (trailer/CONTRATO.md): a edição conta com os ids e a ordem.
 * Nada aqui pode mostrar segredo da história, habilidade surpresa, receita ou tela com texto.
 */
import { Entity, EntityComponentTypes, EquipmentSlot, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { SimulatedPlayer } from "@minecraft/server-gametest";
import { engrave } from "../build/memory";
import { experimentoTeste } from "../boss/experimento";
import { irmasTeste } from "../boss/irmas";
import { reitorTeste } from "../boss/reitor";
import { bossState, despawnBoss, summonZefira } from "../boss/zefira";
import { castSelected } from "../classes/abilities";
import { getRT, setClass } from "../combat/state";
import { getData, markDirty } from "../core/data";
import { dealDamage, fx, health, living, rng } from "../core/util";
import { artefatoTeste } from "../magia/artefatos";
import { caldo, panela } from "../magia/caldeirao";
import { chamar, conquista } from "../magia/familiares";
import { chamaGolem, viraLua } from "../magia/rainha_lua";
import { usaVassoura } from "../magia/vassouras";
import { VASSOURAS } from "../magia/vassouras_dados";
import { kitArmaduras } from "../realm/armaduras";
import { TRONO, arqDim, ensureGenerated, isGenerated } from "../realm/arquipelago";
import { comandoCabelo } from "../realm/cabelos";
import { comandoCorpo } from "../ui/criador";
import { testeGanchos } from "../ui/teste";
import { COVEN } from "../world/coven_dados";
import { colunaDe, colunas, origemDoFeixe, poeColuna } from "../world/lugares_poder_feixe";
import { lugaresTeste } from "../world/lugares_poder";
import { structureSites } from "../world/placement";
import { allVillages } from "../world/villages";
import { Camera, Cena, Ctx, curva, foraDeBloco, startCinema } from "./cinema";

const v = (x: number, y: number, z: number): Vector3 => ({ x, y, z });
const jogador = (s: SimulatedPlayer) => s as unknown as Player;

// ---------------- hora ----------------
const DIA = 1000,
  AMANHECER = 23200,
  ENTARDECER = 12300,
  /** escuro no céu, mas ainda se vê quem luta: à meia-noite os chefes sumiam */
  CREPUSCULO = 13000,
  NOITE = 18000;
/** acerta a hora; lua cheia é o dia múltiplo de 8 */
function hora(t: number, luaCheia = false) {
  let dia = Math.floor(world.getAbsoluteTime() / 24000);
  if (luaCheia) dia = Math.ceil(dia / 8) * 8;
  world.setAbsoluteTime(dia * 24000 + t);
}

// ---------------- palcos ----------------
type Tema = "campo" | "neve" | "ruina" | "selva" | "coven" | "pedra" | "biblioteca";
const CHAO: Record<Tema, string[]> = {
  campo: ["grass_block", "grass_block", "grass_block", "grass_block", "moss_block", "coarse_dirt"],
  neve: ["snow", "snow", "snow", "snow", "packed_ice"],
  ruina: ["stone_bricks", "stone_bricks", "cracked_stone_bricks", "mossy_stone_bricks", "cobblestone"],
  selva: ["moss_block", "moss_block", "grass_block", "podzol", "mossy_cobblestone"],
  coven: ["podzol", "podzol", "coarse_dirt", "moss_block", "grass_block"],
  pedra: ["deepslate_tiles", "deepslate_tiles", "polished_deepslate", "cracked_deepslate_tiles"],
  biblioteca: ["dark_oak_planks", "dark_oak_planks", "spruce_planks", "polished_blackstone_bricks"],
};
const FOLHA = { persistent_bit: true };

/** ilha redonda no ar: o primeiro plano (−z, de onde a câmera olha) fica livre e o fundo (+z) fecha o quadro */
async function palco(c: Ctx, tema: Tema, raio = 18) {
  await c.zona(raio);
  const sorte = rng(c.id.length * 7919 + raio);
  const um = <T>(l: T[]) => l[Math.floor(sorte.next() * l.length)];
  let n = 0;
  const poe = async (x: number, y: number, z: number, tipo: string, e?: Record<string, string | number | boolean>) => {
    c.bloco(c.em(x, y, z), "minecraft:" + tipo, e);
    if (++n % 700 === 0) await c.espera(1);
  };
  for (let x = -raio; x <= raio; x++)
    for (let z = -raio; z <= raio; z++) {
      const d = Math.hypot(x, z);
      if (d > raio + 0.3) continue;
      await poe(x, -1, z, tema === "neve" && sorte.next() < 0.02 ? "blue_ice" : um(CHAO[tema]));
      if (d < raio - 2) await poe(x, -2, z, "dirt");
      if (d < raio - 6) await poe(x, -3, z, "stone");
    }
  // fundo e lados
  const pedra = tema === "neve" ? "packed_ice" : tema === "pedra" || tema === "biblioteca" ? "polished_deepslate" : "mossy_cobblestone";
  const arvore = async (x: number, z: number) => {
    const alto = 4 + Math.floor(sorte.next() * 4);
    const [tronco, folha] = tema === "selva" ? ["jungle_log", "jungle_leaves"] : tema === "coven" ? ["dark_oak_log", "dark_oak_leaves"] : ["spruce_log", "spruce_leaves"];
    for (let y = 0; y < alto; y++) await poe(x, y, z, tronco);
    for (let y = 2; y <= alto + 1; y++) {
      const r = y > alto - 1 ? 1 : (alto - y) % 2 ? 1 : 2;
      for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) if ((a || b || y >= alto) && Math.abs(a) + Math.abs(b) <= r + (r > 1 ? 1 : 0)) await poe(x + a, y, z + b, folha, FOLHA);
    }
  };
  const coluna = async (x: number, z: number, alto: number) => {
    for (let y = 0; y < alto; y++) await poe(x, y, z, y === 0 ? "chiseled_stone_bricks" : sorte.next() < 0.2 ? "cracked_stone_bricks" : "stone_bricks");
    await poe(x, alto, z, tema === "coven" ? "soul_lantern" : "lantern");
  };
  const rocha = async (x: number, z: number) => {
    for (let a = -1; a <= 1; a++)
      for (let b = -1; b <= 1; b++) {
        const alto = Math.floor(sorte.next() * 3) + (a || b ? 0 : 2);
        for (let y = 0; y < alto; y++) await poe(x + a, y, z + b, pedra);
      }
  };
  for (let g = -70; g <= 250; g += 20) {
    // 0° = +x, 90° = +z (fundo); o arco da câmera, de −70° para trás, fica aberto
    const rad = (g * Math.PI) / 180;
    const x = Math.round(Math.cos(rad) * (raio - 3)),
      z = Math.round(Math.sin(rad) * (raio - 3));
    if (z < -6) continue;
    if (tema === "biblioteca") {
      for (let a = -2; a <= 2; a++) for (let y = 0; y < 6; y++) await poe(x + a, y, z, y === 5 ? "dark_oak_log" : "bookshelf");
      if (g % 40 === 10) await coluna(Math.round(x * 0.85), Math.round(z * 0.85), 4);
    } else if (tema === "ruina" || tema === "pedra") await coluna(x, z, 3 + Math.floor(sorte.next() * 6));
    else if ((g / 20) % 2) await rocha(x, z);
    else await arvore(x, z);
  }
  // pontos de luz e mato baixo
  for (const [x, z] of [[-9, 9], [9, 9], [-11, -2], [11, -2]]) {
    await poe(x, 0, z, pedra);
    await poe(x, 1, z, tema === "coven" || tema === "pedra" ? "soul_lantern" : "lantern");
  }
  if (tema === "campo" || tema === "selva" || tema === "coven")
    for (let i = 0; i < 60; i++) {
      const x = Math.round((sorte.next() - 0.5) * raio * 1.6),
        z = Math.round((sorte.next() - 0.5) * raio * 1.6);
      const chao = c.dim.getBlock(c.em(x, -1, z))?.typeId;
      if (chao === "minecraft:grass_block" && Math.hypot(x, z) > 4) await poe(x, 0, z, um(["short_grass", "short_grass", "fern", "poppy", "dandelion"]));
    }
  await c.espera(c.rapido ? 2 : 20);
}

/** corpo, cabelo e roupa; o boneco começa olhando para a câmera */
async function heroi(c: Ctx, x: number, z: number, o: { povo?: string; sexo?: "m" | "f"; porte?: string; cabelo?: string; cor?: string; conjunto?: string; visual?: string; arma?: string; outra?: string; olha?: Vector3; classe?: string } = {}) {
  const s = await c.boneco(c.em(x, 0, z), { olha: o.olha ?? c.em(x, 1.6, z - 8), classe: o.classe });
  const p = jogador(s);
  comandoCorpo(p, o.povo ?? "herdeiro", o.sexo ?? "m", o.porte ?? "medio");
  comandoCabelo(p, o.cabelo ?? "curto_baguncado", o.cor ?? "castanho");
  if (o.conjunto) kitArmaduras(p, o.conjunto, (o.sexo ?? "m") + (o.visual ?? ""));
  // trocar de povo mexe em classe e atributos: repõe o que a cena precisa
  setClass(p, o.classe ?? "guerreiro");
  const d = getData(p);
  for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 40;
  markDirty(p);
  if (o.arma) segura(s, o.arma, o.outra);
  c.enche(p);
  return s;
}
function segura(s: SimulatedPlayer, arma: string, outra?: string) {
  const eq = jogador(s).getComponent("minecraft:equippable")!;
  eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(arma, 1));
  if (outra) eq.setEquipment(EquipmentSlot.Offhand, new ItemStack(outra, 1));
}
const vivos = (l: Entity[]) => l.filter((e) => e.isValid && living(e));
const maisPerto = (de: Vector3, l: Entity[]) => vivos(l).sort((a, b) => Math.hypot(a.location.x - de.x, a.location.z - de.z) - Math.hypot(b.location.x - de.x, b.location.z - de.z))[0];
/** chega perto e bate com o golpe de verdade do mod */
function luta(c: Ctx, s: SimulatedPlayer, alvos: Entity[], alcance = 2.6) {
  const p = jogador(s);
  const e = maisPerto(p.location, alvos);
  if (!e) return;
  const de = p.location,
    para = e.location;
  const d = Math.hypot(para.x - de.x, para.z - de.z);
  if (d > alcance) p.teleport(v(de.x + ((para.x - de.x) / d) * 0.35, de.y, de.z + ((para.z - de.z) / d) * 0.35), { facingLocation: v(para.x, de.y + 1.6, para.z) });
  s.lookAtEntity(e);
  c.enche(p);
  s.attack();
}
const fixa = (lista: [number, number, number, number, number, number][], c: Ctx): Camera => curva(lista.map(([px, py, pz, ax, ay, az]) => [c.em(px, py, pz), c.em(ax, ay, az)]));

// ---------------- vistas ----------------
interface Lugar {
  centro: Vector3;
  tipo: string;
}
function acha(c: Ctx, serve: (tipo: string) => boolean, vila: boolean): Lugar | undefined {
  const de = c.cine.location;
  const L: Lugar[] = structureSites().flatMap((s) => (s.status === "done" && s.center && serve(s.type) ? [{ centro: s.center, tipo: s.type }] : []));
  if (vila) for (const q of allVillages()) L.push({ centro: q.center, tipo: "vila_" + q.raceId });
  return L.sort((a, b) => Math.hypot(a.centro.x - de.x, a.centro.z - de.z) - Math.hypot(b.centro.x - de.x, b.centro.z - de.z))[0];
}
async function vista(c: Ctx, tipos: string[], vila = false) {
  const serve = (t: string) => tipos.includes(t);
  let l = acha(c, serve, vila);
  if (!l && !c.run.opc.semConstruir) {
    // mesmo caminho do /fendas:irpara: acha o sítio natural mais próximo e ergue
    await Promise.race([testeGanchos.irPara?.(c.cine, tipos[0]), c.espera(1900)]);
    c.confere();
    l = acha(c, serve, vila);
  }
  if (!l) throw new Error("não há " + tipos[0] + " construído");
  c.O = { x: Math.floor(l.centro.x) + 0.5, y: l.centro.y, z: Math.floor(l.centro.z) + 0.5 };
  c.v.tipo = l.tipo;
  c.v.centro = l.centro;
  // a área presa vale também para o boneco dos testes, que não carrega o terreno em volta
  await c.tickingarea(c.O, 64);
  c.corpo(c.em(0, 34, -20));
  await c.carrega([c.em(0, 0, 0), c.em(-30, 0, -30), c.em(30, 0, 30)], 400);
  // o cliente precisa de tempo para desenhar o terreno
  await c.espera(c.rapido ? 40 : 160);
  c.atores = 1;
}
/** a câmera de vista não nasce dentro de morro nem de telhado */
const livreCam = (c: Ctx, quadros: [number, number, number, number, number, number][]): Camera => {
  // o caminho inteiro, não só as pontas: no ensaio a câmera atravessou copas de árvore. Sobe tudo junto até passar livre
  const cheio = (x: number, y: number, z: number) => {
    const b = c.dim.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) });
    return !!b && !b.isAir;
  };
  let cam: Camera = curva([[c.em(0), c.em(0)], [c.em(0), c.em(0)]]);
  for (let sobe = 0; sobe <= 24; sobe += 2) {
    cam = curva(quadros.map(([px, py, pz, ax, ay, az]) => [foraDeBloco(c.dim, c.em(px, py + sobe, pz)), c.em(ax, ay, az)]));
    let livre = true;
    for (let u = 0; u <= 1 && livre; u += 0.04) {
      const { pos, alvo } = cam(u);
      const d = Math.hypot(alvo.x - pos.x, alvo.y - pos.y, alvo.z - pos.z) || 1;
      for (const k of [0, 2, 4, 7]) {
        const [x, y, z] = [pos.x + ((alvo.x - pos.x) / d) * k, pos.y + ((alvo.y - pos.y) / d) * k, pos.z + ((alvo.z - pos.z) / d) * k];
        if ([[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => cheio(x + a, y, z + b))) livre = false;
      }
    }
    if (livre) break;
  }
  return cam;
};
const VILAS = ["vila_herdeiro", "vila_feerico", "vila_shadar", "vila_mudapele", "vila_ventano", "vila_forjado"];
const PODERES = ["lugar_fogo", "lugar_gelo", "lugar_raio", "lugar_sombra"];

// ---------------- magias ----------------
async function magia(c: Ctx, tema: Tema, o: { id: string; conjunto?: string; t?: number; lua?: boolean }) {
  hora(o.t ?? DIA, o.lua);
  await palco(c, tema);
  const s = await heroi(c, -1, -4, { povo: "feerico", sexo: "f", cabelo: "ondulado", cor: "prata", conjunto: o.conjunto ?? "mago_arquimago", arma: "fendas:cajado_erudito", classe: "mago", olha: c.em(0, 1, 6) });
  c.v.mago = s;
  c.v.magia = o.id;
  c.v.alvos = [[-2.5, 6], [0, 7.5], [2.5, 6], [-1, 5], [1.5, 9]].map(([x, z]) => c.mob("bandido_raso", c.em(x, 0, z), { hpmul: 4, lento: true }));
}
function lanca(c: Ctx) {
  const s = c.v.mago as SimulatedPlayer;
  const p = jogador(s);
  const d = getData(p),
    r = getRT(p);
  d.equip = [c.v.magia];
  d.abilSel = { ...(d.abilSel ?? {}), cajado: c.v.magia };
  d.bonus.men = 40;
  c.enche(p);
  r.cd.delete(c.v.magia);
  const alvo = maisPerto(c.em(0, 0, 6), c.v.alvos);
  if (alvo) s.lookAtEntity(alvo);
  castSelected(p);
}
async function conjura(c: Ctx, cada = 50) {
  await c.espera(6);
  lanca(c);
  c.cada(cada, () => lanca(c));
}
const cameraMago = (c: Ctx) => fixa([[-4.5, 2.2, -8, 0, 1.4, 2], [-3.2, 1.8, -6.8, 0, 1.3, 4], [-2.2, 2.6, -6, 0, 1.2, 6]], c);

/** pelo lado: por trás, o corpo de quem conjura tapava o gelo e a água */
const cameraMagoLado = (c: Ctx) => fixa([[-5.5, 2.2, -7.5, 0, 1.4, 2], [-5.2, 2, -6.8, 0.2, 1.3, 3], [-5, 2.1, -6, 0.5, 1.2, 4]], c);

// ---------------- chefes ----------------
/** dois guerreiros de frente para o chefe, que luta com as funções dele */
async function guerreiros(c: Ctx, z = -3) {
  const olha = c.em(0, 1.6, 6);
  const a = await heroi(c, -2.4, z, { conjunto: "inverno", arma: "fendas:espadona_ferro", olha });
  const b = await heroi(c, 2.4, z, { povo: "shadar", sexo: "f", cabelo: "rabo_alto", cor: "preto", conjunto: "cacador", arma: "minecraft:diamond_sword", olha });
  c.v.guerreiros = [a, b];
}
function duelo(c: Ctx) {
  const chefe = c.v.chefe as Entity;
  c.cada(9, () => {
    if (!chefe.isValid) return;
    for (const s of c.v.guerreiros as SimulatedPlayer[]) luta(c, s, [chefe], 3.2);
  });
  // vida sempre cheia: nada de fase nova, transformação ou segredo
  c.cada(5, () => chefe.isValid && health(chefe)?.resetToMaxValue());
}
/** câmera baixa, atrás dos guerreiros, olhando o chefe de baixo para cima */
const cameraChefe = (c: Ctx): Camera => {
  const chefe = () => (c.v.chefe as Entity | undefined)?.isValid ? (c.v.chefe as Entity).location : c.em(0, 0, 4);
  const trilho = curva([[c.em(-5, 1.4, -11), c.em(0, 2.2, 3)], [c.em(-1.5, 1, -10.5), c.em(0, 2.4, 3)], [c.em(3.5, 1.2, -10), c.em(0, 2.4, 3)]]);
  let olha: Vector3 | undefined;
  return (u) => {
    const q = trilho(u);
    const e = chefe();
    const quer = v(e.x, e.y + 1.8, e.z);
    olha = olha && u > 0 ? v(olha.x + (quer.x - olha.x) * 0.15, olha.y + (quer.y - olha.y) * 0.15, olha.z + (quer.z - olha.z) * 0.15) : quer;
    return { pos: q.pos, alvo: olha };
  };
};
function chefeSolto(id: string, seg: number, tipo: string, tema: Tema, t: number): Cena {
  return {
    id,
    seg,
    atores: 3,
    async monta(c) {
      hora(t);
      await palco(c, tema, 20);
      await guerreiros(c);
      c.v.chefe = c.mob(tipo, c.em(0, 0, 4));
      // a apresentação do chefe
      await c.espera(c.rapido ? 20 : 50);
    },
    camera: cameraChefe,
    fov: 55,
    async acao(c) {
      duelo(c);
    },
  };
}

// ---------------- as cenas ----------------
export const CENAS = (): Cena[] => [
  {
    id: "vista_vila",
    seg: 9,
    vista: true,
    prazo: 2600,
    atores: 1,
    async monta(c) {
      hora(ENTARDECER);
      await vista(c, VILAS, true);
    },
    camera: (c) => livreCam(c, [[-30, 34, -46, 0, 3, 4], [-20, 24, -36, 0, 3, 2], [-9, 13, -22, 0, 3, 0]]),
  },
  {
    id: "vista_castelo",
    seg: 9,
    vista: true,
    prazo: 2600,
    atores: 1,
    async monta(c) {
      hora(DIA + 3000);
      await vista(c, ["castelo_ruinas"]);
    },
    // começa rente ao chão, atrás da muralha (−z), e sobe até aparecerem pátio e torres
    camera: (c) => livreCam(c, [[-10, 12, -56, 0, 11, -20], [-4, 18, -54, 2, 12, -8], [10, 28, -50, 4, 12, 6]]),
  },
  {
    id: "vista_academia",
    seg: 9,
    vista: true,
    prazo: 2600,
    atores: 1,
    async monta(c) {
      hora(NOITE);
      await vista(c, ["academia_magia"]);
    },
    camera: (c) => livreCam(c, [[-42, 26, -80, -6, 24, 6], [0, 24, -82, 0, 24, 8], [42, 26, -80, 8, 24, 8]]),
  },
  {
    id: "vista_coven",
    seg: 8,
    vista: true,
    prazo: 2600,
    atores: 1,
    async monta(c) {
      hora(NOITE, true);
      await vista(c, ["coven"]);
    },
    camera: (c) => livreCam(c, [[1, 5.5, -34, 0, 9, 10], [0.5, 4.8, -25, 0, 9, 12], [0, 4.5, -16, 0, 10, 14]]),
  },
  {
    id: "vista_poder",
    seg: 8,
    vista: true,
    prazo: 2600,
    atores: 1,
    async monta(c) {
      hora(ENTARDECER + 700);
      // o de fogo primeiro: é o que melhor se lê de longe (o Luis gostou da foto dele)
      await vista(c, [PODERES.find((t) => acha(c, (x) => x === t, false)) ?? PODERES[0]]);
      const f = origemDoFeixe(c.v.tipo, c.O);
      c.v.feixe = v(f.x - c.O.x, f.y - c.O.y, f.z - c.O.z);
      // com o guardião de pé não há feixe: a cena acende um, e o passo normal dos lugares o apaga depois
      const q = colunaDe(c.v.tipo, c.v.centro);
      if (!Object.values(colunas()).some((k) => k.x === q.x && k.z === q.z)) {
        const antes = lugaresTeste.parado;
        lugaresTeste.parado = true;
        c.aoFim(() => void (lugaresTeste.parado = antes));
        poeColuna(c.dim, "cinema", q);
      }
      if (!c.dim.getBlock(q)?.typeId.startsWith(q.bloco)) throw new Error("o feixe não acendeu");
    },
    camera: (c) => {
      const f = c.v.feixe as Vector3;
      return livreCam(c, [[-24, 9, -34, f.x, 6, f.z], [-19, 6, -27, f.x, f.y * 0.6, f.z], [-15, 4, -22, f.x, f.y + 10, f.z]]);
    },
  },
  {
    id: "povos",
    seg: 10,
    atores: 6,
    async monta(c) {
      hora(DIA);
      await palco(c, "campo");
      const povos: [string, "m" | "f", string, string][] = [["herdeiro", "m", "curto_baguncado", "castanho"], ["shadar", "f", "longo_solto", "preto"], ["mudapele", "m", "tranca", "ruivo"], ["feerico", "f", "ondulado", "rosa"], ["ventano", "m", "coque", "prata"], ["forjado", "f", "raspado", "preto"]];
      c.v.gente = [];
      for (const [i, [povo, sexo, cabelo, cor]] of povos.entries()) c.v.gente.push(await heroi(c, (i - 2.5) * 1.7, 0, { povo, sexo, cabelo, cor, porte: povo === "mudapele" ? "forte" : "medio" }));
    },
    camera: (c) => fixa([[-6.5, 1.5, -3.4, -4.2, 1.3, 0], [0, 1.4, -3.8, 0, 1.2, 0], [6.5, 1.5, -3.4, 4.2, 1.3, 0]], c),
  },
  {
    id: "armaduras",
    fov: 50,
    seg: 12,
    atores: 12,
    prazo: 2000,
    async monta(c) {
      hora(ENTARDECER - 1500);
      await palco(c, "ruina", 20);
      const conj = ["samurai_lua", "rosa_negra", "sol_morto", "catedral", "inverno", "dragao"];
      for (const [i, conjunto] of conj.entries())
        for (const [j, sexo] of (["m", "f"] as const).entries()) await heroi(c, (i - 2.5) * 3 + j * 1.3 - 0.65, i % 2 ? 0.4 : 0, { sexo, conjunto, cabelo: j ? "longo_solto" : "curto_baguncado", cor: j ? "ruivo" : "castanho" });
    },
    camera: (c) => fixa([[-11, 1.2, -3.6, -7.5, 1.1, 0], [-3, 1.1, -4, -1, 1.1, 0], [5, 1.1, -4, 4, 1.1, 0], [11, 1.3, -3.6, 8, 1.1, 0]], c),
  },
  {
    id: "vestidos",
    seg: 9,
    atores: 6,
    prazo: 1800,
    async monta(c) {
      hora(ENTARDECER - 400);
      await palco(c, "campo");
      const roupas: [string, string][] = [["rei_sitiado", "2"], ["mago_astronomo", ""], ["rosa_negra", ""], ["mago_arquimago", ""], ["catedral", ""], ["mago_viajante", ""]];
      for (const [i, [conjunto, visual]] of roupas.entries()) {
        const a = ((i - 2.5) * 30 * Math.PI) / 180;
        const x = Math.sin(a) * 4.2,
          z = 3.5 - Math.cos(a) * 3.2;
        await heroi(c, x, z, { sexo: "f", conjunto, visual, cabelo: ["longo_solto", "tranca", "ondulado", "coque", "chanel", "rabo_alto"][i], cor: ["ruivo", "noite", "preto", "prata", "loiro", "vinho"][i], olha: c.em(x * 1.8, 1.6, z - 8) });
      }
    },
    camera: (c) =>
      curva(
        [-38, -13, 13, 38].map((g) => {
          const a = (g * Math.PI) / 180;
          return [c.em(Math.sin(a) * 7, 1.4, 1.2 - Math.cos(a) * 7), c.em(0, 1.1, 1)] as [Vector3, Vector3];
        })
      ),
  },
  {
    id: "combate_espada",
    seg: 7,
    atores: 4,
    async monta(c) {
      hora(DIA + 2000);
      await palco(c, "campo");
      c.v.heroi = await heroi(c, 0, -1.5, { conjunto: "ferro", arma: "minecraft:iron_sword", olha: c.em(0, 1.2, 4) });
      c.v.alvos = [[0, 1.3], [-2, 1.8], [2, 2.4]].map(([x, z]) => c.mob("bandido_raso", c.em(x, 0, z), { lento: true, hpmul: 3 }));
    },
    camera: (c) => fixa([[-5, 1.6, -3, 0, 1.1, 0.5], [-4, 1.3, -0.5, 0, 1.1, 0.8], [-3, 1, 2, 0, 1.2, 0.6]], c),
    async acao(c) {
      const s = c.v.heroi as SimulatedPlayer;
      c.cada(9, () => luta(c, s, c.v.alvos));
      // um cai a cada terço da cena, e o último golpe fecha
      const total = c.rapido ? 40 : 140;
      for (const e of c.v.alvos as Entity[]) {
        await c.espera(Math.floor(total / 3.4));
        if (e.isValid && living(e)) health(e)?.setCurrentValue(1);
      }
    },
  },
  {
    id: "combate_pesado",
    seg: 7,
    atores: 5,
    async monta(c) {
      hora(ENTARDECER - 300);
      await palco(c, "ruina");
      c.v.a = await heroi(c, -1.8, -1.5, { porte: "forte", conjunto: "colosso", arma: "fendas:espadona_ferro", olha: c.em(-2, 1.2, 4) });
      c.v.b = await heroi(c, 2.2, -2, { povo: "mudapele", sexo: "f", cabelo: "tranca", cor: "ruivo", conjunto: "cacador", arma: "minecraft:diamond_axe", olha: c.em(2, 1.2, 4) });
      c.v.alvos = [[-2, 1.2], [1.8, 1.4], [0, 3]].map(([x, z]) => c.mob("bandido_raso", c.em(x, 0, z), { lento: true, hpmul: 4 }));
    },
    camera: (c) => fixa([[-4.5, 0.6, -5.5, 0, 1.3, 0.5], [-1, 0.5, -5.8, 0.5, 1.8, 0.5], [2.5, 0.7, -5, 0.5, 1, 0.8]], c),
    async acao(c) {
      const a = c.v.a as SimulatedPlayer,
        b = c.v.b as SimulatedPlayer;
      c.cada(16, () => luta(c, a, c.v.alvos));
      await c.espera(c.rapido ? 8 : 45);
      // a queda: de cima, batendo no caminho
      const p = jogador(b);
      p.teleport(c.em(1.8, 5, -0.4), { facingLocation: c.em(1.8, 1, 1.4) });
      await c.espera(3);
      c.enche(p);
      b.lookAtLocation(c.em(1.8, 0, 1.4));
      b.attack();
      await c.espera(12);
      c.cada(14, () => luta(c, b, c.v.alvos));
    },
  },
  {
    id: "tecnica_katana",
    fov: 50,
    seg: 6,
    atores: 4,
    async monta(c) {
      hora(12500);
      await palco(c, "coven");
      const s = await heroi(c, 0, -3, { povo: "shadar", cabelo: "rabo_alto", cor: "preto", conjunto: "samurai_lua", olha: c.em(0, 1.2, 6) });
      const p = jogador(s);
      const it = new ItemStack("fendas:katana_ferro", 1);
      engrave(it, "saque_relampago", "Saque Relâmpago");
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, it);
      c.v.heroi = s;
      c.v.alvos = [[-0.8, 1], [0.8, 2.5], [0, 4]].map(([x, z]) => c.mob("bandido_raso", c.em(x, 0, z), { lento: true, hpmul: 2 }));
    },
    camera: (c) => fixa([[-8, 1.7, 0.5, 0, 1.1, 0.5], [-8, 1.5, 1.8, 0, 1.1, 1.8], [-7.6, 1.4, 3, 0, 1.1, 3]], c),
    async acao(c) {
      const s = c.v.heroi as SimulatedPlayer;
      const p = jogador(s);
      await c.espera(c.rapido ? 6 : 30);
      const d = getData(p);
      d.abilSel = { ...(d.abilSel ?? {}), arma: "saque_relampago" };
      c.enche(p);
      getRT(p).cd.delete("saque_relampago");
      s.lookAtLocation(c.em(0, 1.2, 6));
      castSelected(p);
      await c.espera(c.rapido ? 10 : 45);
      c.cada(10, () => luta(c, s, c.v.alvos));
    },
  },
  {
    id: "tecnica_foice",
    seg: 6,
    atores: 5,
    async monta(c) {
      hora(NOITE - 5500);
      await palco(c, "neve");
      c.v.heroi = await heroi(c, 0, -1.5, { sexo: "f", cabelo: "longo_solto", cor: "prata", conjunto: "inverno", arma: "fendas:ceifa_inverno", olha: c.em(0, 1.2, 6) });
      c.v.alvos = [[-2.4, 1], [2.4, 1], [-1.2, 2.6], [1.4, 3]].map(([x, z]) => c.mob("bandido_raso", c.em(x, 0, z), { lento: true, hpmul: 4 }));
    },
    camera: (c) => fixa([[0.5, 2.6, -8, 0, 1, 0.5], [-2, 1.8, -6.5, 0, 1, 0.5], [-4, 1.3, -4.5, 0, 1.2, 0.5]], c),
    async acao(c) {
      const p = jogador(c.v.heroi);
      await c.espera(c.rapido ? 6 : 24);
      c.enche(p);
      getData(p).abilSel = { ...(getData(p).abilSel ?? {}), arma: "ultima_nevasca" };
      getRT(p).cd.delete("ultima_nevasca");
      castSelected(p);
    },
  },
  {
    id: "magia_fogo",
    seg: 6,
    atores: 6,
    monta: (c) => magia(c, "ruina", { id: "meteoro", t: ENTARDECER }),
    camera: cameraMago,
    fov: 52,
    acao: (c) => conjura(c, 80),
  },
  {
    // a Tempestade é habilidade surpresa: sai a Lança de Raios
    id: "magia_raio",
    seg: 6,
    atores: 6,
    monta: (c) => magia(c, "pedra", { id: "lanca_raios", t: NOITE }),
    camera: cameraMago,
    fov: 52,
    acao: (c) => conjura(c, 40),
  },
  {
    id: "magia_gelo",
    seg: 6,
    atores: 6,
    monta: (c) => magia(c, "neve", { id: "lanca_gelo" }),
    camera: cameraMagoLado,
    fov: 52,
    acao: (c) => conjura(c, 32),
  },
  {
    id: "magia_agua",
    seg: 6,
    atores: 6,
    monta: (c) => magia(c, "selva", { id: "mare" }),
    camera: cameraMagoLado,
    fov: 52,
    acao: (c) => conjura(c, 60),
  },
  {
    id: "magia_lua",
    fov: 52,
    seg: 7,
    atores: 6,
    monta: (c) => magia(c, "coven", { id: "lua_viuva", conjunto: "viuva_lua", t: CREPUSCULO, lua: true }),
    camera: (c) => fixa([[-4.5, 1, -8.5, -0.8, 1.8, -3], [-3, 0.9, -9, -0.6, 2.4, -2], [-0.5, 0.8, -9.5, -0.4, 3, -1]], c),
    acao: (c) => conjura(c, 200),
  },
  {
    id: "artefatos",
    seg: 9,
    atores: 6,
    async monta(c) {
      hora(NOITE - 5200);
      await palco(c, "pedra");
      c.v.magos = [];
      for (const [i, el] of ["fogo", "gelo", "raio"].entries())
        c.v.magos.push(await heroi(c, (i - 1) * 3, -2 + Math.abs(i - 1) * 0.6, { povo: ["herdeiro", "shadar", "ventano"][i], sexo: i === 1 ? "f" : "m", conjunto: ["mago_astronomo", "mago_arquimago", "mago_viajante"][i], arma: "fendas:cajado_aprendiz", outra: "fendas:artefato_" + el, classe: "mago", olha: c.em((i - 1) * 3, 1.2, 8) }));
      c.v.alvos = [-3, 0, 3].map((x) => c.mob("bandido_raso", c.em(x, 0, 7), { lento: true, hpmul: 8 }));
    },
    camera: (c) => fixa([[-7, 1.8, -6, 0, 1.6, 0], [-1, 1.4, -7, 0, 1.6, 0], [6, 1.8, -5.5, 0, 1.6, 1]], c),
    async acao(c) {
      await c.espera(6);
      c.cada(8, () => {
        for (const [i, s] of (c.v.magos as SimulatedPlayer[]).entries()) {
          const p = jogador(s);
          const alvo = maisPerto(c.em((i - 1) * 3, 0, 7), c.v.alvos);
          if (!alvo) continue;
          s.lookAtEntity(alvo);
          c.enche(p);
          artefatoTeste.ataca(p, false);
        }
      });
    },
  },
  {
    id: "vassouras",
    fov: 50,
    seg: 8,
    atores: 3,
    async monta(c) {
      hora(ENTARDECER + 200);
      await c.zona(30);
      const lugares: [number, number][] = [[0, 0], [-4, -3], [-3, 3.5]];
      c.v.bruxas = [];
      for (const [i, [x, z]] of lugares.entries()) {
        c.bloco(c.em(-14 + x, -1, z), "minecraft:barrier");
        const s = await heroi(c, -14 + x, z, { sexo: "f", povo: ["herdeiro", "feerico", "shadar"][i], cabelo: ["longo_solto", "tranca", "ondulado"][i], cor: ["ruivo", "lilas", "preto"][i], conjunto: "bruxa_pantano", visual: String(i + 1), arma: VASSOURAS[[0, 1, 3][i]].item, classe: "mago", olha: c.em(30, 1.6, z) });
        const p = jogador(s);
        usaVassoura(p, VASSOURAS[[0, 1, 3][i]].item);
        await c.espera(8);
        const e = p.getComponent(EntityComponentTypes.Riding)?.entityRidingOn;
        if (!e) throw new Error("a vassoura não levantou voo");
        c.adota(e);
        c.atores--; // o que conta são as bruxas
        c.v.bruxas.push({ p, e, x, z, y: [1.5, 0.6, 0.9][i] });
      }
    },
    camera: (c) => fixa([[-19, 1, -11, -15.5, 1.8, 0], [-5, 2, -10.5, -2.5, 1.8, 0], [8, 2.8, -10, 10.5, 1.9, 0]], c),
    async acao(c) {
      const t0 = system.currentTick,
        total = c.rapido ? 40 : 160;
      c.cada(1, () => {
        const u = Math.min(1, (system.currentTick - t0) / total);
        for (const q of c.v.bruxas as { p: Player; e: Entity; x: number; z: number; y: number }[]) {
          if (!q.e.isValid || !q.p.isValid) continue;
          getRT(q.p).mp = 999;
          q.e.teleport(c.em(-14 + q.x + 26 * u, q.y + Math.sin(u * 7 + q.z) * 0.35, q.z), { rotation: { x: 0, y: -90 }, keepVelocity: false });
          if (!q.p.getComponent(EntityComponentTypes.Riding)) q.e.getComponent("minecraft:rideable")?.addRider(q.p);
        }
      });
    },
  },
  {
    id: "trinco",
    seg: 6,
    atores: 2,
    async monta(c) {
      hora(DIA + 4000);
      await palco(c, "campo");
      const s = await heroi(c, 0, 0, { sexo: "f", cabelo: "chanel", cor: "vinho", conjunto: "mago_viajante" });
      const p = jogador(s);
      // sem chapéu: a aba atravessava o Trinco
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Head, undefined);
      conquista(p, "passaro");
      if (!chamar(p, "passaro")) throw new Error("o Trinco não veio");
      c.atores++;
      c.v.heroi = s;
      c.v.alvo = c.mob("bandido_raso", c.em(5, 0, -1), { lento: true, hpmul: 8 });
    },
    // close no ombro, abrindo quando ele sai
    camera: (c) => fixa([[-1.5, 1.8, -2, -0.3, 1.65, 0], [-1.2, 1.75, -2.2, -0.25, 1.65, 0], [-1.6, 2.2, -4.5, 1.2, 1.8, -0.4]], c),
    async acao(c) {
      await c.espera(c.rapido ? 10 : 60);
      // ferir alguém é o que o faz levantar voo
      const e = c.v.alvo as Entity;
      if (e.isValid) dealDamage(e, 1, jogador(c.v.heroi), "magic", "arcano");
    },
  },
  {
    id: "caldeirao",
    fov: 55,
    seg: 7,
    atores: 1,
    async monta(c) {
      hora(NOITE - 4500);
      await palco(c, "coven", 14);
      c.bloco(c.em(0, 0, 0), "minecraft:campfire");
      c.bloco(c.em(0, 1, 0), "minecraft:cauldron", { fill_level: 6, cauldron_liquid: "water" });
      for (const [x, z, t] of [[-2, 1, "barrel"], [2, 1, "bookshelf"], [2, 2, "barrel"], [-2, 2, "web"]] as const) c.bloco(c.em(x, 0, z), "minecraft:" + t);
      const b = c.dim.getBlock(c.em(0, 1, 0));
      if (b?.typeId !== "minecraft:cauldron") throw new Error("o caldeirão não entrou");
      c.v.panela = panela(b);
      c.atores = 1;
    },
    camera: (c) => fixa([[-1.8, 3, -2.6, 0, 1.6, 0], [-0.6, 2.8, -2.3, 0, 1.7, 0], [0.9, 2.5, -2.1, 0, 1.8, 0]], c),
    async acao(c) {
      const cores: [number, number, number, number][] = [[0.2, 0.95, 0.6, 1], [0.55, 0.35, 1, 1], [1, 0.5, 0.2, 1]];
      let n = 0;
      c.cada(4, () => {
        const cor = cores[Math.floor(++n / 12) % cores.length];
        caldo(c.v.panela, cor, true);
        fx(c.dim, "fendas:mist", c.em(0, 2.2, 0), { color: [cor[0], cor[1], cor[2], 0.6], count: 2, speed: 0.25, size: 0.3 });
      });
    },
  },
  chefeSolto("chefe_rei", 8, "rei_sitiado", "ruina", ENTARDECER),
  {
    // não há chefe com este nome no jogo: é o conjunto Rainha da Lua, na Lua de Sangue, com o golem
    id: "chefe_rainha",
    fov: 58,
    seg: 8,
    atores: 1,
    async monta(c) {
      hora(NOITE, true);
      await palco(c, "ruina", 16);
      for (let x = -2; x <= 2; x++) for (let z = 1; z <= 4; z++) c.bloco(c.em(x, 0, z), "minecraft:polished_blackstone_bricks");
      const s = await heroi(c, 0, 0, { sexo: "f", povo: "feerico", cabelo: "longo_solto", cor: "prata", conjunto: "rainha_lua", arma: "fendas:cajado_erudito", classe: "mago" });
      jogador(s).teleport(c.em(0, 1, 2), { facingLocation: c.em(0, 2.6, -8) });
      s.lookAtLocation(c.em(0, 2.6, -8));
      c.v.rainha = s;
    },
    camera: (c) => fixa([[-2.6, 0.4, -4, 0, 2.6, 2], [-1, 0.3, -3.6, 0, 2.8, 2], [1.6, 0.4, -3.2, 0, 2.9, 2]], c),
    async acao(c) {
      const p = jogador(c.v.rainha);
      await c.espera(c.rapido ? 4 : 20);
      if (getData(p).rainha !== "sangue") viraLua(p);
      await c.espera(c.rapido ? 8 : 30);
      c.enche(p);
      // o golem de gelo ao lado dela (a limpeza do palco o leva junto)
      chamaGolem(p);
    },
  },
  chefeSolto("chefe_devorador", 7, "devorador_selva", "selva", DIA + 3000),
  chefeSolto("chefe_cleriga", 7, "cleriga_corrompida", "pedra", CREPUSCULO),
  {
    id: "chefe_experimento",
    seg: 7,
    atores: 3,
    async monta(c) {
      hora(CREPUSCULO);
      await palco(c, "pedra", 22);
      await guerreiros(c);
      const s = { key: "cine_experimento", center: { ...c.O } };
      experimentoTeste.sitios.push(s);
      c.aoFim(() => {
        const L = experimentoTeste.lutas.get(s.key);
        if (L) experimentoTeste.acaba(L);
        const i = experimentoTeste.sitios.indexOf(s);
        if (i >= 0) experimentoTeste.sitios.splice(i, 1);
      });
      const L = experimentoTeste.comeca(s);
      if (typeof L === "string") throw new Error(L);
      c.adota(L.e);
      c.v.chefe = L.e;
      await c.espera(c.rapido ? 20 : 70);
      if (L.e.isValid) L.e.teleport(c.em(0, 0, 4));
    },
    camera: cameraChefe,
    fov: 55,
    acao: async (c) => duelo(c),
  },
  {
    // só as três: vida sempre cheia, então não há ritual nem nada depois dele
    id: "chefe_irmas",
    fov: 52,
    seg: 8,
    atores: 5,
    async monta(c) {
      hora(DIA + 1500);
      await palco(c, "coven", 22);
      for (const [x, z] of [[-8, 10], [0, 13], [8, 10]]) for (let y = 0; y < 6; y++) c.bloco(c.em(x, y, z), "minecraft:mossy_cobblestone");
      await guerreiros(c, -6);
      const s = { key: "cine_irmas", center: c.em(0, -COVEN.arena.y0, 0) };
      irmasTeste.sitios.push(s);
      c.aoFim(() => {
        const L = irmasTeste.lutas.get(s.key);
        if (L) irmasTeste.acaba(L);
        const i = irmasTeste.sitios.indexOf(s);
        if (i >= 0) irmasTeste.sitios.splice(i, 1);
      });
      const L = irmasTeste.comeca(s);
      if (typeof L === "string") throw new Error(L);
      c.v.irmas = L.irmas.map((i) => i.e);
      for (const e of c.v.irmas as Entity[]) c.adota(e);
      await c.espera(c.rapido ? 20 : 70);
    },
    camera: (c) => fixa([[-7, 1.4, -11, 0, 2, 4], [0, 1.1, -12, 0, 2.2, 4], [7, 1.4, -11, 0, 2, 4]], c),
    async acao(c) {
      const irmas = c.v.irmas as Entity[];
      c.cada(9, () => {
        for (const s of c.v.guerreiros as SimulatedPlayer[]) luta(c, s, irmas, 3.2);
      });
      c.cada(4, () => irmas.forEach((e) => e.isValid && health(e)?.resetToMaxValue()));
    },
  },
  {
    id: "chefe_reitor",
    seg: 9,
    atores: 3,
    async monta(c) {
      hora(12300);
      await palco(c, "biblioteca", 22);
      await guerreiros(c);
      const s = { key: "cine_reitor", center: { ...c.O } };
      reitorTeste.sitios.push(s);
      reitorTeste.quieto.delete(s.key);
      c.aoFim(() => {
        const L = reitorTeste.lutas.get(s.key);
        if (L) reitorTeste.acaba(L);
        const i = reitorTeste.sitios.indexOf(s);
        if (i >= 0) reitorTeste.sitios.splice(i, 1);
      });
      const L = reitorTeste.comeca(s);
      if (typeof L === "string") throw new Error(L);
      c.adota(L.e);
      c.v.chefe = L.e;
      c.v.luta = L;
      // as perguntas e o canto ficam de fora
      L.perguntaEm = L.cantoEm = system.currentTick + 100000;
      await c.espera(c.rapido ? 20 : 70);
    },
    camera: cameraChefe,
    fov: 55,
    async acao(c) {
      duelo(c);
      const L = c.v.luta;
      // as folhas do Grimório voando
      const folhas = () => {
        const alvo = jogador((c.v.guerreiros as SimulatedPlayer[])[0]);
        if (L.e.isValid && alvo.isValid) reitorTeste.usa(L, "folheada", alvo);
      };
      await c.espera(10);
      folhas();
      c.cada(55, folhas);
    },
  },
  {
    id: "grupo_final",
    seg: 10,
    atores: 5,
    prazo: 1800,
    async monta(c) {
      hora(AMANHECER);
      await c.zona(24);
      // um promontório: nada na frente dos heróis além do céu
      for (let x = -10; x <= 10; x++)
        for (let z = -10; z <= 1; z++) {
          if (Math.hypot(x / 10, z / 11) > 1.05) continue;
          c.bloco(c.em(x, -1, z), z > -2 && (x + z) % 3 === 0 ? "minecraft:mossy_cobblestone" : "minecraft:grass_block");
          c.bloco(c.em(x, -2, z), "minecraft:stone");
        }
      // o sol nasce no leste (+x): todos olham para lá
      for (const s of [-1, 1]) for (let y = 0; y < 2; y++) c.bloco(c.em(-1, y, s * 8 - 3), "minecraft:mossy_cobblestone");
      const roupas = ["samurai_lua", "mago_arquimago", "inverno", "rosa_negra", "dragao"];
      for (const [i, conjunto] of roupas.entries())
        await heroi(c, i === 2 ? 0.6 : 0, -3 + (i - 2) * 1.7, { sexo: i % 2 ? "f" : "m", conjunto, povo: ["herdeiro", "feerico", "shadar", "ventano", "mudapele"][i], olha: c.em(30, 1.6, -3 + (i - 2) * 1.7) });
    },
    fov: 55,
    // os cinco ficam no quadro até o fim
    camera: (c) => fixa([[-6, 1.2, -3, 4, 1.4, -3], [-7, 1.8, -3, 5, 1.8, -3], [-8, 3, -3, 12, 2.6, -3], [-9.5, 4.4, -3, 20, 3, -3]], c),
  },
];

startCinema(CENAS);
