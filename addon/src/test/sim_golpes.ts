/** Espada longa: golpe correndo, depois da esquiva, carregado, alcance e parede. scriptevent fendas:simgolpes */
import { acertou } from "../combat/peso";
import { EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { actNow, lastAct } from "../combat/anim";
import { CARGA, TIPOS, agendaImpacto, gastoDe, impactoDe, mao, naFrente } from "../combat/golpes";
import { FOLEGO, exhausted, getRT, maxSt, semFolego, setClass } from "../combat/state";
import { danoReal, tryDodge } from "../combat/combat";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simgolpes]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 500, 220, TEST_ZONE_Z + 500];
  let p: Player | undefined;
  try {
    await withArea(dim, "simgolpes", { x: X - 10, y: Y - 2, z: Z - 10 }, { x: X + 10, y: Y + 4, z: Z + 10 }, async () => {
      await wait(20);
      const piso = (id: string) => {
        for (let x = -8; x <= 8; x++) for (let z = -8; z <= 8; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType(id);
      };
      piso("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 3.5 }, "Andarilho" + (system.currentTick % 1000), GameMode.Survival);
      p = s as unknown as Player;
      const q = p;
      await wait(20);
      setClass(q, "paladino");
      const r = getRT(q);
      let armadura = "";
      let arma = "minecraft:iron_sword";
      const novo = async (dist: number, dx = 0) => {
        const e = spawnMob(dim, "sentinela", { x: X + 0.5 + dx, y: Y, z: Z - 3.5 + dist }, { tag: "fendas_teste" })!;
        e.addEffect("slowness", 2000, { amplifier: 10 });
        // alguns nascem com armadura sorteada, e aí o dano não dá para comparar
        if (armadura) e.addTag("com_armadura"); // este é vestido de propósito (sem_armadura.ts)
        for (const [k, v] of [["head", "helmet"], ["chest", "chestplate"], ["legs", "leggings"], ["feet", "boots"]]) e.runCommand(`replaceitem entity @s slot.armor.${k} 0 ${armadura ? `${armadura}_${v}` : "air"}`);
        e.addEffect("weakness", 2000, { amplifier: 10 });
        return e;
      };
      /** posiciona os dois, prepara e clica no vazio; devolve o dano do alvo */
      const golpe = async (dist: number, prepara: () => Promise<void> | void, espera = 14) => {
        const e = await novo(dist);
        q.teleport({ x: X + 0.5, y: Y, z: Z - 3.5 });
        q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack(arma, 1));
        await wait(14);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 6 });
        r.st = maxSt(getData(q));
        Object.assign(r, { dodgeStartTick: -9999, correuEm: -9999, carga: 0, comboStep: 0, exhaustedUntil: 0, weakUntil: 0, livreEm: 0, fila: undefined });
        await wait(3);
        await prepara();
        const h0 = health(e)?.currentValue ?? 0;
        const n0 = r.golpe;
        const ordem: string[] = [];
        const o1 = world.beforeEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && ordem.push(`dano@${system.currentTick - t0}${r.doMod ? " do mod" : ""}`)));
        const o2 = world.afterEvents.playerSwingStart.subscribe((ev) => void (ev.player.id === q.id && ordem.push(`clique@${system.currentTick - t0}`)));
        let bateu = -1;
        const o3 = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && bateu < 0 && (bateu = system.currentTick - t0)));
        const t0 = system.currentTick;
        s.attack();
        await wait(espera);
        world.beforeEvents.entityHurt.unsubscribe(o1);
        world.afterEvents.entityHurt.unsubscribe(o3);
        const gasto = gastoDe(mao(q));
        world.afterEvents.playerSwingStart.unsubscribe(o2);
        const dano = h0 - (e.isValid ? (health(e)?.currentValue ?? 0) : 0);
        const act = lastAct.get(q.id) ?? "";
        s.isSneaking = false;
        if (e.isValid) e.remove();
        await wait(8);
        return { dano, act, saiu: r.golpe > n0, vezes: r.golpe - n0, bateu, gasto, ordem: ordem.join(", ") };
      };
      const leve = await golpe(3.7, () => {});
      // ---- os atributos mudam o dano de verdade? ----
      {
        const da = getData(q);
        const antes = { ...da.attr };
        for (const [w, k] of [["minecraft:iron_sword", "for"], ["minecraft:iron_axe", "for"], ["fendas:adaga_ferro", "des"], ["fendas:maca_ferro", "for"], ["fendas:celeste_sword", "des"], ["fendas:katana_ferro", "des"], ["fendas:espadona_ferro", "for"]] as [string, "for" | "des"][]) {
          arma = w;
          const v: number[] = [];
          const tela: number[] = [];
          const via: string[] = [];
          for (const n of [3, 10, 20, 40]) {
            da.attr[k] = n;
            tela.push(danoReal(q, new ItemStack(w, 1)) ?? 0);
            const g = await golpe(2.6, () => void (r.comboStep = 0), 20);
            v.push(g.dano);
            via.push(g.ordem);
          }
          Object.assign(da.attr, antes);
          const [gt, gv] = [tela[2] / tela[0], v[2] / v[0]];
          check(`a tela cresce como o golpe: ${w}`, Math.abs(gt - gv) < 0.06, `tela ${tela.map((x) => x.toFixed(1)).join(" ")}; de 3 a 20: tela x${gt.toFixed(2)}, golpe x${gv.toFixed(2)}`);
          log("[simgolpes] ATRIBUTO", w, k, "3/10/20/40:", v.map((x) => x.toFixed(2)).join(" "), "|", via.join(" / "));
          check(`atributo aumenta o dano: ${w}`, v[0] > 0 && v[1] > v[0] && v[2] > v[1] && v[3] > v[2], v.map((x) => x.toFixed(2)).join(" "));
        }
        arma = "minecraft:iron_sword";
      }
      // ---- peso (0.13.11) ----
      {
        const e = await novo(2.4);
        q.teleport({ x: X + 0.5, y: Y, z: Z - 3.5 });
        q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
        await wait(20);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 6 });
        r.st = maxSt(getData(q));
        Object.assign(r, { dodgeStartTick: -9999, correuEm: -9999, carga: 0, comboStep: 0, livreEm: 0, fila: undefined });
        await wait(3);
        const z0 = e.location.z, n0 = r.golpe, t0 = system.currentTick;
        const hist: string[] = [], anda: number[] = [];
        const golpes: number[] = [];
        let visto = n0;
        for (let i = 0; i < 40; i++) {
          if (i < 30 && i % 3 === 0) s.attack(); // clica bem mais rápido que a arma
          await wait(1);
          if (r.golpe !== visto) golpes.push(system.currentTick - t0), (visto = r.golpe);
          const a = actNow.get(q.id)?.name ?? "";
          if (hist[hist.length - 1] !== a) hist.push(a);
          if (e.isValid) anda.push(+(e.location.z - z0).toFixed(2));
        }
        const gaps = golpes.slice(1).map((x, i) => x - golpes[i]);
        check("clicar rápido não corta o golpe no meio", golpes.length >= 3 && Math.min(...gaps) >= 9, `golpes em ${golpes.join(",")}`);
        check("ao acertar, troca para o golpe parado no corpo", hist.includes("s_c1_hit") && hist.includes("s_c2_hit"), hist.join(" > "));
        const h1 = golpes[0] + 6;
        check("o inimigo trava no acerto e depois é empurrado", Math.abs(anda[h1] ?? 9) < 0.12 && Math.max(...anda) > 0.25, anda.filter((_, i) => i % 2 === 0).join(" "));
        if (e.isValid) e.remove();
        await wait(20);
        // empurrão de cada golpe, do impacto até parar (0.16.1)
        const longe: string[] = [];
        let certo = true;
        for (const [act, min, max] of [["s_c1", 0.7, 1.9], ["d_c1", 0.6, 1.8], ["s_fin", 1.3, 3.6], ["s_heavy", 1.5, 4], ["gs_heavy", 1.7, 4.6], ["m_fin", 1.5, 4.2]] as [string, number, number][]) {
          const a = await novo(2.4);
          await wait(5);
          const de = { ...a.location };
          acertou(q, a, act);
          await wait(26);
          const d = Math.hypot(a.location.x - de.x, a.location.z - de.z);
          longe.push(`${act}=${d.toFixed(2)}`);
          certo &&= d >= min && d <= max;
          a.remove();
          await wait(2);
        }
        check("toda arma empurra: pouco no comum, bem mais no forte", certo, longe.join(" "));
      }
      const vazio = r.golpe;
      s.attack();
      await wait(14);
      check("no vazio, não há parada", r.golpe > vazio && !(actNow.get(q.id)?.name ?? "").endsWith("_hit"), actNow.get(q.id)?.name);
      await wait(10);
      check("clique no vazio gera golpe", leve.saiu, JSON.stringify(leve));
      check("leve alcança 3,7", leve.act === "s_c1" && leve.dano > 0, JSON.stringify(leve));
      const longe = await golpe(5.6, () => {});
      check("leve não alcança 5,6", longe.dano === 0, JSON.stringify(longe));
      const corre = await golpe(4.4, () => void (r.correuEm = system.currentTick));
      check("correndo: animação e alcance", corre.act === "s_run" && corre.dano > leve.dano, JSON.stringify(corre));
      const contra = await golpe(3.4, () => void (r.dodgeStartTick = system.currentTick - 9));
      check("depois da esquiva", contra.act === "s_dodge" && contra.dano > leve.dano, JSON.stringify(contra));
      const carga = await golpe(4.2, async () => {
        r.lastCombat = system.currentTick;
        s.isSneaking = true;
        await wait(CARGA + 4);
      }, 16);
      check("carregado", carga.act === "s_charged" && carga.dano > corre.dano, JSON.stringify(carga));
      const curto = await golpe(3, async () => {
        r.lastCombat = system.currentTick;
        s.isSneaking = true;
        await wait(4);
      });
      check("agachar pouco dá o pesado comum, com mais dano que o leve", curto.act === "s_heavy" && curto.dano > leve.dano, JSON.stringify(curto));

      // ---- machado (0.13.17) ----
      arma = "minecraft:iron_axe";
      const mL = await golpe(3.4, () => {}, 20);
      const mR = await golpe(4, () => void (r.correuEm = system.currentTick), 20);
      const mE = await golpe(3.2, () => void (r.dodgeStartTick = system.currentTick - 9), 20);
      const mC = await golpe(3.8, async () => {
        r.lastCombat = system.currentTick;
        s.isSneaking = true;
        await wait(CARGA + 4);
      }, 24);
      const M = [mL, mR, mE, mC];
      check("machado: golpes próprios", M.map((g) => g.act).join() === "a_c1,a_run,a_dodge,a_charged", M.map((g) => `${g.act} ${g.dano.toFixed(1)}`).join(" | "));
      check("machado: todos acertam, e o carregado é o mais forte", M.every((g) => g.dano > 0 && g.vezes === 1) && mC.dano > mR.dano && mR.dano > mL.dano);
      check("machado: bate mais que a espada", mL.dano > leve.dano * 1.15, `${mL.dano.toFixed(1)} contra ${leve.dano.toFixed(1)}`);
      check("machado: o dano sai quando a lâmina passa", M.every((g) => g.bateu === impactoDe(g.act)), M.map((g) => `${g.bateu}/${impactoDe(g.act)}`).join(" "));
      {
        const e = await novo(2.4);
        q.teleport({ x: X + 0.5, y: Y, z: Z - 3.5 });
        await wait(14);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 6 });
        r.st = maxSt(getData(q));
        Object.assign(r, { comboStep: 0, livreEm: 0, fila: undefined, carga: 0 });
        const seq: string[] = [];
        for (let i = 0; i < 60; i++) {
          if (i % 4 === 0 && i < 44) s.attack();
          await wait(1);
          const a = (actNow.get(q.id)?.name ?? "").replace("_hit", "");
          if (a && seq[seq.length - 1] !== a) seq.push(a);
        }
        check("machado: a sequência chega ao giro", seq.join().includes("a_c1,a_c2,a_fin"), seq.join(" > "));
        if (e.isValid) e.remove();
        await wait(30);
      }
      // ---- adaga e alabarda (0.13.19) ----
      const tipos: [string, string, number, number][] = [
        ["fendas:adaga_ferro", "d", 2.6, 3.6],
        ["fendas:alabarda_ferro", "h", 4.6, 5.8],
        ["minecraft:iron_spear", "sp", 4.2, 5.4],
        ["fendas:maca_ferro", "m", 3, 4.1],
        ["fendas:gale_spear", "sp", 4.2, 5.4],
        ["fendas:dawn_mace", "m", 3, 4.1],
        ["fendas:katana_ferro", "k", 3.5, 4.7],
        ["fendas:noctambula", "k", 3.5, 4.7],
        ["minecraft:trident", "tr", 3.9, 5.1],
        ["fendas:espadona_ferro", "gs", 4.1, 5.4],
        ["fendas:epitafio", "gs", 4.1, 5.4],
        ["fendas:sol_morto", "gs", 4.1, 5.4],
        ["fendas:rosa_negra", "s", 3.3, 4.7],
        ["fendas:goela_fornalha", "a", 3.1, 4.5],
        ["fendas:runic_axe", "a", 3.1, 4.5],
        ["fendas:estilhaco", "d", 2.6, 3.6],
        ["fendas:ceifa_inverno", "fc", 3.7, 5.3],
        ["fendas:punho_colosso", "m", 3, 4.1],
        ["fendas:espinha_dragao", "sp", 4.2, 5.4],
        ["fendas:coral_abissal", "tr", 3.9, 5.1],
        ["fendas:espada_curta_ferro", "ss", 2.9, 3.9],
        ["fendas:machadinha_ferro", "hx", 2.8, 3.8],
        ["fendas:luvas_ferro", "gl", 2.4, 3.7],
        ["fendas:rei_partido", "ss", 2.9, 3.9],
        ["fendas:asa_corvo", "hx", 2.8, 3.8],
        ["fendas:luvas_pistao", "gl", 2.4, 3.7],
      ];
      const dl: number[] = [];
      for (const [w, pf, perto, fora] of tipos) {
        arma = w;
        const T = [
          await golpe(perto, () => {}, 20),
          await golpe(perto, () => void (r.correuEm = system.currentTick), 20),
          await golpe(perto, () => void (r.dodgeStartTick = system.currentTick - 9), 20),
          await golpe(perto, async () => {
            r.lastCombat = system.currentTick;
            s.isSneaking = true;
            await wait(CARGA + 4);
          }, 30),
        ];
        dl.push(T[0].dano);
        check(`${w}: golpes próprios`, T.map((g) => g.act).join() === ["c1", "run", "dodge", "charged"].map((x) => `${pf}_${x}`).join(), T.map((g) => `${g.act} ${g.dano.toFixed(1)}`).join(" | "));
        check(`${w}: todos acertam uma vez`, T.every((g) => g.dano > 0 && g.vezes === 1));
        check(`${w}: o dano sai com a lâmina`, T.every((g) => g.bateu === impactoDe(g.act)), T.map((g) => `${g.bateu}/${impactoDe(g.act)}`).join(" "));
        const nada = await golpe(fora, () => {}, 20);
        check(`${w}: não alcança ${fora}`, nada.dano === 0, nada.dano.toFixed(1));
      }
      log("[simgolpes] leves: adaga, alabarda, lança, maça, ventos, aurora", dl.map((x) => x.toFixed(1)).join(" "));
      check("katana: leve perto da espada, e a Noctâmbula acima da comum", Math.abs(dl[6] - leve.dano) < 1.2 && dl[7] > dl[6], `${dl[6].toFixed(1)} e ${dl[7].toFixed(1)}, espada ${leve.dano.toFixed(1)}`);
      check("espadona: a que mais bate, e as especiais acima da comum", dl[9] > dl[3] * 1.3 && dl[9] > leve.dano * 1.7 && dl[10] > dl[9] && dl[11] > dl[9], `${dl[9].toFixed(1)}, ${dl[10].toFixed(1)}, ${dl[11].toFixed(1)}; maça ${dl[3].toFixed(1)}`);
      check("lança perto da espada, maça acima do machado", Math.abs(dl[2] - leve.dano) < 1 && dl[3] > leve.dano * 1.15, `${dl[2].toFixed(1)} e ${dl[3].toFixed(1)}`);
      check("adaga < espada < alabarda no leve", dl[0] < leve.dano && dl[1] > leve.dano, `${dl[0].toFixed(1)} / ${leve.dano.toFixed(1)} / ${dl[1].toFixed(1)}`);
      const de = (w: string) => dl[tipos.findIndex((x) => x[0] === w)];
      const novas = ["espada_curta_ferro", "machadinha_ferro", "luvas_ferro", "rei_partido", "asa_corvo", "luvas_pistao"].map((w) => de("fendas:" + w));
      check("armas leves novas: abaixo da espada, e as especiais acima das comuns", novas.slice(0, 3).every((v) => v < leve.dano) && [0, 1, 2].every((i) => novas[i + 3] > novas[i]), `${novas.map((v) => v.toFixed(1)).join(" ")}; espada ${leve.dano.toFixed(1)}`);
      const cortes: string[] = [];
      for (const w of ["minecraft:iron_sword", "fendas:celeste_sword", "fendas:runic_axe", "fendas:gale_spear", "fendas:dawn_mace", "fendas:noctambula", "fendas:epitafio", "fendas:sol_morto", "fendas:rosa_negra", "fendas:goela_fornalha", "fendas:estilhaco", "fendas:ceifa_inverno", "fendas:punho_colosso", "fendas:espinha_dragao", "fendas:coral_abissal"]) {
        const visto = new Set<string>();
        const olho = world.afterEvents.entitySpawn.subscribe((ev) => {
          try {
            if (ev.entity.typeId.startsWith("fendas:vfx_")) visto.add(ev.entity.typeId.slice(11));
          } catch {}
        });
        arma = w;
        await golpe(3, () => {}, 20);
        const leves = [...visto].join("+");
        visto.clear();
        await golpe(3, async () => {
          r.lastCombat = system.currentTick;
          s.isSneaking = true;
          await wait(CARGA + 4);
        }, 30);
        world.afterEvents.entitySpawn.unsubscribe(olho);
        cortes.push(`${w.split(":")[1]}: ${leves || "-"} / ${[...visto].join("+") || "-"}`);
        check(`cortes de ${w}`, w.startsWith("fendas:") ? !!leves && visto.size > 1 : !leves, cortes[cortes.length - 1]);
      }
      arma = "fendas:runic_axe";
      const rL = await golpe(3.4, () => {}, 20);
      check("rúnico: de longe, vale o dano dele", rL.dano > mL.dano * 1.1, `${rL.dano.toFixed(1)} contra ${mL.dano.toFixed(1)}`);
      for (const w of ["fendas:runic_axe", "fendas:celeste_sword"]) {
        arma = w;
        const g = await golpe(3.2, async () => {
          r.lastCombat = system.currentTick;
          s.isSneaking = true;
          await wait(CARGA + 4);
        }, 24);
        check(`carregado com ${w}`, g.act.endsWith("_charged") && g.dano > 0, g.dano.toFixed(1));
      }
      arma = "minecraft:iron_sword";
      // ---- fôlego (0.13.13) ----
      const ultimo = await golpe(3.7, () => void (r.st = 5));
      check("o último golpe sai com força, mesmo sem stamina para ele", Math.abs(ultimo.dano - leve.dano) < 0.2 && exhausted(q), JSON.stringify(ultimo));
      for (let i = 0; i < 40 && !semFolego(q); i++) await wait(1);
      check("depois do golpe, para para respirar", semFolego(q) && actNow.get(q.id)?.name === "folego" && !!q.getEffect("slowness"), actNow.get(q.id)?.name);
      const ofega = await novo(2.4);
      const vidaO = health(ofega)?.currentValue ?? 0, golpesO = r.golpe, esquivaO = r.dodgeStartTick;
      s.attack();
      tryDodge(q);
      await wait(10);
      check("sem fôlego não ataca nem esquiva", r.golpe === golpesO && r.dodgeStartTick === esquivaO && (health(ofega)?.currentValue ?? 0) === vidaO, `${r.golpe - golpesO} golpes`);
      const vq = () => health(q)?.currentValue ?? 0;
      const apanha = async () => {
        health(q)!.resetToMaxValue();
        await wait(1);
        const v = vq();
        q.applyDamage(4);
        await wait(1);
        return v - vq();
      };
      const dor = semFolego(q) ? await apanha() : -1;
      if (ofega.isValid) ofega.remove();
      await wait(FOLEGO);
      const stv = r.st;
      check("volta a agir com parte da stamina", !exhausted(q) && !semFolego(q) && stv >= maxSt(getData(q)) * 0.3, stv.toFixed(0));
      const normal = await apanha();
      check("sem fôlego, apanha mais", dor > normal * 1.2, `${dor.toFixed(2)} contra ${normal.toFixed(2)}`);
      health(q)!.resetToMaxValue();

      check("cada clique conta uma vez", [leve, corre, contra, carga, curto].every((g) => g.vezes === 1), [leve, corre, contra, carga, curto].map((g) => g.vezes).join());
      const perto = await golpe(2.6, () => {});
      armadura = "iron";
      const armLonge = await golpe(3.7, () => {});
      const armPerto = await golpe(2.6, () => {});
      armadura = "";
      check("armadura desconta uma vez só", armLonge.dano < leve.dano * 0.8 && Math.abs(armLonge.dano - armPerto.dano) < 0.15, `sem ${leve.dano.toFixed(2)}, longe ${armLonge.dano.toFixed(2)}, perto ${armPerto.dano.toFixed(2)}`);
      check("leve de perto: mesmo dano, sem golpe duplo", Math.abs(perto.dano - leve.dano) < 0.2 && perto.vezes === 1, JSON.stringify(perto));

      const todos = [leve, corre, contra, carga, curto, perto];
      check("o dano sai quando a lâmina passa", todos.every((g) => Math.abs(g.bateu - impactoDe(g.act)) <= 1), todos.map((g) => `${g.act} ${g.bateu}/${impactoDe(g.act)}`).join(", "));
      check("cada acerto gasta a espada uma vez", todos.every((g) => g.gasto === 1), todos.map((g) => g.gasto).join());

      const [a, b, c] = [await novo(3), await novo(3.4, 1.2), await novo(-2.5)];
      await wait(5);
      s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 6 });
      await wait(3);
      const L = naFrente(q, 4.4, 45);
      check("a área pega quem está na frente, não atrás", L.includes(a) && L.includes(b) && !L.includes(c), String(L.length));
      for (const y of [0, 1, 2]) for (let x = -2; x <= 2; x++) dim.getBlock({ x: X + x, y: Y + y, z: Z - 2 })?.setType("minecraft:stone");
      await wait(3);
      check("parede protege", !naFrente(q, 4.4, 45).includes(a));
      for (const y of [0, 1, 2]) for (let x = -2; x <= 2; x++) dim.getBlock({ x: X + x, y: Y + y, z: Z - 2 })?.setType("minecraft:air");
      const h = health(a)!.currentValue;
      agendaImpacto(q, "sword", "s_charged", TIPOS.sword.especiais.carregado, () => {});
      r.acertouEm = system.currentTick;
      r.acertouQuem = a.id;
      await wait(12);
      check("quem o clique já acertou não apanha duas vezes", health(a)!.currentValue === h);
      for (const e of [a, b, c]) if (e.isValid) e.remove();
      piso("minecraft:air");
    });
  } catch (e) {
    fails++;
    log("ERRO [simgolpes]", String(e), (e as Error)?.stack ?? "");
  }
  (p as unknown as { disconnect(): void } | undefined)?.disconnect();
  log(`===== SIM (golpes) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simgolpes") void run();
});
