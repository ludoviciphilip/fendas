/**
 * Molde DUELO: ecos que não ferem, vencidos usando a magia no momento certo.
 *  "moveis"  um alvo de cada vez, correndo de um lado a outro: atira-se onde ele vai estar;
 *  "juntar"  levas que só caem inteiras: espera-se o momento em que se juntam;
 *  "julgar"  três iguais, um só pisa o chão: é nele que o juízo cai.
 */
import { Entity, system } from "@minecraft/server";
import { Molde, Tentativa, diz, soma } from "../etapas";
import { SEM_LUGAR, acertou, acha, area, boneco, golpes, lider, meio, mira, molde, move, poe, ponto, quadro, some, tira, toca, volta } from "./comum";

export type Duelo =
  | { modo: "moveis"; texto: string; alvos: number; distancia: number; largura: number }
  | { modo: "juntar"; texto: string; levas: number[]; raio: number; ciclo: number; junto: number }
  | { modo: "julgar"; texto: string; rodadas: number };

const eco = (t: Tentativa, d: number, w: number, nome = "§dEco") => boneco(t, meio(ponto(quadro(t), { d, w })), nome);

function monta(t: Tentativa, k: Duelo): string | undefined {
  const chao = k.modo === "moveis" ? [{ d: 0, w: 0 }, ...area(k.distancia, k.distancia, -k.largura, k.largura)] : k.modo === "juntar" ? [{ d: 0, w: 0 }, ...area(4, 4 + 2 * k.raio, -k.raio, k.raio)] : [{ d: 0, w: 0 }, ...area(5, 5, -3, 3)];
  if (!acha(t, { chao })) return SEM_LUGAR;
  t.m.ecos = [] as Entity[];
}

function moveis(t: Tentativa, k: Extract<Duelo, { modo: "moveis" }>) {
  const i = Math.floor(t.n);
  let e: Entity | undefined = t.m.ecos[0];
  if (!e?.isValid) {
    t.m.ecos = [(e = eco(t, k.distancia, 0, "§bEco que corre"))];
    t.m.t0 = system.currentTick;
  }
  // vai e volta, cada um mais depressa que o anterior
  const fase = ((system.currentTick - t.m.t0) / (90 - 14 * i)) * Math.PI;
  move(t, e, meio(ponto(quadro(t), { d: k.distancia, w: Math.sin(fase) * k.largura })));
}

function juntar(t: Tentativa, k: Extract<Duelo, { modo: "juntar" }>) {
  const i = Math.floor(t.n),
    n = k.levas[i];
  const centro = { d: 4 + k.raio, w: 0 };
  if (t.m.leva !== i) {
    for (const e of t.m.ecos) some(t, e);
    t.m.leva = i;
    t.m.t0 = system.currentTick;
    t.m.ecos = [];
    for (let j = 0; j < n; j++) t.m.ecos.push(eco(t, centro.d, 0, "§dEco da Prova"));
  }
  const passou = (system.currentTick - t.m.t0) % k.ciclo;
  const juntos = passou >= k.ciclo - k.junto;
  if (passou >= k.ciclo - k.junto - 30 && passou < k.ciclo - k.junto - 26) {
    diz(t, "§eEles vão se juntar.");
    toca(t, "block.bell.hit", meio(ponto(quadro(t), centro)), 0.7);
  }
  const giro = (system.currentTick - t.m.t0) / 60;
  t.m.ecos.forEach((e: Entity, j: number) => {
    const a = giro + (j / n) * Math.PI * 2;
    const r = juntos ? 0.7 : k.raio;
    if (e.isValid) move(t, e, meio(ponto(quadro(t), { d: centro.d + Math.cos(a) * r, w: Math.sin(a) * r })));
  });
}

function sorteia(t: Tentativa) {
  for (const e of t.m.ecos) some(t, e);
  t.m.certo = Math.floor(Math.random() * 3);
  t.m.ecos = [-3, 0, 3].map((w, j) => {
    const e = eco(t, 5, w, "§7Visitante");
    // só o verdadeiro pisa o chão
    if (j !== t.m.certo) {
      const p = meio(ponto(quadro(t), { d: 5, w }));
      move(t, e, { ...p, y: p.y + 0.45 });
    }
    return e;
  });
}

export function duelo(k: Duelo): Molde {
  const meta = k.modo === "moveis" ? k.alvos : k.modo === "juntar" ? k.levas.length : k.rodadas;
  return molde({
    id: "duelo",
    texto: k.texto,
    meta,
    monta: (t) => monta(t, k),
    passo(t, q) {
      const meus = golpes(t, q).filter((g) => !g.fisico);
      const acertos: Set<string> = (t.m.acertos ??= new Set<string>());
      for (const g of meus) {
        if (t.n >= meta) break;
        const j = t.m.ecos.findIndex((e: Entity) => e.id === g.alvo);
        if (j < 0) continue;
        if (k.modo === "moveis") {
          acertou(t, t.m.ecos[j].location);
          some(t, t.m.ecos[j]);
          t.m.ecos = [];
          soma(t);
        } else if (k.modo === "julgar") {
          if (j === t.m.certo) {
            acertou(t, t.m.ecos[j].location);
            soma(t);
          } else volta(t, "§7Era só um eco. Repare em quem pisa o chão.");
          if (t.n < meta) sorteia(t);
        } else {
          if (!acertos.size) t.m.desde = system.currentTick;
          acertos.add(g.alvo);
        }
      }
      if (!lider(t, q)) return;
      if (k.modo === "julgar") {
        if (!t.m.ecos.length || t.m.ecos.some((e: Entity) => !e.isValid)) sorteia(t);
      } else if (k.modo === "moveis") moveis(t, k);
      else {
        if (acertos.size && system.currentTick - t.m.desde >= 12) {
          if (t.m.ecos.every((e: Entity) => acertos.has(e.id))) {
            acertou(t, t.m.ecos[0].location, 1);
            soma(t);
          } else diz(t, "§7Um escapou, e a leva se refez. Pegue todos de uma vez.");
          acertos.clear();
        }
        if (t.n < meta) juntar(t, k);
      }
    },
  });
}

/** dois ecos, um preso atrás das grades: amarre-os com o elo e fira o de fora para derrubar o de dentro */
export function elo(k: { texto: string; rodadas: number; ligado: number }): Molde {
  const LUGARES = [{ d: 6, w: -2 }, { d: 6, w: 2 }];
  const grades = (p: { d: number; w: number }) => [0, 1].flatMap((y) => [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([d, w]) => ({ d: p.d + d, w: p.w + w, y })));
  const limpa = (t: Tentativa) => {
    for (const e of (t.m.ecos ?? []) as Entity[]) some(t, e);
    for (const p of LUGARES) for (const g of grades(p)) tira(t, ponto(quadro(t), g));
    t.m.ecos = [];
  };
  return molde({
    id: "duelo",
    texto: k.texto,
    meta: k.rodadas,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, ...area(5, 7, -4, 4)] })) return SEM_LUGAR;
    },
    usou(t, q) {
      const alvo = ((t.m.ecos ?? []) as Entity[]).some((e) => e.isValid && mira(q.p, { ...e.location, y: e.location.y + 1.2 }, 20, 14));
      if (!alvo) return diz(t, "§7O elo não pegou em ninguém. Olhe para um eco.", q);
      t.m.ate = system.currentTick + k.ligado;
      for (const e of t.m.ecos as Entity[]) toca(t, "note.harp", e.location, 0.7);
      diz(t, "§dOs dois estão ligados. Fira o que você alcança.");
    },
    passo(t, q) {
      if (t.n >= k.rodadas) return;
      if (lider(t, q) && (t.m.rodada !== Math.floor(t.n) || (t.m.ecos as Entity[]).some((e) => !e.isValid))) {
        limpa(t);
        t.m.rodada = Math.floor(t.n);
        t.m.ate = 0;
        const preso = Math.floor(Math.random() * 2);
        poe(t, grades(LUGARES[preso]).map((g) => ponto(quadro(t), g)), "minecraft:iron_bars");
        t.m.ecos = [eco(t, LUGARES[1 - preso].d, LUGARES[1 - preso].w, "§dEco solto"), eco(t, LUGARES[preso].d, LUGARES[preso].w, "§5Eco preso")];
        golpes(t, q);
      }
      for (const g of golpes(t, q)) {
        if (!g.fisico) continue;
        if (g.alvo !== t.m.ecos[0]?.id) continue;
        if (system.currentTick > (t.m.ate ?? 0)) {
          diz(t, "§7Sem o elo, só esse sentiu, e riu. Amarre os dois primeiro.", q);
          continue;
        }
        for (const e of t.m.ecos as Entity[]) if (e.isValid) acertou(t, e.location);
        t.m.rodada = -1;
        limpa(t);
        soma(t);
        return;
      }
    },
  });
}
