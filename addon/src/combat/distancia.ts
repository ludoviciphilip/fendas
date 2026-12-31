/**
 * Combate à distância (0.13.30; regras e armas novas na 0.16.9).
 * Arcos: a flecha é a do jogo; com a mira presa ela parte para o alvo e corrige de leve no ar (inclusive a do arco comum).
 * Armas de fogo: acertam na hora, gastam munição e recarregam; trocar de arma ou esquivar interrompe a recarga.
 * Regras: soltar no ponto, recarga com ritmo, tiro na cabeça (combat/cabeca.ts) e flechas especiais. Armas novas: tambor,
 * arpão e morteiro. Números em tiro_dados.ts; tudo que aparece passa por distancia_modelo.ts.
 */
import { armaGasta, avisaGasta, estaGasta } from "../core/desgaste";
import { Dimension, Entity, EntityDamageCause, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { enemiesAlong, rayReach } from "../classes/abilities";
import { maoEsquerda, weaponKind, weaponMult } from "../build/scaling";
import { altura } from "../core/altura";
import { getData } from "../core/data";
import { basisFromYaw, semHabilidade, add, dealDamage, enemiesNear, isTarget, living, log, mul, norm, now, sub, up } from "../core/util";
import { atinge, forte } from "../magia/estados";
import { freios } from "../magia/freios";
import { playAct } from "./anim";
import { cabecaNaLinha } from "./cabeca";
import { addPostureExt, cliqueHooks, ehChefePostura, hurtHooks } from "./combat";
import * as M from "./distancia_modelo";
import { comoTiro, tiroEmCurso } from "./origens";
import { mao } from "./golpes";
import { guardas } from "./guarda_dados";
import { aimDir, lockTarget, passoDoAlvo, pontoVisivel } from "./lockon";
import { leveza, puxaAte } from "./puxao";
import { exhausted, getRT, spendSt, naVassoura } from "./state";
import { ARPAO, CABECA_MULT, CANSA_CHEIO, FLECHAS, FLECHA_DANO, FUMACA, Flecha, MORTEIRO, PONTO, POSTURA_TIRO_CHEFE, RITMO_RECARGA, TAMBOR, TETO_BONUS, TIROS, Tiro, danoFlecha, ehFogo, maoQuente, mirando, posturaFlecha } from "./tiro_dados";
import { TIRO_BOCA } from "./tiro_boca";
import { getCameraMode } from "../core/camera";

const nivel = (it: ItemStack | undefined, id: string) => {
  try {
    return it?.getComponent("minecraft:enchantable")?.getEnchantment(id)?.level ?? 0;
  } catch {
    return 0;
  }
};
const criativo = (p: Player) => p.getGameMode() === GameMode.Creative;
const aviso = (p: Player, t: string) => {
  try {
    p.onScreenDisplay.setActionBar(t);
  } catch {}
};
const meio = (e: Entity): Vector3 => {
  try {
    return { ...e.location, y: (e.location.y + e.getHeadLocation().y) / 2 + 0.3 };
  } catch {
    return up(e.location, 1);
  }
};

// ======================= inventário =======================
/** tira até `n` itens do inventário; devolve quantos saíram */
function tira(p: Player, id: string, n: number): number {
  const inv = p.getComponent("minecraft:inventory")?.container;
  let falta = n;
  for (let i = 0; inv && i < inv.size && falta > 0; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== id) continue;
    const k = Math.min(falta, it.amount);
    falta -= k;
    if (it.amount > k) {
      it.amount -= k;
      inv.setItem(i, it);
    } else inv.setItem(i, undefined);
  }
  return n - falta;
}
function tem(p: Player, id: string): boolean {
  const inv = p.getComponent("minecraft:inventory")?.container;
  for (let i = 0; inv && i < inv.size; i++) if (inv.getItem(i)?.typeId === id) return true;
  return false;
}
/**
 * A flecha que o arco vai usar: a primeira pilha de flecha (comum ou especial) na barra, da esquerda para a direita; sem
 * nenhuma na barra, a primeira da mochila. Para trocar de flecha basta mudar a ordem, no controle e no Switch.
 */
export function flechaDaVez(p: Player): { id: string; tipo: Flecha; slot: number; n: number } | undefined {
  const inv = p.getComponent("minecraft:inventory")?.container;
  for (let i = 0; inv && i < inv.size; i++) {
    const it = inv.getItem(i);
    const tipo = it && FLECHAS[it.typeId];
    if (tipo) return { id: it.typeId, tipo, slot: i, n: it.amount };
  }
  return undefined;
}
function gastaDoSlot(p: Player, slot: number) {
  const inv = p.getComponent("minecraft:inventory")!.container;
  const it = inv.getItem(slot);
  if (!it) return;
  if (it.amount > 1) {
    it.amount -= 1;
    inv.setItem(slot, it);
  } else inv.setItem(slot, undefined);
}
export function gastaUso(p: Player) {
  const it = mao(p);
  const dur = it?.getComponent("minecraft:durability");
  if (!it || !dur || criativo(p) || Math.random() >= 1 / (1 + nivel(it, "unbreaking"))) return;
  if (estaGasta(it)) return;
  const quebrou = dur.damage + 1 >= dur.maxDurability;
  if (!quebrou) dur.damage += 1;
  p.getComponent("minecraft:equippable")?.setEquipment(EquipmentSlot.Mainhand, quebrou ? undefined : it);
  if (quebrou) p.dimension.playSound("random.break", p.location);
}

// ======================= tiro na cabeça =======================
/** multiplicadores de um acerto na cabeça de `e` (1 se não foi) */
function naCabeca(e: Entity, foi: boolean): { dano: number; postura: number } {
  if (!foi) return { dano: 1, postura: 1 };
  return forte(e) ? { dano: CABECA_MULT.forteDano, postura: CABECA_MULT.fortePostura } : { dano: CABECA_MULT.dano, postura: CABECA_MULT.postura };
}
const posturaEm = (e: Entity, quanto: number) => quanto * (ehChefePostura(e) ? POSTURA_TIRO_CHEFE : 1);

// ======================= flechas no ar =======================
interface NoAr {
  e: Entity;
  pos: Vector3;
  vel: Vector3;
  dono: Player;
  tipo: Flecha;
  dourada: boolean;
  /** saiu com a mira travada: vai no meio do corpo, sem cabeça */
  travada: boolean;
  /** flecha do próprio jogo (arco comum ou besta do jogo) */
  comum?: boolean;
  alvo?: Entity;
  ate: number;
  v: number;
  fim: number;
}
const noAr = new Map<string, NoAr>();
function registra(e: Entity, x: Omit<NoAr, "e" | "fim" | "ate" | "v">) {
  if (noAr.size > 200) noAr.clear();
  noAr.set(e.id, { e, ate: 0, v: 0, fim: now() + 100, ...x });
}
/** a flecha parte para onde o alvo vai estar */
export function guia(e: Entity, alvo: Entity, v: number) {
  const pr = e.getComponent("minecraft:projectile");
  if (!pr) return;
  const m = pontoVisivel(e.dimension, e.location, alvo);
  const t = Math.min(15, Math.hypot(m.x - e.location.x, m.y - e.location.y, m.z - e.location.z) / v);
  let q = m;
  try {
    const w = alvo.typeId === "minecraft:player" ? alvo.getVelocity() : passoDoAlvo(alvo);
    q = { x: m.x + w.x * t, y: m.y, z: m.z + w.z * t };
  } catch {}
  pr.gravity = 0;
  const dir = norm(sub(q, e.location));
  pr.shoot(mul(dir, v), { uncertainty: 0 });
  let x = noAr.get(e.id);
  if (!x) {
    // flecha de técnica (Cinzas): guiada, sem as regras de arco
    const dono = pr.owner as Player;
    registra(e, { pos: e.location, vel: mul(dir, v), dono, tipo: "comum", dourada: false, travada: true });
    x = noAr.get(e.id)!;
  }
  Object.assign(x, { alvo, ate: now() + 40, v, vel: mul(dir, v), travada: true });
}
function voo() {
  const t = now();
  for (const [id, g] of noAr) {
    try {
      if (!g.e.isValid || t > g.fim) {
        noAr.delete(id);
        continue;
      }
      const v = g.e.getVelocity();
      if (Math.hypot(v.x, v.y, v.z) < 0.3) {
        // cravou: a especial não volta para a mochila como flecha comum
        if (g.tipo !== "comum" && t > g.fim - 98) {
          g.e.remove();
          noAr.delete(id);
        }
        continue;
      }
      g.pos = g.e.location;
      g.vel = v;
      if (g.alvo) {
        if (!living(g.alvo) || t > g.ate) {
          g.e.getComponent("minecraft:projectile")!.gravity = 0.05;
          g.alvo = undefined;
        } else {
          let m = pontoVisivel(g.e.dimension, g.pos, g.alvo);
          // já passou por ele: segue reto e cai, em vez de dar a volta no ar
          if (v.x * (m.x - g.pos.x) + v.y * (m.y - g.pos.y) + v.z * (m.z - g.pos.z) < 0) {
            g.e.getComponent("minecraft:projectile")!.gravity = 0.05;
            g.alvo = undefined;
            continue;
          }
          // contra jogador a correção continua leve; contra bicho, segue o passo medido e firma perto do fim
          let peso = 0.35;
          if (g.alvo.typeId !== "minecraft:player") {
            const w = passoDoAlvo(g.alvo);
            const falta = Math.hypot(m.x - g.pos.x, m.y - g.pos.y, m.z - g.pos.z) / g.v;
            m = { x: m.x + w.x * falta, y: m.y, z: m.z + w.z * falta };
            peso = falta <= 2 ? 0.85 : 0.5;
          }
          const d = norm(add(mul(norm(v), 1 - peso), mul(norm(sub(m, g.pos)), peso)));
          g.e.clearVelocity();
          g.e.applyImpulse(mul(d, g.v));
          g.vel = mul(d, g.v);
        }
      }
      M.rastroFlecha(g.e, g.dourada ? "dourada" : g.tipo, !!g.alvo);
    } catch {
      noAr.delete(id);
    }
  }
}

// ======================= flechas especiais =======================
interface Nevoa {
  dim: Dimension;
  onde: Vector3;
  ate: number;
}
const nevoas: Nevoa[] = [];
const naNevoa = (e: Entity) => !forte(e) && nevoas.some((n) => n.dim.id === e.dimension.id && Math.hypot(e.location.x - n.onde.x, e.location.z - n.onde.z) <= FUMACA.raio && Math.abs(e.location.y - n.onde.y) < 3);
function solta_fumaca(dim: Dimension, onde: Vector3) {
  if (nevoas.length >= 6) nevoas.shift();
  nevoas.push({ dim, onde: { ...onde }, ate: now() + FUMACA.dura });
  M.flechaAcertou(dim, onde, "fumaca");
  M.fumaca(dim, onde, FUMACA.raio);
}
function passoNevoa() {
  const t = now();
  for (let i = nevoas.length - 1; i >= 0; i--) if (t >= nevoas[i].ate) nevoas.splice(i, 1);
  if (t % 4) return;
  for (const n of nevoas) {
    try {
      M.fumaca(n.dim, n.onde, FUMACA.raio);
      // bicho com a IA do próprio jogo não passa pelos freios: fica cambaleando
      for (const e of enemiesNear(n.dim, n.onde, FUMACA.raio)) if (e.typeId !== "minecraft:player" && !forte(e)) e.addEffect("slowness", 10, { amplifier: 2, showParticles: false });
    } catch {}
  }
}
function efeitoFlecha(x: NoAr, alvo: Entity) {
  if (x.tipo === "comum") return;
  const dim = alvo.dimension;
  const onde = alvo.location;
  if (x.tipo === "fumaca") return solta_fumaca(dim, onde);
  M.flechaAcertou(dim, up(onde, 1), x.tipo);
  if (!living(alvo)) return;
  atinge(alvo, x.tipo === "fogo" ? "fogo" : "gelo", x.dono, 0, x.tipo === "gelo" ? { dura: 80 } : {});
  if (x.tipo === "gelo" && alvo.typeId !== "minecraft:player" && !forte(alvo)) alvo.addEffect("slowness", 80, { amplifier: 1, showParticles: false });
}

// ======================= arcos do mod =======================
const puxando = new Map<string, { t0: number; id: string; quase?: boolean; cheio?: boolean }>();
function comecaPuxar(p: Player, id: string) {
  if (p.isSneaking) return; // agachado, o clique é da técnica
  const f = flechaDaVez(p);
  if (!f && !criativo(p) && !nivel(mao(p), "infinity")) return aviso(p, "§cSem flechas.");
  if (exhausted(p) || now() < getRT(p).livreEm) return;
  puxando.set(p.id, { t0: now(), id });
  M.gesto(p, TIROS[id], "puxar");
  p.dimension.playSound("crossbow.loading.start", p.location, { volume: 0.5, pitch: 1.3 });
  if (f && f.tipo !== "comum") aviso(p, `§e${NOME_FLECHA[f.tipo]} §7×${f.n}`);
}
const NOME_FLECHA: Record<Flecha, string> = { comum: "Flecha", fogo: "Flecha de Fogo", gelo: "Flecha de Gelo", fumaca: "Flecha de Fumaça" };
/** `forca` de 0 a 1: quanto a corda foi puxada; `noPonto`: soltou dentro da janela */
export function soltaFlecha(p: Player, id: string, forca: number, noPonto = false): Entity | undefined {
  const T = TIROS[id];
  const it = mao(p);
  if (!T?.puxa || it?.typeId !== id || forca < 0.25) return undefined;
  const f = flechaDaVez(p);
  // Infinidade só vale para a flecha comum: a especial sempre se gasta
  const gratis = criativo(p) || (nivel(it, "infinity") > 0 && (!f || f.tipo === "comum"));
  if (!f && !gratis) return undefined;
  if (f && !gratis) gastaDoSlot(p, f.slot);
  const tipo = f?.tipo ?? "comum";
  const ponto = noPonto && !T.firme;
  spendSt(p, T.st * forca);
  const dim = p.dimension;
  const dir = aimDir(p);
  const o = add(p.getHeadLocation(), add(mul(dir, 0.9), { x: 0, y: -0.1, z: 0 }));
  const e = dim.spawnEntity("minecraft:arrow", o);
  const pr = e.getComponent("minecraft:projectile")!;
  pr.owner = p;
  const v = T.vel! * (0.45 + 0.55 * forca);
  if (danoFlecha.size > 300) danoFlecha.clear(), posturaFlecha.clear();
  danoFlecha.set(e.id, T.dano * forca ** 1.4 * (1 + 0.15 * nivel(it, "power")) * (ponto ? PONTO.dano : 1) * FLECHA_DANO[tipo]);
  posturaFlecha.set(e.id, T.postura * (ponto ? PONTO.postura : 1));
  if (nivel(it, "flame")) e.setOnFire(20, false);
  const alvo = lockTarget(p);
  registra(e, { pos: o, vel: mul(dir, v), dono: p, tipo, dourada: ponto, travada: !!alvo });
  if (alvo && living(alvo)) guia(e, alvo, v);
  else pr.shoot(mul(dir, v), { uncertainty: 0 });
  M.flechaSaiu(p, T, o, dir, forca >= 1, tipo);
  if (ponto) M.soltouNoPonto(p, o);
  gastaUso(p);
  return e;
}
/** solta depois de `ticks` com a corda puxada: decide a força e o ponto */
export function soltaCorda(p: Player, id: string, ticks: number): Entity | undefined {
  if (armaGasta(p)) return void avisaGasta(p);
  const T = TIROS[id];
  if (!T?.puxa) return undefined;
  return soltaFlecha(p, id, Math.min(1, ticks / T.puxa), ticks >= T.puxa && ticks < T.puxa + PONTO.dura);
}
function acabaPuxar(p: Player) {
  const x = puxando.get(p.id);
  if (!x) return;
  puxando.delete(p.id);
  soltaCorda(p, x.id, now() - x.t0);
}
function passoPuxar(p: Player, id: string, t: number) {
  const x = puxando.get(p.id);
  if (!x) return;
  if (x.id !== id || getRT(p).folegoEm > 0) return void puxando.delete(p.id);
  const T = TIROS[x.id];
  mirando.set(p.id, t + 6);
  const h = t - x.t0;
  if (!T.firme && !x.quase && h >= T.puxa! - PONTO.aviso) {
    x.quase = true;
    M.avisoQuase(p);
  }
  if (!x.cheio && h >= T.puxa!) {
    x.cheio = true;
    M.avisoCheio(p, aimDir(p), !T.firme);
  }
  // segurar cheio cansa (o de roldanas não); nunca zera, para a flecha ainda sair
  if (!T.firme && !criativo(p) && h >= T.puxa! + PONTO.dura) {
    const r = getRT(p);
    r.st = Math.max(Math.min(r.st, 1), r.st - CANSA_CHEIO);
    r.lastSpend = now();
  }
}

// ======================= armas de fogo =======================
const carga = new Map<string, number>(); // jogador|arma -> tiros prontos
interface Recarga {
  id: string;
  t0: number;
  fim: number;
  total: number;
  /** ticks em que a janela do ritmo abre, contados do começo */
  ini: number;
  tentou?: boolean;
  quase?: boolean;
  abriu?: boolean;
}
const recarga = new Map<string, Recarga>();
const proximo = new Map<string, number>();
const gatilho = new Map<string, string>(); // segurando uma arma automática
const ultimoClique = new Map<string, number>();
const seguidos = new Map<string, { t: number; soma: number }>();
const k = (p: Player, id: string) => p.id + "|" + id;
export const tiroTeste = {
  carga,
  recarga,
  k,
  /** o acerto de uma bala de `id` em `e`, como `dispara` faz, sem depender da mira */
  acerta(p: Player, e: Entity, id: string, cabeca: boolean) {
    const T = TIROS[id], c = naCabeca(e, cabeca);
    acerta(p, e, forcaDoTiro(p, T) * c.dano, T, p.getViewDirection(), 0, T.postura * c.postura, c.dano);
  },
};

function pontos(p: Player, id: string, T: Tiro) {
  const n = carga.get(k(p, id)) ?? 0;
  aviso(p, T.pente! > 6 ? `§e${n}§7/${T.pente}` : "§e" + "●".repeat(n) + "§8" + "○".repeat(T.pente! - n));
}
/** multiplicadores do tempo de recarga (armaduras) */
export const ritmoDaRecarga: ((p: Player) => number)[] = [];
/** chamado a cada tiro das armas de fogo */
export const aoAtirar: ((p: Player) => void)[] = [];
/** põe uma bala na arma que está na mão, sem gastar munição */
export function ganhaBala(p: Player) {
  const id = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? "";
  const T = TIROS[id];
  if (!T?.pente) return;
  const n = carga.get(k(p, id)) ?? 0;
  if (n >= T.pente) return;
  carga.set(k(p, id), n + 1);
  pontos(p, id, T);
}
const temMunicao = (p: Player, T: Tiro) => !T.municao || criativo(p) || tem(p, T.municao);
const FALTA: Record<string, string> = { "fendas:celula_raio": "Células de Raio", "minecraft:arrow": "flechas", "fendas:bala_chumbo": "Balas de Chumbo" };
function recarrega(p: Player, id: string) {
  const T = TIROS[id];
  if (recarga.get(p.id)?.id === id || (carga.get(k(p, id)) ?? 0) >= T.pente!) return;
  if (!temMunicao(p, T)) return aviso(p, `§cSem ${FALTA[T.municao!]}.`);
  // os Forjados conhecem o mecanismo por dentro
  const total = Math.round(T.recarga! * (getData(p).race === "forjado" ? 0.75 : 1) * ritmoDaRecarga.reduce((a, f) => a * f(p), 1));
  const ini = Math.max(RITMO_RECARGA.carencia + 1, Math.round(total * RITMO_RECARGA.inicio));
  recarga.set(p.id, { id, t0: now(), fim: now() + total, total, ini });
  M.comecouRecarga(p, T);
  barra(p, recarga.get(p.id)!);
}
/** barra da recarga: o trecho amarelo é a janela; verde enquanto ela está aberta */
function barra(p: Player, r: Recarga) {
  const h = now() - r.t0;
  const N = 16;
  const aberta = !r.tentou && h >= r.ini && h < r.ini + RITMO_RECARGA.dura;
  let s = "";
  for (let i = 0; i < N; i++) {
    const de = (i / N) * r.total, ate = ((i + 1) / N) * r.total;
    const janela = !r.tentou && ate > r.ini && de < r.ini + RITMO_RECARGA.dura;
    s += (janela ? (aberta ? "§a" : "§e") : de < h ? "§f" : "§8") + (de < h || janela ? "▮" : "▯");
  }
  aviso(p, `${aberta ? "§aAGORA " : "§7Recarregando "}${s}`);
}
/** o clique durante a recarga: uma tentativa só */
function tentaRitmo(p: Player, r: Recarga, solto: boolean) {
  const h = now() - r.t0;
  if (r.tentou || h < RITMO_RECARGA.carencia || !solto) return;
  r.tentou = true;
  const certo = h >= r.ini && h < r.ini + RITMO_RECARGA.dura;
  if (certo) r.fim = now() + Math.max(1, Math.round((r.fim - now()) * RITMO_RECARGA.resta));
  else r.fim += Math.max(RITMO_RECARGA.atrasoMin, Math.round(r.total * RITMO_RECARGA.atraso));
  M.ritmo(p, TIROS[r.id], certo);
  aviso(p, certo ? "§aNo ritmo!" : "§cFora do ritmo.");
}
/** o clique de quem joga (main.ts): atira, ou, no meio da recarga, tenta o ritmo */
export function clicaGatilho(p: Player, id: string): boolean {
  const solto = now() - (ultimoClique.get(p.id) ?? -999) >= RITMO_RECARGA.solto;
  ultimoClique.set(p.id, now());
  const r = recarga.get(p.id);
  if (r?.id === id) {
    tentaRitmo(p, r, solto);
    return false;
  }
  return dispara(p, id);
}
function passoRecarga(p: Player, id: string, t: number) {
  const T = TIROS[id];
  const r = recarga.get(p.id);
  if (r) {
    if (r.id !== id || t < getRT(p).dodgeUntil) recarga.delete(p.id);
    else if (t >= r.fim) {
      recarga.delete(p.id);
      acabaRecarga(p, id);
    } else {
      const h = t - r.t0;
      if (!r.tentou && !r.quase && h >= r.ini - RITMO_RECARGA.aviso) {
        r.quase = true;
        M.avisoRecargaQuase(p);
      }
      if (!r.tentou && !r.abriu && h >= r.ini) {
        r.abriu = true;
        M.avisoRecargaAgora(p);
      }
      if (h % 2 === 0 || h === r.ini) barra(p, r);
    }
  } else if (T && ehFogo(id) && t === (proximo.get(p.id) ?? -1) && !(carga.get(k(p, id)) ?? 0) && temMunicao(p, T)) recarrega(p, id); // acabou: recarrega sozinho
}
function acabaRecarga(p: Player, id: string) {
  const T = TIROS[id];
  if (T.municao) {
    const falta = T.pente! - (carga.get(k(p, id)) ?? 0);
    const quer = Math.ceil(falta / T.rende!);
    const veio = criativo(p) ? quer : tira(p, T.municao, quer);
    if (!veio) return;
    carga.set(k(p, id), Math.min(T.pente!, (carga.get(k(p, id)) ?? 0) + Math.max(1, Math.floor(veio * T.rende!))));
  } else carga.set(k(p, id), T.pente!);
  M.acabouRecarga(p, T);
  pontos(p, id, T);
}
/**
 * Chamado quando um tiro de arma de fogo encosta, antes do dano (Bobina Presa, tiro_vapor.ts): quem se interessa devolve
 * por quanto o dano é multiplicado e o que fazer depois que ele entrou.
 */
export const aoAcertarTiro: ((p: Player, alvo: Entity, dano: number, T: Tiro) => { mult: number; feito: () => void } | undefined)[] = [];
function acerta(p: Player, e: Entity, d: number, T: Tiro, dir: Vector3, empurrao: number, postura = T.postura, cabeca = 1) {
  let total = d;
  if (T.auto) {
    // por meio segundo o jogo só deixa passar o que exceder o último dano: cada bala manda a soma até ali
    const s = seguidos.get(e.id);
    const q = s && now() - s.t < 10 ? s : { t: now(), soma: 0 };
    q.soma += d;
    total = q.soma;
    if (seguidos.size > 200) seguidos.clear();
    seguidos.set(e.id, q);
  }
  const ganchos = aoAcertarTiro.map((f) => f(p, e, total, T));
  for (const g of ganchos) if (g) total *= g.mult;
  if (!semHabilidade(() => comoTiro(cabeca, () => dealDamage(e, total, p, "magic", T.tipo ?? "distancia")))) return;
  for (const g of ganchos) g?.feito();
  if (!living(e)) return;
  addPostureExt(e, posturaEm(e, postura));
  try {
    if (empurrao) e.applyKnockback({ x: dir.x * empurrao, z: dir.z * empurrao }, 0.15 * empurrao);
    else e.clearVelocity();
  } catch {}
}
const quando = (t: number, f: () => void) => void (t > 0 ? system.runTimeout(f, t) : f());
/** a boca do cano fica à direita e abaixo do olho */
export const bocaDe = (olho: Vector3, dir: Vector3) => add(olho, { x: dir.x * 1.3 - dir.z * 0.25, y: dir.y * 1.3 - 0.22, z: dir.z * 1.3 + dir.x * 0.25 });
/**
 * De onde se VÊ o tiro sair (a conta de quem é atingido continua em `bocaDe` e no olho). `dono`: para quem atira; na câmera
 * padrão é o ponto da linha de visada em que a boca desenhada em 1ª pessoa aparece, o mais perto da boca do corpo.
 * `outros`: a boca do cano no corpo, como os outros jogadores a veem. A pistola já saía a menos de 3% da tela: fica.
 */
export function bocaVista(p: Player, id: string): { dono: Vector3; outros: Vector3 } {
  const olho = p.getHeadLocation();
  const v = p.getViewDirection();
  const t = TIRO_BOCA[id];
  if (!t) return { dono: bocaDe(olho, v), outros: bocaDe(olho, v) };
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  const [x, y, z] = t.corpo;
  const l = p.location;
  const corpo = { x: l.x + right.x * x + fwd.x * z, y: l.y + y - (p.isSneaking ? 0.28 : 0), z: l.z + right.z * x + fwd.z * z };
  if (getCameraMode(p) !== "vanilla") return { dono: corpo, outros: corpo };
  if (id === "fendas:pistola") return { dono: bocaDe(olho, v), outros: corpo };
  const r = norm({ x: -v.z, y: 0, z: v.x });
  const u = { x: r.y * v.z - r.z * v.y, y: r.z * v.x - r.x * v.z, z: r.x * v.y - r.y * v.x };
  const raio = add(v, add(mul(r, t.mira[0]), mul(u, t.mira[1])));
  const c = sub(corpo, olho);
  const k = Math.max(0.9, Math.min(3, (c.x * raio.x + c.y * raio.y + c.z * raio.z) / (raio.x ** 2 + raio.y ** 2 + raio.z ** 2)));
  return { dono: add(olho, mul(raio, k)), outros: corpo };
}
/** quanto vale uma bala desta arma nas mãos de `p` agora */
const forcaDoTiro = (p: Player, T: Tiro) => T.dano * weaponMult(p, mao(p)) * (1 + 0.1 * nivel(mao(p), "power")) * (now() < (maoQuente.get(p.id) ?? 0) ? 1.3 : 1);
/** inimigos que a linha do tiro pega, do mais perto ao mais longe, e até onde o projétil vai */
function naLinha(p: Player, olho: Vector3, dir: Vector3, alcance: number, atravessa: boolean) {
  const L = rayReach(p, olho, dir, alcance);
  const dist = (e: Entity) => Math.hypot(e.location.x - olho.x, e.location.z - olho.z);
  let alvos = enemiesAlong(p.dimension, olho, dir, L, 0.55, p).sort((a, b) => dist(a) - dist(b));
  if (!atravessa) alvos = alvos.slice(0, 1);
  const fim = alvos.length && !atravessa ? Math.min(L, dist(alvos[0])) : L;
  return { alvos, fim, dist };
}
/** Olho do Falcão também vale para os virotes da besta, que não são flechas do jogo */
function falcao(p: Player, T: Tiro, e: Entity): number {
  const o = olhoFalcao.get(p.id);
  if (!T.virote || !o || now() > o.ate || o.n <= 0) return 1;
  o.n--;
  estrelaFalcao(e);
  return 1.5;
}
/** puxa o gatilho; devolve true se saiu tiro */
export function dispara(p: Player, id: string): boolean {
  if (armaGasta(p)) return avisaGasta(p), false;
  const T = TIROS[id];
  if (!T || !ehFogo(id) || naVassoura(p) || now() < (proximo.get(p.id) ?? 0) || now() < getRT(p).livreEm) return false;
  if (exhausted(p)) {
    aviso(p, "§cSem fôlego!");
    return false;
  }
  if (recarga.get(p.id)?.id === id || (T.modo === "arpao" && arpoando.has(p.id))) return false;
  const n = carga.get(k(p, id)) ?? 0;
  if (n <= 0) {
    recarrega(p, id);
    return false;
  }
  carga.set(k(p, id), n - 1);
  for (const f of aoAtirar) f(p);
  proximo.set(p.id, now() + T.ritmo!);
  mirando.set(p.id, now() + 50);
  getRT(p).lastCombat = now();
  spendSt(p, T.st);
  const dim = p.dimension;
  const dir = aimDir(p);
  const olho = p.getHeadLocation();
  const d = forcaDoTiro(p, T);
  const boca = bocaDe(olho, dir);
  const vista = bocaVista(p, id);
  const travada = !!lockTarget(p);
  if (T.modo === "morteiro") lancaGranada(p, T, d, boca, dir, sub(vista.dono, boca));
  else if (T.modo === "arpao") lancaArpao(p, id, T, d, vista.dono, olho, dir);
  else if (T.cone) {
    for (const e of enemiesNear(dim, p.location, T.alcance!, p)) {
      const v = sub(meio(e), olho);
      const l = Math.hypot(v.x, v.y, v.z) || 1;
      if (l > 1.5 && (v.x * dir.x + v.y * dir.y + v.z * dir.z) / l < T.cone) continue;
      if (rayReach(p, olho, mul(v, 1 / l), l) < l - 1) continue; // atrás da parede
      acerta(p, e, d * (1 - 0.7 * Math.min(1, l / T.alcance!)), T, dir, 1.6 * (1 - l / T.alcance!) + 0.3);
      M.acertouTiro(dim, meio(e), T, dir, false);
    }
    for (let i = 0; i < 9; i++) {
      const r = () => (Math.random() - 0.5) * 0.75;
      const q = norm({ x: dir.x + r(), y: dir.y + r() * 0.6, z: dir.z + r() });
      M.projetil(dim, "estilha", vista.dono, add(boca, mul(q, rayReach(p, olho, q, T.alcance!))));
    }
    M.leque(dim, vista.dono, dir);
  } else {
    const { alvos, fim, dist } = naLinha(p, olho, dir, T.alcance!, !!T.atravessa);
    const ponta = add(olho, mul(dir, fim));
    const chega = M.projetil(dim, M.projetilDe(T), vista.dono, ponta, T.auto ? 0.8 : 1);
    // o dano sai quando o projétil passa pelo inimigo; o virote do Órgão é o único lento o bastante para se notar
    for (const e of alvos) {
      const cabeca = !travada && cabecaNaLinha(e, olho, dir);
      quando(Math.round(chega * Math.min(1, dist(e) / Math.max(1, fim))), () => {
        if (!p.isValid || !living(e)) return;
        const c = naCabeca(e, cabeca);
        acerta(p, e, d * c.dano * falcao(p, T, e), T, dir, T.auto ? 0 : 0.5, T.postura * c.postura, c.dano);
        M.acertouTiro(dim, meio(e), T, dir, cabeca);
      });
    }
    if (T.tipo === "sagrado") for (let t = 1; t <= chega; t++) quando(t, () => M.rastroSagrado(dim, add(vista.dono, mul(sub(ponta, vista.dono), t / chega))));
    if (!alvos.length && fim < T.alcance! - 0.5) quando(chega, () => M.bateuNaParede(dim, ponta, T));
  }
  M.estampido(p, T, vista.dono, dir, n, vista.outros);
  if (T.cone)
    try {
      p.applyKnockback({ x: -dir.x * 0.6, z: -dir.z * 0.6 }, 0.1); // coice
    } catch {}
  gastaUso(p);
  pontos(p, id, T);
  return true;
}

// ======================= revólver: o tambor de uma vez =======================
const gira = (d: Vector3, lado: number, alto: number): Vector3 => {
  const a = (lado * Math.PI) / 180;
  const y = d.y + Math.tan((alto * Math.PI) / 180);
  return norm({ x: d.x * Math.cos(a) - d.z * Math.sin(a), y, z: d.x * Math.sin(a) + d.z * Math.cos(a) });
};
/** solta todas as balas que restam, abertas em leque: mais dano de uma vez, menos precisão e sem tiro na cabeça */
export function descarrega(p: Player, id: string): boolean {
  if (armaGasta(p)) return avisaGasta(p), false;
  const T = TIROS[id];
  if (T?.modo !== "tambor" || naVassoura(p) || exhausted(p) || now() < (proximo.get(p.id) ?? 0) || now() < getRT(p).livreEm || recarga.get(p.id)?.id === id) return false;
  const n = carga.get(k(p, id)) ?? 0;
  if (n <= 0) {
    recarrega(p, id);
    return false;
  }
  carga.set(k(p, id), 0);
  for (let i = 0; i < n; i++) for (const f of aoAtirar) f(p);
  proximo.set(p.id, now() + TAMBOR.ritmo);
  mirando.set(p.id, now() + 50);
  const r = getRT(p);
  r.lastCombat = now();
  r.livreEm = now() + 12; // o coice baixa o escudo por um instante
  spendSt(p, T.st * n * TAMBOR.st);
  const dim = p.dimension;
  const dir = aimDir(p);
  const olho = p.getHeadLocation();
  const d = forcaDoTiro(p, T);
  const vista = bocaVista(p, id);
  // as balas no mesmo inimigo saem num golpe só: separadas, o jogo engoliria todas menos uma
  const soma = new Map<string, { e: Entity; dano: number; postura: number; chega: number }>();
  for (let i = 0; i < n; i++) {
    const [lado, alto] = TAMBOR.desvio[i % TAMBOR.desvio.length];
    const q = gira(dir, lado, alto);
    const { alvos, fim } = naLinha(p, olho, q, T.alcance!, false);
    const chega = M.projetil(dim, "bala", vista.dono, add(olho, mul(q, fim)));
    const e = alvos[0];
    if (!e) continue;
    const s = soma.get(e.id) ?? { e, dano: 0, postura: 0, chega };
    s.dano += d;
    s.postura += T.postura;
    soma.set(e.id, s);
  }
  for (const s of soma.values())
    quando(s.chega, () => {
      if (!p.isValid || !living(s.e)) return;
      acerta(p, s.e, s.dano, T, dir, 0.8, s.postura);
      M.acertouTiro(dim, meio(s.e), T, dir, false);
    });
  M.descarga(p, T, vista.dono, dir, vista.outros);
  gastaUso(p);
  pontos(p, id, T);
  return true;
}
/**
 * Agachado + ATACAR com o revólver descarrega o tambor. Agachado + usar continua sendo a técnica, e agachar continua erguendo
 * o escudo: logo depois de defender, o ataque é a resposta do escudo. Com artefato na outra mão, o ataque é dele.
 */
function cliqueDoRevolver(p: Player): boolean {
  if (!p.isSneaking) return false;
  const id = mao(p)?.typeId ?? "";
  if (TIROS[id]?.modo !== "tambor") return false;
  if (maoEsquerda(p)?.typeId.startsWith("fendas:artefato_")) return false;
  if (now() <= (guardas.get(p.id)?.respostaAte ?? -1)) return false;
  system.run(() => p.isValid && void descarrega(p, id));
  return true;
}

// ======================= arpão a vapor =======================
interface Arpoando {
  p: Player;
  id: string;
  dim: string;
  /** para onde o jogador é puxado; sem isso, o arpão só está fora (voando ou trazendo o inimigo) */
  alvo?: Entity;
  ate: number;
}
const arpoando = new Map<string, Arpoando>();
/** sem dano de queda até este tick (e enquanto está sendo puxado) */
const semQueda = new Map<string, number>();
/** pesado, elite, chefe e o que é alto demais não vêm: quem vai é o jogador */
export function pesadoParaArpao(e: Entity): boolean {
  if (leveza(e) < 1 || forte(e)) return true;
  try {
    if (e.matches({ families: ["inanimate"] })) return true;
    if (["minecraft:iron_golem", "minecraft:ravager", "minecraft:hoglin", "minecraft:zoglin"].includes(e.typeId)) return true;
    return e.getAABB().extent.y * 2 > ARPAO.altoPesado;
  } catch {
    return false;
  }
}
function lancaArpao(p: Player, id: string, T: Tiro, d: number, boca: Vector3, olho: Vector3, dir: Vector3) {
  const dim = p.dimension;
  const { alvos, fim } = naLinha(p, olho, dir, T.alcance!, false);
  const e = alvos[0];
  const ponta = e ? meio(e) : add(olho, mul(dir, fim));
  const chega = Math.max(1, M.projetil(dim, "arpao", boca, ponta));
  const x: Arpoando = { p, id, dim: dim.id, ate: now() + chega + ARPAO.dura };
  arpoando.set(p.id, x);
  M.gesto(p, T, "arpao_sai");
  for (let t = 1; t <= chega; t++) quando(t, () => arpoando.get(p.id) === x && M.corrente(dim, bocaVista(p, id).dono, add(boca, mul(sub(ponta, boca), t / chega))));
  quando(chega, () => {
    if (arpoando.get(p.id) !== x) return;
    if (!e || !living(e) || !isTarget(e, p)) {
      fimDoArpao(p.id);
      return;
    }
    M.arpaoCravou(dim, meio(e));
    acerta(p, e, d, T, dir, 0);
    if (!living(e)) return fimDoArpao(p.id);
    if (e.typeId === "minecraft:player") {
      puxaAte(p, e, 3);
      fimDoArpao(p.id);
    } else if (!pesadoParaArpao(e)) {
      // o dano do jogo empurra no tick seguinte: o puxão começa depois dele
      system.runTimeout(() => living(e) && p.isValid && puxaAte(p, e, T.alcance!), 2);
      for (let t = 2; t <= 16; t += 2) quando(t, () => arpoando.get(p.id) === x && living(e) && M.corrente(dim, bocaVista(p, id).dono, meio(e)));
      x.ate = now() + 16;
    } else {
      x.alvo = e;
      x.ate = now() + ARPAO.dura;
      semQueda.set(p.id, now() + ARPAO.semQueda);
    }
  });
}
function fimDoArpao(id: string) {
  const x = arpoando.get(id);
  if (!x) return;
  arpoando.delete(id);
  try {
    if (x.p.isValid) M.arpaoVoltou(x.p, TIROS[x.id]);
  } catch {}
}
/** o corpo do jogador cabe em `q`? (quatro cantos, dos pés à cabeça) */
function cabe(dim: Dimension, q: Vector3): boolean {
  for (const [dx, dz] of [[0.3, 0.3], [0.3, -0.3], [-0.3, 0.3], [-0.3, -0.3]])
    for (const alto of [0.45, 1.1, 1.75]) {
      const b = dim.getBlock({ x: Math.floor(q.x + dx), y: Math.floor(q.y + alto), z: Math.floor(q.z + dz) });
      if (!b) return false;
      if (b.location.y + altura(b) > q.y + alto) return false;
    }
  return true;
}
/** um passo do puxão do jogador: por impulso, nunca por teleporte, para a câmera não saltar */
function passoArpao(x: Arpoando, t: number) {
  const p = x.p;
  if (!p.isValid || !living(p) || p.dimension.id !== x.dim || mao(p)?.typeId !== x.id || t > x.ate) return fimDoArpao(p.id);
  const e = x.alvo;
  if (!e) return;
  if (!living(e) || t < getRT(p).dodgeUntil) return para(p);
  const d = { x: e.location.x - p.location.x, y: e.location.y - p.location.y, z: e.location.z - p.location.z };
  const plano = Math.hypot(d.x, d.z);
  if (plano <= ARPAO.para && Math.abs(d.y) < 2) return para(p);
  const u = norm({ x: d.x, y: d.y + 0.6, z: d.z });
  const passo = Math.min(ARPAO.puxa, Math.max(0.3, plano - ARPAO.para + 0.3));
  if (!cabe(p.dimension, add(p.location, mul(u, passo)))) return para(p);
  semQueda.set(p.id, t + ARPAO.semQueda);
  p.clearVelocity();
  p.applyKnockback({ x: u.x * passo, z: u.z * passo }, Math.max(-0.3, Math.min(0.55, u.y * passo + 0.05)));
  if (t % 2 === 0) M.corrente(p.dimension, up(p.location, 1.2), meio(e));
}
function para(p: Player) {
  try {
    p.clearVelocity();
  } catch {}
  fimDoArpao(p.id);
}

// ======================= morteiro de mão =======================
interface Granada {
  dono: Player;
  dim: Dimension;
  pos: Vector3;
  vel: Vector3;
  dano: number;
  postura: number;
  nasceu: number;
  /** do ponto da física até a boca desenhada */
  desvio: Vector3;
  /** tick da explosão, depois que caiu */
  explode?: number;
}
const granadas: Granada[] = [];
function solido(dim: Dimension, q: Vector3): boolean {
  try {
    const b = dim.getBlock({ x: Math.floor(q.x), y: Math.floor(q.y), z: Math.floor(q.z) });
    if (!b) return true;
    if (b.isAir || b.isLiquid || b.typeId.startsWith("minecraft:light_block") || b.typeId.startsWith("fendas:luz_")) return false;
    return b.location.y + altura(b) > q.y;
  } catch {
    return true;
  }
}
function lancaGranada(p: Player, T: Tiro, d: number, boca: Vector3, dir: Vector3, desvio: Vector3) {
  const M_ = MORTEIRO;
  let vel = add(mul(dir, M_.vel), { x: 0, y: M_.sobe, z: 0 });
  const alvo = lockTarget(p);
  if (alvo && living(alvo)) {
    // com a mira presa: o arco que cai nos pés do alvo
    const q = sub(alvo.location, boca);
    const dist = Math.hypot(q.x, q.z);
    const passos = Math.max(8, Math.round(Math.min(dist, T.alcance!) / M_.vel));
    const k_ = dist > T.alcance! ? T.alcance! / dist : 1;
    vel = { x: (q.x * k_) / passos, y: q.y / passos + (M_.gravidade * (passos - 1)) / 2, z: (q.z * k_) / passos };
  }
  if (granadas.length >= 12) granadas.shift();
  granadas.push({ dono: p, dim: p.dimension, pos: { ...boca }, vel, dano: d, postura: T.postura, nasceu: now(), desvio });
}
/** explosão só de dano: nenhum bloco muda, aliado e quem atirou não se ferem, parede protege */
function explode(g: Granada) {
  const centro = up(g.pos, 0.5);
  M.granadaExplode(g.dim, g.pos);
  const p = g.dono;
  if (!p.isValid) return;
  for (const e of enemiesNear(g.dim, g.pos, MORTEIRO.raio, p)) {
    const q = sub(meio(e), centro);
    const l = Math.hypot(q.x, q.y, q.z);
    if (l > 0.8 && rayReach(p, centro, mul(q, 1 / l), l) < l - 0.9) continue;
    const plano = Math.hypot(e.location.x - g.pos.x, e.location.z - g.pos.z);
    if (!semHabilidade(() => dealDamage(e, g.dano * (1 - MORTEIRO.borda * Math.min(1, plano / MORTEIRO.raio)), p, "magic", "distancia")) || !living(e)) continue;
    addPostureExt(e, posturaEm(e, g.postura));
    if (!forte(e) && e.typeId !== "minecraft:player")
      try {
        const u = norm({ x: e.location.x - g.pos.x, y: 0, z: e.location.z - g.pos.z });
        e.applyKnockback({ x: u.x * 0.6, z: u.z * 0.6 }, 0.25);
      } catch {}
  }
}
function passoGranadas(t: number) {
  for (let i = granadas.length - 1; i >= 0; i--) {
    const g = granadas[i];
    try {
      if (g.explode !== undefined) {
        if (t >= g.explode) {
          granadas.splice(i, 1);
          explode(g);
        } else if ((g.explode - t) % 3 === 0) M.granadaAviso(g.dim, g.pos, MORTEIRO.raio);
        continue;
      }
      // em dois meios passos, para não atravessar parede fina nem passar por dentro de ninguém
      for (let m = 0; m < 2 && g.explode === undefined; m++) {
        const q = add(g.pos, mul(g.vel, 0.5));
        const bateu = solido(g.dim, q);
        const corpo = !bateu && enemiesNear(g.dim, q, 2.5, g.dono).some((e) => Math.hypot(e.location.x - q.x, e.location.z - q.z) < 0.7 && q.y > e.location.y && q.y < e.location.y + 2);
        if (!bateu) g.pos = q;
        if (bateu || corpo || t - g.nasceu > MORTEIRO.vida) g.explode = t + MORTEIRO.pavio;
      }
      g.vel.y -= MORTEIRO.gravidade;
      M.granadaNoAr(g.dim, add(g.pos, mul(g.desvio, Math.max(0, 1 - (t - g.nasceu) / 6))));
      if (g.explode !== undefined) {
        while (!solido(g.dim, { ...g.pos, y: g.pos.y - 0.5 }) && g.pos.y > g.dim.heightRange.min) g.pos = { ...g.pos, y: g.pos.y - 0.5 };
        M.granadaAviso(g.dim, g.pos, MORTEIRO.raio);
      }
    } catch (e) {
      granadas.splice(i, 1);
      log("granada falhou", String(e));
    }
  }
}

// ======================= Olho do Falcão (Cinza) e ganchos de dano =======================
export const olhoFalcao = new Map<string, { ate: number; n: number }>();
function estrelaFalcao(alvo: Entity) {
  system.run(() => {
    if (!alvo.isValid) return;
    M.marcaCabeca(alvo.dimension, up(alvo.location, 0.6));
  });
}
hurtHooks.push((ev) => {
  if (ev.damageSource.cause === EntityDamageCause.fall && (semQueda.get(ev.hurtEntity.id) ?? 0) > now()) {
    ev.cancel = true;
    return;
  }
  if (ev.damageSource.cause !== EntityDamageCause.projectile) return;
  const o = olhoFalcao.get(ev.damageSource.damagingEntity?.id ?? "");
  if (o && now() <= o.ate && o.n > 0) {
    o.n--;
    ev.damage *= 1.5;
    estrelaFalcao(ev.hurtEntity);
  }
  const flecha = ev.damageSource.damagingProjectile;
  const x = flecha && noAr.get(flecha.id);
  if (!x) return;
  noAr.delete(flecha.id);
  const alvo = ev.hurtEntity;
  const cabeca = !x.travada && cabecaNaLinha(alvo, x.pos, norm(x.vel));
  const c = naCabeca(alvo, cabeca);
  const naFlecha = x.dourada ? Math.min(c.dano, TETO_BONUS / PONTO.dano) : c.dano;
  ev.damage *= naFlecha;
  // soltar no ponto, cabeça e distância (já no golpe) dividem o mesmo teto
  const tudo = (x.dourada ? PONTO.dano : 1) * naFlecha * tiroEmCurso.aplicado;
  if (tudo > TETO_BONUS) ev.damage *= Math.max(1 / tiroEmCurso.aplicado, TETO_BONUS / tudo);
  const post = posturaFlecha.get(flecha.id);
  if (post !== undefined) posturaFlecha.set(flecha.id, posturaEm(alvo, post * c.postura));
  system.run(() => {
    if (!alvo.isValid) return;
    if (cabeca) M.marcaCabeca(alvo.dimension, meio(alvo));
    efeitoFlecha(x, alvo);
  });
});

/** testes e limpeza */
export const distanciaTeste = { noAr, nevoas, granadas, arpoando, semQueda, puxando, proximo, ultimoClique, passoPuxar, naNevoa };

/** tudo que está no meio do caminho de um jogador (morreu ou saiu) */
function larga(id: string) {
  for (const m of [puxando, recarga, gatilho, arpoando, ultimoClique, olhoFalcao]) m.delete(id);
  semQueda.delete(id);
  for (let i = granadas.length - 1; i >= 0; i--) if (granadas[i].dono.id === id) granadas.splice(i, 1);
}

export function startDistancia() {
  const distraido = freios.distraido;
  freios.distraido = (e) => !!distraido?.(e) || naNevoa(e);
  cliqueHooks.push(cliqueDoRevolver);
  world.afterEvents.itemStartUse.subscribe((ev) => {
    const T = TIROS[ev.itemStack?.typeId ?? ""];
    if (T?.puxa) comecaPuxar(ev.source, ev.itemStack.typeId);
    else if (T?.auto && !ev.source.isSneaking) gatilho.set(ev.source.id, ev.itemStack.typeId);
  });
  // soltar dispara os dois eventos: acabaPuxar só age na primeira vez
  const fim = (p: Player) => (acabaPuxar(p), void gatilho.delete(p.id));
  world.afterEvents.itemReleaseUse.subscribe((ev) => fim(ev.source));
  world.afterEvents.itemStopUse.subscribe((ev) => fim(ev.source));
  // arco comum e besta do jogo: com a mira presa, a flecha vai no alvo; e vale o tiro na cabeça
  world.afterEvents.entitySpawn.subscribe((ev) => {
    const e = ev.entity;
    try {
      if (e.typeId !== "minecraft:arrow" || danoFlecha.has(e.id) || noAr.has(e.id)) return;
      const dono = e.getComponent("minecraft:projectile")?.owner as Player | undefined;
      if (dono?.typeId !== "minecraft:player") return;
      playAct(dono, "ar_solta");
      const alvo = lockTarget(dono);
      const v = e.getVelocity();
      const s = Math.hypot(v.x, v.y, v.z);
      if (weaponKind(mao(dono)) === "bow") registra(e, { pos: e.location, vel: v, dono, tipo: "comum", dourada: false, travada: !!alvo, comum: true });
      if (alvo && living(alvo) && s > 0.3) guia(e, alvo, s);
    } catch {}
  });
  // a flecha de fumaça também serve atirada no chão
  world.afterEvents.projectileHitBlock.subscribe((ev) => {
    const x = noAr.get(ev.projectile?.id ?? "");
    if (!x) return;
    noAr.delete(ev.projectile.id);
    if (x.tipo === "comum") return;
    if (x.tipo === "fumaca") solta_fumaca(ev.dimension, ev.location);
    else M.flechaAcertou(ev.dimension, ev.location, x.tipo);
    try {
      ev.projectile.remove();
    } catch {}
  });
  world.afterEvents.playerLeave.subscribe((ev) => {
    larga(ev.playerId);
    for (const m of [proximo, mirando, maoQuente]) m.delete(ev.playerId);
    for (const c of [...carga.keys()]) if (c.startsWith(ev.playerId + "|")) carga.delete(c);
  });
  world.afterEvents.entityDie.subscribe((ev) => {
    if (ev.deadEntity.typeId === "minecraft:player") larga(ev.deadEntity.id);
  });
  system.runInterval(() => {
    const t = now();
    voo();
    passoNevoa();
    passoGranadas(t);
    for (const x of [...arpoando.values()]) {
      try {
        passoArpao(x, t);
      } catch (e) {
        arpoando.delete(x.p.id);
        log("arpão falhou", String(e));
      }
    }
    for (const p of world.getAllPlayers()) {
      try {
        const id = mao(p)?.typeId ?? "";
        passoPuxar(p, id, t);
        passoRecarga(p, id, t);
        if (gatilho.get(p.id) && gatilho.get(p.id) === id) dispara(p, id);
      } catch (e) {
        log("combate à distância falhou", String(e));
      }
    }
  }, 1);
}
