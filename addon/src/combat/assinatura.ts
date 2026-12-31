/**
 * Efeito próprio de cada arma especial (0.13.18), conforme a raridade:
 *   comum: fio limpo | rara: cor no rastro | épica: também aura leve e espetáculo nos golpes grandes | lendária: tudo próprio.
 * O encantamento continua somando por cima. É só visual: não muda dano nem alcance.
 */
import { Player, Vector3, system } from "@minecraft/server";
import { RGBA, basisFromYaw, fx, log, norm, sound } from "../core/util";
import { Vfx, vfx } from "../core/vfx";
import { BLADE } from "./blade_paths";
import { LANCA_PONTA } from "./lanca_ponta";
import { PUNHO } from "./punho";
import { corteDe } from "./encantos";
import { faixaDoGolpe } from "./rastro_largo";
import type { Draw } from "./weaponfx";

interface Assinatura {
  /** cortes desenhados: fino nos golpes leves, largo nos grandes; estocada = efeito de ponta */
  fio: Vfx;
  corte: Vfx;
  estocada?: Vfx;
  cor: RGBA;
  luz: number;
  aura: (draw: Draw, pos: Vector3) => unknown;
  /** golpes grandes, quando a lâmina chega na frente; `chao` é o ponto à frente, na altura dos pés */
  grande: (p: Player, act: string, chao: Vector3) => void;
}
const CEU: RGBA = [0.62, 0.86, 1, 1];
const OURO: RGBA = [1, 0.86, 0.5, 1];
const NOITE: RGBA = [0.5, 0.68, 1, 1];
const SANGUE: RGBA = [1, 0.26, 0.24, 1];
const BRASA: RGBA = [1, 0.62, 0.22, 1];
const ESPELHO: RGBA = [0.86, 0.76, 1, 1];
const GELO: RGBA = [0.72, 0.94, 1, 1];
const PEDRA: RGBA = [0.5, 0.52, 0.46, 1];
const MAR: RGBA = [0.4, 0.92, 0.88, 1];
const ESPECTRO: RGBA = [0.45, 0.95, 0.9, 1];
const COROA: RGBA = [1, 0.78, 0.36, 1];
const RUNA: RGBA = [0.2, 0.85, 1, 1];
const CIANO: RGBA = [0.45, 0.95, 1, 1];
const ESTRELA: RGBA = [1, 0.96, 0.72, 1];
const BRONZE: RGBA = [0.86, 0.6, 0.28, 1];
const VIOLETA: RGBA = [0.65, 0.35, 1, 1];
const em = (o: Vector3, x: number, y: number, z: number): Vector3 => ({ x: o.x + x, y: o.y + y, z: o.z + z });

const frente = (p: Player) => basisFromYaw(p.getRotation().y).fwd;
/** (direita, cima, frente) a partir dos pés, no corpo de `p` */
export function noCorpoDe(p: Player, t: readonly number[]): Vector3 {
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  const l = p.location;
  return { x: l.x + right.x * t[0] + fwd.x * t[2], y: l.y + t[1] - (p.isSneaking ? 0.28 : 0), z: l.z + right.z * t[0] + fwd.z * t[2] };
}
/** a ponta da Espinha do Dragão no golpe `act` (lanca_ponta.ts): é dali que os jatos dela saem */
export const pontaDaLanca = (p: Player, act: string): Vector3 | undefined => (LANCA_PONTA[act] ? noCorpoDe(p, LANCA_PONTA[act]) : undefined);
/** o punho que bate no golpe de luva `act` (punho.ts): o vapor da Luva de Pistão sai dali */
export const punhoDaLuva = (p: Player, act: string): Vector3 | undefined => (PUNHO[act] ? noCorpoDe(p, PUNHO[act]) : undefined);
export const ASSINATURA: Record<string, Assinatura> = {
  "fendas:celeste_sword": {
    fio: "fio_ceu",
    corte: "corte_ceu",
    cor: CEU,
    luz: 5,
    aura: (draw, pos) => draw("fendas:twinkle", pos, { color: Math.random() < 0.25 ? OURO : CEU, count: 1, size: 0.11, life: 0.5, radius: 0.08 }),
    grande: (p, act, chao) => {
      const d = p.dimension;
      const giro = act.endsWith("_fin");
      const forte = act.endsWith("_charged");
      const c = giro ? p.location : chao;
      const f = frente(p);
      vfx(d, "onda_ceu", em(c, 0, 0.06, 0), f, { tam: giro ? 0.8 : forte ? 0.9 : 0.6 });
      if (!giro) vfx(d, "pilar_ceu", c, f, { tam: forte ? 0.75 : 0.5 });
      if (forte) for (const s of [-1, 1]) vfx(d, "estrela", em(c, f.z * s * 1.6, 0, -f.x * s * 1.6), f, { tam: 0.7 });
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * Math.PI * 2;
        const r = giro ? 2.1 : 0.9;
        fx(d, "fendas:twinkle", em(c, Math.cos(a) * r, giro ? 1 : 0.5 + (i % 3) * 0.4, Math.sin(a) * r), { color: i % 3 ? CEU : OURO, count: 1, size: 0.2, life: 0.6, radius: 0.1 });
      }
      fx(d, "fendas:feathers", em(c, 0, 1.2, 0), { color: [0.95, 0.98, 1, 1], count: forte ? 6 : 3, size: 0.16, speed: 0.9 });
      sound(d, "block.amethyst_block.chime", c, 0.9, 1.3);
    },
  },
  "fendas:runic_axe": {
    fio: "fio_runa",
    corte: "corte_runa",
    cor: RUNA,
    luz: 5,
    aura: (draw, pos) => draw("fendas:mote", pos, { color: RUNA, count: 1, size: 0.05, speed: 0.25, life: 0.6 }),
    grande: (p, act, chao) => {
      const d = p.dimension;
      const varre = act.endsWith("_fin") || act.endsWith("_charged");
      const f = frente(p);
      if (varre) {
        // o golpe varre: a pedra se levanta em leque
        vfx(d, "onda_runa", em(p.location, 0, 0.06, 0), f, { tam: 0.8 });
        for (const s of [-1, 0, 1]) vfx(d, "picos", em(p.location, f.x * 2 + f.z * s * 1.7, 0, f.z * 2 - f.x * s * 1.7), f, { tam: s ? 0.4 : 0.55 });
      } else {
        // crava: a fenda corre um pouco à frente
        vfx(d, "onda_runa", em(chao, 0, 0.06, 0), f, { tam: 0.55 });
        vfx(d, "picos", chao, f, { tam: 0.65 });
        for (const k of [1, 2]) system.runTimeout(() => p.isValid && void vfx(d, "fenda", em(chao, f.x * k * 1.1, 0.05, f.z * k * 1.1), f, { tam: 0.8 }), k);
      }
      fx(d, "fendas:shards", em(chao, 0, 0.2, 0), { color: [0.5, 0.52, 0.52, 1], count: 10, speed: 4, size: 0.11 });
      sound(d, "dig.deepslate", chao, 1, 0.6);
      sound(d, "block.amethyst_block.resonate", chao, 0.8, 0.6);
    },
  },
  "fendas:gale_spear": {
    fio: "fio_vento",
    corte: "corte",
    estocada: "broca",
    cor: [0.7, 1, 0.92, 1],
    luz: 5,
    aura: (draw, pos) => draw("fendas:mote", pos, { color: [0.7, 1, 0.92, 1], count: 1, size: 0.05, speed: 0.4, life: 0.5 }),
    grande: (p, act, chao) => {
      const d = p.dimension;
      const f = frente(p);
      const fim = act.endsWith("_fin");
      vfx(d, "onda", em(act.endsWith("_charged") ? p.location : chao, 0, 0.06, 0), f, { tam: 0.6 });
      if (fim) vfx(d, "funil", chao, f, { tam: 0.7 });
      fx(d, "fendas:burst", em(chao, 0, 1.1, 0), { color: [0.85, 1, 0.96, 1], count: 14, speed: 5, size: 0.07 });
      sound(d, "mob.breeze.wind_burst", chao, 0.6, 1.4);
    },
  },
  // ---- espadonas (0.13.35) ----
  "fendas:epitafio": {
    fio: "fio_espectro", corte: "corte_espectro", cor: ESPECTRO, luz: 4,
    aura: (draw, pos) => draw("fendas:mote", pos, { color: ESPECTRO, count: 1, size: 0.05, speed: 0.25, life: 0.9 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      const forte = act.endsWith("_charged");
      vfx(d, "onda_espectro", em(chao, 0, 0.06, 0), f, { tam: forte ? 1.2 : 0.8 });
      for (const s of forte ? [-1, 0, 1] : [0]) vfx(d, "lapide", em(chao, f.x * (s ? 1 : 1.8) + f.z * s * 1.9, 0, f.z * (s ? 1 : 1.8) - f.x * s * 1.9), f, { tam: s ? 0.6 : 0.8 });
      fx(d, "fendas:shards", em(chao, 0, 0.3, 0), { color: PEDRA, count: 18, speed: 6, size: 0.16 });
      sound(d, "mace.heavy_smash_ground", chao, 0.7, 0.7);
      sound(d, "block.bell.hit", chao, 0.5, 0.5);
    },
  },
  "fendas:sol_morto": {
    fio: "fio_coroa", corte: "corte_coroa", cor: COROA, luz: 8,
    aura: (draw, pos) => draw("fendas:embers", pos, { color: COROA, count: 1, size: 0.06, radius: 0.14 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      const forte = act.endsWith("_charged");
      vfx(d, "onda_coroa", em(chao, 0, 0.06, 0), f, { tam: forte ? 1.2 : 0.8 });
      vfx(d, "sol_negro", em(chao, 0, 1.4, 0), f, { tam: forte ? 0.55 : 0.35 });
      vfx(d, "pilar_coroa", chao, f, { tam: forte ? 0.8 : 0.5 });
      fx(d, "fendas:embers", em(chao, 0, 0.8, 0), { color: COROA, count: 14, radius: 1.1, size: 0.1 });
      sound(d, "mob.blaze.shoot", chao, 0.7, 0.45);
    },
  },
  // ---- espada curta e machadinha especiais (0.13.48) ----
  "fendas:rei_partido": {
    fio: "fio_runa", corte: "corte_runa", cor: CIANO, luz: 6,
    aura: (draw, pos) => draw("fendas:twinkle", pos, { color: Math.random() < 0.3 ? OURO : CIANO, count: 1, size: 0.08, life: 0.5, radius: 0.1 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      const forte = act.endsWith("_charged");
      vfx(d, "onda_runa", em(chao, 0, 0.06, 0), f, { tam: forte ? 0.9 : 0.6 });
      // a metade que falta risca o ar logo atrás
      system.runTimeout(() => p.isValid && void vfx(d, "risco_espelho", em(chao, 0, 1.1, 0), f, { rola: 34, tam: forte ? 0.8 : 0.55 }), 3);
      fx(d, "fendas:shards", em(chao, 0, 1, 0), { color: CIANO, count: 12, speed: 5, size: 0.1 });
      sound(d, "random.glass", chao, 0.6, 1.6);
    },
  },
  "fendas:asa_corvo": {
    fio: "cur_fio_corvo", corte: "corte_trevas", cor: VIOLETA, luz: 3,
    aura: (draw, pos) => draw("fendas:mote", pos, { color: VIOLETA, count: 1, size: 0.06, speed: 0.3, life: 0.8 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      const forte = act.endsWith("_charged");
      vfx(d, "onda_trevas", em(chao, 0, 0.06, 0), f, { tam: forte ? 0.9 : 0.6 });
      vfx(d, "cur_fio_corvo", em(chao, 0, 1.2, 0), f, { rola: -50, tam: forte ? 1 : 0.7 });
      // penas de sombra
      fx(d, "fendas:feathers", em(chao, 0, 1.1, 0), { color: VIOLETA, count: forte ? 8 : 4, size: 0.16, speed: 1 });
      sound(d, "mob.phantom.bite", chao, 0.5, 1.5);
    },
  },
  // ---- arsenal (0.13.34) ----
  "fendas:rosa_negra": {
    fio: "fio_sangue", corte: "corte_sangue", cor: SANGUE, luz: 3,
    aura: (draw, pos) => draw("fendas:embers", pos, { color: SANGUE, count: 1, size: 0.05, radius: 0.1 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      const forte = act.endsWith("_charged");
      for (const s of forte ? [-1, 0, 1] : [0]) vfx(d, "espinhos", em(chao, f.z * s * 1.4, 0, -f.x * s * 1.4), f, { tam: s ? 0.5 : 0.7 });
      vfx(d, "rosa", em(chao, 0, 0.1, 0), f, { tam: forte ? 0.8 : 0.5 });
      sound(d, "block.sweet_berry_bush.hurt", chao, 0.9, 0.7);
    },
  },
  "fendas:goela_fornalha": {
    fio: "fio_brasa", corte: "corte_brasa", cor: BRASA, luz: 9,
    aura: (draw, pos) => draw("fendas:embers", pos, { color: BRASA, count: 1, size: 0.07, radius: 0.12 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      const forte = act.endsWith("_charged");
      vfx(d, "explosao", em(chao, 0, 0.7, 0), f, { tam: forte ? 0.8 : 0.5 });
      vfx(d, "onda_brasa", em(chao, 0, 0.06, 0), f, { tam: forte ? 0.95 : 0.65 });
      fx(d, "fendas:embers", em(chao, 0, 0.8, 0), { color: BRASA, count: 14, radius: 1, size: 0.1 });
      sound(d, "mob.blaze.shoot", chao, 0.7, 0.6);
    },
  },
  "fendas:estilhaco": {
    fio: "fio_espelho", corte: "corte_espelho", estocada: "broca_aco", cor: ESPELHO, luz: 4,
    aura: (draw, pos) => draw("fendas:twinkle", pos, { color: ESPELHO, count: 1, size: 0.07, life: 0.4, radius: 0.12 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      // o reflexo repete o golpe do outro lado
      vfx(d, "caco", em(chao, f.x * 1.2, 0, f.z * 1.2), { x: -f.x, y: 0, z: -f.z }, { tam: act.endsWith("_charged") ? 0.95 : 0.7 });
      system.runTimeout(() => p.isValid && void vfx(d, "risco_espelho", em(chao, 0, 1.1, 0), f, { rola: -40, tam: 0.8 }), 3);
      fx(d, "fendas:shards", em(chao, 0, 1, 0), { color: ESPELHO, count: 9, speed: 5, size: 0.1 });
      sound(d, "random.glass", chao, 0.6, 1.4);
    },
  },
  // foices lendárias (0.16.2): só a cor e o brilho no golpe; as técnicas próprias esperam o Luis
  "fendas:colheita_estrelas": {
    fio: "fio_ceu", corte: "corte_ceu", cor: ESTRELA, luz: 7,
    aura: (draw, pos) => Math.random() < 0.5 && draw("fendas:twinkle", pos, { color: ESTRELA, count: 1, size: 0.06, speed: 0.2, life: 0.9 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      vfx(d, "onda", em(act.endsWith("_charged") ? p.location : chao, 0, 0.06, 0), f, { tam: act.endsWith("_charged") ? 1.1 : 0.65 });
      fx(d, "fendas:twinkle", em(chao, 0, 1.1, 0), { color: ESTRELA, count: 14, size: 0.14, life: 0.9, radius: 1.4 });
      sound(d, "random.orb", chao, 0.5, 0.6);
    },
  },
  "fendas:ultimo_sineiro": {
    fio: "fio_coroa", corte: "corte_coroa", cor: BRONZE, luz: 3,
    aura: (draw, pos) => Math.random() < 0.3 && draw("fendas:mote", pos, { color: BRONZE, count: 1, size: 0.05, speed: 0.2, life: 0.8 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      vfx(d, "onda", em(act.endsWith("_charged") ? p.location : chao, 0, 0.06, 0), f, { tam: act.endsWith("_charged") ? 1.1 : 0.65 });
      fx(d, "fendas:ring", em(chao, 0, 0.1, 0), { color: BRONZE, radius: 2, count: 28 });
      sound(d, "block.bell.hit", chao, 0.9, 0.6);
    },
  },
  "fendas:ceifa_inverno": {
    fio: "fio_gelo", corte: "corte_gelo", cor: GELO, luz: 4,
    aura: (draw, pos) => draw("fendas:mote", pos, { color: GELO, count: 1, size: 0.05, speed: 0.2, life: 0.8 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      const forte = act.endsWith("_charged");
      vfx(d, "onda_gelo", em(forte ? p.location : chao, 0, 0.06, 0), f, { tam: forte ? 1.1 : 0.65 });
      for (const s of forte ? [-1, 0, 1] : [0]) vfx(d, "cristal", em(chao, f.z * s * 1.7, 0, -f.x * s * 1.7), f, { tam: s ? 0.45 : 0.6 });
      fx(d, "fendas:mist", em(chao, 0, 0.5, 0), { color: [0.85, 0.96, 1, 0.4], count: 5, radius: 1.4 });
      sound(d, "random.glass", chao, 0.7, 0.7);
    },
  },
  "fendas:punho_colosso": {
    fio: "fio_aco", corte: "corte_aco", cor: PEDRA, luz: 3,
    aura: (draw, pos) => Math.random() < 0.4 && draw("fendas:mote", pos, { color: BRASA, count: 1, size: 0.05, speed: 0.3, life: 0.6 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      const forte = act.endsWith("_charged");
      vfx(d, "onda_terra", em(chao, 0, 0.06, 0), f, { tam: forte ? 1.2 : 0.8 });
      vfx(d, "picos_terra", chao, f, { tam: forte ? 0.75 : 0.5 });
      if (forte) vfx(d, "punho_sobe", em(chao, f.x * 1.2, 0, f.z * 1.2), f, { tam: 0.6 });
      fx(d, "fendas:shards", em(chao, 0, 0.3, 0), { color: PEDRA, count: 20, speed: 6, size: 0.17 });
      sound(d, "mace.heavy_smash_ground", chao, 0.7, 0.6);
    },
  },
  "fendas:luvas_pistao": {
    fio: "fio_aco", corte: "corte_aco", estocada: "broca_aco", cor: CIANO, luz: 4,
    aura: (draw, pos) => Math.random() < 0.3 && draw("fendas:mote", pos, { color: CIANO, count: 1, size: 0.05, speed: 0.3, life: 0.5 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      const forte = act.endsWith("_charged");
      // um jato curto de vapor sai do punho
      const punho = punhoDaLuva(p, act) ?? em(p.location, f.x * 1.1, 1.2, f.z * 1.1);
      vfx(d, "luv_jato_vapor", punho, f, { tam: forte ? 0.5 : 0.3 });
      vfx(d, "luv_vapor", punho, f, { tam: forte ? 1 : 0.65 });
      if (forte) vfx(d, "luv_argola_vapor", punho, f, { tam: 1 });
      fx(d, "fendas:smoke", punho, { color: [0.94, 0.97, 0.98, 0.5], count: 5, radius: 0.6, size: 0.4, speed: 1 });
      sound(d, "random.fizz", chao, 0.7, 1.2);
    },
  },
  "fendas:espinha_dragao": {
    fio: "fio_sangue", corte: "corte_sangue", estocada: "broca_sangue", cor: SANGUE, luz: 5,
    aura: (draw, pos) => draw("fendas:embers", pos, { color: SANGUE, count: 1, size: 0.05, radius: 0.1 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      const forte = act.endsWith("_charged");
      vfx(d, "jato", pontaDaLanca(p, act) ?? em(p.location, f.x * 1.6, 1.15, f.z * 1.6), f, { tam: forte ? 0.7 : 0.5 });
      vfx(d, "onda_sangue", em(chao, 0, 0.06, 0), f, { tam: forte ? 0.9 : 0.6 });
      sound(d, "mob.enderdragon.growl", chao, 0.35, 1.8);
    },
  },
  "fendas:coral_abissal": {
    fio: "fio_mar", corte: "corte_mar", estocada: "broca_mar", cor: MAR, luz: 6,
    aura: (draw, pos) => draw("fendas:mote", pos, { color: MAR, count: 1, size: 0.06, speed: 0.3, life: 0.7 }),
    grande: (p, act, chao) => {
      const d = p.dimension, f = frente(p);
      const forte = act.endsWith("_charged");
      vfx(d, "onda_mar", em(chao, 0, 0.06, 0), f, { tam: forte ? 1 : 0.65 });
      for (const s of forte ? [-1, 1] : [1]) vfx(d, "tentaculo", em(chao, f.z * s * 1.2, 0, -f.x * s * 1.2), { x: f.z * s, y: 0, z: -f.x * s }, { tam: 0.6 });
      fx(d, "fendas:burst", em(chao, 0, 0.8, 0), { color: MAR, count: 16, speed: 5, size: 0.08 });
      sound(d, "random.splash", chao, 0.7, 0.9);
    },
  },
  "fendas:noctambula": {
    fio: "fio_noite",
    corte: "corte_noite",
    cor: NOITE,
    luz: 4,
    aura: (draw, pos) => draw("fendas:twinkle", pos, { color: Math.random() < 0.3 ? [1, 1, 1, 1] : NOITE, count: 1, size: 0.08, life: 0.6, radius: 0.1 }),
    grande: (p, act, chao) => {
      const d = p.dimension;
      const f = frente(p);
      const forte = act.endsWith("_charged");
      // o ar demora a perceber que foi cortado
      for (const [k, r] of [[0, 14], [2, -22], [4, 38]] as [number, number][])
        system.runTimeout(() => p.isValid && void vfx(d, "risco_noite", em(chao, f.x * 0.6, 1.1, f.z * 0.6), f, { rola: r, tam: forte ? 0.95 : 0.7 }), k);
      vfx(d, "onda_noite", em(chao, 0, 0.06, 0), f, { tam: forte ? 0.75 : 0.5 });
      fx(d, "fendas:twinkle", em(chao, 0, 1, 0), { color: NOITE, count: 10, size: 0.14, life: 0.8, radius: 1.1 });
      sound(d, "block.amethyst_block.chime", chao, 0.8, 1.7);
    },
  },
  "fendas:dawn_mace": {
    fio: "fio_ouro",
    corte: "corte_ouro",
    cor: OURO,
    luz: 6,
    aura: (draw, pos) => draw("fendas:mote", pos, { color: OURO, count: 1, size: 0.05, speed: 0.3, life: 0.6 }),
    grande: (p, act, chao) => {
      const d = p.dimension;
      const f = frente(p);
      const forte = act.endsWith("_charged");
      vfx(d, "raios", em(chao, 0, 0.05, 0), f, { tam: forte ? 0.95 : 0.7 });
      vfx(d, "onda_ouro", em(chao, 0, 0.08, 0), f, { tam: forte ? 1 : 0.7 });
      if (!act.endsWith("_fin")) vfx(d, "pilar_ouro", chao, f, { tam: forte ? 0.75 : 0.5 });
      fx(d, "fendas:shards", em(chao, 0, 0.2, 0), { color: [0.5, 0.5, 0.48, 1], count: 8, speed: 4, size: 0.1 });
      sound(d, "block.bell.hit", chao, 0.7, 1.1);
    },
  },
};

/**
 * O corte desenhado de cada golpe, na inclinação em que a lâmina passa (BLADE, por tick).
 * Especiais: fio nos leves e corte largo nos grandes. Comuns: só um fio de aço nos grandes, para não poluir.
 * Comum encantada: o corte do encantamento (encantos.ts) em todo golpe.
 */
export function cortaOAr(p: Player, act: string, item: string | undefined, impacto: number) {
  const a = ASSINATURA[item ?? ""];
  const g = act.slice(act.indexOf("_") + 1);
  const grande = /^(fin|heavy|charged)$/.test(g);
  const enc = a ? undefined : corteDe(p);
  if (act.startsWith("gl_")) {
    // soco: sempre para a frente do punho, nunca um corte
    const f = frente(p), d = enc ? 0.6 : 0.95;
    const qual = a ? (a.estocada ?? "broca_aco") : enc ? enc.estocada : grande ? "broca_aco" : "luv_impacto";
    const sai = (onde: Vector3) => vfx(p.dimension, qual, onde, f, { tam: enc ? enc.tam(grande) * 1.8 : grande ? 0.62 : 0.42 });
    // na Luva de Pistão o efeito nasce no punho, então espera o braço chegar (o golpe é pedido 3 ticks antes do impacto)
    if (item === "fendas:luvas_pistao" && PUNHO[act]) system.runTimeout(() => p.isValid && void sai(punhoDaLuva(p, act)!), Math.min(3, Math.max(0, impacto)));
    else sai(em(p.location, f.x * d, 1.2, f.z * d));
    return;
  }
  if (act.startsWith("f_") || (!a && !grande && !enc)) return;
  if (faixaDoGolpe(p, act)) return; // final e carregado: o rastro largo toma o lugar do corte
  const c = BLADE[act];
  const k = impacto - 1;
  if (!c || k < 2 || k >= c.length) return;
  try {
    // no impacto: para onde a ponta vai (v) e para onde a lâmina aponta (l), em direita, cima, frente
    const [i, j, q] = [c[k - 2], c[k], c[k - 1]];
    const v = norm({ x: j[3] - i[3], y: j[4] - i[4], z: j[5] - i[5] });
    const l = norm({ x: q[3] - q[0], y: q[4] - q[1], z: q[5] - q[2] });
    const f = frente(p);
    if (v.x * l.x + v.y * l.y + v.z * l.z > 0.68) {
      // estocada: o ar gira em volta da ponta
      const e = a ? a.estocada : (enc?.estocada ?? ("broca_aco" as const));
      // a do encantamento é a própria aura deitada para a frente, saindo da mão
      const d = enc ? 0.6 : 1.3;
      const sai = (onde: Vector3) => e && vfx(p.dimension, e, onde, f, { tam: enc ? enc.tam(grande) * 1.8 : grande ? 0.62 : 0.36 });
      // o jato da Espinha nasce na ponta, então espera a lâmina chegar (o corte é pedido 3 ticks antes do impacto)
      if (item === "fendas:espinha_dragao" && LANCA_PONTA[act]) system.runTimeout(() => p.isValid && void sai(pontaDaLanca(p, act)!), Math.min(3, Math.max(0, impacto)));
      else sai(em(p.location, f.x * d, 1.15, f.z * d));
      return;
    }
    // o plano do corte contém as duas: a normal dele dá a inclinação (0 = deitado da direita para a esquerda, 90 = de cima para baixo)
    const rola = (Math.atan2(v.z * l.y - v.y * l.z, v.z * l.x - v.x * l.z) * 180) / Math.PI;
    vfx(p.dimension, a ? (grande ? a.corte : a.fio) : (enc?.qual ?? "fio_aco"), em(p.location, f.x * 0.3, 1.1, f.z * 0.3), f, { rola, tam: a ? (grande ? 1.05 : 0.85) : (enc?.tam(grande) ?? 0.85) });
  } catch (e) {
    log("corte desenhado falhou", act, String(e));
  }
}

/** chamado no instante em que a lâmina chega, acertando ou não */
export function espetaculo(p: Player, act: string, item: string | undefined) {
  const a = ASSINATURA[item ?? ""];
  if (!a || !/_(fin|heavy|charged)$/.test(act)) return;
  try {
    const { fwd } = basisFromYaw(p.getRotation().y);
    a.grande(p, act, em(p.location, fwd.x * 1.7, 0, fwd.z * 1.7));
  } catch (e) {
    log("efeito da arma falhou", String(e));
  }
}
