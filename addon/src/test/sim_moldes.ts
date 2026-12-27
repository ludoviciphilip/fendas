/**
 * Os moldes das lições (quests/moldes). Para cada lição: errar não dá nada, fazer certo conquista para os dois que estão
 * juntos e não sobra bloco nem boneco; para cada molde: desistir e morrer limpam.
 * scriptevent fendas:simmoldes1 (mudar, duelo, guardar, decifrar), fendas:simmoldes2 (seguir, imitar) e fendas:simmoldes3
 * (achar, resistir, ritmo, travessia) — SÓ no mundo de teste.
 * A magia solta é avisada ao motor como o jogo avisaria; se o projétil de verdade alcança o alvo só o jogo confirma.
 */
import { Entity, EquipmentSlot, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { LookDuration, SimulatedPlayer } from "@minecraft/server-gametest";
import { castSelected } from "../classes/abilities";
import { getData } from "../core/data";
import { dealDamage, health, living, log } from "../core/util";
import { aoSoltar } from "../magia/ajustes";
import { sustentando } from "../magia/conjuracao";
import { devolveBlocos, temporariosTeste } from "../magia/temporarios";
import { temConquista } from "../quests/concede";
import { MISSOES, Tentativa, desistir, missaoDe, missaoTeste } from "../quests/etapas";
import { meio, ponto, quadro } from "../quests/moldes/comum";
import { comecaLicao } from "../quests/moldes/licoes";
import { Boneco, palco, wait } from "./sim_poderes_shadar";

type T = Parameters<Parameters<typeof palco>[3]>[0];
type Check = T["check"];

export interface Cena {
  T: T;
  p: Player;
  t: Tentativa;
  check: Check;
  id: string;
}

export const P = (c: Cena, d: number, w: number, y = 0) => meio(ponto(quadro(c.t), { d, w, y }));
export const olha = async (c: Cena, q: Vector3) => {
  (c.p as unknown as SimulatedPlayer).lookAtLocation(q, LookDuration.Continuous);
  await wait(4);
};
/** vai até o ponto (no chão do cenário) e olha */
export const vai = async (c: Cena, onde: Vector3, para?: Vector3) => {
  c.p.teleport(onde, { keepVelocity: false });
  await wait(4);
  if (para) await olha(c, para);
};
export const solta = async (c: Cena) => {
  for (const f of aoSoltar) f(c.p, c.id);
  await wait(6);
};
export const fere = async (c: Cena, e: Entity, causa = "magic") => {
  if (e?.isValid) dealDamage(e, 5, c.p, causa);
  await wait(1);
};
export const ate = async (f: () => boolean, limite = 600) => {
  for (let i = 0; i < limite && !f(); i += 4) await wait(4);
  return f();
};
export const vivo = (c: Cena) => missaoTeste.tentativas.has(c.t);
const sobras = () => world.getDimension("overworld").getEntities({ tags: ["fendas_missao"] }).length;
const limpo = () => !missaoTeste.tentativas.size && !temporariosTeste.cenario.size && !sobras();

// ---------------- quem resolve cada molde ----------------
const RESOLVE: Record<string, (c: Cena) => Promise<void>> = {
  async jato_dagua(c) {
    const itens = [[5, -3, 0], [7, 1, 0], [5, 4, 0]];
    await vai(c, P(c, 9, -5), P(c, 9, -2, 1.5));
    await solta(c);
    c.check("jato: a roda antes do fogo não gira", c.t.n === 0, `${c.t.n}`);
    for (const [d, w] of itens) {
      await vai(c, P(c, d - 2, w), P(c, d, w, 0.5));
      await solta(c);
    }
    c.check("jato: três fogos apagados", c.t.n === 3, `${c.t.n}`);
    await vai(c, P(c, 9, 1), P(c, 9, -2, 1.5));
    await solta(c);
    c.check("jato: do lado errado a roda não gira", c.t.n === 3, `${c.t.n}`);
    for (let i = 0; i < 3; i++) {
      await vai(c, P(c, 9, -5), P(c, 9, -2, 1.5));
      await solta(c);
    }
  },
  async labareda(c) {
    await vai(c, P(c, 5, -3), P(c, 5, -1, 0.5));
    await olha(c, P(c, 5, -4, 0.5));
    await solta(c);
    c.check("labareda: fora da mira não acende", c.t.n === 0, `${c.t.n}`);
    for (const [de, para] of [[[2, 0], [5, 0]], [[2, 2], [5.5, 4.5]], [[3, -3.5], [8, -3.5]]]) {
      await vai(c, P(c, de[0], de[1]), P(c, para[0], para[1], 0.5));
      await solta(c);
    }
  },
  async lanca_solar(c) {
    await vai(c, P(c, 0, 0), P(c, -8, 0, 1.5));
    await solta(c);
    c.check("sol: fora de ordem nada abre", c.t.n === 0, `${c.t.n}`);
    for (const [d, y] of [[8, 1], [0, 6], [-8, 1]]) {
      await vai(c, P(c, 0, 0), P(c, d, 0, y + 0.5));
      await solta(c);
    }
  },
  async mao_mana(c) {
    const pratos = [[8, 3, 0], [8, -3, 0], [7, 0, 3]];
    for (let i = 0; i < 3; i++) {
      const [d, w, y] = pratos[i];
      (c.t.m.pesos[i] as Entity).teleport(P(c, d, w, y));
      await ate(() => !vivo(c) || c.t.m.posto[i] >= 3, 80);
    }
  },
  async espelho_luz(c) {
    const e = [[3, 0], [8, 4], [10, -3], [15, 1]];
    await vai(c, P(c, 3, 0), P(c, 3, -6, 1.2));
    await solta(c);
    c.check("luz: virado para a parede não avança", c.t.n === 0, `${c.t.n}`);
    for (let i = 0; i < 3; i++) {
      await vai(c, P(c, e[i][0], e[i][1]), P(c, e[i + 1][0], e[i + 1][1], 1.2));
      await solta(c);
    }
  },
  async lanca_gelo(c) {
    for (let i = 0; i < 4; i++) {
      await ate(() => !vivo(c) || !!c.t.m.ecos[0]?.isValid, 80);
      if (i === 0) {
        await fere(c, c.t.m.ecos[0], "entityAttack");
        await wait(8);
        c.check("duelo: espada não conta", c.t.n === 0, `${c.t.n}`);
      }
      await fere(c, c.t.m.ecos[0]);
      await wait(10);
    }
  },
  async meteoro(c) {
    await ate(() => c.t.m.ecos.length > 0, 80);
    await fere(c, c.t.m.ecos[0]);
    await wait(24);
    c.check("duelo: um só não desfaz a leva", c.t.n === 0, `${c.t.n}`);
    for (let n = 0; n < 3 && vivo(c); n++) {
      await ate(() => c.t.m.leva === n, 80);
      for (const e of [...c.t.m.ecos]) await fere(c, e);
      await wait(24);
    }
  },
  async julgamento(c) {
    await ate(() => c.t.m.ecos.length === 3, 80);
    await fere(c, c.t.m.ecos[(c.t.m.certo + 1) % 3]);
    await wait(12);
    c.check("duelo: o eco falso não conta", c.t.n === 0, `${c.t.n}`);
    for (let i = 0; i < 4 && vivo(c); i++) {
      await ate(() => c.t.m.ecos.length === 3 && c.t.m.ecos.every((e: Entity) => e.isValid), 80);
      await fere(c, c.t.m.ecos[c.t.m.certo]);
      await wait(12);
    }
  },
  async explosao_arcana(c) {
    await ate(() => (c.t.m.vindos ?? []).filter((v: any) => v.e).length >= 2, 300);
    await fere(c, c.t.m.vindos.find((v: any) => v.e).e);
    await wait(10);
    c.check("cristal: um eco só não conta", !c.t.m.vindos.some((v: any) => v.morto));
    while (vivo(c)) {
      const vivos = () => (c.t.m.vindos as any[]).filter((v) => !v.morto);
      await ate(() => !vivo(c) || vivos().filter((v) => v.e?.isValid).length >= Math.min(2, vivos().length), 400);
      if (!vivo(c)) break;
      for (const v of vivos().filter((v) => v.e?.isValid)) await fere(c, v.e);
      await wait(10);
    }
  },
  async muralha_chamas(c) {
    await ate(() => (c.t.m.vindos ?? []).some((v: any) => v.e), 200);
    const primeiro = c.t.m.vindos.find((v: any) => v.e);
    primeiro.d = 1.1;
    await wait(8);
    c.check("porta: chegou, a leva recomeça", vivo(c) && c.t.n === 0 && !c.t.m.vindos.some((v: any) => v.e && v.d <= 1.2), `${c.t.n}`);
    for (let i = 0; i < 300 && vivo(c); i++) {
      for (const v of (c.t.m.vindos ?? []) as any[]) if (!v.morto && v.e?.isValid) await fere(c, v.e);
      await wait(8);
    }
  },
  async bencao_forca(c) {
    await vai(c, P(c, 2, 1));
    await solta(c);
    c.check("sineiro: cedo demais não conta", c.t.n === 0, `${c.t.n}`);
    for (let i = 0; i < 8 && vivo(c); i++) {
      await ate(() => !vivo(c) || !!c.t.m.aviso, 300);
      await solta(c);
    }
  },
  async bencao_amparo(c) {
    for (let i = 0; i < 6 && vivo(c); i++) {
      await ate(() => !vivo(c) || !!c.t.m.aviso, 300);
      if (!vivo(c)) break;
      const d = Math.floor(c.t.n) * 3;
      if (i === 0) {
        await vai(c, P(c, d, -c.t.m.lado * 2));
        await solta(c);
        c.check("peregrino: do lado errado não ampara", c.t.n === 0, `${c.t.n}`);
      }
      await vai(c, P(c, d, c.t.m.lado * 2));
      await solta(c);
    }
  },
  async raio_saltador(c) {
    const pecas = [[7, -5], [9, -2], [9, 2], [7, 5]];
    const ordem = [0, 1, 2, 3].sort((a, b) => c.t.m.notas[a] - c.t.m.notas[b]);
    const mira = async (i: number) => {
      await vai(c, P(c, 0, 0), P(c, pecas[i][0], pecas[i][1], 0.6));
      await solta(c);
    };
    await mira(ordem[3]);
    c.check("hastes: fora do tom não acende", c.t.n === 0, `${c.t.n}`);
    for (const i of ordem) if (vivo(c)) await mira(i);
  },
  async retroceder(c) {
    const pecas = [[7, -4], [9, 0], [7, 4]];
    const ordem: number[] = [...c.t.m.quebra].reverse();
    const conserta = async (i: number) => {
      const vaso = P(c, pecas[i][0] - 1, pecas[i][1]);
      await vai(c, vaso);
      await wait(8);
      await vai(c, P(c, 0, 0));
      await wait(8);
      await vai(c, vaso);
      await solta(c);
      await wait(16);
    };
    await vai(c, P(c, pecas[ordem[0]][0] - 1, pecas[ordem[0]][1]));
    c.t.m.quebra; // parado ao lado do vaso desde o começo: não é voltar no tempo
    const q = c.t.gente.get(c.p.id)!;
    q.m.passos = [];
    await solta(c);
    await wait(16);
    c.check("vasos: parado ao lado não conserta", c.t.n === 0, `${c.t.n}`);
    await conserta(ordem[2]);
    c.check("vasos: fora de ordem não conserta", c.t.n === 0, `${c.t.n}`);
    for (const i of ordem) if (vivo(c)) await conserta(i);
  },
  async teleporte(c) {
    const m = [[6, 0], [10, 4], [6, 8], [2, 4], [9, -4]];
    await vai(c, P(c, 6, 0));
    await wait(8);
    c.check("seguir: andando ele não espera", c.t.n === 0, `${c.t.n}`);
    for (const [d, w] of m) {
      if (!vivo(c)) break;
      await vai(c, P(c, d, w));
      await solta(c);
    }
  },
  flores_aco: (c) => imita(c),
  martelo_juizo: (c) => imita(c),
  combo_cem_maos: (c) => imita(c),
  punho_fe: (c) => imita(c),
  async hino_guerra(c) {
    const pontos = [[10, -5, 0], [4, 8, 0], [-6, 3, 3]];
    await vai(c, P(c, 0, 0));
    await solta(c);
    c.check("hino: de longe só o eco", c.t.m.achadas.every((v: number) => !v));
    for (let i = 0; i < 3 && vivo(c); i++) {
      const [d, w, y] = pontos[i];
      await vai(c, P(c, d - 3, w), P(c, d, w, y + 0.5));
      if (i === 1) {
        await solta(c);
        c.check("hino: em pé a segunda não aparece", !c.t.m.achadas[1]);
        c.p.isSneaking = true;
      }
      if (i === 2) await olha(c, { ...P(c, d - 3, w), y: c.p.location.y + 12 });
      await solta(c);
      c.p.isSneaking = false;
      await vai(c, P(c, d, w));
      await wait(8);
    }
  },
  async juramento_luz(c) {
    await ate(() => !!c.t.m.golpe, 300);
    await ate(() => !c.t.m.golpe, 200);
    c.check("juramento: sem jurar o golpe passa", c.t.n === 0, `${c.t.n}`);
    for (let i = 0; i < 7 && vivo(c); i++) {
      await ate(() => !vivo(c) || !!c.t.m.golpe, 300);
      await vai(c, P(c, 0, 0));
      await solta(c);
      await ate(() => !vivo(c) || !c.t.m.golpe, 200);
    }
  },
  async tempo_lento(c) {
    const bate = () => fere(c, c.t.m.pendulo, "entityAttack");
    await ate(() => !!c.t.m.pendulo, 40);
    await bate();
    await wait(8);
    c.check("pêndulo: sem engrossar o tempo não há vão", c.t.n === 0, `${c.t.n}`);
    for (let i = 0; i < 12 && vivo(c); i++) {
      if (system.currentTick + 60 > (c.t.m.lento ?? 0)) await solta(c);
      const marca = c.t.m.batida;
      await ate(() => c.t.m.batida !== marca, 80);
      await wait(22);
      await bate();
      await wait(8);
    }
  },
  async canto_abrigo(c) {
    c.p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:violino_tempestade", 1));
    for (let i = 0; i < 80 && vivo(c); i++) {
      const fase = c.t.m.fase;
      const quer = !!fase?.verso;
      if (vivo(c) && (sustentando(c.p) === c.id) !== quer) {
        castSelected(c.p);
        await wait(20);
      }
      await wait(8);
    }
  },
  async flutuar(c) {
    const d = [[5, 0, 2], [9, 4, 3], [5, 8, 4], [1, 4, 5]];
    for (const [a, w, y] of d) {
      if (!vivo(c)) break;
      await vai(c, P(c, a, w, y));
      await wait(10);
    }
  },
  async ponte_mana(c) {
    await vai(c, P(c, 5, 0, 0));
    await wait(8);
    c.check("vão: cair devolve à margem", vivo(c) && c.p.location.y > quadro(c.t).base.y + 2 && c.t.n === 0, `${c.p.location.y}`);
    await vai(c, P(c, 10, 0, 3));
    await wait(10);
  },
  async apressar(c) {
    await vai(c, P(c, 3, -2));
    c.check("grades: fechadas antes da magia", world.getDimension("overworld").getBlock(P(c, 4, -2))?.typeId === "minecraft:iron_bars");
    await solta(c);
    for (const [d, w] of [[5, -2], [9, 2], [13, -2], [14, 0]]) {
      if (!vivo(c)) break;
      await vai(c, P(c, d, w));
    }
  },
};

export async function imita(c: Cena) {
  const M = { d: 4, w: 0 };
  const bate = async (lado: string, noAr = false) => {
    const [d, w] = lado === "golpe_esquerda" ? [4, -2] : lado === "golpe_direita" ? [4, 2] : lado === "golpe_atras" ? [6, 0] : [2, 0];
    await vai(c, P(c, d, w), P(c, M.d, M.w, 1));
    if (noAr) {
      (c.p as unknown as SimulatedPlayer).jump();
      await wait(3);
    }
    await fere(c, c.t.m.mestre, "entityAttack");
    await wait(8);
  };
  const faz = async (g: string) => {
    if (g === "abaixar") {
      c.p.isSneaking = true;
      await wait(10);
      c.p.isSneaking = false;
    } else if (g === "saltar") {
      await vai(c, P(c, 1, 0, 1.2));
      await vai(c, P(c, 1, 0));
    } else if (g === "ceu" || g === "chao") {
      await olha(c, { x: c.p.location.x + 0.3, y: c.p.location.y + (g === "ceu" ? 12 : -12), z: c.p.location.z });
      await wait(6);
      await olha(c, P(c, M.d, M.w, 1.6));
    } else if (g === "dois_golpes" || g === "tres_golpes") {
      await vai(c, P(c, 2, 0), P(c, M.d, M.w, 1));
      for (let i = 0; i < (g === "dois_golpes" ? 2 : 3); i++) {
        await fere(c, c.t.m.mestre, "entityAttack");
        await wait(8);
      }
      await wait(28);
    } else if (g === "lancar") await solta(c);
    else if (g === "tiro") {
      // o disparo de verdade: uma flecha que acerta o boneco
      await vai(c, P(c, 2, 0), P(c, M.d, M.w, 1));
      const flecha = world.getDimension("overworld").spawnEntity("minecraft:arrow", P(c, 3, 0, 2));
      if (c.t.m.mestre?.isValid) c.t.m.mestre.applyDamage(3, { damagingProjectile: flecha, damagingEntity: c.p });
      if (flecha.isValid) flecha.remove();
      await wait(8);
    } else await bate(g, g === "golpe_ar");
    await wait(8);
  };
  let errou = false;
  while (vivo(c)) {
    await ate(() => !vivo(c) || (!!c.t.m.demo && c.t.m.demo.i >= c.t.m.demo.seq.length), 600);
    if (!vivo(c)) break;
    const n = c.t.n,
      seq: string[] = [...c.t.m.demo.seq];
    await vai(c, P(c, 1, 0), P(c, M.d, M.w, 1.6));
    await wait(8);
    if (!errou) {
      errou = true;
      if (seq[0].includes("golpes")) {
        // um golpe só, e a pausa
        await bate("golpe");
        await wait(30);
      } else {
        await faz(seq[0].startsWith("golpe") ? "abaixar" : "golpe");
        if (seq[0].startsWith("golpe")) await faz("golpe_atras" === seq[0] ? "golpe" : "golpe_atras");
      }
      c.check(`${c.id}: gesto errado, ele mostra de novo`, vivo(c) && c.t.n === 0, `${c.t.n}`);
      continue;
    }
    for (const g of seq) if (vivo(c) && c.t.n === n) await faz(g);
    await ate(() => !vivo(c) || c.t.n > n, 60);
    if (vivo(c) && c.t.n === n) {
      c.check(`${c.id}: a sequência certa não contou`, false, seq.join());
      break;
    }
  }
}

// ---------------- o roteiro ----------------
function esquece(q: Player, id: string) {
  const d = getData(q);
  d.learned = (d.learned ?? []).filter((x) => x !== id);
  d.equip = (d.equip ?? []).filter((x) => x !== id);
  delete d.conquistas;
  delete d.entregas;
  delete d.missao;
  for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 60;
  q.getComponent("minecraft:inventory")!.container!.clearAll();
  q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, undefined);
}

export interface Roteiro {
  resolve?: Record<string, (c: Cena) => Promise<void>>;
  /** o que pôr na mão antes de cada lição */
  prepara?: (q: Player, id: string) => void;
  /** desistir e morrer em toda lição, não só na primeira de cada molde */
  cada?: boolean;
}
export async function roda(nome: string, dx: number, ids: string[], R: Roteiro = {}) {
  const resolve = R.resolve ?? RESOLVE;
  const zera = (q: Player, id: string) => {
    esquece(q, id);
    R.prepara?.(q, id);
  };
  await palco(nome, "herdeiro", dx, async (T) => {
    const { check, p, amigo, C } = T;
    const dim = world.getDimension("overworld");
    const comeca = async (q: Boneco, id: string) => {
      await T.poe(q, q === T.eu ? 0 : 1, 0);
      (q.p as unknown as SimulatedPlayer).lookAtLocation({ x: q.p.location.x, y: C.y + 1.6, z: C.z + 20 }, LookDuration.Continuous);
      await wait(4);
      return comecaLicao(q.p, id, undefined, true);
    };
    const vistos = new Set<string>();
    try {
      for (const id of ids) {
        const M = MISSOES.get(id)!;
        for (const q of [p, amigo.p]) zera(q, id);
        T.cura();

        if (R.cada || !vistos.has(M.molde.id)) {
          vistos.add(M.molde.id);
          await comeca(T.eu, id);
          check(`${M.molde.id}: desistir limpa`, desistir(p) && limpo(), `${temporariosTeste.cenario.size} blocos, ${sobras()} bonecos`);
          await comeca(T.eu, id);
          p.kill();
          await wait(20);
          check(`${M.molde.id}: morrer limpa e não dá nada`, !living(p) && limpo() && !temConquista(p, id), `${temporariosTeste.cenario.size} blocos, ${sobras()} bonecos`);
          await T.renasce(T.eu, 0, 0);
          zera(p, id);
        }

        const antes = health(p)!.currentValue;
        const nao = await comeca(T.eu, id);
        const t = missaoDe(p);
        check(`${id}: monta e começa`, !nao && !!t, nao ?? "");
        if (!t) continue;
        // o segundo entra junto, começando ao lado
        const junto = comecaLicao(amigo.p, id, undefined, true);
        check(`${id}: o segundo entra junto`, !junto && missaoDe(amigo.p) === t, junto ?? "");
        amigo.p.teleport(meio(ponto(quadro(t), { d: -2, w: 0 })), { keepVelocity: false });
        await wait(12);
        await resolve[id]({ T, p, t, check, id });
        await ate(() => !missaoTeste.tentativas.has(t), 100);
        check(`${id}: conquista para os dois`, temConquista(p, id) && temConquista(amigo.p, id), `etapa ${t.n}/${t.missao.molde.etapas[0].meta}`);
        desistir(p);
        desistir(amigo.p);
        await wait(12);
        check(`${id}: blocos e bonecos devolvidos`, limpo(), `${temporariosTeste.cenario.size} blocos, ${sobras()} bonecos`);
        await wait(40); // o tempo de uma queda, se o chão da lição sumiu debaixo dos pés
        const depois = health(p)!.currentValue;
        check(`${id}: ninguém perde vida`, depois >= antes - 0.01, `antes ${antes}, depois ${depois}`);
      }
    } finally {
      for (const q of [p, amigo.p]) if (q.isValid) desistir(q);
      devolveBlocos(true);
      log(`[sim${nome}] fim`, dim.id);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simmoldes1") void roda("moldes1", 18200, ["jato_dagua", "labareda", "lanca_solar", "mao_mana", "espelho_luz", "lanca_gelo", "meteoro", "julgamento", "explosao_arcana", "muralha_chamas", "bencao_forca", "bencao_amparo", "raio_saltador", "retroceder"]);
  if (ev.id === "fendas:simmoldes2") void roda("moldes2", 18800, ["teleporte", "flores_aco", "martelo_juizo", "combo_cem_maos", "punho_fe"]);
  if (ev.id === "fendas:simmoldes3") void roda("moldes3", 19400, ["hino_guerra", "juramento_luz", "tempo_lento", "canto_abrigo", "flutuar", "ponte_mana", "apressar"]);
});
