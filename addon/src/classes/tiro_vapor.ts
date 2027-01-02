/**
 * Técnicas do vapor (0.16.13): rifle de bobina, repetidor, arpão e morteiro. Efeitos: prefixo `tv_`
 * (scripts/vfx_tiro_vapor.py). Cada uso passa por `comeca()` (tiro_util); a bobina presa dura além do uso e tem o seu
 * próprio fim (`solta`). Nada aqui gasta munição nem mexe na carga.
 */
import { Entity, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";
import { aoAcertarTiro, pesadoParaArpao } from "../combat/distancia";
import * as M from "../combat/distancia_modelo";
import { guardas } from "../combat/guarda_dados";
import { aimDir } from "../combat/lockon";
import { puxaAte } from "../combat/puxao";
import { naVassoura } from "../combat/state";
import { flash } from "../core/light";
import { raioBloco } from "../core/raio";
import { comoTiro } from "../combat/origens";
import { add, dealDamage, living, mul, norm, now, semEmpurrao, sound, sub, up } from "../core/util";
import { Vfx, apaga, vfx } from "../core/vfx";
import { estica, leva, porte } from "../magia/vfx_segue";
import { Uso, arrastavel, chao, comeca, empurra, enemiesAlong, ferir, inimigos, mira, olho, posturaTiro, rayReach, registra, sequencia, visivel } from "./tiro_util";

const RIFLE = "fendas:rifle_bobina";
const efeito = (nome: string) => nome as Vfx;

// ------------------------------------------------------------------ ajudantes
/** meio do corpo */
const meio = (e: Entity): Vector3 => {
  try {
    return { x: e.location.x, y: (e.location.y + e.getHeadLocation().y) / 2 + 0.2, z: e.location.z };
  } catch {
    return up(e.location, 1);
  }
};
const plano = (v: Vector3) => norm({ x: v.x, y: 0, z: v.z });
const inclina = (e: Entity | undefined, d: Vector3) => {
  try {
    e?.setProperty("fendas:inclina", Math.max(-90, Math.min(90, (-Math.atan2(d.y, Math.hypot(d.x, d.z)) * 180) / Math.PI)));
  } catch {}
};

/**
 * De onde sai o que VOA (laço, bala, granada, cabo de cada puxado): à frente e abaixo do olho, perto da boca desenhada.
 * O que é da própria arma (clarão, jato, laço da varrida) fica preso aos ossos dela, no attachable (art/armas/tiro_fp_vapor.py).
 */
const BOCA: Record<string, [frente: number, baixo: number]> = { [RIFLE]: [1.35, 0.45], "fendas:repetidor": [1.1, 0.52], "fendas:arpao_vapor": [1.1, 0.5], "fendas:morteiro_mao": [1.05, 0.45] };
export function boca(p: Player, dir: Vector3): Vector3 {
  const [f, b] = BOCA[p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? ""] ?? [1.2, 0.45];
  const o = p.getHeadLocation();
  return { x: o.x + dir.x * f - dir.z * 0.25, y: o.y + dir.y * f - b, z: o.z + dir.z * f + dir.x * 0.25 };
}
/**
 * A ponta do Arpão a Vapor a cada tick da varrida em diante, do olho de quem atira (direita, cima, frente em blocos): é a
 * do desenho em 3ª pessoa, e o gesto de 1ª pessoa leva a boca ao mesmo ponto da tela. O cabo de cada puxado nasce nela.
 * Gerada junto do attachable (art/armas/tiro_fp_vapor.py imprime a tabela).
 */
const PONTA_CABO: [number, number, number][] = [[0.151, -0.658, 1.735], [0.071, -0.674, 1.8], [0.112, -0.686, 1.761], [0.137, -0.68, 1.708], [0.151, -0.67, 1.634], [0.165, -0.653, 1.552], [0.177, -0.64, 1.482], [0.189, -0.631, 1.422], [0.198, -0.614, 1.365], [0.199, -0.584, 1.306], [0.189, -0.546, 1.247]];
function pontaCabo(p: Player, i: number): Vector3 {
  const [direita, cima, frente] = PONTA_CABO[Math.max(0, Math.min(PONTA_CABO.length - 1, i))];
  const d = aimDir(p);
  const l = Math.hypot(d.x, d.z) || 1;
  const r = { x: -d.z / l, y: 0, z: d.x / l };
  const c = { x: -r.z * d.y, y: r.z * d.x - r.x * d.z, z: r.x * d.y };
  return add(p.getHeadLocation(), add(mul(d, frente), add(mul(r, direita), mul(c, cima))));
}
/** primeiro inimigo na linha da mira, sem atravessar parede */
/**
 * Golpe de uma sequência sem o tranco que o jogo dá em todo dano (uns 0,4 bloco por golpe, visto no servidor): só o
 * clearVelocity no mesmo tick o segura, e a sequencia() comum limpa no seguinte. Sem isto o alvo saía do alcance do jato
 * antes do fim e o chefe andava empurrado.
 */
const golpeParado = (seq: ReturnType<typeof sequencia>): ReturnType<typeof sequencia> => (e, d, postura, ja) => {
  const foi = seq(e, d, postura, ja);
  semEmpurrao(e);
  return foi;
};
function naLinha(p: Player, de: Vector3, dir: Vector3, alcance: number): { alvo?: Entity; fim: number } {
  const L = rayReach(p, de, dir, alcance);
  const dist = (e: Entity) => Math.hypot(e.location.x - de.x, e.location.z - de.z);
  const alvo = enemiesAlong(p.dimension, de, dir, L, 0.55, p)
    .filter((e) => inimigos(p, e.location, 0.5).some((x) => x.id === e.id))
    .sort((a, b) => dist(a) - dist(b))[0];
  return { alvo, fim: alvo ? Math.min(L, dist(alvo)) : L };
}
/** quem está no cone à frente, à vista */
function noCone(p: Player, dir: Vector3, alcance: number, cosseno: number): Entity[] {
  const o = p.getHeadLocation();
  const f = plano(dir);
  return inimigos(p, p.location, alcance + 0.5).filter((e) => {
    const v = sub(e.location, p.location);
    const l = Math.hypot(v.x, v.z);
    if (l > alcance || Math.abs(v.y) > 3) return false;
    if (l > 1.2 && (v.x * f.x + v.z * f.z) / l < cosseno) return false;
    return visivel(p.dimension, o, meio(e)) || visivel(p.dimension, o, e.getHeadLocation());
  });
}

// ======================= Bobina Presa =======================
export const BOBINA = { dura: 160, raios: 3, alcance: 5, fracao: 0.4, sozinho: 1.15, lanca: 8, passo: 2.5, mira: 30, postura: 12 };
interface Presa {
  dono: Player;
  alvo: Entity;
  dim: string;
  vaga: number;
  ate: number;
  aro?: Entity;
  /** a haste de bobina cravada no ombro (efeito à parte, com textura própria) */
  estaca?: Entity;
  /** quanto a entidade da estaca fica acima dos pés do alvo */
  alto: number;
}
/**
 * A entidade da estaca anda acima da cabeça, fora do corpo: dentro dele, ela empurrava o chefe meio bloco a mais por tiro.
 * O desenho desce o mesmo tanto (ESTACA_ALTO em vfx_tiro_vapor.py), e os dois crescem com o porte.
 */
const ESTACA_ALTO = 2.5;
/** uma bobina por jogador */
const presas = new Map<string, Presa>();
/** último tick em que um tiro acertou cada um: o raio nele espera a janela de meio segundo, ou o jogo o engole */
const tiroEm = new Map<string, number>();
export const vaporTeste = { presas, raios: [] as { de: string; para: string; dano: number }[] };

export function solta(id: string) {
  const x = presas.get(id);
  if (!x) return;
  presas.delete(id);
  for (const e of [x.aro, x.estaca]) {
    apaga(e);
    try {
      if (e?.isValid) e.remove();
    } catch {}
  }
  // a bobina se desfaz em pedaços de fio, se ainda há em quem
  try {
    if (living(x.alvo)) vfx(x.alvo.dimension, efeito("tv_falha"), meio(x.alvo), { x: 0, y: 0, z: 1 });
  } catch {}
}

function prende(p: Player, e: Entity) {
  solta(p.id);
  const aro = vfx(e.dimension, efeito("tv_bobina"), e.location, { x: 0, y: 0, z: 1 }, { tam: porte(e) });
  const alto = ESTACA_ALTO * porte(e);
  const estaca = vfx(e.dimension, efeito("tv_estaca"), up(e.location, alto), { x: 0, y: 0, z: 1 }, { tam: porte(e) });
  presas.set(p.id, { dono: p, alvo: e, dim: e.dimension.id, vaga: p.selectedSlotIndex, ate: now() + BOBINA.dura, aro, estaca, alto });
  vfx(e.dimension, efeito("tv_prende"), e.location, plano(sub(p.location, e.location)), { tam: porte(e) });
  sound(e.dimension, "random.anvil_land", e.location, 0.35, 1.7);
  sound(e.dimension, "beacon.activate", e.location, 0.5, 2);
  flash(e.dimension, meio(e), 8, 3);
}

system.runInterval(() => {
  for (const [id, x] of presas) {
    try {
      const p = x.dono;
      const larga =
        now() >= x.ate ||
        !p.isValid ||
        !living(p) ||
        !living(x.alvo) ||
        p.dimension.id !== x.dim ||
        x.alvo.dimension.id !== x.dim ||
        p.selectedSlotIndex !== x.vaga ||
        p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId !== RIFLE ||
        (guardas.get(id)?.quebradoAte ?? 0) > now() ||
        naVassoura(p);
      if (larga) solta(id);
      else {
        leva(x.aro, x.alvo.location);
        leva(x.estaca, up(x.alvo.location, x.alto));
      }
    } catch {
      solta(id);
    }
  }
}, 1);
world.afterEvents.entityDie.subscribe((ev) => {
  const morto = ev.deadEntity.id;
  solta(morto);
  for (const [id, x] of presas) if (x.alvo.id === morto) solta(id);
});
world.afterEvents.playerLeave.subscribe((ev) => solta(ev.playerId));

/** o raio azul, em linha quebrada, de um corpo ao outro */
function raio(de: Vector3, ate: Vector3, dim: Entity["dimension"]) {
  estica(vfx(dim, efeito("tv_raio"), de, sub(ate, de)), de, ate);
  vfx(dim, efeito("tv_salto"), ate, { x: ate.x - de.x, y: 0, z: ate.z - de.z });
}

/** cada tiro do rifle que acerta o preso: raio nos vizinhos, ou mais dano se ele está só. O raio não passa por aqui */
aoAcertarTiro.push((p, alvo, dano, T) => {
  if (tiroEm.size > 200) tiroEm.clear();
  tiroEm.set(alvo.id, now());
  const x = presas.get(p.id);
  if (!x || x.alvo.id !== alvo.id || T.tipo !== "tempestade") return undefined;
  const de = meio(alvo);
  const perto = inimigos(p, alvo.location, BOBINA.alcance)
    .filter((e) => e.id !== alvo.id && living(e) && visivel(alvo.dimension, de, meio(e)))
    .sort((a, b) => Math.hypot(a.location.x - de.x, a.location.z - de.z) - Math.hypot(b.location.x - de.x, b.location.z - de.z))
    .slice(0, BOBINA.raios);
  return {
    mult: perto.length ? 1 : BOBINA.sozinho,
    feito: () => {
      flash(alvo.dimension, de, 9, 2);
      sound(alvo.dimension, "ambient.weather.lightning.impact", de, perto.length ? 0.3 : 0.18, 2);
      // sozinho, a descarga volta para dentro dele
      if (!perto.length) return raio(up(de, 0.9), up(alvo.location, 0.1), alvo.dimension);
      for (const e of perto) {
        raio(de, meio(e), alvo.dimension);
        const entrega = () => {
          if (!p.isValid || !living(e) || !comoTiro(1, () => dealDamage(e, dano * BOBINA.fracao, p, "magic", "tempestade"))) return;
          vaporTeste.raios.push({ de: alvo.id, para: e.id, dano: dano * BOBINA.fracao });
          if (vaporTeste.raios.length > 60) vaporTeste.raios.shift();
          semEmpurrao(e);
        };
        // o vizinho que o próprio tiro atravessou ainda está na janela
        system.runTimeout(() => {
          const desde = now() - (tiroEm.get(e.id) ?? -99);
          if (desde < 11) system.runTimeout(entrega, 11 - desde);
          else entrega();
        }, 2);
      }
    },
  };
});

function lancaBobina(u: Uso) {
  const p = u.p;
  const m = mira(p, BOBINA.mira);
  const o = olho(p);
  const alvo = m.alvo ? (visivel(p.dimension, o, m.ponto) ? m.alvo : undefined) : naLinha(p, o, m.dir, BOBINA.mira).alvo;
  const saida = boca(p, m.dir);
  const fim = alvo ? meio(alvo) : add(o, mul(m.dir, rayReach(p, o, m.dir, BOBINA.mira)));
  const v = sub(fim, saida);
  const n = Math.max(1, Math.ceil(Math.hypot(v.x, v.y, v.z) / BOBINA.passo));
  const carretel = u.efeito(vfx(p.dimension, efeito("tv_carretel"), saida, v));
  inclina(carretel, v);
  sound(p.dimension, "crossbow.shoot", saida, 0.9, 0.7);
  sound(p.dimension, "item.trident.throw", saida, 0.6, 1.4);
  let i = 0;
  u.sempre(() => {
    if (i >= n) return;
    i++;
    const destino = alvo && living(alvo) ? meio(alvo) : fim;
    const q = add(saida, mul(sub(destino, saida), i / n));
    leva(carretel, q, v);
    if (i < n) return;
    apaga(carretel);
    if (!alvo || !living(alvo) || !visivel(p.dimension, o, destino)) {
      vfx(p.dimension, efeito("tv_falha"), q, plano(v));
      sound(p.dimension, "random.anvil_land", q, 0.25, 2);
      return;
    }
    if (ferir(p, alvo, u.dano, BOBINA.postura) && living(alvo)) {
      semEmpurrao(alvo);
      prende(p, alvo);
    }
  });
}

registra(
  "bobina_presa",
  "Use antes de descarregar o rifle: a bobina fica presa no inimigo por 8 segundos, e cada tiro seu que o acerta solta um raio nos vizinhos. Se ele estiver sozinho, apanha um pouco mais.",
  (p) => {
    const u = comeca(p, "bobina_presa", { dura: 22, preparo: BOBINA.lanca });
    if (!u) return false;
    u.gesto();
    sound(p.dimension, "crossbow.loading.middle", p.location, 0.8, 0.8);
    u.passo(BOBINA.lanca, () => lancaBobina(u));
    return true;
  }
);

// ======================= Caldeira no Vermelho =======================
/** ticks dos tiros (intervalos cada vez menores), o jato e o fim; `tiro` é a parte de cada bala no dano total */
export const CALDEIRA = { tiros: [8, 16, 23, 29, 34, 38, 42, 45, 48, 50, 52, 54, 56, 58], jato: 64, dura: 76, tiro: 0.05, alcance: 24, cone: 5, cosseno: 0.7 };

registra(
  "caldeira",
  "Use quando puder ficar em cima do inimigo: o repetidor atira cada vez mais rápido, com você andando devagar, e termina num jato de vapor que empurra. A esquiva interrompe.",
  (p) => {
    const u = comeca(p, "caldeira", { dura: CALDEIRA.dura, preparo: CALDEIRA.tiros[0], esquivaEncerra: true });
    if (!u) return false;
    u.gesto();
    const seq = golpeParado(sequencia(p, "distancia", CALDEIRA.jato));
    const parte = u.dano * CALDEIRA.tiro;
    const devagar = () => {
      try {
        p.addEffect("slowness", 10, { amplifier: 1, showParticles: false });
      } catch {}
    };
    devagar();
    u.sempre((k) => void (k % 5 === 0 && devagar()));
    u.aoFim(() => {
      // só a lentidão curta, que é a desta técnica: uma de inimigo, mais longa, fica
      if (p.isValid && (p.getEffect("slowness")?.duration ?? 99) <= 10) p.removeEffect("slowness");
    });
    sound(p.dimension, "random.fizz", p.location, 0.7, 0.6);
    CALDEIRA.tiros.forEach((em, i) =>
      u.passo(em, () => {
        const m = mira(p, CALDEIRA.alcance);
        const o = olho(p);
        const { alvo, fim } = naLinha(p, o, m.dir, CALDEIRA.alcance);
        const saida = boca(p, m.dir);
        M.projetil(p.dimension, "bala", saida, add(o, mul(m.dir, fim)), 0.8);
        // o passo acelera no som também: cada tiro um pouco mais agudo, e a caldeira chiando junto
        sound(p.dimension, "firework.blast", saida, 0.55, 1.2 + i * 0.05);
        if (i % 3 === 0) sound(p.dimension, "random.fizz", saida, 0.25, 0.8 + i * 0.08);
        if (i % 2 === 0) flash(p.dimension, saida, 10, 2);
        const volta = plano(mul(m.dir, -1));
        if (alvo) {
          seq(alvo, parte, posturaTiro(alvo, 1.5));
          vfx(p.dimension, efeito("tv_tinido"), meio(alvo), volta);
        } else if (fim < CALDEIRA.alcance - 0.5) vfx(p.dimension, efeito("tv_tinido"), add(o, mul(m.dir, fim)), volta);
      })
    );
    u.passo(CALDEIRA.jato, () => {
      const dir = mira(p, CALDEIRA.cone).dir;
      const saida = boca(p, dir);
      sound(p.dimension, "random.fizz", saida, 1, 0.5);
      sound(p.dimension, "random.explode", saida, 0.45, 1.5);
      sound(p.dimension, "tile.piston.out", saida, 0.9, 0.6);
      const resto = u.dano * (1 - CALDEIRA.tiro * CALDEIRA.tiros.length);
      for (const e of noCone(p, dir, CALDEIRA.cone, CALDEIRA.cosseno)) {
        seq(e, resto, posturaTiro(e, 10), true);
        vfx(p.dimension, efeito("tv_escaldo"), e.location, plano(sub(p.location, e.location)), { tam: porte(e) });
        if (!arrastavel(e)) continue;
        const rumo = plano(sub(e.location, p.location));
        // depois do dano, que zera o empurrão no tick seguinte
        system.runTimeout(() => living(e) && empurra(e, rumo, 1.3, 0.3), 3);
      }
      flash(p.dimension, saida, 9, 3);
    });
    return true;
  }
);

// ======================= Arrastão =======================
export const ARRASTAO = { golpe: 12, dura: 24, alcance: 7, cosseno: 0.62, para: 2.5, postura: 20, passo: 0.6, efeitos: 7 };

registra(
  "arrastao",
  "Use para juntar um grupo: o cabo gira e puxa os inimigos leves à sua frente para perto de você. Os pesados e os chefes só apanham.",
  (p) => {
    const u = comeca(p, "arrastao", { dura: ARRASTAO.dura, preparo: ARRASTAO.golpe });
    if (!u) return false;
    u.gesto();
    for (const [em, tom] of [[3, 0.7], [7, 0.9], [10, 1.2]]) u.passo(em, () => sound(p.dimension, "item.trident.riptide_1", p.location, 0.35, tom));
    u.passo(ARRASTAO.golpe, () => {
      const dir = plano(mira(p, ARRASTAO.alcance).dir);
      sound(p.dimension, "item.trident.throw", p.location, 1, 0.6);
      sound(p.dimension, "tile.piston.in", p.location, 0.9, 0.7);
      const pegos = noCone(p, dir, ARRASTAO.alcance, ARRASTAO.cosseno);
      const puxados: Entity[] = [];
      for (const e of pegos) {
        if (!ferir(p, e, u.dano, ARRASTAO.postura) || !living(e)) continue;
        sound(e.dimension, "random.anvil_land", e.location, 0.3, 1.5);
        if (arrastavel(e) && !pesadoParaArpao(e)) puxados.push(e);
        else semEmpurrao(e);
      }
      // o clarão é um bloco de luz: só depois das conferências de visada
      flash(p.dimension, boca(p, dir), 8, 3);
      // teto de efeitos por uso, para cinco pessoas caberem no limite do servidor: cabo (com as garras) nos mais próximos
      // e, com o que sobrar, o atrito de quem é puxado
      const dist = (e: Entity) => Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z);
      const lado = (e: Entity) => ((e.location.z - p.location.z) * dir.x - (e.location.x - p.location.x) * dir.z) / (dist(e) || 1);
      const vistos = pegos.filter(living).sort((a, b) => dist(a) - dist(b)).slice(0, ARRASTAO.efeitos).sort((a, b) => lado(a) - lado(b));
      // cada cabo sai um pouco ao lado do vizinho e prende na cintura: sobra vão entre eles e a cabeça fica à vista
      const pontas = (i: number, j: number): [Vector3, Vector3] => {
        const o = pontaCabo(p, i);
        const d = (j - (vistos.length - 1) / 2) * Math.min(0.13, 0.4 / vistos.length);
        const de = { x: o.x - dir.z * d, y: o.y, z: o.z + dir.x * d };
        const v = sub(up(meio(vistos[j]), -0.3), de);
        const l = Math.hypot(v.x, v.y, v.z);
        // a ponta para na frente do corpo, não no meio dele
        return [de, add(de, mul(v, Math.max(0.3, l - 0.3) / (l || 1)))];
      };
      const cabos = vistos.map((e, j) => {
        const [de, ate] = pontas(0, j);
        return { e, c: u.efeito(vfx(p.dimension, efeito("tv_cabo"), de, sub(ate, de))) };
      });
      const liga = (i = 0) => {
        cabos.forEach((x, j) => {
          if (!living(x.e)) return apaga(x.c);
          estica(x.c, ...pontas(i, j));
          // de perto as garras encolhem
          try {
            x.c?.setProperty("fendas:rola", dist(x.e) < 4 ? 1 : 0);
          } catch {}
        });
      };
      liga();
      // atrito nos pés de quem é puxado; o mesmo efeito fica no chão e vira o sulco que esfria
      const raspas = new Map<Entity, Entity | undefined>();
      const paraMim = (e: Entity) => plano(sub(p.location, e.location));
      u.aoFim((motivo) => {
        if (motivo !== "fim") raspas.forEach((r) => apaga(r));
      });
      u.sempre((k) => {
        // o dano do jogo empurra no tick seguinte: o puxão começa depois dele, aos passos, para o cabo encurtar junto
        const desde = k - ARRASTAO.golpe - 2;
        if (desde === 0) {
          for (const e of puxados.filter((x) => living(x) && dist(x) > ARRASTAO.para + 0.5).sort((a, b) => dist(a) - dist(b)).slice(0, ARRASTAO.efeitos - cabos.length))
            raspas.set(e, vfx(p.dimension, efeito("tv_atrito"), e.location, paraMim(e)));
        }
        for (const [e, r] of raspas) {
          if (!living(e)) apaga(r);
          else if (desde < 8) leva(r, e.location, paraMim(e));
        }
        if (desde >= 0 && desde < 8) {
          for (const e of puxados) {
            if (!living(e) || !visivel(p.dimension, olho(p), meio(e))) continue;
            // jogador (PvP) leva um tranco só: a função dele é um empurrão, não um passo
            if (e.typeId === "minecraft:player" && desde > 0) continue;
            const d = Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z);
            if (d > ARRASTAO.para) puxaAte(p, e, e.typeId === "minecraft:player" ? d - ARRASTAO.para : Math.min(ARRASTAO.passo, d - ARRASTAO.para));
          }
          if (desde === 0 && puxados.length) sound(p.dimension, "item.trident.return", p.location, 0.8, 0.8);
        }
        // depois do puxão deste tick: o cabo mede a posição nova
        if (k < ARRASTAO.golpe + 10) liga(k - ARRASTAO.golpe);
        else if (k === ARRASTAO.golpe + 10) cabos.forEach((x) => apaga(x.c));
      });
    });
    return true;
  }
);

// ======================= Três Passos =======================
/**
 * `lanca`/`cai`: tick em que cada granada sai e em que estoura no fim do arco. Sem alvo, a 5, 9 e 13 blocos; com alvo
 * travado, nele e além em passos curtos, para as três o alcançarem (a 4 blocos, só a primeira chegaria nele).
 */
export const PASSOS = { lanca: [6, 11, 16], cai: [20, 31, 42], dist: [5, 9, 13], alem: 0.8, raio: 3, corpo: 0.3, dura: 46, postura: 14, maximo: 22, sobe: 25, porte: [0.75, 1, 1.35] };
export const passosTeste = { estouros: [] as Vector3[] };

/** quanto falta de `c` até o corpo (dos pés à cabeça, com a largura) */
function ateCorpo(e: Entity, c: Vector3): number {
  const y = Math.max(e.location.y, Math.min(e.getHeadLocation().y + 0.3, c.y));
  return Math.max(0, Math.hypot(Math.hypot(e.location.x - c.x, e.location.z - c.z), y - c.y) - PASSOS.corpo);
}

function estoura(u: Uso, c: Vector3, seq: ReturnType<typeof sequencia>, i: number) {
  const p = u.p;
  const dim = p.dimension;
  passosTeste.estouros.push(c);
  if (passosTeste.estouros.length > 30) passosTeste.estouros.shift();
  // três tamanhos crescentes de fogo e coroa de latão; o anel do chão é sempre o do raio do dano
  // o anel e a fuligem vão na mesma malha, e só se estourou rente ao chão (`rola` = 1 os esconde)
  const noAr = Math.abs(c.y - chao(dim, c, 3).y) >= 0.45;
  vfx(dim, efeito(i === 2 ? "tv_estouro3" : "tv_estouro"), up(c, -0.25), aimDir(p), { tam: PASSOS.porte[i], rola: noAr ? 1 : 0 });
  sound(dim, "random.explode", c, 0.8, 1.25 - i * 0.2);
  sound(dim, "random.anvil_land", c, 0.3, 0.7);
  for (const e of inimigos(p, c, PASSOS.raio + 2.5)) {
    if (!living(e) || ateCorpo(e, c) > PASSOS.raio) continue;
    if (![meio(e), e.getHeadLocation(), up(e.location, 0.3)].some((q) => visivel(dim, c, q))) continue;
    seq(e, u.dano / 3, posturaTiro(e, PASSOS.postura));
    if (!arrastavel(e)) continue;
    const rumo = plano(sub(e.location, c));
    system.runTimeout(() => living(e) && empurra(e, rumo, 0.45, 0.22), 3);
  }
  flash(dim, c, 13, 3);
}

registra(
  "tres_passos",
  "Use contra quem está longe ou em fila: três granadas caem cada vez mais adiante. Com o inimigo travado, a primeira cai nele e as outras logo atrás, e as três o alcançam.",
  (p) => {
    const u = comeca(p, "tres_passos", { dura: PASSOS.dura, preparo: PASSOS.lanca[0] });
    if (!u) return false;
    u.gesto();
    const seq = golpeParado(sequencia(p, "distancia"));
    sound(p.dimension, "crossbow.loading.end", p.location, 0.9, 0.7);
    // o rumo e as distâncias são os da primeira: as outras seguem na mesma direção
    let plan: { dir: Vector3; dist: number[]; base: Vector3; alvo?: Vector3 } | undefined;
    PASSOS.lanca.forEach((em, i) =>
      u.passo(em, () => {
        if (!plan) {
          const m = mira(p, PASSOS.maximo);
          if (m.alvo) {
            const v = sub(m.alvo.location, p.location);
            const d = Math.min(PASSOS.maximo, Math.hypot(v.x, v.z));
            plan = { dir: plano(v), dist: [d, d + PASSOS.alem, d + 2 * PASSOS.alem], base: { ...p.location }, alvo: { ...m.alvo.location } };
          } else plan = { dir: plano(m.dir), dist: PASSOS.dist, base: { ...p.location } };
        }
        const { dir, dist, base, alvo } = plan;
        const quer = { x: base.x + dir.x * dist[i], y: alvo?.y ?? base.y, z: base.z + dir.z * dist[i] };
        const fim = up(i === 0 && alvo ? alvo : chao(p.dimension, quer, 5), 0.2);
        // o cano do morteiro sobe PASSOS.sobe graus no disparo, e o arco sai nessa mesma inclinação
        const sobe = Math.tan((PASSOS.sobe * Math.PI) / 180);
        const cano = norm({ x: dir.x, y: sobe, z: dir.z });
        const saida = boca(p, cano);
        const voo = PASSOS.cai[i] - em;
        // parábola cuja saída faz PASSOS.sobe graus: 4·alto = subida do começo menos o desnível
        const alto = Math.max(0.15, (Math.hypot(fim.x - saida.x, fim.z - saida.z) * sobe - (fim.y - saida.y)) / 4);
        const onde = (s: number): Vector3 => up(add(saida, mul(sub(fim, saida), s)), 4 * alto * s * (1 - s));
        const g = u.efeito(vfx(p.dimension, efeito("tv_granada"), saida, dir));
        sound(p.dimension, "firework.large_blast", saida, 0.8, 0.6 + i * 0.12);
        sound(p.dimension, "tile.piston.out", saida, 0.6, 0.8);
        // o primeiro trecho sai do olho: encostado na parede, a granada estoura do lado de cá
        let antes = olho(p);
        // o rastro de pavio: um efeito só, que desenha a própria parábola e vai queimando atrás da granada
        const pavio = vfx(p.dimension, efeito(`tv_pavio${i}`), saida, sub(fim, saida));
        try {
          pavio?.setProperty("fendas:longe", Math.min(64, Math.hypot(fim.x - saida.x, fim.z - saida.z)));
          pavio?.setProperty("fendas:rola", Math.max(-180, Math.min(180, fim.y - saida.y)));
        } catch {}
        let t = 0;
        let acabou = false;
        u.sempre(() => {
          if (acabou) return;
          t++;
          let q = onde(t / voo);
          const passo = sub(q, antes);
          const l = Math.hypot(passo.x, passo.y, passo.z);
          const bateu = l > 0.01 ? raioBloco(p.dimension, antes, passo, l, { includePassableBlocks: false }) : undefined;
          if (bateu) q = add(bateu.ponto, mul(passo, -0.3 / l));
          antes = q;
          leva(g, q, dir);
          // bateu antes: o pavio para onde a granada parou
          if (bateu && t < voo) {
            try {
              pavio?.setProperty("fendas:inclina", (90 * t) / voo);
            } catch {}
          }
          if (bateu || t >= voo) {
            acabou = true;
            apaga(g);
            return estoura(u, q, seq, i);
          }
          // aviso de onde vai cair
          if (t === voo - 6) vfx(p.dimension, efeito("tv_mira"), up(fim, 0.05), dir);
        });
      })
    );
    return true;
  }
);
