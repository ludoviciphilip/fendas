/** Luta do Capitão Bandido: cada golpe acerta parado, cada saída funciona, o arqueiro sobe e desce. scriptevent fendas:simcapitao */
import { BlockVolume, Entity, GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { Golpe, capTeste, comeca } from "../boss/capitao";
import { getMarks } from "../combat/combat";
import { getRT, setClass } from "../combat/state";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simcapitao]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1300, 220, TEST_ZONE_Z + 500];
  const C = { x: X + 0.5, y: Y, z: Z + 0.5 };
  let q: Player | undefined;
  const F = capTeste.feitos;
  const conta = (s: string) => F.filter((x) => x === s).length;
  const caixa = (x1: number, y1: number, z1: number, x2: number, y2: number, z2: number, b: string) =>
    dim.fillBlocks(new BlockVolume({ x: X + x1, y: Y + y1, z: Z + z1 }, { x: X + x2, y: Y + y2, z: Z + z2 }), b);
  const telhados = (b: string) => {
    for (const [x, z] of [[10, 0], [-10, 0], [0, 10]]) caixa(x - 1, 3, z - 1, x + 1, 3, z + 1, b);
  };
  const vigias = () => dim.getEntities({ tags: ["fendas_boss_add"], location: C, maxDistance: 40 }).filter(living);
  let parar = () => {};
  try {
    await withArea(dim, "simcapitao", { x: X - 20, y: Y - 2, z: Z - 20 }, { x: X + 20, y: Y + 12, z: Z + 20 }, async () => {
      await wait(20);
      caixa(-18, 0, -18, 18, 10, 18, "minecraft:air");
      caixa(-18, -1, -18, 18, -1, 18, "minecraft:stone");
      telhados("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 10 }, "Duelista" + (system.currentTick % 1000), GameMode.Survival);
      const p = (q = s as unknown as Player);
      await wait(20);
      setClass(p, "guerreiro");
      const r = getRT(p);
      p.addEffect("resistance", 20000, { amplifier: 3, showParticles: false });
      const cura = () => health(p)?.resetToMaxValue();
      capTeste.pausa = capTeste.semTiro = true;
      F.length = capTeste.tempos.length = 0;
      // de noite nascem monstros na plataforma: entram no meio do duelo e ferem o Capitão
      const fora = new Map<string, number>();
      const varre = system.runInterval(() => {
        for (const m of dim.getEntities({ families: ["monster"], location: C, maxDistance: 45 }))
          if (!m.hasTag("fendas_teste") && !m.hasTag("fendas_boss_add")) (fora.set(m.typeId, (fora.get(m.typeId) ?? 0) + 1), m.remove());
      }, 2);
      const e = spawnMob(dim, "capitao_bandido", C, { tag: "fendas_teste" })!;
      const feriram: string[] = [];
      const olho = world.afterEvents.entityHurt.subscribe((ev) => {
        if (ev.hurtEntity.id === e.id && ev.damageSource.damagingEntity?.id !== p.id) feriram.push(`${ev.damageSource.damagingEntity?.typeId ?? "?"}/${ev.damageSource.cause} ${ev.damage.toFixed(1)}`);
      });
      parar = () => {
        system.clearRun(varre);
        world.afterEvents.entityHurt.unsubscribe(olho);
        log("[simcapitao] intrusos:", [...fora].map(([k, n]) => `${k} x${n}`).join(", ") || "nenhum", "| feriram o Capitão:", feriram.slice(0, 12).join(", ") || "ninguém");
      };
      await wait(45);
      const L = capTeste.lutas.get(e.id)!;
      check("a luta começa e se apresenta", !!L && F.includes("fase1"), F.join(","));
      const vida = (f: number) => health(e)!.setCurrentValue(health(e)!.effectiveMax * f);
      const poe = async (d: number) => {
        await wait(12);
        e.addEffect("slowness", 4, { amplifier: 9, showParticles: false });
        e.teleport(C, { facingLocation: { x: X + 0.5, y: Y, z: Z - 10 } });
        p.teleport({ x: X + 0.5, y: Y, z: Z + 0.5 - d });
        p.removeEffect("blindness");
        r.dodgeUntil = 0;
        getMarks(e).stunUntil = 0;
        cura();
        await wait(3);
        F.length = 0;
      };
      const espera = async () => {
        for (let i = 0; i < 80 && system.currentTick < L.livreEm; i++) (await wait(3), cura());
        await wait(30); // projéteis
      };
      const esquivaSempre = () => system.runInterval(() => void (r.dodgeUntil = system.currentTick + 5), 1);

      // ---- parado apanha; esquivando, não ----
      const casos: [Golpe, number][] = [["combo", 2.6], ["finta", 3], ["investida", 8], ["punhal", 6], ["aparar", 2.5], ["areia", 3]];
      for (const [g, d] of casos) {
        await poe(d);
        comeca(e, L, g, p);
        await espera();
        check(`${g}: acerta quem fica parado`, conta("acerto:" + g) > 0, F.slice(0, 10).join(","));
        await poe(d);
        const fuga = esquivaSempre();
        comeca(e, L, g, p);
        await espera();
        system.clearRun(fuga);
        r.dodgeUntil = 0;
        check(`${g}: esquivar evita`, conta("acerto:" + g) === 0, F.slice(0, 10).join(","));
      }

      // ---- combo: os três cortes tiram vida, mesmo tão juntos ----
      await poe(2.6);
      comeca(e, L, "combo", p);
      let antes = health(p)!.currentValue;
      let quedas = 0;
      const perdas: string[] = [];
      for (let i = 0; i < 36; i++) {
        await wait(1);
        const v = health(p)!.currentValue;
        if (v < antes - 0.3) (quedas++, perdas.push(`${i}:${antes.toFixed(1)}>${v.toFixed(1)}`));
        antes = v;
      }
      check("combo: três cortes, três perdas de vida", quedas === 3 && conta("acerto:combo") === 3, `${quedas} quedas ${perdas.join(" ")}; ${F.join(",")}`);
      await espera();
      for (const [nome, lado] of [["para as costas", { x: 0, z: 2.5 }], ["recuar", { x: 0, z: -7 }]] as const) {
        await poe(2.6);
        comeca(e, L, "combo", p);
        await wait(8); // a direção já travou
        p.teleport({ x: X + 0.5 + lado.x, y: Y, z: Z + 0.5 + lado.z });
        await wait(5);
        check(`combo: ${nome} evita o primeiro corte`, conta("acerto:combo") === 0, F.join(","));
        await espera();
      }

      // ---- finta: quem esquiva cedo apanha; quem espera o brilho escapa ----
      const pausas = new Set<string>();
      for (let n = 0; n < 4; n++) {
        await poe(3);
        comeca(e, L, "finta", p);
        await wait(9);
        r.dodgeUntil = system.currentTick + 8; // no tempo do primeiro corte do combo
        await espera();
        check("finta: esquivar no tempo do combo não salva", conta("acerto:finta") === 1, `${F.join(",")}; a ${Math.hypot(p.location.x - e.location.x, p.location.z - e.location.z).toFixed(1)}, lado ${(p.location.x - e.location.x).toFixed(1)}`);
        F.filter((x) => x.startsWith("pausa:")).forEach((x) => pausas.add(x));
        await poe(3);
        comeca(e, L, "finta", p);
        for (let i = 0; i < 40 && !conta("brilho"); i++) await wait(1);
        await wait(2); // reação
        r.dodgeUntil = system.currentTick + 8;
        await espera();
        check("finta: esquivar depois do brilho escapa", conta("acerto:finta") === 0, F.join(","));
        F.filter((x) => x.startsWith("pausa:")).forEach((x) => pausas.add(x));
      }
      check("finta: a pausa é irregular e fica entre 6 e 14", pausas.size > 1 && [...pausas].every((x) => +x.slice(6) >= 6 && +x.slice(6) <= 14), [...pausas].join(" "));
      for (const g of ["finta", "investida", "punhal"] as Golpe[]) {
        const d = g === "finta" ? 3.5 : 8;
        await poe(d);
        comeca(e, L, g, p);
        for (let i = 0; i < 60 && !(g === "finta" ? conta("brilho") : g === "investida" ? conta("investida") : system.currentTick > L.ocupadoAte - 9); i++) await wait(1);
        if (g === "punhal") await wait(1);
        p.teleport({ x: X + 4.5, y: Y, z: Z + 0.5 - d });
        await espera();
        check(`${g}: sair para o lado evita`, conta("acerto:" + g) === 0, F.join(","));
      }

      // ---- areia: só quem está na frente, e por pouco tempo ----
      await poe(3);
      comeca(e, L, "areia", p);
      await wait(17);
      const cego = p.getEffect("blindness")?.duration ?? 0;
      check("areia: cega quem está na frente, por até 1,5 s", cego > 0 && cego <= 30, `${cego} ticks`);
      await wait(34);
      check("areia: a visão volta", !p.getEffect("blindness"));
      await espera();
      for (const [nome, dx, dz] of [["atrás", 0, 3], ["ao lado", 4, 0], ["longe", 0, -8]] as const) {
        await poe(3);
        comeca(e, L, "areia", p);
        await wait(11); // travou
        p.teleport({ x: X + 0.5 + dx, y: Y, z: Z + 0.5 + dz });
        await wait(8);
        check(`areia: ${nome} não pega`, !p.getEffect("blindness") && conta("acerto:areia") === 0, F.join(","));
        await espera();
      }

      // ---- parede e borda ----
      caixa(-3, 0, -2, 3, 3, -2, "minecraft:stone");
      await poe(3);
      p.teleport({ x: X + 0.5, y: Y, z: Z - 2.7 });
      await wait(2);
      for (const g of ["combo", "finta"] as Golpe[]) {
        comeca(e, L, g, p);
        await espera();
        check(`${g}: não atravessa parede`, conta("acerto:" + g) === 0, F.join(","));
        F.length = 0;
        e.teleport(C);
      }
      comeca(e, L, "investida", p);
      let fundo = 99;
      for (let i = 0; i < 28; i++) {
        await wait(1);
        if (Math.abs(e.location.x - X) < 3.4) fundo = Math.min(fundo, e.location.z - Z); // depois ele pode dar a volta andando
      }
      check("investida: para na parede", fundo > -1.1 && e.location.y < Y + 1.5, `z ${fundo.toFixed(2)}`);
      await espera();
      caixa(-3, 0, -2, 3, 3, -2, "minecraft:air");
      await poe(3);
      e.teleport({ x: X + 0.5, y: Y, z: Z - 16.5 }, { facingLocation: { x: X + 0.5, y: Y, z: Z - 20 } });
      p.teleport({ x: X + 0.5, y: Y, z: Z - 17.6 });
      await wait(3);
      for (const g of ["investida", "combo"] as Golpe[]) {
        comeca(e, L, g, p);
        await espera();
        check(`${g}: não cai da borda`, e.location.y > Y - 0.6 && e.location.z > Z - 18.3, `y ${(e.location.y - Y).toFixed(1)}, z ${(e.location.z - Z).toFixed(1)}`);
      }

      // ---- brecha e postura ----
      await poe(10);
      const tira = async () => {
        const h0 = health(e)!.currentValue;
        dealDamage(e, 10, p, "magic", "arcano");
        await wait(1);
        const v = h0 - health(e)!.currentValue;
        health(e)!.resetToMaxValue();
        return v;
      };
      const normal = await tira();
      await wait(30);
      comeca(e, L, "investida", p);
      await wait(34);
      const naBrecha = await tira();
      check("brecha depois do golpe: +25%", Math.abs(naBrecha / normal - 1.25) < 0.08, `${normal.toFixed(2)} > ${naBrecha.toFixed(2)}`);
      await espera();
      await poe(2.6);
      comeca(e, L, "combo", p);
      await wait(4);
      getMarks(e).stunUntil = system.currentTick + 40;
      await wait(32);
      check("postura quebrada cancela o golpe", conta("acerto:combo") === 0, F.join(","));
      getMarks(e).stunUntil = 0;

      // ---- aparar quem bate sem parar ----
      await poe(2.5);
      capTeste.semSorte = true;
      capTeste.pausa = false;
      L.recarga.aparar = 0;
      L.ocupadoAte = 0;
      L.livreEm = system.currentTick + 2000;
      const viu: string[] = [];
      for (let i = 0; i < 3; i++) {
        const foi = dealDamage(e, 6, p, "magic");
        await wait(2);
        viu.push(`${foi}/${L.seguidos}/${system.currentTick - L.levouEm}`);
        await wait(9);
      }
      await wait(20);
      log("[simcapitao] aparar:", viu.join(" "), "distância", Math.hypot(p.location.x - e.location.x, p.location.z - e.location.z).toFixed(1), "ocupado", L.ocupadoAte - system.currentTick, "aberto", L.aberto);
      check("aparar: três golpes seguidos e ele empurra", conta("usa:aparar") === 1 && conta("acerto:aparar") === 1, F.join(","));
      capTeste.semSorte = false;
      capTeste.pausa = true;
      L.livreEm = 0;
      health(e)!.resetToMaxValue();

      // ---- fase 2: o arqueiro sobe ----
      await poe(6);
      vida(0.5);
      await wait(52);
      let A = L.arq;
      check("fase 2 a 55%: assobia e o arqueiro aparece", L.fase === 1 && F.includes("fase2") && !!A && vigias().length === 1, F.join(","));
      check("arqueiro num ponto alto, com nome e marca", !!A && A.alto && A.e.location.y >= Y + 3 && A.e.nameTag.includes("Vigia") && A.e.hasTag("fendas_boss_add"), A ? `y +${(A.e.location.y - Y).toFixed(1)}, ${L.postos.length} postos` : "");

      capTeste.semTiro = false;
      cura();
      F.length = 0;
      const de = { ...A!.posto };
      capTeste.fala = true;
      const trilha: string[] = [];
      const doeu = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === p.id && trilha.push(`FERIDO por ${ev.damageSource.damagingEntity?.typeId ?? "?"}/${ev.damageSource.cause} ${ev.damage.toFixed(1)}`)));
      const passos = system.runInterval(() => trilha.push(`${(p.location.x - X).toFixed(1)},${(p.location.y - Y).toFixed(1)},${(p.location.z - Z).toFixed(1)} cap ${distXZ(p.location, e.location).toFixed(1)}`), 6);
      for (let i = 0; i < 60 && !conta("arqueiro mudou"); i++) (await wait(4), cura());
      await wait(16);
      capTeste.fala = false;
      system.clearRun(passos);
      world.afterEvents.entityHurt.unsubscribe(doeu);
      log("[voo] parado?", trilha.join(" | "));
      check("o ataque nativo dele não empurra", !trilha.some((x) => x.includes("capitao_bandido") && x.endsWith(" 0.0")), trilha.filter((x) => x.startsWith("FERIDO")).join(" | "));
      check("flecha: fere quem fica parado", conta("acerto:flecha") > 0, F.join(","));
      check("muda de telhado depois de dois tiros", conta("flecha") === 2 && conta("arqueiro mudou") === 1 && distXZ(A!.e.location, de) > 3 && A!.e.location.y >= Y + 3, F.join(","));
      F.length = 0;
      const anda = esquivaSempre();
      await wait(90);
      system.clearRun(anda);
      r.dodgeUntil = 0;
      check("flecha: esquivar evita", conta("flecha") >= 1 && conta("acerto:flecha") === 0, F.join(","));

      capTeste.semTiro = true;
      await wait(60);
      F.length = 0;
      A = L.arq!;
      A.movidoEm = 0;
      const antesDe = { ...A.posto };
      p.teleport({ x: A.posto.x, y: A.posto.y, z: A.posto.z + 1.2 });
      await wait(20);
      check("muda de telhado quando alguém chega perto", conta("arqueiro mudou") === 1 && distXZ(A.e.location, antesDe) > 3, F.join(","));

      // ---- desce no prazo ----
      p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
      A.nasceu = system.currentTick - 390;
      F.length = 0;
      await wait(40);
      check("depois de 20 s no alto, salta para o chão", conta("arqueiro desceu") === 1 && !A.alto && A.e.location.y < Y + 1.5, `y +${(A.e.location.y - Y).toFixed(1)}`);
      p.teleport({ x: A.e.location.x, y: Y, z: A.e.location.z + 1.2 });
      F.length = 0;
      await wait(40);
      check("no chão ele não foge mais", conta("arqueiro mudou") === 0 && distXZ(p.location, A.e.location) < 3, F.join(","));

      // ---- derrubar abala; chama só mais uma vez, depois de 25 s ----
      p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
      F.length = 0;
      dealDamage(A.e, 9999, p, "magic");
      await wait(10);
      check("derrubar o arqueiro abre uma brecha longa", !!L.aberto && L.ocupadoAte - system.currentTick > 40, F.join(","));
      check("só chama outro depois de 25 s", L.chamarEm - system.currentTick > 470 && !L.arq, `${L.chamarEm - system.currentTick}`);
      await wait(60);
      L.recarga = { investida: 1e9, punhal: 1e9, areia: 1e9 };
      L.chamarEm = 0;
      L.livreEm = 0;
      capTeste.pausa = false;
      for (let i = 0; i < 40 && !L.arq; i++) (await wait(4), cura());
      check("chama um segundo arqueiro", !!L.arq && L.chamadas === 2, F.join(","));
      if (L.arq) dealDamage(L.arq.e, 9999, p, "magic");
      await wait(12);
      F.length = 0;
      L.chamarEm = 0;
      for (let i = 0; i < 50; i++) (await wait(4), cura(), vida(0.5));
      check("e nunca um terceiro", !L.arq && conta("usa:assobio") === 0 && !vigias().length, F.join(","));

      // ---- sequência desesperada: uma vez só ----
      capTeste.pausa = true;
      await wait(60);
      await poe(3);
      vida(0.15);
      capTeste.pausa = false;
      L.livreEm = L.ocupadoAte = 0;
      for (let i = 0; i < 150; i++) (await wait(3), cura(), vida(0.15));
      check("abaixo de 20%: sequência desesperada uma vez só", conta("usa:desespero") === 1 && L.desespero, F.filter((x) => x.startsWith("usa:")).join(","));
      check("a sequência emenda combo, finta e investida", conta("investida") >= 1 && conta("brilho") >= 1 && F.some((x) => x.startsWith("pausa:")));

      // ---- luta solta: variedade; areia espaçada e longe das flechas ----
      L.arq = undefined;
      L.chamadas = 0;
      L.chamarEm = 0;
      L.recarga = {};
      capTeste.semTiro = false;
      F.length = capTeste.tempos.length = 0;
      const uso: Record<string, number> = {};
      let acertos = 0;
      for (let i = 0; i < 450; i++) {
        vida(0.45);
        cura();
        const a = i / 18;
        const raio = i % 100 < 50 ? 3 : 9;
        if (i % 25 === 0) p.teleport({ x: X + 0.5 + Math.cos(a) * raio, y: Y, z: Z + 0.5 + Math.sin(a) * raio });
        await wait(4);
        for (const x of F.splice(0)) x.startsWith("usa:") ? (uso[x.slice(4)] = (uso[x.slice(4)] ?? 0) + 1) : x.startsWith("acerto") && acertos++;
      }
      check("luta solta: usa golpes variados", Object.keys(uso).length >= 4, `${JSON.stringify(uso)}, ${acertos} acertos em 90 s`);
      const T = capTeste.tempos;
      const areias = T.filter((x) => x[0] === "areia").map((x) => x[1]);
      check("areia: no máximo uma a cada 12 s", areias.every((t, i) => !i || t - areias[i - 1] >= 240), areias.join(","));
      const juntos = areias.filter((t) => T.some(([n, f]) => n === "flecha" && f >= t - 6 && f <= t + 30));
      check("areia e flecha nunca chegam juntas", !juntos.length, `${areias.length} areias, ${T.length - areias.length} flechas`);

      // ---- todos caídos: recomeça ----
      if (!L.arq) L.chamadas = 0;
      capTeste.pausa = false;
      L.chamarEm = 0;
      L.livreEm = L.ocupadoAte = 0;
      p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
      for (let i = 0; i < 60 && !vigias().length; i++) (await wait(4), cura(), vida(0.45));
      const havia = vigias().length;
      vida(0.45);
      p.teleport({ x: X + 0.5, y: Y + 60, z: Z + 60 });
      L.vistoEm = system.currentTick - 190;
      await wait(30);
      check("sem ninguém de pé: volta inteiro e o arqueiro some", havia === 1 && !capTeste.lutas.has(e.id) && health(e)!.currentValue === health(e)!.effectiveMax && !vigias().length, `${havia} vigia, vida ${health(e)!.currentValue}`);

      // ---- sem telhado: o arqueiro fica no chão, longe; morre o chefe e tudo some ----
      telhados("minecraft:air");
      capTeste.semTiro = true;
      e.teleport(C);
      p.teleport({ x: X + 0.5, y: Y, z: Z - 5 });
      cura();
      F.length = 0;
      await wait(30);
      const L2 = capTeste.lutas.get(e.id)!;
      vida(0.5);
      await wait(52);
      const B = L2?.arq;
      check("sem ponto alto, o arqueiro fica no chão e longe", !!B && !B.alto && B.e.location.y < Y + 1.5 && distXZ(B.e.location, p.location) >= 7, B ? `${distXZ(B.e.location, p.location).toFixed(1)} blocos` : F.join(","));
      dealDamage(e, 99999, undefined, "entityAttack");
      await wait(30);
      check("morre e limpa tudo", !capTeste.lutas.has(e.id) && !vigias().length);
    });
  } catch (x) {
    fails++;
    log("ERRO [simcapitao]", String(x), (x as Error).stack ?? "");
  }
  capTeste.pausa = capTeste.semTiro = capTeste.semSorte = false;
  try {
    for (const t of ["fendas_teste", "fendas_boss_add"]) for (const e of dim.getEntities({ tags: [t], location: C, maxDistance: 80 })) e.remove();
    (q as unknown as { disconnect(): void })?.disconnect();
  } catch {}
  parar();
  log(`===== SIM (capitao) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcapitao") void run();
});
