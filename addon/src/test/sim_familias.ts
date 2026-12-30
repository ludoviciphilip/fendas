/** 0.16.10: as famílias de inimigos (IA, golpes, guarda, tiros, líderes e bandos). scriptevent fendas:simfamilias (SÓ no mundo
 *  de teste). Quem ainda não tem modelo é pulado com aviso; linhas "[dano]" são medição para o relatório. */
import { BlockVolume, Entity, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { addPostureExt, getMarks } from "../combat/combat";
import { activeProjectiles } from "../combat/projectiles";
import { setClass } from "../combat/state";
import { dealDamage, distXZ, health, living, log, now } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { DISSIDENTES } from "../world/dissidentes_dados";
import { BANDOS, ENEMY_KINDS, bandosPara, iaTeste, spawnBando } from "../world/enemies";
import { familiasTeste } from "../world/familias";
import { GUARDA_INI, fechada, guardaInimigoTeste } from "../world/guarda_inimigos";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";
import { ate, vesteFerro, wait } from "./reitor_util";

const IDS = ["desbotado_manto", "sem_volta_abutre", "quebra_jura_casulo", "carcereiro_besteiro", "oco_catapulta",
  "procissao_andarilho", "procissao_lanterneiro", "procissao_carregador", "procissao_guia",
  "mare_marujo", "mare_arpoador", "mare_casco", "mare_capitao"];
const TAG = "fendas_teste";
/** nenhum golpe tira mais que isto do guerreiro de ferro */
const TETO = 13;

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simfamilias]", n, x ? "— " + x : ""));
  log("----- sim familias começou -----");
  const tem = IDS.filter((id) => id in DISSIDENTES);
  for (const id of IDS) if (!(id in DISSIDENTES)) log("AVISO [simfamilias] sem modelo, pulado:", id);
  log(`[simfamilias] testados: ${tem.length} de ${IDS.length}`);
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X - 3000, 200, TEST_ZONE_Z + 2800];
  const c = { x: X + 0.5, y: Y, z: Z + 0.5 };
  const nascia = world.gameRules.doMobSpawning;
  world.gameRules.doMobSpawning = false;
  let varre = 0;
  try {
    await withArea(dim, "simfam", { x: X - 24, y: Y - 2, z: Z - 24 }, { x: X + 24, y: Y + 8, z: Z + 24 }, async () => {
      await wait(20);
      const caixa = (a: number, b: number, d: number, e: number, y1: number, y2: number, bloco: string) => dim.fillBlocks(new BlockVolume({ x: X + a, y: Y + y1, z: Z + b }, { x: X + d, y: Y + y2, z: Z + e }), bloco);
      const chao = () => {
        for (let dx = -22; dx <= 22; dx++) {
          caixa(dx, -22, dx, 22, 0, 6, "minecraft:air");
          caixa(dx, -22, dx, 22, -1, -1, "minecraft:stone");
        }
        for (const [a, b, d, e] of [[-23, -23, 23, -23], [-23, 23, 23, 23], [-23, -22, -23, 22], [23, -22, 23, 22]]) caixa(a, b, d, e, -1, 6, "minecraft:barrier");
      };
      chao();
      varre = system.runInterval(() => {
        for (const m of dim.getEntities({ families: ["monster"], location: c, maxDistance: 40 })) if (!m.hasTag(TAG)) m.remove();
      }, 2);
      const p = spawnSimulatedPlayer({ dimension: dim, x: c.x, y: c.y, z: c.z }, "Familia" + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
      p.addTag(TAG);
      await wait(30);
      setClass(p, "guerreiro");
      vesteFerro(p);
      const cura = () => health(p)!.resetToMaxValue();
      const hp = () => health(p)!.currentValue;
      /** o que cada bicho tirou do boneco, golpe a golpe */
      let levou: { quem: string; dano: number; t: number }[] = [];
      const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
        const f = ev.damageSource.damagingEntity;
        if (ev.hurtEntity.id === p.id && f) levou.push({ quem: f.id, dano: ev.damage, t: now() });
      });
      const limpa = async () => {
        for (const e of dim.getEntities({ tags: ["fendas_mob"], location: c, maxDistance: 60 })) e.remove();
        await wait(6);
        iaTeste.so.clear();
        iaTeste.pausa.clear();
        p.teleport(c);
        cura();
        levou = [];
      };
      const em = (dx: number, dz: number, dy = 0) => ({ x: c.x + dx, y: c.y + dy, z: c.z + dz });
      const nasce = (id: string, dz: number, dx = 0) => spawnMob(dim, id, em(dx, dz), { tag: TAG })!;
      const acao = (e: Entity) => Number(e.getProperty("fendas:acao"));
      const prende = (e: Entity) => e.addEffect("slowness", 4000, { amplifier: 250, showParticles: false });
      /** espera o boneco apanhar, curando-o para não morrer no meio */
      const apanha = (e: Entity, max = 400) => ate(() => {
        if (hp() < 8) cura();
        return levou.some((l) => l.quem === e.id);
      }, max);

      // ================ cada criatura, cada golpe ================
      for (const id of tem) {
        const d = DISSIDENTES[id];
        check(`${id}: entra em /fendas:invocar`, ENEMY_KINDS.includes(id));
        const golpes = [{ nome: d.kind as string, i: 0, windup: 1, kind: d.kind as string, range: d.radius && d.kind === "aoe" ? d.radius : d.range }];
        if (d.segundo) golpes.push({ nome: "perto", i: 1, windup: 9, kind: "melee", range: d.segundo.range });
        if (d.especial) golpes.push({ nome: d.especial.kind, i: golpes.length, windup: 14, kind: d.especial.kind, range: d.especial.radius || d.especial.range });
        // aproxima
        await limpa();
        let e = nasce(id, 15);
        check(`${id}: nasce`, !!e);
        if (!e) continue;
        const perto = await ate(() => (hp() < 8 && cura(), distXZ(e.location, p.location) <= (d.tiro ? d.range : golpes[0].range) + 0.6), 300, 4);
        check(`${id}: aproxima`, perto, `a ${distXZ(e.location, p.location).toFixed(1)}`);
        for (const g of golpes) {
          const dz = g.kind === "ranged" || g.kind === "arco" ? 10 : g.kind === "linha" ? 7 : Math.max(2, Math.min(2.6, g.range - 1));
          const nome = `${id} (${g.nome})`;
          // parado
          await limpa();
          e = nasce(id, dz);
          iaTeste.so.set(e.id, g.i);
          const vistos = new Set<number>();
          const olha = system.runInterval(() => e.isValid && vistos.add(acao(e)), 1);
          const levouGolpe = await apanha(e);
          await wait(30);
          system.clearRun(olha);
          const danos = levou.filter((l) => l.quem === e.id).map((l) => l.dano);
          check(`${nome}: prepara`, vistos.has(g.windup), [...vistos].join(","));
          check(`${nome}: acerta quem fica parado`, levouGolpe, danos.map((q) => q.toFixed(1)).join("+"));
          if (danos.length) {
            log(`[dano] ${nome}: maior ${Math.max(...danos).toFixed(1)}, medidos ${danos.map((q) => q.toFixed(1)).join("+")} (guerreiro de ferro, vida ${health(p)!.effectiveMax})`);
            check(`${nome}: dentro do teto`, Math.max(...danos) <= TETO, Math.max(...danos).toFixed(1));
          }
          // saindo
          await limpa();
          e = nasce(id, dz);
          iaTeste.so.set(e.id, g.i);
          const armou = await ate(() => e.isValid && acao(e) === g.windup, 400, 1);
          if (g.kind === "ranged") {
            const antes = activeProjectiles();
            await ate(() => activeProjectiles() > antes, 100, 1);
            p.teleport(em(5, 0));
          } else if (g.kind === "arco") p.teleport(em(6, 0));
          else if (g.kind === "linha") p.teleport(em(4, 0));
          else p.teleport(em(0, -10));
          iaTeste.pausa.add(e.id); // termina o golpe em curso e não começa outro
          await ate(() => e.isValid && acao(e) === 0, 200);
          await wait(40);
          const pegou = levou.filter((l) => l.quem === e.id);
          check(`${nome}: erra quem sai`, armou && !pegou.length, pegou.map((l) => l.dano.toFixed(1)).join("+"));
          if (g.kind === "onda") {
            // saltando: fica no ar quando a onda passa, sem sair da área
            await limpa();
            e = nasce(id, dz);
            iaTeste.so.set(e.id, g.i);
            await ate(() => e.isValid && acao(e) === 15, 400, 1);
            iaTeste.pausa.add(e.id);
            // salto de verdade: teleportado no ar, o boneco ainda conta como no chão
            const ar: string[] = [];
            const pulou = (p as unknown as { jump(): boolean }).jump();
            for (let i = 0; i < 20; i++) {
              ar.push(`${p.isOnGround ? "c" : "a"}${(p.location.y - c.y).toFixed(1)}`);
              await wait(1);
            }
            check(`${nome}: erra quem salta`, pulou && !levou.some((l) => l.quem === e.id), `pulou ${pulou}, dano ${levou.map((l) => l.dano.toFixed(1)).join("+") || 0}, ${ar.join(" ")}`);
          }
        }
      }

      // ================ guarda ================
      for (const id of tem) {
        const d = DISSIDENTES[id];
        if (!d.guarda) continue;
        await limpa();
        await wait(60); // o tiro do protetor anterior deixa de contar
        const e = nasce(id, 3);
        iaTeste.so.set(e.id, 0);
        await wait(50);
        check(`${id}: sozinho e sem tiro não ergue`, !fechada(e));
        const levanta = async () => {
          p.teleport(c);
          return ate(() => (guardaInimigoTeste.atirou(p), cura(), fechada(e)), 260, 1);
        };
        check(`${id}: ergue quando o jogador atira`, await levanta(), `ação ${acao(e)}`);
        await wait(6);
        check(`${id}: pose da guarda`, acao(e) === 12, `${acao(e)}`);
        const vida = () => health(e)!.currentValue;
        const mul = () => Number(e.getDynamicProperty("fendas:hpmul") ?? 1);
        /** quanto da vida (como o jogador a sente) um golpe de 6 tirou */
        const bate = async (causa: string, miudo = false) => {
          const h = vida();
          dealDamage(e, 6, p, causa, undefined, miudo);
          await wait(2);
          const foi = (h - vida()) * mul();
          health(e)!.resetToMaxValue();
          return foi;
        };
        const casulo = !!d.guarda.volta;
        const limite = casulo ? 1.5 : 0.01;
        for (const [nome, causa, miudo] of [["golpe", "entityAttack", false], ["tiro", "projectile", false], ["magia", "magic", false], ["pulso de magia", "magic", true]] as const) {
          getMarks(e).post = 0;
          if (!fechada(e)) await levanta();
          const foi = await bate(causa, miudo);
          check(`${id}: a guarda segura ${nome} de frente`, foi <= limite, foi.toFixed(2));
        }
        if (!fechada(e)) await levanta();
        const flecha = dim.spawnEntity("minecraft:arrow", em(0, 0.5, 6));
        const h0 = vida();
        e.applyDamage(6, { damagingProjectile: flecha, damagingEntity: p });
        await wait(2);
        check(`${id}: a guarda segura flecha de frente`, (h0 - vida()) * mul() <= limite, ((h0 - vida()) * mul()).toFixed(2));
        if (flecha.isValid) flecha.remove();
        health(e)!.resetToMaxValue();
        getMarks(e).post = 0;
        const poe = (frente: number) => {
          const g = guardaInimigoTeste.estado(e)!;
          const r = (g.guinada * Math.PI) / 180;
          return { x: e.location.x - Math.sin(r) * frente, y: c.y, z: e.location.z + Math.cos(r) * frente };
        };
        if (!fechada(e)) await levanta();
        p.teleport(poe(-2));
        const costas = await bate("entityAttack");
        check(`${id}: ${casulo ? "segura também por trás" : "pelas costas o dano passa"}`, casulo ? costas <= limite : costas > 3, costas.toFixed(2));
        // cansa: abre sozinha e não volta na hora, mesmo com o jogador atirando. Conta a partir de uma guarda nova
        await ate(() => !fechada(e), 200);
        await wait(GUARDA_INI.sai + 8);
        await levanta();
        await wait(GUARDA_INI.fica + GUARDA_INI.sai + 4);
        guardaInimigoTeste.atirou(p);
        check(`${id}: a guarda abre sozinha`, !fechada(e));
        const passou = await bate("entityAttack");
        check(`${id}: aberta, leva dano de frente`, passou > 3, passou.toFixed(2));
        let fechou = false;
        for (let i = 0; i < GUARDA_INI.pausa - 30; i += 4) {
          guardaInimigoTeste.atirou(p);
          cura();
          await wait(4);
          fechou ||= fechada(e);
        }
        check(`${id}: há pausa entre uma guarda e outra`, !fechou);
        // quebra
        await levanta();
        let golpes = 0;
        while (golpes < 14 && now() >= getMarks(e).stunUntil) {
          dealDamage(e, 6, p, "entityAttack");
          golpes++;
          await wait(2);
        }
        check(`${id}: golpes na guarda quebram a postura`, now() < getMarks(e).stunUntil && !fechada(e), `${golpes} golpes`);
        // o golpe que quebrou a guarda pode ter passado: sem este intervalo o jogo ignora o próximo
        const jaPassou = health(e)!.effectiveMax - vida();
        await wait(12);
        health(e)!.resetToMaxValue();
        const falta = getMarks(e).stunUntil - now();
        const exposto = await bate("entityAttack");
        check(`${id}: quebrado, fica exposto`, falta > 0 && exposto > 3, `${exposto.toFixed(2)}, ainda exposto por ${falta} ticks, dano no golpe anterior ${jaPassou.toFixed(2)}`);
        // quem está atrás
        if (d.guarda.atras) {
          await limpa();
          const g2 = nasce(id, 4);
          prende(g2);
          iaTeste.so.set(g2.id, 0);
          await ate(() => (guardaInimigoTeste.atirou(p), fechada(g2)), 260, 1);
          const amigo = nasce("desbotado_lamina" in DISSIDENTES ? "desbotado_lamina" : id, 6.5);
          prende(amigo);
          iaTeste.pausa.add(amigo.id);
          await wait(2);
          if (!fechada(g2)) await ate(() => (guardaInimigoTeste.atirou(p), fechada(g2)), 260, 1);
          const fere = async (causa: string) => {
            const h = health(amigo)!.currentValue;
            dealDamage(amigo, 4, p, causa);
            await wait(2);
            const foi = h - health(amigo)!.currentValue;
            health(amigo)!.resetToMaxValue();
            return foi;
          };
          for (const causa of ["magic", "projectile"]) {
            const foi = await fere(causa);
            check(`${id}: protege o aliado atrás (${causa})`, foi < 0.01, foi.toFixed(2));
          }
          p.teleport(em(0, 8));
          const porTras = await fere("magic");
          check(`${id}: pelo lado do aliado o tiro passa`, porTras > 0.5, porTras.toFixed(2));
          p.teleport(em(1.5, 6.5));
          await wait(12); // o tiro acima acabou de ferir o aliado
          if (!fechada(g2)) await ate(() => (guardaInimigoTeste.atirou(p), fechada(g2)), 260, 1);
          const guardado = fechada(g2);
          const dePerto = await fere("entityAttack");
          check(`${id}: golpe de perto no aliado passa`, guardado && dePerto > 0.5, `${dePerto.toFixed(2)}, guarda erguida ${guardado}`);
        }
      }

      // ================ atiradores ================
      for (const id of tem) {
        const t = DISSIDENTES[id].tiro;
        if (!t) continue;
        await limpa();
        let e = nasce(id, 3);
        iaTeste.pausa.add(e.id);
        await wait(80);
        check(`${id}: toma distância de quem cola`, distXZ(e.location, p.location) > 4, distXZ(e.location, p.location).toFixed(1));
        if (t.lento) {
          await limpa();
          e = nasce(id, 10);
          prende(e);
          await apanha(e);
          iaTeste.pausa.add(e.id);
          await wait(2);
          const q = p.getEffect("slowness");
          check(`${id}: deixa lento por pouco tempo`, !!q && q.duration <= 40, q ? `${q.duration} ticks, grau ${q.amplifier}` : "nenhum");
          await wait(60);
          check(`${id}: a lentidão acaba`, !p.getEffect("slowness"));
        }
        if (t.poca) {
          await limpa();
          e = nasce(id, 10);
          prende(e);
          await apanha(e);
          iaTeste.pausa.add(e.id);
          await wait(2);
          check(`${id}: deixa uma poça só`, familiasTeste.perigos(e.id, "poca") === 1, `${familiasTeste.perigos(e.id, "poca")}`);
          p.teleport(em(8, 0));
          await wait(80);
          check(`${id}: a poça some`, familiasTeste.perigos(e.id, "poca") === 0);
        }
        if (t.min) {
          await limpa();
          e = nasce(id, 4.5);
          prende(e);
          let armou = false;
          for (let i = 0; i < 100; i += 2) {
            await wait(2);
            armou ||= acao(e) === 1 || familiasTeste.perigos(e.id, "brasa") > 0;
          }
          check(`${id}: não atira de perto`, !armou);
        }
      }
      if (tem.includes("carcereiro_besteiro") && tem.includes("mare_arpoador")) {
        await limpa();
        const a = nasce("carcereiro_besteiro", 10, -1.5), b = nasce("mare_arpoador", 10, 1.5);
        prende(a);
        prende(b);
        for (let i = 0; i < 300; i += 4) {
          await wait(4);
          if (hp() < 10) cura();
        }
        const t = levou.filter((l) => l.quem === a.id || l.quem === b.id).map((l) => l.t);
        const menor = Math.min(999, ...t.slice(1).map((v, i) => v - t[i]));
        check("dois atiradores não acertam juntos", t.length >= 3 && menor >= 10, `${t.length} tiros, menor intervalo ${menor} ticks`);
      }

      // ================ nada sobra depois da morte ================
      for (const id of tem) {
        const d = DISSIDENTES[id];
        if (!d.tiro && !d.especial) continue;
        await limpa();
        const e = nasce(id, d.especial ? 6 : 10);
        prende(e);
        if (d.especial) iaTeste.so.set(e.id, d.segundo ? 2 : 1);
        const eid = e.id;
        if (d.especial) await ate(() => !!familiasTeste.marca(eid), 300, 1);
        else if (d.tiro!.forma === "brasa") await ate(() => familiasTeste.perigos(eid, "brasa") > 0, 300, 1);
        else {
          const antes = activeProjectiles();
          await ate(() => activeProjectiles() > antes, 300, 1);
        }
        levou = [];
        e.kill();
        await wait(50);
        const avisos = dim.getEntities({ location: c, maxDistance: 40 }).filter((x) => /_aviso|_linha|fm_poca|fm_tornozelo|fm_quebrada/.test(x.typeId)).map((x) => x.typeId);
        check(`${id}: morre sem deixar nada`, !familiasTeste.perigos(eid) && !familiasTeste.marca(eid) && !avisos.length && !levou.length, `${familiasTeste.perigos(eid)} perigos, ${avisos.join()} ${levou.map((l) => l.dano.toFixed(1)).join("+")}`);
      }

      // ================ bandos ================
      await limpa();
      const faz = (id: string, spot: Vector3, vezes: number) => {
        const todos: string[][] = [];
        let fora = 0;
        for (let i = 0; i < vezes; i++) {
          const L = spawnBando(dim, id, spot, TAG);
          todos.push(L.map((e) => e.typeId.slice(7)));
          for (const e of L) {
            const b = dim.getBlock({ x: Math.floor(e.location.x), y: Math.floor(e.location.y) - 1, z: Math.floor(e.location.z) });
            if (!b || b.isAir || b.isLiquid) fora++;
            e.remove();
          }
        }
        return { todos, fora };
      };
      for (const [id, b] of Object.entries(BANDOS)) {
        if (!b.comuns.every((q) => q in DISSIDENTES)) {
          log("AVISO [simfamilias] bando sem modelo, pulado:", id);
          continue;
        }
        const { todos, fora } = faz(id, em(6, 6), 40);
        await wait(2);
        const conta = (L: string[], q?: string) => L.filter((k) => k === q).length;
        const ok = todos.every((L) => L.length >= 2 && L.length <= 3 && conta(L, b.forte) <= 1 && conta(L, b.protetor) <= 1 && conta(L, b.atirador) <= 1 && L.some((k) => b.comuns.includes(k)));
        check(`bando ${id}: composição`, ok, todos.slice(0, 4).map((L) => L.join("+")).join(" | "));
        for (const papel of [b.protetor, b.atirador])
          if (papel && papel in DISSIDENTES) check(`bando ${id}: ${papel} aparece`, todos.some((L) => L.includes(papel)));
        check(`bando ${id}: nasce no chão`, !fora, `${fora}`);
      }
      if ("mare_marujo" in DISSIDENTES) {
        caixa(-22, 7, 22, 22, -1, -1, "minecraft:water");
        const { todos, fora } = faz("mare", em(0, 6), 20);
        check("bando mare: à beira d'água ninguém nasce nela", !fora && todos.every((L) => L.length >= 2), `${fora} na água`);
        chao();
        check("maré: praia e mangue de dia, nunca praia de neve nem oceano", ["beach", "stone_beach", "mangrove_swamp"].every((q) => bandosPara("minecraft:" + q, false).includes("mare")) && !bandosPara("minecraft:cold_beach", false).includes("mare") && !bandosPara("minecraft:ocean", false).includes("mare") && !bandosPara("minecraft:beach", true).includes("mare"));
      }
      if ("procissao_andarilho" in DISSIDENTES)
        check("procissão: neve de noite", ["ice_plains", "cold_taiga", "grove", "snowy_slopes", "frozen_peaks", "jagged_peaks", "ice_mountains"].every((q) => bandosPara("minecraft:" + q, true).includes("procissao")) && !bandosPara("minecraft:ice_plains", false).includes("procissao") && !bandosPara("minecraft:plains", true).includes("procissao"));

      world.afterEvents.entityHurt.unsubscribe(ouve);
      await limpa();
      (p as unknown as { disconnect(): void }).disconnect();
    });
  } catch (e) {
    fails++;
    log("ERRO [simfamilias]", String(e), (e as Error).stack ?? "");
  } finally {
    if (varre) system.clearRun(varre);
    world.gameRules.doMobSpawning = nascia;
    iaTeste.so.clear();
    iaTeste.pausa.clear();
  }
  log(`===== SIM (familias) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simfamilias") run().catch((e) => log("===== SIM (familias) FALHOU", String(e)));
});
