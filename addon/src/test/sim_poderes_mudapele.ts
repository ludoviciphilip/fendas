/** Poderes do Mudapele: liberação, troca de povo, o que cada um faz, toda saída limpa, o voo. scriptevent fendas:simmudapele */
import { BlockVolume, Entity, EquipmentSlot, GameMode, InputPermissionCategory, ItemStack, Player, system, world } from "@minecraft/server";
import { LookDuration, SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { nevoaTeste, abreNevoa, vigiaArena } from "../boss/nevoa";
import { capTeste } from "../boss/capitao";
import { engrave } from "../build/memory";
import { abilitiesFor, castSelected } from "../classes/abilities";
import { tryDodge } from "../combat/combat";
import { getRT, maxSt, setClass } from "../combat/state";
import { worldGet, worldSet, getData } from "../core/data";
import { dealDamage, health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { encerraForma, formaDe, formasTeste, golpeDeForma, limpaSobra, podeUsar } from "../races/formas";
import { comandoPoderes, falta, libera, liberado, trocaDeRaca } from "../races/poderes";
import { BOTE, COMBO, FERA, SUMIDO, danoDeGarra } from "../races/poderes_mudapele";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const IDS = ["forma_bestial", "pele_rapina", "pele_miuda", "pele_couraca", "pele_mae"];

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simmudapele]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1900, 180, TEST_ZONE_Z + 900];
  const C = { x: X + 0.5, y: Y, z: Z + 0.5 };
  let q: SimulatedPlayer | undefined;
  let parar = () => {};
  const bichos: Entity[] = [];
  try {
    await withArea(dim, "simmudapele", { x: X - 80, y: Y - 2, z: Z - 80 }, { x: X + 80, y: Y + 60, z: Z + 80 }, async () => {
      await wait(20);
      // uma camada por chamada: o jogo recusa volumes grandes
      for (let h = -1; h <= 12; h++) dim.fillBlocks(new BlockVolume({ x: X - 80, y: Y + h, z: Z - 80 }, { x: X + 80, y: Y + h, z: Z + 80 }), h < 0 ? "minecraft:stone" : "minecraft:air");
      // de noite nascem monstros na plataforma
      const varre = system.runInterval(() => {
        for (const m of dim.getEntities({ families: ["monster"], location: C, maxDistance: 120 })) if (!m.hasTag("fendas_teste")) m.remove();
      }, 2);
      parar = () => system.clearRun(varre);

      const s = (q = spawnSimulatedPlayer({ dimension: dim, ...C }, "Mudapele" + (system.currentTick % 1000), GameMode.Survival));
      const p = s as unknown as Player;
      await wait(120); // o kit de boas-vindas chega com atraso e entraria no meio da conta
      setClass(p, "guerreiro");
      const d = getData(p);
      d.learned = [];
      d.equip = [];
      trocaDeRaca(p, "mudapele");
      d.lvl = 1;
      d.rep = {};
      delete d.provas;
      delete d.poderesLivres;
      const r = getRT(p);
      const inv = p.getComponent("minecraft:inventory")!.container;
      inv.clearAll();
      const espada = new ItemStack("minecraft:iron_sword", 1);
      engrave(espada, "fio_execucao", "Fio da Execução");
      inv.setItem(0, new ItemStack("fendas:emblema", 1));
      inv.setItem(1, espada);
      inv.setItem(2, new ItemStack("minecraft:bread", 5));
      const mochila = () => Array.from({ length: inv.size }, (_, i) => inv.getItem(i)).map((it, i) => (it ? `${i}:${it.typeId}x${it.amount}` : "")).filter(Boolean).join(" ");
      const cheia = mochila();
      const hp = (e: Entity) => health(e)?.currentValue ?? 0;
      const cura = () => health(p)?.resetToMaxValue();
      const forma = () => formaDe(p)?.def.id ?? "";
      const visual = () => p.getProperty("fendas:forma") as number;
      const ef = (t: string) => p.getEffect(t)?.amplifier ?? -1;
      const olha = (x: number, y: number, z: number) => s.lookAtLocation({ x, y, z }, LookDuration.Continuous);
      const poe = async () => {
        p.teleport(C);
        p.clearVelocity();
        olha(X + 0.5, Y + 1.6, Z + 30);
        cura();
        await wait(8);
      };
      const usa = async (id: string) => {
        p.selectedSlotIndex = 0;
        d.abilSel = { ...(d.abilSel ?? {}), emblema: id };
        r.cd.clear();
        r.st = maxSt(d);
        r.exhaustedUntil = 0;
        castSelected(p);
        await wait(4);
      };
      const sai = async () => {
        await wait(10);
        p.selectedSlotIndex = 0;
        castSelected(p);
        await wait(3);
      };
      const lista = () => ((p.selectedSlotIndex = 0), abilitiesFor(p).map((a) => a.id).join(","));

      // ---- liberação ----
      // o quinto pede a Zéfira vencida
      const zefira = worldGet<boolean>("zefira_derrotada", false);
      worldSet("zefira_derrotada", true);
      check("no começo, só a fera no Emblema", lista() === "forma_bestial", lista());
      const txt = falta(p, "pele_rapina") ?? "";
      check("o que falta diz nível, reputação e provação", /nível 5/.test(txt) && /20 de reputação/.test(txt) && /provação/.test(txt), txt);
      for (const [id, nivel, rep] of [["pele_rapina", 5, 20], ["pele_miuda", 12, 40], ["pele_couraca", 20, 70], ["pele_mae", 30, 100]] as const) {
        d.lvl = nivel;
        d.rep.mudapele = rep;
        check(`${id}: nível e reputação sem provação não bastam`, !liberado(p, id));
        libera(p, id);
        check(`${id}: liberado com os três`, liberado(p, id) && !falta(p, id));
        d.lvl = nivel - 1;
        const semNivel = !liberado(p, id);
        d.lvl = nivel;
        d.rep.mudapele = rep - 1;
        check(`${id}: sem nível ou sem reputação, não`, semNivel && !liberado(p, id));
        d.rep.mudapele = rep;
      }
      check("os cinco no Emblema, em ordem", lista() === IDS.join(","), lista());
      worldSet("zefira_derrotada", false);
      check("sem vencer a Zéfira, o quinto não sai", !liberado(p, "pele_mae") && /Zéfira/.test(falta(p, "pele_mae") ?? ""), falta(p, "pele_mae") ?? "");
      worldSet("zefira_derrotada", zefira);
      trocaDeRaca(p, "ventano");
      check("trocar de povo apaga as provações", !d.provas && !liberado(p, "pele_rapina"));
      trocaDeRaca(p, "mudapele");
      check("voltando, começa do zero", lista() === "forma_bestial" && d.lvl === 1 && !d.rep.mudapele && !d.cls, `${lista()} ${d.lvl}`);
      setClass(p, "guerreiro");
      comandoPoderes(p, "tudo");
      check("/fendas:poderes tudo libera os cinco", lista() === IDS.join(","), lista());
      comandoPoderes(p, "nada");
      check("/fendas:poderes nada zera", lista() === "forma_bestial", lista());
      comandoPoderes(p, "tudo");
      d.lvl = 10;

      // ---- fera ----
      const alvo = (dz: number, dx = 0) => {
        const e = dim.spawnEntity("minecraft:villager_v2", { x: C.x + dx, y: Y, z: C.z + dz });
        e.addTag("fendas_teste");
        e.addTag("fendas_inimigo");
        e.addEffect("slowness", 20000, { amplifier: 255, showParticles: false });
        // vida de sobra, para o dano medido não parar no máximo do aldeão
        e.addEffect("health_boost", 20000, { amplifier: 30, showParticles: false });
        bichos.push(e);
        return e;
      };
      const limpa = () => {
        for (const e of bichos.splice(0)) if (e.isValid) e.remove();
      };
      await poe();
      p.addEffect("jump_boost", 2400, { amplifier: 0 });
      p.addEffect("speed", 2400, { amplifier: 3 });
      const vida0 = health(p)!.effectiveMax;
      await usa("forma_bestial");
      check("fera: entra, visual 1", forma() === "forma_bestial" && visual() === 1, `${forma()} ${visual()}`);
      check("fera: ganha muita vida", ef("absorption") >= 0 && (ef("absorption") + 1) * 4 >= vida0 * 0.6, `vida ${vida0}, absorção ${ef("absorption")}`);
      check("fera: o efeito mais forte que já havia fica", ef("speed") === 3 && ef("jump_boost") === 1, `speed ${ef("speed")} salto ${ef("jump_boost")}`);
      check("fera: arma e pão", !podeUsar(p, espada) && podeUsar(p, new ItemStack("minecraft:bread")) && podeUsar(p, new ItemStack("fendas:emblema")));
      p.selectedSlotIndex = 1;
      castSelected(p);
      await wait(12);
      check("fera: a Cinza da espada não sai", !r.cd.has("fio_execucao") && forma() === "forma_bestial");
      const v = alvo(2);
      olha(C.x, Y + 1, C.z + 2);
      await wait(8);
      const golpe = async (pesado = false) => {
        health(v)!.resetToMaxValue();
        v.teleport({ x: C.x, y: Y, z: C.z + 2 });
        await wait(3);
        const antes = hp(v);
        golpeDeForma(p, pesado);
        await wait(12);
        return antes - hp(v);
      };
      const base = danoDeGarra(p, FERA);
      const tres = [await golpe(), await golpe(), await golpe()];
      check("fera: combo de três garras, o terceiro é o mais forte", tres.every((x, i) => Math.abs(x - base * COMBO[i]) < 1.2), `${tres.map((x) => x.toFixed(1))} base ${base.toFixed(1)}`);
      // clique de verdade, com a espada na mão: o dano é o da garra
      await wait(40);
      health(v)!.resetToMaxValue();
      v.teleport({ x: C.x, y: Y, z: C.z + 2 });
      p.teleport(C);
      p.selectedSlotIndex = 1;
      await wait(4);
      const h0 = hp(v);
      s.attackEntity(v);
      await wait(14);
      check("fera: clicando com a espada, só a garra conta", Math.abs(h0 - hp(v) - base) < 1.2, `${(h0 - hp(v)).toFixed(1)} para ${base.toFixed(1)}`);
      // bote
      await wait(30);
      p.teleport(C);
      health(v)!.resetToMaxValue();
      v.teleport({ x: C.x, y: Y, z: C.z + 5 });
      olha(C.x, Y + 1, C.z + 5);
      await wait(8);
      const h1 = hp(v), z1 = p.location.z;
      r.st = maxSt(d);
      golpeDeForma(p, true);
      await wait(20);
      check("fera: o bote salta e rasga", p.location.z - z1 > 1.5 && Math.abs(h1 - hp(v) - Math.min(h1, base * BOTE)) < 1.5, `andou ${(p.location.z - z1).toFixed(1)}, dano ${(h1 - hp(v)).toFixed(1)}`);
      limpa();
      check("fera: a espada continua na mochila", mochila() === cheia, mochila());
      await sai();
      check("fera: o Emblema devolve a forma de gente", !forma() && visual() === 0 && ef("absorption") === -1, `${forma()} ${visual()} ${ef("absorption")}`);
      check("fera: os efeitos de antes voltam", ef("jump_boost") === 0 && ef("speed") === 3, `salto ${ef("jump_boost")} speed ${ef("speed")}`);
      p.removeEffect("jump_boost");
      p.removeEffect("speed");

      // ---- toda saída ----
      const limpo = () => !forma() && visual() === 0 && ef("absorption") === -1 && ef("jump_boost") === -1;
      const estado = () => `${forma()} visual ${visual()} abs ${ef("absorption")} salto ${ef("jump_boost")}`;
      await usa("forma_bestial");
      formaDe(p)!.ate = system.currentTick + 5;
      await wait(10);
      check("sai no fim do tempo", limpo(), estado());
      await usa("forma_bestial");
      p.teleport({ x: 0, y: 120, z: 0 }, { dimension: world.getDimension("the_end") });
      await wait(45);
      check("sai ao trocar de dimensão", !forma() && ef("absorption") === -1 && ef("jump_boost") === -1, `${estado()} em ${p.dimension.id}`);
      // o boneco não carrega o mundo do outro lado, e o jogo só aplica o visual em quem está ativo: mede na volta
      p.teleport(C, { dimension: dim });
      await wait(45);
      check("depois da viagem, sem cara de fera", limpo(), estado());
      p.teleport(C, { dimension: dim });
      await wait(30);
      await usa("forma_bestial");
      p.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, false);
      await wait(6);
      p.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, true);
      check("sai quando um chefe segura", limpo(), estado());
      await usa("forma_bestial");
      const def = formaDe(p)!.def, tick = def.tick;
      def.tick = () => {
        throw new Error("erro de propósito");
      };
      await wait(6);
      def.tick = tick;
      check("sai em caso de erro", limpo(), estado());
      await usa("forma_bestial");
      formasTeste.esquece(p);
      limpaSobra(p);
      await wait(3);
      check("depois de um reinício, a sobra é desfeita", limpo(), estado());
      await usa("forma_bestial");
      trocaDeRaca(p, "ventano");
      await wait(3);
      check("trocar de povo encerra a transformação", limpo(), estado());
      trocaDeRaca(p, "mudapele");
      setClass(p, "guerreiro");
      d.lvl = 10;
      comandoPoderes(p, "tudo");

      // ---- asas ----
      const solo = async (max = 800) => {
        for (let i = 0; i < max && !p.isOnGround; i += 5) await wait(5);
        await wait(12);
        return p.isOnGround;
      };
      await poe();
      p.removeEffect("resistance");
      const vv = hp(p);
      await usa("pele_rapina");
      const t0 = formaDe(p)!.t0;
      check("asas: entra, visual 2", visual() === 2, `${visual()}`);
      let alto = Y, depoisDaDecolagem = 0, lado = 1;
      let subida = 0, descida = 0;
      for (let i = 0; i < 340 && formaDe(p); i += 10) {
        const passou = system.currentTick - t0;
        if (passou > 120 && passou < 160) lado = -1;
        // vai e volta para não sair da área; olhar para cima, depois para baixo, depois reto
        const dy = passou > 60 && passou <= 110 ? 25 : passou > 110 && passou <= 150 ? -25 : 0;
        olha(X + 0.5, p.location.y + 1.6 + dy, Z + 0.5 + 30 * lado);
        if (passou > 160) lado = p.location.z > Z ? -1 : 1;
        const y0 = p.location.y;
        await wait(10);
        if (passou < 20) depoisDaDecolagem = p.location.y - Y;
        if (dy > 0) subida += p.location.y - y0;
        if (dy < 0) descida += y0 - p.location.y;
        alto = Math.max(alto, p.location.y);
      }
      const durou = system.currentTick - t0;
      check("asas: sobe na decolagem", depoisDaDecolagem > 1.5, `${depoisDaDecolagem.toFixed(1)}`);
      check("asas: olhar para cima sobe, para baixo desce", subida > 3 && descida > 1, `subiu ${subida.toFixed(1)}, desceu ${descida.toFixed(1)}, teto ${(alto - Y).toFixed(1)}`);
      check("asas: dura cerca de 15 s", !forma() && durou >= 295 && durou <= 325, `${durou} ticks`);
      check("asas: pousa sem dano", (await solo()) && hp(p) >= vv, `vida ${vv} -> ${hp(p)}, no chão ${p.isOnGround}`);
      await wait(20);
      check("asas: depois do pouso nada sobra", ef("slow_falling") === -1 && ef("levitation") === -1 && visual() === 0);
      // sair no alto
      await poe();
      await usa("pele_rapina");
      olha(C.x, p.location.y + 20, Z + 20);
      await wait(70);
      const h = p.location.y - Y;
      await sai();
      check("asas: sair no alto desce sem dano", h > 3 && !forma() && (await solo()) && hp(p) >= vv, `altura ${h.toFixed(1)}, vida ${hp(p)}`);
      // apanha mais voando
      const bate = async () => {
        cura();
        await wait(12);
        const antes = hp(p);
        dealDamage(p, 4, undefined, "magic");
        await wait(2);
        return antes - hp(p);
      };
      await poe();
      const normal = await bate();
      await usa("pele_rapina");
      const voando = await bate();
      encerraForma(p, "vontade");
      await solo();
      check("asas: voando apanha mais", Math.abs(voando / normal - 1.3) < 0.15, `${normal.toFixed(1)} -> ${voando.toFixed(1)}`);
      // arena trancada: não sai por cima
      p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
      await poe();
      capTeste.pausa = true;
      const chefe = spawnMob(dim, "capitao_bandido", { x: C.x + 6, y: Y, z: C.z }, { tag: "fendas_teste" })!;
      chefe.addEffect("slowness", 20000, { amplifier: 255, showParticles: false });
      bichos.push(chefe);
      const limites = { min: { x: X - 12, y: Y, z: Z - 12 }, max: { x: X + 12, y: Y + 8, z: Z + 12 } };
      vigiaArena({ siteId: "simmudapele", centro: C, raio: 12, chefe, limites });
      await wait(30);
      const A = nevoaTeste.arenas.get("simmudapele");
      check("arena: trancou com o boneco dentro", !!A?.fechada && A.dentro.has(p.id));
      await usa("pele_rapina");
      let max = 0;
      for (let i = 0; i < 150; i += 3) {
        olha(C.x + 0.1, p.location.y + 20, C.z + 0.1);
        await wait(3);
        max = Math.max(max, p.location.y - Y);
      }
      check("arena: não sai por cima", !!A && max > 2 && max < A.forma.y1 - Y, `máx ${max.toFixed(1)}, teto ${A ? A.forma.y1 - Y : "?"}`);
      encerraForma(p, "vontade");
      abreNevoa("simmudapele", "fim do teste");
      capTeste.pausa = false;
      limpa();
      await solo();

      // ---- miúda ----
      p.removeEffect("resistance");
      await poe();
      await usa("pele_miuda");
      check("miúda: some, corre e marca para os inimigos", visual() === 3 && ef("invisibility") === -1 && ef("speed") === 2 && p.hasTag(SUMIDO), `${visual()} ${ef("speed")}`);
      const fraca = await bate();
      check("miúda: frágil", Math.abs(fraca / normal - 1.5) < 0.15, `${normal.toFixed(1)} -> ${fraca.toFixed(1)}`);
      golpeDeForma(p, false);
      await wait(4);
      check("miúda: atacar devolve a forma", !forma() && ef("invisibility") === -1 && ef("speed") === -1 && !p.hasTag(SUMIDO));
      p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });

      // ---- couraça ----
      await poe();
      let a = alvo(5);
      await wait(4);
      health(a)!.resetToMaxValue();
      const h2 = hp(a), z2 = p.location.z;
      await usa("pele_couraca");
      let caiu = false;
      for (let i = 0; i < 20; i++) {
        await wait(1);
        caiu ||= a.isValid && a.getEffect("slowness")?.amplifier === 255 && a.getEffect("weakness") !== undefined;
      }
      check("couraça: a investida anda, fere e derruba", visual() === 4 && p.location.z - z2 > 2 && hp(a) < h2 && caiu, `andou ${(p.location.z - z2).toFixed(1)}, dano ${(h2 - hp(a)).toFixed(1)}`);
      check("couraça: ainda recarregando, o pesado é o da arma", !golpeDeForma(p, true) && !golpeDeForma(p, false));
      const dodge = r.dodgeUntil;
      tryDodge(p);
      check("couraça: sem esquiva", r.dodgeUntil === dodge);
      check("couraça: resistente e lenta", ef("slowness") === 0 && ef("resistance") >= 1);
      await sai();
      check("couraça: sai e devolve a resistência de antes", !forma() && ef("slowness") === -1 && ef("resistance") === 4, `${ef("slowness")} ${ef("resistance")}`);
      limpa();

      // ---- pele-mãe ----
      await poe();
      await usa("pele_mae");
      check("pele-mãe: enorme em vida", visual() === 5 && (ef("absorption") + 1) * 4 >= health(p)!.effectiveMax * 1.2, `${visual()} abs ${ef("absorption")}`);
      check("pele-mãe: sem armas", !podeUsar(p, espada));
      a = alvo(2.5, -1);
      const b = alvo(2.5, 1);
      olha(C.x, Y + 1, C.z + 2.5);
      await wait(15);
      p.teleport(C);
      a.teleport({ x: C.x - 1, y: Y, z: C.z + 2.5 });
      b.teleport({ x: C.x + 1, y: Y, z: C.z + 2.5 });
      await wait(12);
      const [ha, hb] = [hp(a), hp(b)];
      golpeDeForma(p, false);
      await wait(8);
      check("pele-mãe: um golpe pega todos na frente", hp(a) < ha && hp(b) < hb, `${(ha - hp(a)).toFixed(1)} e ${(hb - hp(b)).toFixed(1)}`);
      formaDe(p)!.ate = system.currentTick + 4;
      await wait(7);
      check("pele-mãe: no fim vem a exaustão", !forma() && ef("slowness") === 1 && r.st < maxSt(d) * 0.5, `slow ${ef("slowness")} st ${r.st.toFixed(0)}`);
      p.removeEffect("slowness");
      limpa();
      check("nada sumiu do inventário", mochila() === cheia, mochila());

      // ---- morte (por último: ela larga o inventário) ----
      await poe();
      await usa("forma_bestial");
      p.removeEffect("resistance");
      p.kill();
      await wait(20);
      s.respawn();
      await wait(40);
      check("morte encerra a forma", !forma() && visual() === 0 && ef("absorption") === -1, `${forma()} ${visual()}`);
      p.getComponent("minecraft:equippable")?.setEquipment(EquipmentSlot.Mainhand, undefined);
    });
  } catch (x) {
    fails++;
    log("ERRO [simmudapele]", String(x), (x as Error).stack ?? "");
  }
  capTeste.pausa = false;
  try {
    abreNevoa("simmudapele", "fim do teste");
    for (const e of bichos) if (e.isValid) e.remove();
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: C, maxDistance: 120 })) e.remove();
    q?.disconnect();
  } catch (e) {
    log("[simmudapele] limpeza falhou", String(e));
  }
  parar();
  log(`===== SIM (mudapele) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simmudapele") void run();
});
