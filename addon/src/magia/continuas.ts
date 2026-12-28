/**
 * Magias contínuas de elemento: saem enquanto houver mana, seguem a mira e param ao usar de novo, com golpe ou esquiva.
 * O dano vem a cada 12 ticks: até o décimo o jogo descarta um golpe igual ao anterior.
 */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, Ability, afterSpell, enemiesAlong, eyeRay, overchargeMult, potencia, rayReach } from "../classes/abilities";
import { aimDir, lockTarget } from "../combat/lockon";
import { JORRO, camada } from "../core/camadas";
import { getCameraMode } from "../core/camera";
import { flash, lightAt } from "../core/light";
import type { Vfx } from "../core/vfx";
import { add, alive, dealDamage, enemiesNear, living, mul, norm, now, playersNear, sound, sub, up } from "../core/util";
import { getRT, maxMp, total } from "../combat/state";
import { PVP, podeFerir } from "../combat/pvp";
import { getData } from "../core/data";
import { ajusteDe } from "./ajustes";
import { conjurandoQual, encerraSustentada, sustenta, sustentando } from "./conjuracao";
import { Feixe, marca, solta } from "./duelo";
import { aponta, inclina, liga, move, solto, tira, yawDe } from "./efeitos";
import { congela, retira } from "./estados";
import { alcanca, toca } from "./formas";
import { larga } from "./favores";

const def = (a: Ability) => ABILITIES.set(a.id, a);
export const PASSO_DANO = 12;

/** o tranco de cada golpe levaria o alvo para fora do jorro, e a magia só feriria uma vez */
const firma = (e: Entity) => void system.run(() => alive(e) && e.clearVelocity());

/**
 * Outro jogador que arma ou segura um jato virado para cá vai disputar no ar: o golpe não o alcança.
 * Sem isto o primeiro feixe aceso derrubaria a resposta e não haveria duelo entre jogadores.
 */
function responde(e: Entity, dir: Vector3): boolean {
  if (e.typeId !== "minecraft:player") return false;
  const id = conjurandoQual(e as Player) ?? sustentando(e as Player);
  if (!id || !CONTINUAS.some((c) => c[0] === id)) return false;
  const v = e.getViewDirection();
  return v.x * dir.x + v.y * dir.y + v.z * dir.z < -0.8;
}

interface Jorro {
  p: Player;
  boca: Vector3;
  dir: Vector3;
  longe: number;
  dano: number;
}
interface Continua {
  nome: string;
  mana: number;
  arte: Vfx;
  alcance: number;
  gesto: string;
  som: [string, number];
  /** a cada PASSO_DANO */
  fere: (j: Jorro) => void;
  /** ponta do feixe quando ele se prende a alguém; sem isto segue a mira */
  ponta?: (p: Player, boca: Vector3) => Vector3 | undefined;
}

/** onde o jorro nasce: abaixo dos olhos e à frente, para não tapar a mira em primeira pessoa */
const bocaDe = (p: Player, dir: Vector3) => add(p.getHeadLocation(), add(mul(dir, 0.9), { x: 0, y: -0.55, z: 0 }));

/** ordem de JORROS em scripts/gen_aura.py */
const JORROS: Vfx[] = ["mg_rajada", "mg_jato_gelo", "mg_feixe_raio", "mg_mare"];
/**
 * Um efeito levado pelo servidor chega sempre depois do corpo, e com o servidor pesado ficava parado para trás.
 * Com as câmeras do Fendas o jorro é desenhado no próprio jogador. Na câmera padrão ele pode estar em primeira pessoa,
 * onde o corpo não aparece: ali continua o efeito em entidade.
 */
export const noCorpo = (p: Player) => getCameraMode(p) !== "vanilla";
function veste(p: Player, arte: Vfx, dir: Vector3, longe: number, ditada: boolean) {
  camada(p, "fendas:jorro_longe", Math.round(Math.min(20, longe) * 4) / 4);
  if (ditada) {
    camada(p, "fendas:jorro_x", Math.round(Math.max(-90, Math.min(90, inclina(dir)))));
    camada(p, "fendas:jorro_y", Math.round(Math.max(-180, Math.min(180, yawDe(dir)))));
  }
  camada(p, JORRO, 1 + JORROS.indexOf(arte) + (ditada ? 4 : 0));
}

/** duelo: maestria e mana que resta. De mana cheia vence o Guardião; quase sem mana, perde */
const forcaNoDuelo = (p: Player, id: string) => ajusteDe(p, id).poder * (0.7 + (0.6 * getRT(p).mp) / Math.max(1, maxMp(getData(p))));
/** entre jogadores, o maior entre Intelecto e Fé pesa: +1,2% por ponto acima de 10, até +35% */
export const fatorNoDuelo = (p: Player) => {
  const d = getData(p);
  return 1 + Math.min(0.35, Math.max(0, Math.max(total(d, "int"), total(d, "fe")) - 10) * 0.012);
};
function fimDoDuelo(p: Player, venceu: boolean, rival: Feixe) {
  if (!p.isValid) return;
  if (!venceu) {
    encerraSustentada(p, "golpe");
    const v = rival.inimigo ? undefined : world.getEntity(rival.chave);
    if (v && podeFerir(v, p)) dealDamage(p, PVP.dueloDano, v, "magic", "arcano");
    const d = norm({ ...sub(p.location, rival.boca), y: 0 });
    p.applyKnockback({ x: d.x * 1.2, z: d.z * 1.2 }, 0.3);
  }
  p.onScreenDisplay.setActionBar(venceu ? "§b§lVocê venceu o duelo!" : "§cSeu feixe cedeu.");
}

function jorra(p: Player, id: string, c: Continua): boolean {
  const dano = SKILLS[id].base * potencia() * overchargeMult(p).mult;
  const dim = p.dimension;
  let e: Entity | undefined;
  let ultimo = { boca: bocaDe(p, aimDir(p)), dir: aimDir(p) };
  const ok = sustenta(p, id, {
    nome: c.nome,
    mana: c.mana,
    cada: 1,
    gesto: c.gesto,
    recarga: 40,
    passo: (q, t) => {
      let dir = aimDir(q);
      const boca = bocaDe(q, dir);
      const preso = c.ponta?.(q, boca);
      let longe: number;
      if (preso) {
        const v = sub(preso, boca);
        longe = Math.hypot(v.x, v.y, v.z);
        dir = norm(v);
      } else longe = Math.max(1, rayReach(q, boca, dir, larga(q, id, c.alcance)));
      const choque = marca({ chave: q.id, dim, boca, dir, longe: larga(q, id, c.alcance), forca: forcaNoDuelo(q, id), fator: fatorNoDuelo(q), inimigo: false, fim: (v, r) => fimDoDuelo(q, v, r) });
      if (choque) {
        const v = sub(choque, boca);
        longe = Math.max(0.5, Math.hypot(v.x, v.y, v.z));
        dir = norm(v);
      }
      ultimo = { boca, dir };
      if (noCorpo(q)) {
        tira(e);
        e = undefined;
        veste(q, c.arte, dir, longe, !!preso || !!choque || !!lockTarget(q));
      } else if (!e?.isValid) {
        camada(q, JORRO, 0);
        e = aponta(dim, c.arte, boca, dir, longe);
      }
      else move(e, boca, dir, longe);
      if (t % 4 === 0) lightAt(dim, add(boca, mul(dir, Math.min(longe, 3))), 13, 6);
      if (t % 20 === 0) {
        sound(dim, c.som[0], q.location, 0.6, c.som[1]);
        // quem sustenta anda devagar, e o feixe não fica para trás
        q.addEffect("slowness", 24, { amplifier: 1, showParticles: false });
      }
      if (!choque && t % PASSO_DANO === 0) c.fere({ p: q, boca, dir, longe, dano });
    },
    aoTerminar: (q) => {
      tira(e);
      camada(q, JORRO, 0);
      solta(q.id);
      presos.delete(q.id);
      frio.delete(q.id);
      if (q.isValid && q.dimension.id === dim.id) solto(dim, `${c.arte}_fim` as Vfx, add(ultimo.boca, mul(ultimo.dir, 1.2)), 1.4);
    },
  });
  if (!ok) return false;
  solto(dim, `${c.arte}_ini` as Vfx, add(ultimo.boca, mul(ultimo.dir, 0.4)), 1.3);
  flash(dim, ultimo.boca, 15, 5);
  afterSpell(p);
  return true;
}

// ======================= RAJADA DE FOGO =======================
export const RAJADA_ABERTURA = Math.cos((24 * Math.PI) / 180);
const RAJADA: Continua = {
  nome: "Rajada de Fogo",
  mana: 14,
  arte: "mg_rajada",
  alcance: 7,
  gesto: "conj_sopro",
  som: ["mob.blaze.breathe", 0.8],
  fere: ({ p, boca, dir, longe, dano }) => {
    for (const e of enemiesNear(p.dimension, boca, longe + 1, p)) {
      if (responde(e, dir)) continue;
      const q = sub(up(e.location, 0.9), boca);
      const d = Math.hypot(q.x, q.y, q.z) || 1;
      if (d > longe + 0.8 || (d > 1.5 && (q.x * dir.x + q.y * dir.y + q.z * dir.z) / d < RAJADA_ABERTURA) || !alcanca(p.dimension, boca, e)) continue;
      toca(p, e, { dominio: "fogo", miudo: true, dano });
      firma(e);
      solto(p.dimension, "mg_brasa", e.location, 0.6);
    }
  },
};

// ======================= JATO GLACIAL =======================
export const JATO_CONGELA = 4; // golpes seguidos
const frio = new Map<string, Map<string, { n: number; t: number }>>();
export const frioDe = (p: Player, e: Entity) => frio.get(p.id)?.get(e.id)?.n ?? 0;
const JATO: Continua = {
  nome: "Jato Glacial",
  mana: 12,
  arte: "mg_jato_gelo",
  alcance: 10,
  gesto: "conj_feixe",
  som: ["mob.player.hurt_freeze", 0.7],
  fere: ({ p, boca, dir, longe, dano }) => {
    let marcas = frio.get(p.id);
    if (!marcas) frio.set(p.id, (marcas = new Map()));
    for (const e of enemiesAlong(p.dimension, boca, dir, longe, 0.9, p)) {
      if (responde(e, dir)) continue;
      const antes = marcas.get(e.id);
      const n = antes && now() - antes.t <= PASSO_DANO * 2 ? antes.n + 1 : 1;
      toca(p, e, { dominio: "gelo", miudo: true, dano });
      firma(e);
      solto(p.dimension, "mg_cristais", e.location, 0.5 + n * 0.2);
      if (n >= JATO_CONGELA && alive(e) && living(e)) {
        congela(e, p);
        sound(p.dimension, "random.glass", e.location, 0.8, 0.6);
      }
      marcas.set(e.id, { n: n % JATO_CONGELA, t: now() });
    }
  },
};

// ======================= CORRENTE DE RAIOS =======================
export const CORRENTE_SALTOS = 2;
const CORRENTE_ALCANCE = 14;
const presos = new Map<string, Entity>();
export const presoDe = (p: Player) => presos.get(p.id);

/** o alvo seguro continua enquanto vivo, à vista e à frente; senão o da mira, senão o mais alinhado */
function alvoDaCorrente(p: Player, boca: Vector3): Entity | undefined {
  const dir = aimDir(p);
  const alcance = larga(p, "corrente_raios", CORRENTE_ALCANCE);
  const alinhado = (e: Entity) => {
    const q = sub(up(e.location, 0.9), boca);
    const d = Math.hypot(q.x, q.y, q.z) || 1;
    return d <= alcance && alcanca(p.dimension, boca, e) ? (q.x * dir.x + q.y * dir.y + q.z * dir.z) / d : -1;
  };
  const atual = presos.get(p.id);
  if (atual && alive(atual) && living(atual) && alinhado(atual) > 0.6) return atual;
  const mira = eyeRay(p, alcance);
  const novo =
    mira && alinhado(mira) > 0.6
      ? mira
      : enemiesNear(p.dimension, boca, alcance, p)
          .filter((e) => living(e))
          .map((e) => ({ e, a: alinhado(e) }))
          .filter((x) => x.a > 0.9)
          .sort((a, b) => b.a - a.a)[0]?.e;
  if (novo) presos.set(p.id, novo);
  else presos.delete(p.id);
  return novo;
}
const CORRENTE: Continua = {
  nome: "Corrente de Raios",
  mana: 15,
  arte: "mg_feixe_raio",
  alcance: 6,
  gesto: "conj_arco",
  som: ["ambient.weather.lightning.impact", 1.7],
  ponta: (p, boca) => {
    const e = alvoDaCorrente(p, boca);
    return e && up(e.location, 0.9);
  },
  fere: ({ p, dir, dano }) => {
    const dim = p.dimension;
    const alvo = presos.get(p.id);
    if (!alvo || !alive(alvo) || responde(alvo, dir)) return;
    let de = up(alvo.location, 0.9);
    toca(p, alvo, { dominio: "raio", miudo: true, dano });
    firma(alvo);
    solto(dim, "mg_choque", alvo.location);
    const pegos = new Set([alvo.id]);
    for (let i = 0; i < CORRENTE_SALTOS; i++) {
      const perto = enemiesNear(dim, de, 6, p)
        .filter((e) => !pegos.has(e.id) && living(e) && alcanca(dim, de, e))
        .sort((a, b) => Math.hypot(a.location.x - de.x, a.location.z - de.z) - Math.hypot(b.location.x - de.x, b.location.z - de.z))[0];
      if (!perto) break;
      pegos.add(perto.id);
      const ate = up(perto.location, 0.9);
      liga(dim, "mg_raio_liga", de, ate);
      toca(p, perto, { dominio: "raio", miudo: true, dano: dano * 0.6, semReacao: true });
      de = ate;
    }
  },
};

// ======================= MARÉ =======================
const MARE: Continua = {
  nome: "Maré",
  mana: 10,
  arte: "mg_mare",
  alcance: 8,
  gesto: "conj_onda",
  som: ["random.splash", 0.8],
  fere: ({ p, boca, dir, longe, dano }) => {
    for (const e of enemiesAlong(p.dimension, boca, dir, longe, 1.8, p)) {
      if (responde(e, dir)) continue;
      toca(p, e, { dominio: "agua", miudo: true, dano, empurra: 0.9 }, boca);
      solto(p.dimension, "mg_jato_bate", e.location, 1.2);
    }
    for (const a of playersNear(p.dimension, add(boca, mul(dir, longe / 2)), longe / 2)) retira(a, "chamas");
  },
};

const CONTINUAS: [string, Continua, number, string][] = [
  ["rajada_fogo", RAJADA, 15, "Um sopro largo de fogo, enquanto houver mana, para onde você olha. Incendeia todos à frente. Use de novo para encerrar; levar um golpe também a apaga."],
  ["jato_glacial", JATO, 14, "Um jorro de gelo que acompanha o olhar. Quem fica sob ele vai endurecendo até congelar. Gasta mana o tempo todo; levar um golpe o desfaz."],
  ["corrente_raios", CORRENTE, 16, "Um raio que se agarra ao inimigo à sua frente e salta para outros dois. Gasta mana o tempo todo; levar um golpe o solta."],
  ["mare", MARE, 12, "Uma torrente que empurra e molha tudo no caminho, deixando o alvo pronto para o raio e o gelo. Gasta mana o tempo todo; levar um golpe a desfaz."],
];
for (const [id, c, mp, desc] of CONTINUAS)
  def({ id, name: c.nome, desc, mp, cd: 40, cast: (p) => jorra(p, id, c) });
