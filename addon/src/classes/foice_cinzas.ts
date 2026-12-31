/**
 * Cinzas da foice (0.16.5): Lua Minguante, Hora Marcada, Espantalho, Sulco e Última Safra.
 * Contrato em docs/COMBATE_016.md. Teste: scriptevent fendas:simfoicecinzas.
 * Tudo vive só na memória; o que fica no mundo (efeitos e o espantalho) tem também um prazo na própria entidade.
 */
import { Entity, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, Ability, potencia } from "./abilities";
import { chao, depois, em, fere, ocupa, rumo } from "./golpe_util";
import { SKILLS } from "../build/memory";
import { playAct } from "../combat/anim";
import { addPostureExt, hurtHooks } from "../combat/combat";
import { podeFerir } from "../combat/pvp";
import { flash } from "../core/light";
import { danoDe, RGBA, dealDamage, distXZ, enemiesNear, fx, isEnemy, living, log, norm, now, playersNear, semEmpurrao, sound, sub, up, vidaExtra } from "../core/util";
import { apaga, vfx } from "../core/vfx";
import { MARCA, chamarizes, chaoEm, ganchosInimigo, iscas } from "../magia/seguidores";
import { raioBloco } from "../core/raio";

const LUAR: RGBA = [0.8, 0.88, 1, 1];
const AMBAR: RGBA = [1, 0.76, 0.35, 1];
const SOMBRA: RGBA = [0.5, 0.3, 0.8, 1];
const PALHA: RGBA = [0.85, 0.7, 0.38, 1];
const FRIO: RGBA = [0.6, 1, 0.92, 1];

export const LUA = { quando: [7, 20, 40], mult: [1, 1.35, 1.95], postura: [10, 14, 26], clipes: [[0, "fc_c1"], [14, "fc_c2"], [28, "fc_fin"]] as [number, string][], alcance: 4.2, folga: 5.5 };
export const HORA = {
  dura: 120,
  parte: 0.3,
  alcance: 16,
  /** quanto do teto cada material de foice deixa passar; as especiais valem o máximo */
  nivel: { madeira: 0.55, pedra: 0.65, cobre: 0.65, ferro: 0.75, ouro: 0.55, diamante: 0.9, netherite: 1 } as Record<string, number>,
};
export const ESPANTALHO = { tipo: "fendas:espantalho", dura: 100, raio: 8, vida: 30, golpe: 8 };
export const SULCO = { alcance: 8, passo: 0.9, ticks: 13, dura: 80, cada: 20, vezes: 4, meia: 0.95 };
export const SAFRA = { dura: 240, raio: 10, cura: 0.08, teto: 0.4 };

const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (id: string) => SKILLS[id].base * potencia();
const naMao = (p: Player) => p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId;
const vivo = (p: Player) => p.isValid && (p.getComponent("minecraft:health")?.currentValue ?? 0) > 0;
const peito = (e: Entity) => up(e.location, 1);
const altura = (e: Entity) => {
  try {
    return Math.max(1, Math.min(4, e.getHeadLocation().y - e.location.y + 0.4));
  } catch {
    return 2;
  }
};
const plano = (de: Vector3, ate: Vector3) => {
  const d = { x: ate.x - de.x, y: 0, z: ate.z - de.z };
  return Math.hypot(d.x, d.z) < 0.05 ? { x: 0, y: 0, z: 1 } : norm(d);
};
const nomeChefe = (e: Entity) => {
  try {
    return ["fendas_boss", "fendas_miniboss", "boss"].some((f) => e.matches({ families: [f] }));
  } catch {
    return true;
  }
};
const move = (e: Entity | undefined, pos: Vector3, dir?: Vector3) => {
  try {
    if (e?.isValid) e.teleport(pos, dir ? { rotation: { x: 0, y: (Math.atan2(-dir.x, dir.z) * 180) / Math.PI } } : undefined);
  } catch {}
};
/** o inimigo de um golpe só: o alvo (travado ou na mira) se estiver ao alcance, senão o mais perto à frente */
function escolhe(p: Player, alcance: number, cos: number): Entity | undefined {
  const { dir, alvo } = rumo(p);
  const serve = (e: Entity) => living(e) && distXZ(e.location, p.location) <= alcance && Math.abs(e.location.y - p.location.y) < 3;
  if (alvo && serve(alvo)) return alvo;
  return enemiesNear(p.dimension, p.location, alcance + 0.5, p)
    .filter((e) => {
      const v = sub(e.location, p.location), l = Math.hypot(v.x, v.z);
      return serve(e) && (l < 1 || (v.x * dir.x + v.z * dir.z) / l > cos);
    })
    .sort((a, b) => distXZ(a.location, p.location) - distXZ(b.location, p.location))[0];
}
const nada = (p: Player, texto: string) => (p.onScreenDisplay.setActionBar(texto), false);

// ======================= Lua Minguante =======================
function corteDaLua(p: Player, e: Entity, i: number) {
  const dir = plano(p.location, e.location);
  const h = altura(e);
  // o desenho fica na face do alvo virada para quem corta
  const q = em(e.location, -dir.x * 0.55, h * 0.52, -dir.z * 0.55);
  vfx(p.dimension, `fz_lua${i + 1}` as "fz_lua1", q, dir, { rola: [-24, 28, -8][i], tam: [1.05, 0.95, 1][i] });
  vfx(p.dimension, `fz_fase${i + 1}` as "fz_fase1", up(e.location, h + 0.75), dir, { tam: 1 });
  sound(p.dimension, "item.trident.throw", q, 0.7, [0.8, 1, 1.25][i]);
  sound(p.dimension, "item.trident.hit", q, 0.8, [1, 0.85, 0.65][i]);
  fx(p.dimension, "fendas:shards", q, { color: LUAR, count: 6 + i * 4, speed: 4, size: 0.08 });
  flash(p.dimension, q, 9 + i * 2, 3);
  if (i === 2) sound(p.dimension, "block.bell.hit", q, 0.6, 1.4);
}

def({
  id: "lua_minguante",
  name: "Lua Minguante",
  desc: "Três cortes no mesmo inimigo, cada um mais fechado e mais forte. O último dói muito mais. Não acerta os outros.",
  st: 36,
  cd: 280,
  cast: (p) => {
    const e = escolhe(p, LUA.alcance, 0.5);
    if (!e) return nada(p, "§7Nenhum inimigo ao alcance.");
    const d = dano("lua_minguante");
    const arma = naMao(p);
    const segue = () => vivo(p) && naMao(p) === arma;
    ocupa(p, 52);
    for (const [t, clipe] of LUA.clipes) {
      if (!t) playAct(p, clipe);
      else depois(p, t, () => segue() && living(e) && playAct(p, clipe));
    }
    LUA.quando.forEach((t, i) =>
      depois(p, t, () => {
        if (!segue() || !living(e) || e.dimension.id !== p.dimension.id || distXZ(e.location, p.location) > LUA.folga) return;
        corteDaLua(p, e, i);
        if (!fere(p, e, d * LUA.mult[i], LUA.postura[i])) return;
        // sem tranco: os três têm de achar o mesmo alvo ao alcance
        semEmpurrao(e);
      })
    );
    return true;
  },
});

// ======================= Hora Marcada =======================
interface Marca {
  dono: Player;
  alvo: Entity;
  dim: string;
  idade: number;
  soma: number;
  teto: number;
  run: number;
  ent?: Entity;
  foice?: Entity;
}
const marcas = new Map<string, Marca>();

export function tetoDaHora(item: string | undefined, forca: number) {
  const m = /_(madeira|pedra|cobre|ferro|ouro|diamante|netherite)$/.exec(item ?? "");
  return SKILLS.hora_marcada.base * forca * (m ? HORA.nivel[m[1]] : 1);
}
const acimaDe = (e: Entity) => up(e.location, altura(e) + 0.95);

function soltaHora(id: string, motivo: string) {
  const m = marcas.get(id);
  if (!m) return;
  marcas.delete(id);
  system.clearRun(m.run);
  apaga(m.ent);
  apaga(m.foice);
  foiceCinzasTeste.soltas.push(motivo);
}

/** o fim da marca: a soma volta de uma vez. A marca sai da lista antes, e por isso o próprio golpe não se soma */
function cai(id: string) {
  const m = marcas.get(id);
  if (!m) return;
  marcas.delete(id);
  system.clearRun(m.run);
  apaga(m.ent);
  const { alvo: e, dono: p } = m;
  const d = Math.min(m.teto, m.soma * HORA.parte);
  const dir = plano(p.location, e.location);
  const q = { ...e.location };
  const dim = e.dimension;
  foiceCinzasTeste.quedas.push({ alvo: id, soma: m.soma, dano: d, teto: m.teto });
  vfx(dim, "fz_hora_onda", up(q, 0.08), dir, { tam: d > 0 ? 0.45 : 0.3 });
  sound(dim, "block.bell.hit", q, 1.6, 0.5);
  if (d <= 0) {
    sound(dim, "random.fizz", q, 0.4, 0.6);
    return;
  }
  vfx(dim, "fz_hora_rasgo", em(q, -dir.x * 0.6, altura(e) * 0.55, -dir.z * 0.6), dir, { tam: 1.15 });
  sound(dim, "item.trident.thunder", q, 0.6, 0.7);
  sound(dim, "random.anvil_land", q, 0.6, 0.5);
  flash(dim, up(q, 1.2), 14, 6);
  fx(dim, "fendas:shards", up(q, 0.6), { color: SOMBRA, count: 26, speed: 6, size: 0.14 });
  fx(dim, "fendas:burst", up(q, 1), { color: AMBAR, count: 14, speed: 5, size: 0.1 });
  // o jogo ignora um golpe menor que o anterior dentro de meio segundo: se o grupo acabou de bater, tenta de novo
  const entrega = (vez: number) => {
    if (!living(e) || !p.isValid) return;
    if (dealDamage(e, d, p, "magic")) {
      addPostureExt(e, 20);
      semEmpurrao(e);
    } else if (vez < 3) system.runTimeout(() => entrega(vez + 1), 11);
  };
  entrega(0);
}

function passoDaHora(id: string) {
  const m = marcas.get(id);
  if (!m) return;
  try {
    const { dono: p, alvo: e } = m;
    if (!p.isValid) return soltaHora(id, "dono saiu");
    if (!vivo(p)) return soltaHora(id, "dono morreu");
    if (!living(e)) return soltaHora(id, "alvo morreu");
    if (p.dimension.id !== m.dim || e.dimension.id !== m.dim) return soltaHora(id, "dimensao");
    m.idade++;
    const dir = plano(p.location, e.location);
    if (m.idade % 2 === 0) move(m.ent, acimaDe(e), dir);
    move(m.foice, e.location, dir);
    const resta = HORA.dura - m.idade;
    // uma batida de relógio por segundo; no último, duas vezes mais depressa
    if (resta > 0 && (m.idade % 20 === 0 || (resta < 20 && m.idade % 5 === 0))) {
      sound(e.dimension, "note.hat", e.location, resta < 20 ? 0.9 : 0.6, resta < 20 ? 1.5 : 0.8);
      if (m.idade % 20 === 0) sound(e.dimension, "block.bell.hit", e.location, 0.25, 1.9);
    }
    if (resta === 14) {
      m.foice = vfx(e.dimension, "fz_sombra_foice", e.location, dir, { tam: Math.max(0.9, Math.min(1.8, altura(e) / 1.7)) });
      sound(e.dimension, "item.trident.return", e.location, 0.9, 0.5);
    }
    if (resta <= 0) cai(id);
  } catch (err) {
    log("hora marcada falhou", String(err));
    soltaHora(id, "erro");
  }
}

def({
  id: "hora_marcada",
  name: "Hora Marcada",
  desc: "Marca um inimigo por 6 s. No fim, uma foice de sombra desce e devolve parte de todo o dano que o grupo causou nele, até um limite da sua arma.",
  st: 30,
  cd: 600,
  cast: (p) => {
    const e = escolhe(p, HORA.alcance, 0.7);
    if (!e) return nada(p, "§7Nenhum inimigo à vista.");
    if (marcas.has(e.id)) return nada(p, "§7A hora dele já está marcada.");
    const teto = tetoDaHora(naMao(p), potencia());
    playAct(p, "fc_hora");
    ocupa(p, 16);
    sound(p.dimension, "item.trident.return", p.location, 0.5, 1.4);
    depois(p, 8, () => {
      if (!living(e) || marcas.has(e.id) || !vivo(p) || e.dimension.id !== p.dimension.id) return;
      const dim = e.dimension;
      const dir = plano(p.location, e.location);
      const m: Marca = { dono: p, alvo: e, dim: dim.id, idade: 0, soma: 0, teto, run: 0 };
      marcas.set(e.id, m);
      m.ent = vfx(dim, "fz_hora_marca", acimaDe(e), dir, { tam: 1 });
      vfx(dim, "fz_hora_sela", up(e.location, 0.08), dir, { tam: 1 });
      sound(dim, "block.bell.hit", e.location, 1.2, 0.7);
      sound(dim, "mob.elderguardian.curse", e.location, 0.25, 1.7);
      fx(dim, "fendas:converge", acimaDe(e), { color: AMBAR, radius: 1.4, life: 0.35, count: 16 });
      m.run = system.runInterval(() => passoDaHora(e.id), 1);
    });
    return true;
  },
});

world.afterEvents.entityHurt.subscribe((ev) => {
  const m = marcas.get(ev.hurtEntity.id);
  const q = ev.damageSource.damagingEntity;
  if (!m || q?.typeId !== "minecraft:player" || m.idade >= HORA.dura) return;
  // num mundo com PvP, quem pode ferir o dono da marca não é aliado dele
  if (q.id !== m.dono.id && podeFerir(m.dono, q)) return;
  m.soma += danoDe(ev) * vidaExtra(ev.hurtEntity);
});

// ======================= Espantalho =======================
interface Espantalho {
  ent: Entity;
  dim: string;
  dono: string;
  idade: number;
  run: number;
  /** inimigo atraído -> distância na última olhada e quantas vezes não chegou mais perto */
  chama: Map<string, { e: Entity; d: number; t: number; parado: number }>;
}
const espantalhos = new Map<string, Espantalho>();
/** estes não vêm: o creeper explodiria onde o espantalho está, os outros não são "comuns" */
const NAO_VEM = new Set(["minecraft:creeper", "minecraft:enderman", "minecraft:zombie_pigman", "minecraft:ender_dragon", "minecraft:wither", "minecraft:warden", "minecraft:elder_guardian"]);
export function atraivel(e: Entity): boolean {
  try {
    if (!isEnemy(e) || !living(e) || NAO_VEM.has(e.typeId) || nomeChefe(e)) return false;
    if (e.hasTag("fendas_miniboss")) return false;
    // corpo de monstro do jogo (a Sentinela de Pedra é um husk): quem o move é o jogo, vem como qualquer outro.
    // Já o corpo próprio com luta própria não larga o jogador
    return e.typeId.startsWith("minecraft:") || !e.getDynamicProperty("fendas:kind") || !!ganchosInimigo.mira?.(e);
  } catch {
    return false;
  }
}

function soltaEspantalho(dono: string, motivo: string) {
  const s = espantalhos.get(dono);
  if (!s) return;
  espantalhos.delete(dono);
  system.clearRun(s.run);
  iscas.delete(s.ent.id);
  for (const [id, c] of chamarizes) if (c.id === s.ent.id) chamarizes.delete(id);
  try {
    if (s.ent.isValid) {
      const q = { ...s.ent.location };
      vfx(s.ent.dimension, "fz_palha", up(q, 1), { x: 0, y: 0, z: 1 }, { tam: 1 });
      sound(s.ent.dimension, "block.hay.break", q, 1.2, 0.8);
      fx(s.ent.dimension, "fendas:shards", up(q, 1), { color: PALHA, count: 22, speed: 3.5, size: 0.11 });
      s.ent.remove();
    }
  } catch {}
  foiceCinzasTeste.soltas.push(motivo);
}

/** um arranhão em nome do espantalho: quem apanha vira-se contra ele (behavior.hurt_by_target). A vida volta na hora */
function provoca(s: Espantalho, e: Entity) {
  try {
    const h = e.getComponent("minecraft:health");
    const v = h?.currentValue ?? 0;
    if (!h || v <= 3) return;
    if (dealDamage(e, 2, s.ent, "entityAttack", undefined, true)) h.setCurrentValue(v);
    semEmpurrao(e);
  } catch (err) {
    log("espantalho não provocou", String(err));
  }
}

function passoDoEspantalho(dono: string) {
  const s = espantalhos.get(dono);
  if (!s) return;
  try {
    const p = world.getAllPlayers().find((o) => o.id === dono);
    if (!p) return soltaEspantalho(dono, "dono saiu");
    if (!vivo(p)) return soltaEspantalho(dono, "dono morreu");
    if (p.dimension.id !== s.dim) return soltaEspantalho(dono, "dimensao");
    if (!living(s.ent)) return soltaEspantalho(dono, "quebrado");
    s.idade += 2;
    if (s.idade >= ESPANTALHO.dura) return soltaEspantalho(dono, "tempo");
    const dim = s.ent.dimension;
    const c = s.ent.location;
    if (s.idade % 20 === 2) {
      vfx(dim, "fz_chamado", up(c, 0.1), { x: 0, y: 0, z: 1 }, { tam: 1 });
      sound(dim, "mob.parrot.imitate.witch", c, 0.35, 0.6);
    }
    for (const e of dim.getEntities({ location: c, maxDistance: ESPANTALHO.raio })) {
      if (e.id === s.ent.id || !atraivel(e)) continue;
      chamarizes.set(e.id, s.ent);
      const d = distXZ(e.location, c);
      let q = s.chama.get(e.id);
      if (!q) {
        s.chama.set(e.id, (q = { e, d, t: s.idade, parado: 0 }));
        provoca(s, e);
      } else if (s.idade - q.t >= 16) {
        if (d > 2.2 && d > q.d - 0.5) {
          q.parado++;
          provoca(s, e);
        }
        q.d = d;
        q.t = s.idade;
      }
      // quem não largou o jogador é chamado pelo passo: um puxão leve, só em criatura e só no chão
      if (q.parado && d > 1.8 && e.isOnGround) {
        const v = plano(e.location, c);
        e.applyImpulse({ x: v.x * 0.12, y: 0, z: v.z * 0.12 });
      }
    }
  } catch (err) {
    log("espantalho falhou", String(err));
    soltaEspantalho(dono, "erro");
  }
}

def({
  id: "espantalho",
  name: "Espantalho",
  desc: "Crava um espantalho por 5 s. Os inimigos comuns por perto vão atrás dele. Ele pode ser quebrado. Chefes não ligam.",
  st: 26,
  cd: 700,
  cast: (p) => {
    const { dir } = rumo(p);
    playAct(p, "fc_finca");
    ocupa(p, 18);
    depois(p, 9, () => {
      if (!vivo(p)) return;
      const dim = p.dimension;
      // o mais longe possível até 3 blocos, sem atravessar parede nem passar de beirada
      let q: Vector3 = { ...p.location };
      for (let k = 0.5; k <= 3; k += 0.5) {
        const c = em(p.location, dir.x * k, 0, dir.z * k);
        const y = chaoEm(dim, c.x, p.location.y, c.z);
        if (y === undefined || Math.abs(y - p.location.y) > 1.2) break;
        q = { x: c.x, y, z: c.z };
      }
      soltaEspantalho(p.id, "outro");
      let ent: Entity;
      try {
        ent = dim.spawnEntity(ESPANTALHO.tipo as any, q, { initialRotation: (Math.atan2(dir.x, -dir.z) * 180) / Math.PI, initialPersistence: false });
        ent.addTag(MARCA);
      } catch (err) {
        log("espantalho não nasceu", String(err));
        return;
      }
      const s: Espantalho = { ent, dim: dim.id, dono: p.id, idade: 0, run: 0, chama: new Map() };
      espantalhos.set(p.id, s);
      iscas.set(ent.id, ent);
      vfx(dim, "onda_terra", up(q, 0.06), dir, { tam: 0.3 });
      sound(dim, "dig.gravel", q, 1, 0.7);
      sound(dim, "block.hay.place", q, 1, 0.7);
      fx(dim, "fendas:shards", up(q, 0.3), { color: PALHA, count: 14, speed: 2.5, size: 0.09 });
      s.run = system.runInterval(() => passoDoEspantalho(p.id), 2);
    });
    return true;
  },
});

// só quem é inimigo fere o espantalho; jogador, queda e fogo não contam
hurtHooks.push((ev) => {
  if (ev.hurtEntity.typeId !== ESPANTALHO.tipo) return;
  const q = ev.damageSource.damagingEntity;
  if (!q || q.typeId === "minecraft:player") return void (ev.cancel = true);
  ev.damage = Math.min(ev.damage, ESPANTALHO.golpe);
});
// sobra de um servidor que caiu: ninguém o conhece mais
world.afterEvents.entityLoad.subscribe(({ entity }) => {
  try {
    if (entity.typeId === ESPANTALHO.tipo && ![...espantalhos.values()].some((s) => s.ent.id === entity.id)) entity.remove();
  } catch {}
});

// ======================= Sulco =======================
interface Sulco {
  dono: Player;
  dim: string;
  idade: number;
  run: number;
  trechos: Vector3[];
  desenhos: (Entity | undefined)[];
  correndo: boolean;
  dir: Vector3;
  de: Vector3;
  dano: number;
  /** inimigo -> quando apanhou e quantas vezes */
  levou: Map<string, { t: number; n: number }>;
}
const sulcos = new Map<string, Sulco>();

function soltaSulco(id: string, motivo: string) {
  const s = sulcos.get(id);
  if (!s) return;
  sulcos.delete(id);
  system.clearRun(s.run);
  s.desenhos.forEach(apaga);
  foiceCinzasTeste.soltas.push(motivo);
}

/** parede à frente (um degrau de um bloco não conta) ou beirada: aqui a corrida para */
function acaba(p: Player, dir: Vector3, olha: number): boolean {
  const dim = p.dimension;
  const l = p.location;
  try {
    const bate = (alto: number) => !!raioBloco(dim, up(l, alto), dir, olha, { includePassableBlocks: false, includeLiquidBlocks: false });
    if (bate(1.45)) return true;
    for (const k of [olha * 0.55, olha]) {
      const y = chaoEm(dim, l.x + dir.x * k, l.y, l.z + dir.z * k);
      if (y === undefined || y < l.y - 1.25 || y > l.y + 1.25) return true;
    }
    return false;
  } catch {
    return true; // pedaço do mundo não carregado
  }
}

function trecho(s: Sulco, q: Vector3) {
  const c = chao(s.dono.dimension, q);
  s.trechos.push(c);
  s.desenhos.push(vfx(s.dono.dimension, "fz_sulco", up(c, 0.03), s.dir, { tam: 1 }));
  fx(s.dono.dimension, "fendas:shards", up(c, 0.15), { color: FRIO, count: 3, speed: 2.5, size: 0.07 });
}

function passoDoSulco(id: string) {
  const s = sulcos.get(id);
  if (!s) return;
  try {
    const p = s.dono;
    if (!p.isValid) return soltaSulco(id, "dono saiu");
    if (!vivo(p)) return soltaSulco(id, "dono morreu");
    if (p.dimension.id !== s.dim) return soltaSulco(id, "dimensao");
    s.idade++;
    if (s.correndo) {
      const andou = distXZ(p.location, s.de);
      const resta = SULCO.alcance - andou;
      const passo = Math.min(SULCO.passo, resta);
      // olha um passo e meio adiante: o embalo não pode levar para fora da beirada
      if (s.idade > SULCO.ticks || resta <= 0.2 || acaba(p, s.dir, passo + 0.6)) {
        s.correndo = false;
        try {
          p.clearVelocity();
        } catch {}
        trecho(s, p.location);
        vfx(p.dimension, "fz_sulco_fim", em(p.location, s.dir.x * 0.8, 0.9, s.dir.z * 0.8), s.dir, { tam: 1 });
        sound(p.dimension, "item.trident.throw", p.location, 0.8, 0.8);
      } else {
        const frente = em(p.location, s.dir.x * 0.8, 0.2, s.dir.z * 0.8);
        const degrau = !!raioBloco(p.dimension, up(p.location, 0.4), s.dir, 1, { includePassableBlocks: false, includeLiquidBlocks: false });
        p.clearVelocity();
        p.applyImpulse({ x: s.dir.x * passo, y: degrau ? 0.42 : 0.02, z: s.dir.z * passo });
        if (s.idade % 2 === 0) sound(p.dimension, "dig.stone", frente, 0.6, 0.6);
        const ult = s.trechos[s.trechos.length - 1];
        if (!ult || distXZ(p.location, ult) >= 0.9) trecho(s, p.location);
      }
    }
    if (s.idade >= SULCO.dura) return soltaSulco(id, "tempo");
    if (s.idade % 2 || !s.trechos.length) return;
    const meio = s.trechos[s.trechos.length >> 1];
    for (const e of enemiesNear(p.dimension, meio, SULCO.alcance + 2, p)) {
      const q = s.levou.get(e.id) ?? { t: -SULCO.cada, n: 0 };
      if (q.n >= SULCO.vezes || s.idade - q.t < SULCO.cada || !living(e)) continue;
      if (!s.trechos.some((c) => distXZ(c, e.location) <= SULCO.meia && Math.abs(c.y - e.location.y) < 1.2)) continue;
      if (!dealDamage(e, s.dano, p, "magic", undefined, true)) continue;
      semEmpurrao(e);
      s.levou.set(e.id, { t: s.idade, n: q.n + 1 });
      fx(p.dimension, "fendas:burst", up(e.location, 0.2), { color: FRIO, count: 6, speed: 2.5, size: 0.08 });
    }
  } catch (err) {
    log("sulco falhou", String(err));
    soltaSulco(id, "erro");
  }
}

def({
  id: "sulco",
  name: "Sulco",
  desc: "Corre até 8 blocos arrastando a lâmina. O corte fica aberto no chão por 4 s e fere quem pisar. Para na parede e na beirada.",
  st: 30,
  cd: 300,
  cast: (p) => {
    const { dir } = rumo(p);
    const d = dano("sulco");
    playAct(p, "fc_sulco");
    ocupa(p, 22);
    sound(p.dimension, "item.trident.riptide_1", p.location, 0.4, 0.7);
    depois(p, 4, () => {
      if (!vivo(p)) return;
      soltaSulco(p.id, "outro");
      const s: Sulco = { dono: p, dim: p.dimension.id, idade: 0, run: 0, trechos: [], desenhos: [], correndo: true, dir, de: { ...p.location }, dano: d, levou: new Map() };
      sulcos.set(p.id, s);
      trecho(s, p.location);
      s.run = system.runInterval(() => passoDoSulco(p.id), 1);
    });
    return true;
  },
});

// ======================= Última Safra =======================
interface Safra {
  dono: Player;
  dim: string;
  idade: number;
  run: number;
  ent?: Entity;
  /** vida já devolvida a cada um */
  curado: Map<string, number>;
}
const safras = new Map<string, Safra>();

function soltaSafra(id: string, motivo: string) {
  const s = safras.get(id);
  if (!s) return;
  safras.delete(id);
  system.clearRun(s.run);
  apaga(s.ent);
  foiceCinzasTeste.soltas.push(motivo);
}

function passoDaSafra(id: string) {
  const s = safras.get(id);
  if (!s) return;
  try {
    const p = s.dono;
    if (!p.isValid) return soltaSafra(id, "dono saiu");
    if (!vivo(p)) return soltaSafra(id, "dono morreu");
    if (p.dimension.id !== s.dim) return soltaSafra(id, "dimensao");
    s.idade += 2;
    if (s.idade >= SAFRA.dura) {
      sound(p.dimension, "block.bell.hit", p.location, 0.4, 0.8);
      return soltaSafra(id, "tempo");
    }
    move(s.ent, up(p.location, 0.05));
  } catch (err) {
    log("última safra falhou", String(err));
    soltaSafra(id, "erro");
  }
}

def({
  id: "ultima_safra",
  name: "Última Safra",
  desc: "Por 12 s, cada inimigo que morre a até 10 blocos devolve um pouco de vida a você e aos aliados por perto, até um limite.",
  st: 22,
  cd: 900,
  cast: (p) => {
    playAct(p, "fc_safra");
    ocupa(p, 20);
    depois(p, 10, () => {
      if (!vivo(p)) return;
      const dim = p.dimension;
      soltaSafra(p.id, "outro");
      const s: Safra = { dono: p, dim: dim.id, idade: 0, run: 0, curado: new Map() };
      safras.set(p.id, s);
      s.ent = vfx(dim, "fz_safra_aura", up(p.location, 0.05), { x: 0, y: 0, z: 1 }, { tam: 1 });
      vfx(dim, "fz_safra_onda", up(p.location, 0.08), { x: 0, y: 0, z: 1 }, { tam: 0.35 });
      sound(dim, "block.bell.hit", p.location, 1, 0.6);
      sound(dim, "block.sweet_berry_bush.pick", p.location, 1, 0.6);
      flash(dim, up(p.location, 1.4), 11, 6);
      s.run = system.runInterval(() => passoDaSafra(p.id), 2);
    });
    return true;
  },
});

/** só monstro conta: animal, boneco de treino, jogador e o espantalho não */
function colheita(e: Entity) {
  try {
    if (e.typeId === "minecraft:player" || e.typeId === ESPANTALHO.tipo) return false;
    return e.hasTag("fendas_inimigo") || e.matches({ families: ["monster"] });
  } catch {
    return false;
  }
}
function colhe(morto: Entity) {
  if (!safras.size || !colheita(morto)) return;
  const q = { ...morto.location };
  const dim = morto.dimension;
  for (const s of safras.values()) {
    const p = s.dono;
    if (!vivo(p) || p.dimension.id !== dim.id || distXZ(q, p.location) > SAFRA.raio || Math.abs(q.y - p.location.y) > 6) continue;
    vfx(dim, "fz_colhida", up(q, 0.1), plano(p.location, q), { tam: 1 });
    sound(dim, "random.orb", q, 0.5, 0.5);
    for (const a of playersNear(dim, p.location, SAFRA.raio)) {
      if (!vivo(a) || (a.id !== p.id && podeFerir(p, a))) continue;
      const h = a.getComponent("minecraft:health")!;
      const ja = s.curado.get(a.id) ?? 0;
      const quanto = Math.min(SAFRA.cura * h.effectiveMax, SAFRA.teto * h.effectiveMax - ja, h.effectiveMax - h.currentValue);
      if (quanto <= 0) continue;
      h.setCurrentValue(h.currentValue + quanto);
      s.curado.set(a.id, ja + quanto);
      // o que foi colhido volta pelo ar até quem precisa
      for (let k = 1; k <= 8; k++)
        system.runTimeout(() => {
          if (!a.isValid) return;
          const v = sub(up(a.location, 1), up(q, 0.8)), f = k / 8;
          fx(dim, "fendas:mote", em(up(q, 0.8), v.x * f, v.y * f + Math.sin(f * Math.PI) * 0.8, v.z * f), { color: AMBAR, count: 2, speed: 0.3, size: 0.14, life: 0.3 });
        }, k);
      system.runTimeout(() => a.isValid && void vfx(dim, "fz_cura", up(a.location, 0.1), { x: 0, y: 0, z: 1 }, { tam: 1 }), 9);
    }
  }
}

// ======================= fim de tudo =======================
export const foiceCinzasTeste = {
  marcas,
  espantalhos,
  sulcos,
  safras,
  soltas: [] as string[],
  quedas: [] as { alvo: string; soma: number; dano: number; teto: number }[],
};
function larga(dono: string, motivo: string) {
  for (const [id, m] of marcas) if (m.dono.id === dono) soltaHora(id, motivo);
  soltaEspantalho(dono, motivo);
  soltaSulco(dono, motivo);
  soltaSafra(dono, motivo);
}
world.afterEvents.entityDie.subscribe(({ deadEntity }) => {
  try {
    const id = deadEntity.id;
    if (deadEntity.typeId === "minecraft:player") return larga(id, "dono morreu");
    if (marcas.has(id)) soltaHora(id, "alvo morreu");
    for (const [dono, s] of espantalhos) if (s.ent.id === id) soltaEspantalho(dono, "quebrado");
    chamarizes.delete(id);
    colhe(deadEntity);
  } catch (err) {
    log("cinzas da foice: morte", String(err));
  }
});
world.afterEvents.playerLeave.subscribe((ev) => larga(ev.playerId, "dono saiu"));
world.afterEvents.playerDimensionChange.subscribe((ev) => larga(ev.player.id, "dimensao"));
