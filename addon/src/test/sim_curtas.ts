/** Espada curta, machadinha, Rei Partido e Asa do Corvo: cada técnica faz o que a descrição promete. scriptevent fendas:simcurtas */
import { capTeste } from "../boss/capitao";
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { castSelected } from "../classes/abilities";
import { curtasTeste } from "../classes/curtas";
import { engrave } from "../build/memory";
import { lastAct } from "../combat/anim";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, distXZ, health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  capTeste.pausa = true; // o Capitão aqui é só um alvo pesado: parado
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simcurtas]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1500, 220, TEST_ZONE_Z + 500];
  let q: Player | undefined;
  let parar = () => {};
  try {
    await withArea(dim, "simcurtas", { x: X - 18, y: Y - 2, z: Z - 18 }, { x: X + 18, y: Y + 12, z: Z + 18 }, async () => {
      await wait(20);
      const pronto = () => [[-16, -16], [-16, 16], [16, -16], [16, 16], [0, 0]].every(([x, z]) => {
        try {
          return !!dim.getBlock({ x: X + x, y: Y - 1, z: Z + z });
        } catch {
          return false;
        }
      });
      for (let i = 0; i < 60 && !pronto(); i++) await wait(10);
      check("terreno carregado", pronto());
      for (let x = -16; x <= 16; x++) for (let z = -16; z <= 16; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 6 }, "Duelista" + (system.currentTick % 1000), GameMode.Survival);
      const p = (q = s as unknown as Player);
      await wait(20);
      setClass(p, "guerreiro");
      const d = getData(p);
      const r = getRT(p);
      for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 20;
      const eq = p.getComponent("minecraft:equippable")!;
      const firme = () => p.addEffect("resistance", 600, { amplifier: 4, showParticles: false });
      const limpa = () => {
        for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 50 })) e.remove();
      };
      const mul = (e: Entity) => Number(e.getDynamicProperty("fendas:hpmul") ?? 1);
      // vida multiplicada por 10: ninguém morre no meio de uma medida
      const cria = (x: number, z: number, kind = "sentinela") => {
        const e = spawnMob(dim, kind, { x: X + 0.5 + x, y: Y, z: Z - 6 + z }, { tag: "fendas_teste", hpmul: 10, couraca: 0 })!;
        e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
        e.addEffect("weakness", 4000, { amplifier: 10, showParticles: false });
        return e;
      };
      // de noite nascem zumbis na plataforma e empurram o boneco
      const varre = system.runInterval(() => {
        for (const e of dim.getEntities({ families: ["monster"], location: { x: X, y: Y, z: Z }, maxDistance: 50 })) if (!e.hasTag("fendas_teste")) e.remove();
      }, 4);
      parar = () => system.clearRun(varre);

      const CURTA = "fendas:espada_curta_ferro", MACHADO = "fendas:machadinha_ferro";
      type Alvo = [number, number, string?];
      /** arma na mão e alvos no lugar, pronto para castSelected */
      const monta = async (id: string, arma: string, onde: Alvo[], propria = false) => {
        limpa();
        firme();
        curtasTeste.duelos.clear();
        const it = new ItemStack(arma, 1);
        if (!propria) engrave(it, id, id);
        eq.setEquipment(EquipmentSlot.Mainhand, it);
        p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
        await wait(3);
        const L = onde.map(([x, z, k]) => cria(x, z, k));
        await wait(12);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 8 });
        await wait(5);
        for (const e of L) health(e)!.resetToMaxValue();
        health(p)!.resetToMaxValue();
        r.cd.clear();
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, folegoEm: 0, livreEm: 0, dodgeUntil: 0 });
        d.abilSel = { ...(d.abilSel ?? {}), arma: id };
        return L;
      };
      const foi = (L: Entity[]) => L.map((e) => (e.isValid ? (health(e)!.effectiveMax - health(e)!.currentValue) * mul(e) : 0));
      /** solta a técnica e acompanha: conta os efeitos vivos e o que o jogador andou */
      const roda = async (ticks: number, em?: (k: number) => void) => {
        let vfxs = 0, longe = 0;
        const de = { ...p.location };
        castSelected(p);
        for (let k = 1; k <= ticks; k++) {
          await wait(1);
          em?.(k);
          longe = Math.max(longe, distXZ(p.location, de));
          vfxs = Math.max(vfxs, dim.getEntities({ families: ["fendas_vfx"], location: p.location, maxDistance: 30 }).length);
        }
        return { vfxs, longe, volta: distXZ(p.location, de) };
      };
      const base = (id: string, x: { vfxs: number }, clipe: string) => {
        check(`${id}: saiu, com animação e de 1 a 12 efeitos`, r.cd.has(id) && lastAct.get(p.id) === clipe && x.vfxs >= 1 && x.vfxs <= 12, `${x.vfxs} efeitos; ${lastAct.get(p.id)}`);
      };
      const fmt = (v: number[]) => v.map((n) => n.toFixed(1)).join("/");
      /** um golpe de 4 do jogador, medido */
      const bate = async (e: Entity) => {
        await wait(12);
        health(e)!.resetToMaxValue();
        const h0 = health(e)!.currentValue;
        dealDamage(e, 4, p);
        await wait(1);
        return (h0 - health(e)!.currentValue) * mul(e);
      };
      /** quanto um golpe do inimigo tira do jogador */
      const levou = async (de: Entity) => {
        p.removeEffect("resistance");
        health(p)!.resetToMaxValue();
        const h0 = health(p)!.currentValue;
        dealDamage(p, 6, de, "entityAttack");
        await wait(1);
        const v = h0 - health(p)!.currentValue;
        health(p)!.resetToMaxValue();
        firme();
        return v;
      };

      // ---- quebra-guarda ----
      {
        const [e] = await monta("quebra_guarda", CURTA, [[0, 2.5]]);
        const antes = await bate(e);
        await wait(12);
        e.teleport({ x: X + 0.5, y: Y, z: Z - 3.5 }); // o golpe de medida empurra
        health(e)!.resetToMaxValue();
        await wait(2);
        castSelected(p);
        await wait(9);
        const feriu = foi([e])[0];
        const tonto = await levou(e);
        base("quebra_guarda", { vfxs: dim.getEntities({ families: ["fendas_vfx"] }).length }, "arte_pomo");
        await wait(24);
        const passou = await levou(e);
        const aberto = await bate(e);
        check("quebra_guarda: fere", feriu > 4, feriu.toFixed(1));
        check("quebra_guarda: atordoado 1 s não ataca, depois volta", tonto === 0 && passou > 0, `${tonto} / ${passou}`);
        check("quebra_guarda: sofre 25% a mais", Math.abs(aberto / antes - 1.25) < 0.08, `${antes.toFixed(1)} > ${aberto.toFixed(1)}`);
        await wait(100);
        const depois = await bate(e);
        check("quebra_guarda: os 25% acabam em 5 s", Math.abs(depois / antes - 1) < 0.08, `${depois.toFixed(1)}`);
      }
      {
        const [b] = await monta("quebra_guarda", CURTA, [[0, 2.5, "capitao_bandido"]]);
        await roda(9);
        check("quebra_guarda: chefe leva o golpe e não fica atordoado", foi([b])[0] > 1 && !curtasTeste.tontos.has(b.id) && (await levou(b)) > 0, fmt(foi([b])));
      }
      // ---- vaivém ----
      {
        const L = await monta("vaivem", CURTA, [[0.4, 2], [-0.4, 4]]);
        let ida: number[] = [];
        const x = await roda(40, (k) => k === 16 && (ida = foi(L)));
        const v = foi(L);
        base("vaivem", x, "arte_vaivem");
        check("vaivem: corta todos na ida", ida.every((n) => n > 4), fmt(ida));
        check("vaivem: corta de novo na volta", v.every((n, i) => n > ida[i] * 1.8), fmt(v));
        check("vaivem: atravessa uns 5 blocos e volta", x.longe > 3.5 && x.longe < 7 && x.volta < 2, `foi ${x.longe.toFixed(1)}, ficou a ${x.volta.toFixed(1)}`);
      }
      // ---- duelo ----
      {
        const [a, b] = await monta("duelo", CURTA, [[0, 4], [-4, 4]]);
        const a0 = await bate(a), b0 = await bate(b);
        r.st = maxSt(d);
        const x = await roda(20);
        const a1 = await bate(a), b1 = await bate(b);
        base("duelo", x, "arte_duelo");
        check("duelo: +20% no marcado, -20% nos outros", Math.abs(a1 / a0 - 1.2) < 0.07 && Math.abs(b1 / b0 - 0.8) < 0.07, `${a0.toFixed(1)}>${a1.toFixed(1)} ${b0.toFixed(1)}>${b1.toFixed(1)}`);
        r.st = 10;
        dealDamage(a, 1e6, p);
        await wait(2);
        check("duelo: morto marcado devolve 40% da stamina", r.st - 10 > maxSt(d) * 0.4 - 1 && r.st - 10 < maxSt(d) * 0.4 + 12, `${(r.st - 10).toFixed(0)} de ${maxSt(d)}`);
      }
      {
        const [a, b] = await monta("duelo", CURTA, [[0, 4], [-4, 4]]);
        const b0 = await bate(b);
        await roda(20);
        await wait(245);
        const b1 = await bate(b);
        check("duelo: acaba em 12 s", curtasTeste.duelos.size === 0 && Math.abs(b1 / b0 - 1) < 0.07 && a.isValid, `${b0.toFixed(1)} / ${b1.toFixed(1)}`);
      }
      // ---- tesoura ----
      {
        const [e] = await monta("tesoura", CURTA, [[0, 2.5]]);
        let cortes = 0;
        const x = await roda(40, (k) => k === 17 && (cortes = foi([e])[0]));
        const total = foi([e])[0];
        base("tesoura", x, "arte_tesoura");
        check("tesoura: corta, e o X estoura ferindo de novo", cortes > 4 && total > cortes * 2.5, `${cortes.toFixed(1)} > ${total.toFixed(1)}`);
        const [f] = await monta("tesoura", CURTA, [[0, 2.5]]);
        await roda(40, (k) => k === 14 && f.teleport({ x: X + 0.5, y: Y, z: Z + 8 }));
        const saiu = foi([f])[0];
        check("tesoura: quem sai do X leva só os dois cortes", saiu > cortes * 1.5 && saiu < total * 0.75, `${saiu.toFixed(1)} de ${total.toFixed(1)}`);
      }
      // ---- última légua ----
      {
        const [e] = await monta("ultima_legua", CURTA, [[0, 7]]);
        const x = await roda(30);
        const cheio = foi([e])[0];
        base("ultima_legua", x, "arte_legua");
        check("ultima_legua: corre e estoca de longe", cheio > 4 && x.longe > 3.5 && x.longe <= 8, `${cheio.toFixed(1)}; correu ${x.longe.toFixed(1)}`);
        const [f] = await monta("ultima_legua", CURTA, [[0, 7]]);
        const h = health(f)!;
        h.setCurrentValue(h.effectiveMax * 0.2);
        const h0 = h.currentValue;
        await roda(30);
        const fraco = (h0 - h.currentValue) * mul(f);
        check("ultima_legua: quase morto apanha até 60% a mais", fraco / cheio > 1.35 && fraco / cheio < 1.62, `${cheio.toFixed(1)} > ${fraco.toFixed(1)}`);
      }
      // ---- arremesso de volta ----
      {
        const L = await monta("arremesso_volta", MACHADO, [[0, 3], [0, 11]]);
        let ida: number[] = [];
        const x = await roda(40, (k) => k === 15 && (ida = foi(L)));
        const v = foi(L);
        base("arremesso_volta", x, "arte_arremesso");
        check("arremesso_volta: atravessa até uns 12 blocos", ida[0] > 4 && v[1] > 4, `${fmt(ida)}; ${fmt(v)}`);
        check("arremesso_volta: fere de novo na volta", v.every((n) => n > Math.max(...ida) * 1.8), fmt(v));
      }
      // ---- lenha seca ----
      {
        const [e] = await monta("lenha_seca", MACHADO, [[0, 2.5]]);
        const x = await roda(40);
        const tres = foi([e])[0];
        base("lenha_seca", x, "arte_lenha");
        const [f] = await monta("lenha_seca", MACHADO, [[0, 2.5]]);
        const onde = { ...f.location };
        f.teleport({ x: X + 0.5, y: Y, z: Z + 8 });
        await roda(40, (k) => k === 11 && f.teleport(onde));
        const dois = foi([f])[0];
        // 1 + 1,4 + 1,96 = 4,36 acertando tudo; errando o primeiro, 1 + 1,4 = 2,4
        check("lenha_seca: cada acerto deixa o próximo 40% mais forte", Math.abs(tres / dois - 4.36 / 2.4) < 0.15, `${tres.toFixed(1)} / ${dois.toFixed(1)}`);
      }
      // ---- rasteira ----
      {
        const L = await monta("rasteira", MACHADO, [[0, 2], [1.4, 2.5], [-1.4, 2.5], [0, 3.6]]);
        const x = await roda(14);
        const v = foi(L);
        const calado = await levou(L[0]);
        base("rasteira", x, "arte_rasteira");
        check("rasteira: derruba no máximo 3", v.filter((n) => n > 1).length === 3, fmt(v));
        check("rasteira: caído não ataca", calado === 0 && curtasTeste.tontos.size === 3, `${calado}; ${curtasTeste.tontos.size}`);
        await wait(32);
        check("rasteira: levanta em 1,5 s", (await levou(L[0])) > 0);
        const [b] = await monta("rasteira", MACHADO, [[0, 2.5, "capitao_bandido"]]);
        await roda(14);
        check("rasteira: chefe não cai", !curtasTeste.tontos.has(b.id) && (await levou(b)) > 0);
      }
      // ---- ricochete ----
      {
        const L = await monta("ricochete", MACHADO, [[0, 4], [3, 6], [-3, 7], [0, 9], [3, 10]]);
        const x = await roda(50);
        const v = foi(L);
        base("ricochete", x, "arte_ricochete");
        check("ricochete: salta entre 4, nenhum repetido", v.filter((n) => n > 1).length === 4 && Math.max(...v) < Math.min(...v.filter((n) => n > 1)) * 1.3, fmt(v));
      }
      // ---- cravada ----
      {
        const [e] = await monta("cravada", MACHADO, [[0, 2.5]]);
        let cravou = 0, preso = 99, onde = { ...e.location };
        const x = await roda(40, (k) => {
          if (k === 10) {
            cravou = foi([e])[0];
            onde = { ...e.location };
            try {
              e.applyKnockback({ x: 0, z: 2 }, 0);
            } catch {}
          }
          if (k === 18) preso = distXZ(e.location, onde);
        });
        const total = foi([e])[0];
        base("cravada", x, "arte_crava");
        check("cravada: fica preso", preso < 1, preso.toFixed(2));
        // 0,8 ao cravar; 0,6 de sangue + 1,6 no arranque = 2,2
        check("cravada: sangue e golpe maior ao arrancar", cravou > 4 && total > cravou * 3.4, `${cravou.toFixed(1)} > ${total.toFixed(1)}`);
      }
      // ---- Rei Partido ----
      {
        const L = await monta("coroa_inteira", "fendas:rei_partido", [[0, 2.5], [0, 6.8], [0, 11]], true);
        let cortes: number[] = [];
        const x = await roda(50, (k) => k === 24 && (cortes = foi(L)));
        const v = foi(L);
        base("coroa_inteira", x, "ss_partido");
        check("coroa_inteira: dois cortes de perto", cortes[0] > 4 && cortes[1] === 0, fmt(cortes));
        check("coroa_inteira: o terceiro é enorme e alcança até 7", v[1] > 8 && v[0] > v[1] && v[1] > cortes[0] && v[2] === 0, fmt(v));
      }
      // ---- Asa do Corvo ----
      {
        const L = await monta("corvo_volta", "fendas:asa_corvo", [[0, 4], [3, 5], [-3, 6], [4, 8], [-4, 8], [0, 10]], true);
        const x = await roda(34);
        const v = foi(L);
        base("corvo_volta", x, "hx_revoada");
        check("corvo_volta: persegue 5, um golpe cada", v.filter((n) => n > 4).length === 5, fmt(v));
        check("corvo_volta: o corvo voltou e sumiu", !dim.getEntities({ type: "fendas:vfx_cur_corvo" }).length);
      }
      limpa();
    });
  } catch (e) {
    fails++;
    log("ERRO [simcurtas]", String(e), (e as Error).stack ?? "");
  }
  parar();
  try {
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 60 })) e.remove();
    (q as unknown as { disconnect(): void })?.disconnect();
  } catch {}
  capTeste.pausa = false;
  log(`===== SIM (curtas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcurtas") void run();
});
