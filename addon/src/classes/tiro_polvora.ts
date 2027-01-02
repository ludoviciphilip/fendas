/**
 * Técnicas da pólvora (0.16.13): mosquete, bacamarte, pistola e revólver. Efeitos: prefixo `tp_` (scripts/vfx_tiro_polvora.py).
 * Tempos em ticks; os clipes (art/blockbench/build_player_tiro_polvora.py) e o gesto na mão (art/armas/tiro_fp_polvora.py)
 * batem com eles.
 */
import { Dimension, Entity, MolangVariableMap, Player, Vector3, system } from "@minecraft/server";
import { aparar, hurtHooks } from "../combat/combat";
import * as M from "../combat/distancia_modelo";
import { lockTarget } from "../combat/lockon";
import { getRT, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { flash } from "../core/light";
import { add, living, mul, norm, now, semEmpurrao, sound, sub, up } from "../core/util";
import { Vfx, apaga, vfx } from "../core/vfx";
import { sinalDoGesto } from "../combat/anim";
import { ganchos } from "../magia/ganchos_adivinha";
import { freios } from "../magia/freios";
import { Uso, arrastavel, chao, chefe, clipeDaArma, comeca, empurra, enemiesAlong, ferir, forte, inimigos, mira, olho, posturaTiro, rayReach, registra, semQueda, sequencia, visivel } from "./tiro_util";

/** números de cada técnica: os testes leem daqui */
export const POLVORA = {
  baioneta: { dura: 34, preparo: 6, investe: 6, para: 1.7, alcance: 6, estocada: 14, tiro: 24, parte: 0.35, alcanceLamina: 2.8, encostado: 2.2 },
  chao: { dura: 28, preparo: 7, tiro: 7, sobe: 5, raio: 4, semQueda: 140 },
  palavra: { dura: 12, preparo: 3, tiro: 4, alcance: 22, postura: 28, atordoa: 40 },
  nomes: { dura: 56, marcar: 24, primeiro: 26, entre: 4, alcance: 22, largura: 0.6 },
};

/** investida da baioneta, um impulso só: h = fator x distância, com o y abaixo (medido no servidor, linear até h 1,2) */
export const IMPULSO_INVESTIDA = { y: 0.2, fator: 0.27 };
/** multiplica a velocidade vertical do Chão de Pólvora; a altura real ainda não foi medida no servidor */
export const FATOR_SALTO = 1;

// ------------------------------------------------------------------ comum
/** para os testes: o que cada técnica fez por último */
export const polvoraTeste = { marcas: new Map<string, string[]>(), tiros: [] as { alvo: string; t: number; perdeu: boolean }[], efeitos: [] as string[], alto: 0 };
const anota_efeito = (q: string) => {
  polvoraTeste.efeitos.push(q);
  if (polvoraTeste.efeitos.length > 60) polvoraTeste.efeitos.shift();
};

/** meio do corpo, onde a bala vai */
const meio = (e: Entity): Vector3 => {
  try {
    return up(e.location, Math.min(1.6, e.getAABB().extent.y * 1.15));
  } catch {
    return up(e.location, 1);
  }
};
const deitado = (d: Vector3): Vector3 => {
  const l = Math.hypot(d.x, d.z);
  return l > 0.01 ? { x: d.x / l, y: 0, z: d.z / l } : { x: 0, y: 0, z: 1 };
};
const distPlana = (a: Vector3, b: Vector3) => Math.hypot(a.x - b.x, a.z - b.z);
const pertoDe = (p: Player, o: Vector3) => (a: Entity, b: Entity) => distPlana(a.location, o) - distPlana(b.location, o);

/** de onde a bala visível sai (a boca do cano na mão, em 1ª pessoa): [para o lado, para baixo] do olho, medido nas folhas */
const BOCA: Record<string, [number, number]> = {
  "fendas:mosquete": [0.22, 0.4],
  "fendas:bacamarte": [0.22, 0.4],
  "fendas:pistola": [0.2, 0.32],
  "fendas:revolver_engrenagens": [0.15, 0.25],
};
const boca_da = (p: Player, arma: string, d: Vector3): Vector3 => {
  const o = p.getHeadLocation();
  const [lado, baixo] = BOCA[arma];
  return { x: o.x + d.x * 1.25 - d.z * lado, y: o.y + d.y * 1.25 - baixo, z: o.z + d.z * 1.25 + d.x * lado };
};
/** onde o tiro pega no corpo: na altura da arma, para o cano sair na horizontal contra quem está no mesmo chão */
const peitoDe = (p: Player, e: Entity, abaixo: number): Vector3 => {
  const y = p.getHeadLocation().y - abaixo;
  return { x: e.location.x, y: Math.max(e.location.y + 0.5, Math.min(e.location.y + Math.max(0.6, meio(e).y - e.location.y + 0.45), y)), z: e.location.z };
};
/**
 * Para onde o cano aponta: o clipe de 3ª pessoa gira o braço até lá (e o modelo de 1ª inclina de leve). Usa a direção ditada
 * que o jogo já leva ao cliente (`fendas:jorro_x/y`, parada enquanto `fendas:jorro` é 0).
 */
function apontaCano(p: Player, d: Vector3) {
  try {
    p.setProperty("fendas:jorro_x", Math.max(-90, Math.min(90, (-Math.atan2(d.y, Math.hypot(d.x, d.z)) * 180) / Math.PI)));
    p.setProperty("fendas:jorro_y", Math.max(-180, Math.min(180, (Math.atan2(-d.x, d.z) * 180) / Math.PI)));
  } catch {} // jogador sem as propriedades (mundo antigo)
}
/**
 * Disparo (ou estocada): o modelo na mão acende o efeito preso ao cano. É o mesmo sinal do gesto repetido (`fendas:act_n`
 * muda sem `fendas:act` mudar), que o attachable lê como "agora".
 */
function dispara(u: Uso, qual: string) {
  anota_efeito(qual);
  sinalDoGesto(u.p, clipeDaArma(u.tec.arma));
}
/** efeito solto no mundo, que some com o uso */
function solto(u: Uso, qual: Vfx, pos: Vector3, dir: Vector3, tam = 1) {
  anota_efeito(qual);
  return u.efeito(vfx(u.p.dimension, qual, pos, dir, { tam }));
}
/** efeito que acaba sozinho mesmo depois do fim normal do uso (o que fica no ar); interrompido, some junto */
function fica(u: Uso, qual: Vfx, pos: Vector3, dir: Vector3, tam = 1) {
  anota_efeito(qual);
  const e = vfx(u.p.dimension, qual, pos, dir, { tam });
  u.aoFim((motivo) => {
    if (motivo !== "fim") apaga(e);
  });
  return e;
}
/** efeito esticado (`fendas:longe`), deitado no rumo `d` quando ele sobe ou desce */
function estica(e: Entity | undefined, longe: number, d?: Vector3) {
  try {
    if (d) e?.setProperty("fendas:inclina", (-Math.atan2(d.y, Math.hypot(d.x, d.z)) * 180) / Math.PI);
    e?.setProperty("fendas:longe", Math.max(0, Math.min(64, longe)));
  } catch {}
}
/**
 * Só o desenho da Palavra Final: a ponta do risco desce o bastante para, em 1ª pessoa, não tocar um círculo de 3% da altura
 * da tela em volta da mira (a bala e o dano seguem em `fim`).
 */
function abaixoDaMira(p: Player, o: Vector3, fim: Vector3): Vector3 {
  const v = p.getViewDirection();
  const h = Math.max(0.01, Math.hypot(v.x, v.z));
  const cima = { x: (-v.x * v.y) / h, y: h, z: (-v.z * v.y) / h }; // o "para cima" da tela
  const r = sub(fim, o);
  const dist = Math.max(0, r.x * v.x + r.y * v.y + r.z * v.z);
  const sobra = r.x * cima.x + r.y * cima.y + r.z * cima.z + RISCO_MIRA.fixo + dist * RISCO_MIRA.porBloco;
  // de longe o risco é fino: descer mais que isto faria o tiro parecer errado para quem olha de fora
  return sobra > 0 ? sub(fim, mul(cima, Math.min(sobra, 0.45))) : fim;
}
const RISCO_MIRA = { fixo: 0.1, porBloco: 0.048 };
/** estampido próprio: sem o gesto da arma comum, que tomaria o lugar do clipe da técnica */
function estampido(p: Player, boca: Vector3, grave: number, volume = 1) {
  const dim = p.dimension;
  sound(dim, "firework.large_blast", boca, volume, grave);
  sound(dim, "random.explode", boca, volume * 0.45, grave * 1.5);
  flash(dim, boca, 12, 2);
}

// ------------------------------------------------------------------ golpes
/** o jogo descarta um dano que chegue menos que isto (ticks) depois do anterior no mesmo alvo */
const JANELA = 10;
/*
 * Todo dano dá um tranco do próprio jogo, e só o clearVelocity no mesmo tick o segura (visto no servidor). Todo golpe daqui
 * é segurado; o empurrão que queremos (só em comum e forte) vem depois, num system.run.
 */
function bate(p: Player, e: Entity, dano: number, postura: number): boolean {
  const foi = ferir(p, e, dano, postura);
  if (foi) semEmpurrao(e);
  return foi;
}
/** vários tiros no mesmo alvo: o primeiro sai na hora; os que caem dentro da janela são somados e saem quando ela abre */
function porJanelas(p: Player) {
  const seq = sequencia(p, "distancia");
  const deve = new Map<string, { e: Entity; d: number; post: number; ult: number }>();
  const entrega = (q: { e: Entity; d: number; post: number; ult: number }) => {
    if (!q.d || !p.isValid || !living(q.e) || now() - q.ult < JANELA) return;
    const [d, post] = [q.d, q.post];
    q.d = q.post = 0;
    q.ult = now();
    if (seq(q.e, d, post, true)) semEmpurrao(q.e);
  };
  return (e: Entity, d: number, postura: number) => {
    let q = deve.get(e.id);
    if (!q) deve.set(e.id, (q = { e, d: 0, post: 0, ult: -99 }));
    q.d += d;
    q.post += postura;
    const falta = q.ult + JANELA - now();
    const g = q;
    if (falta <= 0) entrega(g);
    else system.runTimeout(() => entrega(g), falta);
  };
}

// ------------------------------------------------------------------ quem perde o golpe
/** quem levou a Palavra Final (ou caiu com o Chão de Pólvora) fica sem agir até este tick */
const calados = new Map<string, number>();
export const preparando = (e: Entity) => ganchos.preparo?.(e) !== undefined;
let ligado = false;
/** o mesmo freio do medo e da miragem: a IA larga o golpe em curso, baixa a guarda e volta sozinha depois (ligado no 1º uso) */
function cala(e: Entity, ticks: number) {
  if (!ligado) {
    ligado = true;
    const antes = freios.distraido;
    freios.distraido = (x) => !!antes?.(x) || now() < (calados.get(x.id) ?? 0);
  }
  if (calados.size > 40) calados.clear();
  calados.set(e.id, now() + ticks);
}
// golpe que já estava agendado quando a palavra chegou também não sai
hurtHooks.push((ev) => {
  const quem = ev.damageSource.damagingEntity;
  if (quem && now() < (calados.get(quem.id) ?? 0)) ev.cancel = true;
});
/** interrompe como o parry (combat.ts aparar: postura quebrada, cambaleio e guarda aberta) e solta o golpe que vinha */
function interrompe(e: Entity) {
  cala(e, POLVORA.palavra.atordoa);
  try {
    e.setProperty("fendas:acao", 0);
  } catch {} // inimigo do próprio jogo: não tem ação
  aparar(e);
  sound(e.dimension, "item.shield.block", e.location, 1, 1.5);
  sound(e.dimension, "random.anvil_land", e.location, 0.6, 1.8);
}

// ------------------------------------------------------------------ Baioneta Calada
/** há parede ou beirada logo adiante? (pés e peito; chão até um bloco abaixo) */
function barrado(p: Player, dir: Vector3, passo: number): boolean {
  const dim = p.dimension;
  const L = p.location;
  for (const y of [0.45, 1.5]) if (rayReach(p, up(L, y), dir, passo + 0.6) < passo + 0.6) return true;
  const q = add(L, mul(dir, passo + 0.45));
  return ![-0.2, -1.2].some((y) => {
    const b = dim.getBlock({ x: Math.floor(q.x), y: Math.floor(L.y + y), z: Math.floor(q.z) });
    return !!b && !b.isAir && !b.isLiquid;
  });
}
/** quanto dá para investir sem bater em parede, cair de beirada nem encostar além do preciso num inimigo */
function caminho(p: Player, dir: Vector3, max: number, para: number): number {
  const dim = p.dimension;
  const L = p.location;
  let livre = max;
  for (const y of [0.45, 1.5]) livre = Math.min(livre, rayReach(p, up(L, y), dir, max + 0.6) - 0.6);
  for (let d = 0.4; d <= livre + 0.45; d += 0.4) {
    const q = add(L, mul(dir, d));
    const temChao = [-0.2, -1.2].some((y) => {
      const b = dim.getBlock({ x: Math.floor(q.x), y: Math.floor(L.y + y), z: Math.floor(q.z) });
      return !!b && !b.isAir && !b.isLiquid;
    });
    if (!temChao) {
      livre = Math.min(livre, d - 0.7);
      break;
    }
  }
  for (const e of inimigos(p, L, max + para)) {
    const v = sub(e.location, L);
    const adiante = v.x * dir.x + v.z * dir.z;
    if (adiante > 0 && Math.abs(v.x * dir.z - v.z * dir.x) < 1 && Math.abs(v.y) < 2) livre = Math.min(livre, adiante - para);
  }
  return Math.max(0, livre);
}
function baioneta(p: Player): boolean {
  const C = POLVORA.baioneta;
  const u = comeca(p, "baioneta", { dura: C.dura, preparo: C.preparo, esquivaEncerra: true });
  if (!u) return false;
  u.gesto();
  const travado = lockTarget(p);
  const dir = deitado(travado && living(travado) ? sub(travado.location, p.location) : mira(p, C.alcance + 2).dir);
  const de = { ...p.location };
  const golpe = porJanelas(p);
  let parou = false;
  let ferido: Entity | undefined;
  const para = () => {
    if (parou) return;
    parou = true;
    try {
      p.clearVelocity();
    } catch {}
  };
  u.aoFim(para);
  apontaCano(p, dir);
  u.passo(2, () => {
    sound(p.dimension, "armor.equip_iron", p.location, 0.9, 1.3);
    sound(p.dimension, "fire.ignite", p.location, 0.7, 0.7); // a lâmina esquenta
  });
  u.passo(C.investe, () => sound(p.dimension, "item.trident.throw", p.location, 0.8, 0.8));
  // um impulso só (empurrar a cada tick anda bem menos e sai aos trancos); a distância é conferida antes
  let vai = 0;
  u.passo(C.investe, () => {
    vai = caminho(p, dir, C.alcance, C.para);
    if (vai < 0.3) return para();
    try {
      const h = vai * IMPULSO_INVESTIDA.fator;
      p.applyImpulse({ x: dir.x * h, y: IMPULSO_INVESTIDA.y, z: dir.z * h });
      // o risco no chão, do tamanho do caminho que foi conferido
      estica(solto(u, "tp_risco", up(chao(p.dimension, p.location, 2), 0.03), dir), vai);
    } catch {
      para();
    }
  });
  u.sempre((k) => {
    if (parou || k <= C.investe || k >= C.estocada) return;
    // chegou, há parede ou beirada logo adiante, ou um inimigo entrou na frente: para uma vez
    const perto = inimigos(p, p.location, C.para + 1).some((e) => {
      const v = sub(e.location, p.location);
      const d = Math.hypot(v.x, v.z);
      return d < C.para && (d < 0.4 || (v.x * dir.x + v.z * dir.z) / d > 0.4) && Math.abs(v.y) < 2;
    });
    if (perto || distPlana(p.location, de) >= vai - 0.2 || barrado(p, dir, 0.3)) para();
  });
  u.passo(C.estocada, () => {
    para();
    const peito = up(p.location, 1.2);
    const alvo0 = travado && living(travado) ? travado : undefined;
    const d = alvo0 ? norm(sub(meio(alvo0), peito)) : dir;
    apontaCano(p, dir);
    dispara(u, "tp_estocada");
    sound(p.dimension, "item.trident.hit", p.location, 0.9, 1.4);
    const perto = inimigos(p, p.location, C.alcanceLamina + 2);
    const alvos = enemiesAlong(p.dimension, peito, d, C.alcanceLamina, 0.7, p)
      .filter((e) => perto.includes(e) && visivel(p.dimension, peito, meio(e)))
      .sort(pertoDe(p, p.location));
    const e = alvo0 && alvos.includes(alvo0) ? alvo0 : alvos[0];
    if (!e) return;
    ferido = e;
    solto(u, "tp_furo", add(meio(e), mul(d, -0.4)), d, 1.1);
    golpe(e, u.dano * C.parte, posturaTiro(e, 10));
  });
  u.passo(C.tiro, () => {
    const o = olho(p);
    const vale = (e: Entity) => living(e) && visivel(p.dimension, o, meio(e));
    // o mesmo da estocada; se ela não pegou ninguém, só quem estiver encostado à frente
    const e =
      ferido && vale(ferido) && distPlana(ferido.location, p.location) <= C.alcanceLamina + 1
        ? ferido
        : inimigos(p, p.location, C.encostado)
            .filter((x) => vale(x) && (x.location.x - p.location.x) * dir.x + (x.location.z - p.location.z) * dir.z > 0)
            .sort(pertoDe(p, p.location))[0];
    if (!e) return sound(p.dimension, "random.click", p.location, 0.7, 0.8);
    const q = peitoDe(p, e, 0.4);
    const d = norm(sub(q, up(o, -0.4))); // da altura da arma: cano na horizontal contra quem está no mesmo chão
    apontaCano(p, d);
    dispara(u, "tp_estouro");
    estampido(p, boca_da(p, "fendas:mosquete", d), 0.9);
    solto(u, "tp_flor", add(meio(e), mul(d, -0.45)), d);
    golpe(e, u.dano * (1 - C.parte), posturaTiro(e, 20));
    system.run(() => {
      if (living(e) && arrastavel(e)) empurra(e, dir, forte(e) ? 0.3 : 0.8, 0.2);
    });
  });
  return true;
}

// ------------------------------------------------------------------ Chão de Pólvora
/** blocos livres acima da cabeça, até `max` (os quatro cantos do corpo) */
function folga(p: Player, max: number): number {
  const L = p.location;
  const topo = L.y + 1.8;
  for (let y = Math.floor(topo); y <= topo + max + 1; y++)
    for (const dx of [-0.3, 0.3])
      for (const dz of [-0.3, 0.3]) {
        const b = p.dimension.getBlock({ x: Math.floor(L.x + dx), y, z: Math.floor(L.z + dz) });
        if (b && !b.isAir && !b.isLiquid && !/light_block|fendas:luz/.test(b.typeId)) return Math.max(0, Math.min(max, y - topo));
      }
  return max;
}
/** no chão de verdade: logo depois de um teleporte o jogo ainda diz isOnGround, então confere o bloco sob os pés */
export function firme(p: Player): boolean {
  if (!p.isOnGround) return false;
  const L = p.location;
  return [0.1, 0.6].some((dy) =>
    [-0.3, 0.3].some((dx) =>
      [-0.3, 0.3].some((dz) => {
        const b = p.dimension.getBlock({ x: Math.floor(L.x + dx), y: Math.floor(L.y - dy), z: Math.floor(L.z + dz) });
        return !!b && !b.isAir && !b.isLiquid && !/light_block|fendas:luz/.test(b.typeId);
      }),
    ),
  );
}
/** velocidade de subida que leva o corpo a `alto` blocos (gravidade e arrasto do jogo) */
export function velocidadePara(alto: number): number {
  const sobe = (v: number) => {
    let y = 0;
    while (v > 0) {
      y += v;
      v = (v - 0.08) * 0.98;
    }
    return y;
  };
  let [a, b] = [0, 2];
  for (let i = 0; i < 20; i++) {
    const m = (a + b) / 2;
    if (sobe(m) < alto) a = m;
    else b = m;
  }
  return a;
}
/** os tufos do Chão de Pólvora: duas rodas de partícula, sempre de frente para quem olha */
export const TUFOS = [
  { quantos: 8, raio: 1.4, meio: 0.82, deriva: 0.35 },
  { quantos: 14, raio: 2.9, meio: 0.74, deriva: 0.5 },
];
function fumaca(dim: Dimension, solo: Vector3) {
  anota_efeito("tp_fumaca");
  for (const roda of TUFOS)
    for (let i = 0; i < roda.quantos; i++) {
      const a = (2 * Math.PI * (i + roda.raio / 3)) / roda.quantos;
      try {
        const v = new MolangVariableMap();
        v.setFloat("variable.r", roda.meio);
        v.setFloat("variable.dx", Math.sin(a) * roda.deriva);
        v.setFloat("variable.dz", Math.cos(a) * roda.deriva);
        dim.spawnParticle("fendas:tp_fumaca", { x: solo.x + Math.sin(a) * roda.raio, y: solo.y + roda.meio * 0.8, z: solo.z + Math.cos(a) * roda.raio }, v);
      } catch {} // chunk fora do alcance
    }
}
function chaoDePolvora(p: Player): boolean {
  const C = POLVORA.chao;
  if (!firme(p)) return false;
  const u = comeca(p, "coice_chao", { dura: C.dura, preparo: C.preparo });
  if (!u) return false;
  u.gesto();
  apontaCano(p, mira(p, 16).dir);
  u.passo(2, () => {
    sound(p.dimension, "random.click", p.location, 0.8, 0.7);
    sound(p.dimension, "fire.ignite", p.location, 0.8, 1.3); // o rastilho
    // a roda de pólvora já mostra até onde o tiro pega
    solto(u, "tp_rastilho", up(chao(p.dimension, p.location, 2), 0.03), deitado(p.getViewDirection()));
  });
  u.passo(C.tiro, () => {
    const dim = p.dimension;
    const c = { ...p.location };
    const f = deitado(p.getViewDirection());
    // o cano aponta para o chão à frente dos pés
    const boca = add(c, { x: f.x * 0.55, y: 0.55, z: f.z * 0.55 });
    dispara(u, "tp_estouro");
    const solo = chao(dim, c, 2);
    solto(u, "tp_chao", up(solo, 0.04), f);
    solto(u, "tp_coroa", up(solo, 0.05), f);
    fica(u, "tp_rasteira", up(solo, 0.02), f);
    fumaca(dim, solo);
    sound(dim, "mob.blaze.shoot", c, 0.6, 0.6);
    semQueda(p, C.semQueda);
    const alto = folga(p, C.sobe);
    polvoraTeste.alto = alto;
    for (const e of inimigos(p, c, C.raio + 0.5)) {
      if (distPlana(e.location, c) > C.raio || Math.abs(e.location.y - c.y) > 2.5 || !visivel(dim, up(c, 0.6), meio(e))) continue;
      const fora = deitado(sub(e.location, c));
      bate(p, e, u.dano, 30);
      if (!living(e) || !arrastavel(e)) continue; // chefe: só o dano e a postura
      const pesado = forte(e);
      if (!pesado) {
        cala(e, 30);
        aparar(e); // caído: cambaleia e perde o golpe que armava
      }
      system.run(() => {
        if (living(e)) empurra(e, fora, pesado ? 0.35 : 0.8, pesado ? 0.15 : 0.42);
      });
    }
    // o clarão por último: a luz é um bloco de verdade, e a conta de parede de cima não pode esbarrar nela
    estampido(p, boca, 0.75, 1.2);
    if (alto < 0.5) return; // teto colado na cabeça: só o tiro
    try {
      p.applyKnockback({ x: 0, z: 0 }, velocidadePara(alto) * FATOR_SALTO);
    } catch {
      return;
    }
    solto(u, "tp_subida", up(chao(dim, c, 2), 0.02), f); // a poeira fica no chão, de onde ele saiu
  });
  return true;
}

// ------------------------------------------------------------------ Palavra Final
function palavraFinal(p: Player): boolean {
  const C = POLVORA.palavra;
  const u = comeca(p, "tiro_quebra", { dura: C.dura, preparo: C.preparo });
  if (!u) return false;
  u.gesto();
  apontaCano(p, mira(p, 16).dir);
  sound(p.dimension, "random.click", p.location, 0.9, 1.6);
  u.passo(C.tiro, () => {
    const dim = p.dimension;
    const o = olho(p);
    const m = mira(p, C.alcance);
    const L = rayReach(p, o, m.dir, C.alcance);
    const perto = inimigos(p, o, C.alcance + 2);
    const e = enemiesAlong(dim, o, m.dir, L, 0.55, p)
      .filter((x) => perto.includes(x) && visivel(dim, o, meio(x)))
      .sort(pertoDe(p, o))[0];
    const fim = e ? peitoDe(p, e, 0.25) : add(o, mul(m.dir, L));
    const d = norm(sub(fim, o)); // do olho ao alvo
    const boca = boca_da(p, "fendas:pistola", d);
    apontaCano(p, d);
    dispara(u, "tp_boca");
    M.projetil(dim, "bala", boca, fim, 1.2);
    // um único risco escuro e dourado, do cano até onde a bala para
    const ponta = abaixoDaMira(p, o, fim);
    const rumo = norm(sub(ponta, boca));
    estica(fica(u, "tp_traco", boca, rumo), Math.hypot(ponta.x - boca.x, ponta.y - boca.y, ponta.z - boca.z), rumo);
    estampido(p, boca, 1.7);
    if (!e) return;
    const armava = preparando(e);
    const peito = add(meio(e), mul(m.dir, -0.5));
    // armando golpe, a postura é o dobro da do tiro da pistola (14), também em chefe
    bate(p, e, u.dano, armava ? C.postura : C.postura / 2);
    // o lacre de cera que se parte; no meio de um golpe ele estoura em ouro (menor no chefe, que continua batendo)
    sound(dim, "random.glass", peito, 0.35, 0.6);
    if (!armava || !living(e)) return void fica(u, "tp_lacre", peito, m.dir);
    fica(u, "tp_selo", peito, m.dir, chefe(e) ? 0.85 : 1);
    if (chefe(e) || e.typeId === "minecraft:player") return sound(dim, "random.anvil_land", e.location, 0.4, 1.3);
    interrompe(e);
  });
  return true;
}

// ------------------------------------------------------------------ Seis Nomes
function marca(p: Player, e: Entity, quantas: number) {
  try {
    const v = new MolangVariableMap();
    v.setFloat("variable.n", quantas);
    v.setFloat("variable.g", (system.currentTick >> 1) % 8); // o tambor gira
    // acima da cabeça, para não tapar o rosto
    p.spawnParticle("fendas:tp_marca", up(e.getHeadLocation(), 0.62), v);
  } catch {}
}
function seisNomes(p: Player): boolean {
  const C = POLVORA.nomes;
  const u = comeca(p, "seis_nomes", { dura: C.dura, preparo: C.marcar, esquivaEncerra: true });
  if (!u) return false;
  u.gesto();
  apontaCano(p, mira(p, 16).dir);
  const marcados: Entity[] = []; // quem tem marca, na ordem
  let fila: Entity[] = []; // as seis balas
  let tiro = 0;
  const golpe = porJanelas(p);
  // o tambor na arma acende pela conta das marcas: vai no `fendas:jorro_longe`, sem uso enquanto não há jorro
  const tambor = (n: number) => {
    try {
      p.setProperty("fendas:jorro_longe", n);
    } catch {} // jogador sem a propriedade (mundo antigo)
  };
  const nomes = () => {
    const lista = fila.length ? fila : marcados;
    polvoraTeste.marcas.set(p.id, lista.map((e) => e.id));
    tambor(lista.length);
  };
  u.aoFim(() => tambor(0));
  nomes();
  const anota = (e: Entity) => {
    marcados.push(e);
    nomes();
    sound(p.dimension, "random.click", p.location, 0.8, 0.9 + marcados.length * 0.16);
  };
  u.sempre((k) => {
    if (k > C.marcar || marcados.length >= 6) return;
    const alvo = lockTarget(p);
    if (alvo && living(alvo)) {
      // travado: as seis são dele, uma a cada três ticks
      if (k % 3 === 0) anota(alvo);
      return;
    }
    const o = olho(p);
    const d = p.getViewDirection();
    const L = rayReach(p, o, d, C.alcance);
    const perto = inimigos(p, o, C.alcance + 2);
    const e = enemiesAlong(p.dimension, o, d, L, C.largura, p)
      .filter((x) => !marcados.includes(x) && perto.includes(x) && visivel(p.dimension, o, meio(x)))
      .sort(pertoDe(p, o))[0];
    if (e) anota(e);
  });
  // as marcas em cima das cabeças: cada uma conta quantas balas faltam naquele
  u.sempre((k) => {
    if (k % 2) return;
    const lista = fila.length ? fila.slice(tiro) : marcados;
    for (const e of new Set(lista)) if (living(e)) marca(p, e, lista.filter((x) => x === e).length);
  });
  u.passo(C.marcar + 1, () => {
    const vivos = [...new Set(marcados)].filter(living);
    if (!vivos.length) {
      // ninguém passou pela mira: não cobra
      const r = getRT(p);
      r.st = Math.min(maxSt(getData(p)), r.st + u.tec.st);
      r.cd.delete(u.tec.id);
      sound(p.dimension, "note.bass", p.location, 0.8, 0.8);
      return;
    }
    fila = marcados.filter(living);
    for (let i = 0; fila.length < 6; i++) fila.push(vivos[i % vivos.length]);
    nomes();
    sound(p.dimension, "crossbow.loading.end", p.location, 1, 1.2);
  });
  for (let i = 0; i < 6; i++)
    u.passo(C.primeiro + i * C.entre, () => {
      tiro = i + 1;
      // o marcado morreu: a bala passa ao próximo
      const e = [...fila.slice(i), ...fila.slice(0, i)].find(living);
      if (!e) return;
      const dim = p.dimension;
      const o = olho(p);
      const q = peitoDe(p, e, 0.25);
      const d = norm(sub(q, o));
      const de = boca_da(p, "fendas:revolver_engrenagens", d);
      const perdeu = !visivel(dim, o, q) || !visivel(dim, de, q);
      apontaCano(p, d);
      dispara(u, "tp_boca");
      const L = Math.hypot(q.x - de.x, q.y - de.y, q.z - de.z);
      const fim = perdeu ? add(de, mul(d, rayReach(p, de, d, L))) : q;
      M.projetil(dim, "bala", de, fim);
      // o intervalo é o mesmo; o estampido desce a escala e o tambor sobe
      sound(dim, "firework.blast", de, 1, 1.5 - i * 0.07);
      sound(dim, "note.hat", de, 0.9, 0.7 + i * 0.1);
      flash(dim, de, 10, 2);
      polvoraTeste.tiros.push({ alvo: e.id, t: system.currentTick, perdeu });
      if (polvoraTeste.tiros.length > 40) polvoraTeste.tiros.shift();
      if (perdeu) return sound(dim, "random.anvil_land", fim, 0.25, 2);
      // a letra daquela bala, que acende no peito e vira cinza
      estica(fica(u, "tp_nome", add(meio(e), mul(d, -0.45)), d), i);
      golpe(e, u.dano / 6, posturaTiro(e, 6));
    });
  return true;
}

registra("baioneta", "Use para fechar a distância: a baioneta avança, estoca e dá um tiro à queima-roupa no mesmo inimigo. Para na parede e na beirada.", baioneta);
registra("coice_chao", "Use quando estiver cercado, com os pés no chão: um tiro no chão joga você para o alto e derruba quem está em volta. A queda não machuca.", chaoDePolvora);
registra("tiro_quebra", "Use quando o inimigo estiver preparando um golpe: um tiro muito rápido o interrompe e abre a guarda dele. Os grandes só perdem postura.", palavraFinal);
registra("seis_nomes", "Use contra um grupo: passe a mira pelos inimigos para marcar até seis, e depois um tiro vai em cada marca. Com poucos inimigos, as marcas se repetem; com a mira travada, vão todas no mesmo.", seisNomes);
