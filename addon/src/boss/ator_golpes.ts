/**
 * Golpes do Último Ator (a luta está em boss/ator.ts). Uma máscara por fase: riso, choro e fúria. Cada golpe é uma linha do
 * tempo na fila da luta: morre se ele perder a postura ou a fase. A mira é guardada aqui, travada antes de ferir, e uma
 * zona só é registrada DEPOIS de travada: é dela que o teste tira a saída. Nenhum bloco muda. Desenhos: at_ (gen_vfx.py);
 * no chão só o que é magia (lágrimas, poça, mergulho, grito), do tamanho real. Tempos em passos do jogo (20 = 1 s).
 */
import { Entity, Player, Vector3 } from "@minecraft/server";
import { chao } from "../classes/golpe_util";
import { golpe } from "../combat/guarda_dados";
import { getRT } from "../combat/state";
import { add, dealDamage, distXZ, living, mul, now, rand, sound, sub, up } from "../core/util";
import { Vfx, apaga, vfx } from "../core/vfx";
import { estica, leva } from "../magia/vfx_segue";
import { ACAO, ALCANCE, ALTURA, APROXIMA, CLIPE, IMPACTO, LEQUE, NO_CLIPE, Ponta, SALTO, pontaEm } from "./ator_pontas";
import { guinada, rumo } from "./irmas_golpes";

/** dano de tabela (6 a 10); a faixa elite e o Difícil entram antes da armadura. Poça: por segundo, na água */
export const DANO = {
  duplo: 7, finta: 8.8, estocada: 8.5, resposta: 8, arrasto: 8.5, lagrimas: 6, poca: 1.5, arremesso: 7, volta: 6,
  tres: 6, tres3: 7, mergulho: 8.8, grito: 8,
};
/** quantas lágrimas no máximo acertam a mesma pessoa numa vez */
/** `avanco`: quanto do caminho até "onde vai estar" a marca adianta; com 1, quem segue andando reto não tem saída */
export const LAGRIMAS = { n: 4, entre: 10, queda: 20, acertos: 2, avanco: 0.5 };
/** `variantes`: onde o meio de uma faixa pode cair, ao lado do centro; são as folhas de AT_POCA_S0 no gen_vfx.py */
export const POCA = { periodo: 14, meia: 3.5, dura: 100, aviso: 22, dano: 20, variantes: [1.75, 3.5, 5.25, 7, 8.75, 10.5, 12.25], fora: [3.5] };
/** a folha que põe a faixa mais perto de `quer`. `fora`: com o meio ali, a beira do palco fica a 7,5 do seco; nas outras, a 6,2 */
export function faixaDaPoca(quer: number): number {
  const volta = (x: number) => ((x % POCA.periodo) + POCA.periodo) % POCA.periodo;
  const falta = (v: number) => (POCA.fora.includes(v) ? Infinity : Math.min(volta(v - quer), volta(quer - v)));
  return POCA.variantes.reduce((m, v, j) => (falta(v) < falta(POCA.variantes[m]) ? j : m), 0);
}
/** o aviso da resposta: passos até o dano; o clipe começa em (isto - impacto) */
export const RESPOSTA_AVISO = 12;
/** passos até o fogo: andando (0,215 por passo) e reagindo em 6, sai-se de qualquer ponto do leque; o clipe começa em (isto - impacto) */
export const GRITO_AVISO = 30;
export const TETO_VIVOS = { aviso: 40, enfeite: 32 };

export type Tom = "riso" | "choro" | "furia";
export const TOM: Record<number, Tom> = { 1: "riso", 2: "choro", 3: "furia" };

export interface Zona {
  ate: number;
  oque: string;
  dentro: (p: Vector3) => boolean;
}
export interface Poca {
  de: number;
  ate: number;
  dentro: (p: Vector3) => boolean;
  desenhos: Entity[];
}
export interface Corpo {
  e: Entity;
  chao: number;
  centro: Vector3;
  raio: number;
  dir: Vector3;
  fase: number;
  estado: number;
  /** muda a cada golpe ou corte: passos antigos deixam de valer */
  vez: number;
  fila: { t: number; vez: number; f: () => void }[];
  zonas: Zona[];
  batido: Map<string, number>;
  gente: Player[];
  abertaAte: number;
  /** blocos por passo de cada pessoa, medidos pela luta */
  vel: Map<string, Vector3>;
  /** avisos no ar: saem com o golpe cortado */
  marcas: Entity[];
  /** todo desenho vivo desta luta (teto) */
  vivos: Entity[];
  /** curvado na mesura: golpe de perto provoca a resposta */
  mesura?: { ate: number };
  poca?: Poca;
  /** as máscaras no ar */
  voo?: { desenhos: Entity[]; passo: () => void };
  /** fim da ida: antes disso ele não começa outro golpe */
  idaAte?: number;
}

export const registro: [string, number, number?][] = [];
export const anota = (s: string, v?: number) => {
  if (registro.length < 4000) registro.push([s, now(), v]);
};
/** pico de desenhos vivos e quantos ficaram de fora */
export const contagem = { maior: 0, cortados: 0 };

// ------------------------------------------------------------------ linha do tempo e corpo
/** `solto` = não morre quando o golpe é cortado */
export function em(C: Corpo, t: number, f: () => void, solto = false) {
  if (t <= 0) return f();
  C.fila.push({ t: now() + t, vez: solto ? -1 : C.vez, f });
}
export function mostra(C: Corpo, acao: number) {
  if (!C.e.isValid || C.estado === acao) return;
  C.estado = acao;
  anota("acao", acao);
  C.e.setProperty("fendas:acao", acao);
}
/** clipe que segura o último quadro só repete passando por outro estado */
export function toca(C: Corpo, acao: number) {
  if (C.estado !== acao) return mostra(C, acao);
  mostra(C, ACAO.livre);
  em(C, 2, () => mostra(C, acao));
}
export function viraDir(C: Corpo, d: Vector3) {
  C.dir = d;
  C.e.setRotation(guinada(d));
}
export function vira(C: Corpo, para: Vector3) {
  if (distXZ(C.e.location, para) >= 0.1) viraDir(C, rumo(C.e.location, para));
}
export const ponta = (C: Corpo, qual: Ponta): Vector3 => pontaEm(C.e.location, C.dir, qual);
export const solo = (C: Corpo, p: Vector3): Vector3 => chao(C.e.dimension, { x: p.x, y: C.chao, z: p.z }, 3);
export function clareia(C: Corpo, p: Vector3, folga = 1.2): Vector3 {
  const r = C.raio - folga;
  const d = distXZ(p, C.centro);
  const k = d > r ? r / d : 1;
  return solo(C, { x: C.centro.x + (p.x - C.centro.x) * k, y: C.chao, z: C.centro.z + (p.z - C.centro.z) * k });
}
/** onde a pessoa vai estar daqui a `ticks`, se seguir no mesmo rumo */
export function adiante(C: Corpo, p: Player, ticks: number, k = 1): Vector3 {
  const v = C.vel.get(p.id);
  return clareia(C, v ? add(p.location, mul(v, ticks * k)) : p.location, 0.4);
}

// ------------------------------------------------------------------ desenhos (malhas at_)
export function desenho(C: Corpo, qual: Vfx, pos: Vector3, tam = 1, dir: Vector3 = C.dir, enfeite = false): Entity | undefined {
  C.vivos = C.vivos.filter((e) => e.isValid);
  if (C.vivos.length >= (enfeite ? TETO_VIVOS.enfeite : TETO_VIVOS.aviso)) {
    contagem.cortados++;
    return undefined;
  }
  const e = vfx(C.e.dimension, qual, pos, dir, { tam });
  if (e) contagem.maior = Math.max(contagem.maior, C.vivos.push(e));
  return e;
}
/** um aviso no chão: some em `ticks` (quando cai) ou quando o golpe é cortado */
function marcado(C: Corpo, e: Entity | undefined, ticks: number) {
  if (!e) return e;
  C.marcas.push(e);
  em(C, ticks, () => (apaga(e), void (C.marcas = C.marcas.filter((x) => x !== e))), true);
  return e;
}
const rente = (C: Corpo, p: Vector3, h = 0.06): Vector3 => ({ x: p.x, y: C.chao + h, z: p.z });
export const clarao = (C: Corpo, onde: Vector3, tam = 1) => desenho(C, `at_clarao_${TOM[C.fase]}`, onde, tam, C.dir, true);
const impacto = (C: Corpo, pos: Vector3, tam = 1) => desenho(C, `at_impacto_${TOM[C.fase]}`, pos, tam, C.dir, true);
/** o rastro da lâmina: `rola` tomba o corte */
function corte(C: Corpo, alcance: number, altura = 1.1, rola = 0, dir = C.dir) {
  const e = desenho(C, `at_corte_${TOM[C.fase]}`, up(C.e.location, altura), alcance / 3, dir, true);
  try {
    if (rola) e?.setProperty("fendas:rola", rola);
  } catch {}
}
const voz = (C: Corpo, id: string, vol = 1, tom = 1, onde = C.e.location) => sound(C.e.dimension, id, onde, vol, tom);

// ------------------------------------------------------------------ dano
export const esquivando = (p: Player) => now() < getRT(p).dodgeUntil;
export const nivel = (C: Corpo, p: Vector3, alto = 2.2) => Math.abs(p.y - C.chao) < alto;
/** golpe dele: esquiva evita, e dois golpes na mesma pessoa nunca caem a menos de meio segundo */
export function acerta(C: Corpo, p: Player, dano: number, oque: string): boolean {
  if (!living(p) || esquivando(p)) return false;
  if (now() < (C.batido.get(p.id) ?? 0)) return false;
  if (!golpe("ator:" + oque, () => dealDamage(p, dano, C.e.isValid ? C.e : undefined, "entityAttack"))) return false;
  C.batido.set(p.id, now() + 10);
  anota("acerto:" + oque, dano);
  impacto(C, up(p.location, 1.1), 0.8);
  return true;
}
function fere(C: Corpo, dentro: Zona["dentro"], dano: number, oque: string, alto = 2.2) {
  for (const p of C.gente) if (nivel(C, p.location, alto) && dentro(p.location)) acerta(C, p, dano, oque);
}
function zona(C: Corpo, ticks: number, oque: string, dentro: Zona["dentro"]) {
  C.zonas.push({ ate: now() + ticks, oque, dentro });
}
const aviso = (oque: string) => anota("aviso:" + oque);
const gira = (d: Vector3, graus: number): Vector3 => {
  const a = (graus * Math.PI) / 180;
  return { x: d.x * Math.cos(a) - d.z * Math.sin(a), y: 0, z: d.x * Math.sin(a) + d.z * Math.cos(a) };
};
/** distância ao longo e ao lado (com sinal) de uma linha que sai de `o` na direção `d` */
const naLinha = (o: Vector3, d: Vector3, p: Vector3): [number, number] => {
  const x = p.x - o.x,
    z = p.z - o.z;
  return [x * d.x + z * d.z, z * d.x - x * d.z];
};
/** o leque de um corte, a partir de onde ele está; colado nele pega de qualquer jeito menos pelas costas */
function leque(C: Corpo, alcance: number, meio: number): Zona["dentro"] {
  return (p) => {
    const l = distXZ(p, C.e.location);
    if (l > alcance) return false;
    const r = rumo(C.e.location, p);
    return (Math.acos(Math.max(-1, Math.min(1, C.dir.x * r.x + C.dir.z * r.z))) * 180) / Math.PI <= (l < 1 ? 120 : meio);
  };
}
/** a mira acompanha até `trava` passos a partir de agora e para */
function mira(C: Corpo, alvo: Player, trava: number) {
  vira(C, alvo.location);
  for (let t = 1; t <= trava; t++) em(C, t, () => living(alvo) && vira(C, alvo.location));
}

/** chega no alvo durante os primeiros `ticks` da mira (antes de travar): o corpo é curto para o corte */
function aproxima(C: Corpo, alvo: Player, ticks: number, { ate, passo }: { ate: number; passo: number }) {
  for (let t = 1; t <= ticks; t++)
    em(C, t, () => {
      if (!living(alvo)) return;
      const d = distXZ(C.e.location, alvo.location);
      if (d > ate) C.e.teleport(clareia(C, add(C.e.location, mul(rumo(C.e.location, alvo.location), Math.min(passo, d - ate)))));
      vira(C, alvo.location);
    });
}

export interface Golpe {
  /** quanto ele fica ocupado (o maior possível: `faz` pode devolver menos) */
  dura: number;
  /** passos do começo até o primeiro dano: sempre há este aviso */
  aviso: number;
  longe: number;
  minimo?: number;
  peso: number;
  recarga?: number;
  /** parado e sofrendo mais depois (na fúria, todo golpe deixa 2 s) */
  brecha?: number;
  /** desenha área no chão: nunca junto da poça */
  chao?: boolean;
  /** segue sozinho depois do clipe: a fúria não para depois dele */
  solto?: boolean;
  faz: (C: Corpo, alvo: Player) => number | void;
}

// ------------------------------------------------------------------ riso
/** o avanço com a lâmina em riste: trava, corre pela linha e fura até a ponta */
function avanco(C: Corpo, alvo: Player) {
  const TRAVA = 10,
    FIM = IMPACTO.estocada;
  toca(C, ACAO.estocada);
  mira(C, alvo, TRAVA);
  voz(C, "item.trident.return", 1.4, 0.6);
  clarao(C, ponta(C, "erguida"), 0.6);
  em(C, TRAVA, () => {
    const o = { ...C.e.location },
      d = { ...C.dir };
    // ALCANCE.estocada conta do lugar onde o script para (a ponta medida já inclui o que o clipe anda)
    let passo = Math.max(0, Math.min(7, (living(alvo) ? distXZ(o, alvo.location) : 0) - ALCANCE.estocada + 1.2));
    while (passo > 0 && distXZ(add(o, mul(d, passo + NO_CLIPE.estocada)), C.centro) > C.raio - 1.2) passo -= 0.5;
    passo = Math.max(0, passo);
    const dentro: Zona["dentro"] = (p) => {
      const [r, l] = naLinha(o, d, p);
      return r > -0.4 && r <= passo + ALCANCE.estocada && Math.abs(l) <= 0.9;
    };
    zona(C, FIM - TRAVA, "estocada", dentro);
    for (let k = 1; k <= 4; k++) em(C, FIM - TRAVA - 4 + k, () => C.e.teleport(clareia(C, add(o, mul(d, (passo * k) / 4)))));
    em(C, FIM - TRAVA, () => {
      voz(C, "item.trident.throw", 1.2, 0.8);
      desenho(C, `at_estoque_${C.fase === 3 ? "furia" : "riso"}`, up(add(o, mul(d, passo + NO_CLIPE.estocada)), ALTURA.estocada), 1, d);
      fere(C, dentro, DANO.estocada, "estocada");
    });
  });
}

// ------------------------------------------------------------------ fúria / choro: as máscaras
/** blocos por passo na ida e na volta; `recolhe` = passos finais em que a máscara entorta para onde a mão está agora */
export const MASCARAS_VOO = { ida: 0.8, volta: 0.9, recolhe: 4 };
function semMascaras(C: Corpo, sim: boolean) {
  if (C.e.isValid) C.e.setProperty("fendas:sem_mascaras", sim);
}
/** tira as máscaras do ar e devolve as da cintura (golpe cortado, fase, morte, luta desfeita) */
export function recolheVoo(C: Corpo) {
  for (const e of C.voo?.desenhos ?? []) apaga(e);
  C.voo = undefined;
  C.zonas = C.zonas.filter((z) => z.oque !== "arremesso");
  semMascaras(C, false);
}
/** chamado a cada passo pela luta: o voo não é do golpe, ele anda e até emenda outro enquanto elas voltam */
export function conduzVoo(C: Corpo) {
  C.voo?.passo();
}
/** a faixa de um voo reto, de `a` até `b` */
function corredor(a: Vector3, b: Vector3): Zona["dentro"] {
  const h = Math.hypot(b.x - a.x, b.z - a.z) || 1;
  const d = { x: (b.x - a.x) / h, y: 0, z: (b.z - a.z) / h };
  return (p) => {
    const [r, s] = naLinha(a, d, p);
    return r > 0 && r <= h + 0.5 && Math.abs(s) <= 1;
  };
}
/** as duas máscaras da cintura vão e voltam; uma na pessoa, outra aberta para o lado de onde ela NÃO está indo */
function mascaras(C: Corpo, alvo: Player): number {
  const SOLTA = 16,
    TRAVA = 10,
    { ida: V, volta: VV, recolhe } = MASCARAS_VOO;
  const tom = TOM[C.fase];
  aviso("arremesso");
  mira(C, alvo, TRAVA);
  voz(C, "item.trident.return", 2, 1.4);
  clarao(C, ponta(C, "cintura"), 0.8);
  em(C, SOLTA - IMPACTO.arremesso, () => toca(C, ACAO.arremesso));
  const d0 = living(alvo) ? distXZ(C.e.location, alvo.location) : 8;
  const idas = Math.ceil(Math.min(18, d0 + 5) / V);
  // nenhum outro golpe antes de a ida terminar
  C.idaAte = now() + SOLTA + idas;
  em(C, TRAVA, () => {
    const de = ponta(C, "mao_e");
    const mira3 = living(alvo) ? up(alvo.location, 1) : add(de, mul(C.dir, 8));
    const reto = sub(mira3, de);
    const l = Math.hypot(reto.x, reto.y, reto.z) || 1;
    const u = mul(reto, 1 / l);
    const anda = C.vel.get(alvo.id) ?? { x: 0, y: 0, z: 0 };
    const paraLado = -u.z * anda.x + u.x * anda.z;
    const lado = Math.abs(paraLado) > 0.02 ? -Math.sign(paraLado) : rand.next() < 0.5 ? 1 : -1;
    const caminhos = [u, { ...gira({ x: u.x, y: 0, z: u.z }, 24 * lado), y: u.y }];
    const longes = caminhos.map((v) => add(de, mul(v, V * idas)));
    for (const q of longes) zona(C, SOLTA - TRAVA + idas, "arremesso", corredor(de, q));
    em(C, SOLTA - TRAVA, () => {
      voz(C, "item.trident.throw", 2, 1.2);
      semMascaras(C, true);
      const t0 = now();
      const es = caminhos.map((v) => desenho(C, `at_mascara_${tom}`, de, 1, v));
      const onde = [de, de];
      const ja = [new Set<string>(), new Set<string>()];
      let volta: { mao: Vector3; passos: number; dirs: Vector3[]; tam: number[] } | undefined;
      C.voo = {
        desenhos: es.filter((e): e is Entity => !!e),
        passo: () => {
          const k = now() - t0;
          if (k < 1) return;
          const voltando = k > idas;
          // na virada a direção da volta trava, rumo à mão de agora: quem sai da linha escapa
          if (voltando && !volta) {
            const mao = ponta(C, "mao_e");
            const retos = longes.map((q) => sub(mao, q));
            const tam = retos.map((r) => Math.hypot(r.x, r.y, r.z) || 1);
            volta = { mao, tam, dirs: retos.map((r, i) => mul(r, 1 / tam[i])), passos: Math.ceil(Math.max(...tam) / VV) };
            for (const q of longes) zona(C, volta.passos, "arremesso", corredor(q, mao));
          }
          const j = k - idas;
          caminhos.forEach((v, i) => {
            const antes = onde[i];
            let q = add(de, mul(v, V * k));
            if (volta) {
              const w = Math.max(0, Math.min(1, (j - (volta.passos - recolhe)) / recolhe));
              q = add(add(longes[i], mul(volta.dirs[i], Math.min(volta.tam[i], VV * j))), mul(sub(ponta(C, "mao_e"), volta.mao), w));
            }
            onde[i] = q;
            estica(es[i], q, add(q, volta ? volta.dirs[i] : v), false);
            const n = voltando ? 1 : 0;
            for (const p of C.gente) {
              if (ja[n].has(p.id) || !encosta(antes, q, p.location)) continue;
              if (acerta(C, p, voltando ? DANO.volta : DANO.arremesso, voltando ? "arremesso_volta" : "arremesso")) ja[n].add(p.id);
            }
            if (k === idas) impacto(C, q, 0.9), voz(C, "random.glass", 0.6, 1.6, q);
          });
          // chegaram: somem as de voo e, no mesmo passo, voltam as da cintura
          if (volta && j >= volta.passos) recolheVoo(C);
        },
      };
    });
  });
  // o golpe dura o clipe; as máscaras seguem sozinhas
  return SOLTA - IMPACTO.arremesso + CLIPE.arremesso;
}
/** o trecho a->b passa pelo corpo (dos pés à cabeça) de quem está em `p` */
function encosta(a: Vector3, b: Vector3, p: Vector3): boolean {
  for (let i = 0; i <= 6; i++) {
    const q = add(a, mul(sub(b, a), i / 6));
    const dy = q.y - p.y;
    if (Math.hypot(q.x - p.x, q.z - p.z) <= 0.85 && dy >= -0.3 && dy <= 2.1) return true;
  }
  return false;
}

export const GOLPES: Record<string, Golpe> = {
  // ---------------- riso: você espera o golpe de verdade? ----------------
  duplo: {
    dura: CLIPE.duplo,
    aviso: IMPACTO.duplo[0],
    longe: ALCANCE.duplo + 0.4,
    peso: 6,
    brecha: 16,
    faz: (C, alvo) => {
      const dentro = leque(C, ALCANCE.duplo, LEQUE.duplo);
      aviso("duplo");
      toca(C, ACAO.duplo);
      voz(C, "item.trident.return", 1, 1.3);
      const corta = (k: number, trava: number) => {
        const quando = IMPACTO.duplo[k] - (k ? IMPACTO.duplo[0] + 1 : 0);
        mira(C, alvo, trava);
        aproxima(C, alvo, trava, APROXIMA.duplo);
        em(C, trava, () => zona(C, quando - trava, "duplo", dentro));
        em(C, quando, () => {
          voz(C, "item.trident.throw", 1, 1.3 + k * 0.3);
          corte(C, ALCANCE.duplo, ALTURA.duplo[k], k ? 155 : -20);
          fere(C, dentro, DANO.duplo, "duplo");
          if (!k) em(C, 1, () => corta(1, 2));
        });
      };
      corta(0, 7);
    },
  },
  /** a finta: ergue, segura um tempo que muda, e só o brilho com estalo diz "agora" */
  finta: {
    dura: CLIPE.finta_prep + 18 + 6 + 15,
    aviso: CLIPE.finta_prep + 6 + 6,
    longe: ALCANCE.finta + 0.4,
    peso: 5,
    recarga: 80,
    brecha: 20,
    faz: (C, alvo) => {
      const sinal = CLIPE.finta_prep + rand.int(6, 18);
      const dentro = leque(C, ALCANCE.finta, LEQUE.finta);
      aviso("finta");
      toca(C, ACAO.finta_prep);
      voz(C, "item.armor.equip_chain", 1.5, 0.6);
      mira(C, alvo, sinal);
      aproxima(C, alvo, sinal, APROXIMA.finta);
      em(C, sinal, () => {
        anota("sinal");
        desenho(C, "at_sinal", ponta(C, "erguida"), 1.3);
        voz(C, "random.click", 3, 1.7);
        voz(C, "random.anvil_land", 1.2, 2);
        zona(C, 6, "finta", dentro);
        em(C, 6 - IMPACTO.finta_corte, () => mostra(C, ACAO.finta_corte));
        em(C, 6, () => {
          voz(C, "item.trident.throw", 1.2, 0.9);
          corte(C, ALCANCE.finta, ALTURA.finta, 75);
          fere(C, dentro, DANO.finta, "finta");
        });
      });
      return sinal + 6 + 15;
    },
  },
  /** para quem se afasta; na fúria são duas seguidas */
  estocada: {
    dura: CLIPE.estocada + 24,
    aviso: IMPACTO.estocada,
    longe: 10,
    minimo: 2.6,
    peso: 4,
    recarga: 70,
    brecha: 20,
    faz: (C, alvo) => {
      aviso("estocada");
      avanco(C, alvo);
      if (C.fase !== 3) return CLIPE.estocada;
      em(C, 22, () => mostra(C, ACAO.livre));
      em(C, 24, () => avanco(C, alvo));
      return CLIPE.estocada + 24;
    },
  },
  /** curva-se e oferece o peito: quem o ferir de perto paga; quem espera ganha a brecha */
  mesura: {
    dura: 40,
    aviso: 40,
    longe: 7,
    peso: 3,
    recarga: 300,
    brecha: 60,
    faz: (C, alvo) => {
      vira(C, alvo.location);
      aviso("mesura");
      toca(C, ACAO.mesura);
      voz(C, "note.harp", 2, 0.5);
      voz(C, "mob.witch.celebrate", 1, 0.6);
      C.mesura = { ate: now() + 40 };
      em(C, 40, () => (C.mesura = undefined));
    },
  },
  /** só sai da mesura (boss/ator.ts) */
  resposta: {
    dura: RESPOSTA_AVISO - IMPACTO.resposta + CLIPE.resposta,
    aviso: RESPOSTA_AVISO,
    longe: ALCANCE.resposta,
    peso: 0,
    brecha: 24,
    faz: (C) => {
      const dentro: Zona["dentro"] = (p) => distXZ(p, C.e.location) <= ALCANCE.resposta;
      aviso("resposta");
      // até o clipe começar ele segue curvado
      em(C, RESPOSTA_AVISO - IMPACTO.resposta, () => toca(C, ACAO.resposta));
      voz(C, "random.click", 3, 1.2);
      voz(C, "item.trident.return", 2, 1.8);
      clarao(C, ponta(C, "rosto"), 1);
      zona(C, RESPOSTA_AVISO, "resposta", dentro);
      em(C, RESPOSTA_AVISO, () => {
        voz(C, "item.trident.throw", 1.5, 0.7);
        desenho(C, "at_resposta", rente(C, C.e.location, 1), ALCANCE.resposta / 2);
        fere(C, dentro, DANO.resposta, "resposta");
      });
    },
  },
  // ---------------- choro: onde você pisa? ----------------
  /** varrida longa rente ao chão: quem está no ar passa por cima */
  arrasto: {
    dura: CLIPE.arrasto,
    aviso: IMPACTO.arrasto,
    longe: 5,
    peso: 6,
    recarga: 50,
    brecha: 30,
    faz: (C, alvo) => {
      const dentro = leque(C, ALCANCE.arrasto, LEQUE.arrasto);
      aviso("arrasto");
      toca(C, ACAO.arrasto);
      voz(C, "item.trident.return", 2, 0.4);
      voz(C, "mob.ghast.moan", 0.7, 1.2);
      mira(C, alvo, 10);
      aproxima(C, alvo, 10, APROXIMA.arrasto);
      em(C, 10, () => zona(C, IMPACTO.arrasto - 10, "arrasto", dentro));
      em(C, IMPACTO.arrasto, () => {
        voz(C, "item.trident.riptide_1", 1.5, 0.6);
        desenho(C, "at_arrasto", rente(C, C.e.location, 0.25), ALCANCE.arrasto / 3);
        // meio bloco do chão já passa por cima da lâmina
        for (const p of C.gente) if (p.location.y - C.chao < 0.5 && p.location.y - C.chao > -1.5 && dentro(p.location)) acerta(C, p, DANO.arrasto, "arrasto");
      });
    },
  },
  /** quatro gotas grandes no rumo da pessoa, uma a cada meio segundo */
  lagrimas: {
    dura: LAGRIMAS.n * LAGRIMAS.entre + LAGRIMAS.queda,
    aviso: LAGRIMAS.queda,
    longe: 30,
    peso: 6,
    recarga: 180,
    brecha: 20,
    chao: true,
    faz: (C, alvo) => {
      vira(C, alvo.location);
      aviso("lagrimas");
      toca(C, ACAO.lagrimas);
      voz(C, "bubble.upinside", 3, 0.6);
      clarao(C, ponta(C, "mangas"), 1.2);
      desenho(C, "at_subida", up(C.e.location, 1.6), 1.2, C.dir, true);
      const vezes = new Map<string, number>();
      for (let i = 0; i < LAGRIMAS.n; i++)
        em(C, i * LAGRIMAS.entre, () => {
          const lugares = C.gente.map((p) => adiante(C, p, LAGRIMAS.queda, LAGRIMAS.avanco));
          const dentro: Zona["dentro"] = (p) => lugares.some((q) => distXZ(p, q) <= ALCANCE.lagrimas);
          zona(C, LAGRIMAS.queda, "lagrimas", dentro);
          for (const q of lugares) marcado(C, desenho(C, "at_gota_marca", rente(C, q), ALCANCE.lagrimas), LAGRIMAS.queda);
          voz(C, "random.orb", 1, 0.5 + i * 0.1, lugares[0] ?? C.e.location);
          em(C, LAGRIMAS.queda - 11, () => lugares.forEach((q) => desenho(C, "at_gota", q, 1.1)));
          em(C, LAGRIMAS.queda, () => {
            for (const q of lugares) impacto(C, up(q, 0.4), 1.3), voz(C, "random.splash", 0.8, 0.8, q);
            for (const p of C.gente)
              if (nivel(C, p.location) && dentro(p.location) && (vezes.get(p.id) ?? 0) < LAGRIMAS.acertos && acerta(C, p, DANO.lagrimas, "lagrimas")) vezes.set(p.id, (vezes.get(p.id) ?? 0) + 1);
          });
        });
    },
  },
  /** metade da arena alaga em duas faixas; fica-se no seco */
  poca: {
    dura: CLIPE.poca,
    aviso: POCA.aviso,
    longe: 30,
    peso: 5,
    recarga: 320,
    brecha: 30,
    chao: true,
    faz: (C, alvo) => {
      vira(C, alvo.location);
      aviso("poca");
      toca(C, ACAO.poca);
      voz(C, "bubble.down", 3, 0.5);
      clarao(C, ponta(C, "mangas"), 1.2);
      // as faixas correm no rumo dele para a pessoa (sai-se de lado) e uma delas passa por ela
      const d = { ...C.dir };
      const R = C.raio,
        k = R / 14;
      const quer = naLinha(C.centro, d, alvo.location)[1] / k + rand.int(-10, 10) / 10;
      const volta = (x: number) => ((x % POCA.periodo) + POCA.periodo) % POCA.periodo;
      const i = faixaDaPoca(quer);
      const s0 = POCA.variantes[i];
      const dentro: Zona["dentro"] = (p) => distXZ(p, C.centro) <= R && volta(naLinha(C.centro, d, p)[1] / k - s0 + POCA.meia) < POCA.meia * 2;
      /** uma folha só, do tamanho da arena */
      const pinta = (qual: "at_poca" | "at_poca_aviso", h: number) => {
        const e = desenho(C, `${qual}_${i}` as Vfx, rente(C, C.centro, h), k, d);
        return e ? [e] : [];
      };
      zona(C, POCA.aviso, "poca", dentro);
      for (const e of pinta("at_poca_aviso", 0.05)) marcado(C, e, POCA.aviso);
      em(C, POCA.aviso, () => {
        voz(C, "random.splash", 3, 0.5);
        zona(C, POCA.dura, "poca_agua", dentro);
        C.poca = { de: now(), ate: now() + POCA.dura, dentro, desenhos: pinta("at_poca", 0.08) };
        anota("poca");
      });
    },
  },
  // ---------------- choro e fúria ----------------
  // na fúria não há parada depois: as máscaras no ar são a pausa, e ele pode emendar durante a volta
  arremesso: { dura: 16 - IMPACTO.arremesso + CLIPE.arremesso, aviso: 16, longe: 18, minimo: 4, peso: 4, recarga: 110, brecha: 16, solto: true, faz: mascaras },
  // ---------------- fúria: você mantém a calma? ----------------
  /** três golpes avançando; o terceiro demora mais */
  tres: {
    dura: 52,
    aviso: 5 + IMPACTO.tres[0],
    longe: ALCANCE.tres + 0.6,
    peso: 6,
    faz: (C, alvo) => {
      const COMECO = 5;
      const dentro = leque(C, ALCANCE.tres, LEQUE.tres);
      aviso("tres");
      voz(C, "mob.ravager.roar", 1, 1.4);
      mira(C, alvo, COMECO);
      em(C, COMECO, () => toca(C, ACAO.tres));
      IMPACTO.tres.forEach((t, k) => {
        const h = COMECO + t;
        // acompanha e dá um passo, depois trava: 6 passos para sair
        em(C, h - 10, () => {
          for (let i = 0; i < 4; i++)
            em(C, i, () => {
              if (!living(alvo)) return;
              vira(C, alvo.location);
              if (distXZ(C.e.location, alvo.location) > APROXIMA.tres.ate) C.e.teleport(clareia(C, add(C.e.location, mul(C.dir, APROXIMA.tres.passo))));
            });
        });
        em(C, h - 6, () => zona(C, 6, "tres", dentro));
        em(C, h, () => {
          voz(C, "item.trident.throw", 1.5, 0.8 + k * 0.2);
          corte(C, ALCANCE.tres, ALTURA.tres[k], [-25, 160, 85][k]);
          fere(C, dentro, k === 2 ? DANO.tres3 : DANO.tres, "tres");
        });
      });
    },
  },
  /** sobe com as asas e cai no lugar marcado */
  mergulho: {
    dura: CLIPE.mergulho,
    aviso: IMPACTO.mergulho,
    longe: 16,
    minimo: 3,
    peso: 5,
    recarga: 120,
    chao: true,
    faz: (C, alvo) => {
      const TRAVA = 13,
        SOBE = 10,
        FIM = IMPACTO.mergulho;
      vira(C, alvo.location);
      aviso("mergulho");
      toca(C, ACAO.mergulho);
      voz(C, "mob.enderdragon.flap", 2, 0.8);
      clarao(C, ponta(C, "alto"), 1.2);
      let q = solo(C, clareia(C, alvo.location, 0.6));
      const marca = marcado(C, desenho(C, "at_mergulho_aviso", rente(C, q), ALCANCE.mergulho), FIM);
      for (let t = 1; t <= TRAVA; t++)
        em(C, t, () => {
          if (!living(alvo)) return;
          q = solo(C, clareia(C, alvo.location, 0.6));
          leva(marca, rente(C, q));
          vira(C, q);
        });
      const dentro: Zona["dentro"] = (p) => distXZ(p, q) <= ALCANCE.mergulho;
      em(C, TRAVA, () => zona(C, FIM - TRAVA, "mergulho", dentro));
      let de = { ...C.e.location };
      em(C, SOBE, () => (de = { ...C.e.location }));
      /** onde os pés do script param: o clipe leva o corpo o resto do caminho até a marca */
      const pe = () => add(q, mul(C.dir, -NO_CLIPE.mergulho));
      for (let t = SOBE + 1; t <= FIM; t++)
        em(C, t, () => {
          const k = (t - SOBE) / (FIM - SOBE);
          const h = SALTO * Math.sin(Math.PI * Math.min(1, k));
          const anda = Math.max(0, Math.min(1, (t - TRAVA) / (FIM - TRAVA)));
          const f = pe();
          C.e.teleport({ x: de.x + (f.x - de.x) * anda, y: C.chao + (t === FIM ? 0 : h), z: de.z + (f.z - de.z) * anda });
          if (t % 4 === 0) desenho(C, "at_asas", up(C.e.location, 1.6), 1.2, C.dir, true);
        });
      em(C, FIM, () => {
        voz(C, "random.explode", 1.2, 0.8);
        desenho(C, "at_mergulho", rente(C, q, 0.2), ALCANCE.mergulho);
        impacto(C, up(q, 0.6), 1.8);
        fere(C, dentro, DANO.mergulho, "mergulho");
      });
    },
  },
  /** fogo pela boca, em leque: dá-se a volta */
  grito: {
    dura: GRITO_AVISO - IMPACTO.grito + CLIPE.grito,
    aviso: GRITO_AVISO,
    longe: ALCANCE.grito - 1,
    peso: 5,
    recarga: 120,
    chao: true,
    faz: (C, alvo) => {
      const TRAVA = 4;
      aviso("grito");
      em(C, GRITO_AVISO - IMPACTO.grito, () => toca(C, ACAO.grito));
      voz(C, "mob.blaze.breathe", 2, 0.6);
      voz(C, "mob.ravager.roar", 1.5, 0.8);
      clarao(C, ponta(C, "boca"), 1.2);
      mira(C, alvo, TRAVA);
      const marca = marcado(C, desenho(C, "at_grito_aviso", rente(C, C.e.location), ALCANCE.grito / 2), GRITO_AVISO);
      for (let t = 1; t <= TRAVA; t++) em(C, t, () => leva(marca, rente(C, C.e.location), C.dir));
      const dentro: Zona["dentro"] = (p) => {
        const l = distXZ(p, C.e.location);
        if (l > ALCANCE.grito) return false;
        if (l < 0.8) return true;
        const r = rumo(C.e.location, p);
        return (Math.acos(Math.max(-1, Math.min(1, C.dir.x * r.x + C.dir.z * r.z))) * 180) / Math.PI <= LEQUE.grito;
      };
      em(C, TRAVA, () => zona(C, GRITO_AVISO - TRAVA, "grito", dentro));
      em(C, GRITO_AVISO, () => {
        voz(C, "mob.ghast.fireball", 2, 0.7);
        const boca = ponta(C, "boca");
        const d = { ...C.dir };
        // três línguas de fogo que descem da boca até o fim do leque
        for (const a of [-24, 0, 24]) {
          const v = gira(d, a);
          const fim = up(add(C.e.location, mul(v, ALCANCE.grito - 1)), 0.6);
          const e = desenho(C, "at_labareda", boca, 1, v);
          estica(e, boca, fim, false);
          for (let k = 1; k <= 5; k++) em(C, k, () => estica(e, add(boca, mul(sub(fim, boca), k / 5)), add(fim, v), false), true);
          em(C, 7, () => (apaga(e), void impacto(C, fim, 1.4)), true);
        }
        fere(C, dentro, DANO.grito, "grito");
      });
    },
  },
};

/** a água no chão: fere pouco por segundo, deixa lento e nunca prende. Chamada a cada passo pela luta */
export function conduzPoca(C: Corpo) {
  const P = C.poca;
  if (!P) return;
  const t = now();
  if (t >= P.ate) return secaPoca(C);
  for (const p of C.gente) {
    if (p.location.y - C.chao > 0.4 || !P.dentro(p.location)) continue;
    if ((t - P.de) % 5 === 0) p.addEffect("slowness", 8, { amplifier: 0, showParticles: false });
    if ((t - P.de) % POCA.dano === POCA.dano - 1 && !esquivando(p) && living(p) && golpe("ator:poca", () => dealDamage(p, DANO.poca, undefined, "magic"))) anota("acerto:poca", DANO.poca);
  }
}
export function secaPoca(C: Corpo) {
  for (const e of C.poca?.desenhos ?? []) apaga(e);
  C.poca = undefined;
}

/** repertório por fase (a resposta só sai da mesura; contra quem voa, o arremesso vale em todas) */
export const REPERTORIO: Record<number, string[]> = {
  1: ["duplo", "finta", "estocada", "mesura"],
  2: ["arrasto", "lagrimas", "poca", "arremesso"],
  3: ["tres", "mergulho", "grito", "estocada", "arremesso"],
};
