/**
 * Cinzas de Guerra e técnicas de lâmina e lança, refeitas na 0.13.24: animação de corpo inteiro e efeitos desenhados.
 * Dano, custo e recarga são os de antes; o dano sai no instante do golpe na animação (art/blockbench/build_player_cinzas.py).
 * Temas: aço e vento nas ágeis, vermelho nas brutais, terra nas que quebram o chão.
 */
import { Entity, Player, Vector3, system } from "@minecraft/server";
import { ABILITIES, Ability, enemiesAlong, eyeRay, potencia, rayReach, rotateY, targetPoint, telegraph } from "./abilities";
import { TAU, chao, clara, depois, em, empurra, fere, ocupa, roda, rumo } from "./golpe_util";
import { SKILLS } from "../build/memory";
import { addPostureExt, getMarks } from "../combat/combat";
import { playAct } from "../combat/anim";
import { aimDir } from "../combat/lockon";
import { launch } from "../combat/projectiles";
import { speedTrail } from "../combat/trails";
import { flash } from "../core/light";
import { COL, RGBA, add, alive, dealDamage, distXZ, enemiesNear, fx, line, living, msg, mul, norm, sound, sub, up } from "../core/util";
import { vfx } from "../core/vfx";
import { ehForte } from "../realm/faixas";
import { efeitoHostil } from "../combat/pvp";

const ACO: RGBA = [0.85, 0.92, 0.95, 1];
const SANGUE: RGBA = [1, 0.3, 0.22, 1];
const TERRA: RGBA = [0.62, 0.48, 0.34, 1];
const VENTO: RGBA = [0.7, 1, 0.92, 1];
const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (id: string) => SKILLS[id].base * potencia();
const inverso = (d: Vector3): Vector3 => ({ x: -d.x, y: 0, z: -d.z });
/** arrancada no chão, com o embalo anterior zerado */
function arranca(p: Player, dir: Vector3, forca: number, alto: number) {
  try {
    p.clearVelocity();
    p.applyImpulse({ x: dir.x * forca, y: alto, z: dir.z * forca });
  } catch {}
}

// ======================= qualquer arma =======================
def({
  id: "giro_lamina",
  name: "Giro da Lâmina",
  desc: "Gira a arma em volta de si: atinge todos a 3,5 blocos, empurra e abala a postura.",
  st: 30,
  cd: 160,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("giro_lamina");
    playAct(p, "arte_giro");
    ocupa(p, 20);
    const { dir } = rumo(p);
    fx(dim, "fendas:converge", up(p.location, 1), { color: ACO, radius: 2.2, life: 0.2, count: 30 });
    // os cortes dão a volta com ele e sobem em espiral
    for (let i = 0; i < 6; i++)
      depois(p, 3 + i * 2, () => {
        const a = Math.atan2(dir.z, dir.x) - i * 2.1;
        vfx(dim, "corte_aco", up(p.location, 0.65 + i * 0.16), { x: Math.cos(a), y: 0, z: Math.sin(a) }, { rola: i % 2 ? 9 : -9, tam: 0.95 + i * 0.07 });
        sound(dim, "item.trident.throw", p.location, 0.7, 0.8 + i * 0.08);
      });
    depois(p, 6, () => vfx(dim, "funil_aco", p.location, dir, { tam: 0.85 }));
    // a primeira volta fere; a segunda, mais aberta, joga longe
    const soltos: Entity[] = [];
    depois(p, 6, () => {
      for (const e of enemiesNear(dim, p.location, 3.5, p)) {
        if (!fere(p, e, d, 14)) continue;
        soltos.push(e);
        fx(dim, "fendas:burst", up(e.location, 1), { color: ACO, count: 12, speed: 5, size: 0.08 });
      }
      flash(dim, up(p.location, 1), 11, 3);
    });
    depois(p, 12, () => {
      const c = p.location;
      vfx(dim, "onda_aco", up(c, 0.06), dir, { tam: 0.95 });
      sound(dim, "mob.breeze.wind_burst", c, 0.8, 1.2);
      for (const e of soltos) if (living(e)) empurra(e, norm(sub(e.location, c)), 1.1, 0.35);
    });
    return true;
  },
});

def({
  id: "investida",
  name: "Investida Brutal",
  desc: "Avança uns 6 blocos (rumo ao alvo travado) atropelando inimigos no caminho e abala a postura.",
  st: 28,
  cd: 140,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("investida");
    playAct(p, "arte_investida");
    ocupa(p, 18);
    const { dir } = rumo(p);
    sound(dim, "mob.ravager.roar", p.location, 0.5, 1.4);
    const feridos = new Set<string>();
    depois(p, 2, () => {
      const o = { ...p.location };
      arranca(p, dir, 2.2, 0.1);
      speedTrail(p, COL.sangue, 9, true);
      vfx(dim, "onda_sangue", up(o, 0.06), dir, { tam: 0.8 });
      vfx(dim, "broca_sangue", em(o, dir.x * 1.2, 1, dir.z * 1.2), dir, { tam: 1.1 });
      fx(dim, "fendas:shards", up(o, 0.2), { color: TERRA, count: 14, speed: 4, size: 0.12 });
    });
    for (let k = 3; k <= 10; k++)
      depois(p, k, () => {
        if (k % 2) {
          fx(dim, "fendas:smoke", up(p.location, 0.2), { color: [0.5, 0.42, 0.36, 0.5], count: 4, radius: 0.5, size: 0.4, speed: 0.8 });
          sound(dim, "mob.ravager.step", p.location, 0.6, 1.2);
        }
        for (const e of enemiesNear(dim, p.location, 2.2, p)) {
          if (feridos.has(e.id)) continue;
          feridos.add(e.id);
          if (!fere(p, e, d, 22)) continue;
          const q = up(e.location, 1);
          empurra(e, dir, 1.6, 0.45);
          vfx(dim, "corte_sangue", q, dir, { rola: feridos.size % 2 ? 40 : -40, tam: 0.7 });
          vfx(dim, "onda_sangue", q, dir, { tam: 0.4 });
          fx(dim, "fendas:burst", q, { color: COL.sangue, count: 18, speed: 6, size: 0.1 });
          flash(dim, q, 12, 3);
          sound(dim, "random.anvil_land", e.location, 0.35, 1.5);
        }
      });
    // o golpe de baixo para cima que fecha a corrida
    depois(p, 10, () => vfx(dim, "corte_sangue", em(p.location, dir.x * 0.6, 1.1, dir.z * 0.6), dir, { rola: -78, tam: 1.15 }));
    return true;
  },
});

def({
  id: "pisotao",
  name: "Pisotão",
  desc: "Golpe no chão que gera uma onda de choque de 5 blocos: dano alto, lentidão e muita postura.",
  st: 38,
  cd: 260,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("pisotao");
    playAct(p, "arte_pisao");
    ocupa(p, 21);
    const { dir } = rumo(p);
    // poeira recolhida para o pé que sobe
    for (const k of [0, 3, 6]) depois(p, k, () => fx(dim, "fendas:converge", up(p.location, 0.5), { color: TERRA, radius: 2.4, life: 0.18, count: 24 }));
    depois(p, 9, () => {
      const c = chao(dim, em(p.location, dir.x * 0.5, 0, dir.z * 0.5));
      vfx(dim, "onda_terra", up(c, 0.06), dir, { tam: 1.35 });
      depois(p, 3, () => vfx(dim, "onda_terra", up(c, 0.1), dir, { tam: 0.95 }));
      // o chão racha em estrela e levanta nas pontas
      for (let i = 0; i < 6; i++) {
        const a = Math.atan2(dir.z, dir.x) + (i / 6) * TAU;
        const f = { x: Math.cos(a), y: 0, z: Math.sin(a) };
        vfx(dim, "fenda_terra", up(chao(dim, roda(c, a, 1.3)), 0.03), f, { tam: 1.05 });
        depois(p, 2 + (i % 2), () => vfx(dim, "picos_terra", chao(dim, roda(c, a, 2.9)), f, { tam: i % 2 ? 0.45 : 0.6 }));
      }
      fx(dim, "fendas:shards", up(c, 0.3), { color: TERRA, count: 34, speed: 7, size: 0.16, radius: 0.8 });
      fx(dim, "fendas:smoke", up(c, 0.3), { color: [0.55, 0.5, 0.45, 0.6], count: 14, radius: 1.6, size: 0.6, speed: 1.6 });
      flash(dim, up(c, 1), 13, 4);
      sound(dim, "mace.heavy_smash_ground", c, 1, 0.8);
      sound(dim, "random.explode", c, 0.5, 1.2);
      for (const e of enemiesNear(dim, c, 5, p)) {
        const f = 1 - Math.min(0.5, distXZ(e.location, c) / 10);
        if (!fere(p, e, d * f, 30)) continue;
        e.addEffect("slowness", 60, { amplifier: 2, showParticles: false });
        empurra(e, dir, 0, 0.5);
      }
    });
    return true;
  },
});

// ======================= espada =======================
def({
  id: "fio_execucao",
  name: "Fio da Execução",
  desc: "Finalizador: consome a postura acumulada do alvo (com metade ou mais, o dano dobra) e executa quem estiver com menos de um quarto da vida. Em elites e chefes, em vez de executar, o golpe vale duas vezes e meia.",
  st: 36,
  cd: 320,
  cast: (p) => {
    const t = eyeRay(p, 3.5);
    if (!t) {
      msg(p, "§7Chegue mais perto do alvo.");
      return false;
    }
    const dim = p.dimension;
    const base = dano("fio_execucao");
    playAct(p, "arte_execucao");
    ocupa(p, 24);
    // a sentença: o alvo é marcado e a lâmina espectral aparece sobre ele
    const m0 = up(t.location, 0.06);
    fx(dim, "fendas:circle", m0, { color: SANGUE, radius: 3, life: 0.6 });
    fx(dim, "fendas:converge", up(t.location, 1), { color: SANGUE, radius: 2.6, life: 0.3, count: 46 });
    sound(dim, "block.bell.hit", t.location, 0.9, 0.6);
    try {
      efeitoHostil(t, "slowness", 14, { amplifier: 4, showParticles: false });
    } catch {}
    depois(p, 7, () => living(t) && void vfx(dim, "cutelo", chao(dim, t.location), rumo(p).dir, { tam: 1.15 }));
    depois(p, 11, () => {
      if (!living(t)) return;
      const m = getMarks(t);
      const abalado = m.post >= 50;
      m.post = 0; // consome a postura marcada
      let d = abalado ? base * 2 : base;
      const h = t.getComponent("minecraft:health");
      const frac = h ? h.currentValue / h.effectiveMax : 1;
      const elite = ehForte(t);
      let executou = false;
      if (frac <= 0.25) {
        if (elite) d = base * 2.5;
        else {
          d = (h?.currentValue ?? d) + 999;
          executou = true;
        }
      }
      const pe = chao(dim, t.location);
      const q = up(t.location, 1);
      const { dir } = rumo(p);
      dealDamage(t, d, p);
      vfx(dim, "corte_sangue", q, dir, { rola: 88, tam: 1.3 });
      vfx(dim, "onda_sangue", up(pe, 0.06), dir, { tam: abalado || executou ? 1.2 : 0.8 });
      if (abalado || executou) {
        vfx(dim, "pilar_sangue", pe, dir, { tam: executou ? 1.2 : 0.8 });
        vfx(dim, "corte_sangue", q, dir, { rola: 40, tam: 1.2 });
        vfx(dim, "corte_sangue", q, dir, { rola: -40, tam: 1.2 });
      }
      fx(dim, "fendas:burst", q, { color: SANGUE, count: executou ? 50 : 30, speed: 8, size: 0.1 });
      fx(dim, "fendas:crack", up(pe, 0.02), { color: SANGUE, radius: 1.8, life: 1.1 });
      flash(dim, q, 15, 5);
      sound(dim, "random.explode", q, executou ? 0.6 : 0.3, 1.8);
      sound(dim, "mob.irongolem.hit", q, 1, 0.8);
      if (executou) sound(dim, "ambient.weather.thunder", q, 0.6, 1.5);
    });
    return true;
  },
});

def({
  id: "lamina_vendaval",
  name: "Lâmina do Vendaval",
  desc: "3 cortes rapidíssimos avançando, ignorando a janela do combo. O 3º abala a postura. O dano cresce com a potência.",
  st: 32,
  cd: 280,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("lamina_vendaval") * 0.6;
    playAct(p, "arte_vendaval");
    ocupa(p, 20);
    const { dir } = rumo(p);
    vfx(dim, "onda", up(p.location, 0.06), dir, { tam: 0.45 });
    // o jogo protege o alvo por meio segundo e só deixa passar o que exceder o último dano: cada corte manda a soma até ali
    const cortes = new Map<string, number>();
    [4, 8, 12].forEach((t, i) => {
      const fim = i === 2;
      depois(p, t - 2, () => {
        arranca(p, dir, 0.45, 0);
        const c = em(p.location, dir.x * 0.7, 1.1, dir.z * 0.7);
        vfx(dim, "corte", c, dir, { rola: [28, -165, 84][i], tam: fim ? 1.3 : 1 });
        if (fim) vfx(dim, "corte", c, inverso(dir), { rola: 84, tam: 0.8 });
        sound(dim, "item.trident.riptide_1", c, 0.7, 1.2 + i * 0.12);
      });
      depois(p, t, () => {
        const c = em(p.location, dir.x * 0.6, 0, dir.z * 0.6);
        for (const e of enemiesNear(dim, c, 2.6, p)) {
          const n = (cortes.get(e.id) ?? 0) + 1;
          cortes.set(e.id, n);
          if (!fere(p, e, d * n, fim ? 10 : 0)) continue;
          fx(dim, "fendas:burst", up(e.location, 1), { color: VENTO, count: fim ? 20 : 10, speed: 5, size: 0.08 });
          sound(dim, "item.trident.hit", e.location, 0.7, 1.3);
        }
        fx(dim, "fendas:drift", up(c, 0.8), { color: VENTO, count: 6, speed: 0.6 });
        sound(dim, "mob.breeze.wind_burst", c, fim ? 0.9 : 0.5, 1.4);
        if (!fim) return;
        const q = chao(dim, em(c, dir.x, 0, dir.z));
        vfx(dim, "onda", up(q, 0.06), dir, { tam: 0.8 });
        vfx(dim, "funil", q, dir, { tam: 0.7 });
        flash(dim, up(q, 1), 11, 3);
      });
    });
    return true;
  },
});

// ======================= maça =======================
def({
  id: "fenda_terrestre",
  name: "Fenda Terrestre",
  desc: "Abre 3 fissuras retas (6 blocos) que causam dano e Lentidão II a quem pisar nelas por 1,5 s.",
  st: 40,
  cd: 360,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("fenda_terrestre");
    playAct(p, "arte_fenda");
    ocupa(p, 26);
    const { dir: frente } = rumo(p);
    fx(dim, "fendas:circle", up(p.location, 0.06), { color: TERRA, radius: 3, life: 0.5 });
    depois(p, 10, () => {
      const c = chao(dim, em(p.location, frente.x * 1.1, 0, frente.z * 1.1));
      vfx(dim, "onda_terra", up(c, 0.06), frente, { tam: 1.1 });
      vfx(dim, "picos_terra", c, frente, { tam: 0.5 });
      fx(dim, "fendas:shards", up(c, 0.3), { color: TERRA, count: 30, speed: 6, size: 0.16, radius: 0.6 });
      flash(dim, up(c, 1), 13, 4);
      sound(dim, "mace.heavy_smash_ground", c, 1, 0.8);
      sound(dim, "random.explode", c, 0.5, 0.6);
      const feridos = new Set<string>();
      const linhas = [frente, rotateY(frente, 125), rotateY(frente, -125)];
      const pontos: Vector3[] = [];
      for (const dir of linhas) {
        let q = c;
        for (let i = 1; i <= 5; i++)
          depois(p, i, () => {
            q = chao(dim, { x: c.x + dir.x * i * 1.2, y: q.y, z: c.z + dir.z * i * 1.2 });
            pontos.push(q);
            vfx(dim, "fenda_terra", up(q, 0.03), dir, { tam: 0.95 });
            fx(dim, "fendas:shards", up(q, 0.15), { color: TERRA, count: 5, speed: 4, size: 0.12, radius: 0.3 });
            if (i === 5) vfx(dim, "picos_terra", q, dir, { tam: 0.85 });
            for (const e of enemiesNear(dim, up(q, 0.5), 1.3, p)) {
              if (feridos.has(e.id)) continue;
              feridos.add(e.id);
              if (!fere(p, e, d, 10)) continue;
              e.addEffect("slowness", 30, { amplifier: 1 });
              empurra(e, dir, 0.1, 0.4);
            }
            if (dir === frente) sound(dim, "dig.deepslate", q, 1, 0.6 + i * 0.05);
          });
      }
      // por 1,5 s as fissuras continuam prendendo quem pisa
      for (let k = 8; k <= 34; k += 4)
        depois(p, k, () => {
          for (const e of enemiesNear(dim, c, 7, p)) if (pontos.some((q) => distXZ(e.location, q) < 1)) e.addEffect("slowness", 10, { amplifier: 1, showParticles: false });
        });
    });
    return true;
  },
});

// ======================= lança =======================
def({
  id: "investida_perfurante",
  name: "Investida Perfurante",
  desc: "Avança 8 blocos perfurando tudo na linha (1,2 de largura). Aplica Sangramento leve.",
  st: 28,
  cd: 240,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("investida_perfurante");
    playAct(p, "arte_perfura");
    ocupa(p, 19);
    const { dir } = rumo(p);
    fx(dim, "fendas:converge", up(p.location, 1), { color: ACO, radius: 2, life: 0.2, count: 34 });
    sound(dim, "item.trident.riptide_1", p.location, 1, 1.1);
    depois(p, 5, () => {
      const o = { ...p.location };
      const peito = up(o, 0.9);
      arranca(p, dir, 2.4, 0.08);
      speedTrail(p, VENTO, 9, true);
      vfx(dim, "broca_aco", em(o, dir.x * 1.4, 1.1, dir.z * 1.4), dir, { tam: 1.25 });
      vfx(dim, "onda_aco", up(o, 0.06), dir, { tam: 0.7 });
      // anéis de ar rompidos pelo caminho
      for (const [i, k] of [2, 4.5, 7].entries()) depois(p, i + 1, () => fx(dim, "fendas:sigil", add(peito, mul(dir, k)), { color: i ? ACO : COL.branco, dir, radius: 1.5 - i * 0.3, life: 0.4 }));
      line(dim, "fendas:streak", add(peito, mul(dir, 0.6)), add(peito, mul(dir, 8)), 0.8, { color: ACO, dir, radius: 1.3, size: 0.12, life: 0.3 });
      enemiesAlong(dim, peito, dir, 8, 0.6, p).forEach((e) => {
        depois(p, Math.min(5, Math.floor(distXZ(e.location, o) / 1.8)), () => {
          if (!living(e) || !fere(p, e, d, 8)) return;
          const q = up(e.location, 1);
          vfx(dim, "broca_sangue", q, dir, { tam: 0.4 });
          vfx(dim, "corte_sangue", q, dir, { rola: 20, tam: 0.55 });
          fx(dim, "fendas:burst", q, { color: SANGUE, count: 14, speed: 5, size: 0.08 });
          sound(dim, "item.trident.hit", q, 1, 1.2);
          for (const k of [10, 20, 30])
            depois(p, k, () => {
              if (!alive(e)) return;
              dealDamage(e, d * 0.15, p);
              fx(dim, "fendas:burst", up(e.location, 1), { color: SANGUE, count: 5, speed: 2, size: 0.07 });
            });
        });
      });
    });
    return true;
  },
});

def({
  id: "lanca_gancho",
  name: "Lança-Gancho",
  desc: "Arremessa a lança até o alvo (até 10 blocos): puxa inimigos até você, ou puxa você até um ponto sólido mirado.",
  st: 24,
  cd: 280,
  cast: (p) => {
    const dim = p.dimension;
    const t = eyeRay(p, 10);
    const dir = aimDir(p);
    const reach = t ? 0 : rayReach(p, p.getHeadLocation(), dir, 10);
    if (!t && reach < 2) {
      msg(p, "§7Nenhum ponto sólido à vista.");
      return false;
    }
    const d = dano("lanca_gancho");
    playAct(p, "arte_gancho");
    ocupa(p, 19);
    const maoDele = () => up(p.location, 1.2);
    const fixo = add(p.getHeadLocation(), mul(dir, reach));
    const ponta = () => (t ? (living(t) ? up(t.location, 1) : undefined) : fixo);
    // a corrente voa em três ticks
    for (let k = 1; k <= 3; k++)
      depois(p, 3 + k, () => {
        const q = ponta();
        if (!q) return;
        const o = maoDele();
        const v = sub(q, o);
        const ate = add(o, mul(v, k / 3));
        line(dim, "fendas:chain", o, ate, 0.45, { color: COL.cobre });
        fx(dim, "fendas:streak", ate, { color: ACO, dir: norm(v), radius: 1.4, size: 0.2, life: 0.2 });
        if (k === 1) {
          vfx(dim, "broca_aco", add(o, mul(norm(v), 0.8)), norm({ x: v.x, y: 0, z: v.z }), { tam: 0.5 });
          sound(dim, "item.trident.throw", o, 1, 1.2);
        }
        if (k < 3) return;
        vfx(dim, "onda_aco", q, dir, { tam: 0.35 });
        fx(dim, "fendas:burst", q, { color: COL.cobre, count: 18, speed: 4, size: 0.09 });
        flash(dim, q, 11, 3);
        sound(dim, "random.anvil_land", q, 0.35, 1.6);
      });
    // esticada, a corrente range
    depois(p, 8, () => {
      const q = ponta();
      if (q) line(dim, "fendas:chain", maoDele(), q, 0.45, { color: COL.cobre });
    });
    depois(p, 10, () => {
      const q = ponta();
      if (!q) return;
      if (t) {
        const v = norm({ x: p.location.x - t.location.x, y: 0, z: p.location.z - t.location.z });
        fere(p, t, d, 8);
        // depois do dano: o empurrão dele jogava o alvo para longe e anulava o puxão
        const falta = Math.max(0, distXZ(p.location, t.location) - 1.8);
        for (const k of [1, 4]) depois(p, k, () => living(t) && distXZ(p.location, t.location) > 2 && empurra(t, v, Math.min(2.6, 0.32 * falta), 0.28));
        vfx(dim, "corte_aco", q, v, { rola: 15, tam: 0.8 });
        vfx(dim, "broca_aco", q, v, { tam: 0.7 });
        sound(dim, "item.trident.return", q, 1, 1);
        return;
      }
      const dest = add(p.getHeadLocation(), mul(dir, reach - 1.2));
      const chapado = norm({ x: dir.x, y: 0, z: dir.z });
      vfx(dim, "broca_aco", em(p.location, dir.x, 1, dir.z), chapado, { tam: 0.9 });
      p.teleport(dest, { keepVelocity: false });
      vfx(dim, "onda_aco", up(dest, 0.1), chapado, { tam: 0.6 });
      fx(dim, "fendas:burst", up(dest, 1), { color: COL.cobre, count: 18, speed: 3 });
      sound(dim, "item.trident.return", dest, 1, 1);
      sound(dim, "random.anvil_land", dest, 0.4, 1.3);
      speedTrail(p, COL.cobre, 5, true);
    });
    return true;
  },
});

// ======================= arco =======================
/**
 * Chuva de Flechas: `certas` são os momentos das duas flechas que buscam o mirado (longe um do outro, para o jogo contar as
 * duas); `noMirado` é quanto vale cada acerto nele, para o dano médio ficar o de quando tudo era sorteio (simchuva mede).
 */
export const CHUVA = { certas: [8, 22], noMirado: 0.86 };
def({
  id: "chuva_flechas",
  name: "Chuva de Flechas",
  desc: "Dispara para o céu e faz chover flechas de luz numa área de 3 blocos por 1,5 s. Duas delas sempre caem no inimigo mirado.",
  st: 40,
  cd: 360,
  cast: (p) => {
    const dim = p.dimension;
    const c = targetPoint(p, 28);
    const d = dano("chuva_flechas");
    // o inimigo mirado ou, mirando o chão, o mais perto do centro. Só por sorteio, a chuva inteira errava 2 em cada 100 vezes
    const mirado = eyeRay(p, 28) ?? enemiesNear(dim, c, 3, p).sort((a, b) => distXZ(a.location, c) - distXZ(b.location, c))[0];
    playAct(p, "arte_chuva");
    ocupa(p, 16);
    telegraph(dim, c, 3, COL.vento, 14);
    for (const k of [0, 3]) depois(p, k, () => fx(dim, "fendas:converge", up(p.location, 2.2), { color: VENTO, radius: 1.8, life: 0.16, count: 26 }));
    // o disparo sobe e abre um selo no céu, em cima do alvo
    depois(p, 7, () => {
      const o = up(p.location, 2.2);
      sound(dim, "random.bow", o, 1, 0.6);
      line(dim, "fendas:streak", o, up(o, 9), 0.9, { color: VENTO, dir: { x: 0, y: 1, z: 0 }, radius: 1.6, size: 0.18, life: 0.35 });
      vfx(dim, "onda", up(p.location, 0.06), dir0(p), { tam: 0.45 });
      flash(dim, o, 11, 3);
    });
    depois(p, 11, () => {
      fx(dim, "fendas:sigil", up(c, 10.5), { color: VENTO, dir: { x: 0, y: -1, z: 0 }, radius: 3.4, life: 1.8 });
      fx(dim, "fendas:sigil", up(c, 10), { color: clara(COL.branco, 0.7), dir: { x: 0, y: -1, z: 0 }, radius: 2, life: 1.7 });
      sound(dim, "beacon.activate", c, 0.6, 1.8);
    });
    // o desenho cai junto com as flechas que ferem
    depois(p, 16, () => vfx(dim, "chuva", chao(dim, c), { x: 0, y: 0, z: 1 }));
    for (let k = 0; k < 30; k += 2)
      depois(p, 12 + k, () => {
        for (let j = 0; j < 2; j++) {
          const certa = j === 0 && CHUVA.certas.includes(k) && !!mirado && living(mirado) && distXZ(mirado.location, c) <= 3.5;
          const m = certa ? mirado.location : c;
          const a = Math.random() * TAU;
          const r = Math.sqrt(Math.random()) * (certa ? 0.4 : 3);
          launch({
            dim,
            pos: { x: m.x + Math.cos(a) * r - 1, y: c.y + 11, z: m.z + Math.sin(a) * r - 1 },
            vel: { x: 0.1, y: -1.1, z: 0.1 },
            owner: p,
            ttl: 20,
            radius: 0.6,
            particle: "",
            hits: "inimigos",
            onHit: (pos, alvo) => {
              if (alvo) dealDamage(alvo, alvo.id === mirado?.id ? d * CHUVA.noMirado : d, p, "magic", "distancia");
              fx(dim, "fendas:burst", pos, { color: VENTO, count: 5, speed: 3, size: 0.07 });
              if (j === 0) sound(dim, "random.bowhit", pos, 0.5, 1.3);
            },
          });
        }
      });
    depois(p, 44, () => vfx(dim, "onda", up(chao(dim, c), 0.06), { x: 0, y: 0, z: 1 }, { tam: 0.9 }));
    return true;
  },
});
function dir0(p: Player): Vector3 {
  const a = aimDir(p);
  return norm({ x: a.x, y: 0, z: a.z });
}
