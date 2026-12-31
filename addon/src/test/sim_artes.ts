/** Técnicas próprias das armas especiais: animação, dano, cura, queda e convivência com a Cinza. scriptevent fendas:simartes */
import { EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { SKILLS, weaponArt, PROPRIAS, engrave, canUse, semRequisito } from "../build/memory";
import { abilitiesFor, castSelected, cycleAbility, selectedFor } from "../classes/abilities";
import { lastAct } from "../combat/anim";
import { pontaDaLanca } from "../combat/assinatura";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { cinzasTeste } from "../classes/cinzas2";
import { KIT_CINZAS, kitCinzas, onItemUse, tryTech } from "../main";
import { LAR_ESPECIAIS, especialDe } from "../world/dungeons";
import { TIROS } from "../combat/tiro_dados";
import { dealDamage, health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { targetPoint } from "../classes/abilities";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simartes]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 560, 220, TEST_ZONE_Z + 500];
  let p: Player | undefined;
  try {
    await withArea(dim, "simartes", { x: X - 14, y: Y - 2, z: Z - 14 }, { x: X + 14, y: Y + 8, z: Z + 14 }, async () => {
      await wait(20);
      for (let x = -12; x <= 12; x++) for (let z = -12; z <= 12; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 6.5 }, "Andarilho" + (system.currentTick % 1000), GameMode.Survival);
      p = s as unknown as Player;
      const q = p;
      await wait(20);
      setClass(q, "paladino");
      const r = getRT(q);
      const eq = q.getComponent("minecraft:equippable")!;
      const espera: Record<string, string> = { queda_estrela: "s_arte2", coroa_inteira: "ss_partido", corvo_volta: "hx_revoada", soco_vapor: "gl_pistao", despertar_pedra: "a_arte", passo_vendaval: "sp_arte", primeira_luz: "m_arte", veu_noite: "k_arte", sete_palmos: "gs_tumulo", eclipse_total: "gs_eclipse", jardim_suplicante: "s_rosa", bafo_fornalha: "a_bafo", mil_reflexos: "d_reflexo", ultima_nevasca: "h_nevasca", mao_gigante: "m_gigante", folego_dragao: "sp_dragao", abismo_sobe: "t_abismo", revoada: "arte_estelar", tocata: "g_tocata", ultima_colheita: "fc_colheita", tres_badaladas: "fc_badaladas" };
      // onde se acham: cada especial em um só lugar, primeira garantida, sem repetir enquanto faltar
      const lares = Object.values(LAR_ESPECIAIS).flat();
      // só a Foice do Sineiro pode ficar sem lugar: ela vem de uma missão própria, ainda por fazer (docs/COMBATE_016.md)
      const semLar = "fendas:ultimo_sineiro";
      check("lar: toda arma especial em um só lugar", Object.values(PROPRIAS).every((x) => lares.filter((l) => l === x.item).length === (x.item === semLar ? 0 : 1)) && lares.length === Object.keys(PROPRIAS).length - 1, String(lares.length));
      for (const [kind, lar] of Object.entries(LAR_ESPECIAIS)) {
        const tem: string[] = [];
        const azar = { next: () => 0.99 }, sorte = { next: () => 0.1 };
        const pri = especialDe(kind, tem, azar);
        if (pri) tem.push(pri);
        const seco = especialDe(kind, tem, azar);
        while (tem.length < lar.length) tem.push(especialDe(kind, tem, sorte)!);
        check(`lar: ${kind} garante a primeira e completa sem repetir`, !!pri && !seco && new Set(tem).size === lar.length, tem.join(" "));
      }
      for (const [id, m] of Object.entries(PROPRIAS)) {
        q.teleport({ x: X + 0.5, y: Y, z: Z - 6.5 });
        eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(m.item, 1));
        await wait(12);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 6 });
        await wait(6);
        const es = [3, 5].map((d) => {
          const e = spawnMob(dim, "sentinela", { x: X + 0.5 + (d - 4) * 0.4, y: Y, z: Z - 6.5 + d }, { tag: "fendas_teste" })!;
          e.addEffect("weakness", 2000, { amplifier: 10 });
          e.addEffect("slowness", 2000, { amplifier: 10 });
          return e;
        });
        await wait(6);
        const antes = es.map((e) => health(e)?.currentValue ?? 0);
        r.cd.clear();
        r.exhaustedUntil = 0;
        r.st = maxSt(getData(q));
        const st0 = r.st;
        const hp = health(q)!;
        hp.setCurrentValue(10);
        check(`${id}: já vem selecionada na arma`, selectedFor(q)?.id === id, abilitiesFor(q).map((a) => a.id).join());
        const de = { ...q.location };
        // pelo mesmo caminho do botão direito: chamar castSelected direto escondeu que a lança não disparava
        // arco e arma de fogo: a técnica é agachar + usar
        const distancia = !!TIROS[m.item];
        if (distancia) {
          s.isSneaking = true;
          await wait(1);
          onItemUse(q, m.item);
        }
        const botao = distancia ? r.cd.has(id) : tryTech(q);
        await wait(1);
        const gasto = st0 - r.st;
        let alto = 0;
        let vfxMax = 0;
        for (let i = 0; i < 75; i++) {
          await wait(1);
          alto = Math.max(alto, q.location.y - Y);
          vfxMax = Math.max(vfxMax, dim.getEntities({ location: q.location, maxDistance: 20, families: ["fendas_vfx"] }).length);
          if (hp.currentValue <= 0) break;
        }
        const dano = es.map((e, i) => antes[i] - (e.isValid ? (health(e)?.currentValue ?? 0) : 0));
        const andou = Math.hypot(q.location.x - de.x, q.location.z - de.z);
        check(`${id}: o botão direito dispara`, botao);
        {
          await wait(35);
          const sobra = dim.getEntities({ families: ["fendas_vfx"] }).length;
          check(`${id}: efeitos nascem e somem`, vfxMax >= (id === "bafo_fornalha" ? 3 : 4) && sobra === 0, `até ${vfxMax} juntos, sobraram ${sobra}`);
        }
        check(`${id}: animação`, lastAct.get(q.id) === espera[id], lastAct.get(q.id));
        check(`${id}: fere os dois, com força de técnica`, id === "revoada" ? dano.every((d) => d > 4) && dano[0] + dano[1] > 14 : id === "mil_reflexos" ? dano[0] > 8 && dano[1] > 5 : dano.every((d) => d > 8), dano.map((d) => d.toFixed(1)).join(" e "));
        check(`${id}: gasta stamina e entra em recarga`, gasto > 0 && (r.cd.get(id) ?? 0) > system.currentTick, `${gasto}`);
        check(`${id}: fica no piso`, Math.abs(q.location.y - Y) < 0.2, `subiu ${alto.toFixed(1)}, andou ${andou.toFixed(1)}`);
        if (id === "queda_estrela") check("queda: salta alto e não se machuca", alto > 2 && hp.currentValue >= 10, `vida ${hp.currentValue}`);
        if (id === "primeira_luz") check("aurora: cura", hp.currentValue >= 14, `vida ${hp.currentValue}`);
        if (id === "jardim_suplicante") check("rosa: devolve vida", hp.currentValue >= 15, `vida ${hp.currentValue}`);
        log("[simartes] ARSENAL", id, "dano", dano.map((d) => d.toFixed(1)).join("/"), "vida extra", String(es[0].isValid ? es[0].getDynamicProperty("fendas:hpmul") : "-"));
        s.isSneaking = false;
        for (const e of es) if (e.isValid) e.remove();
        hp.resetToMaxValue();
        await wait(10);
      }
      // ---- Cinzas de Guerra e técnicas de lâmina e lança ----
      const cinzas: [string, string, string, number][] = [
        ["giro_lamina", "minecraft:iron_axe", "arte_giro", 2.5],
        ["investida", "minecraft:iron_sword", "arte_investida", 3.5],
        ["pisotao", "fendas:alabarda_ferro", "arte_pisao", 3],
        ["fio_execucao", "minecraft:iron_sword", "arte_execucao", 2.4],
        ["fenda_terrestre", "fendas:maca_ferro", "arte_fenda", 4],
        ["lamina_vendaval", "minecraft:iron_sword", "arte_vendaval", 2.5],
        ["investida_perfurante", "fendas:gale_spear", "arte_perfura", 4],
        ["lanca_gancho", "fendas:gale_spear", "arte_gancho", 6],
        ["chuva_flechas", "minecraft:bow", "arte_chuva", 7],
        ["passo_fantasma", "minecraft:iron_sword", "arte_passo", 3.5],
        ["machado_giratorio", "minecraft:iron_axe", "arte_disco", 5],
        ["danca_sombras", "fendas:adaga_ferro", "arte_sombras", 2.5],
        ["marca_carrasco", "fendas:adaga_ferro", "arte_marca", 2.4],
        ["lua_cheia", "fendas:alabarda_ferro", "arte_lua", 4],
        ["salto_dragao", "fendas:alabarda_ferro", "arte_dragao", 5],
        ["corte_lunar", "minecraft:iron_sword", "arte_lunar", 7],
        ["sino_quebrado", "fendas:maca_ferro", "arte_sino", 4],
        ["mil_estocadas", "fendas:gale_spear", "arte_mil", 3],
        ["mare_alta", "minecraft:trident", "arte_mare", 4],
      ];
      const dd = getData(q);
      for (const k of Object.keys(dd.attr)) (dd.attr as any)[k] = 30;
      const caras: string[] = [];
      for (const [id, arma, clipe, d] of cinzas) {
        q.teleport({ x: X + 0.5, y: Y, z: Z - 6.5 });
        const w = new ItemStack(arma, 1);
        engrave(w, id, id);
        eq.setEquipment(EquipmentSlot.Mainhand, w);
        await wait(12);
        const e = spawnMob(dim, "sentinela", { x: X + 0.5, y: Y, z: Z - 6.5 + d }, { tag: "fendas_teste" })!;
        e.addEffect("weakness", 2000, { amplifier: 10 });
        e.addEffect("slowness", 2000, { amplifier: 10 });
        await wait(4);
        s.lookAtEntity(e);
        await wait(6);
        const antes = health(e)?.currentValue ?? 0;
        r.cd.clear();
        r.exhaustedUntil = 0;
        r.livreEm = 0;
        r.st = maxSt(dd);
        const st0 = r.st;
        const de = { ...q.location };
        const d0 = Math.hypot(e.location.x - de.x, e.location.z - de.z);
        dd.abilSel = { ...(dd.abilSel ?? {}), arma: id };
        if (arma === "minecraft:bow" || arma === "minecraft:trident") castSelected(q); // o arco usa o evento do próprio item
        else tryTech(q);
        await wait(2);
        const gastou = st0 - r.st;
        let max = 0;
        for (let i = 0; i < 60; i++) {
          await wait(1);
          max = Math.max(max, dim.getEntities({ families: ["fendas_vfx"] }).length);
        }
        const dano = antes - (e.isValid ? (health(e)?.currentValue ?? 0) : 0);
        // Chuva de Flechas (0.16.3): duas flechas sempre acham o inimigo mirado, em toda vez que se usa
        if (id === "chuva_flechas") {
          const vezes: number[] = [];
          for (let v = 0; v < 6; v++) {
            if (!e.isValid) {
              vezes.push(-1);
              break;
            }
            health(e)!.resetToMaxValue();
            // as flechas empurram: sem voltar ao lugar, o alvo anda a cada chuva até cair da plataforma
            e.clearVelocity();
            e.teleport({ x: X + 0.5, y: Y, z: Z - 6.5 + d });
            await wait(2);
            s.lookAtEntity(e);
            await wait(12);
            r.cd.clear();
            Object.assign(r, { exhaustedUntil: 0, livreEm: 0, st: maxSt(dd) });
            let n = 0;
            const o = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && n++));
            const c = targetPoint(q, 28);
            const de0 = { ...e.location };
            let fim = de0;
            castSelected(q);
            for (let i = 0; i < 62; i++) {
              await wait(1);
              if (e.isValid) fim = { ...e.location };
            }
            log("[simartes] chuva", v + 1, "acertos", n, "mira a", Math.hypot(c.x - de0.x, c.z - de0.z).toFixed(2), "alvo andou", Math.hypot(fim.x - de0.x, fim.z - de0.z).toFixed(2), "altura", (fim.y - Y).toFixed(1), e.isValid ? "" : "SUMIU");
            world.afterEvents.entityHurt.unsubscribe(o);
            vezes.push(n);
          }
          // uma em cada 30, o empurrão tira o alvo de baixo da segunda (simchuva): nunca zero, e duas quase sempre
          check("chuva: nunca erra o mirado, e quase sempre são duas flechas", vezes.every((n) => n >= 1 && n <= 4) && vezes.filter((n) => n >= 2).length >= 4, vezes.join(" "));
        }
        const d1 = e.isValid ? Math.hypot(e.location.x - q.location.x, e.location.z - q.location.z) : 0;
        caras.push(`${id} ${dano.toFixed(1)}`);
        if (id === "lamina_vendaval") check("vendaval: os três cortes somam, sem exagero", dano > 7 && dano < 12, dano.toFixed(1));
        check(`cinza ${id}`, dano > 0 && gastou > 0 && max >= 2 && lastAct.get(q.id) === clipe, `dano ${dano.toFixed(1)}, stamina ${gastou}, até ${max} efeitos, ${lastAct.get(q.id)}`);
        if (id === "lanca_gancho") check("gancho: puxa o alvo", d1 < d0 - 1.5, `${d0.toFixed(1)} > ${d1.toFixed(1)}`);
        if (e.isValid) e.remove();
        await wait(25);
      }
      // ---- as que não ferem na hora: grito, contra-golpe, fúria e o estouro da marca ----
      {
        const usa = async (id: string, arma: string) => {
          const w = new ItemStack(arma, 1);
          engrave(w, id, id);
          eq.setEquipment(EquipmentSlot.Mainhand, w);
          await wait(8);
          r.cd.clear();
          Object.assign(r, { exhaustedUntil: 0, livreEm: 0, st: maxSt(dd) });
          dd.abilSel = { ...(dd.abilSel ?? {}), arma: id };
          tryTech(q);
          await wait(2);
        };
        q.teleport({ x: X + 0.5, y: Y, z: Z - 6.5 });
        const e = spawnMob(dim, "sentinela", { x: X + 0.5, y: Y, z: Z - 4 }, { tag: "fendas_teste" })!;
        e.addEffect("slowness", 2000, { amplifier: 10 });
        await wait(10);
        s.lookAtEntity(e);
        const poe = () => {
          q.teleport({ x: X + 0.5, y: Y, z: Z - 6.5 });
          e.teleport({ x: X + 0.5, y: Y, z: Z - 4 });
          health(e)?.resetToMaxValue();
        };
        const tira = async (d: number, fica = false) => {
          if (!fica) poe();
          await wait(14);
          const h0 = health(e)!.currentValue;
          dealDamage(e, d, q, "entityAttack");
          await wait(1);
          return h0 - health(e)!.currentValue;
        };
        eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
        const seco = await tira(4);
        await usa("grito_guerra", "minecraft:iron_sword");
        await wait(12);
        const comGrito = await tira(4);
        check("grito: +20% de dano", Math.abs(comGrito / seco - 1.2) < 0.08, `${seco.toFixed(2)} > ${comGrito.toFixed(2)}`);
        cinzasTeste.grito.delete(q.id);
        await wait(20);
        await usa("contra_golpe", "minecraft:iron_sword");
        poe();
        health(q)?.resetToMaxValue();
        const v0 = health(q)!.currentValue, h0 = health(e)!.currentValue;
        dealDamage(q, 6, e, "entityAttack");
        await wait(12);
        check("contra-golpe: não fere e devolve", (health(q)?.currentValue ?? 0) >= v0 && health(e)!.currentValue < h0 - 1 && lastAct.get(q.id) === "arte_revide", `vida ${v0} > ${health(q)?.currentValue}, alvo -${(h0 - health(e)!.currentValue).toFixed(1)}, ${lastAct.get(q.id)}`);
        await wait(20);
        health(e)?.resetToMaxValue();
        await usa("furia_lenhador", "minecraft:iron_axe");
        await wait(12);
        const f: number[] = [];
        for (let i = 0; i < 4; i++) f.push(await tira(3));
        check("fúria: cada acerto bate mais", f[1] > f[0] && f[2] > f[1] && f[3] > f[2], f.map((x) => x.toFixed(2)).join(" "));
        cinzasTeste.furia.delete(q.id);
        health(e)?.resetToMaxValue();
        cinzasTeste.marcas.set(e.id, { dono: q.id, ate: system.currentTick + 100, dano: 12 });
        poe();
        cinzasTeste.marcas.set(e.id, { dono: q.id, ate: system.currentTick + 100, dano: 12 });
        // espera ANTES de ir para as costas: nos 14 ticks do intervalo de dano o inimigo se virava, e a marca não estourava
        await wait(14);
        const v = e.getViewDirection();
        const l = Math.hypot(v.x, v.z) || 1;
        q.teleport({ x: e.location.x - (v.x / l) * 1.6, y: Y, z: e.location.z - (v.z / l) * 1.6 });
        const hm = health(e)!.currentValue;
        dealDamage(e, 3, q, "entityAttack");
        await wait(1);
        const costas = hm - (e.isValid ? health(e)!.currentValue : 0);
        check("marca: estoura pelas costas", costas > 6 && !cinzasTeste.marcas.has(e.id), costas.toFixed(2));
        if (e.isValid) e.remove();
        await wait(20);
      }
      check("cinzas: nenhum efeito sobra", dim.getEntities({ families: ["fendas_vfx"] }).length === 0);
      {
        const inv = q.getComponent("minecraft:inventory")!.container;
        inv.clearAll();
        const da = getData(q);
        const antes = { ...da.attr };
        for (const k of Object.keys(da.attr)) (da.attr as any)[k] = 1;
        eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:alabarda_ferro", 1));
        const barra = canUse(q, "pisotao").why;
        kitCinzas(q);
        eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:alabarda_ferro", 1));
        const solta = canUse(q, "pisotao").why;
        check("requisito barra sem o kit e libera com ele", !!barra && !solta, `${barra} | ${solta}`);
        semRequisito.delete(q.id);
        Object.assign(da.attr, antes);
        const ruins: string[] = [];
        let tipo = "";
        const nomes: Record<string, string> = { melee: "qualquer", sword: "espada", axe: "machado", dagger: "adaga", halberd: "alabarda", mace: "maça", katana: "katana", shortsword: "curta", hatchet: "machadinha", gauntlet: "luvas", greatsword: "espadona", spear: "lança", trident: "tridente", scythe: "foice", gun: "fogo" };
        for (const [id, arma] of [...KIT_CINZAS].sort((a, b) => SKILLS[a[0]].weapon!.localeCompare(SKILLS[b[0]].weapon!))) {
          if (SKILLS[id].weapon !== tipo) {
            tipo = SKILLS[id].weapon!;
            inv.clearAll();
            kitCinzas(q, nomes[tipo]);
          }
          let slot = -1;
          for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === arma && weaponArt(inv.getItem(i)) === id) slot = i;
          if (slot < 0) {
            ruins.push(`${id}: sem arma`);
            continue;
          }
          eq.setEquipment(EquipmentSlot.Mainhand, inv.getItem(slot)!);
          if (!abilitiesFor(q).some((x) => x.id === id)) ruins.push(id);
        }
        check("kit de Cinzas: todas as armas trazem a técnica", ruins.length === 0, ruins.join(", "));
        check("kit de Cinzas: ensina as duas técnicas", ["lamina_vendaval", "investida_perfurante"].every((x) => getData(q).learned!.includes(x)));
        inv.clearAll();
      }
      const it = new ItemStack("fendas:celeste_sword", 1);
      engrave(it, "giro_lamina", "Giro da Lâmina");
      eq.setEquipment(EquipmentSlot.Mainhand, it);
      await wait(3);
      const lista = abilitiesFor(q).map((a) => a.id);
      const a1 = selectedFor(q)?.id;
      cycleAbility(q);
      check("com Cinza gravada, as duas convivem", lista[0] === "queda_estrela" && lista[1] === "giro_lamina" && selectedFor(q)?.id !== a1, `${lista.join()} | ${a1} > ${selectedFor(q)?.id}`);
      // os jatos da Espinha do Dragão saem da ponta da lança, mais de 2 blocos à frente dos pés
      for (const act of ["sp_c1", "sp_fin", "sp_heavy", "sp_dragao"]) {
        const t = pontaDaLanca(q, act);
        const d = t ? Math.hypot(t.x - q.location.x, t.z - q.location.z) : 0;
        check(`${act}: jato nasce na ponta da lança`, d > 2 && d < 3.2 && t!.y - q.location.y > 0.4 && t!.y - q.location.y < 1.9, `${d.toFixed(2)} à frente`);
      }
      eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
      await wait(3);
      check("espada comum não tem técnica própria", !abilitiesFor(q).some((a) => PROPRIAS[a.id]));
    });
  } catch (e) {
    fails++;
    log("FALHA [simartes] erro", String(e), (e as Error)?.stack ?? "");
  }
  try {
    (p as any)?.disconnect?.();
  } catch {}
  log(`===== SIM (artes) ${fails ? "FALHOU " + fails : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simartes") void run();
});
