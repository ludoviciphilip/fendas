/**
 * As lições das casas, do coven, das vilas e dos guardas (quests/moldes/licoes_casas.ts) e quem as oferece.
 * Para cada lição: errar volta, fazer certo conquista os dois que estão juntos, desistir e morrer limpam, tudo devolvido.
 * scriptevent fendas:simlicoes1 (casas Torta e do Toco e o alquimista), simlicoes2 (palafita e círculo druida), simlicoes3 (coven e Mestres),
 * simlicoes4 e simlicoes5 (guardas), simlicoes7 (nuvem e estrelas), simlicoes8 (grimório, sementes e sombra), simlicoes6 (as conversas, com a chave desligada e ligada) — SÓ no mundo de teste.
 * A magia solta é avisada ao motor como o jogo avisaria; a Maré é lançada de verdade.
 */
import { topicoReceita } from "../quests/alquimia_favores";
import { topicoTrinco } from "../quests/passaro_missao";
import { Entity, EquipmentSlot, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { CONQUISTA, porDestino } from "../build/fontes";
import { SKILLS } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { sustentando } from "../magia/conjuracao";
import { temporariosTeste } from "../magia/temporarios";
import { PEDIDOS, VOZES, falaComBruxa } from "../quests/bruxas";
import { temConquista } from "../quests/concede";
import { desistir, iniciar, missaoDe, missaoTeste } from "../quests/etapas";
import { licoesEm } from "../quests/ensino";
import { meio, ponto, quadro } from "../quests/moldes/comum";
import { GOLPES_DE_GUARDA } from "../quests/moldes/licoes_casas";
import { VIDA_MINIMA } from "../quests/moldes/preco";
import { CASAS, Sitio as Casa } from "../world/casas_bruxa";
import { Sitio as Coven } from "../world/coven";
import { calaNoRitual, falaComVoz } from "../world/coven_licoes";
import { ritualFingido } from "../world/coven_ritual";
import { golpeDoGuarda, licoesDoMestre } from "../world/vila_ensino";
import { sellableSkills } from "../world/villages";
import { INICIOS, estrela, rodadaDe } from "../quests/moldes/ceu_solto";
import { paradaDe } from "../quests/moldes/nuvem_fujona";
import { Cena, P, ate, fere, imita, olha, roda, solta, vai, vivo } from "./sim_moldes";
import { palco, wait } from "./sim_poderes_shadar";

type Ponto = [number, number];
const sobras = () => world.getDimension("overworld").getEntities({ tags: ["fendas_missao"] }).length;

async function abaixa(c: Cena) {
  c.p.isSneaking = true;
  await wait(8);
  c.p.isSneaking = false;
  await wait(8);
}

/** seguir com a magia que se lembra: sem ela o fugitivo não anda */
async function persegue(c: Cena, marcos: Ponto[]) {
  await vai(c, P(c, marcos[0][0], marcos[0][1]));
  await wait(8);
  c.check(`${c.id}: sem a magia ele não anda`, c.t.n === 0, `${c.t.n}`);
  await vai(c, P(c, 0, 0));
  for (const [d, w] of marcos) {
    if (!vivo(c)) break;
    await solta(c);
    await vai(c, P(c, d, w));
    await wait(8);
  }
}

const NINHOS: Ponto[] = [[7, -4], [8, 0], [7, 4]];
/** ao lado do ninho/poste, sem entrar nele */
const sob = (c: Cena, i: number) => P(c, NINHOS[i][0] - 1, NINHOS[i][1]);

async function guardaPorAviso(c: Cena, onde: () => Vector3 | undefined, cedo: Vector3) {
  await vai(c, cedo);
  await solta(c);
  c.check(`${c.id}: cedo demais não conta`, c.t.n === 0, `${c.t.n}`);
  for (let i = 0; i < 9 && vivo(c); i++) {
    await ate(() => !vivo(c) || !!c.t.m.aviso, 400);
    if (!vivo(c)) break;
    const q = onde();
    if (q) await vai(c, q);
    await solta(c);
  }
}

async function resiste(c: Cena) {
  await ate(() => !!c.t.m.golpe, 300);
  await ate(() => !c.t.m.golpe, 200);
  c.check(`${c.id}: sem a magia o golpe passa`, c.t.n === 0, `${c.t.n}`);
  for (let i = 0; i < 8 && vivo(c); i++) {
    await ate(() => !vivo(c) || !!c.t.m.golpe, 300);
    await vai(c, P(c, 0, 0));
    await solta(c);
    // quem é puxado anda de volta, como faria uma pessoa
    while (vivo(c) && c.t.m.golpe) {
      await vai(c, P(c, 0, 0));
      await wait(10);
    }
  }
}

async function escondido(c: Cena) {
  await vai(c, P(c, 14, 0));
  await wait(8);
  c.check(`${c.id}: sem a magia volta ao começo`, vivo(c) && c.t.n === 0, `${c.t.n}`);
  await vai(c, P(c, 0, 0));
  const q = () => c.t.gente.get(c.p.id);
  await solta(c);
  await vai(c, P(c, 5, 0));
  for (let i = 0; i < 8 && vivo(c) && !q()?.m.coberto; i++) {
    await solta(c);
    await wait(24);
  }
  await solta(c);
  await vai(c, P(c, 14, 0));
  await wait(8);
}

const COZINHA: { d: number; w: number }[] = [{ d: 4, w: -3 }, { d: 6, w: 3 }, { d: 7, w: -3 }, { d: 4, w: 3 }, { d: 6, w: 0 }];

const RESOLVE: Record<string, (c: Cena) => Promise<void>> = {
  async nuvem_estimacao(c) {
    const chega = async (dz = 1.2) => {
      await ate(() => !vivo(c) || !c.t.m.voo?.length, 600);
      const n: Entity = c.t.m.nuvem;
      const base = paradaDe(c.t, Math.floor(c.t.n));
      await vai(c, { x: n.location.x + dz, y: base.y, z: n.location.z }, { x: n.location.x + dz + 6, y: base.y + 1.6, z: n.location.z });
    };
    // em pé: banho, sem progresso
    await chega();
    await wait(40);
    c.check("nuvem: em pé só rende banho", c.t.n === 0 && c.t.m.banhos > 0, `${c.t.n}/${c.t.m.banhos}`);
    let correu = false;
    for (let i = 0; i < 12 && vivo(c); i++) {
      const parada = Math.floor(c.t.n);
      await chega(parada === 4 ? 0.3 : 1.2);
      await wait(40);
      if (!vivo(c)) break;
      if (parada === 1 && !correu) {
        correu = true;
        // passadas largas para lá e para cá, perto dela
        const n: Entity = c.t.m.nuvem,
          y = paradaDe(c.t, parada).y;
        for (let k = 0; k < 12 && c.t.n > 0; k++) await vai(c, { x: n.location.x + (k % 2 ? 1.2 : 2.7), y, z: n.location.z });
        await ate(() => !c.t.m.voo?.length, 600);
        c.check("nuvem: correr assusta e volta uma parada", c.t.n === 0, `${c.t.n}`);
        continue;
      }
      if (parada === 3) for (let k = 0; k < 3; k++) await abaixa(c);
      else if (parada < 3) c.p.isSneaking = true;
      await ate(() => !vivo(c) || c.t.n > parada, 300);
      c.p.isSneaking = false;
    }
  },
  async constelacao(c) {
    let errou = false;
    for (let i = 0; i < 30 && vivo(c); i++) {
      await ate(() => !vivo(c) || (c.t.m.r === rodadaDe(c.t.n) && !!c.t.m.ordem && system.currentTick >= (c.t.m.pausa ?? 0)), 200);
      if (!vivo(c)) break;
      const r = rodadaDe(c.t.n),
        presas = c.t.n - INICIOS[r],
        ordem: number[] = c.t.m.ordem;
      let i2 = ordem[presas % ordem.length];
      const erra = !errou && presas === 1;
      if (erra) i2 = ordem[(presas + 1) % ordem.length];
      await vai(c, P(c, 0, 0), estrela(c.t, r, i2));
      const antes = c.t.n;
      await solta(c);
      if (erra) {
        errou = true;
        c.check("estrelas: fora de ordem volta um trecho", c.t.n === antes - 1, `${antes} -> ${c.t.n}`);
      }
    }
  },
  fio_destino: (c) => persegue(c, [[7, 0], [9, 7], [2, 8], [0, -7]]),
  farol: (c) => persegue(c, [[6, 0], [10, -5], [4, -8], [9, 5], [2, 7]]),
  async olho_distante(c) {
    await ate(() => !!c.t.m.dentro, 80);
    await vai(c, sob(c, c.t.m.quer));
    await abaixa(c);
    c.check("ninhos: chute sem olhar não vale", c.t.n === 0, `${c.t.n}`);
    for (let i = 0; i < 6 && vivo(c); i++) {
      await ate(() => c.t.m.rodada === Math.floor(c.t.n), 80);
      const certo = c.t.m.quer;
      await vai(c, P(c, 1, 0), P(c, NINHOS[certo][0], NINHOS[certo][1], 3.5));
      await solta(c);
      const errado = i === 0;
      await vai(c, sob(c, errado ? (certo + 1) % 3 : certo));
      await abaixa(c);
      if (errado) c.check("ninhos: ninho errado não conta", c.t.n === 0, `${c.t.n}`);
    }
  },
  async ler_inimigo(c) {
    for (let i = 0; i < 6 && vivo(c); i++) {
      await ate(() => !vivo(c) || (c.t.m.rodada === Math.floor(c.t.n) && c.t.m.gente?.length === 3), 80);
      if (!vivo(c)) break;
      const falso = c.t.m.falso;
      await vai(c, P(c, 1, 0), P(c, NINHOS[falso][0], NINHOS[falso][1], 1.2));
      await solta(c);
      await fere(c, c.t.m.gente[i === 0 ? (falso + 1) % 3 : falso], "entityAttack");
      await wait(12);
      if (i === 0) c.check("visitantes: acusar quem falou a verdade não conta", c.t.n === 0, `${c.t.n}`);
    }
  },
  async miragens(c) {
    await ate(() => c.t.m.gente?.length === 3, 80);
    await vai(c, sob(c, c.t.m.certo));
    await abaixa(c);
    c.check("mestres: sem as miragens não vale", c.t.n === 0, `${c.t.n}`);
    for (let i = 0; i < 6 && vivo(c); i++) {
      await ate(() => !vivo(c) || (c.t.m.rodada === Math.floor(c.t.n) && c.t.m.gente?.length === 3), 80);
      if (!vivo(c)) break;
      await vai(c, P(c, 0, 0));
      await solta(c);
      await vai(c, sob(c, i === 0 ? (c.t.m.certo + 1) % 3 : c.t.m.certo));
      await abaixa(c);
      if (i === 0) c.check("mestres: a cópia não conta", c.t.n === 0, `${c.t.n}`);
    }
  },
  async dreno(c) {
    const vida = () => health(c.p)!.currentValue;
    for (let i = 0; i < 4 && vivo(c); i++) {
      const antes = vida();
      await vai(c, P(c, 2, 0));
      await abaixa(c);
      if (i === 0) {
        c.check("vela: cobra um coração", vida() === antes - 2, `${antes} -> ${vida()}`);
        await fere(c, c.t.m.sombra, "entityAttack");
        await wait(8);
        c.check("vela: a arma não toma de volta", c.t.n === 0 && !!c.t.m.sombra);
      }
      await fere(c, c.t.m.sombra);
      await wait(10);
    }
    c.check("vela: a vida volta toda", vida() >= health(c.p)!.effectiveMax, `${vida()}`);
  },
  async bolha(c) {
    await guardaPorAviso(c, () => P(c, Math.floor(c.t.n) * 3, c.t.m.lado * 2), P(c, 0, 1));
  },
  async ultimo_suspiro(c) {
    await guardaPorAviso(c, () => undefined, P(c, 2, 1));
  },
  async chuva_mansa(c) {
    await vai(c, P(c, 9, -1), P(c, 9, -4, 0.3));
    await olha(c, P(c, 9, -4, 0.3));
    await solta(c);
    c.check("chuva: o canteiro antes do fogo não pega", c.t.n === 0, `${c.t.n}`);
    for (const d of [6, 9]) for (const w of [-4, 0, 4]) {
      await vai(c, P(c, d - 3, w), P(c, d, w, 0.3));
      await solta(c);
    }
  },
  async trocar_material(c) {
    let errou = false;
    for (let i = 0; i < 8 && vivo(c); i++) {
      await ate(() => !vivo(c) || c.t.m.rodada === Math.floor(c.t.n), 80);
      if (!vivo(c)) break;
      const alvo = errou ? c.t.m.certa : (c.t.m.certa + 1) % 3;
      const lugar: Ponto = [[6, -4], [8, 0], [6, 4]][alvo] as Ponto;
      await vai(c, P(c, lugar[0] - 1, lugar[1]));
      await abaixa(c);
      if (!errou) {
        errou = true;
        c.check("amostras: a errada não serve", c.t.n === 0 && !c.t.m.leva);
        continue;
      }
      await vai(c, P(c, 2, 0));
      await abaixa(c);
    }
  },
  async arma_mudada(c) {
    for (let i = 0; i < 6 && vivo(c); i++) {
      await ate(() => !vivo(c) || c.t.m.rodada === Math.floor(c.t.n), 80);
      if (!vivo(c)) break;
      const lugar: Ponto = [[6, -4], [8, 0], [6, 4]][c.t.m.certa] as Ponto;
      await vai(c, P(c, lugar[0] - 1, lugar[1]));
      await solta(c);
      await vai(c, P(c, 2, 0));
      await solta(c);
    }
  },
  pele_pedra: resiste,
  poco_sombra: resiste,
  async sapo_brejo(c) {
    let errou = false;
    for (let i = 0; i < 12 && vivo(c); i++) {
      const n = c.t.n,
        prato = COZINHA[Math.floor(n)];
      await ate(() => !vivo(c) || c.t.m.fase === "olha" || c.t.m.fase === "cheio", 300);
      if (!vivo(c)) break;
      const sapo: Entity = c.t.m.sapo;
      const junto = P(c, prato.d - 1, prato.w);
      if (!errou) {
        errou = true;
        await vai(c, P(c, 0, 0));
        await ate(() => c.t.m.fase === "nova" || c.t.m.fase === "pulo", 400);
        c.check("cozinha: largado, ele come e nada conta", c.t.n === 0, `${c.t.n}`);
        continue;
      }
      if (n === 0) await vai(c, junto);
      else if (n === 1) {
        await vai(c, junto);
        c.p.isSneaking = true;
      } else if (n === 2) {
        while (vivo(c) && c.t.m.fase === "olha") await vai(c, P(c, prato.d - 1, prato.w, 1.2));
        await vai(c, junto);
      } else if (n === 3) await vai(c, P(c, 1, 0), { ...sapo.location, y: sapo.location.y + 0.6 });
      else {
        await vai(c, { x: sapo.location.x + 1, y: sapo.location.y, z: sapo.location.z });
        for (let k = 0; k < 3; k++) await abaixa(c);
      }
      await ate(() => !vivo(c) || c.t.n > n, 300);
      c.p.isSneaking = false;
    }
  },
  async abraco_mare(c) {
    await vai(c, P(c, 7, -2, 0));
    await wait(8);
    c.check("tábuas: cair devolve à margem", vivo(c) && c.p.location.y > quadro(c.t).base.y + 1 && c.t.n === 0);
    for (const [d, w] of [[3, 0], [5, 2], [7, 1], [9, -1], [11, 0], [14, 0]]) {
      if (!vivo(c)) break;
      await vai(c, P(c, d, w, 3));
    }
  },
  async mare(c) {
    const itens: Ponto[] = [[4, -5], [8, -3], [8, 0], [8, 3]];
    c.p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_erudito", 1));
    for (let i = 0; i < 60 && vivo(c); i++) {
      const k = c.t.m.feito.findIndex((f: number, n: number) => f < (n ? 2 : 1));
      if (k < 0) break;
      const [d, w] = itens[i < 3 ? 2 : k];
      await vai(c, P(c, d - 3, w), P(c, d, w, 0.5));
      if (sustentando(c.p) !== c.id) {
        castSelected(c.p);
        await wait(24);
      }
      await wait(20);
      if (i === 2) c.check("maré: o canteiro antes do tanque não bebe", c.t.n === 0, `${c.t.n}`);
    }
  },
  async maldicao_silencio(c) {
    await vai(c, P(c, 0, 0), P(c, -6, 0, 1));
    await solta(c);
    c.check("voz: para o lado errado não cala", c.t.n === 0, `${c.t.n}`);
    for (let i = 0; i < 4 && vivo(c); i++) {
      const e: Entity = c.t.m.npc;
      await olha(c, { ...e.location, y: e.location.y + 1 });
      await solta(c);
    }
  },
  async raizes_vivas(c) {
    await ate(() => (c.t.m.vindos ?? []).some((v: any) => v.e), 200);
    c.t.m.vindos.find((v: any) => v.e).d = 1.1;
    await wait(8);
    c.check("muda: chegou, a leva recomeça", vivo(c) && c.t.n === 0, `${c.t.n}`);
    for (let i = 0; i < 300 && vivo(c); i++) {
      for (const v of (c.t.m.vindos ?? []) as any[]) if (!v.morto && v.e?.isValid) await fere(c, v.e);
      await wait(8);
    }
  },
  async dom_vida(c) {
    await ate(() => !!c.t.m.bicho, 80);
    await vai(c, P(c, 0, -2));
    await solta(c);
    c.check("raposa: de longe não cura", c.t.n === 0, `${c.t.n}`);
    for (let i = 0; i < 3 && vivo(c); i++) {
      await ate(() => c.t.m.qual === i && !!c.t.m.bicho?.isValid, 80);
      const e: Entity = c.t.m.bicho;
      await vai(c, { x: e.location.x + 1, y: e.location.y, z: e.location.z });
      await solta(c);
      await wait(20);
      // vai à frente, devagar, até o círculo
      for (let k = 0; k < 20 && vivo(c) && c.t.n < i * 2 + 2; k++) {
        const alvo = meio(ponto(quadro(c.t), { d: 1, w: 0 }));
        const dx = alvo.x - e.location.x,
          dz = alvo.z - e.location.z,
          n = Math.hypot(dx, dz) || 1;
        await vai(c, { x: e.location.x + (dx / n) * 3.5, y: alvo.y, z: e.location.z + (dz / n) * 3.5 });
        await wait(8);
      }
    }
    c.check("raposa: a vida dada volta", health(c.p)!.currentValue >= health(c.p)!.effectiveMax);
  },
  async coro_hipnotico(c) {
    await solta(c);
    c.check("coral: fora do tempo não conta", c.t.n === 0, `${c.t.n}`);
    for (let i = 0; i < 5 && vivo(c); i++) {
      await ate(() => !vivo(c) || !!c.t.m.agora, 300);
      await solta(c);
    }
  },
  async maldicao_elo(c) {
    for (let i = 0; i < 4 && vivo(c); i++) {
      await ate(() => !vivo(c) || (c.t.m.rodada === Math.floor(c.t.n) && c.t.m.ecos.length === 2), 80);
      if (!vivo(c)) break;
      const solto: Entity = c.t.m.ecos[0];
      await vai(c, P(c, 3, 0), { ...solto.location, y: solto.location.y + 1.2 });
      if (i === 0) {
        await fere(c, solto, "entityAttack");
        await wait(8);
        c.check("elo: sem amarrar não conta", c.t.n === 0, `${c.t.n}`);
      }
      await solta(c);
      await fere(c, solto, "entityAttack");
      await wait(12);
    }
  },
  sudario_sombra: escondido,
  manto_sombra: escondido,
  async lamento(c) {
    await solta(c);
    c.check("lamento: por cima do choro não conta", c.t.n === 0, `${c.t.n}`);
    const PEDRAS: Ponto[] = [[7, -5], [9, 0], [7, 5]];
    for (let i = 0; i < 5 && vivo(c); i++) {
      await ate(() => !vivo(c) || !!c.t.m.ate, 600);
      if (!vivo(c)) break;
      await olha(c, P(c, PEDRAS[c.t.m.ultima][0], PEDRAS[c.t.m.ultima][1], 1));
      await solta(c);
    }
  },
  async acalanto(c) {
    await solta(c);
    c.check("cantiga: com ele alerta não entra", c.t.n === 0, `${c.t.n}`);
    for (let i = 0; i < 5 && vivo(c); i++) {
      await ate(() => !vivo(c) || !!c.t.m.bocejo, 400);
      await solta(c);
    }
  },
  garra_sombra: (c) => imita(c),
  async livro_faminto(c) {
    const pratos: Ponto[] = [[6, -3], [7, 0], [6, 3]];
    const livro = () => (c.t.m.livro as Entity).location;
    let errou = false;
    for (let i = 0; i < 12 && vivo(c) && c.t.n < 3; i++) {
      await ate(() => !vivo(c) || c.t.m.rodada === Math.floor(c.t.n), 80);
      const n = Math.floor(c.t.n);
      const k = !errou ? (c.t.m.certa + 1) % 3 : c.t.m.certa;
      if (n === 1) await ate(() => system.currentTick % 120 >= 72 && system.currentTick % 120 < 80, 260);
      await vai(c, P(c, pratos[k][0] - 1, pratos[k][1]));
      await abaixa(c);
      if (!errou) {
        errou = true;
        c.check("grimório: prato errado não conta", c.t.n === 0 && !c.t.m.leva, `${c.t.n}`);
        continue;
      }
      if (!c.t.m.leva) continue;
      await vai(c, { x: livro().x + 1.5, y: livro().y - 1, z: livro().z });
      await abaixa(c);
    }
    c.check("grimório: comeu as três refeições", !vivo(c) || c.t.n === 3, `${c.t.n}`);
    await vai(c, P(c, 2, -4));
    for (let i = 0; i < 4 && vivo(c); i++) {
      c.p.isSneaking = true;
      await wait(100);
      c.p.isSneaking = false;
      await wait(10);
    }
  },
  async sementes_travessas(c) {
    const e = () => c.t.m.semente as Entity | undefined;
    const junto = async (dx = 1.2) => {
      const q = e()!.location;
      await vai(c, { x: q.x + dx, y: q.y, z: q.z }, { x: q.x + dx + 6, y: q.y + 1.6, z: q.z });
    };
    const nova = (n: number) => ate(() => !vivo(c) || (c.t.m.i === n && !!e()?.isValid), 100);
    await nova(0);
    await junto();
    await wait(10);
    c.check("sementes: a medrosa foge de quem chega de pé", c.t.n === 0, `${c.t.n}`);
    for (let n = 0; n < 5 && vivo(c); n++) {
      await nova(n);
      for (let tenta = 0; tenta < 4 && vivo(c) && c.t.n === n; tenta++) {
        if (n === 0) {
          c.p.isSneaking = true;
          await wait(8);
          await junto();
          await wait(12);
          c.p.isSneaking = false;
          await wait(8);
        } else if (n === 1) {
          await junto();
          await abaixa(c);
        } else if (n === 2) {
          const q = e()!.location;
          await vai(c, { x: q.x + 1, y: q.y + 1.2, z: q.z });
          await wait(12);
        } else if (n === 3) {
          await junto();
          await wait(8);
          const alvo = P(c, 4, 0);
          for (let k = 0; k < 20 && vivo(c) && c.t.n === n; k++) {
            const q = c.p.location;
            const d = Math.hypot(alvo.x - q.x, alvo.z - q.z) || 1;
            await vai(c, { x: q.x + ((alvo.x - q.x) / d) * Math.min(0.8, d), y: alvo.y, z: q.z + ((alvo.z - q.z) / d) * Math.min(0.8, d) });
            await wait(6);
          }
        } else {
          await junto();
          await wait(90);
          await abaixa(c);
        }
      }
      c.check(`sementes: fujona ${n + 1} pega`, !vivo(c) || c.t.n > n, `${c.t.n}`);
    }
  },
  async sombra_desobediente(c) {
    // conquistada a lição, a sombra vai embora: fica valendo o último lugar dela
    let onde = P(c, 5, 0);
    const s = () => {
      const e = c.t.m.sombra as Entity | undefined;
      if (e?.isValid) onde = { ...e.location };
      return onde;
    };
    const perto = async (d: number) => vai(c, P(c, 5 - d, 0), { ...s(), y: s().y + 1 });
    const etapa = (n: number) => ate(() => !vivo(c) || c.t.m.i === n, 100);
    await etapa(0);
    await perto(3);
    for (let i = 0; i < 3; i++) await abaixa(c);
    await etapa(1);
    c.check("sombra: três reverências", !vivo(c) || c.t.n === 1, `${c.t.n}`);
    await vai(c, P(c, -4, 0));
    await etapa(2);
    c.check("sombra: afastar-se a traz", !vivo(c) || c.t.n === 2, `${c.t.n}`);
    await vai(c, P(c, 0, 0), { ...s(), y: s().y + 1 });
    c.p.isSneaking = true;
    await wait(40);
    c.check("sombra: olhando ela não imita", c.t.n === 2, `${c.t.n}`);
    await olha(c, P(c, -10, 0, 1));
    await etapa(3);
    c.p.isSneaking = false;
    await wait(12);
    c.check("sombra: de costas e abaixado ela imita", !vivo(c) || c.t.n === 3, `${c.t.n}`);
    for (let i = 0; i < 4 && vivo(c); i++) {
      await vai(c, P(c, 0, 0), { ...s(), y: s().y + 1 });
      for (const g of ["salto", "abaixar", "salto"]) {
        if (!vivo(c)) break;
        if (g === "abaixar") await abaixa(c);
        else {
          await vai(c, P(c, 0, 0, 1.2), { ...s(), y: s().y + 1 });
          await wait(6);
          await vai(c, P(c, 0, 0), { ...s(), y: s().y + 1 });
          await wait(8);
        }
      }
    }
  },
};
for (const id of Object.keys(GOLPES_DE_GUARDA)) RESOLVE[id] = (c) => imita(c);

const ARMA: Record<string, string> = {
  spear: "minecraft:iron_spear", melee: "minecraft:iron_sword", axe: "minecraft:iron_axe", dagger: "fendas:adaga_ferro", sword: "minecraft:iron_sword", mace: "minecraft:mace",
  greatsword: "fendas:espadona_ferro", shortsword: "fendas:espada_curta_ferro", hatchet: "fendas:machadinha_ferro", katana: "fendas:katana_ferro", bow: "minecraft:bow", gauntlet: "fendas:luvas_ferro",
};
const poeNaMao = (q: Player, id: string) => q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack(id, 1));
const prepara = (q: Player, id: string) => {
  // as lições de um povo pedem confiança
  getData(q).rep = { shadar: 100, feerico: 100, ventano: 100 };
  if (GOLPES_DE_GUARDA[id]) poeNaMao(q, ARMA[SKILLS[id].weapon!]);
};

const GRUPOS: [string, number, () => string[]][] = [
  ["licoes1", 20000, () => [...porDestino("casa_torta"), ...porDestino("casa_toco"), ...porDestino("alquimista")]],
  ["licoes2", 20600, () => [...porDestino("palafita"), ...porDestino("circulo_druida").filter((id) => id !== "sementes_travessas")]],
  ["licoes3", 21200, () => [...porDestino("coven"), ...porDestino("vila_shadar"), ...porDestino("vila_feerico"), ...porDestino("vila_ventano")].filter((id) => RESOLVE[id] && id !== "sombra_desobediente")],
  ["licoes4", 21800, () => porDestino("guarda").slice(0, 7)],
  ["licoes5", 22800, () => porDestino("guarda").slice(7)],
  ["licoes7", 23400, () => ["nuvem_estimacao", "constelacao"]],
  ["licoes8", 26400, () => ["livro_faminto", "sementes_travessas", "sombra_desobediente"]],
];

/** quem oferece: cada conversa com a chave desligada e ligada */
async function conversas() {
  await palco("licoes6", "herdeiro", 22400, async (T) => {
    const { check, p, amigo, C } = T;
    const dim = world.getDimension("overworld");
    const antes = CONQUISTA.ligada;
    const d = getData(p);
    const atributos = (n: number) => {
      for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = n;
    };
    /** responde pelos rótulos; guarda o que se viu */
    const vistos: { fala: string; respostas: string[] }[] = [];
    const roteiro = (...passos: string[]) => {
      vistos.length = 0;
      return async (fala: string, respostas: string[]) => {
        vistos.push({ fala, respostas });
        const quer = passos.shift();
        return quer === undefined ? -1 : respostas.findIndex((r) => r.includes(quer));
      };
    };
    const tudo = () => vistos.map((v) => `${v.fala} [${v.respostas.join(" / ")}]`).join(" || ");
    const casa = (i: number): Casa => ({ casa: CASAS[i], key: `sim${i}`, center: { x: C.x, y: C.y, z: C.z } });
    try {
      d.learned = [];
      delete d.conquistas;
      for (const [i, c] of CASAS.entries()) {
        CONQUISTA.ligada = false;
        await falaComBruxa(p, casa(i), roteiro());
        check(`${c.id}: desligada, a conversa é a de antes`, !vistos[0].respostas.includes(VOZES[c.id].botao), tudo());
        CONQUISTA.ligada = true;
        await falaComBruxa(p, casa(i), roteiro(VOZES[c.id].botao));
        check(`${c.id}: ligada, loja, pedido e lição juntos, em lista curta`, vistos[0].respostas.filter((r) => r !== topicoTrinco(p) && r !== topicoReceita(p, c.id)).length === 4 && vistos.length === 2 && vistos[1].respostas.length <= 7, tudo());
        check(`${c.id}: o pedido antigo continua`, vistos[0].respostas.includes("Precisa de alguma coisa?") && !!PEDIDOS[c.id]);
      }
      CONQUISTA.ligada = true;
      atributos(1);
      const lista = licoesEm(p, ["casa_toco"]);
      await falaComBruxa(p, casa(1), roteiro(VOZES.toco.botao, lista[0].rotulo));
      check("recusa por atributo diz qual e quanto", !!vistos[2] && /Falta: .*\d/.test(vistos[2].fala) && !missaoDe(p), tudo());
      atributos(60);
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_erudito", 1));
      await falaComBruxa(p, casa(0), roteiro(VOZES.torta.botao, "Fio do Destino", "Começar"));
      check("a lição começa pela conversa", !!missaoDe(p), tudo());
      desistir(p);
      await T.poe(T.eu, 0, 0);

      // ---- a vela nunca deixa menos de dois corações ----
      iniciar(p, "dreno", { lugar: "sim:vela", origem: { x: C.x, y: C.y, z: C.z }, frente: { x: 0, z: 1 } });
      const t = missaoDe(p);
      check("vela: começa", !!t);
      if (t) {
        const h = p.getComponent("minecraft:health") as unknown as { currentValue: number; setCurrentValue(v: number): void };
        h.setCurrentValue(VIDA_MINIMA);
        p.teleport(meio(ponto(quadro(t), { d: 2, w: 0 })), { keepVelocity: false });
        p.isSneaking = true;
        // a vida volta sozinha: sem segurar, ela passava do preço no meio da espera e a vela aceitava, com razão
        let menor = 99;
        for (let i = 0; i < 12; i++) {
          h.setCurrentValue(VIDA_MINIMA);
          await wait(1);
          menor = Math.min(menor, h.currentValue);
        }
        p.isSneaking = false;
        check("vela: fraco demais, ela recusa", menor >= VIDA_MINIMA && !t.m.sombra, `menor ${menor}, agora ${h.currentValue}, aceitou ${!!t.m.sombra}`);
        h.setCurrentValue(20);
        await wait(8);
        p.isSneaking = true;
        await wait(12);
        p.isSneaking = false;
        const pago = h.currentValue;
        desistir(p);
        check("vela: desistir devolve o que se deu", h.currentValue > pago, `${pago} -> ${h.currentValue}`);
      }

      // ---- Mestre de vila e guarda ----
      const quem = (role: string, raceId: string) => ({ tag: "sim_posto", name: "Teste", role, raceId, center: { x: C.x, y: C.y, z: C.z } });
      d.rep = {};
      await licoesDoMestre(p, quem("mestre", "herdeiro"), roteiro("Vou procurar"));
      check("Mestre sem lição aponta para o guarda", /guarda/.test(vistos[0].fala), tudo());
      check("Mestre não vende pergaminho", !sellableSkills("shadar").length);
      await licoesDoMestre(p, quem("mestre", "shadar"), roteiro("Garra", "Que trabalho"));
      check("sem reputação, o Mestre oferece o trabalho da vila na mesma conversa", vistos.length >= 3 && /reputação/.test(vistos[1].fala) && !missaoDe(p), tudo());
      d.rep = { shadar: 40 };
      await T.poe(T.eu, 0, 0);
      await licoesDoMestre(p, quem("mestre", "shadar"), roteiro("Garra", "Começar"));
      check("Amigo aprende com o Mestre", !!missaoDe(p), tudo());
      desistir(p);
      await T.poe(T.eu, 0, 0);

      d.rep = {};
      poeNaMao(p, "minecraft:iron_spear");
      await golpeDoGuarda(p, quem("guarda", "mudapele"), roteiro("Lança-Gancho", "Que trabalho"));
      check("guarda: sem reputação, trabalho da vila", vistos.length >= 3 && /reputação/.test(vistos[1].fala), tudo());
      poeNaMao(p, "minecraft:stick");
      await golpeDoGuarda(p, quem("guarda", "mudapele"), roteiro());
      check("guarda: sem a arma, diz qual trazer", /empunhando/.test(vistos[0]?.fala ?? ""), tudo());
      d.rep = { mudapele: 100 };
      poeNaMao(p, "minecraft:iron_spear");
      await golpeDoGuarda(p, quem("guarda", "mudapele"), roteiro("Lança-Gancho", "Começar"));
      check("guarda: mostra o golpe da arma na mão", missaoDe(p)?.missao.id === "lanca_gancho" && missaoDe(p)?.raca === "mudapele", tudo());

      // ---- sair do jogo no meio ----
      getData(amigo.p).rep = { mudapele: 100 };
      for (const k of Object.keys(getData(amigo.p).attr)) (getData(amigo.p).attr as Record<string, number>)[k] = 60;
      const tt = missaoDe(p)!;
      amigo.p.teleport(p.location);
      iniciar(amigo.p, "lanca_gancho", { lugar: "vila:sim_posto", raca: "mudapele" });
      check("o segundo entra com o mesmo guarda", missaoDe(amigo.p) === tt);
      amigo.s.disconnect();
      await wait(20);
      check("quem sai do jogo não derruba o outro", missaoDe(p) === tt && tt.gente.size === 1);
      desistir(p);
      check("nada sobra", !temporariosTeste.cenario.size && !sobras(), `${temporariosTeste.cenario.size} blocos, ${sobras()} bonecos`);

      // ---- coven ----
      const coven: Coven = { key: "sim", center: { x: C.x + 4, y: C.y - 3, z: C.z + 18 } };
      await T.poe(T.eu, 0, 0);
      ritualFingido.ligado = true;
      await falaComVoz(p, coven, roteiro());
      check("coven: na noite de ritual não se ensina", !missaoDe(p) && /Hoje/.test(vistos[0].fala), tudo());
      ritualFingido.ligado = false;
      iniciar(p, "maldicao_elo", { lugar: "coven:sim", origem: { x: C.x, y: C.y, z: C.z }, frente: { x: 0, z: 1 } });
      check("coven: a lição começa fora do ritual", !!missaoDe(p));
      ritualFingido.ligado = true;
      calaNoRitual();
      check("coven: o ritual encerra a lição, sem perda", !missaoDe(p) && !temConquista(p, "maldicao_elo") && !temporariosTeste.cenario.size && !sobras());
      check("sem tentativas penduradas", !missaoTeste.tentativas.size);
    } finally {
      CONQUISTA.ligada = antes;
      ritualFingido.ligado = false;
      desistir(p);
      log("[simlicoes6] fim", dim.id);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  const g = GRUPOS.find(([nome]) => ev.id === `fendas:sim${nome}`);
  if (g) void roda(g[0], g[1], g[2](), { resolve: RESOLVE, prepara, cada: false });
  if (ev.id === "fendas:simlicoes6") void conversas().catch((e) => log("ERRO [simlicoes6]", String(e), (e as Error).stack ?? ""));
});
