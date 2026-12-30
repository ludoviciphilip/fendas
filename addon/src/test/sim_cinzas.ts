/** Cinzas da 0.13.32: cada uma faz o que a descrição promete. scriptevent fendas:simcinzas */
import { Entity, EntityDamageCause, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { castSelected, enemiesAlong, rayReach, repetidas, unlockedAbilities } from "../classes/abilities";
import { cinzas4Teste } from "../classes/cinzas4";
import { chao } from "../classes/golpe_util";
import { estaConjurando } from "../magia/conjuracao";
import { SKILLS, canUse, engrave } from "../build/memory";
import { lastAct } from "../combat/anim";
import { getMarks } from "../combat/combat";
import { dispara, tiroTeste } from "../combat/distancia";
import { getRT, maxSt, setClass } from "../combat/state";
import { TIROS, maoQuente } from "../combat/tiro_dados";
import { getData } from "../core/data";
import { dealDamage, distXZ, health, living, log, playersNear } from "../core/util";
import { couracaDe } from "../realm/faixas";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simcinzas]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1300, 220, TEST_ZONE_Z + 500];
  let q: Player | undefined;
  let parar = () => {};
  try {
    await withArea(dim, "simcinzas", { x: X - 16, y: Y - 2, z: Z - 16 }, { x: X + 16, y: Y + 12, z: Z + 16 }, async () => {
      await wait(20);
      for (let x = -14; x <= 14; x++) for (let z = -14; z <= 14; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 6 }, "Cacador" + (system.currentTick % 1000), GameMode.Survival);
      const p = (q = s as unknown as Player);
      await wait(20);
      setClass(p, "guerreiro");
      check("nenhuma habilidade apaga outra de mesmo nome", !repetidas.length, repetidas.join(","));
      const d = getData(p);
      const r = getRT(p);
      for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 20;
      const eq = p.getComponent("minecraft:equippable")!;
      const firme = () => p.addEffect("resistance", 400, { amplifier: 4, showParticles: false });
      const limpa = () => {
        for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 50 })) e.remove();
      };
      const mul = (e: Entity) => Number(e.getDynamicProperty("fendas:hpmul") ?? 1);
      const cria = (x: number, z: number, kind = "sentinela") => {
        const e = spawnMob(dim, kind, { x: X + 0.5 + x, y: Y, z: Z - 6 + z }, { tag: "fendas_teste" })!;
        e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
        e.addEffect("weakness", 4000, { amplifier: 10, showParticles: false });
        return e;
      };
      /** arma na mão, alvos em volta, e a Cinza sai */
      const usa = async (id: string, arma: string, onde: [number, number][], ticks: number, antes?: (L: Entity[]) => void) => {
        limpa();
        firme();
        const it = new ItemStack(arma, 1);
        engrave(it, id, id);
        eq.setEquipment(EquipmentSlot.Mainhand, it);
        p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
        await wait(3);
        const L = onde.map(([x, z]) => cria(x, z));
        await wait(8);
        if (L[0]) s.lookAtLocation({ x: L[0].location.x, y: Y + 1.2, z: L[0].location.z });
        await wait(5);
        r.cd.clear();
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0 });
        d.abilSel = { ...(d.abilSel ?? {}), arma: id };
        antes?.(L);
        const h0 = L.map((e) => health(e)!.currentValue), m = L.map(mul), p0 = L.map((e) => distXZ(e.location, p.location));
        let alto = 0, vfxs = 0, perto = 99, junto = 99;
        const alvo0 = L[0] ? { ...L[0].location } : undefined;
        castSelected(p);
        // recusada, a técnica só avisa na tela: sem isto o teste não diz por quê
        if (!r.cd.has(id)) log("[simcinzas] não saiu:", id, `lista ${unlockedAbilities(p).map((a) => a.id).join(",")} requisito "${canUse(p, id).why}" mão ${eq.getEquipment(EquipmentSlot.Mainhand)?.typeId} st ${r.st.toFixed(0)}/${maxSt(d)} conjurando ${estaConjurando(p)} viva ${living(p)}`);
        else if (id === "estandarte") log("[simcinzas] estandarte saiu:", `eu ${JSON.stringify(p.location)} chão ${JSON.stringify(chao(dim, p.location))}`);
        for (let i = 0; i < ticks; i++) {
          await wait(1);
          for (const e of L) if (e.isValid) alto = Math.max(alto, e.location.y - Y);
          if (L[0]?.isValid) junto = Math.min(junto, distXZ(L[0].location, p.location));
          if (alvo0) perto = Math.min(perto, distXZ(p.location, alvo0));
          if (i % 3 === 0) vfxs = Math.max(vfxs, dim.getEntities({ families: ["fendas_vfx"] }).length);
        }
        return { L, foi: L.map((e, i) => (h0[i] - (e.isValid ? (health(e)?.currentValue ?? 0) : 0)) * m[i]), p0, p1: L.map((e) => (e.isValid ? distXZ(e.location, p.location) : 0)), alto, vfxs, perto, junto, z: p.location.z - (Z - 6), usou: r.cd.has(id) };
      };
      const S = "minecraft:iron_sword", A = "minecraft:iron_axe", G = "fendas:adaga_ferro", H = "fendas:alabarda_ferro", M = "fendas:maca_ferro", LA = "fendas:gale_spear", TR = "minecraft:trident", MO = "fendas:mosquete";
      // de noite nascem zumbis na plataforma e empurram o boneco
      const varre = system.runInterval(() => {
        for (const e of dim.getEntities({ families: ["monster"], location: { x: X, y: Y, z: Z }, maxDistance: 50 })) if (!e.hasTag("fendas_teste")) e.remove();
      }, 4);
      parar = () => system.clearRun(varre);
      const danos: string[] = [];
      const fere = async (id: string, arma: string, onde: [number, number][], ticks: number, clipe: string, quantos: number, extra?: (x: Awaited<ReturnType<typeof usa>>) => [boolean, string]) => {
        const x = await usa(id, arma, onde, ticks);
        const pegos = x.foi.filter((v) => v > 1).length;
        const [ok, txt] = extra ? extra(x) : [true, ""];
        danos.push(`${id} ${x.foi[0].toFixed(1)}`);
        check(`${SKILLS[id].weapon} ${id}`, x.usou && pegos >= quantos && ok && x.vfxs >= 1 && lastAct.get(p.id) === clipe, `dano ${x.foi.map((v) => v.toFixed(1)).join("/")}; ${txt} até ${x.vfxs} efeitos; ${lastAct.get(p.id)}`);
        await wait(12);
      };

      await fere("jardim_laminas", S, [[0, 1.7], [3.2, 0], [0, 4.7]], 34, "arte_jardim", 3, (x) => [x.alto > 0.3, `subiu ${x.alto.toFixed(1)};`]);
      await fere("valsa_aco", S, [[0, 2.4]], 40, "arte_valsa", 1, (x) => [x.alto > 0.8, `subiu ${x.alto.toFixed(1)};`]);
      await fere("ciclone_rubro", A, [[0, 2], [2, 0], [0, -2]], 50, "arte_ciclone", 3);
      await fere("leque_punhais", G, [[0, 4]], 26, "arte_punhais", 1);
      await fere("ceifa_reunida", H, [[0, 6], [1.8, 5]], 32, "arte_ceifa", 2, (x) => [x.p0[0] > 5 && x.junto < 3.6, `de ${x.p0[0].toFixed(1)} a ${x.junto.toFixed(1)};`]);
      await fere("martelo_juizo", M, [[0, 8]], 34, "arte_juizo", 1);
      await fere("abalo", M, [[0, 2.6]], 44, "arte_abalo", 1);
      await fere("lanca_relampago", LA, [[0, 7], [2.5, 9], [-2.5, 10]], 40, "arte_relampago", 3);
      await fere("voo_andorinha", LA, [[0, 4]], 26, "arte_andorinha", 1, (x) => [x.z > 4.8, `foi parar ${(x.z - 4).toFixed(1)} atrás do alvo;`]);
      await fere("olho_mar", TR, [[0, 7], [3, 7], [-3, 8]], 75, "arte_olhomar", 3);
      await fere("arpao", TR, [[0, 11]], 30, "arte_arpao", 1, (x) => [x.perto < 3, `chegou a ${x.perto.toFixed(1)};`]);
      await fere("chamado_tormenta", TR, [[0, 4], [5, 2], [-5, 2]], 60, "arte_tormenta", 3);
      await fere("tiro_certeiro", MO, [[0, 6], [0, 10], [0, 14]], 32, "arte_certeiro", 3);
      await fere("bala_explosiva", MO, [[0, 8], [2, 9]], 26, "g_tiro", 2);
      await fere("bala_explosiva", "fendas:pistola", [[0, 8]], 26, "p_tiro", 1);
      await fere("coronhada", MO, [[0, 2.2]], 22, "arte_coronha", 1, (x) => [x.p1[0] > x.p0[0] + 1.5, `empurrou de ${x.p0[0].toFixed(1)} a ${x.p1[0].toFixed(1)};`]);
      await fere("chuva_chumbo", MO, [[0, 8], [5, 6], [-5, 6]], 34, "arte_chumbo", 3);
      log("[simcinzas] DANO com 20 em tudo:", danos.join(", "));

      // ---- colheita: cura por inimigo ----
      {
        const x = await usa("colheita_vermelha", A, [[0, 2.4], [1.8, 2]], 2);
        health(p)!.setCurrentValue(8);
        const v0 = 8;
        await wait(26);
        const v = health(p)!.currentValue;
        check("axe colheita_vermelha cura 2,5 por inimigo", x.usou && v >= v0 + 4.5 && v <= v0 + 7, `${v0} > ${v.toFixed(1)}`);
        health(p)!.resetToMaxValue();
      }
      // ---- racha-couraça: outro golpe no Colosso passa inteiro ----
      {
        limpa();
        const c = cria(0, 3, "oco_colosso");
        await wait(12);
        const tira = async () => {
          await wait(14);
          getMarks(c).stunUntil = 0;
          getMarks(c).post = 0;
          health(c)!.resetToMaxValue();
          const h0 = health(c)!.currentValue;
          dealDamage(c, 8, p, "entityAttack", "gelo");
          await wait(1);
          return (h0 - health(c)!.currentValue) * mul(c);
        };
        const antes = await tira();
        const it = new ItemStack(A, 1);
        engrave(it, "racha_couraca", "x");
        eq.setEquipment(EquipmentSlot.Mainhand, it);
        firme();
        c.teleport({ x: X + 0.5, y: Y, z: Z - 3.4 });
        p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
        await wait(6);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z - 3.4 });
        await wait(4);
        r.cd.clear();
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0 });
        d.abilSel = { ...(d.abilSel ?? {}), arma: "racha_couraca" };
        const fica = { x: X + 0.5, y: Y, z: Z - 3.4 };
        castSelected(p);
        for (let i = 0; i < 12; i++) {
          c.teleport(fica); // o Colosso anda sozinho
          if (distXZ(p.location, fica) > 3) p.teleport({ x: X + 0.5, y: Y, z: Z - 6 }, { facingLocation: fica }); // e empurra o boneco
          await wait(1);
        }
        await wait(4);
        log("[simcinzas] racha: saiu", r.cd.has("racha_couraca"), lastAct.get(p.id), "distância", distXZ(c.location, p.location).toFixed(1), "aberta por", (getMarks(c).rachadaAte ?? 0) - system.currentTick, "vida", mul(c), "couraça", couracaDe(c));
        const com = await tira();
        getMarks(c).rachadaAte = 0;
        const depois = await tira();
        check("axe racha_couraca: a couraça some e depois volta", com > antes + 2 && Math.abs(depois - antes) < 0.3, `${antes.toFixed(1)} > ${com.toFixed(1)} > ${depois.toFixed(1)}`);
      }
      // ---- véu e veneno mexem nos próximos golpes ----
      {
        const e = (await usa("veu_fumaca", G, [[0, 3]], 10)).L[0];
        check("dagger veu_fumaca: some e deixa o inimigo lento", !!p.getEffect("invisibility") && cinzas4Teste.veu.has(p.id));
        const bate = async () => {
          await wait(13);
          // de frente: com o jogador invisível o boneco às vezes se vira, e pelas costas o golpe vale 1,5
          e.teleport(e.location, { facingLocation: p.location });
          await wait(1);
          health(e)!.resetToMaxValue();
          const h0 = health(e)!.currentValue;
          dealDamage(e, 3, p, "entityAttack");
          await wait(1);
          return (h0 - health(e)!.currentValue) * mul(e);
        };
        const forte = await bate();
        await wait(3);
        const visivel = !p.getEffect("invisibility");
        const normal = await bate();
        check("dagger veu_fumaca: só o próximo golpe, +80%", Math.abs(forte / normal - 1.8) < 0.1 && visivel, `${normal.toFixed(1)} e ${forte.toFixed(1)}, visível ${visivel}`);
        const x = await usa("veneno_antigo", G, [[0, 2.4]], 14);
        const f: number[] = [];
        const e2 = x.L[0];
        for (let i = 0; i < 6; i++) {
          await wait(14);
          health(e2)!.resetToMaxValue();
          const h0 = health(e2)!.currentValue;
          dealDamage(e2, 3, p, "entityAttack");
          await wait(1);
          f.push((h0 - health(e2)!.currentValue) * mul(e2));
        }
        check("dagger veneno_antigo: estoura no quinto e recomeça", f[4] > f[3] + 5 && Math.abs(f[5] - f[0]) < 0.3, f.map((v) => v.toFixed(1)).join(" "));
        cinzas4Teste.veneno.delete(p.id);
      }
      // ---- proteções ----
      {
        const levou = async (e: Entity) => {
          await wait(14);
          p.removeEffect("resistance");
          health(p)!.resetToMaxValue();
          const h0 = health(p)!.currentValue;
          dealDamage(p, 4, e, "entityAttack");
          await wait(1);
          const v = h0 - health(p)!.currentValue;
          firme();
          return v;
        };
        let x = await usa("moinho_aco", H, [[0, 2.4], [0, -2.4]], 2);
        cinzas4Teste.guarda.clear();
        await wait(45);
        const seco = await levou(x.L[0]);
        x = await usa("moinho_aco", H, [[0, 2.4], [0, -2.4]], 2);
        const frente = await levou(x.L[0]);
        const costas = await levou(x.L[1]);
        check("halberd moinho_aco: segura de frente, não pelas costas", Math.abs(frente / seco - 0.25) < 0.08 && costas > seco * 0.9, `sem ${seco.toFixed(2)}, frente ${frente.toFixed(2)}, costas ${costas.toFixed(2)}`);
        check("halberd moinho_aco: fere quem encosta", (health(x.L[0])?.currentValue ?? 0) < (health(x.L[0])?.effectiveMax ?? 0));
        await wait(20);
        cinzas4Teste.guarda.clear();
        x = await usa("estandarte", H, [[0, 3]], 14);
        const zona = await levou(x.L[0]);
        log("[simcinzas] estandarte guarda:", JSON.stringify([...(cinzas4Teste.guarda.get(p.id) ?? [])]), "agora", system.currentTick, "bandeiras", dim.getEntities({ type: "fendas:vfx_estandarte" }).length, "efeitos", dim.getEntities({ families: ["fendas_vfx"] }).length, "por perto", playersNear(dim, p.location, 6).length);
        p.teleport({ x: X + 0.5, y: Y, z: Z + 10 });
        await wait(16);
        const fora = await levou(x.L[0]);
        check("halberd estandarte: protege só dentro da zona", Math.abs(zona / seco - 0.75) < 0.08 && fora > seco * 0.9, `dentro ${zona.toFixed(2)}, fora ${fora.toFixed(2)}`);
        const bandeira = () => dim.getEntities({ type: "fendas:vfx_estandarte" }).length;
        await wait(60);
        const viva = bandeira();
        await wait(130);
        check("halberd estandarte: a bandeira dura os 10 s e some", viva === 1 && bandeira() === 0, `${viva} > ${bandeira()}`);
        x = await usa("pele_ferro", M, [[0, 2.4]], 10);
        getMarks(x.L[0]).post = 0;
        const pele = await levou(x.L[0]);
        check("mace pele_ferro: -30% e abala quem bate", Math.abs(pele / seco - 0.7) < 0.08 && getMarks(x.L[0]).post > 10, `${pele.toFixed(2)}, postura ${getMarks(x.L[0]).post.toFixed(0)}`);
        cinzas4Teste.guarda.clear();
        p.addEffect("poison", 400);
        p.setOnFire(8, true);
        const y = await usa("abraco_mare", TR, [], 14);
        check("trident abraco_mare: escudo, sem veneno e sem fogo", y.usou && !!p.getEffect("absorption") && !p.getEffect("poison") && !p.getComponent("minecraft:onfire"));
        p.removeEffect("absorption");
      }
      // ---- mão ligeira ----
      {
        const x = await usa("mao_ligeira", MO, [[0, 6]], 1, () => tiroTeste.carga.clear());
        await wait(10);
        const carga = tiroTeste.carga.get(tiroTeste.k(p, MO));
        const e = x.L[0];
        const tiro = async () => {
          health(e)!.resetToMaxValue();
          Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0 });
          tiroTeste.carga.set(tiroTeste.k(p, MO), 1);
          s.lookAtLocation({ x: e.location.x, y: Y + 1.2, z: e.location.z });
          await wait(14);
          const h0 = health(e)!.currentValue;
          const saiu = dispara(p, MO);
          if (!saiu) log("[simcinzas] não atirou: carga", tiroTeste.carga.get(tiroTeste.k(p, MO)), "recarga", tiroTeste.recarga.has(p.id), "livre em", r.livreEm - system.currentTick, "mão", eq.getEquipment(EquipmentSlot.Mainhand)?.typeId);
          else log("[simcinzas] atirou; alvo em", JSON.stringify(e.location), "eu", JSON.stringify(p.location), JSON.stringify(p.getViewDirection()), "raio livre", rayReach(p, p.getHeadLocation(), p.getViewDirection(), 40).toFixed(1), "na linha", enemiesAlong(dim, p.getHeadLocation(), p.getViewDirection(), 40, 0.55).map((x) => x.typeId + (x.id === e.id ? "*" : "") + distXZ(x.location, p.location).toFixed(1)).join(","), "perto", dim.getEntities({ location: p.location, maxDistance: 12 }).map((x) => x.typeId).join(","));
          await wait(2);
          return (h0 - health(e)!.currentValue) * mul(e);
        };
        const quente = await tiro();
        maoQuente.clear();
        const frio = await tiro();
        check("gun mao_ligeira: recarrega na hora e +30%", carga === TIROS[MO].pente && Math.abs(quente / frio - 1.3) < 0.06, `carga ${carga}, ${frio.toFixed(1)} > ${quente.toFixed(1)}`);
      }
      const conta: Record<string, number> = {};
      for (const m of Object.values(SKILLS)) if (m.weapon) conta[m.weapon] = (conta[m.weapon] ?? 0) + 1;
      check("toda arma tem pelo menos cinco técnicas próprias", ["sword", "axe", "dagger", "halberd", "mace", "katana", "greatsword", "spear", "trident", "gun", "bow", "scythe"].every((k) => conta[k] >= 5), JSON.stringify(conta));
      await wait(5);
      void EntityDamageCause;
      limpa();
    });
  } catch (e) {
    fails++;
    log("ERRO [simcinzas]", String(e), (e as Error).stack ?? "");
  }
  parar();
  try {
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 60 })) e.remove();
    (q as unknown as { disconnect(): void })?.disconnect();
  } catch {}
  log(`===== SIM (cinzas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcinzas") void run();
});
