/** Conversas das vilas: joga as 26 missões inteiras só pelas respostas da tela, como um jogador faria. Disparo: scriptevent fendas:simconversas */
import { Entity, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getData } from "../core/data";
import { log } from "../core/util";
import { CHAINS, chainSpawnTag, chainState } from "../quests/chains";
import { FALAS } from "../quests/falas_vilas";
import { RACE_CHAIN_ORDER } from "../quests/side_quests";
import { QuemFala, falaFinal, falaInicial, falaNaVila } from "../quests/vila_conversa";
import { killHooks } from "../realm/mobs";
import { PAUSA, abreForm } from "../ui/abre";
import { ensureNearest } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simconversas]", n, x));
  const p = spawnSimulatedPlayer({ dimension: world.getDimension("overworld"), x: TEST_ZONE_X - 2200, y: 200, z: TEST_ZONE_Z + 1800 }, "Questeiro" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  try {
    await wait(40);
    const d = getData(p);
    d.chains = {};
    d.rep = {};
    // textos: todo passo "talk" tem fala, toda missão tem começo e fim, nada vaza
    const maus: string[] = [];
    for (const def of CHAINS.values()) {
      if (!Object.values(RACE_CHAIN_ORDER).flat().includes(def.id)) continue;
      def.steps.forEach((s, i) => s.type === "talk" && !FALAS[def.id]?.passos[i] && maus.push(`${def.id}#${i} sem fala`));
      Object.keys(FALAS[def.id]?.passos ?? {}).forEach((i) => def.steps[Number(i)]?.type !== "talk" && maus.push(`${def.id}#${i} fala sobrando`));
      if (!falaFinal(def)) maus.push(def.id + " sem fim");
      if (/undefined|requer|Recado de (um?|a|o) .*Recado/.test(falaInicial(def) + falaFinal(def))) maus.push(def.id + " texto");
    }
    check("falas completas", !maus.length, maus.join(", "));

    // uma janela nunca abre no instante em que a anterior fechou: o cliente ainda a está tirando da tela
    await wait(PAUSA + 2);
    const abriu: number[] = [];
    const f = { show: async () => void abriu.push(system.currentTick) };
    const t0 = system.currentTick;
    await abreForm(p, f);
    await abreForm(p, f);
    await abreForm(p, { show: () => Promise.reject(new Error("de propósito")) }).catch(() => {});
    await abreForm(p, f);
    check("janelas: a primeira abre na hora, as seguintes esperam, até depois de erro", abriu.length === 3 && abriu[0] === t0 && abriu[1] - abriu[0] >= PAUSA && abriu[2] - abriu[1] >= 2 * PAUSA, abriu.map((t) => t - t0).join());

    const vistas: string[] = [];
    /** responde sempre a primeira opção, menos as de "conversa fiada"; `fecha` simula sair da tela */
    const tela = (fecha = false) => async (fala: string, resp: string[]) => {
      vistas.push(fala);
      return fecha ? -1 : resp[0] === "O que se conta por aqui?" ? 1 : 0;
    };
    const quem = (raceId: string, role: string): QuemFala => ({ tag: `teste:${role}`, name: "Teste", role, raceId, center: { x: TEST_ZONE_X - 2200, y: 80, z: TEST_ZONE_Z + 1800 } });

    // recusar ou fechar não aceita missão nem avança passo
    await falaNaVila(p, quem("herdeiro", "missoes"), tela(true));
    check("fechar a oferta não aceita", !chainState(p, "vila_herdeiro:chain"));
    await falaNaVila(p, quem("herdeiro", "missoes"), async () => 1);
    check("\"Agora não\" não aceita", !chainState(p, "vila_herdeiro:chain"));
    await falaNaVila(p, quem("herdeiro", "missoes"), tela());
    check("aceitar começa a missão", chainState(p, "vila_herdeiro:chain")?.step === 0);
    await falaNaVila(p, quem("forjado", "morador"), tela());
    check("morador de outro povo não avança", chainState(p, "vila_herdeiro:chain")?.step === 0);
    let n = 0;
    await falaNaVila(p, quem("herdeiro", "morador"), async () => (n++ ? -1 : 0));
    check("fechar no meio da conversa não avança", chainState(p, "vila_herdeiro:chain")?.step === 0);

    const inv = p.getComponent("minecraft:inventory")!.container!;
    for (const [raca, ordem] of Object.entries(RACE_CHAIN_ORDER))
      for (const id of ordem) {
        const def = CHAINS.get(id)!;
        const fim = falaFinal(def)!;
        vistas.length = 0;
        for (let i = 0; i < 25 && !chainState(p, id)?.done; i++) {
          const s = chainState(p, id);
          const step = s && def.steps[s.step];
          if (!step) await falaNaVila(p, quem(raca, "missoes"), tela());
          else if (step.type === "talk") await falaNaVila(p, quem(step.npcRace ?? raca, "morador"), tela());
          else if (step.type === "collect") {
            inv.clearAll();
            inv.addItem(new ItemStack(step.item!, step.need ?? 1));
            await falaNaVila(p, quem(raca, "missoes"), tela());
          } else if (step.type === "kill") {
            const alvo = { id: "x", location: p.location, dimension: p.dimension, hasTag: (t: string) => t === chainSpawnTag(id) } as unknown as Entity;
            for (const h of killHooks) {
              try {
                h(p, alvo, step.mobMatch ?? "");
              } catch {}
            }
          } else {
            const at = await ensureNearest(step.siteType!, p.location);
            if (at) p.teleport({ x: at.x, y: at.y + 1, z: at.z });
            await wait(60);
          }
        }
        const fez = !!chainState(p, id)?.done;
        if (fez && !vistas.includes(fim)) await falaNaVila(p, quem(raca, "missoes"), tela());
        check(id, fez && vistas.filter((v) => v === fim).length === 1 && !chainState(p, id)?.recado, fez ? `fim ouvido ${vistas.filter((v) => v === fim).length}x, resp ${JSON.stringify(chainState(p, id)?.resp ?? {})}` : JSON.stringify(chainState(p, id)));
      }
    vistas.length = 0;
    await falaNaVila(p, quem("herdeiro", "missoes"), tela());
    check("sem missões, o posto agradece", vistas.some((v) => v.includes("não tem mais nada para pedir")));
    log("[simconversas] exemplo", JSON.stringify(falaInicial(CHAINS.get("shadar:tatuagem")!)).slice(0, 160));
  } catch (e) {
    fails++;
    log("ERRO [simconversas]", String(e), (e as Error)?.stack ?? "");
  }
  await wait(10);
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (conversas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simconversas") void run();
});
