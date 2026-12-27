/** Luz do castelo, do forte, das criptas, do acampamento, das vilas e dos salões: scriptevent fendas:simluzes.
 * Peças e blocos dentro da estrutura, teto por jogador, força na luta, blocos só em ar e nada muda após reinício. Modos de luz: ida e volta deixam o lugar idêntico, bloco a bloco. */
import { BlockVolume, Dimension, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { log } from "../core/util";
import { worldSet } from "../core/data";
import { abreNevoa, vigiaArena } from "../boss/nevoa";
import { withArea } from "../realm/arquipelago";
import { iluminaPara, pecasEmUso } from "../world/luz";
import { LUGARES, SALOES, SALOES_BLOCOS } from "../world/lugares_luz_dados";
import { type Acender, NA_LUTA, type SalaoDeLuz, TETO_PECAS, acende, baseDoLugar, blocosDoLugar, blocosDoSalao, escolhePecas, esqueceLuzLugar, iluminaLugares, pecasDoLugar, pecasDoSalao, reiniciaLuzLugares, FOCO_APAGADO, type ModoLuz, aplicaModo, cuidaModo, lugarPerto, modoDe, mudaModo, saloesDe } from "../world/lugares_luz";
import { acenderVila, reforcarLuzes } from "../world/atmosfera";
import { buildLayout } from "../world/estruturas";
import { VILA_LAYOUTS } from "../world/vila_layouts";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const calma = () => false, luta = () => true;
/** roda um gerador aos poucos, como o jogo */
const roda = <T>(g: Generator<void, T, void>) => new Promise<T>((r) => system.runJob((function* () { r(yield* g); })()));

/** o lugar inteiro, bloco a bloco */
async function foto(dim: Dimension, de: Vector3, ate: Vector3): Promise<Map<string, string>> {
  const out = new Map<string, string>();
  await roda(
    (function* () {
      for (let x = de.x; x <= ate.x; x++) {
        for (let y = de.y; y <= ate.y; y++)
          for (let z = de.z; z <= ate.z; z++) {
            const b = dim.getBlock({ x, y, z });
            if (b && !b.isAir) out.set(`${x},${y},${z}`, b.typeId + JSON.stringify(b.permutation.getAllStates()));
          }
        yield;
      }
    })()
  );
  return out;
}
const difere = (a: Map<string, string>, b: Map<string, string>) => [...new Set([...a.keys(), ...b.keys()])].filter((k) => a.get(k) !== b.get(k));
/** o que mudou, com o nome dos blocos: mostra se foi luz ou cenário */
const mostra = (a: Map<string, string>, b: Map<string, string>, ks = difere(a, b)) =>
  `${ks.length}: ` + ks.slice(0, 4).map((k) => `${k} ${(a.get(k) ?? "ar").slice(0, 60)} -> ${(b.get(k) ?? "ar").slice(0, 60)}`).join(" | ");
const luzNossa = (v?: string) => !!v?.startsWith("fendas:luz_");
const conta = (f: Map<string, string>, re: RegExp) => [...f.values()].filter((v) => re.test(v)).length;

async function modos(dim: Dimension, check: (n: string, ok: boolean, x?: string) => unknown, X: number, Y: number, Z: number) {
  for (const [i, nome] of ["forte", "cripta_afundada"].entries()) {
    const L = VILA_LAYOUTS[nome], c = { x: X + i * 200 + 0.5, y: Y + 1, z: Z + 1300.5 }, s = { raceId: nome, center: c }, b = baseDoLugar(c);
    const R = L.footprint + 8;
    const salao: SalaoDeLuz = { tema: nome, salao: { cx: b.x, cz: b.z + 3, y: b.y - 20, dx: 1, dz: 0 } };
    const temSalao = !!SALOES_BLOCOS[nome];
    const salas = temSalao ? [salao] : [];
    const de = { x: b.x - R, y: b.y - (temSalao ? 21 : 7), z: b.z - R }, ate = { x: b.x + R, y: b.y + LUGARES[nome].alto + 2, z: b.z + R };
    await withArea(dim, "simluz_modo", de, ate, async () => {
      await wait(2);
      let n = 1;
      await roda(buildLayout(dim, c, L, { seed: 7, rnd: () => ((n = (n * 16807) % 2147483647) / 2147483647), plants: [["minecraft:short_grass", 1]], loot: {}, fillChest: () => {} }));
      acenderVila(dim, c, nome);
      const reforcos = await roda(reforcarLuzes(dim, c, L));
      acende(dim, blocosDoLugar(s));
      if (temSalao) acende(dim, blocosDoSalao(salao));
      const atual = await foto(dim, de, ate);
      check(`${nome}: sem registro, o modo é o atual`, modoDe(s) === "atual" && saloesDe(s, salas).length === salas.length, `${reforcos} reforços`);

      const vai = async (m: ModoLuz) => {
        mudaModo(s, m);
        // o mesmo serviço do jogo (cuidaModo) e, para a sala de chefe, a chamada direta
        await wait(L.places.length + 20);
        await roda(aplicaModo(dim, s, salas));
        return foto(dim, de, ate);
      };
      // fora as luzes invisíveis, nada muda; e onde havia uma luz continua havendo uma (nunca ar)
      const soLuz = (f: Map<string, string>) => difere(atual, f).filter((k) => !luzNossa(atual.get(k)) || !luzNossa(f.get(k)));

      const antes = await vai("antes");
      const focos = /^fendas:luz_foco_(?!apagada)/;
      check(`${nome}: antes apaga os focos novos e só eles`, conta(atual, focos) > 0 && conta(antes, focos) === 0 && difere(atual, antes).every((k) => !!atual.get(k)?.startsWith("fendas:luz_foco_") && !!antes.get(k)?.startsWith(FOCO_APAGADO)) && !soLuz(antes).length, `${conta(atual, focos)} focos, ${difere(atual, antes).length} trocados`);
      let f = await vai("atual");
      check(`${nome}: antes e volta fica idêntico`, !difere(atual, f).length, mostra(atual, f));

      const contraste = await vai("contraste");
      const apag = conta(contraste, /^fendas:luz_(?!foco)\w+_apagada/), fracas = conta(contraste, /^fendas:luz_\w+_baixa/);
      check(`${nome}: contraste enfraquece reforços, mantém os focos, tochas e fogueiras`, apag + fracas > 0 && apag + fracas <= reforcos && !soLuz(contraste).length && conta(contraste, focos) === conta(atual, focos), `${apag} apagados, ${fracas} fracos de ${reforcos}; mudou fora da luz: ${soLuz(contraste).length}`);
      check(`${nome}: ${nome === "forte" ? "ao lado de fonte forte apaga" : "ao lado de fonte fraca só enfraquece"}`, nome === "forte" ? apag > 0 : fracas > 0, `${apag} / ${fracas}`);
      f = await vai("antes");
      f = await vai("atual");
      check(`${nome}: contraste, antes e atual fica idêntico`, !difere(atual, f).length, mostra(atual, f));

      // construção do jogador no lugar de uma luz apagada ou fraca, e de um foco
      const alvo = (await vai("contraste"));
      const [kr] = [...alvo].find(([, v]) => /^fendas:luz_(?!foco)\w+_(apagada|baixa)/.test(v))!;
      const [kf] = [...atual].find(([, v]) => focos.test(v))!;
      const em = (k: string) => { const [x, y, z] = k.split(",").map(Number); return dim.getBlock({ x, y, z })!; };
      em(kr).setType("minecraft:oak_planks");
      // tocha sem apoio cai sozinha: onde o foco flutua, a luz do jogador é um bloco inteiro
      const apoio = em(kf).below();
      const luzDele = apoio && !apoio.isAir && !apoio.isLiquid && !luzNossa(apoio.typeId) ? "minecraft:torch" : "minecraft:glowstone";
      em(kf).setType(luzDele);
      await wait(4);
      check(`${nome}: a luz do jogador ficou de pé antes da troca`, em(kf).typeId === luzDele, luzDele);
      let ok = true;
      for (const m of ["antes", "contraste", "atual"] as ModoLuz[]) {
        f = await vai(m);
        ok &&= !!f.get(kr)?.startsWith("minecraft:oak_planks") && !!f.get(kf)?.startsWith(luzDele);
      }
      check(`${nome}: bloco e tocha de jogador ficam`, ok && difere(atual, f).every((k) => k === kr || k === kf), mostra(atual, f));
      em(kr).setType(atual.get(kr)!.split("{")[0]);
      em(kf).setType(atual.get(kf)!.split("{")[0]);

      // pedaço descarregado: metade do lugar não responde
      const corte = Math.floor(b.x / 16) * 16;
      const fora = (p: Vector3) => p.x >= corte;
      const meia = {
        getBlock: (p: Vector3) => (fora(p) ? undefined : dim.getBlock(p)),
        isChunkLoaded: (p: Vector3) => !fora(p),
        getBlocks: (v: BlockVolume, q: { includeTypes: string[] }, solto: boolean) => dim.getBlocks(v, q, solto),
      } as unknown as Dimension;
      const inteiro = await vai("contraste");
      await vai("atual");
      mudaModo(s, "atual");
      // muda só o registro e aplica pela metade, sem o serviço do jogo no meio
      await wait(L.places.length + 20);
      worldSet(`luz_modo_${nome}_${b.x}_${b.z}`, "contraste");
      const completo = await roda(aplicaModo(meia, s, salas));
      f = await foto(dim, de, ate);
      const naMetade = difere(atual, f);
      check(`${nome}: pedaço descarregado fica para depois`, !completo && naMetade.every((k) => Number(k.split(",")[0]) < corte), `${naMetade.length} trocados do lado carregado`);
      // como depois de uma queda: esquece a memória e o serviço confere de novo
      reiniciaLuzLugares();
      cuidaModo(dim, s, salas);
      await wait(L.places.length + 20);
      f = await foto(dim, de, ate);
      check(`${nome}: depois de reiniciar, completa o modo guardado`, !difere(inteiro, f).length, mostra(inteiro, f));

      // obra refeita volta ao atual e reacende o que sobrou
      esqueceLuzLugar(c, nome);
      cuidaModo(dim, s, salas);
      await wait(L.places.length + 20);
      f = await foto(dim, de, ate);
      check(`${nome}: obra refeita volta ao atual`, modoDe(s) === "atual" && !difere(atual, f).length, mostra(atual, f));
      check(`${nome}: botão acha o lugar de perto e avisa de longe`, lugarPerto(c, [s], salas) === s && !lugarPerto({ x: c.x + 500, y: c.y, z: c.z }, [s], salas));

      dim.fillBlocks(new BlockVolume({ x: de.x, y: b.y, z: de.z }, { x: ate.x, y: b.y, z: ate.z }), "minecraft:air");
      worldSet(`luz_modo_${nome}_${b.x}_${b.z}`, "");
    });
  }
}

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simluzes]", n, x));
  const dim = world.getDimension("overworld");
  const X = TEST_ZONE_X + 3000, Z = TEST_ZONE_Z - 3000, Y = 150;
  const p = spawnSimulatedPlayer({ dimension: dim, x: X, y: Y + 40, z: Z }, "Lampiao" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  try {
    await wait(20);
    const nomes = Object.keys(LUGARES);
    check("os onze lugares têm dados", ["castelo", "forte", "acampamento", "cripta_neve", "cripta_afundada", "herdeiro", "feerico", "shadar", "mudapele", "ventano", "forjado"].every((n) => nomes.includes(n)), nomes.join(","));

    const centro = { x: X + 0.5, y: Y + 1, z: Z + 0.5 };
    for (const nome of nomes) {
      const L = LUGARES[nome], s = { raceId: nome, center: centro }, b = baseDoLugar(centro);
      const dentro = (q: { x: number; y: number; z: number }) => Math.hypot(q.x, q.z) <= L.raio && q.y > 0 && q.y <= L.alto;
      const fora = [...L.pecas.filter((q) => !dentro(q)).map((q) => q.nome), ...L.blocos.filter(([x, y, z]) => !dentro({ x: x + 0.5, y, z: z + 0.5 })).map((q) => q.join(" "))];
      // cada peça vista de perto, de pé ao lado dela
      const vistas = L.pecas.filter((q) => pecasDoLugar(s, { x: b.x + q.x, y: b.y + Math.min(q.y, 2.6), z: b.z + q.z - 3 }, calma).some((v) => v.nome === `${nome}:${q.nome}`) || !!q.dentro);
      check(`${nome}: tem luz, nada fora da estrutura`, L.pecas.length > 0 && vistas.length === L.pecas.length && !fora.length, `${L.pecas.length} peças, ${L.blocos.length} blocos; fora: ${fora.join("; ")}`);
    }
    for (const tema of Object.keys(SALOES)) {
      const ruim = [...SALOES[tema].filter((q) => Math.abs(q.u) > 13 || Math.abs(q.v) > 13 || q.h <= 0 || q.h > 9), ...SALOES_BLOCOS[tema].filter(([u, h, v]) => Math.abs(u) > 12 || Math.abs(v) > 12 || h < 1 || h > 9)];
      check(`salão ${tema}: tem luz, nada fora da sala`, SALOES[tema].length > 0 && SALOES_BLOCOS[tema].length > 0 && !ruim.length);
    }
    const vilas = nomes.filter((n) => LUGARES[n].vila), outros = nomes.filter((n) => !LUGARES[n].vila);
    const maior = (lista: string[]) => Math.max(...lista.flatMap((n) => LUGARES[n].pecas.map((q) => q.alfa)));
    const menor = (lista: string[]) => Math.max(...lista.map((n) => Math.max(...LUGARES[n].pecas.map((q) => q.alfa))).map((a) => -a)) * -1;
    check("vila é a mais discreta: partícula mais fraca e bloco fraco", maior(vilas) <= menor(outros) && vilas.every((n) => LUGARES[n].blocos.every((q) => q[3].endsWith("_fraco"))), `${maior(vilas)} / ${menor(outros)}`);

    // ---- força na luta ----
    const trono = { x: centro.x - 20, y: centro.y + 1.6, z: centro.z - 3 };
    const antes = pecasDoLugar({ raceId: "castelo", center: centro }, trono, calma), na = pecasDoLugar({ raceId: "castelo", center: centro }, trono, luta);
    check("castelo: na luta a luz da arena cai", antes.length >= 2 && na.every((v, i) => Math.abs(v.peca.alfa - antes[i].peca.alfa * (v.nome.includes("torre") ? 1 : NA_LUTA)) < 1e-6), antes.map((v, i) => `${v.nome} ${v.peca.alfa}->${na[i].peca.alfa.toFixed(2)}`).join(", "));
    const salao: SalaoDeLuz = { tema: "cripta_neve", salao: { cx: X + 200, cz: Z, y: Y, dx: 0, dz: 1 } };
    const meio = { x: X + 200.5, y: Y + 2.6, z: Z + 0.5 };
    const s0 = pecasDoSalao(salao, meio, calma), s1 = pecasDoSalao(salao, meio, luta);
    check("salão: na luta a luz cai", s0.length === SALOES.cripta_neve.length && s1.every((v, i) => Math.abs(v.peca.alfa - s0[i].peca.alfa * NA_LUTA) < 1e-6));
    check("salão: de cima, na superfície, nada se desenha", pecasDoSalao(salao, { ...meio, y: Y + 30 }, calma).length === 0);
    // a névoa diz quando há luta de verdade
    const arena = { x: centro.x - 20, y: centro.y, z: centro.z - 3 };
    await withArea(dim, "simluz_boss", { x: X - 40, y: Y, z: Z - 20 }, { x: X, y: Y + 4, z: Z + 20 }, async () => {
      dim.fillBlocks(new BlockVolume({ x: X - 24, y: Y, z: Z - 7 }, { x: X - 16, y: Y, z: Z + 1 }), "minecraft:stone");
      const boneco = dim.spawnEntity("minecraft:iron_golem", arena);
      boneco.addTag("fendas_teste");
      vigiaArena({ siteId: "simluzes", centro: arena, raio: 11, chefe: boneco });
      const com = pecasDoLugar({ raceId: "castelo", center: centro }, trono);
      abreNevoa("simluzes", "fim do teste");
      const sem = pecasDoLugar({ raceId: "castelo", center: centro }, trono);
      check("chefe vivo na arena enfraquece; sem ele volta", com.length > 0 && com[0].peca.alfa < sem[0].peca.alfa, `${com[0]?.peca.alfa} / ${sem[0]?.peca.alfa}`);
      boneco.remove();
      dim.fillBlocks(new BlockVolume({ x: X - 24, y: Y, z: Z - 7 }, { x: X - 16, y: Y, z: Z + 1 }), "minecraft:air");
    });

    // ---- teto ----
    const todos = nomes.map((n) => ({ raceId: n, center: centro }));
    const olho = { x: centro.x, y: centro.y + 3, z: centro.z - 12 };
    const muitas = escolhePecas(olho, [...todos, ...todos], [], TETO_PECAS, calma);
    check("teto com tudo empilhado", muitas.length === TETO_PECAS && muitas.every((v, i) => !i || v.longe >= muitas[i - 1].longe), `${muitas.length}`);
    p.teleport(olho);
    await wait(10);
    const vizinha = muitas.slice(0, 10).map((v) => v.peca);
    const nv = iluminaPara(p, vizinha, 1, "acad");
    const nl = iluminaLugares(p, todos, [], 1);
    check("teto somando a vizinha", nv === 10 && nl === TETO_PECAS - 10 && pecasEmUso(p.id) === TETO_PECAS, `vizinha ${nv} + lugares ${nl} = ${pecasEmUso(p.id)}`);
    await wait(60);
    check("a vizinha parou de pedir: as vagas voltam", pecasEmUso(p.id, "lugar") === 0);

    // ---- blocos: só em ar, uma vez, e nada muda depois de reiniciar ----
    const alvos: { nome: string; a: Acender; esquece: () => void }[] = [
      ...nomes.map((n, i) => {
        const s = { raceId: n, center: { x: X + i * 130 + 0.5, y: Y + 1, z: Z + 600.5 } };
        return { nome: n, a: blocosDoLugar(s), esquece: () => esqueceLuzLugar(s.center, n) };
      }),
      ...Object.keys(SALOES_BLOCOS).map((tema, i) => {
        const a = blocosDoSalao({ tema, salao: { cx: X + i * 130, cz: Z + 900, y: Y, dx: 1, dz: 0 } });
        return { nome: "salão " + tema, a, esquece: () => (worldSet(a.chave, false), reiniciaLuzLugares()) };
      }),
    ];
    for (const { nome, a, esquece } of alvos) {
      if (!a.blocos.length) {
        check(`${nome}: blocos`, false, "sem blocos");
        continue;
      }
      const xs = a.blocos.map((q) => q.x), zs = a.blocos.map((q) => q.z), ys = a.blocos.map((q) => q.y);
      // um bloco de folga: a vizinha pode estar do outro lado da divisa do pedaço, e sem ela carregada o jogo espera
      const de = { x: Math.min(...xs) - 1, y: Math.min(...ys) - 1, z: Math.min(...zs) - 1 }, ate = { x: Math.max(...xs) + 1, y: Math.max(...ys) + 1, z: Math.max(...zs) + 1 };
      await withArea(dim, "simluz_bloco", de, ate, async () => {
        await wait(2);
        esquece();
        // a célula pedida e as vizinhas em que o bloco pode cair
        const volta = (q: Vector3) => [[0, 0, 0], [0, 1, 0], [0, 0, -1], [1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, -1, 0]].map(([x, y, z]) => dim.getBlock({ x: q.x + x, y: q.y + y, z: q.z + z }));
        const limpa = () => a.blocos.forEach((q) => volta(q).forEach((b) => b?.setType("minecraft:air")));
        const postos = () => a.blocos.filter((q) => volta(q).some((b) => b?.typeId === q.id)).length;
        limpa();
        const [obra] = a.blocos;
        dim.getBlock(obra)?.setType("minecraft:oak_planks"); // construção de jogador no lugar da luz
        const n = acende(dim, a);
        check(`${nome}: entra só em ar`, n === a.blocos.length && postos() === a.blocos.length && dim.getBlock(obra)?.typeId === "minecraft:oak_planks", `${n} de ${a.blocos.length}`);
        limpa();
        reiniciaLuzLugares();
        check(`${nome}: nada muda após reinício`, acende(dim, a) === 0 && postos() === 0);
        esquece();
        check(`${nome}: obra refeita acende de novo`, acende(dim, a) === a.blocos.length && dim.getBlock(obra)?.typeId === obra.id);
        limpa();
        esquece();
      });
    }
    // grama que se espalha e fogo que apaga mudam o cenário sozinhos: param enquanto se compara bloco a bloco
    const ritmo = world.gameRules.randomTickSpeed, fogo = world.gameRules.doFireTick;
    world.gameRules.randomTickSpeed = 0;
    world.gameRules.doFireTick = false;
    try {
      await modos(dim, check, X, Y, Z);
    } finally {
      world.gameRules.randomTickSpeed = ritmo;
      world.gameRules.doFireTick = fogo;
    }
  } catch (e) {
    fails++;
    log("ERRO [simluzes]", String(e), (e as Error)?.stack ?? "");
  }
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (luzes) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simluzes") void run();
});
