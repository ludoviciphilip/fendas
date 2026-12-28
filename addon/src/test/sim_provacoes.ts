/**
 * As 24 provações: começam, avançam com a ação certa e não com a errada, sobrevivem a salvar/carregar e liberam o poder
 * certo. Os sinais do mundo são dados pelo teste; no fim, os sensores, os inimigos e a pessoa na estrada são conferidos
 * no mundo de verdade. scriptevent fendas:simprovacoes
 */
import { BlockVolume, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { setClass } from "../combat/state";
import { getData, worldGet, worldSet } from "../core/data";
import { health, log } from "../core/util";
import type { QuemFala } from "../quests/vila_conversa";
import { encerraForma } from "../races/formas";
import { falta, liberado, poderesDe, trocaDeRaca } from "../races/poderes";
import {
  Fato,
  PROVACOES,
  Sinais,
  comandoProvacao,
  conclui,
  diarioProvacao,
  estadoDe,
  falaViajante,
  iniciar,
  mestreDaVila,
  provaNaVila,
  provaTeste,
  sinais,
  zera,
} from "../races/provacoes";
import { withArea } from "../realm/arquipelago";
import { textoPoderes } from "../ui/menu";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const C: Vector3 = { x: TEST_ZONE_X + 5100.5, y: 200, z: TEST_ZONE_Z + 700.5 };
const at = (x: number, z: number, y = 0) => ({ x: C.x + x, y: C.y + y, z: C.z + z });
const RACAS = ["herdeiro", "shadar", "mudapele", "feerico", "ventano", "forjado"];

/** um mundo parado e sem nada: cada caso muda só o que importa */
const S = (o: Partial<Sinais> = {}): Sinais => ({
  pos: C,
  noite: false,
  luz: 15,
  mao: "",
  arma: false,
  chama: false,
  agachado: false,
  noChao: true,
  naAgua: false,
  forma: "",
  dia: 1,
  agora: 0,
  folhasAcima: false,
  olhar: { x: 1, z: 0 },
  animal: "",
  gente: false,
  inimigo: 999,
  piso: false,
  flores: { n: 0, lados: 0 },
  bloco: () => "",
  noBau: () => 0,
  ...o,
});

type Escolha = number | string;
interface Caso {
  errado: () => unknown;
  certo: () => unknown;
}

function casos(p: Player): Record<string, Caso[]> {
  const inv = () => p.getComponent("minecraft:inventory")!.container!;
  const da = (item: string, n: number) => void inv().addItem(new ItemStack("minecraft:" + item, n));
  const passa = (o: Partial<Sinais>, n = 1, andou = 0) => {
    for (let i = 0; i < n; i++) provaTeste.passo(p, S(o), andou);
  };
  const f = (fato: Fato, o: Partial<Sinais> = {}) => provaTeste.fato(p, fato, S(o));
  const vezes = (n: number, g: (i: number) => unknown) => {
    for (let i = 0; i < n; i++) g(i);
  };
  const mata = (o: Partial<Sinais> = {}, alvo = "x", meu = true) => f({ t: "matou", meu, porMim: true, alvo }, o);
  const queda = (altura: number, lufada = false) => f({ t: "queda", altura, lufada });
  const usou = (id: string, perto = 0, atravessou = 0, o: Partial<Sinais> = {}) => f({ t: "usou", id, perto, atravessou }, o);
  const bateu = (costas = false, alvo = "x") => f({ t: "bateu", inimigo: true, animal: false, costas, alvo });
  const ferido = (dano = 3) => f({ t: "ferido", dano });
  const colocou = (bloco: string, pos: Vector3) => f({ t: "colocou", bloco: "minecraft:" + bloco, pos });
  const E = () => estadoDe(p)!;
  const mostra = (escolha: Escolha) => async (_fala: string, resp: string[]) => (typeof escolha === "number" ? escolha : resp.indexOf(escolha));
  const q = (role: string, tag: string, name = "Teste"): QuemFala => ({ tag, name, role, raceId: getData(p).race, center: C });
  const fala = async (papel: string, escolha: Escolha = 0, tag = papel, nome = "Teste", o: Partial<Sinais> = {}) => {
    if (papel === "mestre") await mestreDaVila(p, q("mestre", tag, nome), mostra(escolha), () => S(o));
    else if (papel === "viajante") await falaViajante(p, mostra(escolha), () => S(o));
    else await provaNaVila(p, q(papel, tag, nome), mostra(escolha), () => S(o));
  };
  const mestre: Caso = { errado: () => fala("morador"), certo: () => fala("mestre") };
  const ferroNaMao = { mao: "minecraft:iron_sword", arma: true };
  const flores = { n: 10, lados: 8 };

  return {
    armadilha_estrada: [
      { errado: () => colocou("campfire", at(5, 0)), certo: () => colocou("campfire", at(60, 0)) },
      { errado: () => passa({ noBau: () => 3 }, 2), certo: () => (colocou("chest", at(62, 0)), passa({ noBau: () => 3 })) },
      { errado: () => mata({ pos: C }), certo: () => vezes(4, () => mata({ pos: at(60, 0) })) },
    ],
    estandarte_povo: [
      { errado: () => fala("morador"), certo: () => (da("bread", 3), fala("morador", 0, "a")) },
      { errado: () => (da("torch", 8), fala("morador", 0, "a")), certo: () => fala("guarda", 0, "b") },
      { errado: () => fala("mestre"), certo: () => (da("ladder", 6), fala("missoes", 0, "c")) },
      mestre,
    ],
    licao_aprendida: [
      { errado: () => (passa({ inimigo: 5 }, 10), bateu()), certo: () => passa({ inimigo: 5 }, 30) },
      { errado: () => f({ t: "esquivou" }, { inimigo: 999 }), certo: () => vezes(4, () => f({ t: "esquivou" }, { inimigo: 4 })) },
      { errado: () => mata({}, "x", false), certo: () => mata() },
    ],
    teimosia_povo: [
      { errado: () => fala("morador"), certo: () => fala("viajante") },
      { errado: () => fala("viajante"), certo: () => (da("bread", 5), fala("viajante")) },
      { errado: () => ((E().m.v = at(100, 0)), colocou("campfire", at(200, 200))), certo: () => colocou("campfire", at(100, 0)) },
      { errado: () => mata({ pos: C }), certo: () => vezes(6, () => mata({ pos: at(100, 0) })) },
      { errado: () => mata({}, "x", false), certo: () => vezes(3, () => mata()) },
      mestre,
    ],
    duplo_desbotado: [
      { errado: () => (passa({ luz: 15 }, 5, 4), passa({ luz: 2, chama: true }, 5, 4)), certo: () => passa({ luz: 2 }, 30, 4) },
      { errado: () => passa({ luz: 2 }, 10), certo: () => passa({ luz: 2, agachado: true }, 60) },
    ],
    costurar_sombra: [
      { errado: () => usou("passo_veu", 1, 0), certo: () => vezes(5, () => usou("passo_veu", 1, 1)) },
      { errado: () => (bateu(false, "f"), mata({}, "f")), certo: () => vezes(3, (i) => (bateu(true, "c" + i), mata({}, "c" + i))) },
    ],
    virar_sombra: [{ errado: () => (passa({ inimigo: 50 }, 5), passa({ inimigo: 4 }, 5), bateu()), certo: () => passa({ inimigo: 4 }, 90) }, mestre],
    mil_anos: [
      { errado: () => passa({ luz: 15 }, 5, 10), certo: () => passa({ luz: 2 }, 20, 10) },
      { errado: () => (ferido(10), bateu()), certo: () => vezes(4, () => ferido(10)) },
      { errado: () => mata({}, "x", false), certo: () => vezes(6, () => mata()) },
      mestre,
    ],
    pele_rapina: [{ errado: () => (passa({ noite: false }, 5), passa({ noite: true }, 5), passa({ noite: true, arma: true })), certo: () => passa({ noite: true }, 360) }, mestre],
    pele_miuda: [
      { errado: () => passa({ animal: "vaca" }, 8), certo: () => ["a", "b", "c", "d"].forEach((a) => passa({ animal: a, agachado: true }, 5)) },
      { errado: () => (passa({ pos: at(30, 0) }), ferido()), certo: () => passa({ pos: at(100, 0) }) },
    ],
    pele_couraca: [
      { errado: () => mata(), certo: () => vezes(6, () => mata({ forma: "forma_bestial" })) },
      { errado: () => passa({ inimigo: 999 }, 5), certo: () => passa({ inimigo: 4 }, 90) },
    ],
    pele_mae: [
      { errado: () => passa({ naAgua: true }, 12), certo: () => [{ naAgua: true }, { pos: at(0, 0, 20) }, { folhasAcima: true }, { luz: 2 }].forEach((o) => passa({ ...o, agachado: true }, 8)) },
      { errado: () => mata(), certo: () => vezes(6, () => mata({ forma: "forma_bestial" })) },
      { errado: () => mata({ forma: "forma_bestial" }), certo: () => vezes(4, () => mata({ forma: "pele_mae" })) },
      { errado: () => passa({ forma: "pele_mae" }, 5), certo: () => (encerraForma(p, "vontade"), passa({}, 30)) },
      mestre,
    ],
    laco_espinhos: [
      {
        errado: () => fala("guarda", 0, "t1", "Pervinca", ferroNaMao),
        certo: async () => {
          await fala("guarda", 0, "t1", "Pervinca");
          await fala("morador", 0, "t2", "Cardo");
          await fala("missoes", 0, "t3", "Lumbrel");
        },
      },
      { errado: () => (da("dandelion", 1), fala("guarda", 0, "t1", "Pervinca")), certo: () => fala("morador", 0, "t2", "Cardo") },
      { errado: () => fala("mestre", "Cardo"), certo: () => fala("mestre", "Pervinca") },
    ],
    troca_justa: [
      { errado: () => fala("morador", 1, "m1"), certo: () => fala("morador", 0, "m1") },
      { errado: () => (da("poppy", 5), fala("morador", 0, "m1", "Teste", { dia: 2 })), certo: () => fala("morador", 0, "m1", "Teste", { dia: 3 }) },
      mestre,
    ],
    roda_cogumelos: [
      { errado: () => passa({ flores: { n: 3, lados: 2 } }, 6), certo: () => passa({ flores }, 5) },
      { errado: () => passa({ flores }, 6), certo: () => passa({ flores, pos: at(30, 0) }, 5) },
      { errado: () => usou("encanto_feerico", 0, 0, { pos: at(15, 0) }), certo: () => (usou("encanto_feerico"), usou("encanto_feerico", 0, 0, { pos: at(30, 0) })) },
    ],
    promessa: [
      { errado: () => fala("viajante", 1), certo: () => fala("viajante", 0) },
      { errado: () => ((E().m.v = at(60, 0)), mata({ ...ferroNaMao, pos: at(60, 0) })), certo: () => vezes(6, () => mata({ pos: at(60, 0) })) },
      { errado: () => mata({}, "x", false), certo: () => vezes(4, () => mata()) },
      { errado: () => fala("viajante", E().m.nomeV), certo: () => fala("viajante", E().m.nomeV, "viajante", "Teste", { dia: 2 }) },
      mestre,
    ],
    corrente_ascendente: [{ errado: () => (queda(8), queda(20, true)), certo: () => vezes(3, () => queda(15)) }, mestre],
    muralha_vento: [
      { errado: () => usou("lufada", 0), certo: () => vezes(5, () => usou("lufada", 1)) },
      { errado: () => (passa({ inimigo: 10 }, 5), ferido()), certo: () => passa({ inimigo: 10 }, 45) },
    ],
    prender_no_ar: [
      {
        errado: () => (da("feather", 3), passa({ mao: "minecraft:feather", agachado: true }, 8)),
        certo: () => [0, 30, 60].forEach((x) => passa({ mao: "minecraft:feather", agachado: true, pos: at(x, 0, 15) }, 5)),
      },
      { errado: () => queda(20), certo: () => queda(20, true) },
      mestre,
    ],
    olho_tempestade: [
      { errado: () => passa({ agachado: true, pos: at(10, 0) }, 10), certo: () => [at(50, 0), at(-50, 0), at(0, 50), at(0, -50)].forEach((pos) => passa({ agachado: true, pos }, 8)) },
      { errado: () => queda(15), certo: () => queda(25) },
      { errado: () => mata({}, "x", false), certo: () => vezes(8, () => mata()) },
      { errado: () => bateu(), certo: () => passa({ pos: at(50, 0) }) },
      mestre,
    ],
    braco_martelo: [
      { errado: () => passa({ piso: false }, 10), certo: () => passa({ piso: true }, 45) },
      { errado: () => usou("nucleo", 1), certo: () => vezes(2, () => usou("nucleo", 3)) },
    ],
    braco_canhao: [
      { errado: () => passa({}, 5), certo: () => passa({ pos: at(130, 0) }) },
      { errado: () => passa({ pos: at(130, 0), olhar: { x: 1, z: 0 } }, 10), certo: () => passa({ pos: at(130, 0), olhar: { x: -1, z: 0 } }, 40) },
      mestre,
    ],
    fortaleza: [
      { errado: () => usou("nucleo"), certo: () => colocou("poppy", at(2, 0)) },
      { errado: () => mata({ pos: at(30, 0), bloco: () => "minecraft:poppy" }), certo: () => vezes(8, () => mata({ bloco: () => "minecraft:poppy" })) },
    ],
    remontar: [
      { errado: () => fala("mestre", -1), certo: () => fala("mestre", 1) },
      { errado: () => passa({}, 10), certo: () => passa({ naAgua: true }, 60) },
      { errado: () => mata({}, "x", false), certo: () => vezes(10, () => mata()) },
      { errado: () => fala("guarda"), certo: () => (encerraForma(p, "vontade"), fala("mestre")) },
    ],
  };
}

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simprovacoes]", n, x));
  const dim = world.getDimension("overworld");
  const semCena = provaTeste.semCena;
  let zefira: boolean | undefined;
  let s: SimulatedPlayer | undefined;
  let varre: number | undefined;
  let pid = "";
  try {
    const X = Math.floor(C.x),
      Y = C.y,
      Z = Math.floor(C.z);
    await withArea(dim, "simprovacoes", { x: X - 24, y: Y - 2, z: Z - 24 }, { x: X + 24, y: Y + 10, z: Z + 24 }, async () => {
      await wait(30);
      dim.fillBlocks(new BlockVolume({ x: X - 20, y: Y - 1, z: Z - 20 }, { x: X + 20, y: Y - 1, z: Z + 20 }), "minecraft:grass_block");
      dim.fillBlocks(new BlockVolume({ x: X - 20, y: Y, z: Z - 20 }, { x: X + 20, y: Y + 8, z: Z + 20 }), "minecraft:air");
      varre = system.runInterval(() => {
        for (const e of dim.getEntities({ families: ["monster"], location: C, maxDistance: 60 })) if (!e.getTags().some((t) => t.startsWith("fendas_prova"))) e.remove();
      }, 5);
      s = spawnSimulatedPlayer({ dimension: dim, ...C }, "Provado" + (system.currentTick % 1000), GameMode.Survival);
      const p = s as unknown as Player;
      pid = p.id;
      await wait(20);
      setClass(p, "guerreiro");
      const d = getData(p);
      const inv = p.getComponent("minecraft:inventory")!.container!;
      provaTeste.parado.add(p.id);
      provaTeste.semCena = true;

      const prepara = (raca: string) => {
        trocaDeRaca(p, raca);
        zera(p);
        delete d.poderesLivres;
        d.lvl = 30;
        d.rep[raca] = 100;
      };

      // ---- a tabela ----
      // o quinto poder pede a Zéfira vencida (devolvido no fim)
      zefira ??= worldGet<boolean>("zefira_derrotada", false);
      worldSet("zefira_derrotada", true);
      const esperado = RACAS.flatMap((r) => poderesDe(r).filter((q) => q.ordem > 1).map((q) => q.id));
      check("há uma provação para cada uma das 24 habilidades", PROVACOES.length === 24 && esperado.length === 24 && esperado.every((x) => PROVACOES.some((q) => q.id === x)), `${PROVACOES.length}/${esperado.length}`);

      // ---- recusas ----
      prepara("shadar");
      let nao = iniciar(p, "estandarte_povo", C) ?? "";
      check("povo errado é recusado com o nome do povo", /Herdeiros/.test(nao) && !estadoDe(p), nao);
      nao = iniciar(p, "virar_sombra", C) ?? "";
      check("sem a anterior, é recusado dizendo qual", /Antes desta/.test(nao) && /Duplo/.test(nao), nao);
      check("id que não existe é recusado", !!iniciar(p, "nada", C));

      // ---- cada uma ----
      const roteiro = casos(p);
      for (const raca of RACAS) {
        prepara(raca);
        for (const q of poderesDe(raca).filter((x) => x.ordem > 1)) {
          const passos = roteiro[q.id];
          const def = PROVACOES.find((x) => x.id === q.id)!;
          if (!passos || passos.length !== def.etapas.length) {
            check(`${q.id}: roteiro do teste cobre as etapas`, false, `${passos?.length} de ${def.etapas.length}`);
            continue;
          }
          inv.clearAll();
          const nao2 = iniciar(p, q.id, C);
          check(`${q.id}: começa`, !nao2 && estadoDe(p)?.id === q.id, nao2 ?? "");
          let bom = true;
          for (let i = 0; i < passos.length && bom; i++) {
            const antes = { ...estadoDe(p)! };
            await passos[i].errado();
            const errado = estadoDe(p);
            check(`${q.id} etapa ${i + 1}: a ação errada não avança`, errado?.e === i && errado.n <= antes.n, `${errado?.e}/${errado?.n}`);
            // salvar e carregar no meio
            const salvo = JSON.stringify(estadoDe(p));
            provaTeste.esquece(p);
            check(`${q.id} etapa ${i + 1}: volta igual depois de recarregar`, JSON.stringify(estadoDe(p)) === salvo, salvo);
            check(`${q.id} etapa ${i + 1}: o Diário mostra`, diarioProvacao(p).includes(def.nome) && textoPoderes(p).includes(def.nome));
            await passos[i].certo();
            const depois = estadoDe(p);
            bom = i === passos.length - 1 ? !depois && !!d.provas?.includes(q.id) : depois?.e === i + 1;
            check(`${q.id} etapa ${i + 1}: a ação certa cumpre`, bom, `${depois?.e}/${depois?.n}`);
          }
          encerraForma(p, "troca");
          health(p)?.resetToMaxValue();
          check(`${q.id}: libera o poder certo`, liberado(p, q.id) && poderesDe(raca).filter((x) => x.ordem > q.ordem).every((x) => !liberado(p, x.id)));
          if (!bom) conclui(p, q.id); // segue para as próximas
        }
      }

      // ---- requisito faltando ----
      prepara("ventano");
      d.lvl = 1;
      d.rep.ventano = 0;
      const cedo = iniciar(p, "corrente_ascendente", C) ?? "";
      check("sem nível nem reputação, a provação é recusada", !estadoDe(p) && /nível 5/.test(cedo) && /reputação/.test(cedo), cedo);
      iniciar(p, "corrente_ascendente", C, true);
      conclui(p);
      const txt = falta(p, "corrente_ascendente") ?? "";
      check("cumprida sem nível nem reputação: não libera e diz o que falta", !liberado(p, "corrente_ascendente") && /nível 5/.test(txt) && /reputação/.test(txt) && !/provação/.test(txt), txt);

      // ---- troca de povo e comando ----
      prepara("forjado");
      iniciar(p, "braco_martelo", C);
      trocaDeRaca(p, "shadar");
      check("trocar de povo larga a provação", !estadoDe(p));
      await wait(2);
      prepara("forjado");
      comandoProvacao(p, "remontar");
      check("comando começa qualquer uma do povo", estadoDe(p)?.id === "remontar");
      comandoProvacao(p, "conclui");
      check("comando conclui", !!d.provas?.includes("remontar") && !estadoDe(p));
      comandoProvacao(p, "zera");
      check("comando zera", !d.provas && !estadoDe(p) && p.getDynamicProperty("fendas:prova") === undefined);

      // ---- sensores de verdade ----
      p.teleport(C);
      await wait(10);
      for (let x = -1; x <= 1; x++) for (let z = -1; z <= 1; z++) dim.setBlockType({ x: X + x, y: Y - 1, z: Z + z }, "minecraft:stone_bricks");
      check("sensor: piso lavrado", sinais(p).piso);
      for (const [x, z] of [[3, 0], [-3, 0], [0, 3], [0, -3], [2, 2], [-2, 2], [2, -2], [-2, -2]]) dim.setBlockType({ x: X + x, y: Y, z: Z + z }, "minecraft:poppy");
      const fl = sinais(p).flores;
      check("sensor: roda de flores", fl.n >= 8 && fl.lados >= 6, JSON.stringify(fl));
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword"));
      check("sensor: arma na mão", sinais(p).arma);
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:torch"));
      check("sensor: chama na mão, que não é arma", sinais(p).chama && !sinais(p).arma);
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, undefined);
      // uma cela fechada de pedra: sem céu e sem chama
      dim.fillBlocks(new BlockVolume({ x: X + 6, y: Y - 1, z: Z + 6 }, { x: X + 12, y: Y + 4, z: Z + 12 }), "minecraft:stone");
      dim.fillBlocks(new BlockVolume({ x: X + 8, y: Y, z: Z + 8 }, { x: X + 10, y: Y + 2, z: Z + 10 }), "minecraft:air");
      p.teleport(at(9, 9));
      await wait(60);
      const luz = sinais(p).luz;
      check("sensor: escuro dentro da pedra", luz <= 6, `${luz}`);
      p.teleport(C);
      await wait(20);

      // ---- cena de verdade: inimigos e a pessoa na estrada ----
      provaTeste.parado.delete(p.id);
      provaTeste.semCena = false;
      p.addEffect("resistance", 600, { amplifier: 4, showParticles: false });
      prepara("shadar");
      iniciar(p, "costurar_sombra", C, true);
      await wait(60);
      const meus = () => dim.getEntities({ tags: ["fendas_prova:" + pid] }).length;
      check("os inimigos da provação chegam", meus() > 0, `${meus()}`);
      zera(p);
      await wait(5);
      check("largando a provação, eles somem", meus() === 0, `${meus()}`);
      prepara("herdeiro");
      iniciar(p, "teimosia_povo", C, true);
      estadoDe(p)!.m.v = { x: X + 10, z: Z - 10 };
      await wait(60);
      const npc = () => dim.getEntities({ tags: ["fendas_prova_npc:" + pid] }).length;
      check("a pessoa na estrada aparece, uma só", npc() === 1, `${npc()}`);
      zera(p);
      await wait(5);
      check("e vai embora quando a provação acaba", npc() === 0, `${npc()}`);
    });
  } catch (x) {
    fails++;
    log("ERRO [simprovacoes]", String(x), (x as Error).stack ?? "");
  }
  if (zefira !== undefined) worldSet("zefira_derrotada", zefira);
  provaTeste.semCena = semCena;
  provaTeste.parado.delete(pid);
  if (varre !== undefined) system.clearRun(varre);
  try {
    for (const e of dim.getEntities({ location: C, maxDistance: 60 })) if (e.getTags().some((t) => t.startsWith("fendas_prova"))) e.remove();
    s?.disconnect();
  } catch (x) {
    log("[simprovacoes] limpeza falhou", String(x));
  }
  log(`===== SIM (provacoes) ${fails ? "FALHOU" : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simprovacoes") void run();
});
