/**
 * Lições do Livro Faminto (Academia), das Sementes Travessas (círculo druida) e da Sombra Desobediente (Mestre
 * Shadar-kai). Nenhuma empresta a magia: o que se aprende é o jeito de lidar com quem não obedece.
 */
import { Entity, Player, Vector3 } from "@minecraft/server";
import { poeProp, vira } from "../../magia/travessas";
import { Molde, Participante, Sinais, Tentativa, diz, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha, boneco, brilho, lider, meio, mira, molde, move, plano, poe, ponto, quadro, tira, toca, volta } from "./comum";

/** abaixou agora (e não já vinha abaixado) */
function abaixou(q: Participante, s: Sinais): boolean {
  const novo = s.agachado && !q.m.abaixado;
  q.m.abaixado = s.agachado;
  return novo;
}
const entidade = (t: Tentativa, chave: string) => t.m[chave] as Entity;
const chao = (t: Tentativa, p: P3) => meio(ponto(quadro(t), p));
/** desliza um boneco até lá */
function voa(t: Tentativa, e: Entity, para: Vector3, vel: number) {
  if (!e.isValid) return true;
  const q = e.location;
  const d = Math.hypot(para.x - q.x, para.y - q.y, para.z - q.z);
  const k = d > vel ? vel / d : 1;
  move(t, e, { x: q.x + (para.x - q.x) * k, y: q.y + (para.y - q.y) * k, z: q.z + (para.z - q.z) * k });
  return k === 1;
}

// ======================= O GRIMÓRIO =======================
const PRATOS: P3[] = [{ d: 6, w: -3 }, { d: 7, w: 0 }, { d: 6, w: 3 }];
const POLEIRO: P3 = { d: 9, w: 0 };
const ESTANTE: P3 = { d: 2, w: -5 };
/** a primeira comida de cada refeição é a que serve */
export const REFEICOES: { pede: string; comidas: string[]; escondido?: true }[] = [
  { pede: "O grimório resmunga: quer uma história doce, dessas que acabam com vela.", comidas: ["minecraft:cake", "minecraft:pumpkin", "minecraft:bone_block"] },
  { pede: "Agora ele jura que só come livro. Passe a perna nele: algo amarelo como página velha, e só quando ele não estiver olhando.", comidas: ["minecraft:hay_block", "minecraft:melon_block", "minecraft:bookshelf"], escondido: true },
  { pede: "Ele quer terror: alguma coisa que sobrou de quem não está mais aqui.", comidas: ["minecraft:bone_block", "minecraft:cake", "minecraft:hay_block"] },
];
const QUIETO = 40;

function serve(t: Tentativa) {
  for (const p of PRATOS) tira(t, ponto(quadro(t), p));
  const r = REFEICOES[Math.floor(t.n)];
  t.m.rodada = Math.floor(t.n);
  t.m.leva = false;
  if (!r) return;
  const ordem = [0, 1, 2].sort(() => Math.random() - 0.5);
  ordem.forEach((c, i) => poe(t, [ponto(quadro(t), PRATOS[i])], r.comidas[c]));
  t.m.certa = ordem.indexOf(0);
  diz(t, `§e${r.pede}`);
}

export function grimorio(): Molde {
  return molde({
    id: "colher",
    texto: "Alimente o grimório: abaixe junto do prato para pegar, e junto dele para servir.",
    meta: REFEICOES.length + 1,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, ...PRATOS, POLEIRO, ESTANTE] })) return SEM_LUGAR;
      if (!poe(t, [ponto(quadro(t), ESTANTE)], "minecraft:bookshelf")) return SEM_LUGAR;
      const onde = chao(t, POLEIRO);
      t.m.livro = boneco(t, { ...onde, y: onde.y + 1 }, "§5Grimório faminto", "fendas:livro_faminto");
    },
    passo(t, q, s) {
      const livro = entidade(t, "livro");
      if (!livro.isValid) return;
      const n = Math.floor(t.n);
      const toque = abaixou(q, s);
      const r = REFEICOES[n];
      if (r) {
        // de vez em quando ele olha para o outro lado
        const olhando = s.agora % 120 < 70;
        if (lider(t, q)) {
          if (t.m.rodada !== n) serve(t);
          poeProp(livro, "fendas:estado", olhando ? 2 : 0);
          vira(livro, olhando ? chao(t, { d: 0, w: 0 }) : chao(t, { d: 14, w: 0 }));
        }
        if (!toque) return;
        if (t.m.leva) {
          if (plano(q.p.location, livro.location) > 2.8) return diz(t, "§7Leve até ele.", q);
          toca(t, "random.eat", livro.location, 0.8);
          poeProp(livro, "fendas:estado", 3);
          poeProp(livro, "fendas:gula", (n + 1) * 2);
          acertou(t, livro.location);
          soma(t);
          return;
        }
        const i = PRATOS.findIndex((p) => plano(q.p.location, chao(t, p)) <= 1.8);
        if (i < 0) return;
        if (r.escondido && olhando) return volta(t, "§7NHAC no ar, bem do lado da sua mão. Espere ele virar as costas.");
        if (i !== t.m.certa) {
          t.m.rodada = -1;
          return volta(t, "§7Ele cheira, cospe e faz uma cara. Os pratos mudam de lugar.");
        }
        for (const p of PRATOS) tira(t, ponto(quadro(t), p));
        t.m.leva = true;
        toca(t, "random.pop", q.p.location);
        diz(t, "§aPegou. Agora leve até ele e abaixe lá.");
        return;
      }
      // a volta: ele espia quem lê, e a estante se fecha
      const estante = chao(t, ESTANTE);
      if (t.m.rodada !== n && lider(t, q)) {
        serve(t);
        diz(t, "§eDe barriga cheia, ele não quer voltar. Leia quietinho junto da estante, abaixado; quando ele vier espiar, levante de repente.");
      }
      const lendo = s.agachado && plano(q.p.location, estante) <= 2.6;
      const sobre = { x: estante.x, y: estante.y + 1.4, z: estante.z };
      if (lendo) {
        t.m.leitor = q.id;
        t.m.lendo = (t.m.lendo ?? 0) + 4;
      } else if (t.m.leitor === q.id) {
        const chegou = plano(livro.location, estante) < 0.8;
        t.m.leitor = undefined;
        t.m.lendo = 0;
        if (chegou) {
          poeProp(livro, "fendas:estado", 4);
          toca(t, "item.book.put", estante, 0.7);
          acertou(t, estante);
          soma(t);
        } else diz(t, "§7Cedo: ele ainda nem chegou perto.", q);
      }
      if (!lider(t, q)) return;
      const vem = (t.m.lendo ?? 0) >= QUIETO;
      poeProp(livro, "fendas:estado", vem ? 2 : 0);
      const onde = chao(t, POLEIRO);
      voa(t, livro, vem ? sobre : { ...onde, y: onde.y + 1 }, 0.45);
      brilho(t, { ...estante, y: estante.y + 1.2 });
    },
  });
}

// ======================= AS SEMENTES FUJONAS =======================
const CANTEIRO: P3 = { d: 4, w: 0 };
const TOCAS: P3[] = [{ d: 3, w: -4 }, { d: 7, w: -3 }, { d: 9, w: 0 }, { d: 7, w: 3 }, { d: 3, w: 4 }];
export const FUJONAS = [
  { nome: "§aA medrosa", dica: "Ela foge de quem chega de pé. Chegue abaixado." },
  { nome: "§aA envergonhada", dica: "Ela não gosta de ser olhada. Olhe para outro lado e abaixe junto dela." },
  { nome: "§aA pulona", dica: "Essa só se pega no ar: pule em cima." },
  { nome: "§aA carente", dica: "Chegue perto e ela gruda em você. Leve-a andando até o canteiro, sem correr." },
  { nome: "§aA dorminhoca", dica: "Fique parado ao lado até ela acordar. Só então abaixe." },
];
const COCHILO = 60;

function foge(t: Tentativa, q: Participante, texto: string) {
  const e = entidade(t, "semente");
  t.m.toca = (t.m.toca + 2) % TOCAS.length;
  toca(t, "dig.grass", e.location, 1.8);
  move(t, e, chao(t, TOCAS[t.m.toca]));
  t.m.sono = 0;
  diz(t, texto, q);
}

export function sementesFujonas(): Molde {
  return molde({
    id: "colher",
    texto: "Junte as cinco sementes fujonas no canteiro. Cada uma tem a sua manha.",
    meta: FUJONAS.length,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, CANTEIRO, ...TOCAS] })) return SEM_LUGAR;
      t.m.i = -1;
    },
    passo(t, q, s) {
      const n = Math.floor(t.n);
      const k = FUJONAS[n];
      if (!k) return;
      if (lider(t, q)) {
        if (t.m.i !== n || !entidade(t, "semente")?.isValid) {
          t.m.i = n;
          t.m.toca = n;
          t.m.sono = 0;
          t.m.segue = undefined;
          t.m.semente = boneco(t, chao(t, TOCAS[n]), k.nome, "fendas:semente_travessa");
          diz(t, `§e${k.dica}`);
        }
        brilho(t, { ...entidade(t, "semente").location, y: entidade(t, "semente").location.y + 0.9 }, [0.6, 1, 0.4, 0.9]);
        brilho(t, { ...chao(t, CANTEIRO), y: quadro(t).base.y + 0.4 });
      }
      const e = entidade(t, "semente");
      if (!e?.isValid) return;
      const antes: Vector3 = q.m.pos ?? s.pos;
      q.m.pos = { ...s.pos };
      const passo = plano(antes, s.pos);
      const longe = plano(s.pos, e.location);
      const toque = abaixou(q, s);
      const pega = () => {
        acertou(t, e.location);
        toca(t, "random.pop", e.location, 1.4);
        poeProp(e, "fendas:estado", 2);
        move(t, e, chao(t, { d: CANTEIRO.d, w: CANTEIRO.w + n - 2 }));
        // fica no canteiro, já em flor
        (t.m.flores ??= []).push(e);
        t.m.semente = undefined;
        soma(t);
      };
      if (n === 0) {
        // abaixado é só chegar; de pé ela corre
        if (longe < 3.5 && !s.agachado) return foge(t, q, "§7Passos! Ela já está em outro canto.");
        if (s.agachado && longe <= 1.8) pega();
      } else if (n === 1) {
        if (longe < 8 && mira(q.p, { ...e.location, y: e.location.y + 0.4 }, 10, 22)) return foge(t, q, "§7Ela ficou vermelha e sumiu dali.");
        if (toque && longe <= 2) pega();
      } else if (n === 2) {
        if (!s.noChao && longe <= 1.8) pega();
        else if (toque && longe <= 1.8) foge(t, q, "§7Ela pulou por cima da sua mão.");
      } else if (n === 3) {
        if (!t.m.segue && longe <= 2) {
          t.m.segue = q.id;
          diz(t, "§dEla grudou. Para o canteiro, devagar.", q);
        }
        if (t.m.segue !== q.id) return;
        if (q.p.isSprinting || (passo > 1.05 && passo < 3) || longe > 6) {
          t.m.segue = undefined;
          return diz(t, "§7Depressa demais: ela se sentou e ficou emburrada. Volte buscá-la.", q);
        }
        if (longe > 1.2) voa(t, e, { x: s.pos.x, y: chao(t, CANTEIRO).y, z: s.pos.z }, 0.5);
        if (plano(e.location, chao(t, CANTEIRO)) <= 1.8) pega();
      } else {
        const acordou = t.m.sono >= COCHILO;
        if (longe <= 2.2 && passo < 0.08) {
          if (!acordou && (t.m.sono += 4) >= COCHILO) diz(t, "§dEla se espreguiça.", q);
        } else if (longe < 4 && passo > 0.25 && !acordou) t.m.sono = 0;
        if (!toque || longe > 2.2) return;
        if (t.m.sono >= COCHILO) pega();
        else foge(t, q, "§7Acordou assustada e rolou para longe. Devagar.");
      }
    },
    limpa(t) {
      t.m.flores = [];
    },
  });
}

// ======================= A SOMBRA TEIMOSA =======================
const POSTO: P3 = { d: 5, w: 0 };
export const BIRRAS = [
  "Sua sombra está emburrada. Só conversa com quem cumprimenta: perto dela, abaixe e levante três vezes.",
  "Ela faz tudo ao contrário. Quer que ela chegue perto? Então afaste-se.",
  "Ela só imita quando acha que ninguém está vendo. Vire as costas e fique abaixado.",
  "Quase lá. Olhando para ela: pule, abaixe e pule de novo.",
];
const DANCA = ["salto", "abaixar", "salto"] as const;

export function sombraTeimosa(): Molde {
  return molde({
    id: "imitar",
    texto: "Sua sombra se recusa a imitar você. Convença-a.",
    meta: BIRRAS.length,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, { d: 2, w: 0 }, POSTO] })) return SEM_LUGAR;
      t.m.sombra = boneco(t, chao(t, POSTO), "§8Sua sombra", "fendas:sombra_desobediente");
      t.m.i = -1;
    },
    passo(t, q, s) {
      const e = entidade(t, "sombra");
      const n = Math.floor(t.n);
      if (!e.isValid || n >= BIRRAS.length) return;
      if (lider(t, q)) {
        if (t.m.i !== n) {
          t.m.i = n;
          t.m.conta = 0;
          t.m.passo = 0;
          diz(t, `§e${BIRRAS[n]}`);
        }
        vira(e, s.pos);
        if (t.m.gesto && s.agora >= t.m.gesto) {
          t.m.gesto = 0;
          poeProp(e, "fendas:estado", 0);
        }
      }
      const longe = plano(s.pos, e.location);
      const toque = abaixou(q, s);
      const salto = !s.noChao && !q.m.noAr;
      q.m.noAr = !s.noChao;
      const faz = (estado: number) => {
        poeProp(e, "fendas:estado", estado);
        t.m.gesto = s.agora + 16;
      };
      const feito = (texto: string) => {
        acertou(t, e.location);
        faz(2);
        diz(t, `§a${texto}`);
        soma(t);
      };
      const vendo = mira(q.p, { ...e.location, y: e.location.y + 1 }, 24, 35);
      if (n === 0) {
        if (!toque || longe > 4) return;
        t.m.conta++;
        toca(t, "note.harp", e.location, 0.7 + t.m.conta * 0.3);
        faz(t.m.conta < 3 ? 3 : 2);
        if (t.m.conta >= 3) feito("Ela devolve a reverência, de má vontade.");
      } else if (n === 1) {
        if (longe >= 8) {
          move(t, e, chao(t, { d: 2, w: 0 }));
          feito("Ofendida por ser abandonada, ela vem atrás.");
        } else if (longe < 2.5 && lider(t, q) && !t.m.gesto) {
          faz(5);
          move(t, e, chao(t, POSTO));
          diz(t, "§7Você chegou perto, e ela foi para o outro lado.", q);
        }
      } else if (n === 2) {
        if (!s.agachado || longe > 7) return;
        if (vendo) {
          if (!t.m.gesto) faz(3);
          t.m.conta = 0;
          return;
        }
        if ((t.m.conta += 4) >= 40) feito("Você ouve um joelho de sombra estalar: ela se abaixou também.");
      } else {
        const g = salto ? "salto" : toque ? "abaixar" : undefined;
        if (!g || !vendo || longe > 8) return;
        if (g !== DANCA[t.m.passo]) {
          t.m.passo = 0;
          faz(5);
          return diz(t, "§7Ela erra de propósito. Do começo: pular, abaixar, pular.", q);
        }
        faz(2);
        toca(t, "note.bell", e.location, 0.8 + t.m.passo * 0.3);
        if (++t.m.passo >= DANCA.length) feito("Vocês terminam juntos. Ela finge que foi ideia dela.");
      }
    },
  });
}
