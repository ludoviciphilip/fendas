/** Comparar brilho: a regra da luz nas armaduras (tabela medida pelo brilho.py), o botão coloca e tira tudo, os manequins
 *  não ferem nem apanham, nenhum bloco muda, somem sozinhos e não ficam depois de um reinício.
 *  scriptevent fendas:simbrilho (SÓ no mundo de teste) */
import { BlockVolume, Entity, GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { CONJUNTOS } from "../realm/armaduras_dados";
import { PECAS, esqueceBrilho, mostraBrilho, poeBrilho, recolheBrilho, tiraBrilho, varreBrilho } from "../ui/brilho_compara";
import { ARMADURAS_BRILHO } from "../ui/brilho_dados";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simbrilho]", n, x ? "— " + x : ""));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 400, 180, TEST_ZONE_Z + 1700];
  const gente: Player[] = [];
  log("----- sim brilho começou -----");

  // a regra: toda base de armadura com passe de brilho tem verde no MER, e nenhum pixel fora do brilho emite
  const medidas = Object.entries(ARMADURAS_BRILHO);
  const ruins = (f: (m: [number, number, number]) => boolean) => medidas.filter(([, m]) => !f(m)).map(([k, m]) => `${k} ${m.join("/")}`).join(", ");
  check("há armaduras medidas", medidas.length >= 33, `${medidas.length}`);
  const semVerde = ruins(([brilho, emitem]) => brilho > 0 && emitem === brilho);
  check("toda base de armadura com brilho emite onde o brilho desenha", !semVerde, semVerde);
  const vaza = ruins(([, , fora]) => fora === 0);
  check("nenhum pixel fora do brilho emite", !vaza, vaza);
  const desenhos = medidas.map(([k]) => k.replace(/(_cristal|_sangue)?(_[23])?(_f)?$/, ""));
  check("cada medida é de um conjunto do jogo", desenhos.every((d) => d in CONJUNTOS), desenhos.filter((d) => !(d in CONJUNTOS)).join(", "));

  try {
    await withArea(dim, "simbrilho", { x: X - 24, y: Y - 2, z: Z - 24 }, { x: X + 24, y: Y + 8, z: Z + 24 }, async () => {
      await wait(20);
      const caixa = (y1: number, y2: number, b: string) => dim.fillBlocks(new BlockVolume({ x: X - 14, y: Y + y1, z: Z - 14 }, { x: X + 14, y: Y + y2, z: Z + 14 }), b);
      caixa(0, 6, "minecraft:air");
      caixa(-1, -1, "minecraft:stone");
      const p = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z + 0.5 }, "Luz" + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
      gente.push(p);
      await wait(30);
      const meus = () => dim.getEntities({ families: ["fendas_brilho"], location: { x: X, y: Y, z: Z }, maxDistance: 40 });
      const blocos = () => {
        const out: string[] = [];
        for (let x = -14; x <= 14; x++) for (let z = -14; z <= 14; z++) for (let y = -1; y <= 6; y++) out.push(dim.getBlock({ x: X + x, y: Y + y, z: Z + z })!.typeId);
        return out.join();
      };
      const antes = blocos();
      const total = Object.keys(PECAS).length * 3;
      mostraBrilho(p);
      await wait(20);
      check("o botão coloca cada peça em A, B e C", meus().length === total, `${meus().length}/${total}`);
      check("cada um com a sua letra", meus().every((e) => /\n§e§l[ABC]$/.test(e.nameTag) && e.nameTag.endsWith(e.typeId.slice(-1).toUpperCase())));
      const onde = meus().map((e) => [e, { ...e.location }] as [Entity, { x: number; y: number; z: number }]);
      const vida = health(p)!.currentValue;
      for (const e of meus()) e.applyDamage(50);
      await wait(60);
      check("não apanham", meus().length === total && meus().every((e) => health(e)!.currentValue >= 1));
      check("não ferem", health(p)!.currentValue >= vida, `${vida} -> ${health(p)!.currentValue}`);
      check("não saem do lugar", onde.every(([e, l]) => e.isValid && Math.hypot(e.location.x - l.x, e.location.y - l.y, e.location.z - l.z) < 0.3));
      poeBrilho(p);
      await wait(5);
      check("pôr de novo não duplica", meus().length === total, `${meus().length}`);
      check("nenhum bloco mudou", blocos() === antes);
      recolheBrilho(p);
      await wait(5);
      check("o outro botão tira tudo", meus().length === 0, `${meus().length}`);
      mostraBrilho(p, "aroeira");
      await wait(5);
      check("uma peça só", meus().length === 3, `${meus().length}`);
      tiraBrilho(p.id);
      poeBrilho(p, undefined, 40);
      await wait(60);
      check("somem sozinhos", meus().length === 0, `${meus().length}`);
      poeBrilho(p);
      await wait(5);
      check("a varredura poupa o que está posto", varreBrilho() === 0 && meus().length === total);
      esqueceBrilho();
      check("depois de um reinício a varredura leva as sobras", varreBrilho() === total);
      await wait(5);
      check("nada fica", meus().length === 0, `${meus().length}`);
    });
  } catch (e) {
    fails++;
    log("ERRO [simbrilho]", String(e), (e as Error).stack ?? "");
  }
  for (const p of gente) {
    tiraBrilho(p.id);
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  }
  log(`===== SIM (brilho) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simbrilho") void run();
});
