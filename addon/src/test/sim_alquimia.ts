/**
 * Alquimia: a regra e todas as receitas, descobrir propriedades, erro e quase acerto, nada se perde, duas pessoas na mesma panela,
 * maestria com teto, papéis de baú e os favores de quem ensina. Disparo: scriptevent fendas:simalquimia
 */
import { BlockPermutation, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getData, worldGet, worldSet } from "../core/data";
import { log, now } from "../core/util";
import {
  BORRA, INGREDIENTE, INGREDIENTES, PAPEIS, PONTOS, POUPA, DESCOBERTA, REPETICOES, REPETIR, RECEITAS, UM_A_MAIS, FORCA_POR_NIVEL, OPOSTOS,
  anotada, dica, mandam, marcas, misturas, resultado, PISTAS,
} from "../magia/alquimia_dados";
import { Panela, abreCom, caldeiraoTeste, daPara, donoDe, larga, mistura, nivel, papelDoBau, panela, prepara, quantos, refaz, situacao, sorte } from "../magia/caldeirao";
import { Mostra, abreCaldeirao } from "../magia/caldeirao_tela";
import { vantagemDeBruxa } from "../magia/caldeirao_vantagem";
import { FORCA_ITEM, PREPAROS } from "../magia/preparos_dados";
import { FAVORES, Mestre } from "../quests/alquimia_favores";
import { falaComMorador } from "../quests/alquimia";
import { falaComBruxa } from "../quests/bruxas";
import { chainSpawnTag, chainState } from "../quests/chains";
import { killHooks } from "../realm/mobs";
import { kitArmaduras } from "../realm/armaduras";
import { abas, monta } from "../ui/diario";
import { abaAlquimia } from "../ui/diario_alquimia";
import { CASAS } from "../world/casas_bruxa";
import { LUGARES_DE_ENSINO, sitioEm } from "../world/alq";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x: unknown = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simalquimia]", n, String(x)));
  log("----- sim alquimia começou -----");
  const gente: Player[] = [];
  const dim = world.getDimension("overworld"),
    X = TEST_ZONE_X + 2300,
    Y = 200,
    Z = TEST_ZONE_Z;
  const sitios = worldGet<Record<string, unknown>>("struct_sites", {});
  const rnd = sorte.rnd;
  try {
    // ---------------- a regra, sem jogo ----------------
    const todas = misturas();
    const por = new Map<string, string[][]>();
    for (const m of todas) {
      const r = resultado(m);
      (por.get(r) ?? por.set(r, []).get(r)!).push(m);
    }
    check("entre 24 e 30 ingredientes", INGREDIENTES.length >= 24 && INGREDIENTES.length <= 30, INGREDIENTES.length);
    const combinado = PREPAROS.filter((q) => q.id !== BORRA).map((q) => q.id);
    check("todo preparo do combinado tem receita e pista, e só eles", combinado.every((id) => RECEITAS[id] && PISTAS[id]) && Object.keys(RECEITAS).every((id) => combinado.includes(id)), combinado.length);
    for (const id of combinado) {
      const L = por.get(id) ?? [];
      const semRaro = L.filter((m) => m.every((x) => !INGREDIENTE.get(x)!.raro)).length;
      check(`${id}: ao menos duas combinações`, L.length >= 2, `${L.length} (${semRaro} só com coisa comum)`);
    }
    check("poção de bruxa e elixir pedem coisa rara", combinado.filter((id) => /bruxa_|elixir_|sagrado/.test(id)).every((id) => por.get(id)!.every((m) => m.some((x) => INGREDIENTE.get(x)!.raro))));
    check("óleos de fogo e gelo e os frascos saem só com coisa comum", ["oleo_fogo", "oleo_gelo", "frasco_acido", "frasco_nevoa", "frasco_gelo"].every((id) => por.get("fendas:" + id)!.some((m) => m.every((x) => !INGREDIENTE.get(x)!.raro))));
    check("misturas sem receita dão borra", (por.get(BORRA)?.length ?? 0) > 0, `${por.get(BORRA)?.length} de ${todas.length}`);
    check("nenhum laço: preparo não é ingrediente e Pena não entra", !INGREDIENTES.some((g) => g.id === "fendas:pena_celeste" || PREPAROS.some((q) => q.id === g.id)));
    check("opostos nunca mandam juntos", todas.every((m) => { const f = mandam(marcas(m)); return OPOSTOS.every(([a, b]) => !(f.includes(a) && f.includes(b))); }));
    check("nenhum ingrediente traz marcas opostas", INGREDIENTES.every((g) => OPOSTOS.every(([a, b]) => !(g.props.includes(a) && g.props.includes(b)))));
    check("a combinação anotada de cada receita dá nela", combinado.every((id) => resultado(anotada(id)) === id));
    const quase = por.get(BORRA)!.filter((m) => dica(m).startsWith("Quase"));
    check("há quase acertos com dica", quase.length > 0, quase.length);
    check("papéis e favores apontam para receitas que existem", [...Object.values(PAPEIS).flat(), ...Object.values(FAVORES).map((f) => f.preparo)].every((id) => !!RECEITAS[id]));
    const ensinadas = Object.values(FAVORES).map((f) => f.preparo);
    check("três de bruxa e duas outras, sem repetir", new Set(ensinadas).size === 5 && ["torta", "toco", "palafita"].every((k) => FAVORES[k as Mestre].preparo.includes("bruxa_")) && ["alquimista", "circulo_druida"].every((k) => !FAVORES[k as Mestre].preparo.includes("bruxa_")));
    check("cada ingrediente serve a alguma receita", INGREDIENTES.every((g) => todas.some((m) => m.includes(g.id) && resultado(m) !== BORRA)));
    check("mais repetir não passa de descobrir: o teto pede várias receitas", DESCOBERTA + REPETIR * REPETICOES < PONTOS[PONTOS.length - 1] / 4 && combinado.length * (DESCOBERTA + REPETIR * REPETICOES) >= PONTOS[PONTOS.length - 1]);
    check("tetos da maestria", Math.max(...UM_A_MAIS) <= 0.2 && Math.max(...POUPA) <= 0.2 && Math.max(...FORCA_POR_NIVEL) === 3);

    // ---------------- no jogo ----------------
    dim.runCommand(`tickingarea add circle ${X} ${Y} ${Z} 2 simalq true`);
    await wait(60);
    dim.runCommand(`fill ${X - 6} ${Y - 2} ${Z - 6} ${X + 6} ${Y - 2} ${Z + 6} stone`);
    dim.runCommand(`fill ${X - 6} ${Y - 1} ${Z - 6} ${X + 6} ${Y + 4} ${Z + 6} air`);
    const cria = (n: string, dx: number) => {
      const p = spawnSimulatedPlayer({ dimension: dim, x: X + dx, y: Y - 1, z: Z + 1.5 }, n + (now() % 1000), GameMode.Creative) as unknown as Player;
      gente.push(p);
      return p;
    };
    const p = cria("Sabia", 0.5),
      outro = cria("Outro", 2);
    await wait(30);
    const C = { x: X, y: Y, z: Z };
    const agua = (liquido = "water", cheio = 6) => dim.getBlock(C)!.setPermutation(BlockPermutation.resolve("minecraft:cauldron", { fill_level: cheio, cauldron_liquid: liquido }));
    const fogo = (id = "minecraft:campfire") => dim.setBlockType({ ...C, y: Y - 1 }, id);
    const pronto = () => {
      fogo();
      agua();
    };
    pronto();
    await wait(5);
    const bloco = () => dim.getBlock(C)!;
    check("água e fogueira acesa: serve", situacao(bloco()) === "ok", situacao(bloco()));
    fogo("minecraft:magma");
    check("magma também serve", situacao(bloco()) === "ok");
    fogo("minecraft:stone");
    check("sem fogo não serve", situacao(bloco()) === "sem_fogo", situacao(bloco()));
    fogo();
    agua("water", 0);
    check("sem água não serve", situacao(bloco()) === "sem_agua", situacao(bloco()));
    agua("lava");
    check("com lava não serve", situacao(bloco()) === "nao", situacao(bloco()));
    // o caldeirão das bruxas e do coven serve como está
    agua("water", 0);
    fogo("minecraft:podzol");
    worldSet("struct_sites", { ...sitios, "coven:force:simalq": { type: "coven", rx: 0, rz: 0, status: "done", center: { x: X, y: Y, z: Z } } });
    check("caldeirão do coven serve sem água nem fogo", situacao(bloco()) === "ok", situacao(bloco()));
    worldSet("struct_sites", sitios);
    pronto();
    await wait(2);
    check("balde, garrafa e tinta seguem o jogo; mão vazia e ingrediente abrem", ["minecraft:water_bucket", "minecraft:bucket", "minecraft:glass_bottle", "minecraft:potion", "minecraft:red_dye", "minecraft:leather_helmet", "minecraft:ink_sac", "minecraft:snowball"].every((i) => !abreCom(i)) && abreCom(undefined) && abreCom("minecraft:apple"));

    const k = panela(bloco());
    const inv = (q: Player) => q.getComponent("minecraft:inventory")!.container!;
    const zera = (q: Player) => {
      inv(q).clearAll();
      delete getData(q).alquimia;
      larga(q.id);
    };
    const da = (q: Player, ids: string[], n = 1) => ids.forEach((id) => inv(q).addItem(new ItemStack(id, n)));
    const acha = (q: Player, id: string) => {
      for (let i = 0; i < inv(q).size; i++) if (inv(q).getItem(i)?.typeId === id) return inv(q).getItem(i);
      return undefined;
    };
    const existe = (id: string) => {
      try {
        new ItemStack(id, 1);
        return true;
      } catch {
        return false;
      }
    };
    check("os itens dos preparos existem no pacote (chegam pela outra parte)", PREPAROS.every((q) => existe(q.id)), PREPAROS.filter((q) => !existe(q.id)).map((q) => q.id).join(" "));

    if ((world as unknown as { deMentira?: boolean }).deMentira) {
      // o toque no bloco: jogador simulado do servidor não dispara o evento com mão vazia de forma confiável
      const toca = (item?: string, agachado = false) => {
        const ev = { block: bloco(), player: p, itemStack: item ? new ItemStack(item) : undefined, isFirstEvent: true, cancel: false };
        (p as unknown as { isSneaking: boolean }).isSneaking = agachado;
        (world.beforeEvents.playerInteractWithBlock as unknown as { emit(e: unknown): void }).emit(ev);
        (p as unknown as { isSneaking: boolean }).isSneaking = false;
        return ev.cancel;
      };
      check("toque de mão vazia abre; agachado ou com balde, não", toca() && !toca(undefined, true) && !toca("minecraft:bucket") && !toca("minecraft:glass_bottle"));
      fogo("minecraft:stone");
      check("caldeirão comum sem fogo fica como é", !toca());
      pronto();
      await wait(3);
    }

    // ---------------- descobrir ----------------
    zera(p);
    sorte.rnd = () => 0.999;
    const fogoR = anotada("fendas:oleo_fogo");
    da(p, fogoR, 3);
    let telas: string[] = [];
    let passos: number[] = [];
    const roteiro: Mostra = async (_t, corpo, botoes) => {
      telas.push(corpo + "\n" + botoes.map((b) => b[0]).join("\n"));
      const q = passos.shift();
      return q === undefined ? -1 : q;
    };
    await abreCaldeirao(p, k, roteiro);
    check("antes de usar, as propriedades são incógnita", telas[0].includes("?, ?"));
    check("a tela não diz receita", !PREPAROS.some((q) => telas[0].includes(q.nome)));
    check("fechar não gasta nada", fogoR.every((id) => quantos(p, id) === 3));
    // os três primeiros botões de ingrediente e Misturar
    telas = [];
    passos = [2, 3, 4, 0];
    await abreCaldeirao(p, k, roteiro);
    check("pela tela: um de cada ingrediente sai e o preparo entra", fogoR.every((id) => quantos(p, id) === 2) && quantos(p, "fendas:oleo_fogo") === 1, `${fogoR.map((id) => quantos(p, id))} ${quantos(p, "fendas:oleo_fogo")}`);
    check("os três ficaram conhecidos", fogoR.every((id) => getData(p).alquimia!.ing!.includes(id)));
    check("a receita foi para o Diário e rendeu a descoberta", getData(p).alquimia!.rec!["fendas:oleo_fogo"]?.n === 1 && getData(p).alquimia!.xp === DESCOBERTA, JSON.stringify(getData(p).alquimia));
    telas = [];
    await abreCaldeirao(p, k, roteiro);
    check("depois de usar, a tela mostra as propriedades", !!telas[0].match(/quente/));
    check("e a panela ficou livre", donoDe(k) === undefined || caldeiraoTeste.donos.size <= 1);

    // ---------------- erro ----------------
    zera(p);
    const semDica = todas.find((m) => resultado(m) === BORRA && !dica(m).startsWith("Quase") && m.every((x) => !x.startsWith("fendas:")))!;
    da(p, semDica, 2);
    const f = mistura(p, k, semDica);
    check("mistura sem receita dá borra e gasta os três", typeof f !== "string" && f.preparo === BORRA && quantos(p, BORRA) === 1 && semDica.every((id) => quantos(p, id) === 1), typeof f === "string" ? f : f.preparo);
    check("borra não dá pontos nem receita", !getData(p).alquimia!.xp && !Object.keys(getData(p).alquimia!.rec!).length);
    const qm = quase.find((m) => m.every((x) => !x.startsWith("fendas:")))!;
    da(p, qm);
    const g = mistura(p, k, qm);
    check("quase acerto diz o que faltou ou sobrou", typeof g !== "string" && g.dica.startsWith("Quase"), typeof g === "string" ? g : g.dica);
    // o sapo: aparece e some
    sorte.rnd = () => 0.35;
    da(p, semDica);
    mistura(p, k, semDica);
    await wait(4);
    const sapos = () => dim.getEntities({ type: "minecraft:frog", location: C, maxDistance: 20 }).length;
    check("às vezes pula um sapo", sapos() === 1, sapos());
    await wait(130);
    check("o sapo vai embora sozinho", sapos() === 0, sapos());
    sorte.rnd = () => 0.999;

    // ---------------- nada se perde ----------------
    zera(p);
    da(p, fogoR, 2);
    check("ingrediente que falta: nada sai da mochila", typeof prepara(p, k, anotada("fendas:oleo_gelo")) === "string" && fogoR.every((id) => quantos(p, id) === 2));
    check("três iguais ou dois: recusado", typeof prepara(p, k, [fogoR[0], fogoR[0], fogoR[1]]) === "string" && typeof prepara(p, k, [fogoR[0], fogoR[1]]) === "string" && quantos(p, fogoR[0]) === 2);
    // o bloco quebra com a janela aberta
    let n = 0;
    await abreCaldeirao(p, k, async () => {
      if (n++ < 3) return 1 + n;
      dim.setBlockType(C, "minecraft:air");
      return 0;
    });
    check("quebrar o caldeirão com a janela aberta não gasta nada", fogoR.every((id) => quantos(p, id) === 2) && !quantos(p, "fendas:oleo_fogo"));
    check("e solta a panela", donoDe(k) === undefined);
    pronto();

    // ---------------- duas pessoas ----------------
    zera(outro);
    da(outro, fogoR);
    let fecha!: (n: number) => void;
    const abertaDeP = abreCaldeirao(p, k, () => new Promise<number>((r) => (fecha = r)));
    let viu = 0;
    await abreCaldeirao(outro, k, async () => (viu++, -1));
    check("uma pessoa por panela: a segunda espera", viu === 0 && donoDe(k) === p.id, viu);
    fecha(-1);
    await abertaDeP;
    await abreCaldeirao(outro, k, async () => (viu++, -1));
    check("quando a primeira fecha, a segunda usa", viu === 1 && donoDe(k) === undefined, viu);
    // sair no meio
    void abreCaldeirao(outro, k, () => new Promise<number>(() => {}));
    check("aberta e ocupada", donoDe(k) === outro.id);
    (outro as unknown as { disconnect(): void }).disconnect();
    gente.splice(gente.indexOf(outro), 1);
    await wait(10);
    check("sair no meio solta a panela", donoDe(k) === undefined, donoDe(k));
    await abreCaldeirao(p, k, async () => (viu++, -1));
    check("e outra pessoa usa em seguida", viu === 2);

    // ---------------- refazer e maestria ----------------
    zera(p);
    da(p, fogoR, 40);
    prepara(p, k, fogoR);
    check("refazer em quantidade", refaz(p, k, "fendas:oleo_fogo", 5) === 5 && quantos(p, "fendas:oleo_fogo") === 6, quantos(p, "fendas:oleo_fogo"));
    check("refazer tudo o que der", daPara(p, "fendas:oleo_fogo") === 34 && refaz(p, k, "fendas:oleo_fogo", 64) === 34 && daPara(p, "fendas:oleo_fogo") === 0, quantos(p, "fendas:oleo_fogo"));
    check("sem ingrediente diz o que falta", typeof refaz(p, k, "fendas:oleo_fogo", 1) === "string");
    check("repetir a mais barata para de ensinar", getData(p).alquimia!.xp === DESCOBERTA + REPETIR * REPETICOES && nivel(p) === 2, getData(p).alquimia!.xp);
    // várias receitas sobem até o quinto
    for (const id of Object.keys(RECEITAS)) {
      const c = anotada(id);
      for (let i = 0; i < 9; i++) {
        da(p, c);
        prepara(p, k, c);
      }
      for (let i = 0; i < inv(p).size; i++) inv(p).setItem(i, undefined);
    }
    check("descobrindo receitas chega ao nível 5 e não passa dos pontos dele", nivel(p) === 5 && getData(p).alquimia!.xp === PONTOS[4], getData(p).alquimia!.xp);
    zera(p);
    getData(p).alquimia = { xp: PONTOS[4] };
    da(p, fogoR);
    const forte = prepara(p, k, fogoR);
    check("nível 5: preparo com força 3", typeof forte !== "string" && acha(p, "fendas:oleo_fogo")?.getDynamicProperty(FORCA_ITEM) === 3, acha(p, "fendas:oleo_fogo")?.getDynamicProperty(FORCA_ITEM));
    check("sem sorte não rende nem poupa", typeof forte !== "string" && forte.quantos === 1 && !forte.poupou);
    sorte.rnd = () => 0;
    da(p, fogoR);
    const bom = prepara(p, k, fogoR);
    check("com sorte rende um a mais e poupa um", typeof bom !== "string" && bom.quantos === 2 && !!bom.poupou && quantos(p, bom.poupou) === 1, JSON.stringify(bom));
    sorte.rnd = () => 0.21;
    da(p, fogoR);
    const teto = prepara(p, k, fogoR);
    check("acima do teto não rende nem poupa", typeof teto !== "string" && teto.quantos === 1 && !teto.poupou);

    // ---------------- Bruxa do Pântano ----------------
    zera(p);
    check("sem o conjunto, sem vantagem", !vantagemDeBruxa(p));
    if (!(world as unknown as { deMentira?: boolean }).deMentira) {
      kitArmaduras(p, "bruxa_pantano", "m");
      await wait(60);
      check("com o conjunto completo, vantagem", vantagemDeBruxa(p));
      const sapo = anotada("fendas:bruxa_sapo");
      getData(p).alquimia = { xp: 0 };
      da(p, sapo);
      sorte.rnd = () => 0.04;
      const b = prepara(p, k, sapo);
      check("e ela vale nos preparos de bruxa", typeof b !== "string" && b.quantos === 2 && !!b.poupou, JSON.stringify(b));
    } else log("      [simalquimia] conjunto vestido: só no servidor");
    sorte.rnd = () => 0.999;

    // ---------------- papel no baú e Diário ----------------
    zera(p);
    check("o baú da torre guarda um papel, uma vez", papelDoBau(p, "torre_mago") === "fendas:elixir_coruja" && papelDoBau(p, "torre_mago") === undefined);
    check("anotada conta como conhecida e ainda rende a descoberta", getData(p).alquimia!.rec!["fendas:elixir_coruja"].n === 0 && !getData(p).alquimia!.xp);
    const paginas = () => {
      const aba = abaAlquimia(p, async () => {});
      const todasAbas = abas(p, aba);
      const maus: string[] = [];
      aba.estrelas.forEach((e, i) => {
        const t = monta(todasAbas, 0, i, false, 6 + i);
        if (t.botoes.length !== 23 || /undefined|NaN|\[object/.test(JSON.stringify(t)) || !t.corpo || e.nome.length > 26) maus.push(e.nome);
      });
      return { n: aba.estrelas.length, maus, aba };
    };
    let pg = paginas();
    check("Diário: página de Alquimia cabe nas estrelas", pg.n <= 7 && !pg.maus.length, pg.maus.join());
    check("o que falta aparece como pista, sem os ingredientes", !INGREDIENTES.some((q) => pg.aba.estrelas[4].texto.includes(q.nome)));
    getData(p).alquimia = { xp: PONTOS[4], ing: INGREDIENTES.map((q) => q.id), rec: Object.fromEntries(Object.keys(RECEITAS).map((id) => [id, { c: anotada(id), n: 1 }])) };
    pg = paginas();
    check("Diário cheio", !pg.maus.length && pg.aba.estrelas[3].texto.includes("Óleo de Brasa"), pg.maus.join());

    // ---------------- quem ensina ----------------
    zera(p);
    const centro = { x: X, y: Y, z: Z };
    for (const quem of Object.keys(FAVORES) as Mestre[]) {
      const fav = FAVORES[quem];
      const casa = CASAS.find((c) => c.id === quem);
      const vistas: string[][] = [];
      let fila: string[] = [];
      const m = async (_fala: string, respostas: string[]) => {
        vistas.push(respostas);
        const q = fila.shift();
        return q === undefined ? -1 : respostas.indexOf(q);
      };
      const fala = () => (casa ? falaComBruxa(p, { casa, key: "simalq", center: centro }, m) : falaComMorador(p, sitioEm(LUGARES_DE_ENSINO[quem as "alquimista"], centro), m));
      fila = [fav.botao, "§7Agora não"];
      await fala();
      check(`${quem}: o assunto aparece e recusar não prende`, vistas[0].includes(fav.botao) && !chainState(p, fav.id), vistas[0].join(" / "));
      fila = [fav.botao, fav.aceitar];
      await fala();
      check(`${quem}: favor aceito`, !!chainState(p, fav.id) && !chainState(p, fav.id)!.done && !getData(p).alquimia?.rec?.[fav.preparo]);
      const passo = fav.passo;
      if (passo.type === "collect") {
        da(p, [passo.item!], passo.need! - 1);
        fila = [fav.botao];
        await fala();
        check(`${quem}: com menos que o pedido não entrega`, !chainState(p, fav.id)!.done && quantos(p, passo.item!) === passo.need! - 1);
        da(p, [passo.item!]);
      } else {
        const morto = { location: p.location, hasTag: (t: string) => t === chainSpawnTag(fav.id), typeId: "minecraft:zombie", isValid: true, id: "simalq" };
        for (let i = 0; i < passo.need!; i++)
          for (const h of killHooks)
            try {
              h(p, morto as never, passo.spawn!.kind);
            } catch {}
        check(`${quem}: as mortes contam`, !!chainState(p, fav.id)!.done, chainState(p, fav.id)!.have);
      }
      fila = [fav.botao];
      await fala();
      check(`${quem}: ensina a receita`, !!getData(p).alquimia?.rec?.[fav.preparo] && !!chainState(p, fav.id)!.done);
      vistas.length = 0;
      await fala();
      check(`${quem}: quem já sabe não vê o assunto`, !vistas[0].includes(fav.botao));
    }
  } catch (e) {
    fails++;
    log("ERRO [simalquimia]", String(e), (e as Error)?.stack ?? "");
  } finally {
    sorte.rnd = rnd;
    worldSet("struct_sites", sitios);
    for (const q of gente) (q as unknown as { disconnect(): void }).disconnect();
    try {
      dim.runCommand("tickingarea remove simalq");
    } catch {}
  }
  log(`===== SIM (alquimia) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simalquimia") void run();
});
