/**
 * Espada curta e machadinha (0.13.48): cinco Cinzas cada, e as técnicas do Rei Partido e da Asa do Corvo.
 * A espada curta é precisão e posição; a machadinha, arremesso e brutalidade.
 * Clipes em art/blockbench/build_player_curtas.py e build_player_tridente.py (os ticks abaixo seguem os deles).
 */
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, Ability, potencia } from "./abilities";
import { chao, depois, em, empurra, fere, ocupa, roda, rumo } from "./golpe_util";
import { leque, salta } from "./cinzas2";
import { jorro, sequencia, tipado } from "./cinzas4";
import { PROPRIAS, SKILLS } from "../build/memory";
import { hurtHooks } from "../combat/combat";
import { playAct } from "../combat/anim";
import { faixaDaTecnica } from "../combat/rastro_largo";
import { mao } from "../combat/golpes";
import { getRT, maxSt } from "../combat/state";
import { speedTrail } from "../combat/trails";
import { getData } from "../core/data";
import { flash } from "../core/light";
import { RGBA, distXZ, enemiesNear, fx, living, norm, now, sound, sub, up } from "../core/util";
import { Vfx, vfx } from "../core/vfx";
import { raioBloco } from "../core/raio";

const ACO: RGBA = [0.85, 0.92, 0.95, 1];
const TERRA: RGBA = [0.62, 0.48, 0.34, 1];
const SANGUE: RGBA = [0.85, 0.12, 0.14, 1];
const LENHA: RGBA = [0.8, 0.6, 0.35, 1];
const FAISCA: RGBA = [1, 0.8, 0.4, 1];
const CIANO: RGBA = [0.45, 0.95, 1, 1];
const VIOLETA: RGBA = [0.65, 0.35, 1, 1];
const Z: Vector3 = { x: 0, y: 0, z: 1 };

const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (id: string) => SKILLS[id].base * potencia();
const peito = (e: Entity) => up(e.location, 1);
const lado = (d: Vector3, s: number): Vector3 => ({ x: d.z * s, y: 0, z: -d.x * s });
const frente = (o: Vector3, dir: Vector3, k: number, y = 0) => em(o, dir.x * k, y, dir.z * k);
/** chefes não são empurrados, derrubados nem atordoados */
const pesado = (e: Entity) => {
  try {
    return e.typeId === "minecraft:player" || ["fendas_boss", "fendas_miniboss", "boss"].some((f) => e.matches({ families: [f] }));
  } catch {
    return true;
  }
};
const para = (e: Entity) => {
  try {
    if (living(e)) e.clearVelocity();
  } catch {}
};
const solido = (dim: Dimension, q: Vector3) => {
  try {
    const b = dim.getBlock(q);
    return !!b && !b.isAir && !b.isLiquid && !/^(fendas:luz_|minecraft:light_block)/.test(b.typeId);
  } catch {
    return true;
  }
};
/** quanto dá para andar em `dir` até uma parede (um degrau de um bloco não é parede) */
function livre(dim: Dimension, o: Vector3, dir: Vector3, max: number) {
  try {
    const hit = raioBloco(dim, up(o, 1.4), dir, max, { includePassableBlocks: false, includeLiquidBlocks: false });
    if (!hit) return max;
    return Math.max(0, Math.hypot(hit.block.location.x + 0.5 - o.x, hit.block.location.z + 0.5 - o.z) - 1);
  } catch {
    return max;
  }
}
/** um tick de corrida rente ao chão: sobe degraus */
function corre(p: Player, dir: Vector3, forca: number) {
  const q = frente(p.location, dir, 0.8, 0.2);
  salta(p, dir, forca, solido(p.dimension, q) && !solido(p.dimension, up(q, 1)) ? 0.42 : 0.02);
}

/** inimigos ao longo do trecho a-b (mede no chão; tolera degraus) */
function naLinha(dim: Dimension, a: Vector3, b: Vector3, larg: number, dono: Player): Entity[] {
  const w = sub(b, a);
  const L = Math.hypot(w.x, w.z) || 0.001;
  const ux = w.x / L,
    uz = w.z / L;
  return enemiesNear(dim, em(a, w.x / 2, w.y / 2, w.z / 2), L / 2 + larg + 2, dono).filter((e) => {
    const v = sub(e.location, a);
    const t = v.x * ux + v.z * uz;
    return t > -0.6 && t < L + 0.8 && Math.abs(v.x * uz - v.z * ux) < larg && Math.abs(e.location.y - (a.y + (w.y * Math.max(0, Math.min(L, t))) / L)) < 2.5;
  });
}
/** o inimigo de um golpe só: o alvo (travado ou na mira) se estiver ao alcance, senão o mais perto à frente */
function escolhe(p: Player, alcance: number, cos = 0.5): Entity | undefined {
  const { dir, alvo } = rumo(p);
  const serve = (e: Entity) => distXZ(e.location, p.location) <= alcance && Math.abs(e.location.y - p.location.y) < 3;
  if (alvo && living(alvo) && serve(alvo)) return alvo;
  return leque(p, dir, alcance + 0.5, cos)
    .filter(serve)
    .sort((a, b) => distXZ(a.location, p.location) - distXZ(b.location, p.location))[0];
}

// ======================= estados que duram =======================
const tontos = new Map<string, number>(); // não atacam: inimigo -> até quando
const abertos = new Map<string, number>(); // Quebra-guarda: inimigo -> até quando sofre mais
const duelos = new Map<string, { alvo: Entity; ate: number }>(); // jogador -> rival
export const curtasTeste = { tontos, abertos, duelos };
world.afterEvents.playerLeave.subscribe((ev) => void duelos.delete(ev.playerId));

/** lentidão máxima e sem atacar; chefes ignoram */
function atordoa(e: Entity, ticks: number) {
  if (!living(e) || pesado(e)) return false;
  tontos.set(e.id, now() + ticks);
  try {
    e.addEffect("slowness", ticks, { amplifier: 9, showParticles: false });
    e.addEffect("weakness", ticks, { amplifier: 250, showParticles: false });
  } catch {}
  system.runTimeout(() => now() >= (tontos.get(e.id) ?? 0) && tontos.delete(e.id), ticks + 1);
  return true;
}

hurtHooks.push((ev) => {
  const t = now();
  const alvo = ev.hurtEntity;
  const quem = ev.damageSource.damagingEntity;
  if (alvo.typeId === "minecraft:player") {
    // o dano dos inimigos é do script, então só a fraqueza não basta para calar quem está atordoado
    if (quem && t < (tontos.get(quem.id) ?? 0)) ev.cancel = true;
    return;
  }
  if (t < (abertos.get(alvo.id) ?? 0)) ev.damage *= 1.25;
  if (quem?.typeId !== "minecraft:player") return;
  const d = duelos.get(quem.id);
  if (!d) return;
  if (t >= d.ate || !d.alvo.isValid) return void duelos.delete(quem.id);
  ev.damage *= alvo.id === d.alvo.id ? 1.2 : 0.8;
});

// ======================= Quebra-guarda =======================
def({
  id: "quebra_guarda",
  name: "Quebra-guarda",
  desc: "Acerta o pomo no rosto: o inimigo fica 1 s atordoado, sem andar nem atacar, e sofre 25% a mais por 5 s. Chefes não ficam atordoados.",
  st: 18,
  cd: 180,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("quebra_guarda");
    playAct(p, "arte_pomo");
    ocupa(p, 18);
    sound(dim, "item.trident.throw", p.location, 0.5, 1.7);
    depois(p, 6, () => {
      const { dir } = rumo(p);
      const e = escolhe(p, 3.6);
      if (!e || !fere(p, e, d, 45)) return;
      abertos.set(e.id, now() + 100);
      system.runTimeout(() => now() >= (abertos.get(e.id) ?? 0) && abertos.delete(e.id), 101);
      const rosto = frente(e.location, dir, -0.45, 1.5);
      vfx(dim, "cur_impacto", rosto, dir, { tam: 1 });
      vfx(dim, "onda_aco", rosto, dir, { tam: 0.35 });
      fx(dim, "fendas:burst", rosto, { color: FAISCA, count: 18, speed: 6, size: 0.09 });
      flash(dim, rosto, 11, 2);
      sound(dim, "random.anvil_land", e.location, 0.7, 1.7);
      sound(dim, "mob.irongolem.hit", e.location, 0.8, 1.3);
      system.run(() => para(e));
      if (atordoa(e, 20))
        // estrelas girando na cabeça enquanto durar
        for (let k = 2; k < 20; k += 3) depois(p, k, () => living(e) && fx(dim, "fendas:twinkle", roda(e.location, k * 0.55, 0.45, 2.1), { color: FAISCA, count: 1, size: 0.16, life: 0.3 }));
    });
    return true;
  },
});

// ======================= Vaivém =======================
def({
  id: "vaivem",
  name: "Vaivém",
  desc: "Atravessa uns 5 blocos cortando todos no caminho e, num giro, volta cortando de novo.",
  st: 28,
  cd: 220,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("vaivem");
    const bate = sequencia(p, "fisico");
    playAct(p, "arte_vaivem");
    ocupa(p, 28);
    depois(p, 7, () => {
      const { dir } = rumo(p);
      const a = { ...p.location };
      const comp = livre(dim, a, dir, 5.5);
      const b = chao(dim, frente(a, dir, comp));
      const passada = (de: Vector3, ate: Vector3, sentido: Vector3, rola: number) => {
        speedTrail(p, ACO, 5);
        sound(dim, "item.trident.riptide_1", p.location, 0.6, 1.5);
        for (let k = 0; k < 4; k++)
          depois(p, k, () => {
            const v = sub(ate, p.location);
            const resta = Math.hypot(v.x, v.z);
            // só enquanto o destino está à frente
            if (resta > 0.4 && v.x * sentido.x + v.z * sentido.z > 0) corre(p, norm({ x: v.x, y: 0, z: v.z }), Math.min(1.4, resta));
            else para(p);
          });
        depois(p, 4, () => para(p));
        depois(p, 1, () => {
          const meio = chao(dim, em(de, (ate.x - de.x) / 2, 0, (ate.z - de.z) / 2));
          vfx(dim, "risco_sangue", up(meio, 1.05), lado(sentido, 1), { rola: rola / 6, tam: 0.95 });
          vfx(dim, "corte_aco", up(meio, 1.05), sentido, { rola, tam: 1.15 });
          naLinha(dim, a, b, 1.7, p).forEach((e, i) => {
            if (!bate(e, d, 22)) return;
            // poucos riscos, mesmo numa multidão
            if (i < 3) vfx(dim, "fio_aco", peito(e), sentido, { rola: -rola * 2, tam: 0.8 });
            jorro(e, SANGUE, 12);
            sound(dim, "item.trident.hit", e.location, 0.8, 1.1);
          });
          for (const k of [0.25, 0.75]) fx(dim, "fendas:smoke", up(em(de, (ate.x - de.x) * k, 0, (ate.z - de.z) * k), 0.2), { color: [0.7, 0.68, 0.62, 0.5], count: 3, radius: 0.4, size: 0.35, speed: 0.3 });
        });
      };
      passada(a, b, dir, 16);
      // 11 ticks depois do primeiro: a volta, do ponto de chegada até de onde saiu
      depois(p, 11, () => passada(b, a, { x: -dir.x, y: 0, z: -dir.z }, -16));
    });
    return true;
  },
});

// ======================= Duelo =======================
def({
  id: "duelo",
  name: "Duelo",
  desc: "Marca um inimigo por 12 s: você causa 20% a mais contra ele e 20% a menos contra os outros. Se ele morrer marcado, devolve 40% da stamina.",
  st: 14,
  cd: 360,
  cast: (p) => {
    const dim = p.dimension;
    const e = escolhe(p, 16, 0.7);
    if (!e) {
      p.onScreenDisplay.setActionBar("§7Nenhum rival à vista.");
      return false;
    }
    playAct(p, "arte_duelo");
    ocupa(p, 20);
    sound(dim, "item.trident.return", p.location, 0.6, 1.6);
    depois(p, 10, () => {
      if (!living(e)) return;
      const meu = { alvo: e, ate: now() + 240 };
      duelos.set(p.id, meu);
      const { dir } = rumo(p);
      const alto = () => up(e.getHeadLocation(), 0.75);
      const marca = vfx(dim, "cur_marca", alto(), dir, { tam: 1 });
      vfx(dim, "risco_sangue", peito(e), lado(dir, 1), { rola: -30, tam: 0.6 });
      vfx(dim, "onda_sangue", up(e.location, 1), dir, { tam: 0.3 });
      fx(dim, "fendas:converge", peito(e), { color: SANGUE, radius: 1.6, life: 0.35, count: 20 });
      sound(dim, "block.bell.hit", e.location, 0.7, 1.5);
      const segue = system.runInterval(() => {
        const vivo = duelos.get(p.id) === meu && now() < meu.ate && living(e);
        try {
          if (vivo && marca?.isValid) marca.teleport(alto());
          else if (!vivo) {
            system.clearRun(segue);
            if (marca?.isValid) marca.remove();
            // morto: quem tira da lista é o aviso de morte, depois de devolver a stamina
            if (living(e) && duelos.get(p.id) === meu) duelos.delete(p.id);
          }
        } catch {
          system.clearRun(segue);
        }
      }, 1);
    });
    return true;
  },
});
world.afterEvents.entityDie.subscribe((ev) => {
  const t = now();
  for (const [id, d] of duelos) {
    if (d.alvo.id !== ev.deadEntity.id) continue;
    duelos.delete(id);
    const p = world.getAllPlayers().find((o) => o.id === id);
    if (!p || t >= d.ate) continue;
    const r = getRT(p);
    const max = maxSt(getData(p));
    r.st = Math.min(max, r.st + max * 0.4);
    fx(p.dimension, "fendas:converge", up(p.location, 1), { color: SANGUE, radius: 2.2, life: 0.4, count: 30 });
    vfx(p.dimension, "onda_sangue", up(p.location, 0.9), Z, { tam: 0.4 });
    sound(p.dimension, "random.orb", p.location, 0.8, 0.7);
  }
});

// ======================= Tesoura =======================
def({
  id: "tesoura",
  name: "Tesoura",
  desc: "Dois cortes em X à frente. Meio segundo depois o X estoura no mesmo lugar e fere de novo.",
  st: 28,
  cd: 220,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("tesoura");
    const bate = sequencia(p, "fisico", 21);
    let centro: Vector3 | undefined;
    let dir = rumo(p).dir;
    playAct(p, "arte_tesoura");
    ocupa(p, 22);
    const corta = (rola: number) => {
      vfx(dim, "corte_aco", frente(p.location, dir, 0.6, 1.1), dir, { rola, tam: 1.2 });
      sound(dim, "item.trident.throw", p.location, 0.6, 1.5);
      for (const e of leque(p, dir, 3.8, 0.35)) {
        if (!bate(e, d * 0.7, 14)) continue;
        jorro(e, SANGUE, 10);
        sound(dim, "item.trident.hit", e.location, 0.7, 1.2);
      }
    };
    depois(p, 7, () => {
      dir = rumo(p).dir;
      centro = chao(dim, frente(p.location, dir, 2.2));
      corta(45);
    });
    depois(p, 11, () => {
      corta(135);
      // o X fica no ar e estoura sozinho 10 ticks depois
      if (centro) vfx(dim, "cur_xis", up(centro, 1.15), dir, { tam: 1 });
    });
    depois(p, 21, () => {
      if (!centro) return;
      const c = centro;
      vfx(dim, "onda_sangue", up(c, 1.1), dir, { tam: 0.6 });
      fx(dim, "fendas:burst", up(c, 1.1), { color: ACO, count: 30, speed: 8, size: 0.11 });
      flash(dim, up(c, 1.1), 13, 3);
      sound(dim, "random.explode", c, 0.4, 1.7);
      sound(dim, "random.anvil_land", c, 0.5, 1.5);
      for (const e of enemiesNear(dim, c, 2.6, p)) {
        if (!bate(e, d, 28, true)) continue;
        jorro(e, SANGUE, 22);
      }
    });
    return true;
  },
});

// ======================= Última Légua =======================
def({
  id: "ultima_legua",
  name: "Última Légua",
  desc: "Corre rente ao chão até 7 blocos e estoca. Quanto menos vida o inimigo tiver, mais forte: até 60% a mais.",
  st: 30,
  cd: 240,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("ultima_legua");
    const alvo = escolhe(p, 10, 0.75);
    let dir = rumo(p).dir;
    const de = { ...p.location };
    playAct(p, "arte_legua");
    ocupa(p, 24);
    sound(dim, "mob.ravager.step", p.location, 0.8, 1.4);
    depois(p, 3, () => {
      if (alvo && living(alvo)) dir = norm({ x: alvo.location.x - p.location.x, y: 0, z: alvo.location.z - p.location.z });
      speedTrail(p, ACO, 9);
      for (let k = 0; k < 8; k++)
        depois(p, k, () => {
          let falta = 7 - distXZ(p.location, de);
          if (alvo && living(alvo)) falta = Math.min(falta, distXZ(p.location, alvo.location) - 1.8);
          // alguém no caminho também para a corrida
          if (leque(p, dir, 1.8, 0.7).length) falta = 0;
          if (falta > 0.15) corre(p, dir, Math.min(1.15, falta));
          else para(p);
          if (k % 2 === 0) fx(dim, "fendas:smoke", up(p.location, 0.15), { color: [0.66, 0.58, 0.46, 0.55], count: 4, radius: 0.35, size: 0.35, speed: 0.3 });
        });
    });
    depois(p, 12, () => {
      para(p);
      const perto = (e: Entity) => distXZ(e.location, p.location) <= 3.4 && Math.abs(e.location.y - p.location.y) < 2.5;
      const e = alvo && living(alvo) && perto(alvo) ? alvo : leque(p, dir, 3.4, 0.6).sort((a, b) => distXZ(a.location, p.location) - distXZ(b.location, p.location))[0];
      vfx(dim, "broca_aco", frente(p.location, dir, 1.3, 1.1), dir, { tam: 0.95 });
      sound(dim, "item.trident.hit", p.location, 1, 0.7);
      if (!e) return;
      const h = e.getComponent("minecraft:health");
      const falta = h ? 1 - Math.max(0, h.currentValue) / h.effectiveMax : 0;
      if (!fere(p, e, d * (1 + 0.6 * falta), 35)) return;
      const q = peito(e);
      vfx(dim, "cur_impacto", frente(q, dir, -0.4), dir, { tam: 0.9 + falta });
      vfx(dim, "risco_sangue", frente(q, dir, 1), lado(dir, 1), { tam: 0.6 + falta * 0.5 });
      jorro(e, SANGUE, 14 + Math.round(falta * 30));
      flash(dim, q, 12, 3);
      if (falta > 0.5) sound(dim, "random.explode", e.location, 0.35, 1.6);
    });
    return true;
  },
});

// ======================= a machadinha no ar =======================
const METAIS = ["madeira", "pedra", "cobre", "ferro", "ouro", "diamante", "netherite"];
/** a arma que está na mão, desenhada, girando (cravada: parada no alvo) */
function machado(p: Player, pos: Vector3, dir: Vector3, cravada = false): Entity | undefined {
  const id = mao(p)?.typeId ?? "";
  const m = id === "fendas:asa_corvo" ? "corvo" : METAIS.find((x) => id.endsWith(`_${x}`)) ?? "ferro";
  return vfx(p.dimension, `cur_machado_${m}` as Vfx, pos, dir, { rola: cravada ? 1 : 0, tam: 1 });
}
const leva = (v: Entity | undefined, q: Vector3) => {
  try {
    if (v?.isValid) v.teleport(q);
  } catch {}
};
const tira = (v: Entity | undefined) => {
  try {
    if (v?.isValid) v.remove();
  } catch {}
};
const entre = (a: Vector3, b: Vector3, k: number) => em(a, (b.x - a.x) * k, (b.y - a.y) * k, (b.z - a.z) * k);
const mira = (p: Player, dir: Vector3) => frente(p.location, dir, 0.6, 1.2);

// ======================= Arremesso de Volta =======================
def({
  id: "arremesso_volta",
  name: "Arremesso de Volta",
  desc: "Arremessa a machadinha por uns 12 blocos, ferindo quem ela atravessa. Na volta, fere de novo.",
  st: 26,
  cd: 200,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("arremesso_volta");
    const bate = sequencia(p, "fisico");
    playAct(p, "arte_arremesso");
    ocupa(p, 26);
    depois(p, 7, () => {
      const { dir, alvo } = rumo(p);
      const o = mira(p, dir);
      const comp = Math.max(2, livre(dim, p.location, dir, 12));
      // acompanha o desnível até o alvo
      const perto = alvo && living(alvo) ? distXZ(alvo.location, p.location) : 0;
      const dy = perto > 1 ? Math.max(-0.35, Math.min(0.35, (alvo!.location.y - p.location.y) / perto)) * comp : 0;
      const fim = frente(o, dir, comp, dy);
      const v = machado(p, o, dir);
      const feitos = [new Set<string>(), new Set<string>()];
      let ant = o;
      sound(dim, "item.trident.throw", o, 1, 0.7);
      for (let k = 1; k <= 13; k++)
        depois(p, k, () => {
          const volta = k > 6;
          const q = volta ? entre(fim, mira(p, dir), (k - 6) / 7) : entre(o, fim, k / 6);
          leva(v, q);
          const ja = feitos[volta ? 1 : 0];
          for (const e of naLinha(dim, up(ant, -1.2), up(q, -1.2), 1.6, p)) {
            if (ja.has(e.id)) continue;
            ja.add(e.id);
            if (!bate(e, d, 16)) continue;
            if (ja.size <= 4) vfx(dim, "fio_aco", peito(e), dir, { rola: volta ? -160 : 20, tam: 0.8 });
            jorro(e, SANGUE, 10);
            sound(dim, "item.trident.hit", e.location, 0.8, 0.8);
          }
          if (k % 2 === 0) fx(dim, "fendas:streak", q, { color: ACO, dir, radius: 1, size: 0.12, life: 0.25 });
          if (k % 3 === 0) sound(dim, "mob.enderdragon.flap", q, 0.35, 2);
          if (k === 6) vfx(dim, "onda_aco", q, dir, { tam: 0.3 });
          ant = q;
          if (k === 13) {
            tira(v);
            vfx(dim, "onda_aco", mira(p, dir), dir, { tam: 0.25 });
            sound(dim, "random.anvil_land", p.location, 0.3, 1.9);
          }
        });
    });
    return true;
  },
});

// ======================= Lenha Seca =======================
def({
  id: "lenha_seca",
  name: "Lenha Seca",
  desc: "Três golpes no mesmo inimigo. Cada um sai 40% mais forte se o anterior acertou.",
  st: 30,
  cd: 240,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("lenha_seca");
    const bate = sequencia(p, "fisico", 24);
    let alvo: Entity | undefined;
    let mult = 1;
    playAct(p, "arte_lenha");
    ocupa(p, 30);
    [7, 15, 24].forEach((quando, i) =>
      depois(p, quando, () => {
        const { dir } = rumo(p);
        const e = alvo ?? escolhe(p, 3.6);
        const alcanca = !!e && living(e) && distXZ(e.location, p.location) <= 4 && Math.abs(e.location.y - p.location.y) < 3;
        const acertou = alcanca && bate(e!, d * mult, 14 + i * 10, i === 2);
        mult = acertou ? mult * 1.4 : 1;
        vfx(dim, "corte_aco", frente(p.location, dir, 0.7, 1.2), dir, { rola: 90 + (i - 1) * 12, tam: 0.9 + i * 0.25 });
        if (!acertou) return;
        alvo = e;
        const q = peito(e!);
        fx(dim, "fendas:shards", q, { color: LENHA, count: 10 + i * 10, speed: 4 + i * 2, size: 0.11 + i * 0.03 });
        jorro(e!, SANGUE, 8 + i * 8);
        sound(dim, "dig.wood", e!.location, 1, 0.8 - i * 0.15);
        sound(dim, "mob.irongolem.hit", e!.location, 0.6 + i * 0.2, 1.1 - i * 0.2);
        if (i < 2) return;
        vfx(dim, "cur_impacto", frente(q, dir, -0.4), dir, { tam: 1.2 });
        vfx(dim, "onda_terra", up(chao(dim, e!.location), 0.06), dir, { tam: 0.8 });
        vfx(dim, "picos_terra", chao(dim, e!.location), dir, { tam: 0.45 });
        flash(dim, q, 12, 3);
        sound(dim, "mace.smash_ground", e!.location, 0.8, 0.9);
      }),
    );
    return true;
  },
});

// ======================= Rasteira =======================
def({
  id: "rasteira",
  name: "Rasteira",
  desc: "Puxa as pernas de até 3 inimigos à frente: caídos, ficam 1,5 s sem andar nem atacar. Chefes não caem, só perdem postura.",
  st: 24,
  cd: 220,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("rasteira");
    playAct(p, "arte_rasteira");
    ocupa(p, 20);
    depois(p, 8, () => {
      const { dir } = rumo(p);
      const q = chao(dim, frente(p.location, dir, 1.4));
      faixaDaTecnica(p, "arte_rasteira") || vfx(dim, "corte_aco", up(q, 0.35), dir, { rola: 4, tam: 1.35 });
      vfx(dim, "onda_terra", up(q, 0.06), dir, { tam: 0.9 });
      fx(dim, "fendas:shards", up(q, 0.2), { color: TERRA, count: 20, speed: 6, size: 0.13, radius: 0.8 });
      sound(dim, "dig.gravel", q, 1, 0.7);
      sound(dim, "item.trident.throw", p.location, 0.7, 0.8);
      const L = leque(p, dir, 3.8, 0.25)
        .sort((a, b) => distXZ(a.location, p.location) - distXZ(b.location, p.location))
        .slice(0, 3);
      for (const e of L) {
        if (!fere(p, e, d, pesado(e) ? 50 : 15)) continue;
        vfx(dim, "cur_impacto", up(e.location, 0.3), dir, { tam: 0.55 });
        if (pesado(e)) continue;
        atordoa(e, 30);
        // um tranco que tira os pés do chão, e a poeira de quando ele cai
        system.run(() => living(e) && (para(e), empurra(e, Z, 0, 0.22)));
        depois(p, 7, () => {
          if (!living(e)) return;
          para(e);
          fx(dim, "fendas:smoke", up(e.location, 0.2), { color: [0.66, 0.56, 0.42, 0.6], count: 5, radius: 0.6, size: 0.45, speed: 0.4 });
          sound(dim, "dig.gravel", e.location, 0.8, 0.6);
        });
      }
    });
    return true;
  },
});

// ======================= Ricochete =======================
def({
  id: "ricochete",
  name: "Ricochete",
  desc: "Arremessa a machadinha, que salta entre até 4 inimigos próximos e volta para a mão.",
  st: 26,
  cd: 200,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("ricochete");
    playAct(p, "arte_ricochete");
    ocupa(p, 20);
    depois(p, 7, () => {
      const { dir } = rumo(p);
      let pos = mira(p, dir);
      const v = machado(p, pos, dir);
      const foram = new Set<string>();
      sound(dim, "item.trident.throw", pos, 1, 0.9);
      /** leva a machadinha até `ate()` e chama `fim` */
      const voo = (ate: () => Vector3, fim: () => void) => {
        const de = pos;
        const a = ate();
        const n = Math.max(1, Math.min(5, Math.ceil(Math.hypot(a.x - de.x, a.y - de.y, a.z - de.z) / 2.6)));
        for (let k = 1; k <= n; k++)
          depois(p, k, () => {
            pos = entre(de, ate(), k / n);
            leva(v, pos);
            fx(dim, "fendas:streak", pos, { color: ACO, dir: norm(sub(a, de)), radius: 1, size: 0.11, life: 0.22 });
            if (k === n) fim();
          });
      };
      const volta = () =>
        voo(
          () => mira(p, dir),
          () => {
            tira(v);
            sound(dim, "random.anvil_land", p.location, 0.3, 1.9);
          },
        );
      const salto = (e: Entity) => {
        foram.add(e.id);
        let ultimo = peito(e);
        voo(
          () => (living(e) ? (ultimo = peito(e)) : ultimo),
          () => {
            if (living(e) && fere(p, e, d, 16)) {
              vfx(dim, "cur_impacto", pos, dir, { tam: 0.55 });
              vfx(dim, "fio_aco", pos, dir, { rola: foram.size * 70 - 140, tam: 0.8 });
              jorro(e, SANGUE, 10);
              sound(dim, "random.anvil_land", pos, 0.5, 1.2 + foram.size * 0.15);
            }
            const prox =
              foram.size < 4
                ? enemiesNear(dim, ultimo, 8, p)
                    .filter((o) => !foram.has(o.id))
                    .sort((a, b) => distXZ(a.location, ultimo) - distXZ(b.location, ultimo))[0]
                : undefined;
            if (prox) salto(prox);
            else volta();
          },
        );
      };
      const primeiro = escolhe(p, 12, 0.6);
      if (primeiro) return salto(primeiro);
      const longe = frente(pos, dir, livre(dim, p.location, dir, 8));
      voo(() => longe, volta);
    });
    return true;
  },
});

// ======================= Cravada =======================
def({
  id: "cravada",
  name: "Cravada",
  desc: "Crava a machadinha no inimigo, que fica preso e sangrando. Ao arrancar, o golpe é bem maior e leva junto o sangue perdido.",
  st: 30,
  cd: 240,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("cravada");
    playAct(p, "arte_crava");
    ocupa(p, 28);
    depois(p, 7, () => {
      const e = escolhe(p, 3.8);
      if (!e) return;
      // o jogo engole acertos com menos de meio segundo: o sangue fica guardado e sai junto do arranque
      const bate = sequencia(p, "fisico", 13);
      if (!bate(e, d * 0.8, 20)) return;
      const { dir } = rumo(p);
      const onde = () => frente(e.location, dir, -0.35, 1.25);
      const v = machado(p, onde(), dir, true);
      vfx(dim, "cur_impacto", onde(), dir, { tam: 0.7 });
      jorro(e, SANGUE, 16);
      sound(dim, "item.trident.hit_ground", e.location, 1, 0.6);
      if (!pesado(e))
        try {
          e.addEffect("slowness", 13, { amplifier: 9, showParticles: false });
        } catch {}
      for (let k = 1; k < 13; k++)
        depois(p, k, () => {
          if (!living(e)) return tira(v);
          leva(v, onde());
          if (!pesado(e)) para(e);
          if (k % 3) return;
          bate(e, d * 0.2, 3);
          fx(dim, "fendas:burst", onde(), { color: SANGUE, count: 8, speed: 2.5, size: 0.09 });
          fx(dim, "fendas:shards", up(e.location, 0.3), { color: SANGUE, count: 4, speed: 1.5, size: 0.08 });
          sound(dim, "mob.zombie.woodbreak", e.location, 0.25, 1.8);
        });
      depois(p, 13, () => {
        tira(v);
        if (!living(e)) return;
        const q = onde();
        if (!bate(e, d * 1.6, 40, true)) return;
        vfx(dim, "corte_sangue", q, dir, { rola: -110, tam: 1.3 });
        vfx(dim, "jato", q, { x: -dir.x, y: 0, z: -dir.z }, { tam: 0.3 });
        vfx(dim, "onda_sangue", up(chao(dim, e.location), 0.06), dir, { tam: 0.7 });
        jorro(e, SANGUE, 34);
        flash(dim, q, 10, 3);
        sound(dim, "item.trident.return", e.location, 0.8, 0.8);
        sound(dim, "mob.irongolem.hit", e.location, 0.9, 0.7);
      });
    });
    return true;
  },
});

// ======================= Rei Partido: Coroa Inteira =======================
const propria = (id: string, name: string, desc: string, st: number, cd: number, cast: (p: Player, d: number) => void) =>
  ABILITIES.set(id, {
    id,
    name,
    desc,
    st,
    cd,
    cast: (p) => {
      cast(p, PROPRIAS[id].base * potencia());
      return true;
    },
  });

propria("coroa_inteira", "Coroa Inteira", "Dois cortes com a lâmina quebrada. No terceiro, a metade que falta aparece em luz e desce inteira, alcançando até 7 blocos.", 44, 420, (p, d) => {
  const dim = p.dimension;
  const bate = sequencia(p, "arcano", 28);
  playAct(p, "ss_partido");
  ocupa(p, 38);
  for (const [quando, rola] of [
    [8, 18],
    [16, 162],
  ])
    depois(p, quando, () => {
      const { dir } = rumo(p);
      vfx(dim, "corte_runa", frente(p.location, dir, 0.6, 1.1), dir, { rola, tam: 1.3 });
      fx(dim, "fendas:shards", frente(p.location, dir, 1.6, 1.1), { color: CIANO, count: 12, speed: 5, size: 0.1 });
      sound(dim, "random.glass", p.location, 0.5, 1.7);
      sound(dim, "item.trident.throw", p.location, 0.7, 1.2);
      for (const e of leque(p, dir, 3.8, 0.35)) {
        if (!bate(e, d * 0.35, 14)) continue;
        jorro(e, CIANO, 12);
      }
    });
  depois(p, 19, () => {
    // a lâmina que falta se junta no alto e cai com o golpe
    const { dir } = rumo(p);
    vfx(dim, "cur_fantasma", p.location, dir, { tam: 1 });
    fx(dim, "fendas:converge", up(p.location, 2.4), { color: CIANO, radius: 2.2, life: 0.4, count: 36 });
    flash(dim, up(p.location, 2.5), 13, 8);
    sound(dim, "block.amethyst_block.resonate", p.location, 1, 0.7);
  });
  depois(p, 28, () => {
    const { dir } = rumo(p);
    const fim = chao(dim, frente(p.location, dir, 6.6));
    for (const k of [2.4, 4.6, 6.8]) {
      const c = chao(dim, frente(p.location, dir, k));
      vfx(dim, "onda_runa", up(c, 0.06), dir, { tam: 0.6 + k * 0.07 });
      fx(dim, "fendas:shards", up(c, 0.3), { color: CIANO, count: 14, speed: 6, size: 0.14 });
    }
    vfx(dim, "cur_impacto", frente(p.location, dir, 3.5, 1.2), dir, { tam: 1.5 });
    flash(dim, frente(p.location, dir, 4, 1), 15, 5);
    sound(dim, "mace.heavy_smash_ground", p.location, 0.9, 1.1);
    sound(dim, "random.glass", p.location, 1, 0.6);
    for (const e of naLinha(dim, p.location, fim, 2.1, p)) {
      if (!bate(e, d, 55, true)) continue;
      jorro(e, CIANO, 28);
      system.run(() => living(e) && !pesado(e) && empurra(e, dir, 0.7, 0.35));
    }
  });
});

// ======================= Asa do Corvo: Revoada =======================
propria("corvo_volta", "Asa do Corvo", "Arremessa a machadinha, que vira um corvo de sombra: ele persegue até 5 inimigos, um de cada vez, e volta para a mão.", 40, 380, (p, d) => {
  const dim = p.dimension;
  playAct(p, "hx_revoada");
  ocupa(p, 36);
  sound(dim, "mob.phantom.swoop", p.location, 0.5, 0.7);
  depois(p, 8, () => {
    const { dir, alvo } = rumo(p);
    const o = mira(p, dir);
    const dist = (e: Entity) => (e.id === alvo?.id ? -1 : distXZ(e.location, p.location));
    const L = enemiesNear(dim, p.location, 16, p)
      .filter((e) => Math.abs(e.location.y - p.location.y) < 8)
      .sort((a, b) => dist(a) - dist(b))
      .slice(0, 5);
    const corvo = vfx(dim, "cur_corvo", o, dir, { tam: 1.25 });
    vfx(dim, "onda_trevas", o, dir, { tam: 0.35 });
    fx(dim, "fendas:shards", o, { color: VIOLETA, count: 18, speed: 5, size: 0.12 });
    sound(dim, "mob.wither.shoot", o, 0.4, 1.8);
    // 22 ticks no ar, divididos entre os trechos: a mão recebe no tick 30
    const paradas: (Entity | undefined)[] = L.length ? [...L, undefined] : [undefined, undefined];
    const longe = frente(o, dir, livre(dim, p.location, dir, 9));
    let pos = o;
    let t0 = 0;
    paradas.forEach((e, i) => {
      const t1 = Math.round(((i + 1) * 22) / paradas.length);
      const n = t1 - t0;
      const inicio = t0;
      const volta = i === paradas.length - 1;
      let de = pos;
      let ultimo = volta ? o : e ? peito(e) : longe;
      for (let k = 1; k <= n; k++)
        depois(p, inicio + k, () => {
          if (k === 1) de = pos;
          if (volta) ultimo = mira(p, dir);
          else if (e && living(e)) ultimo = peito(e);
          // voa em curva, um pouco acima da linha reta
          pos = up(entre(de, ultimo, k / n), Math.sin((k / n) * Math.PI) * 1.1);
          try {
            if (corvo?.isValid && distXZ(pos, ultimo) > 0.3) corvo.teleport(pos, { facingLocation: { x: ultimo.x, y: pos.y, z: ultimo.z } });
            else leva(corvo, pos);
          } catch {}
          if ((inicio + k) % 4 === 0) {
            vfx(dim, "cur_fio_corvo", pos, norm(sub(ultimo, de)), { rola: (inicio + k) * 7, tam: 0.7 });
            sound(dim, "mob.enderdragon.flap", pos, 0.4, 1.7);
          }
          fx(dim, "fendas:mote", pos, { color: VIOLETA, count: 3, radius: 0.35, size: 0.14, life: 0.5, speed: 0.4 });
          if (k < n) return;
          if (volta) {
            tira(corvo);
            vfx(dim, "onda_trevas", pos, dir, { tam: 0.3 });
            sound(dim, "random.anvil_land", p.location, 0.35, 1.7);
          } else if (e && living(e) && tipado(p, e, d * 1.1, "trevas", 22)) {
            vfx(dim, "corte_trevas", pos, dir, { rola: i % 2 ? 40 : -40, tam: 0.9 });
            jorro(e, VIOLETA, 18);
            flash(dim, pos, 9, 2);
            sound(dim, "mob.phantom.bite", pos, 0.8, 1.2);
            system.run(() => para(e));
          }
        });
      t0 = t1;
    });
  });
});
