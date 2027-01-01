/** Técnicas das cordas (0.16.13): arco curto, arco longo, arco de roldanas e besta. Efeitos: prefixo `tc_` (scripts/vfx_tiro_cordas.py). */
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { hurtHooks, getMarks } from "../combat/combat";
import { lockTarget } from "../combat/lockon";
import { altura } from "../core/altura";
import { flash } from "../core/light";
import { raioBloco } from "../core/raio";
import { add, dealDamage, living, log, mul, norm, now, semEmpurrao, sound, sub } from "../core/util";
import { Vfx, apaga, vfx } from "../core/vfx";
import { freios } from "../magia/freios";
import { couracaDe, faixaDe } from "../realm/faixas";
import { arrastavel, chao, chefe, comeca, empurra, enemiesAlong, ferir, forte, inimigos, mira, registra, semQueda } from "./tiro_util";

// ------------------------------------------------------------------ comum
const plano = (d: Vector3) => norm({ x: d.x, y: 0, z: d.z });
const direita = (d: Vector3): Vector3 => {
  const u = plano(d);
  return { x: -u.z, y: 0, z: u.x };
};
const dist = (a: Vector3, b: Vector3) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const meio = (e: Entity): Vector3 => {
  try {
    const l = e.location;
    return { x: l.x, y: (l.y + e.getHeadLocation().y) / 2 + 0.25, z: l.z };
  } catch {
    return add(e.location, { x: 0, y: 1, z: 0 });
  }
};
const gira = (d: Vector3, graus: number): Vector3 => {
  const a = (graus * Math.PI) / 180;
  return norm({ x: d.x * Math.cos(a) - d.z * Math.sin(a), y: d.y, z: d.x * Math.sin(a) + d.z * Math.cos(a) });
};
/** as luzes dos próprios efeitos não tapam a visada nem encurtam o tiro */
const LUZES = Array.from({ length: 16 }, (_, i) => `minecraft:light_block_${i}`);
const parede = (dim: Dimension, de: Vector3, dir: Vector3, max: number) => raioBloco(dim, de, dir, max, { includePassableBlocks: false, excludeTypes: LUZES });
/** sem parede entre os dois pontos */
function visivel(dim: Dimension, de: Vector3, ate: Vector3): boolean {
  const v = sub(ate, de);
  const l = Math.hypot(v.x, v.y, v.z);
  return l < 0.1 || !parede(dim, de, v, l);
}
/** até onde a flecha vai antes de bater em parede */
function rayReach(p: Player, de: Vector3, dir: Vector3, max: number): number {
  return parede(p.dimension, de, dir, max)?.dist ?? max;
}
const guinada = (d: Vector3) => (Math.atan2(-d.x, d.z) * 180) / Math.PI;
const inclina = (d: Vector3) => (-Math.atan2(d.y, Math.hypot(d.x, d.z)) * 180) / Math.PI;
/** ponta do arco como se vê: à direita e um pouco abaixo da mira, nas duas câmeras */
export function pontaArco(p: Player, dir: Vector3 = mira(p, 24).dir): Vector3 {
  const d = direita(dir);
  return add(p.getHeadLocation(), add(mul(dir, 1), { x: d.x * 0.3, y: -0.22, z: d.z * 0.3 }));
}
const fx = (dim: Dimension, qual: string, onde: Vector3, dir: Vector3, tam = 1) => vfx(dim, qual as Vfx, onde, dir, { tam });
/** desenho que voa ou se estica de `de` até `ate`; `porTick` em blocos. Devolve a entidade e em quantos ticks chega */
function voo(dim: Dimension, qual: string, de: Vector3, ate: Vector3, porTick: number): [Entity | undefined, number] {
  const d = sub(ate, de);
  const l = Math.hypot(d.x, d.y, d.z);
  const e = fx(dim, qual, de, d);
  try {
    e?.setProperty("fendas:inclina", inclina(d));
    e?.setProperty("fendas:longe", Math.min(64, l));
  } catch {}
  return [e, Math.max(1, Math.round(l / porTick))];
}
/** o que fica no ar no caminho da flecha (penas, linha de força, fio): cresce junto dela e some sozinho */
const rastro = (dim: Dimension, qual: string, de: Vector3, ate: Vector3) => void voo(dim, qual, de, ate, 99);
/** cravo de luz na face do bloco acertado em `ate`; devolve false se a flecha não parou em bloco */
function racha(dim: Dimension, ate: Vector3, dir: Vector3): boolean {
  const h = parede(dim, add(ate, mul(dir, -0.4)), dir, 0.9);
  if (!h) return false;
  const face = String(h.face);
  const n = { x: face === "East" ? 1 : face === "West" ? -1 : 0, y: face === "Up" ? 1 : face === "Down" ? -1 : 0, z: face === "South" ? 1 : face === "North" ? -1 : 0 };
  const e = fx(dim, "tc_racha", add(ate, mul(n, 0.07)), n.y ? plano(dir) : mul(n, -1));
  try {
    e?.setProperty("fendas:inclina", n.y * 90);
  } catch {}
  return true;
}
const PASSA = (id: string) => id.startsWith("minecraft:light_block") || id.startsWith("fendas:luz_");
/** um corpo de meia largura `w` e altura `h` cabe com os pés em `q`? "parede": algo na altura do tronco */
function corpoEm(dim: Dimension, q: Vector3, w: number, h: number): "livre" | "degrau" | "parede" {
  let pior: "livre" | "degrau" = "livre";
  for (const dx of [-w, 0, w])
    for (const dz of [-w, 0, w])
      for (let alto = 0.1; ; alto = Math.min(h - 0.05, alto + 0.8)) {
        const b = dim.getBlock({ x: Math.floor(q.x + dx), y: Math.floor(q.y + alto), z: Math.floor(q.z + dz) });
        if (!b) return "parede";
        if (!b.isAir && !b.isLiquid && !PASSA(b.typeId) && b.location.y + altura(b) > q.y + alto) {
          if (alto > 0.7) return "parede";
          pior = "degrau";
        }
        if (alto >= h - 0.05) break;
      }
  return pior;
}
/** chão firme até `fundo` blocos abaixo, sem líquido nem fogo no caminho */
function chaoSeguro(dim: Dimension, q: Vector3, fundo = 2): boolean {
  for (let y = 0; y <= fundo + 1; y++) {
    const b = dim.getBlock({ x: Math.floor(q.x), y: Math.floor(q.y + 0.05 - y), z: Math.floor(q.z) });
    if (!b) return false;
    if (b.isLiquid || /lava|fire|magma|cactus|powder_snow|sweet_berry/.test(b.typeId)) return false;
    if (!b.isAir && !PASSA(b.typeId) && altura(b) > 0) return true;
  }
  return false;
}
/** o primeiro inimigo à vista na linha do olhar */
function primeiroNaLinha(p: Player, o: Vector3, dir: Vector3, len: number, w: number): Entity | undefined {
  return enemiesAlong(p.dimension, o, dir, len, w, p)
    .filter((x) => living(x) && inimigos(p, x.location, 0.1).some((y) => y.id === x.id) && visivel(p.dimension, o, meio(x)))
    .sort((a, b) => dist(a.location, o) - dist(b.location, o))[0];
}
/** o inimigo na mira: o travado; sem trava, o primeiro na linha do olhar. `ate` é onde a flecha acaba */
function naLinha(p: Player, alcance: number): { dir: Vector3; ate: Vector3; e?: Entity } {
  const o = p.getHeadLocation();
  const m = mira(p, alcance);
  if (m.alvo) {
    if (visivel(p.dimension, o, m.ponto)) return { dir: m.dir, ate: m.ponto, e: m.alvo };
    return { dir: m.dir, ate: add(o, mul(m.dir, rayReach(p, o, m.dir, alcance))) };
  }
  const L = rayReach(p, o, m.dir, alcance);
  const e = primeiroNaLinha(p, o, m.dir, L, 0.6);
  return { dir: m.dir, ate: e ? meio(e) : add(o, mul(m.dir, L)), e };
}

// ------------------------------------------------------------------ Recuo da Andorinha
export const SALTO = { max: 4, min: 1, em: 4, ticks: 6, dura: 18 };
/** quanto dá para saltar para trás sem parede, buraco nem lava */
export function recuoLivre(p: Player, tras: Vector3): number {
  const o = p.location;
  let ate = 0;
  for (let d = 0.25; d <= SALTO.max + 0.01; d += 0.25) {
    const q = add(o, mul(tras, d));
    // o salto sobe: o corpo precisa caber no chão e um pouco acima
    if (corpoEm(p.dimension, q, 0.3, 1.8) !== "livre" || corpoEm(p.dimension, add(q, { x: 0, y: 0.6, z: 0 }), 0.3, 1.8) !== "livre" || !chaoSeguro(p.dimension, q)) break;
    ate = d;
  }
  return ate;
}
/** impulso para andar `quer` blocos no ar; o fator é medido no servidor (simsondasalto) */
export const FATOR_SALTO = { h: 0.22, y: 0.36 };
export const impulsoSalto = (dir: Vector3, quer: number): Vector3 => ({ x: dir.x * quer * FATOR_SALTO.h, y: FATOR_SALTO.y, z: dir.z * quer * FATOR_SALTO.h });
function revoo(p: Player) {
  const u = comeca(p, "revoo_curto", { dura: SALTO.dura, preparo: SALTO.em, esquivaEncerra: true });
  if (!u) return false;
  u.gesto();
  sound(p.dimension, "crossbow.loading.start", p.location, 0.6, 1.5);
  const alvo = lockTarget(p) ?? naLinha(p, 24).e;
  let pulando = false;
  u.passo(SALTO.em, () => {
    const t = alvo && living(alvo) ? sub(alvo.location, p.location) : mira(p, 24).dir;
    const tras = mul(plano(t), -1);
    const quer = recuoLivre(p, tras);
    fx(p.dimension, "tc_pulo", add(chao(p.dimension, p.location), { x: 0, y: 0.03, z: 0 }), mul(tras, -1));
    sound(p.dimension, "item.trident.throw", p.location, 0.5, 1.7);
    if (quer < SALTO.min) return; // sem espaço: só atira
    pulando = true;
    semQueda(p, 60);
    // um impulso só, como na esquiva: empurrar de novo a cada tick andava 40% do pedido no servidor e sairia aos trancos com atraso de rede
    const de = { ...p.location };
    p.clearVelocity();
    p.applyImpulse(impulsoSalto(tras, quer));
    let k = 0;
    u.sempre(() => {
      if (!pulando) return;
      // chegou onde o caminho foi conferido: não passa dali
      if (++k > 14 || Math.hypot(p.location.x - de.x, p.location.z - de.z) >= quer) {
        pulando = false;
        const y = p.getVelocity().y;
        p.clearVelocity();
        if (y < 0) p.applyImpulse({ x: 0, y, z: 0 });
      }
    });
    u.aoFim(() => {
      if (pulando && p.isValid) p.clearVelocity();
      pulando = false;
    });
  });
  // três flechas em leque fechado; o dano de cada inimigo entra de uma vez, quando a última chega
  const soma = new Map<string, { e: Entity; n: number }>();
  let ultimo = 0;
  // de longe a flecha chega depois de a técnica acabar: o que está no ar segue sozinho, sem prender quem atirou;
  // se ela foi interrompida, nada chega, como nos outros golpes
  let cortada = false;
  u.aoFim((motivo) => void (cortada = motivo !== "fim"));
  const daquiA = (n: number, f: () => void) => {
    if (u.k + n < SALTO.dura) return u.passo(u.k + n, f);
    const dim = p.dimension.id;
    system.runTimeout(() => {
      try {
        if (!cortada && p.isValid && living(p) && p.dimension.id === dim) f();
      } catch {}
    }, n);
  };
  [-1, 0, 1].forEach((lado, i) =>
    u.passo(SALTO.em + 3 + i * 2, () => {
      const o = p.getHeadLocation();
      let dir = gira(mira(p, 24).dir, lado * 5);
      let e: Entity | undefined;
      let ate: Vector3;
      const t = alvo && living(alvo) ? meio(alvo) : undefined;
      if (t && visivel(p.dimension, o, t)) {
        e = alvo;
        const d = direita(sub(t, o));
        ate = add(t, { x: d.x * lado * 0.22, y: (1 - Math.abs(lado)) * 0.12, z: d.z * lado * 0.22 });
        dir = norm(sub(ate, o));
      } else {
        const L = rayReach(p, o, dir, 24);
        e = primeiroNaLinha(p, o, dir, L, 0.5);
        ate = add(o, mul(dir, e ? dist(meio(e), o) : L));
      }
      const [flecha, chega] = voo(p.dimension, "tc_flecha", pontaArco(p, dir), ate, 2.6);
      // a que chega depois do fim só some antes se a técnica for interrompida
      if (u.k + chega < SALTO.dura) u.efeito(flecha);
      else u.aoFim((motivo) => motivo !== "fim" && apaga(flecha));
      rastro(p.dimension, "tc_pena", pontaArco(p, dir), ate);
      if (!i) flash(p.dimension, pontaArco(p, dir), 10, 3);
      sound(p.dimension, "random.bow", o, 0.8, 1.5 + i * 0.12);
      ultimo = Math.max(ultimo, u.k + chega);
      daquiA(chega, () => {
        apaga(flecha);
        if (!e || !living(e)) return void fx(p.dimension, "tc_bica", ate, dir, 0.6);
        const s = soma.get(e.id) ?? { e, n: 0 };
        s.n++;
        soma.set(e.id, s);
      });
      if (lado === 1)
        daquiA(ultimo + 1 - u.k, () => {
          for (const s of soma.values()) {
            const d = norm(sub(meio(s.e), p.getHeadLocation()));
            fx(p.dimension, "tc_bica", add(meio(s.e), mul(d, -0.35)), d);
            if (ferir(p, s.e, (u.dano / 3) * s.n, 4 * s.n)) sound(p.dimension, "random.bowhit", s.e.location, 0.8, 1.2);
          }
        });
    })
  );
  return true;
}

// ------------------------------------------------------------------ Prego do Mundo
export const PREGO = { mira: 20, leva: 6, preso: 50, perigoso: 24, parede: 1.3 };
interface Pregado {
  e: Entity;
  dono: Player;
  dim: string;
  ponto: Vector3;
  ate: number;
  fx: (Entity | undefined)[];
}
const pregados = new Map<string, Pregado>();
export function soltaPrego(id: string) {
  const x = pregados.get(id);
  if (!x) return;
  pregados.delete(id);
  for (const f of x.fx) apaga(f);
  try {
    if (x.e.isValid) {
      x.e.removeEffect("slowness");
      x.e.removeEffect("weakness");
    }
  } catch {}
}
function segura(x: Pregado) {
  x.e.teleport(x.ponto);
  x.e.clearVelocity();
  x.e.addEffect("slowness", 10, { amplifier: 250, showParticles: false });
  x.e.addEffect("weakness", 10, { amplifier: 250, showParticles: false });
}
function passoPregos() {
  for (const [id, x] of pregados) {
    try {
      if (!living(x.e) || now() >= x.ate || !x.dono.isValid || !living(x.dono) || x.dono.dimension.id !== x.dim || x.e.dimension.id !== x.dim) soltaPrego(id);
      else segura(x);
    } catch {
      soltaPrego(id);
    }
  }
}
const distraidoAntes = freios.distraido;
freios.distraido = (e) => !!distraidoAntes?.(e) || pregados.has(e.id);
// o dano dos inimigos é do script: só a fraqueza não basta para o preso parar de ferir
hurtHooks.push((ev) => {
  const quem = ev.damageSource.damagingEntity;
  if (quem && ev.hurtEntity.typeId === "minecraft:player" && pregados.has(quem.id)) ev.cancel = true;
});
/** até onde o corpo pode ser levado na direção `dir`, e se há parede no fim */
export function caminho(e: Entity, dir: Vector3): { passos: Vector3[]; parede: boolean } {
  let w = 0.3, h = 1.8;
  try {
    const { extent } = e.getAABB();
    w = Math.min(0.9, Math.max(0.2, extent.x));
    h = Math.max(0.5, extent.y * 2);
  } catch {}
  const passos: Vector3[] = [];
  const o = e.location;
  for (let d = 0.25; d <= PREGO.leva + 0.01; d += 0.25) {
    const q = add(o, mul(dir, d));
    const r = corpoEm(e.dimension, q, w, h);
    if (r !== "livre") return { passos, parede: r === "parede" };
    passos.push(q);
  }
  return { passos, parede: false };
}
function pregaEm(p: Player, e: Entity, ponto: Vector3, dir: Vector3) {
  soltaPrego(e.id);
  const ticks = forte(e) || faixaDe(e) === "perigoso" ? PREGO.perigoso : PREGO.preso;
  const alto = Math.max(0.5, meio(e).y - e.location.y);
  // a arruela fica na face da parede (nunca dentro dela) e a haste atravessa o peito
  const peito = add(ponto, { x: 0, y: alto, z: 0 });
  const ate = (parede(e.dimension, peito, dir, 2)?.dist ?? 0.45) - 0.06;
  const atras = add(peito, { x: dir.x * ate, y: 0, z: dir.z * ate });
  const x: Pregado = { e, dono: p, dim: e.dimension.id, ponto, ate: now() + ticks, fx: [fx(e.dimension, "tc_cravado", atras, dir), fx(e.dimension, "tc_preso", add(ponto, { x: 0, y: 0.06, z: 0 }), dir)] };
  pregados.set(e.id, x);
  segura(x);
  sound(e.dimension, "item.trident.hit_ground", ponto, 1, 0.7);
  sound(e.dimension, "random.anvil_land", ponto, 0.35, 1.4);
  flash(e.dimension, atras, 11, 4);
}
function prego(p: Player) {
  const u = comeca(p, "prego_longo", { dura: 36, preparo: PREGO.mira });
  if (!u) return false;
  u.gesto();
  p.addEffect("slowness", PREGO.mira, { amplifier: 2, showParticles: false });
  u.aoFim((m) => {
    if (m !== "fim" && p.isValid && u.k < PREGO.mira) p.removeEffect("slowness");
  });
  sound(p.dimension, "crossbow.loading.start", p.location, 0.9, 0.6);
  u.passo(9, () => sound(p.dimension, "crossbow.loading.middle", p.location, 0.9, 0.7));
  u.passo(PREGO.mira - 3, () => sound(p.dimension, "crossbow.loading.end", p.location, 1, 0.7));
  u.passo(PREGO.mira, () => {
    const { dir, ate, e } = naLinha(p, 28);
    const [flecha, chega] = voo(p.dimension, "tc_prego", pontaArco(p, dir), ate, 3);
    u.efeito(flecha);
    rastro(p.dimension, "tc_risco", pontaArco(p, dir), ate);
    flash(p.dimension, pontaArco(p, dir), 11, 3);
    sound(p.dimension, "crossbow.shoot", p.location, 1, 0.55);
    sound(p.dimension, "item.trident.throw", p.location, 0.8, 0.7);
    u.passo(u.k + chega, () => {
      if (!e || !living(e)) {
        if (!racha(p.dimension, ate, dir)) fx(p.dimension, "tc_cravo", ate, dir, 0.7);
        sound(p.dimension, "item.trident.hit_ground", ate, 0.8, 0.9);
        return;
      }
      fx(p.dimension, "tc_cravo", add(meio(e), mul(dir, -0.4)), dir);
      const rumo = plano(dir);
      if (chefe(e) || !arrastavel(e) || e.typeId === "minecraft:player") {
        ferir(p, e, u.dano, 30);
        if (chefe(e)) semEmpurrao(e);
        else empurra(e, rumo, 0.9, 0.2);
        return;
      }
      const c = caminho(e, rumo);
      if (!ferir(p, e, u.dano * (c.parede ? PREGO.parede : 1), 30) || !living(e)) return;
      if (!c.parede) return void empurra(e, rumo, 1.3, 0.25);
      semEmpurrao(e);
      // arrasta em passos curtos (só por onde o corpo cabe) e prega no último
      const final = c.passos[c.passos.length - 1] ?? { ...e.location };
      const porTick = 6;
      const n = Math.max(1, Math.ceil(c.passos.length / porTick));
      for (let i = 1; i < n; i++)
        system.runTimeout(() => {
          if (living(e)) e.teleport(c.passos[i * porTick - 1]);
        }, i);
      system.runTimeout(() => {
        if (living(e) && p.isValid && living(p)) pregaEm(p, e, final, rumo);
      }, n);
    });
  });
  return true;
}

// ------------------------------------------------------------------ Quatro Voltas
export const VOLTAS = { alvos: 4, salto: 8, perde: 0.85 };
function voltas(p: Player) {
  const u = comeca(p, "quatro_voltas", { dura: 32, preparo: 8 });
  if (!u) return false;
  u.gesto();
  sound(p.dimension, "crossbow.loading.start", p.location, 0.8, 1.1);
  u.passo(8, () => {
    const primeiro = naLinha(p, 28);
    const dim = p.dimension;
    const feitos = new Set<string>();
    flash(p.dimension, pontaArco(p, primeiro.dir), 10, 3);
    sound(dim, "random.bow", p.location, 1, 0.9);
    sound(dim, "crossbow.shoot", p.location, 0.6, 1.3);
    const salta = (de: Vector3, ate: Vector3, e: Entity | undefined, i: number) => {
      const d = norm(sub(ate, de));
      const [flecha, chega] = voo(dim, "tc_volta_flecha", de, ate, 2.4);
      u.efeito(flecha);
      // o fio de luz liga um inimigo ao outro e engrossa nas últimas voltas; o primeiro trecho começa adiante, para não riscar a mira
      if (i > 0) rastro(dim, i < 2 ? "tc_fio" : "tc_fio2", de, ate);
      else if (dist(de, ate) > 3) rastro(dim, "tc_fio", add(de, mul(d, 2)), ate);
      u.passo(u.k + chega, () => {
        apaga(flecha);
        const onde = e && living(e) ? meio(e) : ate;
        // a roldana de cada virada: maior e com mais marcas acesas que a anterior
        fx(dim, `tc_roldana${i + 1}`, add(onde, mul(d, -0.35)), d, e ? 1 : 0.6);
        if (!e || !living(e)) return;
        feitos.add(e.id);
        if (ferir(p, e, u.dano * VOLTAS.perde ** i, 8) && chefe(e)) semEmpurrao(e);
        flash(dim, onde, 9 + i, 3);
        sound(dim, "random.bowhit", onde, 0.9, 0.9 + i * 0.2);
        sound(dim, "note.chime", onde, 0.5, 0.8 + i * 0.25);
        if (i + 1 >= VOLTAS.alvos) return;
        const prox = inimigos(p, onde, VOLTAS.salto + 2)
          .filter((x) => living(x) && !feitos.has(x.id) && dist(meio(x), onde) <= VOLTAS.salto && visivel(dim, onde, meio(x)))
          .sort((a, b) => dist(meio(a), onde) - dist(meio(b), onde))[0];
        if (prox) salta(onde, meio(prox), prox, i + 1);
      });
    };
    salta(pontaArco(p, primeiro.dir), primeiro.ate, primeiro.e, 0);
  });
  return true;
}

// ------------------------------------------------------------------ Vigia de Corda
// altura = eixo da besta no modelo (10,5 px) e bico = ponta do cano (14 px à frente do eixo)
export const VIGIA = { dura: 126, primeiro: 12, cada: 20, tiros: 6, alcance: 12, altura: 10.5 / 16, bico: 14 / 16, gira: 12, ergue: 8 };
interface Vigia {
  dono: Player;
  e: Entity;
  dim: Dimension;
  pos: Vector3;
  guinada: number;
  /** para onde o cano está virado agora (graus, em relação ao tripé, e de cima a baixo) */
  lado: number;
  alto: number;
  atirados: number;
  proximo: number;
  dano: number;
  idade: number;
  coice: number;
  /** mostrador no chão: uma lâmpada por virote que falta */
  mostrador?: Entity;
}
const vigias = new Map<string, Vigia>();
export function tiraVigia(id: string, desmonta = false) {
  const v = vigias.get(id);
  if (!v) return;
  vigias.delete(id);
  apaga(v.e);
  apaga(v.mostrador);
  try {
    if (v.e.isValid) v.e.remove();
    if (desmonta) {
      fx(v.dim, "tc_monta", add(v.pos, { x: 0, y: 0.07, z: 0 }), { x: 0, y: 0, z: 1 }, 0.8);
      sound(v.dim, "item.armor.equip_chain", v.pos, 0.8, 0.7);
    }
  } catch {}
}
function alvoDaVigia(v: Vigia, eixo: Vector3): Entity | undefined {
  const serve = (e: Entity) => living(e) && dist(e.location, v.pos) <= VIGIA.alcance && visivel(v.dim, eixo, meio(e));
  const lista = inimigos(v.dono, v.pos, VIGIA.alcance);
  const travado = lockTarget(v.dono);
  if (travado && lista.some((e) => e.id === travado.id) && serve(travado)) return travado;
  return lista.filter(serve).sort((a, b) => dist(a.location, v.pos) - dist(b.location, v.pos))[0];
}
const limita = (x: number, a: number, b: number) => Math.max(a, Math.min(b, x));
function passoVigia(v: Vigia) {
  v.idade++;
  const eixo = add(v.pos, { x: 0, y: VIGIA.altura, z: 0 });
  const alvo = alvoDaVigia(v, eixo);
  const dir = alvo ? norm(sub(meio(alvo), eixo)) : undefined;
  if (v.coice && !--v.coice) v.e.setProperty("fendas:rola", 0);
  if (!alvo || !dir) return;
  // vira pelo lado mais curto, um tanto por tick: segue o alvo sem saltar
  const falta = ((((guinada(dir) - v.guinada - v.lado) % 360) + 540) % 360) - 180;
  const sobe = limita(inclina(dir), -60, 60) - v.alto;
  v.lado = ((((v.lado + limita(falta, -VIGIA.gira, VIGIA.gira)) % 360) + 540) % 360) - 180;
  v.alto += limita(sobe, -VIGIA.ergue, VIGIA.ergue);
  v.e.setProperty("fendas:longe", (v.lado + 180) / 6);
  v.e.setProperty("fendas:inclina", v.alto);
  // só atira com o cano no alvo
  if (v.idade < v.proximo || v.atirados >= VIGIA.tiros || Math.abs(falta) > VIGIA.gira || Math.abs(sobe) > VIGIA.ergue) return;
  v.atirados++;
  v.proximo = v.idade + VIGIA.cada;
  const bico = add(eixo, mul(dir, VIGIA.bico));
  const [flecha, chega] = voo(v.dim, "tc_virote", bico, meio(alvo), 2.6);
  rastro(v.dim, "tc_corda", bico, meio(alvo));
  fx(v.dim, "tc_fagulha", bico, dir);
  try {
    v.mostrador?.setProperty("fendas:rola", v.atirados);
  } catch {}
  v.e.setProperty("fendas:rola", 30);
  v.coice = 3;
  flash(v.dim, bico, 9, 2);
  sound(v.dim, "crossbow.shoot", bico, 0.7, 1.4);
  sound(v.dim, "random.click", v.pos, 0.4, 0.8);
  system.runTimeout(() => {
    // o virote já no ar acerta mesmo que seja o último; dono fora, nada
    if (!v.dono.isValid || !living(v.dono) || v.dono.dimension.id !== v.dim.id) return apaga(flecha);
    if (!living(alvo) || !visivel(v.dim, bico, meio(alvo))) return;
    // a couraça cobra uma vez pela vigia inteira, como num golpe só das outras técnicas, e não a cada virote
    const m = getMarks(alvo);
    const inteira = now() < m.stunUntil || now() < (m.rachadaAte ?? 0) ? 0 : couracaDe(alvo);
    const devolve = (inteira / 2) * (1 - 1 / VIGIA.tiros);
    if (!dealDamage(alvo, v.dano / VIGIA.tiros + devolve, v.dono, "magic", "distancia")) return;
    semEmpurrao(alvo);
    if (living(alvo)) {
      fx(v.dim, "tc_dente", add(meio(alvo), mul(dir, -0.35)), dir);
      sound(v.dim, "random.bowhit", alvo.location, 0.6, 1.4);
    }
  }, chega);
}
function passoVigias() {
  for (const [id, v] of vigias) {
    try {
      if (!v.dono.isValid || !living(v.dono) || v.dono.dimension.id !== v.dim.id) tiraVigia(id);
      else if (!v.e.isValid || v.idade >= VIGIA.dura) tiraVigia(id, true);
      else passoVigia(v);
    } catch (e) {
      log("vigia de corda falhou", String(e));
      tiraVigia(id);
    }
  }
}
/** um palmo de chão à frente; sem espaço, dos lados ou aos pés */
function lugarDaVigia(p: Player, frente: Vector3): Vector3 {
  const d = direita(frente);
  const olhos = p.getHeadLocation();
  // à esquerda primeiro: à direita a arma na mão tapa a cópia em 1ª pessoa
  for (const [f, l] of [[2.6, -1.4], [2, -1.1], [2, 1.2], [1.2, 0], [0.4, -1.2], [0.4, 1.2], [-1.1, 0]]) {
    const q = chao(p.dimension, add(p.location, { x: frente.x * f + d.x * l, y: 0, z: frente.z * f + d.z * l }), 2);
    if (Math.abs(q.y - p.location.y) > 1.6) continue;
    if (corpoEm(p.dimension, q, 0.4, 1.3) === "livre" && chaoSeguro(p.dimension, q, 0) && visivel(p.dimension, olhos, add(q, { x: 0, y: 1, z: 0 }))) return q;
  }
  return { ...p.location };
}
function vigia(p: Player) {
  const u = comeca(p, "sentinela_manivela", { dura: 16, preparo: 8 });
  if (!u) return false;
  u.gesto();
  sound(p.dimension, "item.armor.equip_chain", p.location, 1, 0.8);
  u.passo(8, () => {
    const frente = plano(mira(p, 12).dir);
    const pos = lugarDaVigia(p, frente);
    tiraVigia(p.id);
    const e = fx(p.dimension, "tc_vigia", pos, frente);
    if (!e) return;
    e.setProperty("fendas:longe", 30);
    e.setProperty("fendas:inclina", 0);
    vigias.set(p.id, { dono: p, e, dim: p.dimension, pos, guinada: guinada(frente), lado: 0, alto: 0, atirados: 0, proximo: VIGIA.primeiro, dano: u.dano, idade: 0, coice: 0 });
    fx(p.dimension, "tc_monta", add(pos, { x: 0, y: 0.07, z: 0 }), frente);
    const vg = vigias.get(p.id)!;
    vg.mostrador = fx(p.dimension, "tc_mostrador", add(pos, { x: 0, y: 0.04, z: 0 }), frente);
    flash(p.dimension, add(pos, { x: 0, y: 1, z: 0 }), 10, 5);
    sound(p.dimension, "random.anvil_use", pos, 0.3, 1.7);
    sound(p.dimension, "crossbow.loading.end", pos, 1, 0.9);
  });
  return true;
}

system.runInterval(() => {
  passoPregos();
  passoVigias();
}, 1);
/** morte, saída e troca de dimensão: a vigia some e quem estava pregado fica livre */
function largaTudo(id: string) {
  tiraVigia(id);
  for (const [e, x] of pregados) if (x.dono.id === id) soltaPrego(e);
}
world.afterEvents.entityDie.subscribe((ev) => void (ev.deadEntity.typeId === "minecraft:player" && largaTudo(ev.deadEntity.id)));
world.afterEvents.playerLeave.subscribe((ev) => largaTudo(ev.playerId));
world.afterEvents.playerDimensionChange.subscribe((ev) => largaTudo(ev.player.id));

/** para os testes */
export const cordasTeste = { pregados, vigias, largaTudo };

registra("revoo_curto", "Use quando o inimigo chegar perto demais: você salta para trás e, no ar, solta três flechas em leque no alvo. O salto encurta se atrás houver parede, buraco ou fogo.", revoo);
registra("prego_longo", "Use para tirar um inimigo do caminho: depois de firmar a mira, uma flecha pesada o leva para trás e o prega na parede por um instante. Bater na parede fere mais; os grandes só sentem o golpe.", prego);
registra("quatro_voltas", "Use contra vários: a flecha salta de um inimigo a outro, até quatro, perdendo um pouco de força a cada salto.", voltas);
registra("sentinela_manivela", "Use antes de a luta apertar: uma cópia da besta fica num tripé e atira sozinha por alguns segundos no inimigo mais perto ou no que você travou. Só uma de cada vez.", vigia);
