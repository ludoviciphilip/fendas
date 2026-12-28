/** Grimório: item, páginas, janela, baús e o livro no ar. scriptevent fendas:simgrimorio (SÓ no mundo de teste) */
import { ItemStack, Player, system, world } from "@minecraft/server";
import { FONTE } from "../build/fontes";
import { learn, migrate } from "../build/memory";
import { getData, worldGet, worldSet } from "../core/data";
import { restoreEssentials } from "../core/soulbound";
import { log } from "../core/util";
import { COMBINADAS, aoCombinar } from "../magia/combinadas";
import { ABRE, FECHA, GRIMORIO, LIVRO, PAGINA_ITEM, abertos, abreBau, achadas, faltam, faseDaCapa, fechaLivro, lugarDoLivro, makePage, obraEm, paginaDoItem, sobeLivro, sorteio, usaPagina, viraFolha } from "../magia/grimorio";
import { PAGINA, PAGINAS } from "../magia/grimorio_paginas";
import { recomeca } from "../races/poderes";
import { combinacoes, grimorioGanchos, monta, pistasPorDescobrir, type Onde } from "../ui/grimorio";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("grimorio", "herdeiro", 9100, async (T) => {
    const { check, p, C } = T;
    const inv = p.getComponent("minecraft:inventory")!.container;
    const vagas = () => Array.from({ length: inv.size }, (_, i) => i);
    const conta = (id: string) => vagas().filter((i) => inv.getItem(i)?.typeId === id).length;
    const limpa = () => vagas().forEach((i) => inv.setItem(i, undefined));
    const d = () => getData(p);

    // o item de todos
    limpa();
    const voltou = restoreEssentials(p, true);
    const meu = vagas().map((i) => inv.getItem(i)).find((it) => it?.typeId === GRIMORIO);
    check("quem não tem ganha o Grimório, preso a quem morre", voltou.includes("Grimório") && !!meu?.keepOnDeath);
    restoreEssentials(p, true);
    check("e nunca um segundo", conta(GRIMORIO) === 1);

    // páginas
    check("são 14, seis de combinação, uma para cada", PAGINAS.length === 14 && COMBINADAS.every((c) => PAGINAS.filter((q) => q.combo === c.nome).length === 1) && PAGINAS.filter((q) => q.combo).length === 6);
    check("cada página vai e volta pela fábrica", PAGINAS.every((q) => paginaDoItem(makePage(q.id))?.id === q.id));
    check("item cru não diz nada", paginaDoItem(new ItemStack(PAGINA_ITEM, 1)) === undefined);
    delete d().grimorio;
    limpa();
    const pg = PAGINAS[0];
    inv.setItem(0, makePage(pg.id));
    p.selectedSlotIndex = 0;
    check("usar guarda a página e gasta o papel", usaPagina(p) && achadas(d()).some((q) => q.id === pg.id) && !inv.getItem(0));
    inv.setItem(0, makePage(pg.id));
    check("repetida fica na mão", !usaPagina(p) && !!inv.getItem(0) && achadas(d()).length === 1);
    check("a combinação da página aparece escrita, as outras não", combinacoes(p).filter((c) => c.sabe).map((c) => c.nome).join() === pg.combo);
    for (const f of aoCombinar) f(p, COMBINADAS[1].nome);
    check("fazer a combinação também escreve", combinacoes(p).filter((c) => c.sabe).length === 2);

    // baús
    limpa();
    inv.setItem(1, makePage(PAGINAS[1].id));
    check("o que falta não conta o que está no livro nem na mochila", faltam(p).length === 12);
    const rnd = sorteio.rnd, dia = sorteio.dia;
    try {
      let hoje = 100;
      sorteio.dia = () => hoje;
      sorteio.rnd = () => 0.999;
      check("sem sorte não sai página", abreBau(p, { tipo: "coven", chave: "a" }) === undefined);
      sorteio.rnd = () => 0;
      check("o mesmo lugar não sorteia de novo logo", abreBau(p, { tipo: "coven", chave: "a" }) === undefined);
      hoje += 7;
      const saiu = abreBau(p, { tipo: "coven", chave: "a" });
      check("dias depois sorteia, e sai uma que falta", !!saiu && saiu.id !== pg.id && saiu.id !== PAGINAS[1].id && conta(PAGINA_ITEM) === 2, saiu?.id);
      d().grimorio!.paginas = PAGINAS.map((q) => q.id);
      check("quem tem todas não recebe repetida", abreBau(p, { tipo: "coven", chave: "b" }) === undefined);
    } finally {
      sorteio.rnd = rnd;
      sorteio.dia = dia;
    }
    const chave = "grimorio:force:sim";
    const obras = worldGet<Record<string, unknown>>("struct_sites", {});
    obras[chave] = { type: "coven", rx: 0, rz: 0, cx: C.x, cz: C.z, status: "done", center: C };
    worldSet("struct_sites", obras);
    check("baú perto de um coven conta", obraEm({ x: C.x + 20, y: C.y + 2, z: C.z })?.tipo === "coven");
    check("longe dele não conta", obraEm({ x: C.x + 200, y: C.y, z: C.z }) === undefined);
    delete obras[chave];
    worldSet("struct_sites", obras);

    // o que o livro conta
    migrate(p);
    d().learned = [];
    learn(p, "labareda");
    learn(p, "luz");
    const pistas = pistasPorDescobrir(p);
    const segredos = Object.values(FONTE).filter((f) => f.surpresa).map((f) => f.pista);
    check("há pistas e nenhuma é de surpresa", pistas.length > 0 && !pistas.some((x) => segredos.includes(x)), String(pistas.length));
    const luaDoJogo = grimorioGanchos.lua;
    delete grimorioGanchos.lua;
    check("sem gancho não há lua", !monta(p, { parte: "indice" }).botoes.some((b) => b.vai.parte === "lua"));
    grimorioGanchos.lua = () => "Lua de teste.";
    check("com gancho a lua aparece", monta(p, { parte: "indice" }).botoes.some((b) => b.vai.parte === "lua") && monta(p, { parte: "lua" }).corpo === "Lua de teste.");
    // todas as telas, por todos os botões
    const vistas = new Set<string>();
    const fila: Onde[] = [{ parte: "indice" }];
    let ok = true, maior = 0;
    while (fila.length) {
      const onde = fila.pop()!;
      const k = `${onde.parte}|${onde.item ?? ""}|${onde.folha ?? 0}`;
      if (vistas.has(k)) continue;
      vistas.add(k);
      const t = monta(p, onde);
      maior = Math.max(maior, t.corpo.length);
      ok &&= !!t.titulo && t.foco >= 0 && (!t.botoes.length || t.foco < t.botoes.length) && (onde.parte === "indice" || t.botoes.some((b) => b.texto.includes("Voltar")));
      fila.push(...t.botoes.map((b) => b.vai));
    }
    check("todas as telas abrem e têm volta", ok && vistas.size > 20, `${vistas.size} telas, maior texto ${maior}`);
    check("o texto cabe em folhas curtas", maior < 340, String(maior));
    check("o foco fica no botão de virar", (() => {
      const t = monta(p, { parte: "combos", folha: 1 }, { parte: "combos" });
      return t.botoes[t.foco]?.texto === "Virar a folha" || t.botoes[t.foco]?.texto === "Folha anterior";
    })());
    grimorioGanchos.lua = luaDoJogo;

    // o livro no ar
    await T.poe(T.eu, 0, 0);
    await wait(5);
    check("nasce", sobeLivro(p) && abertos.has(p.id));
    const livro = abertos.get(p.id)!.e;
    await wait(ABRE);
    const l = lugarDoLivro(p), o = p.getHeadLocation(), v = p.getViewDirection();
    const rel = { x: l.pos.x - o.x, y: l.pos.y - o.y, z: l.pos.z - o.z };
    const frente = rel.x * v.x + rel.y * v.y + rel.z * v.z;
    const direita = (rel.x * -v.z + rel.z * v.x) / (Math.hypot(v.x, v.z) || 1);
    check("à frente, à esquerda da mira e abaixo", frente > 0.5 && direita < -0.3 && rel.y < 0, `frente ${frente.toFixed(2)}, lado ${direita.toFixed(2)}, altura ${rel.y.toFixed(2)}`);
    check("um só por pessoa", sobeLivro(p) && !livro.isValid && p.dimension.getEntities({ type: LIVRO, location: C, maxDistance: 30 }).length === 1);
    await T.poe(T.eu, 4, 0);
    await wait(5);
    const agora = abertos.get(p.id)!.e.location, q = lugarDoLivro(p).pos;
    check("acompanha quem anda", Math.hypot(agora.x - q.x, agora.y - q.y, agora.z - q.z) < 0.3);
    check("a lua da capa segue a fase", [0, 2, 4, 6].map(faseDaCapa).join() === "0,1,2,3");
    const folha = async (volta: boolean) => {
      viraFolha(p, volta);
      await wait(2);
      return abertos.get(p.id)!.e.getProperty("fendas:folha") as number;
    };
    const serie = [await folha(false), await folha(false), await folha(true), await folha(true)];
    check("a folha vira no sentido certo, com número novo a cada vez", serie[0] <= 2 && serie[1] <= 2 && serie[2] >= 3 && serie[3] >= 3 && serie[0] !== serie[1] && serie[2] !== serie[3], serie.join());
    fechaLivro(p);
    await wait(FECHA + 3);
    check("fecha e some", !abertos.has(p.id) && !p.dimension.getEntities({ type: LIVRO, location: C, maxDistance: 30 }).length);
    sobeLivro(p);
    await wait(3);
    p.kill();
    await wait(5);
    check("some ao morrer", !abertos.has(p.id));

    // trocar de povo é começar do zero
    d().grimorio = { paginas: [pg.id] };
    recomeca(p);
    check("trocar de povo apaga o que o livro sabia", !d().grimorio);
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simgrimorio") void run().catch((e) => log("ERRO [simgrimorio]", String(e), (e as Error).stack ?? ""));
});
