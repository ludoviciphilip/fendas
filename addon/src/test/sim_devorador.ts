/** Luta do Devorador da Selva: cada golpe acerta parado e erra pela saída certa; a engolida solta em todos os casos. scriptevent fendas:simdevorador */
import { BlockVolume, Entity, GameMode, InputPermissionCategory, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { ENGOLE, Golpe, Luta, MAX_EFEITOS, RAIZ_PRENDE, comeca, devTeste, golpeDeDentro } from "../boss/devorador";
import { passa } from "../boss/guardiao";
import { getMarks } from "../combat/combat";
import { getRT, setClass } from "../combat/state";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simdevorador]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 2500, 220, TEST_ZONE_Z + 500];
  const C = { x: X + 0.5, y: Y, z: Z + 0.5 };
  const sims: Player[] = [];
  const F = devTeste.feitos;
  const conta = (s: string) => F.filter((x) => x === s).length;
  const caixa = (x1: number, y1: number, z1: number, x2: number, y2: number, z2: number, b: string) =>
    dim.fillBlocks(new BlockVolume({ x: X + x1, y: Y + y1, z: Z + z1 }, { x: X + x2, y: Y + y2, z: Z + z2 }), b);
  let parar = () => {};
  try {
    await withArea(dim, "simdevorador", { x: X - 24, y: Y - 2, z: Z - 24 }, { x: X + 24, y: Y + 12, z: Z + 24 }, async () => {
      await wait(20);
      caixa(-20, 0, -20, 20, 10, 20, "minecraft:air");
      caixa(-20, -1, -20, 20, -1, 20, "minecraft:stone");
      caixa(-13, 0, -13, 13, 5, -13, "minecraft:stone");
      caixa(-13, 0, 13, 13, 5, 13, "minecraft:stone");
      caixa(-13, 0, -12, -13, 5, 12, "minecraft:stone");
      caixa(13, 0, -12, 13, 5, 12, "minecraft:stone");
      const novo = (nome: string, dz: number) => {
        const s = spawnSimulatedPlayer({ dimension: dim, x: C.x, y: Y, z: C.z + dz }, nome + (system.currentTick % 1000), GameMode.Survival);
        sims.push(s as unknown as Player);
        return s;
      };
      const s = novo("Isca", -8);
      const p = s as unknown as Player;
      await wait(20);
      setClass(p, "guerreiro");
      const r = getRT(p);
      const forte = (a: Player) => a.addEffect("resistance", 20000, { amplifier: 3, showParticles: false });
      forte(p);
      const cura = () => health(p)?.resetToMaxValue();
      devTeste.pausa = true;
      F.length = 0;
      const varre = system.runInterval(() => {
        for (const m of dim.getEntities({ families: ["monster"], location: C, maxDistance: 45 })) if (!m.hasTag("fendas_teste") && !m.hasTag("fendas_boss_add")) m.remove();
      }, 2);
      parar = () => system.clearRun(varre);
      let e!: Entity;
      let L!: Luta;
      const h = () => health(e)!;
      const vida = (f: number) => h().setCurrentValue(h().effectiveMax * f);
      const chefe = async () => {
        p.teleport({ x: C.x, y: Y, z: C.z - 8 }, { dimension: dim });
        e = spawnMob(dim, "devorador_selva", C, { tag: "fendas_teste" })!;
        await wait(45);
        L = devTeste.lutas.get(e.id)!;
      };
      await chefe();
      check("a luta começa e se apresenta", !!L && F.includes("fase1"), F.join(","));
      const poe = async (d: number) => {
        await wait(12);
        e.teleport(C, { facingLocation: { x: C.x, y: Y, z: C.z - 10 } });
        e.addEffect("slowness", 4, { amplifier: 9, showParticles: false });
        L.casa = { ...C };
        p.teleport({ x: C.x, y: Y, z: C.z - d });
        p.removeEffect("slowness");
        r.dodgeUntil = 0;
        getMarks(e).stunUntil = 0;
        cura();
        await wait(3);
        F.length = 0;
      };
      const espera = async () => {
        for (let i = 0; i < 120 && system.currentTick < L.livreEm; i++) (await wait(3), cura());
        await wait(12);
      };
      const esquivaSempre = () => system.runInterval(() => void (r.dodgeUntil = system.currentTick + 5), 1);
      const vaiPara = (t: number, dx: number, dy: number, dz: number) => async () => {
        await wait(t);
        p.teleport({ x: C.x + dx, y: Y + dy, z: C.z + dz });
      };
      const teste = async (nome: string, g: Golpe, d: number, sai?: () => Promise<void>) => {
        await poe(d);
        comeca(L, g, p);
        if (sai) await sai();
        await espera();
        const n = conta("acerto:" + (g === "botes" ? "bote" : g)); // os três botes contam cada salto
        check(`${g}: ${nome}`, sai ? n === 0 : n > 0, F.slice(0, 12).join(","));
      };

      // ---- fase 1 ----
      await teste("acerta quem fica parado", "puxao", 8);
      check("puxao: puxa para perto", distXZ(p.location, e.location) < 6, distXZ(p.location, e.location).toFixed(1));
      await teste("sair da linha evita", "puxao", 8, vaiPara(17, 3.5, 0, -8));
      await teste("acerta quem fica parado", "morde", 2.8);
      await teste("recuar evita", "morde", 2.8, vaiPara(9, 0, 0, -6));
      await teste("acerta quem fica parado", "chicote", 4.5);
      await teste("pular evita", "chicote", 4.5, vaiPara(14, 0, 1.2, -4.5));
      await teste("passar para trás evita", "chicote", 4.5, vaiPara(11, 0, 0, 4));
      await teste("acerta quem fica parado", "bote", 8);
      await teste("sair do lugar da queda evita", "bote", 8, vaiPara(14, 5, 0, -8));
      for (const g of ["puxao", "morde", "chicote", "bote"] as Golpe[]) {
        const fuga = esquivaSempre();
        await teste("esquivar evita", g, g === "morde" ? 2.8 : g === "chicote" ? 4.5 : 8, async () => {});
        system.clearRun(fuga);
      }

      // ---- brecha e postura ----
      await poe(9);
      const tira = async () => {
        const h0 = h().currentValue;
        dealDamage(e, 10, p, "magic", "arcano");
        await wait(1);
        const v = h0 - h().currentValue;
        h().resetToMaxValue();
        return v;
      };
      const normal = await tira();
      await wait(20);
      comeca(L, "puxao", p);
      p.teleport({ x: C.x + 9, y: Y, z: C.z });
      await wait(40);
      const naBrecha = await tira();
      check("brecha depois do golpe: +25%", !!normal && Math.abs(naBrecha / normal - 1.25) < 0.08, `${normal.toFixed(2)} > ${naBrecha.toFixed(2)}`);
      await espera();
      await poe(3);
      comeca(L, "morde", p);
      await wait(4);
      getMarks(e).stunUntil = system.currentTick + 40;
      await wait(30);
      check("postura quebrada cancela o golpe", conta("acerto:morde") === 0 && !L.golpe, F.join(","));
      getMarks(e).stunUntil = 0;

      // ---- fase 2: engole ----
      await poe(6);
      vida(0.55);
      await wait(48);
      check("fase 2 a 60%", L.fase === 1 && F.includes("fase2"), F.join(","));

      const anda = (a: Player) => a.inputPermissions.isPermissionCategoryEnabled(InputPermissionCategory.Movement);
      const solto = (a: Player) => anda(a) && !a.getDynamicProperty("fendas:engolido");
      const fora = (a: Player) => {
        const l = a.location;
        return [0, 1].every((k) => passa(a.dimension.getBlock({ x: l.x, y: l.y + 0.1 + k, z: l.z })));
      };
      const onde = () => `${(p.location.x - X).toFixed(1)},${(p.location.y - Y).toFixed(1)},${(p.location.z - Z).toFixed(1)}`;
      /** engole de verdade e devolve se pegou */
      const pega = async (a: Player = p, d = 2.8) => {
        await poe(d);
        cura();
        comeca(L, "engole", a);
        for (let i = 0; i < 40 && !L.preso; i++) await wait(1);
        await wait(3);
        return !!L.preso;
      };
      const livreDeNovo = async () => {
        await espera();
        await wait(10);
      };

      await teste("sair da frente evita", "engole", 3, vaiPara(19, 4, 0, -1));
      check("errar a engolida abre brecha", conta("brecha") === 1 && !L.preso && conta("engoliu") === 0, F.join(","));
      let fuga = esquivaSempre();
      await poe(2.8);
      comeca(L, "engole", p);
      await espera();
      system.clearRun(fuga);
      r.dodgeUntil = 0;
      check("esquivar evita a engolida", conta("engoliu") === 0, F.join(","));

      check("pega quem fica parado", await pega(), F.join(","));
      check("preso: não anda, fica junto dele, fora de parede", !anda(p) && distXZ(p.location, e.location) < 2.5 && fora(p), `${onde()} a ${distXZ(p.location, e.location).toFixed(1)}`);
      // o clique de verdade: registra se o motor avisa o balanço do jogador simulado
      s.attack();
      await wait(4);
      log("[simdevorador] AVISO: s.attack() contou", conta("golpe:dentro"), "golpe(s) por dentro (0 = o jogador simulado não dispara playerSwingStart)");
      let vidaAntes = health(p)!.currentValue;
      await wait(30);
      check("digestão tira um pouco de vida com o tempo", health(p)!.currentValue < vidaAntes, `${vidaAntes} > ${health(p)!.currentValue}`);
      for (let i = 0; i < ENGOLE.forca && L.preso; i++) {
        golpeDeDentro(p);
        await wait(3);
      }
      await wait(4);
      check("sozinho: os golpes por dentro soltam", conta("solta:esforço") === 1 && !L.preso && solto(p) && fora(p), `${onde()} ${F.join(",")}`);
      await wait(20);
      check("quem sai por esforço o deixa aberto 5 s", !!L.aberto && L.ocupadoAte - system.currentTick > 70, `${L.ocupadoAte - system.currentTick}`);
      await livreDeNovo();

      await pega();
      vidaAntes = health(p)!.currentValue;
      await wait(ENGOLE.prazo - 8);
      check("antes do prazo continua preso", !!L.preso, F.join(","));
      await wait(10);
      check("no prazo é cuspido, com dano e sem brecha", conta("solta:prazo") === 1 && solto(p) && living(p) && health(p)!.currentValue < vidaAntes && !L.aberto, F.join(","));
      await wait(30);
      check("cuspido sem brecha", conta("brecha") === 0 && fora(p), F.join(","));
      await livreDeNovo();

      await pega();
      health(p)!.setCurrentValue(3);
      await wait(70);
      check("a digestão não mata", living(p) && !!L.preso, `vida ${health(p)?.currentValue}`);
      cura();
      getMarks(e).stunUntil = system.currentTick + 30;
      await wait(4);
      check("postura quebrada solta na hora", conta("solta:postura") === 1 && solto(p), F.join(","));
      getMarks(e).stunUntil = 0;
      await livreDeNovo();

      await pega();
      p.teleport({ x: C.x + 9, y: Y, z: C.z });
      await wait(4);
      check("levado para longe: solta sem puxar de volta", conta("solta:levado") === 1 && solto(p) && distXZ(p.location, C) > 6, onde());
      await livreDeNovo();

      await pega();
      (L.preso as unknown as { posto: unknown }).posto = undefined; // força um erro no meio
      await wait(4);
      check("erro no meio solta (e fica no log)", conta("solta:erro") === 1 && solto(p) && fora(p), F.join(","));
      await livreDeNovo();

      await pega();
      p.teleport({ x: 0.5, y: 90, z: 0.5 }, { dimension: world.getDimension("nether") });
      await wait(10);
      check("troca de dimensão solta", !L.preso && solto(p) && p.dimension.id.endsWith("nether"), F.join(","));
      p.teleport({ x: C.x, y: Y, z: C.z - 6 }, { dimension: dim });
      await wait(30);
      if (!devTeste.lutas.has(e.id)) await wait(20);
      L = devTeste.lutas.get(e.id)!;
      L.fase = 1;
      vida(0.55);

      await pega();
      p.kill();
      await wait(6);
      check("morte solta na hora", !L.preso && anda(p), F.join(","));
      await wait(30);
      s.respawn();
      await wait(30);
      check("renasce andando e sem marca", solto(p) && living(p), onde());
      forte(p);
      await wait(20);

      // marca que sobrou (mundo recarregado, saiu preso): a varredura devolve
      p.setDynamicProperty("fendas:engolido", true);
      p.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, false);
      await wait(25);
      check("quem sobrou marcado volta a andar", solto(p));

      // em grupo
      const s2 = novo("Amigo", -9);
      const amigo = s2 as unknown as Player;
      await wait(20);
      setClass(amigo, "guerreiro");
      forte(amigo);
      L = devTeste.lutas.get(e.id)!;
      L.fase = 1;
      vida(0.55);
      await pega();
      amigo.teleport({ x: C.x + 3, y: Y, z: C.z });
      for (let i = 0; i < 8 && L.preso; i++) {
        dealDamage(e, 1, amigo, "magic");
        await wait(11);
        vida(0.55);
      }
      check("em grupo: os outros soltam batendo nele", conta("solta:esforço") === 1 && solto(p) && conta("golpe:fora") >= ENGOLE.forca, F.join(","));
      await livreDeNovo();

      // sair do jogo preso
      amigo.teleport({ x: C.x, y: Y, z: C.z - 2.8 });
      await wait(4);
      p.teleport({ x: C.x + 8, y: Y, z: C.z });
      F.length = 0;
      e.teleport(C, { facingLocation: { x: C.x, y: Y, z: C.z - 10 } });
      comeca(L, "engole", amigo);
      for (let i = 0; i < 40 && !L.preso; i++) await wait(1);
      const pegou = !!L.preso;
      s2.disconnect();
      sims.splice(sims.indexOf(amigo), 1);
      await wait(8);
      check("sair do jogo solta, e a luta segue", pegou && conta("solta:saiu") === 1 && !L.preso && L.ocupadoAte < system.currentTick + 100, F.join(","));
      await livreDeNovo();

      // junto da parede
      await wait(12);
      e.teleport({ x: C.x, y: Y, z: Z - 10.5 }, { facingLocation: { x: C.x, y: Y, z: Z - 20 } });
      p.teleport({ x: C.x, y: Y, z: Z - 11.6 });
      cura();
      await wait(3);
      F.length = 0;
      comeca(L, "engole", p);
      for (let i = 0; i < 40 && !L.preso; i++) await wait(1);
      await wait(3);
      const preso = !!L.preso && fora(p);
      for (let i = 0; i < ENGOLE.forca && L.preso; i++) (golpeDeDentro(p), await wait(3));
      await wait(6);
      check("encostado na parede: ninguém fica dentro dela", preso && solto(p) && fora(p) && p.location.z > Z - 12, `${onde()} ${F.join(",")}`);
      await livreDeNovo();

      // ---- fase 3 ----
      await poe(6);
      vida(0.25);
      await wait(48);
      check("fase 3 a 30%", L.fase === 2 && F.includes("fase3"), F.join(","));
      await poe(7);
      comeca(L, "raizes", p);
      let prende = 0;
      for (let i = 0; i < 45 && !prende; i++) {
        await wait(1);
        prende = p.getEffect("slowness")?.duration ?? 0;
      }
      check("raízes: acertam quem fica na linha e prendem por até 1 s", conta("acerto:raizes") === 1 && prende > 0 && prende <= RAIZ_PRENDE, `${prende} ticks ${F.join(",")}`);
      await espera();
      await teste("ficar entre as linhas evita", "raizes", 7, vaiPara(12, Math.sin(0.375) * 7, 0, -Math.cos(0.375) * 7));
      await teste("acerta quem fica parado", "botes", 7);
      await teste("andar de lado a cada salto evita", "botes", 7, async () => {
        for (let i = 0; i < 3; i++) {
          for (let k = 0; k < 40 && conta("solta:bote") <= i; k++) await wait(1);
          // sai de lado do ponto de queda, que está onde a pessoa estava
          const lado = i % 2 ? -5 : 5;
          p.teleport({ x: Math.max(C.x - 9, Math.min(C.x + 9, p.location.x + lado)), y: Y, z: p.location.z });
        }
      });
      await poe(2.8);
      comeca(L, "engole", p);
      let quando = 0;
      for (let i = 1; i < 40 && !L.preso; i++) {
        await wait(1);
        quando = i + 1;
      }
      check("fase 3: engolida mais rápida", !!L.preso && quando <= 24, `${quando} ticks`);

      // fim: morte e remoção do chefe soltam
      dealDamage(e, 99999, undefined, "entityAttack");
      await wait(8);
      check("morte do chefe solta", !devTeste.lutas.has(e.id) && solto(p) && fora(p), F.join(","));
      await wait(30);
      await chefe();
      L.fase = 1;
      vida(0.55);
      await pega();
      e.remove();
      await wait(6);
      check("chefe removido solta", !devTeste.lutas.has(e.id) && solto(p) && fora(p), F.join(","));

      // ---- luta solta e recomeço ----
      await chefe();
      devTeste.pausa = false;
      F.length = 0;
      const uso: Record<string, number> = {};
      for (let i = 0; i < 350; i++) {
        vida(0.25);
        cura();
        if (i % 25 === 0 && !L.preso) p.teleport({ x: C.x + Math.cos(i / 18) * (i % 100 < 50 ? 3 : 8), y: Y, z: C.z + Math.sin(i / 18) * (i % 100 < 50 ? 3 : 8) });
        await wait(4);
        if (L.preso && i % 2) golpeDeDentro(p);
        for (const x of F.splice(0)) if (x.startsWith("usa:")) uso[x.slice(4)] = (uso[x.slice(4)] ?? 0) + 1;
      }
      check("luta solta: usa golpes variados", Object.keys(uso).length >= 5, JSON.stringify(uso));
      devTeste.pausa = true;
      await wait(150);
      vida(0.25);
      p.teleport({ x: C.x, y: Y + 60, z: C.z + 60 });
      L.vistoEm = system.currentTick - 190;
      await wait(30);
      check("sem ninguém de pé: recomeça inteiro", !devTeste.lutas.has(e.id) && h().currentValue === h().effectiveMax && solto(p), `vida ${h().currentValue}`);
      check("os golpes de planta desenham efeito e aviso (dv_)", ["dv_linha", "dv_aviso", "dv_vinha", "dv_clarao"].every((q) => devTeste.arte?.postos.includes(q)), [...new Set(devTeste.arte?.postos)].join(" "));
      check(`efeitos dentro do teto de ${MAX_EFEITOS}`, devTeste.maxVivos > 0 && devTeste.maxVivos <= MAX_EFEITOS && !devTeste.arte?.negados.aviso, `${devTeste.maxVivos}`);
    });
  } catch (x) {
    fails++;
    log("ERRO [simdevorador]", String(x), (x as Error).stack ?? "");
  }
  devTeste.pausa = false;
  try {
    for (const t of ["fendas_teste", "fendas_boss_add"]) for (const e of dim.getEntities({ tags: [t], location: C, maxDistance: 80 })) e.remove();
    for (const a of sims) (a as unknown as { disconnect(): void }).disconnect();
  } catch (x) {
    log("[simdevorador] limpeza falhou", String(x));
  }
  parar();
  log(`===== SIM (devorador) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simdevorador") void run();
});
