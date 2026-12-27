/** Sementes Travessas (magia/sementes.ts). scriptevent fendas:simsementes (SÓ no mundo de teste) */
import { BlockVolume, Entity, system, world } from "@minecraft/server";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { caminhosDe, defineNivel, escolheVia } from "../magia/maestria";
import { SEMENTES, SEMENTES_ID, TIPO_SEMENTE, encerraSementes, sementesTeste } from "../magia/sementes";
import { ficha } from "../ui/ficha";
import { palco, wait } from "./sim_poderes_shadar";
import { bancada } from "./travessas_util";

async function run() {
  await palco("sementes", "herdeiro", 25200, async (T) => {
    const { check, p, amigo, C } = T;
    const dim = world.getDimension("overworld");
    const meu = () => sementesTeste.plantios.get(p.id);
    const soltas = () => dim.getEntities({ type: TIPO_SEMENTE, location: C, maxDistance: 60 });
    const B = bancada(T, SEMENTES_ID, encerraSementes, meu);
    const flores = () => meu()?.sementes.filter((x) => x.fase === 2) ?? [];
    const maestria = (via?: "a" | "b") => {
      const d = getData(p);
      d.maestria = undefined;
      d.learned = [SEMENTES_ID];
      if (via) {
        defineNivel(p, SEMENTES_ID, 5);
        escolheVia(p, SEMENTES_ID, via);
      }
    };
    const perto = (a: Entity, x: number, z: number) => Math.hypot(a.location.x - (C.x + x), a.location.z - (C.z + z));
    try {
      // ---- três inimigos ----
      await B.limpa();
      maestria();
      const L = [await T.alvo(-4, 6), await T.alvo(0, 7), await T.alvo(4, 6)];
      B.golpes.clear();
      const c = await B.lanca();
      check("cobra mana e recarga", c.mana > 18 && c.mana <= 29 && c.cd > 190 && c.cd <= 240, `mana ${c.mana.toFixed(1)}, recarga ${c.cd}`);
      check("saem cinco", soltas().length === SEMENTES.quantas, `${soltas().length}`);
      await B.ate(() => L.every((e) => B.de(e).length > 0), 120);
      check("cada uma num inimigo diferente", L.every((e) => B.de(e).length > 0), L.map((e) => B.de(e).length).join("/"));
      const presas = meu()?.sementes.filter((x) => x.fase === 1).map((x) => x.alvo?.id) ?? [];
      check("nenhum com duas", new Set(presas).size === presas.length, `${presas.length}`);
      check("prende os pés", L.some((e) => (e.getEffect("slowness")?.amplifier ?? 0) >= 200), L.map((e) => e.getEffect("slowness")?.amplifier).join("/"));
      await wait(SEMENTES.raiz + 10);
      check("o dano é leve, ao longo do tempo", L.every((e) => B.de(e).length >= 2 && B.de(e).length <= 3), L.map((e) => B.de(e).length).join("/"));
      check("o dano é do dono", L.every((e) => B.de(e).every((g) => g.de === p.id)));
      log("[simsementes] TABELA um alvo (o boneco tem dez vezes a vida):", (B.soma(L[1]) * 10).toFixed(0));
      // ---- as que sobraram viram flores ----
      await B.ate(() => flores().length === 2, SEMENTES.desiste + 40);
      await wait(3); // a propriedade só vale no instante seguinte
      check("as duas sem ninguém viram flor", flores().length === 2 && flores().every((x) => x.e.getProperty("fendas:estado") === 2), `${flores().length}`);
      // ---- cura ----
      const h = health(p)!;
      const max = h.effectiveMax;
      const F = flores().map((x) => ({ ...x.e.location }));
      h.setCurrentValue(4);
      if (F[0]) p.teleport(F[0], { keepVelocity: false });
      await wait(10);
      const um = h.currentValue;
      check("a flor cura pouco", um > 4 && um <= 4 + max * 0.12, `4 -> ${um.toFixed(1)} de ${max}`);
      h.setCurrentValue(4);
      await wait(12);
      check("uma vez cada", h.currentValue < 4 + max * 0.05, `${h.currentValue.toFixed(1)}`);
      const ha = health(amigo.p)!;
      ha.setCurrentValue(4);
      if (F[0]) amigo.p.teleport(F[0], { keepVelocity: false });
      await wait(10);
      check("o amigo também se cura na mesma flor", ha.currentValue > 4, `${ha.currentValue.toFixed(1)}`);
      check("as flores murcham e nada sobra", await B.ate(() => !meu() && !soltas().length, SEMENTES.flor + 60), `${soltas().length}`);

      // ---- degrau e abismo ----
      await B.limpa();
      maestria();
      const X = Math.floor(C.x), Y = C.y, Z = Math.floor(C.z);
      const degrau = new BlockVolume({ x: X - 6, y: Y, z: Z + 4 }, { x: X + 6, y: Y, z: Z + 9 });
      dim.fillBlocks(degrau, "minecraft:stone");
      const alto = await T.alvo(0, 6);
      alto.teleport(T.em(0, 6, 1));
      B.golpes.clear();
      await B.lanca();
      check("sobe degrau", await B.ate(() => B.de(alto).length > 0, 100), `${B.de(alto).length}`);
      encerraSementes(p.id);
      dim.fillBlocks(degrau, "minecraft:air");
      await B.limpa();
      const fosso = new BlockVolume({ x: X - 20, y: Y - 2, z: Z + 3 }, { x: X + 20, y: Y - 1, z: Z + 5 });
      dim.fillBlocks(fosso, "minecraft:air");
      const la = await T.alvo(0, 8);
      B.golpes.clear();
      await B.lanca();
      await wait(100);
      const caiu = meu()?.sementes.some((x) => x.e.location.y < Y - 1.2) ?? false;
      check("não se joga no abismo", !caiu && !B.de(la).length, `golpes ${B.de(la).length}`);
      encerraSementes(p.id);
      dim.fillBlocks(fosso, "minecraft:stone");

      // ---- forte: só lento ----
      await B.limpa();
      const chefe = await T.alvo(0, 6, true);
      chefe.removeEffect("slowness");
      B.golpes.clear();
      await B.lanca();
      await B.ate(() => B.de(chefe).length > 0, 100);
      check("chefe só fica lento", B.de(chefe).length > 0 && (chefe.getEffect("slowness")?.amplifier ?? 0) <= 2, `${chefe.getEffect("slowness")?.amplifier}`);

      // ---- relançar e saídas ----
      await B.limpa();
      await B.lanca();
      const primeiro = meu();
      await B.lanca(() => !!meu() && meu() !== primeiro);
      check("lançar de novo troca o plantio", !!meu() && meu() !== primeiro && soltas().length === SEMENTES.quantas, `${soltas().length}`);
      p.addEffect("resistance", 300, { amplifier: 4 });
      p.addEffect("fire_resistance", 300, { amplifier: 4 });
      p.teleport({ x: 0, y: 90, z: 0 }, { dimension: world.getDimension("nether") });
      await wait(20);
      check("dono troca de dimensão: somem", !meu() && !soltas().length, `${soltas().length}`);
      p.teleport({ x: C.x, y: C.y, z: C.z }, { dimension: dim });
      await wait(60);
      await B.lanca();
      p.kill();
      await wait(6);
      check("dono morre: somem", !meu() && !soltas().length, `${soltas().length}`);
      await T.renasce(T.eu, 0, 0);

      // ---- maestria ----
      await B.limpa();
      maestria("b");
      await B.lanca();
      check("Canteiro: mais sementes", soltas().length === SEMENTES.canteiro, `${soltas().length}`);
      await B.limpa();
      maestria("a");
      const presa = await T.alvo(0, 6);
      B.golpes.clear();
      await B.lanca();
      await B.ate(() => B.de(presa).length > 0, 100);
      const antes = soltas().length;
      presa.kill();
      await wait(6);
      check("Praga: o preso morre e saem duas novas", soltas().length === antes + 1, `${antes} -> ${soltas().length}`);
      check("(o boneco não anda sozinho)", !presa.isValid || perto(presa, 0, 6) < 3);

      getData(p).maestria = undefined;
      check("ficha com frase e caminhos próprios", ficha(p, `skill:${SEMENTES_ID}`).includes("Plante") && caminhosDe(SEMENTES_ID).b.nome === "Canteiro", JSON.stringify(ficha(p, `skill:${SEMENTES_ID}`)));
      encerraSementes(p.id);
      check("nenhuma sobra", !soltas().length && !sementesTeste.plantios.size, `${soltas().length}`);
    } finally {
      B.fecha();
      encerraSementes(p.id);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simsementes") void run().catch((e) => log("ERRO [simsementes]", String(e), (e as Error).stack ?? ""));
});
