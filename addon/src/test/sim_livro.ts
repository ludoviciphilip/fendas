/** Livro Faminto (magia/livro.ts). scriptevent fendas:simlivro (SÓ no mundo de teste) */
import { CAJADO } from "../magia/varinhas_dados";
import { Entity, system, world } from "@minecraft/server";
import { getRT, maxMp } from "../combat/state";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getData } from "../core/data";
import { log, now } from "../core/util";
import { LIVRO, LIVRO_ID, TIPO_LIVRO, encerraLivro, livroTeste } from "../magia/livro";
import { RECARGA_1, caminhosDe, defineNivel, escolheVia } from "../magia/maestria";
import { ficha } from "../ui/ficha";
import { palco, wait } from "./sim_poderes_shadar";
import { bancada } from "./travessas_util";

async function run() {
  await palco("livro", "herdeiro", 24600, async (T) => {
    const { check, p, C } = T;
    const dim = world.getDimension("overworld");
    const meu = () => livroTeste.livros.get(p.id);
    const soltos = () => dim.getEntities({ type: TIPO_LIVRO, location: C, maxDistance: 60 });
    const B = bancada(T, LIVRO_ID, encerraLivro, meu);
    const acabou = (max = LIVRO.dura + 100) => B.ate(() => !meu() && !soltos().length, max);
    /** acompanha um livro do começo ao fim */
    const assiste = () => {
      const r = { estados: "", gula: 0, fim: 0 };
      const id = system.runInterval(() => {
        const s = meu();
        if (!s?.e.isValid) return;
        const e = String(s.e.getProperty("fendas:estado"));
        if (!r.estados.endsWith(e)) r.estados += e;
        r.gula = Math.max(r.gula, s.gula);
      }, 1);
      return { r, para: () => system.clearRun(id) };
    };
    const maestria = (via?: "a" | "b") => {
      const d = getData(p);
      d.maestria = undefined;
      d.learned = [LIVRO_ID];
      if (via) {
        defineNivel(p, LIVRO_ID, 5);
        escolheVia(p, LIVRO_ID, via);
      }
    };
    /** um livro inteiro contra um boneco, com as mordidas contadas antes de fechar */
    const inteiro = async (via?: "a" | "b") => {
      await B.limpa();
      maestria(via);
      const e = await T.alvo(0, 6);
      B.golpes.clear();
      const c = await B.lanca();
      const posto = { ...e.location };
      const olho = assiste();
      await B.ate(() => meu()?.fase === "fecha", LIVRO.dura + 40);
      if (via === "b") getRT(p).mp = 10;
      const mordidas = B.de(e).length;
      const comido = B.soma(e);
      const manaNoFim = getRT(p).mp;
      await acabou();
      olho.para();
      await wait(20);
      const andou = e.isValid ? Math.hypot(e.location.x - posto.x, e.location.z - posto.z) : 99;
      return { e, c, andou, ...olho.r, mordidas, comido, total: B.soma(e), manaDepois: getRT(p).mp, manaNoFim };
    };

    try {
      const a = await inteiro();
      check("cobra mana e nasce um livro", a.c.mana > 25 && a.c.mana <= 36, `mana ${a.c.mana.toFixed(1)}`);
      check("clipes: surge, voa, morde, fecha, estoura, some", a.estados.startsWith("12") && a.estados.includes("3") && a.estados.endsWith("456"), a.estados);
      check("morde várias vezes", a.mordidas >= 5, `${a.mordidas}`);
      check("engorda a cada mordida, no máximo 8", a.gula >= 5 && a.gula <= LIVRO.gula, `${a.gula}`);
      check("as páginas ferem ao fechar", a.total > a.comido, `${a.comido.toFixed(1)} -> ${a.total.toFixed(1)}`);
      check("o dano é do dono", B.de(a.e).every((g) => g.de === p.id));
      check("não empurra além do tranco do próprio golpe", a.andou <= 0.45 * a.mordidas + 0.3, `${a.andou.toFixed(2)} em ${a.mordidas} mordidas`);
      log("[simlivro] TABELA livro inteiro, um alvo (o boneco tem dez vezes a vida):", (a.total * 10).toFixed(0), "mordidas", a.mordidas);

      // ---- fechar cedo ----
      await B.limpa();
      maestria();
      const e = await T.alvo(0, 6);
      await B.lanca();
      await B.ate(() => (meu()?.gula ?? 0) >= 2, 140);
      const s = meu();
      const fechou = await B.lanca(() => meu()?.fase === "fecha" || meu()?.fase === "estoura");
      // conta só as páginas: ele ainda pode morder enquanto o segundo gesto termina
      const antes = B.soma(e),
        gula = s?.gula ?? 0;
      check("lançar de novo fecha sem gastar mana", fechou.mana <= 0.5 && meu() === s && soltos().length === 1, `mana ${fechou.mana.toFixed(1)}, livros ${soltos().length}`);
      check("a recarga conta do primeiro lançamento", fechou.cd > 100 && fechou.cd < LIVRO.recarga * RECARGA_1.vezesLonga * CAJADO.recarga, `${fechou.cd}`);
      check("fecha logo e some", await acabou(80), `${meu()?.fase}`);
      await wait(20);
      check("menos comida, menos páginas", B.soma(e) > antes && gula < a.mordidas && B.soma(e) - antes < (a.total - a.comido) * 0.85, `gula ${gula}: ${(B.soma(e) - antes).toFixed(2)} x cheio ${(a.total - a.comido).toFixed(2)}`);

      // ---- dois inimigos, e o travado ----
      await B.limpa();
      maestria();
      const um = await T.alvo(0, 5),
        dois = await T.alvo(3, 6);
      await B.lanca();
      await B.ate(() => B.de(um).length > 0 && B.de(dois).length > 0, 160);
      check("troca de vítima", B.de(um).length > 0 && B.de(dois).length > 0, `${B.de(um).length}/${B.de(dois).length}`);

      await B.limpa();
      const perto = await T.alvo(2, 4),
        longe = await T.alvo(-1, 10);
      await T.olha(longe);
      toggleLock(p);
      check("travou no de longe", lockTarget(p)?.id === longe.id);
      B.golpes.clear();
      await B.lanca();
      await B.ate(() => B.de(longe).length + B.de(perto).length > 0, 120);
      check("o travado leva a primeira mordida", B.de(longe).length === 1 && !B.de(perto).length, `${B.de(longe).length}/${B.de(perto).length}`);

      // ---- sem inimigo ----
      await B.limpa();
      await B.lanca();
      await wait(40);
      const q = meu()?.e.location;
      check("sem inimigo, fica ao lado do dono, a dois blocos ou mais e abaixo da mira", !!q && Math.hypot(q.x - p.location.x, q.z - p.location.z) >= 1.95 && Math.hypot(q.x - p.location.x, q.z - p.location.z) < 3.2 && q.y < p.getHeadLocation().y - 0.4 && q.y >= C.y + 0.5, q ? `${Math.hypot(q.x - p.location.x, q.z - p.location.z).toFixed(1)}` : "sumiu");
      check("e acaba no tempo", await acabou(), `${soltos().length}`);

      // ---- saídas ----
      await B.limpa();
      await B.lanca();
      meu()!.e.remove();
      await wait(4);
      check("livro removido: encerra", !meu());
      await B.lanca();
      p.addEffect("resistance", 300, { amplifier: 4 });
      p.addEffect("fire_resistance", 300, { amplifier: 4 });
      p.teleport({ x: 0, y: 90, z: 0 }, { dimension: world.getDimension("nether") });
      await wait(20);
      check("dono troca de dimensão: some", !meu() && !soltos().length, `${soltos().length}`);
      p.teleport({ x: C.x, y: C.y, z: C.z }, { dimension: dim });
      await wait(60);
      await B.lanca();
      p.kill();
      await wait(6);
      check("dono morre: some", !meu() && !soltos().length, `${soltos().length}`);
      await T.renasce(T.eu, 0, 0);

      // ---- maestria ----
      const g = await inteiro("a");
      check("Guloso: morde mais", g.mordidas > a.mordidas, `${g.mordidas} x ${a.mordidas}`);
      const b = await inteiro("b");
      check("Bibliotecário: devolve mana pelas páginas", b.manaDepois - b.manaNoFim > 6, `${b.manaNoFim.toFixed(1)} -> ${b.manaDepois.toFixed(1)} de ${maxMp(getData(p))}`);
      log("[simlivro] TABELA Guloso:", (g.total * 10).toFixed(0), "Bibliotecário:", (b.total * 10).toFixed(0));

      getData(p).maestria = undefined;
      check("ficha com frase e caminhos próprios", ficha(p, `skill:${LIVRO_ID}`).includes("receitas") && caminhosDe(LIVRO_ID).a.nome === "Guloso", JSON.stringify(ficha(p, `skill:${LIVRO_ID}`)));
      check("nenhum livro sobra", !soltos().length && !livroTeste.livros.size, `${soltos().length} ${livroTeste.livros.size}`);
    } finally {
      B.fecha();
      encerraLivro(p.id);
      log("[simlivro] fim dos casos", now());
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simlivro") void run().catch((e) => log("ERRO [simlivro]", String(e), (e as Error).stack ?? ""));
});
