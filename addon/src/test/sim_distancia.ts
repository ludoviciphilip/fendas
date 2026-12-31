/** Arcos, armas de fogo e Cinzas do arco. scriptevent fendas:simdistancia */
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { castSelected } from "../classes/abilities";
import { engrave } from "../build/memory";
import { lastAct } from "../combat/anim";
import { dispara, olhoFalcao, soltaFlecha, tiroTeste } from "../combat/distancia";
import { aimDir, lockTarget, toggleLock } from "../combat/lockon";
import { getRT, maxSt, setClass } from "../combat/state";
import { TIROS } from "../combat/tiro_dados";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { vfx } from "../core/vfx";
import { onItemUse } from "../main";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simdistancia]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 900, 220, TEST_ZONE_Z + 500];
  let q: Player | undefined;
  // quem nasce ou cai na plataforma empurra o boneco e o alvo e entra na frente do tiro: sai, e o registro diz quem era
  let intrusos = 0;
  const vigia = system.runInterval(() => {
    try {
      for (const m of dim.getEntities({ location: { x: X, y: Y, z: Z }, maxDistance: 45 })) {
        if (m.typeId === "minecraft:player" || m.hasTag("fendas_teste") || m.typeId === "fendas:oco_colosso" || !m.getComponent("minecraft:health")) continue;
        if (!m.typeId.startsWith("minecraft:") && !m.matches({ families: ["monster"] })) continue; // cão de caça e afins são do teste
        intrusos++;
        log("[simdistancia] INTRUSO", m.typeId, `${(m.location.x - X).toFixed(1)},${(m.location.y - Y).toFixed(1)},${(m.location.z - Z).toFixed(1)}`);
        m.remove();
      }
    } catch {}
  }, 2);
  const ferido = world.afterEvents.entityHurt.subscribe((ev) => {
    if (q && ev.hurtEntity.id === q.id) log("[simdistancia] BONECO FERIDO", ev.damageSource.cause, ev.damageSource.damagingEntity?.typeId ?? "-", ev.damage.toFixed(1));
  });
  try {
    await withArea(dim, "simdist", { x: X - 14, y: Y - 2, z: Z - 14 }, { x: X + 14, y: Y + 8, z: Z + 14 }, async () => {
      await wait(20);
      for (let x = -12; x <= 12; x++) for (let z = -12; z <= 12; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 9.5 }, "Cacador" + (system.currentTick % 1000), GameMode.Survival);
      const p = (q = s as unknown as Player);
      await wait(20);
      setClass(p, "guerreiro");
      const d = getData(p);
      const r = getRT(p);
      const eq = p.getComponent("minecraft:equippable")!;
      const inv = p.getComponent("minecraft:inventory")!.container;
      inv.clearAll();
      p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
      const novo = async (z = 0, x = 0): Promise<Entity> => {
        const e = spawnMob(dim, "sentinela", { x: X + 0.5 + x, y: Y, z: Z + z }, { tag: "fendas_teste" })!;
        e.addEffect("slowness", 20000, { amplifier: 10, showParticles: false });
        await wait(8);
        return e;
      };
      const poe = async (item: string, cinza?: string) => {
        const it = new ItemStack(item, 1);
        if (cinza) engrave(it, cinza, cinza);
        eq.setEquipment(EquipmentSlot.Mainhand, it);
        p.teleport({ x: X + 0.5, y: Y, z: Z - 9.5 });
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0 });
        r.cd.clear();
        await wait(4);
      };
      const mul = (e: Entity) => Number(e.getDynamicProperty("fendas:hpmul") ?? 1);
      const olha = (e: Entity) => s.lookAtLocation({ x: e.location.x, y: e.location.y + 1.2, z: e.location.z });
      const mede = async (e: Entity, f: () => void, t: number) => {
        health(e)!.resetToMaxValue();
        const h0 = health(e)!.currentValue, m = mul(e);
        f();
        await wait(t);
        return (h0 - (e.isValid ? (health(e)?.currentValue ?? 0) : 0)) * m;
      };

      // ---- dano por atributo e chegada das flechas ----
      for (const at of [3, 20]) {
        d.attr.for = d.attr.des = d.attr.int = at;
        const out: string[] = [];
        for (const id of Object.keys(TIROS)) {
          const T = TIROS[id];
          // o arpão puxa e a granada demora: os dois são medidos na simdistancia2
          if (T.modo === "arpao" || T.modo === "morteiro") continue;
          const e = await novo(T.cone ? -6.5 : -2);
          await poe(id);
          olha(e);
          await wait(4);
          let dano = 0;
          let como = ""; // raro e ainda sem causa: um tiro que não fere (1 em 30/12; 720 iguais no simsondatiro acertaram)
          if (T.puxa) {
            inv.addItem(new ItemStack("minecraft:arrow", 4));
            dano = await mede(e, () => soltaFlecha(p, id, 1), 14);
          } else {
            tiroTeste.carga.set(tiroTeste.k(p, id), T.pente!);
            // o virote da besta é mais lento que a bala
            const o = p.getHeadLocation(), v = p.getViewDirection();
            const alvo = { x: e.location.x - o.x, y: e.location.y + 1.2 - o.y, z: e.location.z - o.z };
            const torta = (Math.acos(Math.min(1, (alvo.x * v.x + alvo.y * v.y + alvo.z * v.z) / Math.hypot(alvo.x, alvo.y, alvo.z))) * 180) / Math.PI;
            const perto = dim.getEntities({ location: p.location, maxDistance: 14 }).filter((a) => a.id !== p.id && a.id !== e.id && a.getComponent("minecraft:health")).map((a) => a.typeId);
            let saiu = false;
            dano = await mede(e, () => void (saiu = dispara(p, id)), T.virote ? 8 : 3);
            const logo = dano;
            if (dano <= T.dano * 0.4) await wait(6);
            como = `saiu ${saiu}, mira torta ${torta.toFixed(1)}, perto [${perto.join()}], logo ${logo.toFixed(1)}, vida 6 ticks depois ${e.isValid ? health(e)?.currentValue.toFixed(1) : "-"}, etiquetas ${e.isValid ? e.getTags().join() : "-"}`;
          }
          out.push(`${T.nome} ${dano.toFixed(1)}`);
          if (at === 3) check(`${T.nome}: acerta`, dano > T.dano * 0.4, dano > T.dano * 0.4 ? dano.toFixed(1) : `${dano.toFixed(1)} | ${como}`);
          e.remove();
          await wait(6);
        }
        log("[simdistancia] DANO", at, "pontos:", out.join(", "));
      }

      // ---- efeitos no caminho não engolem a flecha ----
      {
        inv.clearAll();
        const e = await novo(-2);
        await poe("fendas:arco_curto");
        inv.addItem(new ItemStack("minecraft:arrow", 4));
        olha(e);
        await wait(4);
        for (let z = -8; z < -3; z++) for (const y of [1.2, 1.5, 1.8]) vfx(dim, "lua_cheia", { x: X + 0.5, y: Y + y, z: Z + z }, { x: 0, y: 0, z: 1 });
        const foi = await mede(e, () => soltaFlecha(p, "fendas:arco_curto", 1), 14);
        check("flecha atravessa os efeitos da luta", foi > 3, foi.toFixed(1));
        e.remove();
        await wait(20);
      }
      // ---- recarga gasta munição; sem munição não atira ----
      {
        const id = "fendas:mosquete";
        inv.clearAll();
        await poe(id);
        tiroTeste.carga.clear();
        check("sem bala não atira", !dispara(p, id) && !tiroTeste.recarga.has(p.id));
        inv.addItem(new ItemStack("fendas:bala_chumbo", 5));
        dispara(p, id);
        check("clique sem carga começa a recarregar", tiroTeste.recarga.has(p.id) && lastAct.get(p.id) === "g_recarga");
        await wait(50);
        const balas = () => { let n = 0; for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === "fendas:bala_chumbo") n += inv.getItem(i)!.amount; return n; };
        check("recarga gasta uma bala", tiroTeste.carga.get(tiroTeste.k(p, id)) === 1 && balas() === 4, `carga ${tiroTeste.carga.get(tiroTeste.k(p, id))}, balas ${balas()}`);
        onItemUse(p, id); // clique de verdade
        check("o clique dispara", lastAct.get(p.id) === "g_tiro" && tiroTeste.carga.get(tiroTeste.k(p, id)) === 0);
        await wait(16);
        check("recarrega sozinho depois do tiro", tiroTeste.recarga.has(p.id));
        await poe("fendas:pistola");
        check("trocar de arma interrompe", !tiroTeste.recarga.has(p.id));
      }

      // ---- inimigo alto e largo: o tiro acerta mirando no peito, na cabeça ou nas pernas, e passa ao lado se mirar fora ----
      for (const id of ["fendas:orgao", "fendas:mosquete"]) {
        inv.clearAll();
        await poe(id);
        const e = dim.spawnEntity("fendas:oco_colosso" as never, { x: X + 0.5, y: Y, z: Z }) as Entity;
        e.addTag("fendas_teste");
        e.addEffect("slowness", 20000, { amplifier: 250, showParticles: false });
        await wait(8);
        const { extent } = e.getAABB();
        for (const [onde, alt, lado, acerta] of [["pernas", 0.15, 0, true], ["peito", 0.55, 0, true], ["cabeça", 0.92, 0, true], ["ao lado", 0.5, extent.x + 2.5, false]] as [string, number, number, boolean][]) {
          e.teleport({ x: X + 0.5, y: Y, z: Z });
          p.teleport({ x: X + 0.5, y: Y, z: Z - 9.5 });
          p.addEffect("resistance", 60, { amplifier: 250, showParticles: false });
          s.lookAtLocation({ x: X + 0.5 + lado, y: Y + extent.y * 2 * alt, z: Z });
          await wait(6);
          Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0 });
          tiroTeste.recarga.delete(p.id);
          tiroTeste.carga.set(tiroTeste.k(p, id), 1);
          // quanto a mira ainda está fora do ponto pedido, e quem está no meio do caminho
          const torto = () => {
            const o = p.getHeadLocation(), v = p.getViewDirection();
            const q = { x: X + 0.5 + lado - o.x, y: Y + extent.y * 2 * alt - o.y, z: Z - o.z };
            return (Math.acos(Math.min(1, (q.x * v.x + q.y * v.y + q.z * v.z) / Math.hypot(q.x, q.y, q.z))) * 180) / Math.PI;
          };
          const graus = torto();
          const meio = dim.getEntities({ location: { x: X + 0.5, y: Y, z: Z - 5 }, maxDistance: 6 }).filter((q) => q.id !== p.id && q.id !== e.id && q.getComponent("minecraft:health")).map((q) => q.typeId);
          let saiu = false;
          const foi = await mede(e, () => void (saiu = dispara(p, id)), 14);
          check(`${TIROS[id].nome} em inimigo grande, mira ${onde}`, foi > 1 === acerta, `${foi.toFixed(1)} de dano, altura ${(extent.y * 2).toFixed(1)}, saiu ${saiu}, mira torta ${graus.toFixed(1)} graus, no meio: ${meio.join(",") || "ninguém"}`);
        }
        e.remove();
        await wait(6);
      }

      // ---- todo tiro tem projétil visível, que sai da arma e some ao chegar ----
      for (const [id, tipo] of [["fendas:orgao", "virote"], ["fendas:mosquete", "bala"], ["fendas:pistola", "bala"], ["fendas:rifle_bobina", "raio"], ["fendas:repetidor", "bala"], ["fendas:bacamarte", "estilha"]]) {
        inv.clearAll();
        await poe(id);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.4, z: Z + 6 });
        await wait(6);
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0 });
        tiroTeste.recarga.delete(p.id);
        tiroTeste.carga.set(tiroTeste.k(p, id), 1);
        const saiu = dispara(p, id);
        const L = dim.getEntities({ type: `fendas:vfx_tiro_${tipo}`, location: p.location, maxDistance: 5 });
        const longe = L.map((e) => Number(e.getProperty("fendas:longe")));
        check(`${TIROS[id].nome}: projétil visível`, saiu && L.length === (tipo === "estilha" ? 9 : 1) && longe.every((x) => x > 1), `${L.length} ${tipo}, vai até ${longe.map((x) => x.toFixed(0)).join(" ")}`);
        await wait(24);
        check(`${TIROS[id].nome}: o projétil some`, dim.getEntities({ type: `fendas:vfx_tiro_${tipo}` }).length === 0);
      }

      // ---- segurar o botão: o jogo avisa o começo e o fim ----
      for (const id of ["fendas:arco_curto", "fendas:repetidor"]) {
        inv.clearAll();
        await poe(id);
        inv.addItem(new ItemStack("minecraft:arrow", 8));
        inv.addItem(new ItemStack("fendas:bala_chumbo", 20));
        await poe(id);
        const e = await novo(-2);
        olha(e);
        await wait(4);
        if (TIROS[id].auto) tiroTeste.carga.set(tiroTeste.k(p, id), 24);
        const foi = await mede(e, () => void s.useItemInSlot(p.selectedSlotIndex), 20);
        s.stopUsingItem();
        const depoisDe = await mede(e, () => {}, 14);
        check(`${TIROS[id].nome}: segurar e soltar funciona`, TIROS[id].auto ? foi > 6 : lastAct.get(p.id) === "ar_solta", `segurando ${foi.toFixed(1)}, ao soltar ${depoisDe.toFixed(1)}, ${lastAct.get(p.id)}`);
        e.remove();
        await wait(6);
      }

      // ---- mira presa: a flecha vai no alvo mesmo com o olhar em outro lugar ----
      for (const id of ["fendas:arco_longo", "minecraft:bow"]) {
        inv.clearAll();
        await poe(id);
        inv.addItem(new ItemStack("minecraft:arrow", 8));
        const e = await novo(-1, 3);
        olha(e);
        await wait(6);
        if (!lockTarget(p)) toggleLock(p);
        await wait(2);
        const preso = lockTarget(p)?.id === e.id;
        s.lookAtLocation({ x: X - 8, y: Y + 3, z: Z });
        await wait(3);
        let foi: number;
        if (id === "minecraft:bow") {
          s.useItemInSlot(p.selectedSlotIndex);
          await wait(26);
          s.lookAtLocation({ x: X - 8, y: Y + 3, z: Z });
          foi = await mede(e, () => void s.stopUsingItem(), 16);
        } else foi = await mede(e, () => soltaFlecha(p, id, 1), 16);
        check(`${id}: com a mira presa a flecha acha o alvo`, preso && foi > 2, `preso ${preso}, dano ${foi.toFixed(1)}`);
        if (lockTarget(p)) toggleLock(p);
        e.remove();
        await wait(6);
      }

      // ---- Cinzas do arco ----
      d.attr.des = 30;
      const out: string[] = [];
      for (const [id, clipe] of [["flecha_estelar", "arte_estelar"], ["leque_flechas", "ar_solta"], ["flecha_ancora", "ar_solta"], ["salto_falcao", "arte_recuo"], ["cao_caca", "ar_solta"], ["flecha_partida", "arte_estelar"]]) {
        await poe("minecraft:bow", id);
        d.abilSel = { ...(d.abilSel ?? {}), arma: id };
        p.teleport({ x: X + 0.5, y: Y, z: Z - 3 }); // o salto para trás não pode sair da plataforma
        const e = await novo(2.5);
        olha(e);
        await wait(6);
        // no instante do tiro (tick 21 da Flecha Estelar): para onde a mira ia e onde cada um estava
        let cena = "";
        const xyz = (v: { x: number; y: number; z: number }) => [v.x - X, v.y - Y, v.z - Z].map((n) => n.toFixed(2)).join(",");
        const foi = await mede(e, () => {
          castSelected(p);
          system.runTimeout(() => {
            const a = aimDir(p);
            cena = `eu ${xyz(p.location)} mira ${[a.x, a.y, a.z].map((n) => n.toFixed(2)).join(",")} alvo ${e.isValid ? xyz(e.location) : "sumiu"} preso ${lockTarget(p)?.typeId ?? "não"}`;
          }, 21);
        }, 95);
        if (foi <= 3) log("[simdistancia] CENA", id, cena);
        out.push(`${id} ${foi.toFixed(1)}`);
        check(`cinza ${id}`, foi > 3 && r.cd.has(id), `${foi.toFixed(1)} de dano, ${lastAct.get(p.id)} (esperado ${clipe})`);
        if (e.isValid) e.remove();
        await wait(6);
      }
      log("[simdistancia] CINZAS", out.join(", "));
      {
        const id = "fendas:arco_longo";
        inv.clearAll();
        const e = await novo(-4);
        await poe(id);
        inv.addItem(new ItemStack("minecraft:arrow", 8));
        olha(e);
        await wait(4);
        const seco = await mede(e, () => soltaFlecha(p, id, 1), 16);
        await poe(id, "olho_falcao");
        inv.addItem(new ItemStack("minecraft:arrow", 8));
        d.abilSel = { ...(d.abilSel ?? {}), arma: "olho_falcao" };
        castSelected(p);
        await wait(20);
        e.teleport({ x: X + 0.5, y: Y, z: Z - 4 });
        olha(e);
        await wait(4);
        const com = await mede(e, () => soltaFlecha(p, id, 1), 16);
        check("olho do falcão: +50% e gasta uma carga", Math.abs(com / seco - 1.5) < 0.15 && olhoFalcao.get(p.id)?.n === 3, `${seco.toFixed(1)} > ${com.toFixed(1)}, restam ${olhoFalcao.get(p.id)?.n}`);
        e.remove();
      }
    });
  } catch (e) {
    fails++;
    log("ERRO [simdistancia]", String(e), (e as Error).stack ?? "");
  }
  system.clearRun(vigia);
  world.afterEvents.entityHurt.unsubscribe(ferido);
  log("[simdistancia] intrusos removidos:", intrusos);
  try {
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 40 })) e.remove();
    (q as unknown as { disconnect(): void })?.disconnect();
  } catch {}
  log(`===== SIM (distancia) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simdistancia") void run();
});
