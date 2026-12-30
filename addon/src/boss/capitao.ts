/**
 * Luta do Capitão Bandido (chefe elite), pelas regras de docs/CHEFES.md: um duelo sujo, rápido e com fintas.
 * Fase 1: três cortes, finta, investida, recuo com punhal e aparar.
 * Fase 2 (55%): areia nos olhos e um arqueiro que muda de telhado.
 * Abaixo de 20%, uma vez: combo, finta e investida emendados, e ele fica ofegante.
 * Cada golpe é uma linha do tempo que morre se ele cair, mudar de fase ou quebrar a postura.
 */
import { Block, Entity, Player, Vector3, system } from "@minecraft/server";
import { chao, empurra } from "../classes/golpe_util";
import { cinzasTeste } from "../classes/cinzas2";
import { getMarks, hurtHooks } from "../combat/combat";
import { getRT } from "../combat/state";
import { RGBA, add, dealDamage, distXZ, fx, health, living, log, mul, norm, now, playersNear, rand, showTitle, sound, sub, up } from "../core/util";
import { defendeu, golpe } from "../combat/guarda_dados";
import { vfx } from "../core/vfx";
import { spawnMob } from "../realm/mobs";
import { alvoDaVez, esqueceChefe } from "./coop";
import { antiaereo, voadores } from "./antiaereo";

const ACO: RGBA = [0.78, 0.8, 0.84, 1];
const PO: RGBA = [0.62, 0.52, 0.36, 0.85];
const COURO: RGBA = [0.45, 0.3, 0.18, 0.9];
const LARANJA: RGBA = [1, 0.58, 0.18, 1];
const VIGIA = "§6Vigia do Capitão";
const CEU: Vector3 = { x: 0, y: 0, z: 1 };

/** dano antes dos multiplicadores (faixa e tipo do mob): leve 8, forte 12 */
export const DANO = { corte: 8, ultimoCorte: 12, finta: 12, investida: 12, punhal: 8, aparar: 4, flecha: 7 };
const FASE2_PRAZO_NO_ALTO = 400; // 20 s: depois disso o arqueiro desce e não foge mais
const CHAMAR_DE_NOVO = 500; // 25 s
const AREIA_RECARGA = 240; // 12 s
const CEGUEIRA = 30; // 1,5 s

export type Golpe = "combo" | "finta" | "investida" | "punhal" | "aparar" | "areia" | "assobio" | "desespero";
interface Arqueiro {
  e: Entity;
  id: string;
  nasceu: number;
  posto: Vector3;
  alto: boolean;
  pulando: boolean;
  mirando: boolean;
  tiros: number;
  tiroEm: number;
  movidoEm: number;
}
interface Luta {
  e: Entity;
  fase: number;
  dir: Vector3; // direção travada: a IA do jogo gira o corpo no meio do golpe
  vez: number; // muda a cada golpe: passos antigos deixam de valer
  ocupadoAte: number; // golpe e brecha em andamento
  livreEm: number;
  golpe?: Golpe;
  ultimo?: Golpe;
  alvo?: string;
  recarga: Partial<Record<Golpe, number>>;
  vistoEm: number;
  apresentado?: boolean;
  aberto?: boolean;
  seguidos: number; // golpes que ele levou sem pausa
  levouEm: number;
  desespero: boolean;
  arq?: Arqueiro;
  chamadas: number;
  chamarEm: number;
  postos: Vector3[]; // pontos altos achados em volta
  procurando?: boolean;
  tiroAte: number; // até quando pode haver flecha no ar
  areiaAte: number; // até quando a areia está saindo ou cegando
  bruto: Map<string, number>; // jogador -> quando levou o último golpe
}
const lutas = new Map<string, Luta>();
/** o que aconteceu, para o teste */
export const capTeste = { lutas, feitos: [] as string[], tempos: [] as [string, number][], pausa: false, semTiro: false, semSorte: false, fala: false };
const conta = (s: string) => void (capTeste.feitos.length < 400 && capTeste.feitos.push(s));
const marca = (s: string, t = now()) => void (capTeste.tempos.length < 400 && capTeste.tempos.push([s, t]));

/** as ações 10 a 20 são dos clipes novos: enquanto a entidade não aceitar o número, volta à pose parada */
function setAcao(e: Entity, n: number) {
  try {
    e.setProperty("fendas:acao", n);
  } catch {
    try {
      e.setProperty("fendas:acao", 0);
    } catch {}
  }
}
const alvos = (e: Entity, r: number): Player[] => playersNear(e.dimension, e.location, r).filter((p) => living(p));
const porDistancia = (e: Entity, ps: Player[]) => ps.sort((a, b) => distXZ(a.location, e.location) - distXZ(b.location, e.location));
const rumoA = (e: Entity, q: Vector3): Vector3 => norm({ x: q.x - e.location.x, y: 0, z: q.z - e.location.z });
const guinada = (d: Vector3) => ({ x: 0, y: (Math.atan2(-d.x, d.z) * 180) / Math.PI });
const vira = (e: Entity, L: Luta, d: Vector3) => e.setRotation(guinada((L.dir = d)));
const trava = (e: Entity, L: Luta) => (e.setRotation(guinada(L.dir)), L.dir);
function frente(e: Entity): Vector3 {
  const y = (e.getRotation().y * Math.PI) / 180;
  return { x: -Math.sin(y), y: 0, z: Math.cos(y) };
}
const parado = (e: Entity, t: number) => e.addEffect("slowness", Math.max(1, t), { amplifier: 9, showParticles: false });
/** bloco de luz dos clarões não é parede nem chão */
const vago = (b?: Block) => !!b && (b.isAir || /^(fendas:luz_|minecraft:light_block)/.test(b.typeId));
/** nada sólido entre os dois pontos */
function livre(e: Entity, a: Vector3, b: Vector3): boolean {
  try {
    const d = sub(b, a);
    const l = Math.hypot(d.x, d.y, d.z);
    if (l < 0.1) return true;
    const h = e.dimension.getBlockFromRay(a, norm(d), { maxDistance: l, includePassableBlocks: false, includeLiquidBlocks: false });
    return !h || vago(h.block);
  } catch {
    return false;
  }
}
/** há piso logo abaixo (degrau de no máximo 1) e espaço para o corpo */
function cabe(e: Entity, q: Vector3): boolean {
  try {
    const d = sub(q, e.location);
    for (const h of [1.2, 2.2]) if (!livre(e, up(e.location, h), add(up(e.location, h), mul(norm(d), distXZ(q, e.location) + 0.7)))) return false;
    return !!e.dimension.getBlockFromRay(up(q, 1), { x: 0, y: -1, z: 0 }, { maxDistance: 2.6, includePassableBlocks: false });
  } catch {
    return false;
  }
}
/** um passo com os pés no chão: para na parede e na borda */
function passo(e: Entity, L: Luta, d: Vector3, quanto: number): boolean {
  const q = add(e.location, mul(d, quanto));
  if (!cabe(e, q)) return false;
  e.teleport(chao(e.dimension, q), { rotation: guinada(L.dir) });
  return true;
}
function poeira(e: Entity, p: Vector3, n = 10) {
  fx(e.dimension, "fendas:burst", up(p, 0.2), { color: PO, count: n, speed: 3, size: 0.12 });
}
/** passo da linha do tempo do golpe atual */
function em(e: Entity, L: Luta, t: number, f: () => void) {
  const v = L.vez;
  system.runTimeout(() => {
    if (L.vez !== v || !living(e)) return;
    if (now() < getMarks(e).stunUntil) return cancela(e, L);
    try {
      f();
    } catch (x) {
      log("capitão: passo falhou", String(x));
    }
  }, Math.max(1, t));
}
function cancela(e: Entity, L: Luta) {
  L.vez++;
  L.aberto = false;
  L.golpe = undefined;
  L.ocupadoAte = 0;
  L.livreEm = Math.max(now() + 10, getMarks(e).stunUntil);
  setAcao(e, 0);
}
/** acompanha o alvo de t0 até `antes` ticks antes do golpe (no instante `bate`) e trava */
function mira(e: Entity, L: Luta, alvo: Player, t0: number, bate: number, antes: number) {
  for (let t = t0 + 1; t <= bate - antes; t += 2) em(e, L, t, () => living(alvo) && vira(e, L, rumoA(e, alvo.location)));
}
/** fim de golpe grande: a brecha do jogador */
function fecha(e: Entity, L: Luta, t: number, brecha: number) {
  em(e, L, t, () => {
    setAcao(e, 19);
    L.aberto = true;
    conta("brecha");
    parado(e, brecha);
  });
  em(e, L, t + brecha, () => {
    L.aberto = false;
    L.golpe = undefined;
    setAcao(e, 0);
  });
  L.ocupadoAte = now() + t + brecha;
  L.livreEm = L.ocupadoAte + (L.fase >= 1 ? 6 : 10);
}
/** fim de golpe pequeno: sem brecha */
function encerra(e: Entity, L: Luta, t: number) {
  em(e, L, t, () => {
    L.golpe = undefined;
    setAcao(e, 0);
  });
  L.ocupadoAte = now() + t;
  L.livreEm = L.ocupadoAte + (L.fase >= 1 ? 8 : 12);
}
const safou = (p: Player) => now() < getRT(p).dodgeUntil || now() < (cinzasTeste.espera.get(p.id)?.ate ?? 0);
function acerta(L: Luta, fonte: Entity | undefined, p: Player, d: number, dir: Vector3, forca: number, alto: number, oque: string): boolean {
  // o jogo descarta o dano que chega menos de meio segundo depois do anterior: o golpe espera a vez dele (3 ticks no combo).
  // Mandar a soma, como antes, só passava às vezes (medido em 24/12)
  const t = now();
  const vez = Math.max(t, (L.bruto.get(p.id) ?? -99) + 10);
  if (vez - t > 9 || safou(p)) return false;
  L.bruto.set(p.id, vez);
  const bate = () => {
    if (!living(p)) return;
    // o jogo responde "acertou" mesmo quando a esquiva cancela: quem se safou não é empurrado
    const saiu = safou(p);
    if (!golpe("capitao:" + oque, () => dealDamage(p, d, fonte && living(fonte) ? fonte : undefined, "entityAttack")) || saiu || defendeu(p)) return;
    conta("acerto:" + oque);
    if (forca || alto) empurra(p, dir, forca, alto);
    fx(p.dimension, "fendas:burst", up(p.location, 1), { color: LARANJA, count: 8, speed: 4, size: 0.08 });
  };
  if (vez === t) bate();
  else system.runTimeout(bate, vez - t);
  return true;
}
/** quem está no leque à frente, sem parede no meio; `abre` é o cosseno mínimo, `colado` conta de qualquer lado */
function noLeque(e: Entity, d: Vector3, alcance: number, abre: number, colado = 0): Player[] {
  return alvos(e, alcance + 0.3).filter((p) => {
    const r = rumoA(e, p.location);
    if (Math.abs(p.location.y - e.location.y) > 2.5) return false;
    if (distXZ(p.location, e.location) > colado && r.x * d.x + r.z * d.z < abre) return false;
    return livre(e, up(e.location, 1.5), up(p.location, 1));
  });
}
const f3 = (q: Vector3) => `${q.x.toFixed(1)},${q.y.toFixed(1)},${q.z.toFixed(1)}`;
/** flecha ou punhal: voa em linha, para na parede */
function voo(L: Luta, fonte: Entity, de: Vector3, dir: Vector3, vel: number, dano: number, oque: "punhal" | "flecha") {
  const dim = fonte.dimension;
  let pos = de;
  let k = 0;
  const bola = oque === "punhal" ? vfx(dim, "punhal", de, dir, { tam: 0.7 }) : undefined;
  const id = system.runInterval(() => {
    try {
      const q = add(pos, mul(dir, vel));
      const parede = dim.getBlockFromRay(pos, dir, { maxDistance: Math.max(1, vel), includePassableBlocks: false, includeLiquidBlocks: false });
      // quem está antes da parede é atingido primeiro: a flecha que chega aos pés já encostaria no chão
      const ate = parede && !vago(parede.block) ? Math.hypot(parede.faceLocation.x + parede.block.location.x - pos.x, parede.faceLocation.y + parede.block.location.y - pos.y, parede.faceLocation.z + parede.block.location.z - pos.z) / vel : 9;
      for (const f of [0.34, 0.67, 1]) {
        if (f > ate + 0.2) break;
        const m = add(pos, mul(dir, vel * f));
        const p = playersNear(dim, up(m, -1), 2.2).find((x) => living(x) && distXZ(x.location, m) < 0.7 && m.y > x.location.y - 0.2 && m.y < x.location.y + 2.1);
        if (p) {
          const foi = acerta(L, fonte, p, dano, dir, 0.25, 0.1, oque);
          if (capTeste.fala) log("[voo]", oque, "chegou", foi, "espera", (L.bruto.get(p.id) ?? 0) - now(), "esquiva", getRT(p).dodgeUntil - now());
          return fim();
        }
      }
      if (++k > 30 || ate < 1) {
        if (capTeste.fala) log("[voo]", oque, "parou no passo", k, parede?.block.typeId ?? "longe demais", "em", f3(pos), "de", f3(de), "rumo", f3(dir), "| jogadores", playersNear(dim, pos, 30).map((x) => f3(x.location)).join(" ; "));
        return fim();
      }
      pos = q;
      if (bola?.isValid) bola.teleport(q);
      fx(dim, "fendas:streak", q, { color: oque === "punhal" ? ACO : COURO, dir, radius: 1.2, size: 0.09, life: 0.15 });
    } catch (err) {
      log("projétil do capitão falhou", oque, String(err)); // engolir aqui escondeu punhal e flecha que nunca acertavam
      fim();
    }
  }, 1);
  const fim = () => {
    system.clearRun(id);
    try {
      bola?.isValid && bola.remove();
    } catch {}
  };
}

// ======================= golpes =======================
// cada um é escrito a partir de `t0` e devolve quando termina, para a sequência desesperada emendar
type Passo = (e: Entity, L: Luta, alvo: Player, t0: number) => number;

/** três cortes (0,10, 0,45 e 0,95 s do clipe): esquive de cada um, recue ou passe para as costas */
const combo: Passo = (e, L, alvo, t0) => {
  const dim = e.dimension;
  em(e, L, t0, () => {
    setAcao(e, 10);
    parado(e, 34);
    vira(e, L, rumoA(e, alvo.location));
    sound(dim, "mob.vindicator.ambient", e.location, 0.8, 1.2);
  });
  const cortes = [t0 + 12, t0 + 19, t0 + 29];
  mira(e, L, alvo, t0, cortes[0], 5);
  mira(e, L, alvo, cortes[0], cortes[1], 5);
  mira(e, L, alvo, cortes[1] + 1, cortes[2], 5);
  em(e, L, t0 + 10, () => setAcao(e, 11));
  cortes.forEach((t, i) => {
    const fim = i === 2;
    em(e, L, t - 1, () => passo(e, L, trava(e, L), distXZ(alvo.location, e.location) > 2.2 ? 0.7 : 0));
    em(e, L, t, () => {
      const d = trava(e, L);
      const c = add(e.location, mul(d, 1.6));
      vfx(dim, "cap_corte", up(c, 1.3), d, { rola: [24, -150, 70][i], tam: fim ? 1.6 : 1.2 });
      sound(dim, "item.trident.throw", c, 0.8, fim ? 0.9 : 1.4);
      for (const p of noLeque(e, d, 3.6, 0.35, 1.2)) acerta(L, e, p, fim ? DANO.ultimoCorte : DANO.corte, d, fim ? 0.8 : 0.15, fim ? 0.25 : 0, "combo");
    });
  });
  return t0 + 34;
};

/** começa igual ao combo, segura uma pausa irregular e só então estoca: espere o brilho */
const finta: Passo = (e, L, alvo, t0) => {
  const dim = e.dimension;
  const pausa = rand.int(6, 14);
  const bate = t0 + 10 + pausa + 2;
  em(e, L, t0, () => {
    setAcao(e, 12);
    parado(e, bate - t0 + 7);
    vira(e, L, rumoA(e, alvo.location));
    sound(dim, "mob.vindicator.ambient", e.location, 0.8, 1.2); // o mesmo aviso do combo
    conta("pausa:" + pausa);
  });
  mira(e, L, alvo, t0, bate, 6); // trava junto com o brilho
  em(e, L, bate - 6, () => {
    // o "agora vai": um brilho na lâmina e o estalo do aço
    const d = trava(e, L);
    const p = up(add(e.location, mul(d, 0.8)), 1.6);
    vfx(dim, "enc_brilho", p, d, { tam: 1.3 });
    fx(dim, "fendas:twinkle", p, { color: LARANJA, count: 1, size: 0.4, life: 0.25 });
    sound(dim, "random.anvil_land", p, 0.5, 2);
    conta("brilho");
  });
  em(e, L, bate - 2, () => (setAcao(e, 13), void trava(e, L)));
  em(e, L, bate, () => {
    const d = trava(e, L);
    if (distXZ(alvo.location, e.location) > 2.4) passo(e, L, d, 1.2);
    vfx(dim, "cap_estocada", up(add(e.location, mul(d, 2.6)), 1.3), d, { tam: 1.1 });
    sound(dim, "item.trident.riptide_1", e.location, 0.8, 1.5);
    for (const p of noLeque(e, d, 4.8, 0.82, 1)) acerta(L, e, p, DANO.finta, d, 0.9, 0.25, "finta");
  });
  return bate + 7;
};

/** corre em linha reta contra quem se afasta: saia para o lado */
const investida: Passo = (e, L, alvo, t0) => {
  const dim = e.dimension;
  const corre = t0 + 16;
  em(e, L, t0, () => {
    setAcao(e, 3);
    parado(e, 16);
    vira(e, L, rumoA(e, alvo.location));
    sound(dim, "mob.pillager.celebrate", e.location, 1, 0.9);
    poeira(e, e.location);
  });
  mira(e, L, alvo, t0, corre, 4);
  const ja = new Set<string>();
  let parou = false;
  em(e, L, corre, () => {
    setAcao(e, 4);
    e.removeEffect("slowness");
    sound(dim, "item.trident.riptide_2", e.location, 0.9, 1);
    conta("investida");
  });
  for (let k = 1; k <= 8; k++)
    em(e, L, corre + k, () => {
      const d = L.dir;
      if (parou) return;
      if (!passo(e, L, d, 1.25)) {
        parou = true;
        poeira(e, e.location, 16);
        return e.clearVelocity();
      }
      poeira(e, e.location, 5);
      if (k % 2) vfx(dim, "cap_estocada", up(e.location, 1.2), d, { tam: 0.8 });
      for (const p of alvos(e, 2.1)) {
        if (ja.has(p.id) || !livre(e, up(e.location, 1.5), up(p.location, 1))) continue;
        ja.add(p.id);
        acerta(L, e, p, DANO.investida, d, 1.1, 0.3, "investida");
      }
    });
  em(e, L, corre + 9, () => parado(e, 8));
  return corre + 10;
};

/** salta para trás e arremessa o punhal: saia da linha */
const punhal: Passo = (e, L, alvo, t0) => {
  const dim = e.dimension;
  const solta = t0 + 15;
  let para: Vector3 = up(alvo.location, 1);
  em(e, L, t0, () => {
    setAcao(e, 14);
    parado(e, 20);
    vira(e, L, rumoA(e, alvo.location));
    poeira(e, e.location, 14);
    sound(dim, "mob.enderdragon.flap", e.location, 0.5, 1.6);
  });
  for (let k = 1; k <= 8; k++)
    em(e, L, t0 + k, () => {
      if (distXZ(alvo.location, e.location) < 8) passo(e, L, mul(L.dir, -1), 0.5);
    });
  em(e, L, t0 + 9, () => {
    setAcao(e, 18);
    sound(dim, "random.anvil_land", e.location, 0.3, 1.9);
  });
  for (let t = t0 + 9; t <= solta - 5; t++)
    em(e, L, t, () => {
      if (!living(alvo)) return;
      vira(e, L, rumoA(e, alvo.location));
      para = up(alvo.location, 1);
    });
  em(e, L, solta, () => {
    trava(e, L);
    const de = add(up(e.location, 1.5), mul(L.dir, 0.8));
    sound(dim, "item.trident.throw", de, 0.9, 1.7);
    conta("punhal");
    voo(L, e, de, norm(sub(para, de)), 1.1, DANO.punhal, "punhal");
  });
  return t0 + 20;
};

/** apara e empurra quem bate sem parar */
const aparar: Passo = (e, L, alvo, t0) => {
  const dim = e.dimension;
  em(e, L, t0, () => {
    setAcao(e, 20);
    parado(e, 10);
    vira(e, L, rumoA(e, alvo.location));
    sound(dim, "random.anvil_land", e.location, 0.9, 1.3);
    fx(dim, "fendas:shards", up(add(e.location, mul(L.dir, 0.9)), 1.4), { color: ACO, count: 10, speed: 4, size: 0.09 });
  });
  em(e, L, t0 + 6, () => {
    const d = trava(e, L);
    vfx(dim, "cap_corte", up(add(e.location, mul(d, 1.3)), 1.2), d, { rola: 90, tam: 0.9 });
    sound(dim, "item.shield.block", e.location, 1, 0.9);
    for (const p of noLeque(e, d, 3.4, 0.4, 1.2)) acerta(L, e, p, DANO.aparar, d, 1.5, 0.25, "aparar");
  });
  return t0 + 10;
};

/** areia nos olhos: leque curto à frente; esquive, vá para o lado ou fique atrás */
const areia: Passo = (e, L, alvo, t0) => {
  const dim = e.dimension;
  const solta = t0 + 14;
  em(e, L, t0, () => {
    setAcao(e, 15);
    parado(e, 20);
    vira(e, L, rumoA(e, alvo.location));
    sound(dim, "dig.sand", e.location, 1, 0.7);
    fx(dim, "fendas:burst", up(e.location, 0.2), { color: PO, count: 14, speed: 1.2, size: 0.1 });
  });
  em(e, L, t0 + 6, () => sound(dim, "dig.gravel", e.location, 1, 0.6));
  mira(e, L, alvo, t0, solta, 5);
  em(e, L, t0 + 12, () => setAcao(e, 16));
  em(e, L, solta, () => {
    const d = trava(e, L);
    vfx(dim, "cap_areia", up(add(e.location, mul(d, 0.6)), 1.4), d, { tam: 0.75 });
    for (const k of [1.5, 3, 4.2]) fx(dim, "fendas:burst", up(add(e.location, mul(d, k)), 1.4), { color: PO, count: 12, speed: 2.5, size: 0.14 });
    sound(dim, "dig.sand", e.location, 1, 1.3);
    conta("areia");
    marca("areia");
    for (const p of noLeque(e, d, 5, 0.72)) {
      if (safou(p)) continue;
      p.addEffect("blindness", CEGUEIRA, { showParticles: false });
      p.addEffect("slowness", 40, { amplifier: 1, showParticles: false });
      conta("acerto:areia");
    }
  });
  return t0 + 20;
};

/** chama o arqueiro */
const assobio: Passo = (e, L, _alvo, t0) => {
  const dim = e.dimension;
  em(e, L, t0, () => {
    setAcao(e, 17);
    parado(e, 18);
    for (const [k, tom] of [[1, 1.2], [5, 1.8], [11, 1.5]]) em(e, L, k, () => sound(dim, "note.flute", e.location, 1, tom));
  });
  em(e, L, t0 + 17, () => chama(e, L));
  return t0 + 18;
};

function comecaGolpe(e: Entity, L: Luta, g: Golpe, alvo: Player) {
  if (g === "combo") fecha(e, L, combo(e, L, alvo, 0), 22);
  else if (g === "finta") fecha(e, L, finta(e, L, alvo, 0), 20);
  else if (g === "investida") fecha(e, L, investida(e, L, alvo, 0), 24);
  else if (g === "punhal") encerra(e, L, punhal(e, L, alvo, 0));
  else if (g === "aparar") encerra(e, L, aparar(e, L, alvo, 0));
  else if (g === "areia") {
    L.areiaAte = now() + 14 + CEGUEIRA + 10;
    encerra(e, L, areia(e, L, alvo, 0));
  } else if (g === "assobio") encerra(e, L, assobio(e, L, alvo, 0));
  else {
    // uma vez só: os três emendados e um fôlego longo no fim
    L.desespero = true;
    sound(e.dimension, "mob.ravager.roar", e.location, 1, 1.1);
    vfx(e.dimension, "cap_poeira", up(e.location, 0.08), CEU, { tam: 1.2 });
    for (const p of alvos(e, 30)) showTitle(p, " ", { subtitle: "§6O Capitão parte para tudo ou nada", fadeInDuration: 4, stayDuration: 30, fadeOutDuration: 10 });
    const a = combo(e, L, alvo, 10);
    const b = finta(e, L, alvo, a + 3);
    fecha(e, L, investida(e, L, alvo, b + 3), 70);
  }
}
export function comeca(e: Entity, L: Luta, g: Golpe, alvo: Player) {
  L.vez++;
  L.aberto = false;
  L.golpe = g;
  L.ultimo = g;
  conta("usa:" + g);
  const ate = ({ investida: 90, punhal: 140, aparar: 160, areia: AREIA_RECARGA } as Partial<Record<Golpe, number>>)[g];
  if (ate) L.recarga[g] = now() + ate;
  comecaGolpe(e, L, g, alvo);
}

// ======================= arqueiro =======================
/** procura aos poucos pontos altos em volta: 6 a 16 blocos, 3 a 9 acima, com chão, duas alturas livres e vista para a arena */
function procuraPostos(e: Entity, L: Luta) {
  if (L.procurando) return;
  L.procurando = true;
  L.postos = [];
  const dim = e.dimension;
  const c = { ...e.location };
  const base = Math.floor(c.y + 0.01);
  system.runJob(
    (function* () {
      const a0 = rand.next() * Math.PI * 2;
      for (const r of [10, 8, 12, 14, 6, 16])
        for (let i = 0; i < 24 && L.postos.length < 8; i++) {
          yield;
          if (!e.isValid) return;
          const a = a0 + (i / 24) * Math.PI * 2;
          const x = Math.floor(c.x + Math.cos(a) * r) + 0.5;
          const z = Math.floor(c.z + Math.sin(a) * r) + 0.5;
          if (L.postos.some((q) => Math.hypot(q.x - x, q.z - z) < 4)) continue;
          try {
            for (let h = 3; h <= 9; h++) {
              const y = base + h;
              const hit = dim.getBlockFromRay({ x, y: y + 0.5, z }, { x: 0, y: -1, z: 0 }, { maxDistance: 1, includePassableBlocks: false });
              if (!hit || vago(hit.block) || hit.block.location.y !== y - 1) continue;
              if (!vago(dim.getBlock({ x, y, z })) || !vago(dim.getBlock({ x, y: y + 1, z }))) continue;
              if (!livre(e, { x, y: y + 1.6, z }, up(c, 1.2))) continue;
              L.postos.push({ x, y, z });
              break;
            }
          } catch (err) {
            if (i === 0) log("posto do arqueiro", String(err)); // pedaço do mundo descarregado
          }
        }
      L.procurando = false;
    })(),
  );
}
/** sem telhado: um lugar no chão, longe de quem está lutando */
function noChao(e: Entity, L: Luta, ref: Vector3, min: number, max: number): Vector3 {
  const a0 = rand.next() * Math.PI * 2;
  const ps = alvos(e, 30);
  for (let r = max; r >= min; r -= 2)
    for (let i = 0; i < 12; i++) {
      const a = a0 + (i / 12) * Math.PI * 2;
      const q = chao(e.dimension, add(ref, { x: Math.cos(a) * r, y: 0, z: Math.sin(a) * r }));
      try {
        if (Math.abs(q.y - e.location.y) > 2.5 || ps.some((p) => distXZ(p.location, q) < min - 1)) continue;
        if (!vago(e.dimension.getBlock(up(q, 0.2))) || !vago(e.dimension.getBlock(up(q, 1.2))) || !e.dimension.getBlockFromRay(up(q, 0.5), { x: 0, y: -1, z: 0 }, { maxDistance: 1.6, includePassableBlocks: false })) continue;
        if (livre(e, up(q, 1.6), up(e.location, 1.5))) return q;
      } catch {}
    }
  return { ...e.location };
}
/** o posto alto mais longe dos jogadores, diferente do atual */
function escolhePosto(e: Entity, L: Luta, atual?: Vector3): Vector3 | undefined {
  const ps = alvos(e, 30);
  const folga = (q: Vector3) => Math.min(24, ...ps.map((p) => distXZ(p.location, q)));
  const op = L.postos.filter((q) => !atual || Math.hypot(q.x - atual.x, q.z - atual.z) > 2).sort((a, b) => folga(b) - folga(a));
  return op[rand.int(0, Math.max(0, Math.min(3, op.length) - 1))];
}
function chama(e: Entity, L: Luta) {
  if (L.arq) return;
  const alto = escolhePosto(e, L);
  const perto = porDistancia(e, alvos(e, 30))[0];
  const q = alto ?? noChao(e, L, perto?.location ?? e.location, 9, 14);
  const g = spawnMob(e.dimension, "bandido_arqueiro", q, { tag: "fendas_boss_add", name: VIGIA });
  if (!g) return;
  g.setDynamicProperty("fendas:comandado", true); // quem manda nele é esta luta, não a IA comum
  L.arq = { e: g, id: g.id, nasceu: now(), posto: q, alto: !!alto, pulando: false, mirando: false, tiros: 0, tiroEm: now() + 30, movidoEm: now() };
  L.chamadas++;
  conta(alto ? "arqueiro:alto" : "arqueiro:chao");
  poeira(g, q, 18);
  sound(e.dimension, "mob.pillager.celebrate", q, 1, 1.3);
}
/** salto em arco, com poeira nas duas pontas */
function pula(L: Luta, A: Arqueiro, para: Vector3, alto: boolean) {
  const g = A.e;
  const o = { ...g.location };
  A.pulando = true;
  g.addEffect("slow_falling", 40, { amplifier: 0, showParticles: false }); // o próprio salto do telhado o matava
  A.mirando = false;
  A.tiros = 0;
  A.movidoEm = now();
  A.tiroEm = now() + 34;
  poeira(g, o, 18);
  sound(g.dimension, "mob.enderdragon.flap", o, 0.8, 1.4);
  for (let k = 1; k <= 12; k++)
    system.runTimeout(() => {
      if (L.arq !== A || !living(g)) return;
      const f = k / 12;
      g.clearVelocity();
      g.teleport({ x: o.x + (para.x - o.x) * f, y: o.y + (para.y - o.y) * f + Math.sin(f * Math.PI) * 3, z: o.z + (para.z - o.z) * f });
      if (k < 12) return void fx(g.dimension, "fendas:burst", up(g.location, 0.3), { color: COURO, count: 3, speed: 1, size: 0.1 });
      A.pulando = false;
      A.posto = para;
      A.alto = alto;
      poeira(g, para, 18);
      setAcao(g, 0);
    }, k);
}
function atira(e: Entity, L: Luta, A: Arqueiro, alvo: Player) {
  const g = A.e;
  A.mirando = true;
  const t0 = now();
  L.tiroAte = t0 + 16 + 30 + 4;
  setAcao(g, 1);
  sound(g.dimension, "random.bowhit", g.location, 0.8, 0.5);
  let para = up(alvo.location, 1);
  const vale = () => L.arq === A && living(g) && A.mirando && living(e);
  for (let k = 1; k <= 11; k++)
    system.runTimeout(() => {
      if (!vale() || !living(alvo)) return;
      para = up(alvo.location, 1);
      const d = sub(para, up(g.location, 1.5));
      g.setRotation({ x: (-Math.atan2(d.y, Math.hypot(d.x, d.z)) * 180) / Math.PI, y: guinada(d).y });
      if (k % 4 === 0) fx(g.dimension, "fendas:twinkle", up(g.location, 1.7), { color: LARANJA, count: 1, size: 0.3, life: 0.2 });
    }, k);
  system.runTimeout(() => {
    if (!vale()) return;
    A.mirando = false;
    A.tiroEm = now() + 40;
    A.tiros++;
    setAcao(g, 2);
    const de = up(g.location, 1.5);
    const dir = norm(sub(para, de));
    sound(g.dimension, "random.bow", de, 1, 1);
    conta("flecha");
    marca("flecha", now() + Math.round(Math.hypot(para.x - de.x, para.y - de.y, para.z - de.z) / 0.95));
    voo(L, g, add(de, mul(dir, 0.6)), dir, 0.95, DANO.flecha, "flecha");
  }, 16);
  system.runTimeout(() => vale() && !A.mirando && setAcao(g, 0), 28);
}
/** conduz o arqueiro a cada passo da luta */
function cuidaArqueiro(e: Entity, L: Luta) {
  const A = L.arq;
  if (!A) return;
  const t = now();
  if (!living(A.e)) {
    // derrubado: o Capitão se abala e fica muito tempo aberto
    L.arq = undefined;
    L.chamarEm = t + CHAMAR_DE_NOVO;
    conta("arqueiro caiu");
    cancela(e, L);
    L.golpe = undefined;
    sound(e.dimension, "mob.ravager.hurt", e.location, 1, 1.3);
    for (const p of alvos(e, 30)) showTitle(p, " ", { subtitle: "§eO Capitão se abalou!", fadeInDuration: 4, stayDuration: 30, fadeOutDuration: 10 });
    return fecha(e, L, 1, 60);
  }
  const g = A.e;
  g.addEffect("slowness", 20, { amplifier: 9, showParticles: false }); // não sai andando do posto
  if (A.pulando) return;
  if (distXZ(g.location, A.posto) > 1.2 || Math.abs(g.location.y - A.posto.y) > 1.2) {
    if (A.alto) g.teleport(A.posto);
    else A.posto = { ...g.location };
  }
  const podeFugir = t < A.nasceu + FASE2_PRAZO_NO_ALTO;
  if (!podeFugir && A.alto) {
    // ninguém o alcançou: ele salta para o chão e fica
    const perto = porDistancia(e, alvos(e, 30))[0];
    const rumo = rumoA(g, perto?.location ?? e.location);
    let q = chao(g.dimension, { x: A.posto.x + rumo.x * 3, y: e.location.y, z: A.posto.z + rumo.z * 3 });
    if (Math.abs(q.y - e.location.y) > 1.6 || !livre(e, up(q, 1.5), up(e.location, 1.5))) q = noChao(e, L, e.location, 3, 7);
    conta("arqueiro desceu");
    return pula(L, A, q, false);
  }
  const acuado = alvos(e, 40).some((p) => distXZ(p.location, g.location) < 4.5 && Math.abs(p.location.y - g.location.y) < 4);
  if (podeFugir && !A.mirando && t > A.movidoEm + 30 && (A.tiros >= 2 || acuado)) {
    const alto = A.alto ? escolhePosto(e, L, A.posto) : undefined;
    const q = alto ?? (A.alto ? undefined : noChao(e, L, porDistancia(e, alvos(e, 30))[0]?.location ?? e.location, 9, 14));
    if (q) {
      conta("arqueiro mudou");
      return pula(L, A, q, !!alto);
    }
    A.tiros = 0;
  }
  if (capTeste.semTiro || A.mirando || t < A.tiroEm || t < L.areiaAte) return;
  // quem voa é o primeiro da lista do arqueiro
  const alvo = [...voadores(e, 30), ...alvos(e, 30)].find((p) => distXZ(p.location, g.location) < 28 && livre(e, up(g.location, 1.5), up(p.location, 1.2)));
  if (alvo) atira(e, L, A, alvo);
}
function dispensa(L: Luta) {
  const A = L.arq;
  L.arq = undefined;
  try {
    if (A && living(A.e)) {
      poeira(A.e, A.e.location, 18);
      A.e.remove();
    }
  } catch {}
}
/** arqueiro que sobrou sem luta (mundo recarregado, chefe recolhido): some */
export function orfaoDoCapitao(g: Entity) {
  if (![...lutas.values()].some((L) => L.arq?.id === g.id)) g.remove();
}

// ======================= condução =======================
hurtHooks.push((ev) => {
  const L = lutas.get(ev.hurtEntity.id);
  if (!L) return;
  if (L.aberto) return void (ev.damage *= 1.25);
  if (ev.damageSource.damagingEntity?.typeId !== "minecraft:player") return;
  const t = now();
  if (t - L.levouEm < 3) return; // o mesmo golpe
  L.seguidos = t - L.levouEm <= 24 ? L.seguidos + 1 : 1;
  L.levouEm = t;
});
// capitão removido (patrulha distante, chunk descarregado): o arqueiro vai junto
system.runInterval(() => {
  for (const [id, L] of lutas)
    if (!L.e.isValid) {
      L.vez++;
      dispensa(L);
      lutas.delete(id);
    }
}, 20);

function trocaFase(e: Entity, L: Luta, fase: number) {
  const dim = e.dimension;
  L.fase = fase;
  cancela(e, L);
  conta("fase" + (fase + 1));
  for (const p of alvos(e, 40)) showTitle(p, "§6O Capitão Bandido", { subtitle: fase ? "§eJá não resta honra a perder." : "§7A estrada cobra o seu preço.", fadeInDuration: 6, stayDuration: 40, fadeOutDuration: 12 });
  if (!fase) {
    L.livreEm = now() + 20;
    return void sound(dim, "mob.vindicator.ambient", e.location, 1, 0.7);
  }
  procuraPostos(e, L);
  L.golpe = "assobio";
  L.ocupadoAte = now() + 40;
  L.livreEm = now() + 46;
  L.recarga.areia = now() + 100;
  e.addEffect("resistance", 24, { amplifier: 3, showParticles: false });
  parado(e, 40);
  em(e, L, 1, () => {
    setAcao(e, 7);
    vfx(dim, "cap_poeira", up(e.location, 0.08), CEU, { tam: 1.6 });
    sound(dim, "mob.ravager.roar", e.location, 0.8, 1.2);
    for (const p of alvos(e, 5)) empurra(p, rumoA(e, p.location), 1.3, 0.35); // abre espaço, sem ferir
  });
  assobio(e, L, undefined as unknown as Player, 21);
  encerra(e, L, 40);
}

function escolhe(e: Entity, L: Luta, alvo: Player): Golpe | undefined {
  const h = health(e);
  const frac = h ? h.currentValue / h.effectiveMax : 1;
  const d = distXZ(alvo.location, e.location);
  const t = now();
  const pode = (g: Golpe) => t >= (L.recarga[g] ?? 0);
  if (!L.desespero && frac < 0.2 && d <= 12) return "desespero";
  if (L.fase >= 1 && !L.arq && L.chamadas < 2 && t >= L.chamarEm) return "assobio";
  const r = rumoA(e, alvo.location);
  let v = { x: 0, z: 0 };
  try {
    v = alvo.getVelocity();
  } catch {}
  const fugindo = v.x * r.x + v.z * r.z > 0.12;
  const op: [Golpe, number][] = [];
  if (d <= 4) op.push(["combo", 5], ["finta", 4]);
  if (d > 4 && d <= 14 && pode("investida")) op.push(["investida", fugindo ? 9 : 5]);
  if (d <= 14 && pode("punhal")) op.push(["punhal", d <= 4 ? 1.5 : 2.5]);
  if (L.fase >= 1 && d <= 4.6 && pode("areia") && t >= L.tiroAte) op.push(["areia", 4]);
  const pesos = op.map(([g, w]) => [g, g === L.ultimo ? w * 0.4 : w] as [Golpe, number]);
  let s = rand.next() * pesos.reduce((a, x) => a + x[1], 0);
  for (const [g, w] of pesos) if ((s -= w) <= 0) return g;
  return undefined; // longe demais: anda até o alvo
}
/** chamado por enemies.ts no lugar da IA comum */
export function lutaCapitao(e: Entity, fase: number) {
  let L = lutas.get(e.id);
  const alvo = porDistancia(e, alvos(e, 28))[0];
  if (!L) {
    if (!alvo) return;
    lutas.set(e.id, (L = { e, fase: 0, dir: frente(e), vez: 0, ocupadoAte: 0, livreEm: 0, recarga: {}, vistoEm: now(), seguidos: 0, levouEm: -99, desespero: false, chamadas: 0, chamarEm: 0, postos: [], tiroAte: 0, areiaAte: 0, bruto: new Map() }));
    setAcao(e, 0); // o mundo pode ter recarregado no meio de um golpe
  }
  const t = now();
  const sozinho = t - L.vistoEm > 200; // antes de atualizar: quem volta depois também pega o Capitão inteiro
  if (alvo) L.vistoEm = t;
  if (sozinho) {
    L.vez++;
    dispensa(L);
    health(e)?.resetToMaxValue();
    setAcao(e, 0);
    lutas.delete(e.id);
    return;
  }
  if (!alvo) return;
  if (!L.apresentado) {
    L.apresentado = true;
    if (!fase) return trocaFase(e, L, 0);
  }
  if (fase > L.fase) return trocaFase(e, L, fase);
  cuidaArqueiro(e, L);
  if (t < getMarks(e).stunUntil) return;
  // três golpes seguidos sem pausa: às vezes ele apara
  if (!capTeste.pausa && L.seguidos >= 3 && t - L.levouEm <= 24 && t >= L.ocupadoAte && distXZ(alvo.location, e.location) <= 3.6) {
    L.seguidos = 0;
    if (t >= (L.recarga.aparar ?? 0) && (capTeste.semSorte || rand.next() < 0.6)) return comeca(e, L, "aparar", alvo);
  }
  if (t < L.livreEm || capTeste.pausa) return;
  // em quem voa: o punhal; sem arqueiro e sem punhal, a areia arremessada
  const noAr = voadores(e, 14)[0];
  if (noAr && t >= (L.recarga.punhal ?? 0)) return comeca(e, L, "punhal", noAr);
  const ar = noAr && !L.arq ? antiaereo(e, "capitao", L) : 0;
  if (ar) return void ((L.aberto = false), (L.golpe = undefined), (L.ocupadoAte = L.livreEm = t + ar));
  // em grupo, a vez muda de pessoa; se nenhum golpe alcança a sorteada, vai em quem está mais perto
  const vez = alvoDaVez(e, porDistancia(e, alvos(e, 28)), L.alvo) ?? alvo;
  let quem = vez;
  let g = escolhe(e, L, vez);
  if (!g && vez.id !== alvo.id) g = escolhe(e, L, (quem = alvo));
  if (!g) return;
  L.alvo = quem.id;
  comeca(e, L, g, quem);
}
/** morte do chefe ou luta desfeita */
export function morreCapitao(e: Entity) {
  esqueceChefe(e.id);
  const L = lutas.get(e.id);
  if (!L) return;
  L.vez++;
  dispensa(L);
  lutas.delete(e.id);
}
