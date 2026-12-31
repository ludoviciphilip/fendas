/** Luta do Guardião de Gelo: cada golpe acerta parado e erra pela saída certa; anel seguro sempre ao alcance. scriptevent fendas:simguardiao */
import { BlockVolume, GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { ANEIS, AVISO_ANEL, Golpe, ateOAnel, comeca, efeitos, escolheSeguro, guaTeste, refugio } from "../boss/guardiao";
import { getMarks } from "../combat/combat";
import { ABILITIES } from "../classes/abilities";
import { getRT, maxMp, setClass } from "../combat/state";
import { getData } from "../core/data";
import { encerraSustentada, sustentando } from "../magia/conjuracao";
import { dueloTeste } from "../magia/duelo";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const PASSO = 0.216; // andar, em blocos por tick
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simguardiao]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 2100, 220, TEST_ZONE_Z + 500];
  const C = { x: X + 0.5, y: Y, z: Z + 0.5 };
  let q: Player | undefined;
  const F = guaTeste.feitos;
  const conta = (s: string) => F.filter((x) => x === s).length;
  const caixa = (x1: number, y1: number, z1: number, x2: number, y2: number, z2: number, b: string) =>
    dim.fillBlocks(new BlockVolume({ x: X + x1, y: Y + y1, z: Z + z1 }, { x: X + x2, y: Y + y2, z: Z + z2 }), b);
  /** salão de 25 x 25: paredes em ±13 */
  const paredeNorte = (b: string) => caixa(-13, 0, -13, 13, 5, -13, b);
  let parar = () => {};
  try {
    await withArea(dim, "simguardiao", { x: X - 24, y: Y - 2, z: Z - 24 }, { x: X + 24, y: Y + 12, z: Z + 24 }, async () => {
      await wait(20);
      caixa(-20, 0, -20, 20, 10, 20, "minecraft:air");
      caixa(-20, -1, -20, 20, -1, 20, "minecraft:stone");
      paredeNorte("minecraft:stone");
      caixa(-13, 0, 13, 13, 5, 13, "minecraft:stone");
      caixa(-13, 0, -12, -13, 5, 12, "minecraft:stone");
      caixa(13, 0, -12, 13, 5, 12, "minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 8 }, "Gelado" + (system.currentTick % 1000), GameMode.Survival);
      const p = (q = s as unknown as Player);
      await wait(20);
      setClass(p, "guerreiro");
      const r = getRT(p);
      p.addEffect("resistance", 20000, { amplifier: 3, showParticles: false });
      const cura = () => health(p)?.resetToMaxValue();
      guaTeste.pausa = true;
      F.length = 0;
      // de noite nascem monstros na plataforma
      const varre = system.runInterval(() => {
        for (const m of dim.getEntities({ families: ["monster"], location: C, maxDistance: 45 })) if (!m.hasTag("fendas_teste") && !m.hasTag("fendas_boss_add")) m.remove();
      }, 2);
      parar = () => system.clearRun(varre);
      const e = spawnMob(dim, "guardiao_gelo", C, { tag: "fendas_teste" })!;
      await wait(45);
      let L = guaTeste.lutas.get(e.id)!;
      check("a luta começa e se apresenta", !!L && F.includes("fase1"), F.join(","));
      const h = () => health(e)!;
      const vida = (f: number) => h().setCurrentValue(h().effectiveMax * f);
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
        await wait(20); // projéteis
      };
      const esquivaSempre = () => system.runInterval(() => void (r.dodgeUntil = system.currentTick + 5), 1);
      /** anda (na velocidade de caminhada) até a faixa segura de cada leva */
      const andaAteSeguro = () => {
        let destino: { x: number; y: number; z: number } | undefined;
        let leva = 0;
        return system.runInterval(() => {
          const A = L.anel;
          if (!A) return;
          if (A.estoura !== leva) {
            leva = A.estoura;
            destino = ateOAnel(distXZ(p.location, A.centro), A.seguro) ? refugio(dim, A.centro, p.location, A.seguro) : undefined;
          }
          if (!destino) return;
          const d = distXZ(p.location, destino);
          if (d < 0.25) return;
          const k = Math.min(1, PASSO / d);
          p.teleport({ x: p.location.x + (destino.x - p.location.x) * k, y: Y, z: p.location.z + (destino.z - p.location.z) * k });
        }, 1);
      };
      const teste = async (nome: string, g: Golpe, d: number, sai?: () => Promise<void>) => {
        await poe(d);
        comeca(L, g, p);
        if (sai) await sai();
        await espera();
        const n = conta("acerto:" + g);
        check(`${g}: ${nome}`, sai ? n === 0 : n > 0, F.slice(0, 12).join(","));
      };
      const vaiPara = (t: number, dx: number, dy: number, dz: number) => async () => {
        await wait(t);
        p.teleport({ x: C.x + dx, y: Y + dy, z: C.z + dz });
      };

      // ---- fase 1 ----
      await teste("acerta quem fica parado perto", "esmaga", 2.8);
      await teste("a onda de cristais alcança longe", "esmaga", 8);
      await teste("andar para o lado evita a onda", "esmaga", 8, vaiPara(16, 3, 0, -8));
      await teste("sair da frente evita a esmagada", "esmaga", 3, vaiPara(16, 4, 0, 0));
      await teste("acerta quem fica parado", "varre", 3);
      await teste("pular evita", "varre", 3, vaiPara(16, 0, 1.2, -3));
      await teste("recuar evita", "varre", 3, vaiPara(12, 0, 0, -7));
      await teste("acerta quem fica parado", "sopro", 5);
      await teste("sair do cone evita", "sopro", 5, vaiPara(16, 5, 0, -2));
      await teste("acerta quem fica parado", "estilhaco", 10);
      await teste("andar para o lado evita", "estilhaco", 10, vaiPara(14, 3.5, 0, -10));
      for (const g of ["esmaga", "varre", "sopro", "estilhaco"] as Golpe[]) {
        const fuga = esquivaSempre();
        await teste("esquivar evita", g, g === "estilhaco" ? 9 : 3, async () => {});
        system.clearRun(fuga);
      }

      // ---- duelo de feixes contra o sopro ----
      const men0 = getData(p).bonus.men;
      getData(p).bonus.men = 40; // a mana de um mago: um guerreiro não sustenta o jato até o fim
      for (const [nome, mana, ganha] of [["mana cheia vence", 1, true], ["quase sem mana perde", 0.3, false]] as const) {
        await poe(5);
        s.lookAtEntity(e);
        await wait(8);
        r.mp = maxMp(getData(p)) * mana;
        ABILITIES.get("jato_glacial")!.cast(p);
        await wait(2);
        comeca(L, "sopro", p);
        for (let i = 0; i < 60 && !conta("duelo"); i++) {
          await wait(1);
          if (i % 7 === 0 || conta("solta:sopro") === 1) {
            const v = p.getViewDirection();
            log("[simguardiao] espera do duelo:", `${i} jato ${sustentando(p)} mana ${r.mp.toFixed(0)} feixe ${dueloTeste.vivos.has(p.id)} olhar ${v.x.toFixed(2)},${v.y.toFixed(2)},${v.z.toFixed(2)} eu z ${(p.location.z - C.z).toFixed(1)} y ${(p.location.y - Y).toFixed(1)} ele z ${(e.location.z - C.z).toFixed(1)} dir ${L.dir.x.toFixed(2)},${L.dir.z.toFixed(2)}`);
            if (conta("solta:sopro")) break;
          }
          if (!conta("duelo")) r.mp = maxMp(getData(p)) * mana; // a espera do golpe não conta
        }
        const n0 = system.currentTick;
        for (let i = 0; i < 160 && !conta("duelo:perdeu") && !conta("duelo:venceu"); i++) (await wait(1), cura());
        await wait(15);
        const certo = ganha ? conta("duelo:perdeu") === 1 && conta("acerto:sopro") === 0 : conta("duelo:venceu") === 1 && conta("acerto:sopro") === 1;
        check(`duelo contra o sopro: ${nome}`, certo, `${system.currentTick - n0} ticks ${F.slice(0, 10).join(",")}`);
        encerraSustentada(p);
        await espera();
        check("depois do duelo a luta segue", !L.golpe && !L.aberto, `${L.golpe} ${L.aberto}`);
      }

      getData(p).bonus.men = men0;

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
      comeca(L, "varre", p);
      await wait(33);
      const naBrecha = await tira();
      check("brecha depois do golpe: +25%", !!normal && Math.abs(naBrecha / normal - 1.25) < 0.08, `${normal.toFixed(2)} > ${naBrecha.toFixed(2)}`);
      await espera();
      await poe(3);
      comeca(L, "esmaga", p);
      await wait(6);
      getMarks(e).stunUntil = system.currentTick + 40;
      await wait(40);
      check("postura quebrada cancela o golpe", conta("acerto:esmaga") === 0 && !L.golpe, F.join(","));
      getMarks(e).stunUntil = 0;

      // ---- fase 2 ----
      await poe(6);
      vida(0.55);
      await wait(50);
      check("fase 2 a 60%", L.fase === 1 && F.includes("fase2"), F.join(","));

      // anel seguro: sempre existe e é alcançável, de qualquer lugar do salão
      const ruins: string[] = [];
      for (let d = 0.5; d <= 11.2; d += 0.7)
        for (let a = 0; a < 6.2; a += 0.8) {
          const pos = { x: C.x + Math.cos(a) * d, y: Y, z: C.z + Math.sin(a) * d };
          for (let antes = -1; antes < ANEIS.length; antes++) {
            const k = escolheSeguro(dim, C, [pos], antes, AVISO_ANEL[2] * 0.2);
            const anda = ateOAnel(d, k);
            if (anda > AVISO_ANEL[2] * PASSO || (anda && !refugio(dim, C, pos, k))) ruins.push(`d${d.toFixed(1)} a${a.toFixed(1)} k${k}`);
          }
        }
      check("sempre há um anel seguro ao alcance de uma caminhada", !ruins.length, ruins.slice(0, 8).join(" "));

      for (const d of [2, 5, 9]) {
        await poe(d);
        comeca(L, "aneis", p);
        await espera();
        check(`anéis: parado a ${d} apanha`, conta("acerto:aneis") > 0, F.join(","));
        for (let n = 0; n < 2; n++) {
          await poe(d);
          L.anel = undefined;
          const anda = andaAteSeguro();
          comeca(L, "aneis", p);
          await espera();
          system.clearRun(anda);
          check(`anéis: andando para o anel seguro, sai ileso (a ${d})`, conta("acerto:aneis") === 0 && F.filter((x) => x.startsWith("estoura:")).length === 3, F.join(","));
        }
      }

      await teste("acerta quem fica na linha", "desliza", 6);
      check("desliza até a parede e fica atordoado 3 s", conta("parede") === 1 && e.location.z > Z - 12.6 && e.location.z < Z - 9, `z ${(e.location.z - Z).toFixed(1)} ${F.join(",")}`);
      await teste("sair da linha evita", "desliza", 6, vaiPara(13, 4, 0, -6));
      await poe(6);
      comeca(L, "desliza", p);
      for (let i = 0; i < 60 && !conta("parede"); i++) await wait(1);
      await wait(20);
      check("atordoado continua aberto", !!L.aberto && L.ocupadoAte - system.currentTick > 25, `${L.ocupadoAte - system.currentTick}`);
      await espera();
      paredeNorte("minecraft:air");
      caixa(-13, -1, -20, 13, -1, -18, "minecraft:air");
      await poe(6);
      comeca(L, "desliza", p);
      await espera();
      check("sem parede: não atordoa e não cai da borda", conta("parede") === 0 && conta("deslize:fim") === 1 && e.location.y > Y - 0.6, `y ${(e.location.y - Y).toFixed(1)} z ${(e.location.z - Z).toFixed(1)}`);
      caixa(-13, -1, -20, 13, -1, -18, "minecraft:stone");
      paredeNorte("minecraft:stone");

      // ---- fase 3 ----
      await poe(6);
      vida(0.25);
      await wait(50);
      check("fase 3 a 30%", L.fase === 2 && F.includes("fase3"), F.join(","));
      await poe(9);
      const rachado = await tira();
      vida(0.25);
      check("couraça rachada: recebe mais dano", rachado > normal * 1.1, `${normal.toFixed(2)} > ${rachado.toFixed(2)}`);

      await poe(2);
      comeca(L, "aneis", p);
      await espera();
      check("fase 3: parado apanha dos anéis", conta("acerto:aneis") > 0, F.join(","));
      for (const d of [2, 8]) {
        await poe(d);
        L.anel = undefined;
        const anda = andaAteSeguro();
        comeca(L, "aneis", p);
        await espera();
        system.clearRun(anda);
        const seguros = F.filter((x) => x.startsWith("anel:"));
        check(`fase 3: quatro anéis em sequência, dá para sair ileso (a ${d})`, conta("acerto:aneis") === 0 && seguros.length === 4, F.join(","));
      }

      await teste("acerta quem fica parado", "pisao", 3);
      await teste("pular cada onda evita", "pisao", 3, async () => {
        let antes = 0;
        for (const t of [19, 41, 63]) {
          await wait(t - antes);
          antes = t;
          p.teleport({ x: p.location.x, y: Y + 1.3, z: p.location.z });
        }
      });
      await teste("sair de perto evita", "pisao", 3, async () => {
        let antes = 0;
        for (const t of [12, 34, 56]) {
          await wait(t - antes);
          antes = t;
          const dz = e.location.z < C.z - 2 ? 7 : -7;
          p.teleport({ x: e.location.x, y: Y, z: e.location.z + dz });
        }
      });
      check("no máximo 16 efeitos vivos", efeitos.maxVivos > 0 && efeitos.maxVivos <= 16, `${efeitos.maxVivos}`);

      // ---- luta solta: variedade ----
      await poe(4);
      guaTeste.pausa = false;
      L.livreEm = L.ocupadoAte = 0;
      const uso: Record<string, number> = {};
      const onde: string[] = [];
      const caca: Record<string, number> = {};
      let deMao = 0; // golpes de corpo dados com o alvo a até 7 blocos; a esmagada também é um deles
      // o golpe é sorteado: numa luta curta pode faltar variedade por azar (ou ele nunca precisar ir atrás de ninguém), então olha até o dobro do tempo
      for (let i = 0; i < 600 && (i < 300 || Object.keys(uso).length < 5 || deMao < 2 || !caca["caca:chegou"]); i++) {
        vida(0.25);
        cura();
        if (i % 25 === 0) p.teleport({ x: C.x + Math.cos(i / 18) * (i % 100 < 50 ? 3 : 9), y: Y, z: C.z + Math.sin(i / 18) * (i % 100 < 50 ? 3 : 9) });
        await wait(4);
        for (const x of F.splice(0))
          if (x.startsWith("caca")) {
            caca[x] = (caca[x] ?? 0) + 1;
            onde.push(`${x}(${(e.location.x - C.x).toFixed(0)},${(e.location.z - C.z).toFixed(0)})`);
          } else if (x.startsWith("usa:")) {
            uso[x.slice(4)] = (uso[x.slice(4)] ?? 0) + 1;
            if (/varre|sopro|pisao|esmaga/.test(x) && distXZ(p.location, e.location) <= 7) deMao++;
            onde.push(`${x.slice(4)}@${distXZ(p.location, e.location).toFixed(0)}(${(e.location.x - C.x).toFixed(0)},${(e.location.z - C.z).toFixed(0)})`);
          }
      }
      log("[simguardiao] luta solta, golpe@distância:", onde.join(" "), `chefe em ${(e.location.x - C.x).toFixed(0)},${(e.location.y - Y).toFixed(0)},${(e.location.z - C.z).toFixed(0)}`);
      check("luta solta: usa golpes variados", Object.keys(uso).length >= 5, JSON.stringify(uso));
      check("luta solta: persegue e chega perto", (caca["caca:chegou"] ?? 0) > 0, JSON.stringify(caca));
      check("luta solta: golpeia de perto", deMao >= 2, `${deMao} de perto; ${JSON.stringify(uso)}`);

      // ---- ninguém de pé: recomeça ----
      guaTeste.pausa = true;
      vida(0.25);
      p.teleport({ x: C.x, y: Y + 60, z: C.z + 60 });
      L.vistoEm = system.currentTick - 190;
      await wait(30);
      check("sem ninguém de pé: recomeça inteiro", !guaTeste.lutas.has(e.id) && h().currentValue === h().effectiveMax, `vida ${h().currentValue}/${h().effectiveMax}`);
      p.teleport({ x: C.x, y: Y, z: C.z - 6 });
      cura();
      await wait(40);
      L = guaTeste.lutas.get(e.id)!;
      check("quem volta pega a fase 1", !!L && L.fase === 0, `${L?.fase}`);
      dealDamage(e, 99999, undefined, "entityAttack");
      await wait(30);
      check("morre e limpa tudo", !living(e) || !e.isValid ? !guaTeste.lutas.has(e.id) : false);
    });
  } catch (x) {
    fails++;
    log("ERRO [simguardiao]", String(x), (x as Error).stack ?? "");
  }
  guaTeste.pausa = false;
  try {
    for (const t of ["fendas_teste", "fendas_boss_add"]) for (const e of dim.getEntities({ tags: [t], location: C, maxDistance: 80 })) e.remove();
    (q as unknown as { disconnect(): void })?.disconnect();
  } catch (x) {
    log("[simguardiao] limpeza falhou", String(x));
  }
  parar();
  log(`===== SIM (guardiao) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simguardiao") void run();
});
