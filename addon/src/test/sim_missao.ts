/**
 * Motor das missões (quests/etapas.ts) e o molde TRAVESSIA, com a conquista (quests/concede.ts).
 * scriptevent fendas:simmissao (SÓ no mundo de teste)
 */
import { BlockVolume, EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { CONQUISTA } from "../build/fontes";
import { ashSkill } from "../build/memory";
import { abilitiesFor, castSelected } from "../classes/abilities";
import { getData, worldGet } from "../core/data";
import { health, living, log } from "../core/util";
import { emAula } from "../magia/aula";
import { sustentando } from "../magia/conjuracao";
import { devolveBlocos, temporariosTeste } from "../magia/temporarios";
import { conquista, entregaPendentes, primeiraVez } from "../quests/concede";
import { iniciar, missaoDe, missaoTeste, desistir } from "../quests/etapas";
import { faltaParaAula, pedidosDaAula } from "../quests/requisitos";
import { TRAVESSIA, comecoDe } from "../quests/moldes/travessia";
import { Boneco, palco, wait } from "./sim_poderes_shadar";

const MAGIA = "trilha_gelo";
const LUGAR = "sim:travessia";

async function run() {
  await palco("missao", "herdeiro", 17600, async (T) => {
    const { check, p, C } = T;
    const dim = world.getDimension("overworld");
    const X = Math.floor(C.x),
      Y = C.y,
      Z = Math.floor(C.z);
    // o tanque pede fundo debaixo do chão
    dim.fillBlocks(new BlockVolume({ x: X - 20, y: Y - 2, z: Z - 20 }, { x: X + 20, y: Y - 2, z: Z + 20 }), "minecraft:stone");
    const frente = { x: 0, z: 1 };
    const origem = { x: C.x, y: Y, z: C.z };
    const opcoes = { lugar: LUGAR, origem, frente, teste: true };
    const cajado = (q: Player) => q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_aprendiz", 1));
    const esquece = (q: Player) => {
      const d = getData(q);
      d.learned = (d.learned ?? []).filter((x) => x !== MAGIA);
      d.equip = (d.equip ?? []).filter((x) => x !== MAGIA);
      delete d.conquistas;
      delete d.missao;
    };
    const tentativa = () => missaoDe(p);
    let base = { x: X, y: Y, z: Z + 1 };
    /** ponto da travessia: d à frente e w ao lado */
    const em = (d: number, w = 0, y = 0) => ({ x: base.x + 0.5 - w, y: base.y + y, z: base.z + 0.5 + d });
    const tanque = () => {
      const tipos: Record<string, number> = {};
      for (let d = 1; d <= 10; d++)
        for (let w = -2; w <= 2; w++) {
          const id = dim.getBlock(em(d, w, -1))?.typeId ?? "?";
          tipos[id] = (tipos[id] ?? 0) + 1;
        }
      return tipos;
    };
    const devolvido = () => tanque()["minecraft:stone"] === 50 && !temporariosTeste.cenario.size;
    const comeca = async (q: Boneco = { p, s: T.s }) => {
      cajado(q.p);
      const nao = iniciar(q.p, MAGIA, opcoes);
      const t = missaoDe(q.p);
      if (t) base = t.m.cena.base;
      await wait(10);
      return nao;
    };
    const noComeco = (q: Player) => Math.hypot(q.location.x - em(0).x, q.location.z - em(0).z) < 1.2;
    /** lança a trilha e atravessa passo a passo, só onde o gelo já se formou */
    const atravessa = async () => {
      cajado(p);
      await T.olha(em(14, 0, -0.5));
      castSelected(p);
      await wait(30);
      let gelo = 0;
      for (let d = 1; d <= 11 && tentativa(); d++) {
        if (d <= 10) {
          for (let i = 0; i < 20 && dim.getBlock(em(d, 0, -1))?.typeId !== "minecraft:frosted_ice"; i++) await wait(2);
          if (dim.getBlock(em(d, 0, -1))?.typeId === "minecraft:frosted_ice") gelo++;
        }
        p.teleport(em(d), { keepVelocity: false, facingLocation: em(14, 0, 1) });
        await wait(6);
      }
      return gelo;
    };

    try {
      for (const q of [p, T.amigo.p]) esquece(q);
      const chave = CONQUISTA.ligada;
      CONQUISTA.ligada = false;
      check("com a chave desligada, só o comando de teste começa", !!iniciar(p, MAGIA, { ...opcoes, teste: false }) && !tentativa());
      CONQUISTA.ligada = chave;

      // ---- o que a aula pede: atributos da habilidade e reputação com o povo de quem ensina ----
      {
        const d = getData(p);
        const antes = { attr: d.attr, rep: d.rep };
        const com = (n: number, rep: Record<string, number>) => {
          d.attr = Object.fromEntries(Object.keys(antes.attr).map((k) => [k, n])) as typeof d.attr;
          d.rep = rep;
        };
        try {
          com(0, {});
          const nao = iniciar(p, MAGIA, opcoes);
          check("sem os atributos, a aula recusa e diz o que falta", !!nao && /\/12/.test(nao) && !tentativa(), nao ?? "");
          com(60, {});
          check("com os atributos, a Academia não pede reputação", !faltaParaAula(p, MAGIA).length, faltaParaAula(p, MAGIA).join());
          check("Mestre de vila só ensina amigos", faltaParaAula(p, "garra_sombra").length === 1, faltaParaAula(p, "garra_sombra").join());
          com(60, { shadar: 39 });
          check("39 ainda não basta", faltaParaAula(p, "garra_sombra").length === 1);
          com(60, { shadar: 40 });
          check("40 basta", !faltaParaAula(p, "garra_sombra").length);
          com(60, { mudapele: 20 });
          check("guarda: conta a reputação com o povo dele", !faltaParaAula(p, "lanca_gancho", "mudapele").length && faltaParaAula(p, "lanca_gancho", "forjado").length === 1);
          check("golpe exigente só para amigos", faltaParaAula(p, "furia_lenhador", "mudapele").length === 1);
          com(0, { mudapele: 100 });
          check("reputação não substitui atributo", faltaParaAula(p, "lanca_gancho", "mudapele").length === 1);
          check("a ficha diz o que a aula pede", pedidosDaAula("garra_sombra").length === 3, pedidosDaAula("garra_sombra").join(", "));
        } finally {
          d.attr = antes.attr;
          d.rep = antes.rep;
        }
      }

      // ---- começar ----
      const nao = await comeca();
      check("começa", !nao && !!tentativa(), nao ?? "");
      check("a missão traz a água", tanque()["minecraft:water"] === 50 && temporariosTeste.cenario.size === 50, JSON.stringify(tanque()));
      check("começa na margem", noComeco(p), JSON.stringify(p.location));
      check("magia emprestada sem ser aprendida", emAula.get(p.id) === MAGIA && abilitiesFor(p).some((a) => a.id === MAGIA) && !getData(p).learned!.includes(MAGIA));
      check("missão anotada", getData(p).missao === MAGIA);

      // ---- cair ----
      const vida = health(p)!.currentValue;
      p.teleport(em(5, 0, -0.8), { keepVelocity: false });
      await wait(14);
      check("cair devolve ao começo, sem dano", noComeco(p) && health(p)!.currentValue >= vida && !!tentativa(), `vida ${vida} > ${health(p)!.currentValue}, tentativa ${!!tentativa()}, ${JSON.stringify(p.location)}`);

      // ---- contornar ----
      p.teleport(em(11, 0), { keepVelocity: false });
      await wait(12);
      check("chegar sem passar pelo gelo não vale", !!tentativa() && !getData(p).learned!.includes(MAGIA));
      p.teleport(comecoDe(tentativa()!.m.cena), { keepVelocity: false });
      await wait(8);

      // ---- fazer certo ----
      const gelo = await atravessa();
      await wait(20);
      check("a trilha congela o tanque", gelo >= 9, `${gelo}/10`);
      check("conquista a magia", getData(p).learned!.includes(MAGIA) && !!getData(p).conquistas?.includes(MAGIA), JSON.stringify(getData(p).conquistas));
      check("acaba limpo", !tentativa() && !emAula.has(p.id) && !getData(p).missao && !sustentando(p));
      check("blocos devolvidos", devolvido(), JSON.stringify(tanque()));

      // ---- uma vez só ----
      check("conquista é uma vez só", !conquista(p, MAGIA) && !!iniciar(p, MAGIA, opcoes) && !tentativa() && getData(p).conquistas!.filter((x) => x === MAGIA).length === 1);
      check("primeira vez responde uma vez", primeiraVez(p, "sim_bau") && !primeiraVez(p, "sim_bau"));
      const mochila = p.getComponent("minecraft:inventory")!.container!;
      for (let i = 0; i < mochila.size; i++) if (!mochila.getItem(i)) mochila.setItem(i, new ItemStack("minecraft:dirt", 1));
      check("Cinza com a mochila cheia fica guardada", conquista(p, "giro_lamina") && getData(p).entregas?.join() === "giro_lamina");
      mochila.setItem(10, undefined);
      entregaPendentes(p);
      check("e chega quando abre vaga", ashSkill(mochila.getItem(10)) === "giro_lamina" && !getData(p).entregas);
      mochila.clearAll();

      // ---- morrer ----
      esquece(p);
      await comeca();
      p.teleport(em(5, 0, 0), { keepVelocity: false });
      p.kill();
      await wait(20);
      check("morrer encerra a tentativa e devolve os blocos", !living(p) && !tentativa() && !emAula.has(p.id) && devolvido(), JSON.stringify(tanque()));
      check("e não dá a magia", !getData(p).learned!.includes(MAGIA));
      await T.renasce(T.eu, 0, -3);

      // ---- desistir, tempo e erro ----
      await comeca();
      check("desistir limpa", desistir(p) && !tentativa() && !getData(p).missao && devolvido());
      await comeca();
      tentativa()!.fim = system.currentTick;
      await wait(12);
      check("o lugar se solta sozinho", !tentativa() && devolvido());
      await comeca();
      const passo = TRAVESSIA.etapas[0].passo!;
      TRAVESSIA.etapas[0].passo = () => {
        throw new Error("de propósito");
      };
      await wait(12);
      TRAVESSIA.etapas[0].passo = passo;
      check("erro no molde encerra só a tentativa", !tentativa() && !emAula.has(p.id) && devolvido());

      // ---- reinício do servidor ----
      await comeca();
      check("cenário anotado no mundo", worldGet<unknown[]>("cenario_blocos", []).length === 50);
      missaoTeste.reinicio();
      devolveBlocos(true);
      check("reinício devolve os blocos", !tentativa() && devolvido() && !worldGet<unknown[]>("cenario_blocos", []).length, JSON.stringify(tanque()));

      // ---- lugar ocupado ----
      const vagas = TRAVESSIA.vagas;
      TRAVESSIA.vagas = 1;
      await comeca();
      const recusa = await comeca(T.amigo);
      TRAVESSIA.vagas = vagas;
      check("lugar ocupado avisa", /ocupado/.test(recusa ?? "") && !missaoDe(T.amigo.p), recusa ?? "");
      desistir(p);

      // ---- dois juntos ----
      esquece(p);
      esquece(T.amigo.p);
      await comeca();
      const junto = await comeca(T.amigo);
      check("o segundo entra na mesma tentativa", !junto && missaoDe(T.amigo.p) === tentativa() && tentativa()?.gente.size === 2, junto ?? "");
      await atravessa();
      await wait(20);
      check("um atravessa, os dois juntos conquistam", getData(p).learned!.includes(MAGIA) && getData(T.amigo.p).learned!.includes(MAGIA) && !missaoDe(T.amigo.p) && devolvido());

      // ---- água que já existe ----
      esquece(p);
      for (let d = 1; d <= 10; d++) for (let w = -2; w <= 2; w++) dim.getBlock(em(d, w, -1))!.setType("minecraft:water");
      await comeca();
      check("água do lugar é usada", !!tentativa() && !temporariosTeste.cenario.size);
      desistir(p);
      check("e continua lá", tanque()["minecraft:water"] === 50, JSON.stringify(tanque()));
      for (let d = 1; d <= 10; d++) for (let w = -2; w <= 2; w++) dim.getBlock(em(d, w, -1))!.setType("minecraft:stone");

      // ---- sair do jogo ----
      esquece(p);
      esquece(T.amigo.p);
      await comeca();
      await comeca(T.amigo);
      const t = tentativa()!;
      T.amigo.s.disconnect();
      await wait(20);
      check("quem sai do jogo deixa a tentativa dos outros", tentativa() === t && t.gente.size === 1, `${t.gente.size}`);
      desistir(p);
      check("fim sem sobras", !missaoTeste.tentativas.size && devolvido());
    } finally {
      for (const t of [...missaoTeste.tentativas]) for (const id of [...t.gente.keys()]) if (world.getAllPlayers().some((q) => q.id === id)) desistir(t.gente.get(id)!.p);
      devolveBlocos(true);
      log("[simmissao] fim dos casos em", C.x);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simmissao") void run().catch((e) => log("ERRO [simmissao]", String(e), (e as Error).stack ?? ""));
});
