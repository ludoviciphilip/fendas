/**
 * Os golpes dos artefatos de história (0.15.53): cada um conta a ideia do objeto. artefatos.ts cuida do clique, do custo, do
 * descanso e da forma que nasce; aqui fica o que cada um faz quando sai de longe, quando a forma encosta e no golpe forte.
 * Nada daqui passa de um teto: os alfinetes somam até cinco, a bailarina e o fantasma são um por pessoa e a cura tem descanso.
 * ⚖ os números estão em NUM. Teste: scriptevent fendas:simhistorias
 */
import { Dimension, Entity, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";
import { addPostureExt, hurtHooks } from "../combat/combat";
import { ARTEFATO } from "../combat/postura_regras";
import { forcaDeEfeito, sorteDe, sorteExtra } from "../combat/pressagio";
import { efeitoHostil } from "../combat/pvp";
import { cura } from "../core/cura";
import { COL, add, alive, dealDamage, enemiesNear, fx, health, isEnemy, living, log, mul, norm, now, playersNear, sound, sub, up, semEmpurrao } from "../core/util";
import { vfx } from "../core/vfx";
import type { Vfx } from "../core/vfx";
import type { Historia } from "./artefatos_dados";
import { aplica, forte } from "./estados";
import { Golpe, alcanca, pulso, toca } from "./formas";
import { porte } from "./vfx_segue";

export const NUM = {
  /** golpe de longe e golpe da forma, antes do cajado. Quem apoia (música e vida) fere menos */
  longe: { tempo: 4.4, maldicao: 3.8, musica: 4, vida: 4, destino: 4, almas: 3, mascara: 4.4 } as Record<Historia, number>,
  perto: { tempo: 7, maldicao: 6, musica: 6.2, vida: 6.2, destino: 6.8, almas: 7.5, mascara: 7 } as Record<Historia, number>,
  /** alfinete: máximo, dano de cada um por segundo (o Presságio aumenta) e quanto duram sem outro */
  pinos: 5,
  porPino: 0.35,
  duraPinos: 160,
  aperto: { base: 8, porPino: 2.6, raio: 8 },
  disco: { dano: 13, raio: 4, lento: 80 },
  baile: { dura: 120, raio: 6, fere: 2.5, alcanceFere: 3.5, magia: 1.1 },
  flor: { dano: 10, raio: 3.5, prende: 50, cura: 0.12, raioCura: 5, descanso: 240 },
  leque: 3.4,
  volta: 1.8,
  fantasma: { dura: 120, dano: 3, cada: 20, busca: 12 },
  furia: 1.3,
  /** carta: cura da verde e descanso dela; chance da carta forte antes da sorte */
  carta: { cura: 0.02, descanso: 100, forte: 0.12 },
};

export interface Ctx {
  p: Player;
  h: Historia;
  /** vezes o dano (cajado, maestria, e a metade quando falta mana) */
  k: number;
  cheio: boolean;
}
/** um projétil que sai do artefato: quem chama é artefatos.ts, que conhece o lugar dele */
export type Dispara = (o: { visual: string; dano: number; postura?: number; desvio?: number; alcance?: number; aoTocar?: (e: Entity) => void }) => boolean;

const doJogo = (c: Ctx, dano: number, postura = 8): Golpe => ({ dominio: DOMINIO[c.h], dano: dano * c.k, postura: postura * ARTEFATO, semFoco: true });
export const DOMINIO = { tempo: "arcano", maldicao: "sombra", musica: "arcano", vida: "luz", destino: "arcano", almas: "sombra", mascara: "sombra" } as const;
export const COR: Record<Historia, [number, number, number, number]> = {
  tempo: [1, 0.78, 0.3, 1], maldicao: [0.3, 1, 0.35, 1], musica: [0.6, 0.85, 1, 1], vida: [1, 0.6, 0.8, 1], destino: [1, 0.85, 0.3, 1], almas: [0.55, 1, 0.95, 1], mascara: [0.62, 0.3, 0.95, 1],
};

const efeito = (dim: Dimension, qual: string, pos: Vector3, tam = 1, dir: Vector3 = { x: 0, y: 0, z: 1 }) => vfx(dim, qual as Vfx, pos, dir, { tam });
const lento = (e: Entity, ticks: number, nivel: number) => {
  // chefe e pesado só tropeçam
  if (alive(e) && living(e)) efeitoHostil(e, "slowness", ticks, { amplifier: forte(e) ? 0 : nivel, showParticles: false });
};

// ---------------- Boneco das Mágoas: os alfinetes ----------------
interface Pinos {
  n: number;
  ate: number;
  dono: Player;
  alvo: Entity;
}
const pinos = new Map<string, Pinos>();
export const pinosDe = (e: Entity) => {
  const x = pinos.get(e.id);
  return x && now() < x.ate ? x.n : 0;
};
function espeta(c: Ctx, e: Entity, quantos = 1) {
  if (!c.cheio || !alive(e) || !living(e)) return;
  const x = pinos.get(e.id);
  const n = Math.min(NUM.pinos, (x && now() < x.ate ? x.n : 0) + quantos);
  pinos.set(e.id, { n, ate: now() + NUM.duraPinos, dono: c.p, alvo: e });
  efeito(e.dimension, "at_prega", up(e.location, 1.2), 0.6 + n * 0.12);
}
/** uma vez por segundo cada alfinete cravado dói um pouco */
function doerPinos() {
  for (const [id, x] of pinos) {
    try {
      if (now() >= x.ate || !x.dono.isValid || !alive(x.alvo) || !living(x.alvo)) {
        pinos.delete(id);
        continue;
      }
      if (dealDamage(x.alvo, NUM.porPino * x.n * forcaDeEfeito(x.dono), x.dono, "magic", "trevas", true)) semEmpurrao(x.alvo);
      fx(x.alvo.dimension, "fendas:mote", up(x.alvo.location, 1.4), { color: COL.maldicao, count: x.n, speed: 0.4, size: 0.1 });
    } catch (e) {
      log("alfinete falhou", String(e));
      pinos.delete(id);
    }
  }
}

// ---------------- Cinco Sinas: as cartas ----------------
export const NAIPES = ["fogo", "gelo", "sol", "noite", "vida"] as const;
const curou = new Map<string, number>();
/** a carta mostra a cor antes de cair: é ela que diz o que faz */
function carta(c: Ctx, e: Entity, naipe: number, sortuda: boolean) {
  if (!alive(e)) return;
  efeito(e.dimension, `at_naipe_${naipe}`, up(e.location, 1), sortuda ? 1.6 : 1);
  if (!c.cheio || !living(e)) return;
  const x = sortuda ? 2 : 1;
  if (naipe === 0) aplica(e, "chamas", c.p, 50 * x);
  else if (naipe === 1) aplica(e, "gelado", c.p, 60 * x);
  else if (naipe === 2) {
    const outro = enemiesNear(e.dimension, e.location, 4, c.p).find((o) => o.id !== e.id && living(o) && isEnemy(o));
    if (outro) toca(c.p, outro, doJogo(c, 2.2 * x));
    else addPostureExt(e, 8 * x * ARTEFATO);
  } else if (naipe === 3) {
    addPostureExt(e, 14 * x * ARTEFATO);
    lento(e, 30 * x, 1);
  } else if (isEnemy(e) && now() >= (curou.get(c.p.id) ?? 0)) {
    curou.set(c.p.id, now() + NUM.carta.descanso);
    cura(c.p, health(c.p)!.effectiveMax * NUM.carta.cura * x);
  }
}
const sorteia = () => Math.floor(Math.random() * NAIPES.length);
const comSorte = (p: Player) => Math.random() < NUM.carta.forte * sorteDe(p);

// ---------------- Rosto do Último Ato: a ordem das faces ----------------
export const FACES = ["riso", "choro", "furia"] as const;
const vez = new Map<string, { i: number; ate: number }>();
/** a face que o próximo golpe mostra; parado por 4 s, volta ao riso */
export const proximaFace = (id: string) => {
  const x = vez.get(id);
  return x && now() < x.ate ? x.i : 0;
};
function passaFace(id: string): number {
  const i = proximaFace(id);
  vez.set(id, { i: (i + 1) % 3, ate: now() + 80 });
  return i;
}
/** inimigos que o choro amoleceu: ferem menos até lá */
const chorosos = new Map<string, number>();
const amolece = (e: Entity) => chorosos.set(e.id, now() + 100);
function face(c: Ctx, e: Entity, i: number) {
  if (!alive(e)) return;
  efeito(e.dimension, `at_face_${FACES[i]}`, up(e.location, 2), 0.8);
  if (!c.cheio || !living(e)) return;
  if (i === 0) {
    addPostureExt(e, 14 * ARTEFATO);
    lento(e, 30, 1);
  } else if (i === 1) amolece(e);
}

// ---------------- de longe ----------------
export function longe(c: Ctx, dispara: Dispara, alvo?: Entity): boolean {
  const base = NUM.longe[c.h];
  switch (c.h) {
    case "tempo":
      return dispara({ visual: "at_tempo", dano: base, aoTocar: (e) => c.cheio && lento(e, 30, 0) });
    case "maldicao":
      return dispara({ visual: "at_maldicao", dano: base, aoTocar: (e) => espeta(c, e) });
    case "vida":
      return dispara({ visual: "at_vida", dano: base, aoTocar: (e) => efeito(e.dimension, "at_espinhos", e.location, 0.8) });
    case "musica": {
      // três notas em leque; o mesmo inimigo só ouve uma
      const ouviu = new Set<string>();
      let saiu = false;
      for (const desvio of [0, -0.16, 0.16])
        saiu =
          dispara({
            visual: "at_musica",
            dano: 0,
            desvio,
            aoTocar: (e) => {
              if (ouviu.has(e.id)) return;
              ouviu.add(e.id);
              toca(c.p, e, doJogo(c, base));
              efeito(e.dimension, "at_notas", up(e.location, 1.2));
            },
          }) || saiu;
      return saiu;
    }
    case "destino": {
      const n = sorteia();
      const s = comSorte(c.p);
      return dispara({ visual: `at_carta${n}`, dano: base * (s ? 1.3 : 1), aoTocar: (e) => carta(c, e, n, s) });
    }
    case "almas":
      return dispara({
        visual: "at_almas",
        dano: base,
        aoTocar: (e) => {
          efeito(e.dimension, "at_alma_bate", up(e.location, 1));
          const onde = { ...e.location };
          system.runTimeout(() => volta(c, onde), 12);
        },
      });
    case "mascara": {
      const i = passaFace(c.p.id);
      return dispara({ visual: `at_face${i}`, dano: base * (i === 2 ? NUM.furia : 1), aoTocar: (e) => face(c, e, i) });
    }
  }
}
/** a alma bate e volta: fere de novo quem está no caminho até o dono */
function volta(c: Ctx, de: Vector3) {
  try {
    if (!c.p.isValid || !living(c.p)) return;
    const dim = c.p.dimension;
    const ate = c.p.location;
    const d = sub(ate, de);
    const l = Math.hypot(d.x, d.z);
    if (l > 30) return;
    efeito(dim, "at_alma_bate", up(de, 1), 0.7);
    voaAlma?.(dim, up(de, 1), up(ate, 1.2));
    const u = l > 0.1 ? { x: d.x / l, z: d.z / l } : { x: 0, z: 1 };
    for (const e of enemiesNear(dim, de, l + 1, c.p)) {
      if (!living(e)) continue;
      const q = sub(e.location, de);
      const frente = q.x * u.x + q.z * u.z;
      if (frente < -1 || frente > l || Math.abs(q.x * u.z - q.z * u.x) > 1.2 || Math.abs(q.y) > 2) continue;
      toca(c.p, e, doJogo(c, NUM.volta, 4), de);
    }
  } catch (e) {
    log("a alma não voltou", String(e));
  }
}
/** artefatos.ts liga aqui o desenho que voa */
let voaAlma: ((dim: Dimension, de: Vector3, ate: Vector3) => void) | undefined;
export const ligaVoo = (f: typeof voaAlma) => void (voaAlma = f);

// ---------------- o golpe da forma ----------------
/** `pegos` = inimigos à frente, o da mira primeiro */
export function perto(c: Ctx, pegos: Entity[], dir: Vector3) {
  const base = NUM.perto[c.h];
  const fere = (e: Entity, dano: number, postura = 16) => toca(c.p, e, doJogo(c, dano, postura));
  switch (c.h) {
    case "tempo":
      for (const e of pegos) {
        fere(e, base);
        if (c.cheio) lento(e, 40, 1);
      }
      break;
    case "maldicao":
      for (const e of pegos) {
        fere(e, base);
        espeta(c, e, 2);
      }
      break;
    case "musica":
      for (const e of pegos) {
        fere(e, base);
        efeito(e.dimension, "at_notas", up(e.location, 1.2));
      }
      break;
    case "vida":
      for (const e of pegos) {
        fere(e, base);
        efeito(e.dimension, "at_espinhos", e.location);
      }
      break;
    case "destino": {
      // o leque: uma cor para cada um, sorteando por qual começa
      const de = sorteia();
      pegos.slice(0, 5).forEach((e, i) => {
        const s = comSorte(c.p);
        fere(e, base * (s ? 1.3 : 1));
        carta(c, e, (de + i) % 5, s);
      });
      break;
    }
    case "almas":
      pegos.forEach((e, i) => {
        fere(e, base * (i ? 0.6 : 1), 20);
        efeito(e.dimension, "at_alma_bate", up(e.location, 1));
      });
      break;
    case "mascara": {
      const i = passaFace(c.p.id);
      for (const e of pegos) {
        fere(e, base * (i === 2 ? NUM.furia : 1), 14);
        face(c, e, i);
      }
      break;
    }
  }
  void dir;
}

// ---------------- o golpe forte ----------------
function emVolta(c: Ctx, onde: Vector3, r: number, mira?: Entity): Entity[] {
  const dim = c.p.dimension;
  return enemiesNear(dim, onde, r + 2, c.p)
    .filter(living)
    .map((e) => ({ e, d: Math.hypot(e.location.x - onde.x, e.location.z - onde.z) - Math.max(0, porte(e) - 1) * 0.6 }))
    .filter(({ e, d }) => d <= r && Math.abs(e.location.y - onde.y) <= 3 && alcanca(dim, up(onde, 1), e))
    .sort((x, y) => Number(y.e.id === mira?.id) - Number(x.e.id === mira?.id) || x.d - y.d)
    .map((x) => x.e);
}
/** bailarina e fantasma: um por pessoa; o novo tira o anterior */
const soltos = new Map<string, () => void>();
function solta(id: string, chave: string, para: (() => void) | undefined) {
  const k = `${id}:${chave}`;
  soltos.get(k)?.();
  if (para) soltos.set(k, para);
  else soltos.delete(k);
}
const embalados = new Map<string, number>();
export const embalado = (p: Entity) => now() < (embalados.get(p.id) ?? 0);
const descansoFlor = new Map<string, number>();

/** aliados: quem está perto e que este jogador não pode ferir */
function aliados(p: Player, onde: Vector3, r: number): Player[] {
  const contra = new Set(enemiesNear(p.dimension, onde, r, p).map((e) => e.id));
  return playersNear(p.dimension, onde, r).filter((q) => living(q) && !contra.has(q.id));
}

function baile(c: Ctx, onde: Vector3) {
  const p = c.p;
  const dim = p.dimension;
  const B = NUM.baile;
  solta(p.id, "baile", undefined);
  const dama = efeito(dim, "at_bailarina", onde);
  efeito(dim, "at_palco", onde, B.raio);
  const para = pulso(
    p,
    B.dura,
    20,
    (t) => {
      for (const q of aliados(p, onde, B.raio)) {
        embalados.set(q.id, now() + 30);
        q.addEffect("strength", 40, { amplifier: 0, showParticles: false });
        q.addEffect("speed", 40, { amplifier: 0, showParticles: false });
        fx(dim, "fendas:mote", up(q.location, 2.1), { color: COR.musica, count: 3, speed: 0.4, size: 0.12 });
      }
      for (const e of emVolta(c, onde, B.alcanceFere)) {
        toca(p, e, doJogo(c, B.fere, 6), onde);
        efeito(dim, "at_notas", up(e.location, 1.2));
      }
      if (t % 40 === 0) sound(dim, "note.chime", onde, 0.8, 0.8 + (t / B.dura) * 0.6);
    },
    () => {
      try {
        if (dama?.isValid) dama.remove();
      } catch {}
    }
  );
  if (para)
    solta(p.id, "baile", () => {
      para();
      try {
        if (dama?.isValid) dama.remove();
      } catch {}
    });
}

function flor(c: Ctx, onde: Vector3, mira?: Entity) {
  const p = c.p;
  const F = NUM.flor;
  for (const e of emVolta(c, onde, F.raio, mira)) {
    toca(p, e, doJogo(c, F.dano, 24), onde);
    efeito(p.dimension, "at_espinhos", e.location, 1.3);
    if (!alive(e) || !living(e)) continue;
    if (forte(e) || porte(e) > 1.5) addPostureExt(e, 20 * ARTEFATO);
    else efeitoHostil(e, "slowness", F.prende, { amplifier: 9, showParticles: false });
  }
  for (const q of aliados(p, onde, F.raioCura)) {
    if (now() < (descansoFlor.get(q.id) ?? 0)) continue;
    const h = health(q)!;
    if (h.currentValue >= h.effectiveMax) continue;
    descansoFlor.set(q.id, now() + F.descanso);
    cura(q, h.effectiveMax * F.cura);
    fx(q.dimension, "fendas:leaves", up(q.location, 1.4), { color: COR.vida, count: 12, radius: 0.6, speed: 1 });
  }
}

function fantasma(c: Ctx, onde: Vector3, mira?: Entity) {
  const p = c.p;
  const dim = p.dimension;
  const F = NUM.fantasma;
  solta(p.id, "fantasma", undefined);
  let pos = { ...onde };
  let presa = mira;
  let bateu = -F.cada;
  const corpo = efeito(dim, "at_fantasma", pos);
  const some = () => {
    try {
      if (corpo?.isValid) corpo.remove();
    } catch {}
  };
  const forca = forcaDeEfeito(p);
  const para = pulso(
    p,
    F.dura,
    2,
    (t) => {
      if (!living(p)) return false;
      if (!presa || !alive(presa) || !living(presa) || presa.dimension.id !== dim.id)
        presa = enemiesNear(dim, pos, F.busca, p)
          .filter((e) => living(e) && isEnemy(e))
          .sort((a, b) => Math.hypot(a.location.x - pos.x, a.location.z - pos.z) - Math.hypot(b.location.x - pos.x, b.location.z - pos.z))[0];
      const alvo = presa ? presa.location : p.location;
      const d = sub(alvo, pos);
      const l = Math.hypot(d.x, d.y, d.z);
      if (l > 1.4) pos = add(pos, mul(norm(d), Math.min(0.7, l - 1.2)));
      try {
        if (corpo?.isValid) corpo.teleport(pos, { rotation: { x: 0, y: (Math.atan2(-d.x, d.z) * 180) / Math.PI } });
      } catch {}
      if (presa && l <= 2.4 && t - bateu >= F.cada) {
        bateu = t;
        toca(p, presa, doJogo(c, F.dano * forca, 8), pos);
        efeito(dim, "at_alma_bate", up(presa.location, 1));
      }
      return true;
    },
    some
  );
  if (para)
    solta(p.id, "fantasma", () => {
      para();
      some();
    });
}

/** o golpe forte, no instante em que a forma encosta em `onde` */
export function pesado(c: Ctx, onde: Vector3, mira?: Entity) {
  const p = c.p;
  const dim = p.dimension;
  switch (c.h) {
    case "tempo": {
      const D = NUM.disco;
      efeito(dim, "at_disco", up(onde, 0.15), D.raio);
      for (const e of emVolta(c, onde, D.raio, mira)) {
        toca(p, e, doJogo(c, D.dano, 30), onde);
        lento(e, D.lento, 2);
      }
      break;
    }
    case "maldicao": {
      // aperta todos os alfinetes de uma vez
      const A = NUM.aperto;
      for (const e of emVolta(c, onde, A.raio, mira)) {
        const n = pinosDe(e);
        const perto = Math.hypot(e.location.x - onde.x, e.location.z - onde.z) <= 3;
        if (!n && !perto) continue;
        pinos.delete(e.id);
        efeito(dim, "at_aperta", up(e.location, 1), 0.8 + n * 0.16);
        toca(p, e, doJogo(c, (A.base + A.porPino * n) * forcaDeEfeito(p), 14 + 6 * n), onde);
      }
      break;
    }
    case "musica":
      baile(c, onde);
      break;
    case "vida":
      flor(c, onde, mira);
      break;
    case "destino": {
      // as cinco cartas de uma vez, repartidas entre quem estiver ali
      const L = emVolta(c, onde, 4, mira).slice(0, 5);
      if (!L.length) break;
      for (let i = 0; i < 5; i++) {
        const e = L[i % L.length];
        if (!alive(e) || !living(e)) continue;
        system.runTimeout(() => {
          try {
            if (!p.isValid || !alive(e) || !living(e)) return;
            toca(p, e, doJogo(c, L.length > 1 && i >= L.length ? 2.4 : 3.4, 8), onde);
            carta(c, e, i, comSorte(p));
          } catch (x) {
            log("carta perdida", String(x));
          }
        }, i * 11);
      }
      break;
    }
    case "almas":
      fantasma(c, onde, mira);
      break;
    case "mascara": {
      // as três juntas; quem manda é a face que viria em seguida
      const i = proximaFace(p.id);
      efeito(dim, `at_face_${FACES[i]}`, up(onde, 2.2), 2.6);
      for (const e of emVolta(c, onde, 3.5, mira)) {
        toca(p, e, doJogo(c, i === 2 ? 21 : i === 1 ? 11 : 13, i === 0 ? 60 : 28), onde);
        if (!alive(e) || !living(e)) continue;
        if (i === 0) lento(e, 60, 2);
        else if (i === 1) amolece(e);
      }
      break;
    }
  }
}

export function esquece(id: string) {
  for (const [k, para] of soltos)
    if (k.startsWith(id + ":")) {
      para();
      soltos.delete(k);
    }
  [curou, vez, descansoFlor, embalados].forEach((m) => m.delete(id));
}

hurtHooks.push((ev) => {
  const de = ev.damageSource.damagingEntity;
  if (!de) return;
  if (ev.hurtEntity.typeId === "minecraft:player" && now() < (chorosos.get(de.id) ?? 0)) ev.damage *= 0.75;
  // o golpe de arma já ganha a força do jogo; a magia ganha aqui
  if (de.typeId === "minecraft:player" && embalado(de) && ev.damageSource.cause === "magic") ev.damage *= NUM.baile.magia;
});
// as Cinco Sinas na mão secundária puxam um pouco a sorte (o teto é do Presságio)
sorteExtra.push((p) => {
  try {
    return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand)?.typeId === "fendas:artefato_destino" ? 0.05 : 0;
  } catch {
    return 0;
  }
});
world.afterEvents.worldLoad.subscribe(() => {
  system.runInterval(doerPinos, 20);
  system.runInterval(() => chorosos.size > 300 && chorosos.clear(), 1200);
});

export const historiaTeste = { pinos, soltos, vez, descansoFlor, curou };
