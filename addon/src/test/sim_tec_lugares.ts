/** Aprendizado das técnicas de tiro, cada uma pelo caminho do jogo. scriptevent fendas:simteclugares */
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { onDeath as morteDaZefira } from "../boss/zefira";
import { semRequisito } from "../build/memory";
import { PISTA_TECNICA, TECNICAS_TIRO, sabeTecnica } from "../build/tecnicas_tiro";
import { dispara, soltaFlecha, tiroTeste } from "../combat/distancia";
import { setClass } from "../combat/state";
import { forget, getData, markDirty, saveData, worldGet, worldSet } from "../core/data";
import { dealDamage, health, log } from "../core/util";
import { ganchos } from "../magia/ganchos_adivinha";
import { trocaDeRaca } from "../races/poderes";
import { TRONO, arqDim, withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { ficha } from "../ui/ficha";
import { abreBauDePremio } from "../world/castles";
import { clearStaleSitesNear, registerBossSite } from "../world/dungeons";
import type { Destino } from "../build/fontes";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const TAG = "[simteclugares]";
const APRENDE = Object.values(TECNICAS_TIRO).filter((x) => x.aprende).map((x) => x.id);

let rodando = false;
async function run() {
  if (rodando) return;
  rodando = true;
  let fails = 0;
  let feitos = 0;
  const check = (n: string, ok: boolean, x = "") => (feitos++, ok || fails++, log(ok ? "OK  " : "FALHA", TAG, n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 2100, 220, TEST_ZONE_Z + 500];
  const centro = { x: X + 0.5, y: Y, z: Z + 0.5 };
  const bonecos: Player[] = [];
  const antes = { zef: worldGet<boolean>("zefira_derrotada", false), cd: worldGet<number>("zefira_cd", 0), preparo: ganchos.preparo };
  const sites: string[] = [];
  let intrusos = 0;
  const vigia = system.runInterval(() => {
    try {
      for (const m of dim.getEntities({ location: centro, maxDistance: 45 })) {
        if (m.typeId === "minecraft:player" || m.hasTag("fendas_teste") || m.hasTag("fendas_boss_arena") || m.hasTag("fendas_boss_add") || m.typeId.startsWith("fendas:vfx_") || !m.getComponent("minecraft:health")) continue;
        if (!m.typeId.startsWith("minecraft:") && !m.matches({ families: ["monster"] })) continue;
        intrusos++;
        log(TAG, "INTRUSO", m.typeId, `${(m.location.x - X).toFixed(1)},${(m.location.y - Y).toFixed(1)},${(m.location.z - Z).toFixed(1)}`);
        m.remove();
      }
    } catch {}
  }, 2);
  const limpaMobs = () => {
    for (const e of dim.getEntities({ location: centro, maxDistance: 45 })) if (e.typeId !== "minecraft:player" && (e.hasTag("fendas_teste") || e.hasTag("fendas_boss_arena") || e.hasTag("fendas_boss_add"))) e.remove();
  };
  log("----- sim teclugares começou -----");
  try {
    await withArea(dim, "simteclugares", { x: X - 14, y: Y - 2, z: Z - 14 }, { x: X + 14, y: Y + 8, z: Z + 14 }, async () => {
      await wait(20);
      for (let x = -12; x <= 12; x++) for (let z = -12; z <= 12; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      for (const [nome, x] of [["LugarA", 0], ["LugarB", 3]] as const) {
        const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5 + x, y: Y, z: Z - 6.5 }, nome + (system.currentTick % 1000), GameMode.Survival);
        bonecos.push(s as unknown as Player);
      }
      await wait(20);
      const [a, b] = bonecos;
      const volta = (p: Player) => p.teleport({ x: X + 0.5 + (p === b ? 3 : 0), y: Y, z: Z - 6.5 }, { dimension: dim });
      const mao = (p: Player, id: string) => p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack(id, 1));
      const sabe = (p: Player) => [...(getData(p).tecTiro ?? [])].sort().join();
      const conta = (p: Player, id: string) => getData(p).tecFeito?.[id]?.length ?? 0;
      const zera = (p: Player) => {
        const d = getData(p);
        delete d.tecTiro;
        delete d.tecFeito;
        markDirty(p);
        saveData(p);
      };
      for (const p of bonecos) {
        setClass(p, "guerreiro");
        semRequisito.delete(p.id);
        zera(p);
        p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
      }
      const nasce = async (tipo: string, z: number, x = 0): Promise<Entity> => {
        const onde = { x: X + 0.5 + x, y: Y, z: Z - 6.5 + z };
        let e: Entity;
        if (tipo.startsWith("minecraft:")) {
          e = dim.spawnEntity(tipo, onde);
          e.addTag("fendas_teste");
        } else e = spawnMob(dim, tipo, onde, { tag: "fendas_teste" })!;
        e.addEffect("slowness", 20000, { amplifier: 10, showParticles: false });
        await wait(3);
        return e;
      };
      /** golpe final pelo mesmo caminho dos tiros de script */
      const abate = async (p: Player, tipo: string, z = 2) => {
        volta(p);
        const e = await nasce(tipo, z, p === b ? 3 : 0);
        const h0 = health(e)!.currentValue;
        dealDamage(e, 100000, p, "magic");
        await wait(4);
        if (e.isValid && (health(e)?.currentValue ?? 0) > 0) check(`abate de ${tipo} mata`, false, `vida ${h0} -> ${health(e)?.currentValue}`);
      };

      for (const id of APRENDE) {
        const x = TECNICAS_TIRO[id];
        const t = ficha(a, x.arma);
        check(`${id}: a ficha dá só a direção`, t.includes("ainda não aprendida") && !!PISTA_TECNICA[id] && t.includes(PISTA_TECNICA[id]) && !sabeTecnica(a, id), `sabe ${sabeTecnica(a, id)}, pista ${!!PISTA_TECNICA[id]}`);
      }
      check("uma frase por técnica", new Set(APRENDE.map((i) => PISTA_TECNICA[i])).size === APRENDE.length && APRENDE.length === 9, `${APRENDE.length} técnicas`);

      // ---- feito: de perto, com o arco curto ----
      mao(a, "fendas:arco_longo");
      await abate(a, "sentinela");
      mao(a, "fendas:arco_curto");
      await abate(a, "sentinela", 9);
      await abate(a, "minecraft:cow");
      check("de perto: outra arma, longe e bicho manso não contam", conta(a, "revoo_curto") === 0 && sabe(a) === "", `conta ${conta(a, "revoo_curto")}, sabe [${sabe(a)}]`);
      // o primeiro, com uma flecha de verdade
      volta(a);
      mao(a, "fendas:arco_curto");
      const inv = a.getComponent("minecraft:inventory")!.container;
      inv.addItem(new ItemStack("minecraft:arrow", 8));
      const perto = await nasce("sentinela", 2.5);
      health(perto)!.setCurrentValue(1);
      (a as unknown as { lookAtLocation(v: { x: number; y: number; z: number }): void }).lookAtLocation({ x: perto.location.x, y: perto.location.y + 1.2, z: perto.location.z });
      await wait(3);
      soltaFlecha(a, "fendas:arco_curto", 1);
      await wait(20);
      check("de perto: abate de flecha conta", conta(a, "revoo_curto") === 1, `conta ${conta(a, "revoo_curto")}, alvo vivo ${perto.isValid}`);
      if (perto.isValid) perto.remove();
      for (let i = conta(a, "revoo_curto"); i < 4; i++) await abate(a, "sentinela");
      check("de perto: falta um, ainda não sabe", conta(a, "revoo_curto") === 4 && sabe(a) === "", `conta ${conta(a, "revoo_curto")}, sabe [${sabe(a)}]`);
      await abate(a, "sentinela");
      check("revoo_curto aprendida", sabe(a) === "revoo_curto" && sabe(b) === "", `A [${sabe(a)}] B [${sabe(b)}]`);
      await abate(a, "sentinela");
      check("de perto: já sabendo, nada conta nem repete", conta(a, "revoo_curto") === 5 && sabe(a) === "revoo_curto", `conta ${conta(a, "revoo_curto")}, sabe [${sabe(a)}]`);

      // ---- feito: seis espécies com o revólver (B) ----
      mao(b, "fendas:revolver_engrenagens");
      await abate(b, "minecraft:zombie");
      await abate(b, "minecraft:zombie");
      check("seis: a mesma espécie conta uma vez", conta(b, "seis_nomes") === 1, `conta ${conta(b, "seis_nomes")}`);
      for (const t of ["minecraft:skeleton", "minecraft:spider", "minecraft:husk", "minecraft:stray"]) await abate(b, t);
      check("seis: cinco espécies ainda não bastam", conta(b, "seis_nomes") === 5 && sabe(b) === "", `conta ${conta(b, "seis_nomes")}, sabe [${sabe(b)}]`);
      // a sexta, com um tiro de verdade
      volta(b);
      mao(b, "fendas:revolver_engrenagens");
      const sexto = await nasce("sentinela", 4, 3);
      health(sexto)!.setCurrentValue(1);
      (b as unknown as { lookAtLocation(v: { x: number; y: number; z: number }): void }).lookAtLocation({ x: sexto.location.x, y: sexto.location.y + 1.2, z: sexto.location.z });
      await wait(3);
      tiroTeste.carga.set(tiroTeste.k(b, "fendas:revolver_engrenagens"), 6);
      const saiu = dispara(b, "fendas:revolver_engrenagens");
      await wait(12);
      check("seis_nomes aprendida", sabe(b) === "seis_nomes" && sabe(a) === "revoo_curto", `saiu ${saiu}, conta ${conta(b, "seis_nomes")}, A [${sabe(a)}] B [${sabe(b)}]`);
      if (sexto.isValid) sexto.remove();

      // ---- feito: tiro de pistola em quem prepara golpe ----
      volta(a);
      mao(a, "fendas:pistola");
      const alvo = await nasce("sentinela", 4);
      let armando = false;
      ganchos.preparo = (e) => (e.id === alvo.id ? (armando ? "melee" : undefined) : antes.preparo?.(e));
      const tiro = async (item: string) => {
        volta(a);
        mao(a, item);
        health(alvo)!.resetToMaxValue();
        (a as unknown as { lookAtLocation(v: { x: number; y: number; z: number }): void }).lookAtLocation({ x: alvo.location.x, y: alvo.location.y + 1.2, z: alvo.location.z });
        await wait(30);
        tiroTeste.carga.set(tiroTeste.k(a, item), 1);
        const h0 = health(alvo)!.currentValue;
        const ok = dispara(a, item);
        await wait(12);
        return `saiu ${ok}, vida ${h0.toFixed(0)} -> ${health(alvo)?.currentValue.toFixed(0)}`;
      };
      let como = await tiro("fendas:pistola");
      check("preparo: quem não arma golpe não conta", conta(a, "tiro_quebra") === 0, `conta ${conta(a, "tiro_quebra")}, ${como}`);
      armando = true;
      como = await tiro("fendas:mosquete");
      check("preparo: outra arma não conta", conta(a, "tiro_quebra") === 0, `conta ${conta(a, "tiro_quebra")}, ${como}`);
      como = await tiro("fendas:pistola");
      como += " | " + (await tiro("fendas:pistola"));
      check("preparo: dois não bastam", conta(a, "tiro_quebra") === 2 && !sabe(a).includes("tiro_quebra"), `conta ${conta(a, "tiro_quebra")}, ${como}`);
      como = await tiro("fendas:pistola");
      check("tiro_quebra aprendida", sabe(a) === "revoo_curto,tiro_quebra" && sabe(b) === "seis_nomes", `${como}, A [${sabe(a)}] B [${sabe(b)}]`);
      ganchos.preparo = antes.preparo;
      alvo.remove();

      // ---- baús, sem a arma na mão ----
      const bau = (p: Player, destino: Destino, lugar: string) => abreBauDePremio(p, { pos: p.location, destino, lugar: "simtl_" + lugar });
      for (const p of bonecos) mao(p, "minecraft:stick");
      let tinha = sabe(a);
      bau(a, "torre", "t");
      check("baú da torre não ensina técnica de tiro", sabe(a) === tinha, `${tinha} -> ${sabe(a)}`);
      for (const [destino, id] of [["acampamento", "coice_chao"], ["forte", "sentinela_manivela"], ["castelo", "baioneta"]] as const) {
        tinha = sabe(a);
        const deB = sabe(b);
        bau(a, destino, destino);
        const esperado = [...tinha.split(",").filter(Boolean), id].sort().join();
        check(`${id} aprendida, só ela e só quem abriu`, sabe(a) === esperado && sabe(b) === deB, `A [${sabe(a)}] esperado [${esperado}], B [${sabe(b)}]`);
        bau(a, destino, destino);
        check(`${id}: abrir de novo não duplica`, sabe(a) === esperado, `[${sabe(a)}]`);
      }
      // quem já tinha aberto o baú antes (marca de primeira vez gasta) aprende ao reabrir
      delete getData(a).tecTiro;
      bau(a, "castelo", "castelo");
      check("baú já aberto antes ainda ensina", sabe(a) === "baioneta", `[${sabe(a)}]`);
      bau(b, "castelo", "castelo");
      check("o segundo aprende a dele no mesmo baú", sabe(b) === "baioneta,seis_nomes" && sabe(a) === "baioneta", `A [${sabe(a)}] B [${sabe(b)}]`);

      // ---- chefes de masmorra: nasce, morre e o gancho da morte entrega ----
      const chefe = async (kind: string) => {
        const siteId = `simteclugares:${kind}:${system.currentTick}`;
        sites.push(siteId);
        for (const p of bonecos) volta(p);
        registerBossSite({ siteId, kind, label: "teste", arena: centro, radius: 14 });
        const tag = "bossof_" + siteId.replace(/[^a-z0-9]/gi, "_");
        let e: Entity | undefined;
        for (let i = 0; i < 40 && !e; i++) {
          await wait(5);
          e = dim.getEntities({ tags: [tag] })[0];
        }
        if (!e) return check(`${kind}: o chefe nasce`, false, "não nasceu em 200 ticks");
        for (const p of bonecos) volta(p);
        await wait(2);
        e.kill();
        await wait(10);
        clearStaleSitesNear(centro, 5);
        limpaMobs();
      };
      for (const p of bonecos) zera(p);
      await chefe("devorador_selva");
      check("outro chefe não ensina técnica de tiro", sabe(a) === "" && sabe(b) === "", `A [${sabe(a)}] B [${sabe(b)}]`);
      await chefe("guardiao_gelo");
      check("prego_longo aprendida pelos dois que venceram", sabe(a) === "prego_longo" && sabe(b) === "prego_longo", `A [${sabe(a)}] B [${sabe(b)}]`);
      await chefe("verme_dunas");
      check("caldeira aprendida pelos dois que venceram", sabe(a) === "caldeira,prego_longo" && sabe(b) === "caldeira,prego_longo", `A [${sabe(a)}] B [${sabe(b)}]`);
      await chefe("guardiao_gelo");
      check("vencer de novo não duplica", sabe(a) === "caldeira,prego_longo", `[${sabe(a)}]`);

      // ---- Zéfira ----
      for (const p of bonecos) p.teleport({ x: TRONO.c.x + 0.5, y: TRONO.c.y + 1, z: TRONO.c.z + 0.5 }, { dimension: arqDim() });
      await wait(3);
      morteDaZefira({ location: TRONO.c } as unknown as Entity);
      for (const p of bonecos) volta(p);
      await wait(5);
      check("bobina_presa aprendida pelos dois", sabe(a) === "bobina_presa,caldeira,prego_longo" && sabe(b) === "bobina_presa,caldeira,prego_longo", `A [${sabe(a)}] B [${sabe(b)}]`);

      // ---- guardado e zerado ----
      mao(a, "fendas:arco_curto");
      await abate(a, "sentinela");
      const salvo = sabe(a);
      const meio = conta(a, "revoo_curto");
      forget(a.id);
      check("persiste depois de recarregar os dados", sabe(a) === salvo && conta(a, "revoo_curto") === meio && meio === 1 && sabeTecnica(a, "caldeira"), `${salvo} -> ${sabe(a)}, conta ${meio} -> ${conta(a, "revoo_curto")}`);
      getData(a).race = "herdeiro";
      trocaDeRaca(a, "shadar");
      check("trocar de povo apaga o aprendido e o contado", sabe(a) === "" && conta(a, "revoo_curto") === 0 && !sabeTecnica(a, "caldeira"), `[${sabe(a)}], conta ${conta(a, "revoo_curto")}`);
      check("o do outro fica", sabe(b) === "bobina_presa,caldeira,prego_longo", `[${sabe(b)}]`);
    });
  } catch (e) {
    check("sem exceção", false, `${e} ${(e as Error).stack ?? ""}`);
  }
  system.clearRun(vigia);
  ganchos.preparo = antes.preparo;
  worldSet("zefira_derrotada", antes.zef);
  worldSet("zefira_cd", antes.cd);
  try {
    clearStaleSitesNear(centro, 5);
    const estados = worldGet<Record<string, unknown>>("dungeon_boss_state", {});
    for (const id of sites) delete estados[id];
    worldSet("dungeon_boss_state", estados);
  } catch (e) {
    log(TAG, "limpeza dos chefes", String(e));
  }
  try {
    await withArea(dim, "simteclugares", { x: X - 14, y: Y - 2, z: Z - 14 }, { x: X + 14, y: Y + 8, z: Z + 14 }, async () => {
      await wait(5);
      limpaMobs();
      for (const e of dim.getEntities({ location: centro, maxDistance: 30, type: "minecraft:item" })) e.remove();
      for (let x = -12; x <= 12; x++) for (let z = -12; z <= 12; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:air");
    });
    for (const p of bonecos) (p as unknown as { disconnect(): void }).disconnect();
  } catch (e) {
    log(TAG, "limpeza", String(e));
  }
  rodando = false;
  log(TAG, "intrusos removidos:", intrusos, "conferências:", feitos);
  log(`===== SIM (teclugares) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simteclugares") void run();
});
