/** O Último Ator: começo na arena, névoa, intro, as três fases com a troca de máscara, a mesura, queda de todos, volta com vida
 *  cheia, abandono, reinício, morte, prêmio uma vez e o descanso. Aqui também fica o palco que as outras duas sims usam.
 *  scriptevent fendas:simator (SÓ no mundo de teste) */
import { BlockVolume, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { Luta, REGRAS, RETALHO, TAG, TAG_SENTADO, VENCEU, atorTeste, vidaPara } from "../boss/ator";
import { Arena, arenaDe, gancho } from "../boss/ator_arena";
import { registro } from "../boss/ator_golpes";
import { ACAO, CLIPE } from "../boss/ator_pontas";
import { nevoaTeste } from "../boss/nevoa";
import { getMarks } from "../combat/combat";
import { setClass } from "../combat/state";
import { getData, markDirty } from "../core/data";
import { dealDamage, health, living, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { countItem } from "../ui/menu";
import { ate, cura, wait } from "./reitor_util";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const ROSTO = "fendas:artefato_mascara";

export interface Palco {
  dim: import("@minecraft/server").Dimension;
  A: Arena;
  c: Vector3;
  novo: (nome: string, dx: number, dz: number) => Promise<Player>;
  check: (n: string, ok: boolean, x?: string) => void;
  chefes: () => import("@minecraft/server").Entity[];
  sentados: () => import("@minecraft/server").Entity[];
  /** começa e devolve a luta já com a intro terminada */
  comeca: (p: Player) => Promise<Luta | undefined>;
}

/** arena de teste: chão plano de pedra, círculo de raio 14, ele começa 8 blocos ao fundo */
export async function palco(nome: string, dx: number, corre: (P: Palco) => Promise<void>) {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", `[sim${nome}]`, n, x ? "— " + x : ""));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + dx, 180, TEST_ZONE_Z + 2100];
  const c = { x: X + 0.5, y: Y, z: Z + 0.5 };
  const A: Arena = { key: "sim_" + nome, center: c, raio: 14, inicio: { x: c.x, y: Y, z: c.z + 8 }, porta: { min: { x: X - 2, y: Y, z: Z - 15 }, max: { x: X + 2, y: Y + 4, z: Z - 15 }, eixo: "x" } };
  const gente: Player[] = [];
  const horaAntes = world.getTimeOfDay();
  log(`----- sim ${nome} começou -----`);
  let varre = 0;
  const perto = (o: { tags?: string[] }) => dim.getEntities({ ...o, location: c, maxDistance: 60 });
  try {
    await withArea(dim, "sim" + nome, { x: X - 48, y: Y - 2, z: Z - 48 }, { x: X + 48, y: Y + 14, z: Z + 48 }, async () => {
      await wait(20);
      const caixa = (y1: number, y2: number, b: string) => dim.fillBlocks(new BlockVolume({ x: X - 22, y: Y + y1, z: Z - 22 }, { x: X + 22, y: Y + y2, z: Z + 22 }), b);
      caixa(0, 9, "minecraft:air");
      caixa(-1, -1, "minecraft:stone");
      // de noite nascem monstros na plataforma
      varre = system.runInterval(() => {
        for (const m of dim.getEntities({ families: ["monster"], location: c, maxDistance: 50 })) if (!m.hasTag(TAG)) m.remove();
      }, 2);
      world.setTimeOfDay(6000);
      atorTeste.auto = false;
      atorTeste.acorda(A.key);
      atorTeste.arenas.push(A);
      const novo = async (n: string, ox: number, oz: number) => {
        const p = spawnSimulatedPlayer({ dimension: dim, x: c.x + ox, y: Y, z: c.z + oz }, n + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
        p.nameTag = n;
        gente.push(p);
        await wait(25);
        setClass(p, "guerreiro");
        return p;
      };
      const comeca = async (_p: Player) => {
        const L = atorTeste.comeca(A);
        if (typeof L === "string") return void log("comeca:", L);
        await ate(() => system.currentTick > L.intocavelAte, CLIPE.intro + 40);
        return L;
      };
      await corre({ dim, A, c, novo, check, comeca, chefes: () => perto({ tags: [TAG] }), sentados: () => perto({ tags: [TAG_SENTADO] }) });
    });
  } catch (e) {
    fails++;
    log(`ERRO [sim${nome}]`, String(e), (e as Error).stack ?? "");
  }
  atorTeste.pausa = false;
  atorTeste.auto = true;
  for (const L of [...atorTeste.lutas.values()]) if (L.key === A.key) atorTeste.acaba(L);
  atorTeste.arenas.length = 0;
  atorTeste.acorda(A.key);
  for (const e of perto({ tags: [TAG_SENTADO] })) e.remove();
  system.clearRun(varre);
  world.setTimeOfDay(horaAntes);
  for (const p of gente) {
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  }
  log(`===== SIM (${nome}) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

/** um golpe como o de um jogador; devolve quanto a vida desceu */
async function golpeia(L: Luta, p: Player, dano: number): Promise<number> {
  const vida = () => (L.e.isValid ? health(L.e)!.currentValue : 0);
  const antes = vida();
  atorTeste.golpe = undefined;
  const ok = L.e.isValid && dealDamage(L.e, dano, p, "entityAttack");
  const tirou = antes - vida();
  log(`[golpe] vida ${antes.toFixed(2)} -> ${vida().toFixed(2)}, pedido ${dano}, aplicou ${ok}, ${(atorTeste.golpe as { motivo?: string } | undefined)?.motivo ?? "não chegou ao gancho"}`);
  await wait(12);
  return tirou;
}
const tem = (s: string) => registro.some((x) => x[0] === s);

async function run() {
  await palco("ator", 500, async ({ dim, A, c, novo, check, chefes, sentados, comeca }) => {
    const p = await novo("Ronda", 0, -16);
    const q = await novo("Vigia", 2, -16);
    const gente = [p, q];
    const protege = () =>
      system.runInterval(() => {
        for (const j of gente) if (living(j)) (health(j)!.resetToMaxValue(), j.addEffect("resistance", 100, { amplifier: 4, showParticles: false }));
      }, 5);
    let vivos = protege();
    const luta = () => atorTeste.lutas.get(A.key);
    /** pronto para medir: sem golpe, sem brecha, sem postura acumulada */
    const quieto = async (L: Luta) => {
      atorTeste.pausa = true;
      await ate(() => system.currentTick >= L.ocupadaAte && system.currentTick > L.intocavelAte, 200);
      L.abertaAte = 0;
      Object.assign(getMarks(L.e), { post: 0, stunUntil: 0 });
      await wait(4);
    };
    try {
      for (const j of gente) j.getComponent("minecraft:inventory")!.container!.clearAll();
      // ---- o começo, sozinho, quando alguém entra ----
      atorTeste.auto = true;
      atorTeste.cuida();
      await wait(25);
      const real = arenaDe({ key: "x", center: c });
      check("arena do anfiteatro: raio 15, assento ao fundo, entrada em frente", real.raio === 15 && Math.abs(real.inicio.z - c.z - 14.4) < 0.01 && real.inicio.y === c.y && real.porta!.min.z === Math.floor(c.z - 16) && real.porta!.eixo === "x", `${real.raio}, ${(real.inicio.z - c.z).toFixed(1)}, ${(real.porta!.min.z - c.z).toFixed(1)}`);
      check("baú fechado para quem não venceu", !gancho.podeAbrir(p));
      check("fora da arena nada começa", !luta() && chefes().length === 0);
      const figura = sentados()[0];
      check("quem se aproxima vê um só, sentado no palco (ação 20)", sentados().length === 1 && figura.getProperty("fendas:acao") === ACAO.espera && Math.hypot(figura.location.x - A.inicio.x, figura.location.z - A.inicio.z) < 0.5, `${sentados().length}`);
      atorTeste.cuida();
      await wait(4);
      check("cuidar de novo não duplica", sentados().length === 1);
      const v0 = health(figura)!.currentValue;
      dealDamage(figura, 30, p, "entityAttack");
      await wait(4);
      check("sentado, não apanha e nada começa", figura.isValid && health(figura)!.currentValue >= v0 && !luta());
      const copia = dim.spawnEntity("fendas:ator", A.inicio);
      for (const t of figura.getTags()) copia.addTag(t);
      atorTeste.cuida();
      await wait(4);
      check("uma figura repetida (queda do servidor) é varrida", sentados().length === 1);
      p.teleport({ x: c.x, y: c.y, z: c.z - 9 });
      q.teleport({ x: c.x + 2, y: c.y, z: c.z - 9 });
      registro.length = 0;
      atorTeste.cuida();
      await wait(2);
      let L = luta()!;
      atorTeste.auto = false;
      check("pisar na arena começa a luta, um ator só", !!L && chefes().length === 1 && sentados().length === 0, `${chefes().length}/${sentados().length}`);
      check("com nome, máscara do riso e a de pedra acesa", chefes()[0].nameTag.includes("Ator") && L.e.getProperty("fendas:mascara") === 0 && tem("mascara:riso"));
      check("começa pela intro (ação 1)", L.e.getProperty("fendas:acao") === ACAO.intro);
      check("em cena não leva golpe", (await golpeia(L, p, 30)) === 0);
      check("vida cresce com o grupo", L.grupo === 2 && Math.abs(vidaPara(2) - 1.85) < 1e-9 && vidaPara(9) === vidaPara(6), `grupo ${L.grupo}`);
      check("chamar de novo não cria outro", typeof atorTeste.comeca(A) === "string" && chefes().length === 1);
      atorTeste.pausa = true;
      await ate(() => !!nevoaTeste.arenas.get(L.id)?.fechada, 200);
      check("a névoa fecha a arena", !!nevoaTeste.arenas.get(L.id)?.fechada);
      q.teleport({ x: c.x, y: c.y, z: c.z - 19 });
      await wait(20);
      check("quem sai é devolvido", Math.hypot(q.location.x - c.x, q.location.z - c.z) <= 14.6, Math.hypot(q.location.x - c.x, q.location.z - c.z).toFixed(1));
      // ---- as fases ----
      await quieto(L);
      const max = health(L.e)!.effectiveMax;
      check("um golpe comum entra", (await golpeia(L, p, 12)) > 0);
      health(L.e)!.setCurrentValue(max * 0.68);
      await wait(4);
      registro.length = 0;
      await golpeia(L, p, 5000);
      check("um golpe enorme para na virada da fase", L.fase === 2 && health(L.e)!.currentValue >= max * 0.64, `fase ${L.fase}, ${(health(L.e)!.currentValue / max).toFixed(2)}`);
      check("troca: clipe 15, protegido, nada no chão", L.e.getProperty("fendas:acao") === ACAO.troca_choro && (await golpeia(L, p, 30)) === 0 && !L.marcas.length && !L.poca);
      await ate(() => L.e.getProperty("fendas:mascara") === 1, 60);
      check("a máscara vira a do choro e a pedra certa acende", L.e.getProperty("fendas:mascara") === 1 && tem("mascara:choro"));
      await quieto(L);
      health(L.e)!.setCurrentValue(max * 0.35);
      await wait(4);
      registro.length = 0;
      await golpeia(L, p, 5000);
      check("fase 3 aos 33%", L.fase === 3 && health(L.e)!.currentValue >= max * 0.31 && L.e.getProperty("fendas:acao") === ACAO.troca_furia, `fase ${L.fase}`);
      await ate(() => L.e.getProperty("fendas:mascara") === 2, 60);
      check("a máscara vira a da fúria", L.e.getProperty("fendas:mascara") === 2 && tem("mascara:furia"));
      // ---- postura ----
      await quieto(L);
      Object.assign(getMarks(L.e), { stunUntil: system.currentTick + 40 });
      atorTeste.pausa = false;
      L.livreEm = system.currentTick + 100000;
      await wait(4);
      check("postura quebrada: cai de joelho (ação 17) e abre brecha", L.e.getProperty("fendas:acao") === ACAO.abalo && L.abertaAte > system.currentTick, `${L.e.getProperty("fendas:acao")}`);
      // ---- todos saem ----
      atorTeste.pausa = true;
      for (const j of gente) (j.setGameMode(GameMode.Creative), j.teleport({ x: c.x, y: c.y + 1, z: c.z - 40 }));
      await ate(() => !luta(), REGRAS.abandono + 100);
      check("sem ninguém de pé por 10 s a luta se desfaz", !luta() && chefes().length === 0 && !nevoaTeste.arenas.has(L.id), `${chefes().length}`);
      atorTeste.cuida();
      await wait(2);
      // ninguém por perto neste instante não faz mal: senta quando alguém chega
      for (const [i, j] of gente.entries()) (j.setGameMode(GameMode.Survival), j.teleport({ x: c.x + i * 2, y: c.y, z: c.z - 8 }));
      await wait(20);
      atorTeste.cuida();
      await wait(4);
      check("voltou ao começo: senta de novo, com vida cheia", sentados().length === 1 && health(sentados()[0])!.currentValue >= health(sentados()[0])!.effectiveMax - 0.01);
      // ---- a queda de todos ----
      L = (await comeca(p))!;
      check("volta na hora, com vida cheia e do começo", !!L && health(L.e)!.currentValue >= health(L.e)!.effectiveMax - 0.01 && L.fase === 1 && L.e.getProperty("fendas:mascara") === 0);
      health(L.e)!.setCurrentValue(health(L.e)!.effectiveMax * 0.8);
      system.clearRun(vivos);
      for (const j of gente) (j.removeEffect("resistance"), dealDamage(j, 1000, undefined, "magic"));
      await ate(() => !luta(), REGRAS.abandono + 100);
      check("todos caídos: a luta se desfaz sozinha", !luta() && chefes().length === 0);
      for (const [i, j] of gente.entries()) {
        (j as unknown as { respawn(): void }).respawn();
        await wait(10);
        j.teleport({ x: c.x + i * 2, y: c.y, z: c.z - 8 });
      }
      await wait(20);
      vivos = protege();
      L = (await comeca(p))!;
      check("depois da queda, de novo com vida cheia", !!L && health(L.e)!.currentValue >= health(L.e)!.effectiveMax - 0.01);
      // ---- 3 minutos sem dano ----
      atorTeste.pausa = true;
      L.ultimoDano = system.currentTick - REGRAS.parada;
      await wait(4);
      check("três minutos sem ninguém se ferir desfazem a luta", !luta() && chefes().length === 0);
      // ---- reinício no meio ----
      L = (await comeca(p))!;
      atorTeste.esquece();
      atorTeste.varre();
      nevoaTeste.arenas.delete(L.id);
      await wait(4);
      check("depois de um reinício nada sobra", chefes().length === 0);
      atorTeste.cuida();
      await wait(4);
      atorTeste.esquece();
      atorTeste.cuida();
      await wait(4);
      check("recarregar o mundo não duplica a figura", sentados().length === 1 && chefes().length === 0, `${sentados().length}`);
      // ---- vitória ----
      for (const j of gente) j.getComponent("minecraft:inventory")!.container!.clearAll();
      // os dois ainda não têm o Rosto do Último Ato
      for (const j of gente) ((getData(j).especiais = []), markDirty(j));
      L = (await comeca(p))!;
      atorTeste.pausa = true;
      registro.length = 0;
      const fases = new Set<number>();
      let n = 0;
      for (; n < 250 && L.caiu === undefined && luta(); n++) {
        cura(gente);
        await golpeia(L, p, 30);
        fases.add(L.fase);
      }
      check("cai a golpes comuns, passando pelas três fases", L.caiu !== undefined && [1, 2, 3].every((f) => fases.has(f)), `${n} golpes, fases ${[...fases].join()}`);
      await wait(4);
      check("morrendo: clipe 18, sem levar mais golpe", L.e.isValid && L.e.getProperty("fendas:acao") === ACAO.morte && (await golpeia(L, p, 100)) === 0);
      check("o descanso já está gravado (vale depois de um reinício)", atorTeste.descansa(A.key));
      // reinício no meio da morte: o prêmio já foi e não se repete
      await wait(CLIPE.morte + 20);
      check("some com a morte inteira e não sobra nada", !luta() && chefes().length === 0 && !nevoaTeste.arenas.has(L.id), `${chefes().length}`);
      check("prêmio uma vez por pessoa", gente.every((j) => countItem(j, RETALHO) === 1 && countItem(j, "fendas:pena_celeste") >= 14), gente.map((j) => `${countItem(j, RETALHO)}/${countItem(j, "fendas:pena_celeste")}`).join(" "));
      check("quem venceu pode abrir o baú", gente.every((j) => j.getDynamicProperty(VENCEU) === true && gancho.podeAbrir(j)));
      check("registrado uma vez por pessoa", registro.filter((x) => x[0].startsWith("premio:")).length === gente.length);
      check("cada um recebe o seu Rosto do Último Ato, um só", gente.every((j) => countItem(j, ROSTO) === 1) && registro.filter((x) => x[0].startsWith("artefato:")).length === gente.length, gente.map((j) => countItem(j, ROSTO)).join(" "));
      atorTeste.auto = true;
      atorTeste.cuida();
      await wait(25);
      check("vencido, não volta antes de 10 min: lugar vazio", !luta() && chefes().length === 0 && sentados().length === 0, `${sentados().length}`);
      atorTeste.acorda(A.key);
      atorTeste.cuida();
      await wait(4);
      check("passado o descanso, o espetáculo recomeça", !!luta() && chefes().length === 1);
      atorTeste.auto = false;
      // ---- a segunda vitória: XP e material de novo, o artefato não ----
      L = luta()!;
      atorTeste.pausa = true;
      await ate(() => system.currentTick > L.intocavelAte, 140);
      registro.length = 0;
      for (let i = 0; i < 250 && L.caiu === undefined && luta(); i++) (cura(gente), await golpeia(L, p, 30));
      await wait(CLIPE.morte + 20);
      check("na segunda vitória o Rosto não se repete", !luta() && gente.every((j) => countItem(j, ROSTO) === 1 && countItem(j, RETALHO) === 2) && !registro.some((x) => x[0].startsWith("artefato:")), gente.map((j) => `${countItem(j, ROSTO)}/${countItem(j, RETALHO)}`).join(" "));
    } finally {
      system.clearRun(vivos);
    }
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simator") void run();
});
