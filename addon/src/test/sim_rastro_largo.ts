/**
 * Rastro largo (combat/rastro_largo.ts) numa plataforma própria: quem ganha a faixa e quem fica com o corte de sempre, a cor,
 * o tempo, o interruptor, o limite, as técnicas e o dano igual com e sem. scriptevent fendas:simrastro
 */
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { cortaOAr } from "../combat/assinatura";
import { agendaImpacto, impactoDe } from "../combat/golpes";
import { PALETAS, POR_JOGADOR, RASTRO_LARGO, TECNICAS, faixaDaTecnica, faixas } from "../combat/rastro_largo";
import { getRT, setClass } from "../combat/state";
import { health, log, now } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simrastro]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 2700, 210, TEST_ZONE_Z + 2700];
  let s: ReturnType<typeof spawnSimulatedPlayer> | undefined;
  let alvo: Entity | undefined;
  log("----- sim rastro começou -----");
  try {
    await withArea(dim, "simrastro", { x: X - 10, y: Y - 3, z: Z - 10 }, { x: X + 10, y: Y + 6, z: Z + 10 }, async () => {
      await wait(20);
      for (let x = -8; x <= 8; x++)
        for (let z = -8; z <= 8; z++) {
          dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
          for (let y = 0; y <= 5; y++) dim.getBlock({ x: X + x, y: Y + y, z: Z + z })?.setType("minecraft:air");
        }
      s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z + 0.5 }, "Pintor" + (system.currentTick % 1000), GameMode.Survival);
      const q = s as unknown as Player;
      await wait(20);
      setClass(q, "paladino");
      const empunha = async (id: string) => {
        q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack(id, 1));
        await wait(2);
      };
      const posta = async () => {
        q.teleport({ x: X + 0.5, y: Y, z: Z + 0.5 }, { rotation: { x: 0, y: 0 } });
        s!.lookAtLocation({ x: X + 0.5, y: Y + 1.6, z: Z + 9 });
        await wait(8);
      };
      const efeitos = (re: RegExp) => dim.getEntities({ location: { x: X, y: Y, z: Z }, maxDistance: 40 }).filter((e) => re.test(e.typeId));
      const largos = () => efeitos(/^fendas:vfx_largo_/);
      const antigos = () => efeitos(/^fendas:vfx_(corte|fio|broca|enc_corte)/);
      /** desenha o corte do golpe e devolve o que há no ar uns ticks depois */
      const corta = async (act: string) => {
        await wait(14);
        const item = q.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId;
        cortaOAr(q, act, item, impactoDe(act));
        await wait(7);
        return { largos: largos(), antigos: antigos() };
      };
      const cor = (e: Entity | undefined) => PALETAS[(Number(e?.getProperty("fendas:longe") ?? -1) % PALETAS.length)]?.[0] ?? "?";
      const txt = (r: { largos: Entity[]; antigos: Entity[] }) => `faixas ${r.largos.map((e) => `${e.typeId.slice(17)}/${cor(e)}`).join("+") || 0}, antigos ${r.antigos.map((e) => e.typeId.slice(11)).join("+") || 0}`;

      await empunha("minecraft:iron_sword");
      await posta();
      // ---- quem ganha a faixa ----
      for (const act of ["s_fin", "s_charged"]) {
        const r = await corta(act);
        check(`${act} desenha a faixa e nenhum corte antigo`, r.largos.length >= 1 && r.largos.length <= 2 && !r.antigos.length && r.largos.every((e) => cor(e) === "aco"), txt(r));
      }
      for (const act of ["s_c1", "s_heavy"]) {
        const r = await corta(act);
        check(`${act} fica como antes, sem faixa`, !r.largos.length, txt(r));
      }
      // ---- cor ----
      await empunha("fendas:celeste_sword");
      await posta();
      let r = await corta("s_fin");
      check("a arma especial usa a cor dela", r.largos.length >= 1 && r.largos.every((e) => cor(e) === "ceu") && !r.antigos.length, txt(r));
      // ---- tempo ----
      await wait(14);
      check("a faixa some sozinha e nada sobra", !largos().length, `${largos().length} no ar`);
      // ---- estocada ----
      await empunha("minecraft:iron_spear");
      await posta();
      const sp = faixas(q, "sp_fin", "minecraft:iron_spear");
      check("a estocada vira um traço, não um arco", sp.length === 1 && sp[0].qual === "largo_estoca", sp.map((f) => f.qual).join());
      // ---- todos os golpes têm uma faixa que cabe ----
      const ruins: string[] = [];
      for (const fam of ["s", "a", "m", "sp", "k", "d", "h", "gs", "ss", "hx", "tr"])
        for (const g of ["fin", "charged"]) {
          const l = faixas(q, `${fam}_${g}`, undefined);
          if (!l.length || l.length > 2 || l.some((f) => !(f.raio > 0.3 && f.raio < 3.6) || Math.hypot(f.pos.x - q.location.x, f.pos.z - q.location.z) > 4)) ruins.push(`${fam}_${g}:${l.length}`);
        }
      check("final e carregado de todas as famílias têm faixa perto do corpo", !ruins.length, ruins.join(" "));
      // ---- limite ----
      await empunha("minecraft:iron_sword");
      await posta();
      for (let i = 0; i < 8; i++) faixaDaTecnica(q, "arte_enterro");
      await wait(2);
      check("limite por jogador", largos().length === POR_JOGADOR, `${largos().length}`);
      await wait(16);
      // ---- técnicas ----
      for (const act of Object.keys(TECNICAS)) {
        await wait(14);
        const ok = faixaDaTecnica(q, act);
        await wait(2);
        check(`técnica ${act} desenha a faixa`, ok && largos().length >= 1, `${largos().length}`);
      }
      // ---- dano igual com e sem, pelo caminho do golpe de verdade ----
      const golpe = async (act: string, ligado: boolean) => {
        RASTRO_LARGO.ligado = ligado;
        await wait(20);
        await posta();
        alvo = dim.spawnEntity("minecraft:husk", { x: X + 0.5, y: Y, z: Z + 2.6 });
        alvo.addTag("fendas_teste");
        for (const k of ["head", "chest", "legs", "feet"]) alvo.runCommand(`replaceitem entity @s slot.armor.${k} 0 air`); // husk às vezes nasce de armadura, e o dano muda
        alvo.addEffect("slowness", 200, { amplifier: 9, showParticles: false });
        await wait(10);
        const antes = health(alvo)!.currentValue;
        agendaImpacto(q, "sword", act, undefined, (rt) => Object.assign(rt, { especial: undefined, heavyUntil: 0, pendingExpiry: 0, weakUntil: 0 }));
        getRT(q).lastCombat = now();
        let faixasVistas = 0;
        let velhos = 0;
        for (let i = 0; i < 18; i++) {
          // sempre de frente: se o boneco se vira no meio, o golpe pelas costas soma dano e a comparação não vale
          if (alvo.isValid) alvo.setRotation({ x: 0, y: 180 });
          await wait(1);
          faixasVistas = Math.max(faixasVistas, largos().length);
          velhos = Math.max(velhos, antigos().length);
        }
        const dano = antes - (alvo.isValid ? health(alvo)!.currentValue : 0);
        if (alvo.isValid) alvo.remove();
        return { dano, faixas: faixasVistas, velhos };
      };
      for (const act of ["s_fin", "s_charged"]) {
        const com = await golpe(act, true);
        const sem = await golpe(act, false);
        check(`${act}: desligado volta o corte antigo`, sem.faixas === 0 && sem.velhos >= 1 && com.faixas >= 1 && com.velhos === 0, JSON.stringify({ com, sem }));
        check(`${act}: o dano é igual com e sem`, com.dano > 0 && com.dano === sem.dano, `${com.dano} x ${sem.dano}`);
      }
      RASTRO_LARGO.ligado = false;
      check("desligado, a técnica desenha o de sempre", !faixaDaTecnica(q, "arte_enterro"));
      RASTRO_LARGO.ligado = true;
      await wait(20);
      check("no fim nada sobra", !largos().length, `${largos().length}`);
    });
  } catch (e) {
    fails++;
    log("FALHA [simrastro] erro", String(e), (e as Error).stack ?? "");
  } finally {
    RASTRO_LARGO.ligado = true;
    try {
      if (alvo?.isValid) alvo.remove();
      s?.disconnect();
    } catch {}
  }
  log(`===== SIM (rastro) ${fails ? "FALHOU" : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simrastro") void run();
});
