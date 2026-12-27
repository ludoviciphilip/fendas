/**
 * Lição da Nuvem de Estimação (molde SEGUIR): uma nuvenzinha emburrada foge pela Academia e cada parada pede um jeito
 * diferente de chegar perto. Correr a assusta (volta uma parada); chegar de qualquer jeito rende um banho.
 */
import { Entity, Player, Vector3, system } from "@minecraft/server";
import { fxFor } from "../../core/util";
import { Molde, Participante, Sinais, Tentativa, diz, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha, bloco, boneco, brilho, lider, meio, mira, molde, move, plano, ponto, quadro, toca, volta } from "./comum";

/** onde a lição começa na Academia (ponto do desenho); o percurso é contado a partir daqui, com a frente para +z */
export const INICIO_NUVEM = { dx: 5, dy: 20, dz: 24 };
const d = (dx: number, dy: number, dz: number): P3 => ({ d: dz - INICIO_NUVEM.dz, w: INICIO_NUVEM.dx - dx, y: dy - INICIO_NUVEM.dy });
/**
 * Paradas e caminhos conferidos nas peças do prédio (só as curvas; entre elas é reto, por chão livre e sem porta):
 * biblioteca, pátio, estufa, sala de aula e de volta à biblioteca.
 */
export const PERNAS: P3[][] = [
  [d(-1, 20, 24)],
  [d(0, 20, 24), d(0, 20, 5), d(0, 21, 4), d(0, 21, 3), d(0, 20, 2), d(0, 20, -5)],
  [d(-1, 20, -5), d(-2, 21, -5), d(-3, 20, -5), d(-5, 20, -5), d(-5, 21, -6), d(-5, 21, -7), d(-5, 20, -8), d(-5, 20, -10), d(-5, 21, -11), d(-5, 21, -13), d(-5, 20, -14), d(-5, 20, -16)],
  [d(-6, 20, -16), d(-6, 20, -13), d(-6, 21, -12), d(-6, 21, -10), d(-6, 20, -9), d(-6, 20, -7), d(-6, 21, -6), d(-10, 21, -6), d(-11, 20, -6), d(-11, 20, 5), d(-17, 20, 5), d(-17, 20, 13)],
  [d(-14, 20, 13), d(-14, 21, 12), d(-14, 20, 11), d(-14, 20, 10), d(-14, 21, 9), d(-13, 21, 9), d(-13, 20, 8), d(-13, 20, 7), d(-1, 20, 7), d(-1, 20, 17), d(-1, 21, 18), d(-1, 20, 19), d(-1, 20, 24)],
];
/** fora da Academia (teste, ou prédio mexido): as mesmas cinco paradas em campo aberto */
const CAMPO: P3[][] = [[{ d: 0, w: 6 }], [{ d: 8, w: 4 }], [{ d: 8, w: -5 }], [{ d: 2, w: -7 }], [{ d: 0, w: 6 }]];

export const paradaDe = (t: Tentativa, i: number): Vector3 => {
  const r: P3[][] = t.m.rota;
  return meio(ponto(quadro(t), r[i][r[i].length - 1]));
};

const PISTAS = [
  "Ela fungou. Chegue devagar, abaixado, e fique por perto.",
  "Agora está tímida e não gosta de ser encarada. Abaixe perto e olhe para outro lado.",
  "Cochilou entre as plantas. Abaixe perto e não mexa um dedo.",
  "Cansada e pálida, quer modos. Faça três reverências: abaixe e levante três vezes, perto dela.",
  "Ela quer saber se é amizade mesmo. Fique parado debaixo dela e aguente a chuva sem reclamar.",
];
const ACEITA = [
  "Ela espia você, funga e sai flutuando. Siga, sem correr.",
  "Ela finge que não gostou e vai regar as plantas.",
  "Acordou, bocejou um arco-íris pequeno e foi para a sala de aula.",
  "Ela devolve a reverência, quase cai e volta para a biblioteca.",
  "Pronto. Você está encharcado, e ela está feliz.",
];
const SUSTOS = [
  "§7Correndo?! Ela solta um trovãozinho ofendido e volta.",
  "§7Ela achou que era o zelador com o balde. Volta.",
  "§7Susto! Ela chove na própria sombra e foge para trás.",
];
const BANHOS = [
  "§9Tchuá. Banho de boas-vindas. Chegue abaixado.",
  "§9Ela mira no seu cabelo e acerta.",
  "§9Choveu só em você. De novo.",
];
const VELOZ = 1.05;
const PERTO = 2.6;

function estado(t: Tentativa, e: number) {
  const n: Entity = t.m.nuvem;
  try {
    n.setProperty("fendas:estado", e);
    n.setProperty("fendas:cansada", Math.floor(t.n) >= 3);
  } catch {}
}
const alto = (v: Vector3): Vector3 => ({ x: v.x, y: v.y + 1.3, z: v.z });

function nasce(t: Tentativa, onde: Vector3): Entity {
  const e = boneco(t, alto(onde), "§7Nuvem emburrada", "fendas:nuvem_estimacao");
  t.m.nuvem = e;
  estado(t, 0);
  return e;
}

/** põe a nuvem a caminho de outra parada, pelo corredor */
function voa(t: Tentativa, de: number, para: number) {
  const r: P3[][] = t.m.rota;
  const pontos = (l: P3[]) => l.map((p) => alto(meio(ponto(quadro(t), p))));
  t.m.voo = para > de ? pontos(r[para]) : [...pontos(r[de].slice(0, -1)).reverse(), alto(paradaDe(t, para))];
  t.m.confia = 0;
  estado(t, 0);
}

function chuva(t: Tentativa, q: Player, ticks = 40) {
  t.m.molha = { id: q.id, ate: system.currentTick + ticks };
  estado(t, 2);
}
function gotas(t: Tentativa) {
  const m = t.m.molha;
  if (!m) return;
  const n: Entity = t.m.nuvem;
  if (system.currentTick > m.ate) {
    t.m.molha = undefined;
    estado(t, 0);
    return;
  }
  const de = n.location;
  const quem = [...t.gente.values()].map((q) => q.p).filter((p) => p.isValid);
  for (let k = 0; k < 2; k++)
    fxFor(quem, "fendas:streak", { x: de.x + (Math.random() - 0.5) * 0.8, y: de.y - Math.random() * 1.2, z: de.z + (Math.random() - 0.5) * 0.8 }, { color: [0.45, 0.65, 1, 0.8], dir: { x: 0, y: -1, z: 0 }, radius: 0.3, size: 0.035, count: 1 });
}

function espanta(t: Tentativa, q: Participante, agora: number) {
  const i = Math.floor(t.n);
  t.m.sustos = (t.m.sustos ?? 0) + 1;
  t.m.calma = agora + 60;
  t.m.confia = 0;
  toca(t, "random.fuse", t.m.nuvem.location, 1.6);
  chuva(t, q.p, 24);
  if (!i) return diz(t, "§7Correndo?! Ela se encolhe e ronca um trovão. Devagar.");
  volta(t, SUSTOS[t.m.sustos % SUSTOS.length]);
  voa(t, i, i - 1);
}

function aceita(t: Tentativa) {
  const i = Math.floor(t.n);
  acertou(t, t.m.nuvem.location);
  toca(t, "mob.cat.purr", t.m.nuvem.location, 1.4);
  diz(t, `§a${ACEITA[i]}`);
  soma(t);
  t.m.molha = undefined;
  t.m.reverencias = 0;
  if (i + 1 < t.m.rota.length) voa(t, i, i + 1);
}

/** o que cada parada pede de quem está perto. Devolve true enquanto a confiança cresce */
function agrada(t: Tentativa, q: Participante, s: Sinais, i: number, v: number): boolean {
  const n: Entity = t.m.nuvem;
  const abaixou = s.agachado && !q.m.abaixado;
  if (i === 3) {
    if (abaixou) {
      q.m.reverencias = (q.m.reverencias ?? 0) + 1;
      toca(t, "note.harp", n.location, 0.8 + q.m.reverencias * 0.3);
      diz(t, ["§dUma...", "§dDuas...", "§dTrês!"][Math.min(2, q.m.reverencias - 1)], q);
      if (q.m.reverencias >= 3) aceita(t);
    }
    return false;
  }
  if (i === 4) {
    if (v > 0.12) {
      t.m.confia = 0;
      return false;
    }
    if (!t.m.molha) {
      chuva(t, q.p, 120);
      toca(t, "liquid.water", n.location, 1.6);
    }
    return true;
  }
  if (!s.agachado) return false;
  if (i === 1 && mira(q.p, n.location, 8, 28)) {
    if (s.agora >= (q.m.falou ?? 0)) {
      q.m.falou = s.agora + 60;
      diz(t, "§7Ela fica rosa de vergonha e se esconde. Não encare.", q);
    }
    t.m.confia = 0;
    return false;
  }
  if (i === 2 && v > 0.08) {
    t.m.confia = 0;
    return false;
  }
  return true;
}

export function nuvemFujona(): Molde {
  return molde({
    id: "seguir",
    texto: "A nuvem fugiu. Siga-a devagar: correr a assusta, e cada parada pede um jeito.",
    meta: CAMPO.length,
    monta(t) {
      // na Academia o percurso é o do prédio; fora dela, ou se mexeram no corredor, um campo aberto
      let rota = CAMPO;
      if (t.lugar.endsWith(":nuvem")) {
        t.m.q = { base: { x: Math.floor(t.origem.x), y: Math.floor(t.origem.y + 0.1), z: Math.floor(t.origem.z) }, f: { x: 0, z: 1 }, s: { x: -1, z: 0 } };
        const livre = PERNAS.flat().every((p) => {
          const b = bloco(t.dim, ponto(quadro(t), p));
          return !!b && !b.typeId.includes("door");
        });
        if (!livre) return SEM_LUGAR;
        rota = PERNAS;
      } else if (!acha(t, { chao: [{ d: 0, w: 0 }, ...CAMPO.flat()] })) return SEM_LUGAR;
      t.m.rota = rota;
      nasce(t, paradaDe(t, 0));
    },
    passo(t, q, s) {
      const i = Math.floor(t.n);
      const antes: Vector3 = q.m.pos ?? s.pos;
      q.m.pos = { ...s.pos };
      const v = plano(antes, s.pos);
      if (i >= t.m.rota.length) return;
      const onde = paradaDe(t, i);
      if (lider(t, q)) {
        if (!(t.m.nuvem as Entity).isValid) nasce(t, onde);
        const voo: Vector3[] | undefined = t.m.voo;
        if (voo?.length) {
          const n: Entity = t.m.nuvem,
            de = n.location,
            alvo = voo[0];
          const dist = Math.hypot(alvo.x - de.x, alvo.y - de.y, alvo.z - de.z);
          const k = dist > 0.9 ? 0.9 / dist : 1;
          move(t, n, { x: de.x + (alvo.x - de.x) * k, y: de.y + (alvo.y - de.y) * k, z: de.z + (alvo.z - de.z) * k });
          if (k === 1) voo.shift();
          if (!voo.length) {
            t.m.voo = undefined;
            t.m.calma = s.agora + 30;
            diz(t, `§e${PISTAS[Math.floor(t.n)]}`);
          }
        }
        gotas(t);
        brilho(t, { ...onde, y: onde.y + 2.6 }, [0.6, 0.7, 1, 0.9]);
      }
      const abaixado = q.m.abaixado;
      const fim = () => (q.m.abaixado = s.agachado);
      const n: Entity = t.m.nuvem;
      const longe = plano(s.pos, n.location);
      if (t.m.voo?.length || s.agora < (t.m.calma ?? 0) || longe > 6 || Math.abs(s.pos.y + 1.3 - n.location.y) > 3) return void fim();
      // quem some por teleporte (ou volta de longe) não conta como correria
      if (q.p.isSprinting || (v > VELOZ && v < 3)) {
        espanta(t, q, s.agora);
        return void fim();
      }
      if (longe > PERTO) return void fim();
      q.m.abaixado = abaixado;
      if (i < 3 && !s.agachado) {
        if (!t.m.molha) {
          t.m.banhos = (t.m.banhos ?? 0) + 1;
          t.m.confia = 0;
          chuva(t, q.p);
          toca(t, "liquid.water", n.location, 1.8);
          diz(t, BANHOS[t.m.banhos % BANHOS.length], q);
        }
        return void fim();
      }
      const cresce = agrada(t, q, s, i, v);
      fim();
      if (!cresce) return;
      if (t.m.molha && i < 3) t.m.molha = undefined;
      // todos juntos não apressam: conta uma vez por passada
      if (t.m.conta === s.agora) return;
      t.m.conta = s.agora;
      t.m.confia = (t.m.confia ?? 0) + 4;
      if (t.m.confia === 20) {
        estado(t, i === 4 ? 2 : 0);
        toca(t, "mob.cat.purr", n.location, 1.8);
        diz(t, "§7Ela está curiosa. Continue assim.");
      }
      if (t.m.confia >= (i === 2 || i === 4 ? 80 : 40)) aceita(t);
    },
  });
}
