import { armaGasta, avisaGasta } from "../core/desgaste";
import { cura } from "../core/cura";
import { armaSombra, punhosValem } from "../combat/origens";
import { TIROS } from "../combat/tiro_dados";
import { Dimension, Entity, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import { naVez, danoDoMod,
  COL,
  RGBA,
  add,
  alive,
  dist,
  dealDamage,
  distXZ,
  enemiesNear,
  fx,
  isEnemy,
  isTarget,
  living,
  line,
  msg,
  mul,
  norm,
  now,
  playersNear,
  sound,
  sub,
  up, naMira,
  semEmpurrao,
} from "../core/util";
import { custoPossivel, getRT, maxMp, maxSt, podePagarMp, spendMp, spendSt, total, naVassoura } from "../combat/state";
import { semFoice } from "../combat/foice_base";
import { addPostureExt, aoEsquivar, ehChefePostura, getMarks, hurtHooks, posturaBase, posturaCheia } from "../combat/combat";
import { playAct as anim } from "../combat/anim";
import { launch } from "../combat/projectiles";
import { speedTrail } from "../combat/trails";
import { CLASS_BY_ID, UNLOCK_LEVELS } from "./defs";
import { liberado, poderesDe } from "../races/poderes";
import { encerraForma, formaDe } from "../races/formas";
import { aimDir, lockTarget } from "../combat/lockon";
import { flash, lightAt } from "../core/light";
import { brilha } from "../magia/brilho";
import { cancela, conjura, conjuracaoDe, noRitmo, encerraNoGolpe, encerraSustentada, estaConjurando, impede, startConjuracao, sustentando } from "../magia/conjuracao";
import { congela, startEstados } from "../magia/estados";
import { alcanca, toca } from "../magia/formas";
import { marcaRaio } from "../magia/segundo";
import { EL, condutor, crava, meteoroGuiado, racha } from "../magia/elementais";
import { aponta, liga, move, segue, solto, tira } from "../magia/efeitos";
import { soltaSinal } from "../magia/sinais";
import { startTemporarios } from "../magia/temporarios";
import { ajusteDe, soltou } from "../magia/ajustes";
import { cdDe } from "../magia/maestria";
import { herdeiro } from "../magia/herdeiro";
import { emAula, saiuSemConjurar } from "../magia/aula";
import { PROPRIAS, SKILLS, propriaDe, canUse, migrate, weaponArt, weaponOk } from "../build/memory";
import { TECNICAS_TIRO, sabeTecnica, tecnicaDaArma } from "../build/tecnicas_tiro";
import { DE_PRESSAGIO, forcaDeEfeito } from "../combat/pressagio";
import { antesDaMagia, duraPraga, ecoArcano, herdaPraga, morreuMaldito, novaPraga } from "../magia/passivas";
import { CATALYSTS, catalystFor, fits, mainhand, maoEsquerda, weaponKind, weaponMult } from "../build/scaling";
import { efeitoHostil } from "../combat/pvp";
import { dura, larga, nomeDaMagia } from "../magia/favores";
import { acende } from "../core/camadas";
import { VFX_DURA } from "../core/vfx_dados";
import { raioBloco } from "../core/raio";

export interface Ability {
  id: string;
  name: string;
  desc: string;
  mp?: number;
  st?: number;
  cd: number; // ticks
  racial?: boolean;
  cast: (p: Player) => boolean; // false = não gastou (sem alvo etc.)
}

/** nomes usados por duas habilidades: a segunda apagaria a primeira sem ninguém notar */
export const repetidas: string[] = [];
class Registro extends Map<string, Ability> {
  set(id: string, a: Ability) {
    if (this.has(id) && this.get(id) !== a) {
      repetidas?.push(id);
      console.warn("[Fendas] ERRO: duas habilidades com o nome", id);
    }
    return super.set(id, a);
  }
}
const A: Map<string, Ability> = new Registro();
const def = (a: Ability) => A.set(a.id, a);
export const ABILITIES = A;

// ---------- utilidades ----------
export function eyeRay(p: Player, maxDistance: number): Entity | undefined {
  const lt = lockTarget(p);
  if (lt && living(lt)) {
    const d = Math.hypot(lt.location.x - p.location.x, lt.location.y - p.location.y, lt.location.z - p.location.z);
    if (d <= maxDistance + 1) return lt;
    msg(p, `§7Alvo travado longe demais (${d.toFixed(0)}/${maxDistance} blocos).`);
    return undefined;
  }
  try {
    const hits = naMira(p, maxDistance);
    for (const h of hits) if (isTarget(h.entity, p)) return h.entity;
  } catch {}
  return undefined;
}
/** distância livre de blocos sólidos ao longo de dir */
export function rayReach(p: Player, from: Vector3, dir: Vector3, max: number) {
  try {
    const b = raioBloco(p.dimension, from, dir, max, { includePassableBlocks: false });
    if (b) return Math.min(max, Math.hypot(b.block.x + 0.5 - from.x, b.block.y + 0.5 - from.y, b.block.z + 0.5 - from.z));
  } catch {}
  return max;
}
/** inimigos a até `w` blocos da linha from→from+dir*len */
export function enemiesAlong(dim: Dimension, from: Vector3, dir: Vector3, len: number, w: number, dono?: Entity): Entity[] {
  const mid = add(from, mul(dir, len / 2));
  return enemiesNear(dim, mid, len / 2 + w + 3, dono).filter((e) => {
    // a linha passa pelo corpo, e não por um ponto fixo: os altos e largos eram errados mesmo com a mira presa neles
    let meia = 0.3, alto = 1.8;
    try {
      const { extent } = e.getAABB();
      meia = Math.min(1.6, (extent.x + extent.z) / 2);
      alto = extent.y * 2;
    } catch {}
    const rx = e.location.x - from.x, rz = e.location.z - from.z;
    const plano = Math.hypot(dir.x, dir.z);
    const along = plano > 0.05 ? (rx * dir.x + rz * dir.z) / (plano * plano) : (e.location.y + alto / 2 - from.y) * Math.sign(dir.y);
    if (along < 0 || along > len + w + meia) return false;
    const y = from.y + dir.y * along;
    const fora = Math.max(e.location.y - y, y - (e.location.y + alto), 0);
    return Math.hypot(Math.max(0, Math.hypot(rx - dir.x * along, rz - dir.z * along) - Math.max(0, meia - 0.3)), fora) <= w;
  });
}
const heal = cura;
/** gira um vetor no plano XZ (graus) — usado pra espalhar as 3 fissuras de Fenda Terrestre */
export function rotateY(v: Vector3, deg: number): Vector3 {
  const r = (deg * Math.PI) / 180;
  const c = Math.cos(r), s = Math.sin(r);
  return { x: v.x * c + v.z * s, y: v.y, z: -v.x * s + v.z * c };
}
/** v0.11: Marca do Destino (encantamento) — próximo dano de habilidade no alvo marcado ganha +25% e consome a marca */
const fateMarks = new Map<string, number>();
/** tira o desenho da marca quando ela é consumida */
const agulhas = new Map<string, () => void>();
/** hook de teste: alvo tem a Marca do Destino ativa agora? (fendas:sim novas) */
/** para o sim: marca sem passar pelo lançamento */
export const marcaTeste = (e: Entity) => void fateMarks.set(e.id, now() + 200);
export function isFated(e: Entity): boolean {
  const until = fateMarks.get(e.id);
  return until !== undefined && now() < until;
}
/** A Sobrecarga saiu na 0.15.52: o Feiticeiro agora carrega um golpe num alvo só (magia/passivas.ts, no toque da magia).
 *  As duas funções ficam, neutras, porque as magias ainda as chamam. */
export function overchargeMult(_p: Player) {
  return { mult: 1, crit: false };
}
export function afterSpell(_p: Player) {}
// ---------- zonas (Bosque Vivo) ----------
interface Zone {
  dim: Dimension;
  c: Vector3;
  r: number;
  until: number;
  owner: string;
}
const zones: Zone[] = [];

// ======================= HABILIDADES DE CLASSE (nível 1) =======================
/** o máximo que o golpe de um acerto só espera a janela de outro abrir */
const ESPERA = 30;

def({
  id: "brado",
  name: "Brado de Guerra",
  desc: "Por 6 segundos, você resiste mais, os aliados a até 8 blocos batem mais forte e os inimigos enfraquecem.",
  st: 40,
  cd: 400,
  cast: (p) => {
    anim(p, "roar");
    const dim = p.dimension;
    p.addEffect("resistance", 120, { amplifier: 0 });
    for (const a of playersNear(dim, p.location, 8))
      if (a.id !== p.id) {
        a.addEffect("strength", 120, { amplifier: 0 });
        fx(dim, "fendas:column", a.location, { color: COL.sangue, radius: 0.5, count: 14 });
      }
    for (const e of enemiesNear(dim, p.location, 8)) {
      e.addEffect("weakness", 120, { amplifier: 0 });
      e.addEffect("slowness", 40, { amplifier: 0 });
      fx(dim, "fendas:burst", up(e.location, 1), { color: COL.sangue, count: 10, speed: 2 });
    }
    fx(dim, "fendas:ring", up(p.location, 0.2), { color: COL.sangue, radius: 8, count: 60, size: 0.3 });
    const c = { ...p.location };
    system.runTimeout(() => fx(dim, "fendas:ring", up(c, 0.4), { color: COL.fogo, radius: 5, count: 40 }), 4);
    fx(dim, "fendas:embers", up(p.location, 1), { count: 30, radius: 0.8 });
    sound(dim, "mob.ravager.roar", p.location, 0.8, 1.3);
    return true;
  },
});

def({
  id: "orbe",
  name: "Orbe Arcana",
  desc: "Uma esfera que persegue o alvo e explode em 3 blocos. Causa 4 de dano, mais 0,5 por ponto de Intelecto.",
  mp: 20,
  cd: 30,
  cast: (p) => {
    anim(p, "cast_forward");
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const { mult } = overchargeMult(p);
    const color = COL.arcano;
    const dmg = SKILLS.orbe.base * P() * mult;
    const dim = p.dimension;
    // o astrolábio acompanha o projétil, que persegue o alvo
    let astro: Entity | undefined;
    launch({
      dim,
      pos: add(head, mul(dir, 0.9)),
      vel: mul(dir, 0.9),
      owner: p,
      ttl: 60,
      radius: 0.6,
      particle: "",
      trail: (pos, age) => {
        if (!astro) astro = solto(dim, "mg_orbe", pos);
        move(astro, pos);
        lightAt(dim, pos, 12, 3);
        if (age % 2 === 0) fx(dim, "fendas:mote", pos, { color, count: 2, speed: 0.4, size: 0.09 });
      },
      hits: "inimigos",
      homing: 0.12,
      onHit: (pos) => {
        tira(astro);
        // o estouro cobre os 3 blocos que ferem
        solto(dim, "mg_estouro_mana", pos, 2.6);
        fx(dim, "fendas:burst", pos, { color, count: 12, speed: 6 });
        flash(dim, pos, 15, 6);
        sound(dim, "random.explode", pos, 0.35, 1.7);
        sound(dim, "mob.allay.item_given", pos, 1, 0.6);
        // espera o meio segundo do próprio tiro da Centelha, ou o jogo engole o estouro
        const pegos = enemiesNear(dim, pos, 3, p).filter((e) => naVez(e, p, ESPERA, () => dealDamage(e, dmg, p, "magic", "arcano")));
        ecoArcano(p, dim, pos, 3, dmg, pegos, custoMana(p, A.get("orbe")!));
      },
    });
    sound(dim, "mob.evocation_illager.cast_spell", p.location, 0.5, 1.6);
    afterSpell(p);
    return true;
  },
});

def({
  id: "luz",
  name: "Luz Restauradora",
  desc: "Cura você e os aliados a até 6 blocos e limpa Veneno e Decomposição. Cura 4 de vida, mais 0,4 por ponto de Fé.",
  mp: 30,
  cd: 300,
  cast: (p) => {
    anim(p, "cast_raise");
    const d = getData(p);
    const dim = p.dimension;
    const amt = SKILLS.luz.base * P();
    let asas = 0;
    for (const a of playersNear(dim, p.location, larga(p, "luz", 6))) {
      heal(a, amt);
      a.removeEffect("poison");
      a.removeEffect("wither");
      // no máximo três desenhos por lançamento (Switch 2); os outros ficam só com o brilho
      if (asas++ < 3) {
        const asa = solto(dim, "mg_cura", a.location);
        segue(asa, () => (a.isValid ? a.location : undefined), 24);
      }
      const al = { ...a.location };
      system.runTimeout(() => fx(dim, "fendas:mote", up(al, 2.2), { color: COL.branco, count: 8, speed: 0.6, size: 0.15 }), 6);
    }
    sound(dim, "beacon.power", p.location, 0.7, 1.5);
    sound(dim, "random.orb", p.location, 1, 0.6);
    return true;
  },
});

def({
  id: "saraivada",
  name: "Saraivada",
  desc: "Dispara 5 flechas em leque. Cada uma causa 3 de dano, mais 0,3 por ponto de Destreza.",
  st: 35,
  cd: 200,
  cast: (p) => {
    anim(p, "volley");
    const d = getData(p);
    const dim = p.dimension;
    const dmg = SKILLS.saraivada.base * P();
    const head = p.getHeadLocation();
    const ad = aimDir(p); // trava de alvo: o leque sai centrado no alvo
    const baseYaw = Math.atan2(-ad.x, ad.z);
    const basePitch = -Math.asin(Math.max(-1, Math.min(1, ad.y)));
    for (const off of [-20, -10, 0, 10, 20]) {
      const yaw = baseYaw + (off * Math.PI) / 180;
      const pitch = basePitch;
      const dir = { x: -Math.sin(yaw) * Math.cos(pitch), y: -Math.sin(pitch), z: Math.cos(yaw) * Math.cos(pitch) };
      launch({
        dim,
        pos: add(head, mul(dir, 0.8)),
        vel: mul(dir, 2.2),
        owner: p,
        ttl: 25,
        radius: 0.5,
        particle: "",
        trail: (pos) => {
          fx(dim, "fendas:mote", pos, { color: COL.vento, size: 0.1, life: 0.3, speed: 0 });
          fx(dim, "fendas:mote", add(pos, mul(dir, -0.6)), { color: COL.esmeralda, size: 0.06, life: 0.25, speed: 0 });
        },
        hits: "inimigos",
        onHit: (pos, t) => {
          fx(dim, "fendas:burst", pos, { color: COL.vento, count: 10, speed: 3, size: 0.1 });
          if (t) dealDamage(t, dmg, p, "magic", "distancia");
        },
      });
    }
    fx(dim, "fendas:feathers", add(head, mul(p.getViewDirection(), 1)), { color: COL.branco, count: 6, speed: 2 });
    sound(dim, "random.bow", p.location, 1, 1.2);
    sound(dim, "crossbow.shoot", p.location, 0.8, 1.4);
    return true;
  },
});

def({
  id: "passo_sombrio",
  name: "Passo Sombrio",
  desc: "Você surge atrás de um alvo a até 12 blocos e fica invisível por 2 segundos.",
  st: 30,
  cd: 240,
  cast: (p) => {
    const t = eyeRay(p, 12);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    const dim = p.dimension;
    const tv = t.getViewDirection();
    const back = norm({ x: tv.x, y: 0, z: tv.z });
    const dest = { x: t.location.x - back.x * 1.4, y: t.location.y, z: t.location.z - back.z * 1.4 };
    fx(dim, "fendas:smoke", up(p.location, 1), { count: 18, radius: 0.6, size: 0.6 });
    fx(dim, "fendas:wisp", up(p.location, 0.5), { color: COL.sombra, count: 4 });
    line(dim, "fendas:mote", up(p.location, 1), up(dest, 1), 0.7, { color: COL.sombra, size: 0.14, life: 0.4, speed: 0 });
    p.teleport(dest, { facingLocation: { ...t.location, y: t.location.y + 1 } });
    armaSombra(p);
    p.addEffect("invisibility", 40, { amplifier: 0, showParticles: false });
    fx(dim, "fendas:smoke", up(dest, 1), { count: 14, radius: 0.4 });
    fx(dim, "fendas:burst", up(t.location, 1.2), { color: COL.sombra, count: 16, speed: 2 });
    sound(dim, "mob.endermen.portal", dest, 0.6, 1.4);
    return true;
  },
});

def({
  id: "bosque",
  name: "Bosque Vivo",
  desc: "Abre um círculo de 5 blocos por 8 segundos. Dentro dele, aliados regeneram vida e inimigos ficam lentos.",
  mp: 35,
  cd: 360,
  cast: (p) => {
    anim(p, "slam");
    const dim = p.dimension;
    zones.push({ dim, c: { ...p.location }, r: 5, until: now() + dura(p, "bosque", 160), owner: p.id });
    aponta(dim, "mg_bosque", p.location, { x: 0, y: 0, z: 1 });
    fx(dim, "fendas:leaves", up(p.location, 1), { color: COL.natureza, count: 30, radius: 2, speed: 2 });
    sound(dim, "block.azalea_leaves.place", p.location, 1, 0.8);
    sound(dim, "mob.allay.idle_holding", p.location, 1, 0.7);
    return true;
  },
});

def({
  id: "palma",
  name: "Palma Trovejante",
  desc: "De mãos vazias (Emblema) ou, se for Monge, com luvas: um soco que arremessa o alvo, quebra a postura dos comuns e abala muito a dos chefes. Causa 6 de dano, mais 0,4 por ponto de Destreza.",
  st: 30,
  cd: 160,
  cast: (p) => {
    const t = eyeRay(p, 4.5);
    if (!t) {
      msg(p, "§7Chegue mais perto do alvo.");
      return false;
    }
    anim(p, "palm");
    const d = getData(p);
    const dim = p.dimension;
    dealDamage(t, SKILLS.palma.base * P(), p);
    const dir = norm(sub(t.location, p.location));
    try {
      t.applyKnockback({ x: dir.x * 2.2, z: dir.z * 2.2 }, 0.45);
    } catch {}
    addPostureExt(t, ehChefePostura(t) ? posturaBase(t) / 3 : posturaCheia(t));
    const hit = up(t.location, 1);
    fx(dim, "fendas:orb", hit, { color: COL.sagrado, size: 1.4, life: 0.1 });
    fx(dim, "fendas:ring", hit, { color: COL.vento, radius: 2.2, count: 30 });
    fx(dim, "fendas:burst", hit, { color: COL.sagrado, count: 24, speed: 5 });
    fx(dim, "fendas:bolt", hit, { color: COL.raio, count: 4 });
    sound(dim, "random.explode", t.location, 0.35, 1.9);
    sound(dim, "mob.irongolem.hit", t.location, 1, 0.8);
    return true;
  },
});

/** ⚖ Maldição Definhante: alcance em volta do alvo e quantos ela pega */
const MALDICAO_RAIO = 4;
const MALDICAO_MAX = 6;
const definhando = new Map<string, number>();
/** quantas vezes a maldição de cada um já pulou, e o quanto ela fere */
const pragas = new Map<string, { pulos: number; golpe: number }>();
/** marca o alvo, deixa-o lento e tira um pouco de vida por segundo; lançar de novo recomeça, não soma */
function definha(p: Player, e: Entity, dura: number, golpe: number, pulos = 0) {
  if (pragas.size > 300) pragas.clear();
  pragas.set(e.id, { pulos, golpe });
  e.addEffect("slowness", dura, { amplifier: 0, showParticles: false });
  const m = getMarks(e);
  const dim = e.dimension;
  m.cursedUntil = now() + dura;
  m.cursedBy = p.id;
  const coroa = solto(dim, "mg_maldito", up(e.getHeadLocation(), 0.1));
  segue(coroa, () => (alive(e) ? up(e.getHeadLocation(), 0.1) : undefined), 22);
  const id = e.id;
  const fim = now() + dura;
  const vez = system.runInterval(() => {
    if (definhando.get(id) !== vez || !p.isValid || !alive(e) || now() > fim) {
      system.clearRun(vez);
      if (definhando.get(id) === vez) definhando.delete(id);
      return;
    }
    // trilha própria: o tique não engole os outros golpes do Bruxo nem é engolido por eles
    if (dealDamage(e, golpe, p, "magic", "trevas", true, "maldicao")) semEmpurrao(e);
  }, 20);
  definhando.set(id, vez);
}
def({
  id: "maldicao",
  name: "Maldição Definhante",
  desc: "Amaldiçoa o alvo e quem estiver a até 4 blocos dele. Por 8 segundos, eles ficam lentos, perdem vida e recebem 15% mais dano do grupo. Quem morrer assim explode em sombras.",
  mp: 25,
  cd: 50,
  cast: (p) => {
    const t = eyeRay(p, 16);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    anim(p, "cast_forward");
    const dim = p.dimension;
    const dura = duraPraga(p, 160);
    novaPraga(p);
    const golpe = SKILLS.maldicao.base * P() * forcaDeEfeito(p);
    const centro = { ...t.location };
    const perto = enemiesNear(dim, centro, larga(p, "maldicao", MALDICAO_RAIO), p)
      .filter((e) => e.id !== t.id && alive(e))
      .sort((a, b) => dist(a.location, centro) - dist(b.location, centro));
    line(dim, "fendas:mote", p.getHeadLocation(), up(centro, 1), 0.6, { color: COL.maldicao, size: 0.1, life: 0.5, speed: 0.1 });
    for (const e of [t, ...perto].slice(0, MALDICAO_MAX)) definha(p, e, dura, golpe);
    sound(dim, "mob.wither.ambient", t.location, 0.4, 1.5);
    afterSpell(p);
    return true;
  },
});

def({
  id: "lanca_raios",
  name: "Lança de Raios",
  desc: "Um raio de 16 blocos que procura água e metal: ele se entorta para pegar quem está molhado ou de armadura de metal perto da mira, e fere esses com metade a mais. Causa 12 de dano e marca quem atingir para um segundo choque.",
  mp: 25,
  cd: 40,
  cast: (p) => {
    anim(p, "cast_forward");
    const d = getData(p);
    const dim = p.dimension;
    const { mult, crit } = overchargeMult(p);
    const color = crit ? COL.sobrecarga : COL.raio;
    const dmg = SKILLS.lanca_raios.base * P() * mult;
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const reach = rayReach(p, head, dir, larga(p, "lanca_raios", 16));
    const naLinha = enemiesAlong(dim, head, dir, reach, 1.2, p);
    // o que conduz, um pouco fora da linha, puxa o raio até lá
    const desvio = enemiesNear(dim, add(head, mul(dir, reach / 2)), reach / 2 + 2, p)
      .filter((e) => {
        if (naLinha.some((x) => x.id === e.id) || !living(e) || !condutor(e)) return false;
        const q = sub(up(e.location, 0.9), head);
        const l = Math.hypot(q.x, q.y, q.z) || 1;
        return l <= reach + 1 && (q.x * dir.x + q.y * dir.y + q.z * dir.z) / l > EL.raio.desvio && alcanca(dim, head, e);
      })
      .sort((a, b) => dist(a.location, head) - dist(b.location, head))
      .slice(0, EL.raio.extras);
    for (const e of [...naLinha, ...desvio]) {
      const peso = condutor(e) ? EL.raio.conduz : 1;
      if (desvio.includes(e)) {
        const q = sub(up(e.location, 0.9), head);
        const ao = Math.max(1, q.x * dir.x + q.y * dir.y + q.z * dir.z - 2);
        liga(dim, "mg_raio_liga", add(head, mul(dir, ao)), up(e.location, 0.9));
      }
      toca(p, e, { dominio: "raio", dano: dmg, mult: () => peso });
      solto(dim, "relampago", e.location, peso > 1 ? 1.6 : 1.1);
      marcaRaio(p, e, dmg * peso * 0.4);
    }
    // o eixo sai um pouco abaixo do olho, para não cobrir a mira
    const start = add(head, add(mul(dir, 0.8), { x: 0, y: -0.35, z: 0 }));
    const end = add(head, mul(dir, reach));
    liga(dim, "mg_lanca_raio", start, end);
    soltaSinal(dim, end, dir, "raio", 2);
    for (let s = 1.5; s < reach; s += 3) flash(dim, add(head, mul(dir, s)), 15, 4);
    flash(dim, end, 15, 6);
    fx(dim, "fendas:burst", end, { color, count: 12, speed: 6, size: 0.1 });
    sound(dim, "ambient.weather.lightning.impact", p.location, 0.3, crit ? 0.8 : 1.6);
    afterSpell(p);
    return true;
  },
});

// ======================= HABILIDADES RACIAIS =======================
def({
  id: "segundo_folego",
  name: "Segundo Fôlego",
  desc: "Você recupera na hora 60% da stamina e 6 de vida.",
  cd: 1800,
  racial: true,
  cast: (p) => {
    const r = getRT(p);
    const ms = maxSt(getData(p));
    r.st = Math.min(ms, r.st + ms * 0.6);
    r.exhaustedUntil = 0;
    heal(p, 6);
    fx(p.dimension, "fendas:column", p.location, { color: COL.sagrado, radius: 0.5, count: 18, speed: 2 });
    fx(p.dimension, "fendas:ring", up(p.location, 0.2), { color: COL.fogo, radius: 2, count: 24 });
    sound(p.dimension, "random.drink", p.location, 1, 0.8);
    return true;
  },
});

def({
  id: "passo_veu",
  name: "Passo do Véu",
  desc: "Você atravessa até 8 blocos na direção do olhar e fere quem estiver no caminho. Causa 4 de dano, mais 0,3 por ponto de Destreza.",
  st: 20,
  cd: 360,
  racial: true,
  cast: (p) => {
    const dim = p.dimension;
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const flat = norm({ x: dir.x, y: 0, z: dir.z });
    let dist = 8;
    try {
      const b = raioBloco(dim, head, flat, 8, { includePassableBlocks: false });
      if (b) dist = Math.max(0, Math.hypot(b.block.x + 0.5 - head.x, b.block.z + 0.5 - head.z) - 1.2);
    } catch {}
    const from = { ...p.location };
    const to = { x: from.x + flat.x * dist, y: from.y + 0.1, z: from.z + flat.z * dist };
    const dmg = 4 + 0.3 * total(getData(p), "des");
    for (const e of enemiesNear(dim, { x: (from.x + to.x) / 2, y: from.y, z: (from.z + to.z) / 2 }, dist / 2 + 1.5, p)) {
      const rel = sub(e.location, from);
      const along = rel.x * flat.x + rel.z * flat.z;
      const perp = Math.abs(rel.x * flat.z - rel.z * flat.x);
      if (along > 0 && along < dist + 1 && perp < 1.5) {
        dealDamage(e, dmg, p, "magic", "trevas");
        fx(dim, "fendas:burst", up(e.location, 1), { color: COL.sombra, count: 14, speed: 3 });
      }
    }
    line(dim, "fendas:smoke", up(from, 1), up(to, 1), 1, { count: 3, radius: 0.2, size: 0.4 });
    line(dim, "fendas:mote", up(from, 1), up(to, 1), 0.4, { color: COL.sombra, size: 0.14, life: 0.5, speed: 0 });
    p.teleport(to, { keepVelocity: false });
    getRT(p).dodgeUntil = now() + 6;
    fx(dim, "fendas:wisp", up(to, 0.5), { color: COL.sombra, count: 5 });
    sound(dim, "mob.endermen.portal", to, 0.6, 0.7);
    return true;
  },
});

// a Forma Bestial e os outros poderes do Mudapele ficam em races/poderes_mudapele.ts
def({
  id: "encanto_feerico",
  name: "Encanto Feérico",
  desc: "Inimigos a até 6 blocos ficam lentos e fracos por 5 segundos, e os aliados regeneram vida.",
  mp: 25,
  cd: 800,
  racial: true,
  cast: (p) => {
    anim(p, "cast_raise");
    const dim = p.dimension;
    for (const e of enemiesNear(dim, p.location, 6)) {
      e.addEffect("slowness", 100, { amplifier: 2 });
      e.addEffect("weakness", 100, { amplifier: 1 });
      fx(dim, "fendas:petals", up(e.location, 2), { color: COL.feerico, count: 8, speed: 0.8, radius: 0.3 });
      fx(dim, "fendas:mote", up(e.location, 2.2), { color: COL.feerico, count: 6, speed: 0.5 });
    }
    for (const a of playersNear(dim, p.location, 6)) a.addEffect("regeneration", 100, { amplifier: 0 });
    fx(dim, "fendas:circle", up(p.location, 0.05), { color: COL.feerico, radius: 12, life: 1.2 });
    fx(dim, "fendas:petals", up(p.location, 1.5), { color: COL.feerico, count: 40, radius: 3, speed: 2 });
    fx(dim, "fendas:spiral", p.location, { color: COL.feerico, radius: 2, count: 40 });
    sound(dim, "mob.allay.item_thrown", p.location, 1, 1.3);
    sound(dim, "random.orb", p.location, 0.6, 1.8);
    return true;
  },
});

def({
  id: "lufada",
  name: "Lufada",
  desc: "O vento joga você para cima e para a frente e empurra os inimigos próximos. Também salva de uma queda no vazio.",
  st: 20,
  cd: 280,
  racial: true,
  cast: (p) => {
    const dim = p.dimension;
    const dir = p.getViewDirection(); // movimento: segue a visão, não a trava
    const flat = norm({ x: dir.x, y: 0, z: dir.z });
    try {
      p.applyKnockback({ x: flat.x * 1.6, z: flat.z * 1.6 }, 1.0);
    } catch {}
    p.addEffect("slow_falling", 50, { amplifier: 0, showParticles: false });
    for (const e of enemiesNear(dim, p.location, 4, p)) {
      const dd = norm(sub(e.location, p.location));
      try {
        e.applyKnockback({ x: dd.x * 1.6, z: dd.z * 1.6 }, 0.5);
      } catch {}
    }
    fx(dim, "fendas:spiral", p.location, { color: COL.vento, radius: 1.5, count: 60, speed: 4 });
    fx(dim, "fendas:ring", up(p.location, 0.2), { color: COL.vento, radius: 4, count: 40 });
    fx(dim, "fendas:feathers", up(p.location, 1), { color: COL.branco, count: 12, speed: 2.5 });
    sound(dim, "mob.breeze.wind_burst", p.location, 1, 1.2);
    return true;
  },
});

def({
  id: "nucleo",
  name: "Núcleo Sobrecarregado",
  desc: "Um pulso empurra e fere todos a até 4 blocos, e você resiste muito mais por 6 segundos. Causa 4 de dano, mais 0,3 por ponto de Força.",
  st: 30,
  cd: 900,
  racial: true,
  cast: (p) => {
    anim(p, "slam");
    const dim = p.dimension;
    p.addEffect("resistance", 120, { amplifier: 1 });
    const dmg = 4 + 0.3 * total(getData(p), "for");
    for (const e of enemiesNear(dim, p.location, 4, p)) {
      dealDamage(e, dmg, p, "magic", "tempestade");
      const dd = norm(sub(e.location, p.location));
      try {
        e.applyKnockback({ x: dd.x * 1.8, z: dd.z * 1.8 }, 0.45);
      } catch {}
    }
    fx(dim, "fendas:orb", up(p.location, 1.1), { color: COL.cobre, size: 2.2, life: 0.15 });
    fx(dim, "fendas:shards", up(p.location, 1), { color: COL.cobre, count: 30, speed: 6, radius: 0.5 });
    fx(dim, "fendas:ring", up(p.location, 0.3), { color: COL.cobre, radius: 4, count: 50, size: 0.3 });
    sound(dim, "random.anvil_land", p.location, 0.6, 0.6);
    sound(dim, "mob.irongolem.repair", p.location, 1, 0.8);
    return true;
  },
});

// ======================= v0.9 — NOVAS HABILIDADES (por escola) =======================
/** ponto-alvo: alvo travado → inimigo na mira → bloco na mira → ponto no ar */
export function targetPoint(p: Player, max: number): Vector3 {
  const t = eyeRay(p, max);
  if (t) return { ...t.location };
  const head = p.getHeadLocation();
  const dir = aimDir(p);
  try {
    const b = raioBloco(p.dimension, head, dir, max, { includePassableBlocks: false });
    if (b) return { x: b.block.x + 0.5, y: b.block.y + 1, z: b.block.z + 0.5 };
  } catch {}
  return add(head, mul(dir, max));
}
export function telegraph(dim: Dimension, c: Vector3, r: number, col: RGBA, ticks: number) {
  for (let k = 0; k < ticks; k += 4) system.runTimeout(() => fx(dim, "fendas:alert", { ...c, y: c.y + 0.05 }, { color: [col[0], col[1], col[2], 0.8], radius: r * 2, life: 0.25 }), k);
}

// ---------------- TÉCNICAS (Cinzas de Guerra) ----------------

// ---------------- FEITIÇOS (cajado · INT) ----------------
def({
  id: "lanca_gelo",
  name: "Lança de Gelo",
  desc: "Uma lança rápida que atravessa inimigos, deixa lento e congela os molhados. Ela fica cravada no primeiro: o próximo golpe nele a parte em estilhaços: um segundo golpe no alvo, ainda mais forte que a lança, e um pouco em quem está perto. Causa 13 de dano. Melhora com o cajado.",
  mp: 22,
  cd: 50,
  cast: (p) => {
    anim(p, "cast_forward");
    const dim = p.dimension;
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const { mult } = overchargeMult(p);
    const dmg = SKILLS.lanca_gelo.base * P() * mult;
    const boca = add(head, mul(dir, 0.9));
    aponta(dim, "mg_lanca_gelo", boca, dir, rayReach(p, boca, dir, 48));
    let marcas = 0;
    let cravada = false;
    launch({
      dim,
      pos: add(head, mul(dir, 0.9)),
      vel: mul(dir, 1.6),
      owner: p,
      ttl: Math.round(larga(p, "lanca_gelo", 30)),
      radius: 0.55,
      particle: "",
      pierce: true,
      trail: (pos, age) => {
        if (age % 3 === 0) fx(dim, "fendas:flakes", pos, { color: COL.gelo, count: 1, size: 0.1, speed: 0.3 });
        lightAt(dim, pos, 8, 2);
      },
      hits: "inimigos",
      onHit: (pos, t) => {
        if (marcas++ < 2) solto(dim, t ? "mg_cristais" : "mg_estilhaca", t ? t.location : pos);
        if (t) {
          // antes do golpe: se ele congelar, a paralisia fica por cima
          t.addEffect("slowness", 60, { amplifier: 1, showParticles: false });
          naVez(t, p, ESPERA, () => (toca(p, t, { dominio: "gelo", dano: dmg }), true));
          solto(dim, "mg_estilhaca", up(t.location, 1), 1.5);
          if (!cravada) crava(p, t, dmg);
          cravada = true;
        }
        sound(dim, "random.glass", pos, 0.5, 1.6);
      },
    });
    sound(dim, "mob.player.hurt_freeze", p.location, 0.6, 1.6);
    afterSpell(p);
    return true;
  },
});

def({
  id: "teleporte",
  name: "Passo Arcano",
  desc: "Teleporte curto de até 8 blocos (rumo ao alvo travado ou para onde olha).",
  mp: 18,
  cd: 120,
  cast: (p) => {
    const dim = p.dimension;
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const flat = norm({ x: dir.x, y: 0, z: dir.z });
    const dist = Math.max(0, rayReach(p, head, flat, 8) - 1);
    if (dist < 1) return false;
    const from = { ...p.location };
    const to = { x: from.x + flat.x * dist, y: from.y + 0.05, z: from.z + flat.z * dist };
    solto(dim, "mg_portal", from, undefined, flat);
    line(dim, "fendas:twinkle", up(from, 1), up(to, 1), 0.6, { color: COL.arcanoClaro, size: 0.15, life: 0.35 });
    p.teleport(to, { keepVelocity: false });
    // atrás de quem chega: em cima da pessoa o desenho tamparia a tela
    solto(dim, "mg_portal", sub(to, mul(flat, 0.9)), undefined, flat);
    flash(dim, up(to, 1), 12, 3);
    sound(dim, "mob.endermen.portal", to, 0.6, 1.3);
    afterSpell(p);
    return true;
  },
});

def({
  id: "meteoro",
  name: "Meteoro",
  desc: "Chama um meteoro que você guia enquanto cai: ele segue o seu olhar, ou o alvo travado. Quem ele pega em cheio leva o triplo. Ao bater, explode em 4 blocos, incendeia e deixa o chão em brasa. Causa 30 de dano, menos nas bordas. Melhora com o cajado.",
  mp: 60,
  cd: 600,
  cast: (p) => {
    anim(p, "cast_raise");
    const dim = p.dimension;
    const c = targetPoint(p, 30);
    const { mult } = overchargeMult(p);
    const dmg = SKILLS.meteoro.base * P() * mult;
    const raio = larga(p, "meteoro", 4.5);
    solto(dim, "fenda_terra", c, 2);
    meteoroGuiado(p, c, () => targetPoint(p, 30), (c) => {
      // em cheio: só o inimigo mais perto do ponto onde ela bateu
      const cheio = enemiesNear(dim, c, EL.meteoro.cheio, p)
        .filter((e) => living(e))
        .sort((a, b) => dist(a.location, c) - dist(b.location, c))[0];
      if (cheio) solto(dim, "el_cheio", up(cheio.location, 1), 1.6);
      solto(dim, "mg_erupcao", c, 2);
      solto(dim, "explosao", up(c, 1), 3.2);
      for (const [dx, dz] of [[0, 0], [1.8, 1], [-1.6, 1.4], [0.4, -2]]) {
        const brasa = solto(dim, "mg_brasa", add(c, { x: dx, y: 0, z: dz }), 1.4);
        system.runTimeout(() => tira(brasa), 60);
      }
      for (let k = 1; k <= 3; k++)
        system.runTimeout(() => {
          if (p.isValid) for (const e of enemiesNear(dim, c, 3, p)) if (dealDamage(e, dmg * 0.07, p, "magic", "fogo")) semEmpurrao(e);
        }, k * 15);
      fx(dim, "fendas:embers", up(c, 0.5), { count: 20, radius: 2 });
      for (let k = 0; k < 4; k++) system.runTimeout(() => flash(dim, up(c, 1.5), k % 2 ? 8 : 15, 3), k * 3);
      for (const e of enemiesNear(dim, c, raio, p)) {
        const f = e.id === cheio?.id ? EL.meteoro.mult : 1 - Math.min(0.6, Math.hypot(e.location.x - c.x, e.location.z - c.z) / 8);
        toca(p, e, { dominio: "fogo", dano: dmg * f });
        try {
          e.setOnFire(4, true);
          const dd = norm(sub(e.location, c));
          e.applyKnockback({ x: dd.x * 1.4, z: dd.z * 1.4 }, 0.6);
        } catch {}
      }
      sound(dim, "random.explode", c, 1.2, 0.7);
      sound(dim, "mob.blaze.shoot", c, 1, 0.5);
    });
    sound(dim, "mob.ghast.fireball", p.location, 0.8, 0.6);
    afterSpell(p);
    return true;
  },
});

// ---------------- MILAGRES (selo · FÉ) ----------------
def({
  id: "julgamento",
  name: "Julgamento",
  desc: "Uma coluna de luz desce sobre o alvo após 0,6 s. Dano 11, maior quanto mais potência você tiver (+50% contra mortos-vivos).",
  mp: 30,
  cd: 160,
  cast: (p) => {
    anim(p, "cast_raise");
    const dim = p.dimension;
    const t = eyeRay(p, 22);
    const c = t ? { ...t.location } : targetPoint(p, 22);
    const dmg = SKILLS.julgamento.base * P();
    const raio = larga(p, "julgamento", 2);
    solto(dim, "mg_julgamento", c);
    system.runTimeout(() => {
      solto(dim, "pilar_ouro", c);
      soltaSinal(dim, up(c, 1), { x: 0, y: 0, z: 1 }, "luz", 3);
      fx(dim, "fendas:twinkle", up(c, 1), { color: [1, 0.95, 0.7, 1], size: 0.3, life: 0.6, radius: 1.2 });
      flash(dim, up(c, 1), 15, 6);
      for (const e of enemiesNear(dim, c, raio, p)) {
        let dm = dmg;
        try {
          if (e.matches({ families: ["undead"] })) dm *= 1.5;
        } catch {}
        dealDamage(e, dm, p, "magic", "sagrado");
      }
      sound(dim, "ambient.weather.thunder", c, 0.4, 1.8);
      sound(dim, "random.orb", c, 1, 0.6);
    }, 12);
    return true;
  },
});

def({
  id: "escudo_fe",
  name: "Escudo de Fé",
  desc: "Você e aliados a 8 blocos ganham Absorção II (15 s) e Resistência I (6 s).",
  mp: 35,
  cd: 500,
  cast: (p) => {
    anim(p, "cast_raise");
    const dim = p.dimension;
    for (const a of playersNear(dim, p.location, 8)) {
      a.addEffect("absorption", dura(p, "escudo_fe", 300), { amplifier: 1, showParticles: false });
      a.addEffect("resistance", dura(p, "escudo_fe", 120), { amplifier: 0, showParticles: false });
      acende(a, "egide", VFX_DURA.mg_egide);
    }
    flash(dim, up(p.location, 1.5), 13, 5);
    sound(dim, "beacon.power", p.location, 1, 1.4);
    return true;
  },
});

// ---------------- ENCANTAMENTOS (cajado ou selo · INT + FÉ) ----------------
def({
  id: "dreno",
  name: "Dreno de Alma",
  desc: "Feixe por 1 s que tira vida do alvo (até 12 blocos) e devolve metade para você. Cinco puxadas de 2 de dano, mais fortes quanto mais potência você tiver.",
  mp: 20,
  cd: 100,
  cast: (p) => {
    const t = eyeRay(p, larga(p, "dreno", 12));
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    anim(p, "cast_forward");
    const dim = p.dimension;
    const dmg = SKILLS.dreno.base * P();
    for (let k = 0; k < 5; k++)
      system.runTimeout(() => {
        if (!p.isValid || !alive(t)) return;
        const from = up(t.location, 1);
        const to = add(p.getHeadLocation(), { x: 0, y: -0.4, z: 0 });
        const seg = sub(to, from);
        const L = Math.hypot(seg.x, seg.y, seg.z) || 1;
        const dv = mul(seg, 1 / L);
        liga(dim, "mg_dreno", from, add(from, mul(dv, L)));
        if (k === 0) soltaSinal(dim, from, dv, "necromancia", 2.4);
        if (dealDamage(t, dmg, p, "magic", "trevas")) heal(p, dmg * 0.5);
        sound(dim, "mob.vex.hurt", t.location, 0.3, 0.6);
      }, k * 4);
    afterSpell(p);
    return true;
  },
});

def({
  id: "tempestade",
  name: "Tempestade",
  desc: "Por 4 segundos, 8 raios grandes caem em volta do alvo. Eles procuram primeiro os molhados e os de metal, e o último, enorme, cai em quem mais apanhou. Cada um causa 9 de dano, mais com um cajado melhor.",
  mp: 55,
  cd: 500,
  cast: (p) => {
    anim(p, "cast_raise");
    const dim = p.dimension;
    const c = targetPoint(p, 26);
    const { mult } = overchargeMult(p);
    const dmg = SKILLS.tempestade.base * P() * mult;
    aponta(dim, "mg_nuvem_raio", { ...c, y: c.y + 12.6 }, { x: 0, y: 0, z: 1 });
    const levou = new Map<string, { e: Entity; n: number }>();
    for (let k = 0; k < 8; k++)
      system.runTimeout(() => {
        if (!p.isValid) return;
        if (k === 7) {
          const pior = [...levou.values()].filter((x) => alive(x.e) && living(x.e)).sort((a, b) => b.n - a.n)[0]?.e ?? enemiesNear(dim, c, 6, p).find((e) => living(e));
          if (pior) {
            const at = { ...pior.location };
            solto(dim, "el_trovao", at, 2);
            solto(dim, "mg_choque", at, 2.4);
            flash(dim, up(at, 1), 15, 6);
            sound(dim, "ambient.weather.thunder", at, 0.8, 1.3);
            toca(p, pior, { dominio: "raio", dano: dmg * EL.tempestade.grande });
            return;
          }
        }
        const a = Math.random() * Math.PI * 2;
        const r = Math.sqrt(Math.random()) * 4;
        // um sim, um não, num inimigo: a suprema não pode errar todos num alvo sozinho
        // cada raio empurra: procura mais longe que a área, para não perder quem já estava apanhando
        const perto = k % 2 ? [] : enemiesNear(dim, c, 7.5, p).sort((a, b) => Number(condutor(b)) - Number(condutor(a)));
        const at = perto.length ? { ...perto[(k / 2) % perto.length].location } : { x: c.x + Math.cos(a) * r, y: c.y, z: c.z + Math.sin(a) * r };
        solto(dim, "relampago", at, 1.8);
        solto(dim, "mg_choque", at, 1.4);
        fx(dim, "fendas:burst", up(at, 0.3), { color: COL.raio, count: 16, speed: 5, size: 0.08 });
        flash(dim, up(at, 1), 15, 3);
        for (const e of enemiesNear(dim, at, larga(p, "tempestade", 1.6), p)) {
          const x = levou.get(e.id) ?? { e, n: 0 };
          x.n++;
          levou.set(e.id, x);
          toca(p, e, { dominio: "raio", dano: dmg });
        }
        sound(dim, "ambient.weather.lightning.impact", at, 0.5, 1.2);
      }, 6 + k * 10);
    afterSpell(p);
    return true;
  },
});

def({
  id: "explosao_arcana",
  name: "Explosão Arcana",
  desc: "Concentra energia por 0,4 s e explode em volta de você (5 blocos), empurrando. Dano 10, maior quanto mais potência você tiver.",
  mp: 40,
  cd: 240,
  cast: (p) => {
    const dim = p.dimension;
    const { mult } = overchargeMult(p);
    const dmg = SKILLS.explosao_arcana.base * P() * mult;
    fx(dim, "fendas:converge", up(p.location, 1), { color: COL.arcano, radius: 4, life: 0.4, count: 30, size: 0.09 });
    system.runTimeout(() => {
      if (!p.isValid) return;
      const c = p.location;
      anim(p, "roar");
      solto(dim, "mg_nova", c);
      fx(dim, "fendas:burst", up(c, 1), { color: COL.arcano, count: 16, speed: 8, size: 0.12 });
      flash(dim, up(c, 1), 15, 5);
      const pegos = enemiesNear(dim, c, 5, p);
      ecoArcano(p, dim, { ...c }, 5, dmg, pegos, custoMana(p, A.get("explosao_arcana")!));
      for (const e of pegos) {
        dealDamage(e, dmg, p, "magic", "arcano");
        const dd = norm(sub(e.location, c));
        try {
          e.applyKnockback({ x: dd.x * 2, z: dd.z * 2 }, 0.55);
        } catch {}
      }
      sound(dim, "random.explode", c, 0.7, 1.5);
      sound(dim, "mob.evocation_illager.cast_spell", c, 1, 0.8);
    }, 8);
    afterSpell(p);
    return true;
  },
});

// ---------------- v0.11 — TOP-12 primeira leva (docs/concept/skills_v2.md §7) ----------------

def({
  id: "flecha_perfurante",
  name: "Flecha Perfurante",
  desc: "Flecha que atravessa todos os inimigos em linha; cada alvo além do 1º recebe +20% de dano.",
  st: 24,
  cd: 200,
  cast: (p) => {
    anim(p, "volley");
    const dim = p.dimension;
    const head = p.getHeadLocation();
    const dir = aimDir(p);
    const dmg = SKILLS.flecha_perfurante.base * P();
    let n = 0;
    launch({
      dim,
      pos: add(head, mul(dir, 0.8)),
      vel: mul(dir, 2.6),
      owner: p,
      ttl: 30,
      radius: 0.4,
      particle: "",
      pierce: true,
      trail: (pos) => {
        fx(dim, "fendas:streak", pos, { color: COL.sagrado, dir, radius: 1.6, size: 0.1, life: 0.16 });
        fx(dim, "fendas:streak", pos, { color: COL.branco, dir, radius: 1.2, size: 0.05, life: 0.14 });
      },
      hits: "inimigos",
      onHit: (pos, t) => {
        fx(dim, "fendas:burst", pos, { color: COL.sagrado, count: 10, speed: 3, size: 0.07 });
        if (t) {
          dealDamage(t, dmg * (1 + 0.2 * n), p, "magic", "distancia");
          fx(dim, "fendas:twinkle", up(t.location, 1.2), { color: COL.sagrado, size: 0.25, life: 0.5 });
          n++;
        }
      },
    });
    sound(dim, "random.bow", p.location, 1, 1.6);
    return true;
  },
});

def({
  id: "prisao_gelo",
  name: "Prisão de Gelo",
  desc: "Prende um alvo no gelo por 4 segundos, e ele recebe mais dano. Cada golpe racha o gelo e aumenta o estouro do fim; um golpe forte o quebra na hora, com muito mais dano. Causa 14 de dano. Elites e chefes não ficam parados, mas o gelo racha do mesmo jeito.",
  mp: 30,
  cd: 320,
  cast: (p) => {
    const t = eyeRay(p, 16);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    anim(p, "cast_forward");
    const dim = p.dimension;
    const m = getMarks(t);
    const preso = dura(p, "prisao_gelo", EL.prisao.dura);
    m.markedUntil = now() + preso;
    congela(t, p, preso);
    const { mult } = overchargeMult(p);
    racha(p, t, SKILLS.prisao_gelo.base * P() * mult, preso);
    fx(dim, "fendas:mist", up(t.location, 1), { color: COL.gelo, size: 1.1, speed: 0.1, life: 1.2 });
    for (let k = 0; k < 10; k++) fx(dim, "fendas:shards", up(t.location, 0.4 + (k % 4) * 0.5), { color: COL.gelo, count: 2, speed: 0.05, radius: 0.5 });
    fx(dim, "fendas:glow", up(t.location, 1), { color: [0.7, 0.95, 1, 0.6], size: 1.8, life: 0.4 });
    sound(dim, "random.glass", t.location, 0.7, 0.6);
    afterSpell(p);
    return true;
  },
});

def({
  id: "fogo_juizo",
  name: "Fogo do Juízo",
  desc: "Feixe sustentado por 1,5 s na direção do alvo (cancela se você se mover). Fere sem parar enquanto dura.",
  mp: 40,
  cd: 320,
  cast: (p) => {
    anim(p, "channel");
    brilha(p, 30); // o feixe dura isto
    const dim = p.dimension;
    const dmg = SKILLS.fogo_juizo.base * P();
    const startLoc = { ...p.location };
    sound(dim, "beacon.activate", p.location, 0.6, 1.2);
    let k = 0;
    let raio: Entity | undefined;
    const iv = system.runInterval(() => {
      k += 2;
      if (k > 30 || !p.isValid || distXZ(p.location, startLoc) > 0.7 || Math.abs(p.location.y - startLoc.y) > 0.7) {
        tira(raio);
        system.clearRun(iv);
        return;
      }
      const head = p.getHeadLocation();
      const dir = aimDir(p);
      const reach = rayReach(p, head, dir, larga(p, "fogo_juizo", 10));
      const end = add(head, mul(dir, reach));
      const boca = add(head, add(mul(dir, 0.6), { x: 0, y: -0.45, z: 0 }));
      const vai = sub(end, boca);
      const longe = Math.hypot(vai.x, vai.y, vai.z);
      if (!raio) raio = aponta(dim, "mg_juizo", boca, vai, longe);
      else move(raio, boca, vai, longe);
      if (k % 4 === 0) fx(dim, "fendas:embers", add(head, mul(dir, reach * Math.random())), { count: 2, radius: 0.3 });
      lightAt(dim, end, 12, 2);
      if (k % 10 === 0)
        for (const e of enemiesAlong(dim, head, dir, reach, 0.9, p)) {
          dealDamage(e, dmg, p, "magic", "fogo");
          soltaSinal(dim, up(e.location, 1), dir, "luz", 1.5);
        }
      sound(dim, "ambient.weather.thunder", p.location, 0.15, 1.9);
    }, 2);
    return true;
  },
});

def({
  id: "marca_destino",
  name: "Marca do Destino",
  desc: "Marca um alvo por 10 s: a próxima habilidade que acertá-lo causa +25% de dano e consome a marca.",
  mp: 22,
  cd: 200,
  cast: (p) => {
    const t = eyeRay(p, 16);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    anim(p, "cast_forward");
    const dim = p.dimension;
    fateMarks.set(t.id, now() + 200);
    agulhas.get(t.id)?.();
    const em = () => up(t.getHeadLocation(), 0.35);
    agulhas.set(t.id, segue(solto(dim, "mg_marca", em()), () => (alive(t) && isFated(t) ? em() : undefined), 200));
    sound(dim, "random.orb", t.location, 0.6, 1.6);
    afterSpell(p);
    return true;
  },
});

def({
  id: "punho_fe",
  name: "Punho da Fé",
  desc: "Soco sagrado corpo a corpo que cura você em 30% do dano causado.",
  mp: 24,
  cd: 240,
  cast: (p) => {
    const t = eyeRay(p, 4.5);
    if (!t) {
      msg(p, "§7Chegue mais perto do alvo.");
      return false;
    }
    anim(p, "palm");
    const dim = p.dimension;
    const dmg = SKILLS.punho_fe.base * P();
    naVez(t, p, ESPERA, () => dealDamage(t, dmg, p, "magic", "sagrado"));
    heal(p, dmg * 0.3);
    const hit = up(t.location, 1);
    solto(dim, "mg_punho", hit, 1.2, norm(sub(t.location, p.location)));
    line(dim, "fendas:twinkle", hit, up(p.location, 1), 0.5, { color: COL.sagrado, size: 0.18, life: 0.4 });
    sound(dim, "random.orb", hit, 1, 1.1);
    sound(dim, "mob.irongolem.hit", hit, 1, 0.9);
    afterSpell(p);
    return true;
  },
});

def({
  id: "combo_cem_maos",
  name: "Combo das Cem Mãos",
  desc: "De mãos vazias (Emblema) ou, se for Monge, com luvas: seis socos rápidos; o último abala a postura.",
  st: 60,
  cd: 200,
  cast: (p) => {
    const t = eyeRay(p, 3.5);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    const dim = p.dimension;
    const dmg = SKILLS.combo_cem_maos.base * P();
    for (let i = 0; i < 6; i++)
      system.runTimeout(() => {
        if (!p.isValid) return;
        anim(p, i % 2 === 0 ? "f_c1" : "f_c2");
        if (alive(t) && distXZ(p.location, t.location) < 4) {
          dealDamage(t, dmg, p);
          if (i === 5) addPostureExt(t, 16);
          fx(dim, "fendas:streak", up(t.location, 1), { color: COL.branco, dir: norm(sub(t.location, p.location)), radius: 0.8, size: 0.12, life: 0.14 });
          sound(dim, "mob.irongolem.hit", t.location, 0.8, i % 2 === 0 ? 1 : 1.3);
        }
        if (i === 5) fx(dim, "fendas:burst", up(p.location, 1.1), { color: COL.branco, count: 26, speed: 5 });
      }, i * 3);
    return true;
  },
});

// ---------------- v0.11 — racial extra do Feérico (skills_v2.md §5) ----------------
def({
  id: "laco_espinhos",
  name: "Laço de Espinhos",
  desc: "Prende um inimigo com espinhos vivos por 3 s e causa 2 de dano por segundo.",
  mp: 20,
  cd: 400,
  racial: true,
  cast: (p) => {
    const t = eyeRay(p, 10);
    if (!t) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    anim(p, "cast_forward");
    const dim = p.dimension;
    // [v0.11] usa fendas:shards (provisório) no lugar da fendas:thorn do doc — a 2ª leva
    // de partículas (thorn/web) fica pra depois, igual o próprio doc sugere cortar escopo.
    for (let k = 0; k < 8; k++) {
      const a = (k / 8) * Math.PI * 2;
      fx(dim, "fendas:shards", { x: t.location.x + Math.cos(a) * 0.6, y: t.location.y + 0.1, z: t.location.z + Math.sin(a) * 0.6 }, { color: [0.55, 0.85, 0.35, 1], count: 2, speed: 1.2, radius: 0.2 });
    }
    fx(dim, "fendas:petals", up(t.location, 1), { color: COL.feerico, count: 10, speed: 1, radius: 0.5 });
    sound(dim, "block.azalea_leaves.place", t.location, 1, 1.3);
    let k = 0;
    const iv = system.runInterval(() => {
      k += 20;
      if (k > 60 || !alive(t)) {
        system.clearRun(iv);
        return;
      }
      efeitoHostil(t, "slowness", 25, { amplifier: 250, showParticles: false });
      dealDamage(t, 2, p);
      fx(dim, "fendas:shards", up(t.location, 0.3), { color: [0.55, 0.85, 0.35, 1], count: 2, speed: 0.6, radius: 0.3 });
    }, 20);
    return true;
  },
});

// placeholders das habilidades de nível 5/10/15 (aparecem no Diário)
const FUTURE: [string, string][] = [
  ["investida", "Investida"],
  ["pisotao", "Pisotão"],
  ["trincheira", "Última Trincheira"],
  ["lanca_gelo", "Lança de Gelo"],
  ["teleporte", "Teleporte Curto"],
  ["meteoro", "Meteoro"],
  ["julgamento", "Julgamento"],
  ["escudo_fe", "Escudo de Fé"],
  ["ressurreicao", "Ressurreição"],
  ["flecha_marcadora", "Flecha Marcadora"],
  ["salto_tras", "Salto para Trás"],
  ["chuva_flechas", "Chuva de Flechas"],
  ["veneno", "Veneno na Lâmina"],
  ["fumaca", "Bomba de Fumaça"],
  ["execucao", "Execução"],
  ["matilha", "Chamado da Matilha"],
  ["espinhos", "Espinhos"],
  ["urso", "Forma de Urso"],
  ["rajada_golpes", "Rajada de Golpes"],
  ["passo_vento", "Passo do Vento"],
  ["iluminacao", "Iluminação"],
  ["dreno", "Dreno de Alma"],
  ["servo", "Servo Sombrio"],
  ["pacto_final", "Pacto Final"],
  ["explosao_arcana", "Explosão Arcana"],
  ["pele_mana", "Pele de Mana"],
  ["tempestade", "Tempestade"],
];
export const FUTURE_NAMES = new Map(FUTURE);

// ======================= uso =======================
// v0.10.1: cada coisa na mão tem o seu conjunto — cajado: feitiços (+encantamentos), selo: milagres (+encantamentos),
// arma: técnicas daquela arma (Cinza de Guerra primeiro), Emblema: só a habilidade da raça (+ técnicas de punho).
export type HandSet = "emblema" | "cajado" | "selo" | "instrumento" | "arma";
const NATIVE_USE = new Set(["bow", "gun", "spear", "trident"]);
/** a varinha usa o mesmo conjunto de habilidades (e a mesma escolha) do cajado */
const conjuntoDoFoco = (k: "cajado" | "selo" | "varinha" | "instrumento"): HandSet => (k === "varinha" ? "cajado" : k);
export function handSet(p: Player): { set: HandSet; kind: string } | undefined {
  const it = mainhand(p);
  const id = it?.typeId ?? "";
  if (id === "fendas:emblema") return { set: "emblema", kind: "fists" };
  const c = CATALYSTS[id];
  if (c) return { set: conjuntoDoFoco(c.kind), kind: c.kind };
  const k = weaponKind(it);
  if (k && k !== "fists") return { set: "arma", kind: k };
  // mão principal vazia + catalisador na secundária: vale o catalisador (o clique usa a mão secundária)
  if (!it) {
    try {
      const off = CATALYSTS[maoEsquerda(p)?.typeId ?? ""];
      if (off) return { set: conjuntoDoFoco(off.kind), kind: off.kind };
    } catch {}
  }
  return undefined;
}
/** armas cujo clique direito já faz algo (arco, lança, tridente): a técnica sai com agachar + usar */
export const nativeUse = (p: Player, kind: string) => NATIVE_USE.has(kind) && (!!TIROS[mainhand(p)?.typeId ?? ""] || !mainhand(p)?.typeId.startsWith("fendas:"));
/** magias que vêm de um conjunto de armadura: entram na lista de quem tem catalisador, sem ocupar memória (magia/lua_viuva.ts) */
export const magiasDeConjunto: ((p: Player) => string | undefined)[] = [];
/** habilidades de conjunto que também saem só com a arma na mão (magia/rainha_lua.ts) */
export const magiasDeArma: ((p: Player) => string | undefined)[] = [];
export function abilitiesFor(p: Player, hs = handSet(p)): Ability[] {
  if (!hs) return [];
  const d = getData(p);
  migrate(p);
  const out: Ability[] = [];
  const push = (id: string) => {
    const ab = A.get(id);
    if (ab && !out.includes(ab)) out.push(ab);
  };
  if (hs.set === "arma") {
    try {
      const propria = propriaDe(mainhand(p)?.typeId);
      if (propria) push(propria);
      const tec = tecnicaDaArma(mainhand(p)?.typeId);
      if (tec && sabeTecnica(p, tec.id)) push(tec.id);
      const art = weaponArt(mainhand(p));
      if (art) push(art);
    } catch {}
  }
  // [v0.11] Emblema lista a(s) racial(is) primeiro, técnicas de punho depois (doc: "a
  // habilidade da raça (+ técnicas de punho)" — a raça é a identidade principal do set).
  if (hs.set === "emblema") {
    for (const q of poderesDe(d.race)) if (liberado(p, q.id)) push(q.id);
  }
  // magia emprestada pela aula da Academia: entra na frente da memória, sem ser aprendida
  const emprestada = emAula.get(p.id);
  const equip = emprestada ? [emprestada, ...(d.equip ?? [])] : (d.equip ?? []);
  for (const id of equip) {
    const m = SKILLS[id];
    if (!m) continue;
    if (hs.set === "cajado" && (m.school === "feitico" || m.school === "encantamento" || m.school === "aprendiz")) push(id);
    else if (hs.set === "selo" && (m.school === "milagre" || m.school === "encantamento" || m.school === "aprendiz")) push(id);
    else if (hs.set === "instrumento" && (m.school === "cancao" || m.school === "aprendiz")) push(id);
    else if (hs.set === "arma" && m.school === "tecnica" && (m.weapon === "fists" ? punhosValem(d.cls, hs.kind) : weaponOk(m.weapon, hs.kind))) push(id);
    else if (hs.set === "emblema" && m.school === "tecnica" && m.weapon === "fists") push(id);
  }
  const doConjunto = () => {
    for (const f of magiasDeConjunto) {
      const id = f(p);
      if (id) push(id);
    }
  };
  if (hs.set === "cajado" || hs.set === "selo") doConjunto();
  // v0.10.3: arma na principal + catalisador na secundária (estilo Elden Ring): as magias dele entram na lista da arma
  if (hs.set === "arma") {
    try {
      const off = CATALYSTS[maoEsquerda(p)?.typeId ?? ""];
      if (off) {
        for (const id of equip) {
          const m = SKILLS[id];
          if (m && m.school !== "tecnica" && m.school !== "racial" && fits(off, m.school)) push(id);
        }
        doConjunto();
      }
    } catch {}
    for (const f of magiasDeArma) {
      const id = f(p);
      if (id) push(id);
    }
  }
  return out;
}
/** habilidade selecionada no conjunto da mão atual */
export function selectedFor(p: Player, hs = handSet(p)): Ability | undefined {
  const list = abilitiesFor(p, hs);
  if (!list.length || !hs) return undefined;
  const d = getData(p);
  const want = d.abilSel?.[hs.set];
  return list.find((a) => a.id === want) ?? list[0];
}
const SET_EMPTY: Record<HandSet, string> = {
  cajado: "§7Nenhum §9feitiço§7 ativo. Equipe no §fDiário → Habilidades e Memória§7.",
  selo: "§7Nenhum §6milagre§7 ativo. Equipe no §fDiário → Habilidades e Memória§7.",
  arma: "§7Nenhuma §ftécnica§7 ativa para esta arma.",
  instrumento: "§7Nenhuma §bcanção§7 ativa. Equipe no §fDiário → Habilidades e Memória§7.",
  emblema: "§7Escolha seu povo primeiro.",
};
export function cycleAbility(p: Player) {
  const hs = handSet(p);
  if (!hs) return;
  const list = abilitiesFor(p, hs);
  if (!list.length) {
    p.onScreenDisplay.setActionBar(SET_EMPTY[hs.set]);
    return;
  }
  const d = getData(p);
  const cur = selectedFor(p, hs)!;
  const a = list[(list.indexOf(cur) + 1) % list.length];
  d.abilSel = { ...(d.abilSel ?? {}), [hs.set]: a.id };
  markDirty(p);
  try {
    p.onScreenDisplay.setActionBar(list.length > 1 ? `§eHabilidade: §f${a.name} §8(${list.indexOf(a) + 1}/${list.length})` : `§eHabilidade: §f${a.name} §7(só uma neste item)`);
  } catch {}
  fx(p.dimension, "fendas:mote", up(p.location, 1.2), { color: a.racial ? COL.sagrado : COL.arcanoClaro, count: 6, speed: 0.6 });
}
/** compat: lista de tudo (menus antigos) */
export function unlockedAbilities(p: Player): Ability[] {
  const hs = handSet(p);
  return hs ? abilitiesFor(p, hs) : [];
}

let curPower = 1;
/** potência da habilidade em curso (escalonamento) */
const P = () => curPower;
export const potencia = P;
/** este dano é magia ou técnica de um jogador? (os golpes da própria arma também passam por dealDamage) */
function deHabilidade(quem: Entity | undefined): boolean {
  if (!danoDoMod.agora || danoDoMod.comum || quem?.typeId !== "minecraft:player") return false;
  const r = getRT(quem as Player);
  return !r.doMod && r.varredura === undefined;
}

export function castSelected(p: Player) {
  const hs = handSet(p);
  if (!hs || naVassoura(p)) return;
  if (semFoice(p)) return void p.onScreenDisplay.setActionBar("§7A foice ainda não voltou.");
  // transformado, o Emblema volta à forma de gente (o intervalo evita que o mesmo clique entre e saia)
  const forma = formaDe(p);
  if (forma) {
    if (hs.set === "emblema") {
      if (now() - forma.t0 >= 10) encerraForma(p, "vontade");
      return;
    }
    if (forma.def.semTecnicas) {
      p.onScreenDisplay.setActionBar(`§2Na forma ${forma.def.nome}: sem técnicas nem magias.`);
      return;
    }
  }
  const a = selectedFor(p, hs);
  if (!a) {
    p.onScreenDisplay.setActionBar(SET_EMPTY[hs.set]);
    return;
  }
  // técnica da arma não sai de arma especial gasta
  if ((PROPRIAS[a.id] || TECNICAS_TIRO[a.id] || SKILLS[a.id]?.art || SKILLS[a.id]?.school === "tecnica") && armaGasta(p)) return void avisaGasta(p);
  const d = getData(p);
  const r = getRT(p);
  const t = now();
  // usar de novo a magia sustentada encerra, antes de recarga e mana
  if (sustentando(p) === a.id) {
    encerraSustentada(p, "vontade");
    return;
  }
  // o indicador de conjuração não é coberto por cliques repetidos
  if (estaConjurando(p)) return;
  const ready = r.cd.get(a.id) ?? 0;
  if (t < ready) {
    p.onScreenDisplay.setActionBar(`§7${a.name}: §c${((ready - t) / 20).toFixed(1)} s`);
    return;
  }
  // v0.8: requisitos de atributo + catalisador; potência = escalonamento do catalisador (magias) ou da arma (técnicas)
  let power = 1;
  if (!a.racial) {
    const u = canUse(p, a.id);
    if (u.why) {
      p.onScreenDisplay.setActionBar(u.why);
      return;
    }
    const meta = SKILLS[a.id];
    if (PROPRIAS[a.id] || TECNICAS_TIRO[a.id] || meta?.school === "tecnica") power = weaponMult(p);
    else if (meta) {
      power = u.power;
    }
  }
  // maestria e armadura de mago mexem só em magia
  const aj = (a.mp ?? 0) > 0 && !a.racial ? ajusteDe(p, a.id) : undefined;
  power *= aj?.poder ?? 1;
  const recarga = Math.round(a.cd * (aj?.recarga ?? 1));
  curPower = power;
  let mpCost = custoMana(p, a);
  if (mpCost && !podePagarMp(p, mpCost)) {
    p.onScreenDisplay.setActionBar(d.cls === "bruxo" ? "§bSem mana, e sem vida para pagar por ela" : "§bMana insuficiente");
    return;
  }
  if (a.st && r.st < a.st) {
    p.onScreenDisplay.setActionBar("§eStamina insuficiente");
    return;
  }
  // magias (custam mana) passam pela conjuração antes de sair (magia/conjuracao.ts)
  if ((a.mp ?? 0) > 0) {
    conjura(
      p,
      a.id,
      () => {
        r.cd.delete(a.id);
        if (formaDe(p)?.def.semTecnicas) return false; // mudou de pele durante o ritual
        // a noite pode ter caído, ou quem conjura ter entrado num lugar de poder, durante o ritual
        mpCost = custoMana(p, a);
        if (mpCost && !podePagarMp(p, mpCost)) {
          p.onScreenDisplay.setActionBar(d.cls === "bruxo" ? "§bSem mana, e sem vida para pagar por ela" : "§bMana insuficiente");
          return false;
        }
        curPower = power;
        let ok2 = false;
        const desfazCarga = antesDaMagia(p, a.id);
        try {
          ok2 = a.cast(p);
        } catch (e) {
          console.warn("[Fendas] erro na habilidade", a.id, String(e));
        }
        if (!ok2) {
          desfazCarga();
          return false;
        }
        if (mpCost) spendMp(p, mpCost);
        if (a.st) spendSt(p, a.st);
        r.cd.set(a.id, now() + recarga);
        r.lastCombat = now();
        if (aj) soltou(p, a.id);
        return true;
      },
      // interrompida: não cobra mana, só um instante antes de tentar de novo
      () => void r.cd.set(a.id, now() + 20),
      { nome: a.name, raca: a.racial, ritmo: aj?.tempo }
    );
    r.cd.set(a.id, t + noRitmo(conjuracaoDe(a.id, a.racial ? "raca" : undefined).tempo, aj?.tempo) + 2);
    return;
  }
  let ok = false;
  try {
    ok = a.cast(p);
  } catch (e) {
    console.warn("[Fendas] erro na habilidade", a.id, String(e));
  }
  if (!ok) return;
  if (mpCost) spendMp(p, mpCost);
  if (a.st) spendSt(p, a.st);
  r.cd.set(a.id, t + a.cd);
  r.lastCombat = t;
  saiuSemConjurar.f?.(p, a.id);
}

nomeDaMagia.f = (id) => A.get(id)?.name;
cdDe.f = (id) => A.get(id)?.cd;
/** o que a magia custa de verdade nas mãos de `p`: catalisador, maestria, armadura, lua e lugar de poder */
export function custoMana(p: Player, a: Ability): number {
  if (!a.mp) return 0;
  if (a.racial) return custoPossivel(getData(p), a.mp);
  const m = PROPRIAS[a.id] || TECNICAS_TIRO[a.id] ? undefined : SKILLS[a.id];
  const doFoco = m && m.school !== "tecnica" ? (catalystFor(p, m.school)?.cat.costMult ?? 1) : 1;
  const custo = a.mp * doFoco * ajusteDe(p, a.id).mana;
  return !m || emAula.get(p.id) === a.id ? custoPossivel(getData(p), custo) : custo;
}

export function startAbilities() {
  startEstados();
  startConjuracao();
  impede.f = (p) => !!formaDe(p)?.def.semTecnicas;
  // esquivar é desistir da magia de propósito
  aoEsquivar.push((p) => {
    cancela(p, "esquiva");
    if (encerraNoGolpe(p)) encerraSustentada(p, "esquiva");
  });
  startTemporarios();
  // v0.11: Marca do Destino — a próxima habilidade que acertar o alvo marcado ganha +25% e consome a marca
  hurtHooks.push((ev) => {
    const id = ev.hurtEntity.id;
    const until = fateMarks.get(id);
    if (until === undefined) return;
    if (now() < until) {
      // só a magia ou a técnica de alguém gasta a marca: golpe comum, fogo e queda passam sem tocar nela
      if (!deHabilidade(ev.damageSource.damagingEntity)) return;
      ev.damage *= 1.25;
    }
    fateMarks.delete(id);
    const agulha = agulhas.get(id);
    agulhas.delete(id);
    if (agulha) system.run(agulha); // no beforeEvent não se mexe no mundo
  });

  // zonas do druida
  system.runInterval(() => {
    const t = now();
    for (let i = zones.length - 1; i >= 0; i--) {
      const z = zones[i];
      if (t >= z.until) {
        zones.splice(i, 1);
        continue;
      }
      try {
        fx(z.dim, "fendas:leaves", up(z.c, 2), { color: COL.natureza, count: 6, radius: z.r * 0.7, speed: 0.5 });
        fx(z.dim, "fendas:mote", up(z.c, 0.5), { color: COL.natureza, count: 10, speed: 1 });
        for (const a of playersNear(z.dim, z.c, z.r)) a.addEffect("regeneration", 40, { amplifier: 1, showParticles: false });
        for (const e of enemiesNear(z.dim, z.c, z.r)) e.addEffect("slowness", 40, { amplifier: 1 });
      } catch {}
    }
  }, 20);

  // amaldiçoados explodem ao morrer
  world.afterEvents.entityDie.subscribe((ev) => {
    const e = ev.deadEntity;
    let m;
    try {
      m = getMarks(e);
    } catch {
      return;
    }
    if (now() >= m.cursedUntil || !m.cursedBy) return;
    const owner = world.getAllPlayers().find((pl) => pl.id === m!.cursedBy);
    let loc: Vector3, dim: Dimension;
    try {
      loc = e.location;
      dim = e.dimension;
    } catch {
      return;
    }
    soltaSinal(dim, up(loc, 1), { x: 0, y: 0, z: 1 }, "maldicao", 4);
    const praga = pragas.get(e.id) ?? { pulos: 0, golpe: SKILLS.maldicao.base };
    pragas.delete(e.id);
    if (owner) {
      // o conjunto da Bruxa do Pântano recomeça a maldição; a passiva do Bruxo passa só o tempo que faltava
      const doConjunto = herdeiro.f?.(owner, e.id, loc);
      const sobra = m.cursedUntil - now();
      const o = doConjunto ?? (sobra > 20 ? herdaPraga(owner, e.id, loc, praga.pulos, (x) => getMarks(x).cursedUntil <= now()) : undefined);
      if (o) definha(owner, o, doConjunto ? 160 : sobra, praga.golpe, praga.pulos + 1);
    }
    fx(dim, "fendas:burst", up(loc, 1), { color: COL.sombra, count: 14, speed: 5 });
    for (const o of enemiesNear(dim, loc, 3, owner)) if (alive(o)) dealDamage(o, 4, owner);
    if (owner) morreuMaldito(owner);
  });
}
