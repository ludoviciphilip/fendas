/** Luta do Rei Sitiado: cada golpe acerta parado, cada saída funciona, e as fases mudam. scriptevent fendas:simrei */
import { BlockVolume, Entity, GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { Golpe, comeca, reiTeste } from "../boss/rei_sitiado";
import { getRT, setClass } from "../combat/state";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simrei]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1100, 220, TEST_ZONE_Z + 500];
  let q: Player | undefined;
  let rei: Entity | undefined;
  const F = reiTeste.feitos;
  const conta = (s: string) => F.filter((x) => x === s).length;
  let parar = () => {};
  try {
    await withArea(dim, "simrei", { x: X - 20, y: Y - 2, z: Z - 20 }, { x: X + 20, y: Y + 10, z: Z + 20 }, async () => {
      await wait(20);
      dim.fillBlocks(new BlockVolume({ x: X - 16, y: Y - 1, z: Z - 16 }, { x: X + 16, y: Y - 1, z: Z + 16 }), "minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 10 }, "Andarilho" + (system.currentTick % 1000), GameMode.Survival);
      const p = (q = s as unknown as Player);
      await wait(20);
      setClass(p, "guerreiro");
      const r = getRT(p);
      p.addEffect("resistance", 20000, { amplifier: 3, showParticles: false });
      const cura = () => health(p)?.resetToMaxValue();
      // de noite nascem monstros na plataforma: um golpe deles logo antes faz o jogo ignorar o do Rei
      const fora = new Map<string, number>();
      const varre = system.runInterval(() => {
        for (const m of dim.getEntities({ families: ["monster"], location: { x: X, y: Y, z: Z }, maxDistance: 45 }))
          if (!m.hasTag("fendas_teste") && !m.hasTag("fendas_boss_add")) (fora.set(m.typeId, (fora.get(m.typeId) ?? 0) + 1), m.remove());
      }, 2);
      const feriram: string[] = [];
      const olho = world.afterEvents.entityHurt.subscribe((ev) => {
        if (ev.hurtEntity.id === p.id) feriram.push(`${system.currentTick}:${ev.damageSource.damagingEntity?.typeId ?? "?"}/${ev.damageSource.cause} ${ev.damage.toFixed(1)}`);
      });
      parar = () => {
        system.clearRun(varre);
        world.afterEvents.entityHurt.unsubscribe(olho);
        log("[simrei] intrusos:", [...fora].map(([k, n]) => `${k} x${n}`).join(", ") || "nenhum");
      };
      reiTeste.pausa = reiTeste.semPedras = true;
      F.length = 0;
      const e = (rei = spawnMob(dim, "rei_sitiado", { x: X + 0.5, y: Y, z: Z + 0.5 }, { tag: "fendas_teste" })!);
      await wait(45);
      const L = reiTeste.lutas.get(e.id)!;
      check("a luta começa e se apresenta", !!L && F.includes("fase1"), F.join(","));
      const poe = async (d: number) => {
        await wait(2);
        e.addEffect("slowness", 4, { amplifier: 9, showParticles: false });
        e.teleport({ x: X + 0.5, y: Y, z: Z + 0.5 }, { facingLocation: { x: X + 0.5, y: Y, z: Z - 10 } });
        p.teleport({ x: X + 0.5, y: Y, z: Z + 0.5 - d });
        r.dodgeUntil = 0;
        cura();
        await wait(3);
        F.length = 0;
      };
      const espera = async () => {
        for (let i = 0; i < 60 && system.currentTick < L.livreEm; i++) (await wait(4), cura());
        await wait(4);
      };

      // ---- parado apanha; com a saída certa, não ----
      const casos: [Golpe, number, number][] = [["cortes", 2.6, 0], ["investida", 8, 0], ["gancho", 9, 0], ["onda", 6, 1], ["salto", 8, 1]];
      for (const [g, d, fase] of casos) {
        L.fase = fase;
        await poe(d);
        comeca(e, L, g, p);
        await espera();
        const parado = conta("acerto:" + g);
        check(`${g}: acerta quem fica parado`, parado > 0, `${parado}x; ${F.slice(0, 8).join(",")}`);
        await poe(d);
        comeca(e, L, g, p);
        const fuga = system.runInterval(() => {
          if (g === "onda") {
            if (p.isOnGround) s.jump();
          } else r.dodgeUntil = system.currentTick + 5;
        }, 1);
        await espera();
        system.clearRun(fuga);
        r.dodgeUntil = 0;
        check(`${g}: ${g === "onda" ? "pular" : "esquivar"} evita`, conta("acerto:" + g) === 0, F.slice(0, 8).join(","));
      }
      L.fase = 0;

      // ---- o gancho traz e emenda no corte ----
      await poe(9);
      const d0 = distXZ(p.location, e.location);
      comeca(e, L, "gancho", p);
      let menor = d0;
      for (let i = 0; i < 20; i++) (await wait(2), (menor = Math.min(menor, distXZ(p.location, e.location))));
      check("gancho: puxa para perto", menor < 5, `${d0.toFixed(1)} > ${menor.toFixed(1)}`);
      await espera();

      // ---- a investida atravessa a arena e para na parede ----
      dim.fillBlocks(new BlockVolume({ x: X - 3, y: Y, z: Z - 6 }, { x: X + 3, y: Y + 3, z: Z - 6 }), "minecraft:stone");
      await poe(4);
      comeca(e, L, "investida", p);
      await espera();
      check("investida: não atravessa parede", e.location.z > Z - 5.6 && e.location.y < Y + 1.5, `z ${(e.location.z - Z).toFixed(1)}, y ${(e.location.y - Y).toFixed(1)}`);
      dim.fillBlocks(new BlockVolume({ x: X - 3, y: Y, z: Z - 6 }, { x: X + 3, y: Y + 3, z: Z - 6 }), "minecraft:air");
      await poe(4);
      const quina = { x: X + 0.5, y: Y, z: Z - 14.5 };
      e.teleport(quina, { facingLocation: { x: X + 0.5, y: Y, z: Z - 20 } });
      p.teleport({ x: X + 0.5, y: Y, z: Z - 16.2 });
      await wait(3);
      comeca(e, L, "investida", p);
      await espera();
      check("investida: não cai da borda", e.location.y > Y - 0.6, `y ${(e.location.y - Y).toFixed(1)}`);

      // ---- brecha: dano maior na recuperação ----
      await poe(10);
      const tira = async (naBrecha = false) => {
        if (!naBrecha) L.aberto = false; // na brecha ele sofre 25% a mais, e a conta sairia errada
        const h0 = health(e)!.currentValue;
        dealDamage(e, 10, p, "magic", "arcano");
        await wait(1);
        const v = h0 - health(e)!.currentValue;
        health(e)!.resetToMaxValue();
        return v;
      };
      const normal = await tira();
      await wait(14);
      comeca(e, L, "investida", p);
      await wait(42);
      const naBrecha = await tira(true);
      check("brecha depois do golpe: +25%", Math.abs(naBrecha / normal - 1.25) < 0.08, `${normal.toFixed(2)} > ${naBrecha.toFixed(2)}`);
      await espera();

      // ---- fase 2: pedras; andar evita ----
      const vida = (f: number) => health(e)!.setCurrentValue(health(e)!.effectiveMax * f);
      F.length = 0;
      vida(0.6);
      await wait(48);
      check("fase 2 com 60% de vida", L.fase === 1 && F.includes("fase2"), F.join(","));
      await poe(12);
      reiTeste.semPedras = false;
      L.pedraEm = 0;
      await wait(40);
      check("cerco: a pedra fere quem para", conta("acerto:pedra") > 0, F.join(","));
      F.length = 0;
      const anda = system.runInterval(() => {
        const t = system.currentTick / 14;
        p.teleport({ x: X + 0.5 + Math.cos(t) * 10, y: Y, z: Z + 0.5 + Math.sin(t) * 10 });
      }, 1);
      await wait(120);
      system.clearRun(anda);
      check("cerco: quem anda não é acertado", conta("pedra") >= 1 && conta("acerto:pedra") === 0, F.join(","));
      reiTeste.semPedras = true;
      await wait(30);

      // ---- fase 3: guardas e jura ----
      F.length = 0;
      vida(0.3);
      await wait(48);
      check("fase 3 com 30% de vida", L.fase === 2 && F.includes("fase3"), F.join(","));
      await poe(10);
      vida(0.3);
      comeca(e, L, "guarda", p);
      await wait(26);
      const guardas = L.guardas.length;
      await wait(24);
      const comJura = await tira();
      vida(0.3);
      check("guardas: metade do dano enquanto vivem", guardas >= 2 && Math.abs(comJura / normal - 0.5) < 0.08, `${guardas} guardas, ${normal.toFixed(2)} > ${comJura.toFixed(2)}`);
      for (const g of dim.getEntities({ tags: ["fendas_boss_add"], location: e.location, maxDistance: 30 })) dealDamage(g, 9999, p, "magic");
      await wait(16);
      const semJura = await tira();
      vida(0.3);
      check("sem guardas, o dano volta", semJura > comJura * 1.8 && !L.guardas.length, semJura.toFixed(2));
      L.recarga.guarda = 0;
      comeca(e, L, "guarda", p);
      await wait(26);
      L.juraAte = system.currentTick + 5;
      await wait(14);
      check("a jura tem prazo e os guardas somem", !L.guardas.length && !dim.getEntities({ tags: ["fendas_boss_add"], location: e.location, maxDistance: 30 }).some(living));
      await espera();

      // ---- coroa: longe não fere; perto fere ----
      await poe(6);
      comeca(e, L, "coroa", p);
      await wait(56);
      check("coroa: fere quem ficou perto", conta("acerto:coroa") === 1, `${F.join(",")}; a ${distXZ(p.location, e.location).toFixed(1)}, agora ${system.currentTick}, feriram ${feriram.slice(-4).join(" ")}`);
      await espera();
      await poe(12);
      comeca(e, L, "coroa", p);
      await wait(56);
      check("coroa: afastar-se evita", conta("coroa") === 1 && conta("acerto:coroa") === 0, F.join(","));
      await espera();

      // ---- luta solta, um minuto por fase: variedade e pressão ----
      reiTeste.pausa = reiTeste.semPedras = false;
      for (const [fase, f] of [[0, 0.95], [1, 0.55], [2, 0.28]] as [number, number][]) {
        vida(f);
        await wait(8);
        L.fase = fase;
        L.coroa = true;
        L.recarga = {};
        await poe(7);
        const uso: Record<string, number> = {};
        let acertos = 0;
        for (let i = 0; i < 300; i++) {
          vida(f);
          cura();
          const a = i / 18;
          const raio = i % 100 < 50 ? 3 : 9;
          // em volta DELE, que anda pela arena: medido do centro, às vezes o boneco nunca ficava perto
          if (i % 25 === 0) {
            const cabeEm = (v: number, c: number) => Math.max(c - 13, Math.min(c + 13, v));
            p.teleport({ x: cabeEm(e.location.x + Math.cos(a) * raio, X), y: Y, z: cabeEm(e.location.z + Math.sin(a) * raio, Z) });
          }
          await wait(4);
          for (const x of F.splice(0)) x.startsWith("usa:") ? (uso[x.slice(4)] = (uso[x.slice(4)] ?? 0) + 1) : x.startsWith("acerto") && acertos++;
        }
        check(`fase ${fase + 1}: usa golpes variados`, Object.keys(uso).length >= [3, 4, 4][fase], `${JSON.stringify(uso)}, ${acertos} acertos em 60 s`);
      }

      // ---- todos caídos: recomeça do zero ----
      vida(0.3);
      p.teleport({ x: X + 0.5, y: Y + 60, z: Z + 60 });
      L.vistoEm = system.currentTick - 190;
      await wait(24);
      check("sem ninguém de pé: volta inteiro e sem guardas", !reiTeste.lutas.has(e.id) && health(e)!.currentValue === health(e)!.effectiveMax, `${health(e)!.currentValue}`);
      p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
      await wait(20);
      dealDamage(e, 99999, undefined, "entityAttack");
      await wait(50);
      check("morre e limpa tudo", !e.isValid && !reiTeste.lutas.has(e.id));
    });
  } catch (x) {
    fails++;
    log("ERRO [simrei]", String(x), (x as Error).stack ?? "");
  }
  reiTeste.pausa = reiTeste.semPedras = false;
  try {
    for (const t of ["fendas_teste", "fendas_boss_add"]) for (const e of dim.getEntities({ tags: [t], location: { x: X, y: Y, z: Z }, maxDistance: 80 })) e.remove();
    (q as unknown as { disconnect(): void })?.disconnect();
  } catch {}
  parar();
  log(`===== SIM (rei) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simrei") void run();
});
