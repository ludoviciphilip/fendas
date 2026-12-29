/** Efeitos de encantamento (encantos.ts): o desenho certo em cada golpe, o mesmo dano e o limite de malhas. scriptevent fendas:simencantos */
import { EnchantmentType, Entity, EntityDamageCause, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { CARGA } from "../combat/golpes";
import { mostraEncantos, visual } from "../combat/encantos";
import { AURA, valorDaAura } from "../core/camadas";
import { maxSt, getRT, setClass } from "../combat/state";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
type Ench = [string, number][];
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simencantos]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 620, 220, TEST_ZONE_Z + 500];
  let p: Player | undefined;
  try {
    await withArea(dim, "simencantos", { x: X - 10, y: Y - 2, z: Z - 10 }, { x: X + 10, y: Y + 6, z: Z + 10 }, async () => {
      await wait(20);
      const piso = (id: string, teto: string) => {
        for (let x = -8; x <= 8; x++)
          for (let z = -8; z <= 8; z++) {
            dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType(id);
            dim.getBlock({ x: X + x, y: Y + 5, z: Z + z })?.setType(teto); // sem sol: o morto-vivo não queima
          }
      };
      piso("minecraft:stone", "minecraft:glass");
      for (const e of dim.getEntities({ families: ["monster"], location: { x: X, y: Y, z: Z }, maxDistance: 30 })) e.remove();
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 3.5 }, "Encantado" + (system.currentTick % 1000), GameMode.Survival);
      p = s as unknown as Player;
      const q = p;
      await wait(20);
      setClass(q, "paladino");
      const r = getRT(q);
      const mao = (id: string | undefined, ench: Ench = []) => {
        let item: ItemStack | undefined;
        if (id) {
          item = new ItemStack(id, 1);
          const en = item.getComponent("minecraft:enchantable");
          for (const [tipo, level] of ench) en?.addEnchantment({ type: new EnchantmentType(tipo), level });
        }
        q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, item);
      };
      /** malhas nascidas desde a última limpeza, sem o prefixo "fendas:vfx_" */
      const vistas: string[] = [];
      const olho = world.afterEvents.entitySpawn.subscribe((ev) => {
        try {
          if (ev.entity.typeId.startsWith("fendas:vfx_")) vistas.push(ev.entity.typeId.slice(11));
        } catch {}
      });
      /** um golpe num alvo parado; devolve o dano do primeiro acerto e as malhas */
      const golpe = async (alvoId: string, arma: string, ench: Ench, forte = false, vida?: number) => {
        const e: Entity = dim.spawnEntity(alvoId, { x: X + 0.5, y: Y, z: Z - 3.5 + 2.4 });
        e.addTag("fendas_teste");
        e.addEffect("slowness", 2000, { amplifier: 10 });
        e.addEffect("weakness", 2000, { amplifier: 10 });
        e.addEffect("resistance", 2000, { amplifier: 2 });
        for (const k of ["head", "chest", "legs", "feet"]) e.runCommand(`replaceitem entity @s slot.armor.${k} 0 air`);
        q.teleport({ x: X + 0.5, y: Y, z: Z - 3.5 });
        health(q)?.resetToMaxValue();
        mao(arma, ench);
        await wait(14);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 6 });
        e.teleport({ x: X + 0.5, y: Y, z: Z - 3.5 + 2.4 }, { facingLocation: { x: X + 0.5, y: Y, z: Z - 3.5 } });
        r.st = maxSt(getData(q));
        Object.assign(r, { dodgeStartTick: -9999, correuEm: -9999, carga: 0, comboStep: 0, exhaustedUntil: 0, weakUntil: 0, livreEm: 0, fila: undefined });
        await wait(3);
        if (forte) {
          r.lastCombat = system.currentTick;
          s.isSneaking = true;
          await wait(CARGA + 4);
        }
        if (vida !== undefined) health(e)?.setCurrentValue(vida);
        let dano = 0;
        const o = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && !dano && ev.damageSource.cause === EntityDamageCause.entityAttack && (dano = ev.damage)));
        vistas.length = 0;
        // o devastador às vezes arremessa o jogador antes do golpe: põe os dois de volta no lugar
        for (let v = 0; v < 6 && (Math.abs(q.location.y - Y) > 0.1 || Math.hypot(q.location.x - X - 0.5, q.location.z - Z + 3.5) > 0.3); v++) {
          q.clearVelocity();
          q.teleport({ x: X + 0.5, y: Y, z: Z - 3.5 });
          s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 6 });
          await wait(2);
        }
        s.attack();
        for (let i = 0; i < (forte ? 30 : 20); i++) {
          // de frente até o golpe chegar: a aranha às vezes se vira, e o golpe pelas costas dá uma vez e meia o dano
          if (e.isValid && !dano) e.setRotation({ x: 0, y: 180 });
          await wait(1);
        }
        world.afterEvents.entityHurt.unsubscribe(o);
        s.isSneaking = false;
        if (e.isValid) e.remove();
        const malhas = [...vistas];
        await wait(14);
        return { dano, malhas, txt: `dano ${dano.toFixed(2)}, ${malhas.join("+") || "sem malha"}` };
      };
      const enc = (m: string[]) => m.filter((x) => x.startsWith("enc_"));
      /** o corte no cenário (0.16.0) tem limite próprio e fica no chão ou na parede: não conta como efeito no ar */
      const semMarca = (m: string[]) => m.filter((x) => !x.startsWith("marca_"));
      const COMUM = "minecraft:ravager"; // muita vida, nem morto-vivo nem artrópode
      const casos: [string, string, string, number, string, RegExp][] = [
        // encantamento, estilo, arma, nível, alvo, impacto
        ["fire_aspect", "fogo", "minecraft:iron_sword", 2, COMUM, /^enc_hitm_fogo$/],
        ["smite", "sagrado", "minecraft:iron_sword", 5, "minecraft:husk", /^enc_hitm_sagrado$/],
        ["bane_of_arthropods", "veneno", "minecraft:iron_sword", 5, "minecraft:spider", /^enc_patas$/],
        ["sharpness", "arcano", "minecraft:iron_sword", 1, COMUM, /^enc_hit_arcano$/],
        ["knockback", "vento", "minecraft:iron_sword", 2, COMUM, /^enc_hitm_vento$/],
        ["looting", "sorte", "minecraft:iron_sword", 3, COMUM, /^enc_hitm_sorte$/],
        ["impaling", "gelo", "minecraft:trident", 5, COMUM, /^enc_hitm_gelo$/],
        ["channeling", "raio", "minecraft:trident", 1, COMUM, /^enc_hitm_raio$/],
        ["riptide", "agua", "minecraft:trident", 3, COMUM, /^enc_hitm_agua$/],
        ["loyalty", "agua", "minecraft:trident", 1, COMUM, /^enc_hit_agua$/],
        ["density", "sombra", "minecraft:mace", 5, COMUM, /^enc_hitm_sombra$/],
        ["breach", "sombra", "minecraft:mace", 4, COMUM, /^enc_hitm_sombra$/],
        ["wind_burst", "vento", "minecraft:mace", 3, COMUM, /^enc_hitm_vento$/],
        // armas do mod (todas aceitam encantamentos de espada)
        ["fire_aspect", "fogo", "fendas:katana_ferro", 2, COMUM, /^enc_hitm_fogo$/],
        ["sharpness", "arcano", "fendas:luvas_ferro", 5, COMUM, /^enc_hitm_arcano$/],
        ["smite", "sagrado", "fendas:maca_ferro", 5, "minecraft:husk", /^enc_hitm_sagrado$/],
      ];
      for (const [id, st, arma, nivel, alvo, imp] of casos) {
        visual.ligado = false;
        const antes = await golpe(alvo, arma, [[id, nivel]]);
        visual.ligado = true;
        const g = await golpe(alvo, arma, [[id, nivel]]);
        const n = `${id} ${nivel} em ${arma.split(":")[1]}`;
        check(`${n}: corte e impacto de ${st}`, enc(g.malhas).some((x) => new RegExp(`^enc_(corte|auram?)_${st}$`).test(x)) && enc(g.malhas).some((x) => imp.test(x)), g.txt);
        check(`${n}: dano igual ao de antes`, g.dano > 0 && Math.abs(g.dano - antes.dano) < 0.01, `${antes.dano.toFixed(2)} -> ${g.dano.toFixed(2)}`);
        check(`${n}: leve usa no máximo 2 malhas`, g.malhas.length <= 2, g.txt);
      }
      // ---- Julgamento e Ruína distinguem o alvo ----
      const vivo = await golpe(COMUM, "minecraft:iron_sword", [["smite", 5]]);
      check("Julgamento em quem não é morto-vivo: só o brilho", vivo.malhas.includes("enc_brilho") && !vivo.malhas.some((x) => /^enc_hitm?_sagrado/.test(x)), vivo.txt);
      const semAranha = await golpe(COMUM, "minecraft:iron_sword", [["bane_of_arthropods", 5]]);
      check("Ruína fora de artrópode: sem patas", !semAranha.malhas.includes("enc_patas") && semAranha.malhas.includes("enc_hitm_veneno"), semAranha.txt);
      // ---- dois encantamentos ----
      const dois: Ench = [["fire_aspect", 2], ["smite", 5]];
      const leve = await golpe("minecraft:husk", "minecraft:iron_sword", dois);
      check("dois no leve: o primeiro no corte, o segundo no impacto", leve.malhas.some((x) => /_fogo$/.test(x)) && leve.malhas.includes("enc_hitm_sagrado") && !leve.malhas.includes("enc_hitm_fogo") && leve.malhas.length <= 2, leve.txt);
      const forte = await golpe("minecraft:husk", "minecraft:iron_sword", dois, true);
      check("dois no carregado: os dois impactos, até 4 malhas", forte.malhas.includes("enc_hitm_fogo") && forte.malhas.includes("enc_hitm_sagrado") && semMarca(forte.malhas).length <= 4, forte.txt);
      // ---- armas especiais ----
      const esp = await golpe(COMUM, "fendas:celeste_sword", [["fire_aspect", 2]]);
      check("especial mantém o próprio corte e só soma o impacto", esp.malhas.includes("fio_ceu") && enc(esp.malhas).join() === "enc_hitm_fogo", esp.txt);
      const espF = await golpe(COMUM, "fendas:celeste_sword", dois, true);
      check("especial no carregado: um só impacto encantado", enc(espF.malhas).length === 1 && espF.malhas.some((x) => x.startsWith("largo_")) && !espF.malhas.includes("corte_ceu"), espF.txt);
      // ---- Pilhagem: o lampejo quando morre ----
      const morte = await golpe(COMUM, "minecraft:iron_sword", [["looting", 3]], false, 1);
      check("Pilhagem: lampejo na morte", morte.malhas.includes("enc_morte") && morte.malhas.length <= 2, morte.txt);
      const sem = await golpe(COMUM, "minecraft:iron_sword", []);
      check("sem encantamento: nada de enc_", !enc(sem.malhas).length, sem.txt);
      // ---- aura: camada no jogador, sem entidade ----
      const aura = async (arma: string | undefined, ench: Ench, camera: string) => {
        q.teleport({ x: X + 0.5, y: Y, z: Z - 3.5 });
        q.setDynamicProperty("fendas:camMode", camera);
        vistas.length = 0;
        mao(arma, ench);
        await wait(8);
        return { v: Number(q.getProperty(AURA)), malhas: enc(vistas) };
      };
      const fogo = await aura("minecraft:iron_sword", [["fire_aspect", 2]], "acao");
      check("aura: fogo na espada, sem entidade", fogo.v === valorDaAura("fogo", "minecraft:iron_sword") && fogo.v > 0 && !fogo.malhas.length, `${fogo.v} ${fogo.malhas.join("+")}`);
      const primeira = await aura("minecraft:iron_sword", [["fire_aspect", 2]], "vanilla");
      check("aura: também ligada na câmera do jogo (quem esconde em 1ª pessoa é o aparelho)", primeira.v === fogo.v);
      const luva = await aura("fendas:luvas_ferro", [["sharpness", 1]], "acao");
      const katana = await aura("fendas:katana_ferro", [["sharpness", 1]], "acao");
      check("aura: o comprimento muda com o tipo de arma", luva.v > 0 && katana.v > 0 && luva.v !== katana.v, `${luva.v} ${katana.v}`);
      check("aura: some ao guardar", (await aura(undefined, [], "acao")).v === 0);
      check("aura: arma sem encantamento não tem", (await aura("minecraft:iron_sword", [], "acao")).v === 0);
      check("aura: especial mantém o efeito próprio", (await aura("fendas:celeste_sword", [["fire_aspect", 2]], "acao")).v === 0);
      q.setDynamicProperty("fendas:camMode", "vanilla");
      // ---- demonstração ----
      const mochila = q.getComponent("minecraft:inventory")!.container!;
      mochila.clearAll();
      mostraEncantos(q);
      let armas = 0;
      const enchs: string[] = [];
      for (let i = 0; i < mochila.size; i++) {
        const it = mochila.getItem(i);
        if (!it) continue;
        armas++;
        for (const e of it.getComponent("minecraft:enchantable")?.getEnchantments() ?? []) enchs.push(e.type.id.replace("minecraft:", ""));
      }
      check("kit de demonstração", armas === 8 && enchs.length === 11, `${armas} armas: ${enchs.join(" ")}`);
      mochila.clearAll();
      world.afterEvents.entitySpawn.unsubscribe(olho);
      piso("minecraft:air", "minecraft:air");
    });
  } catch (e) {
    fails++;
    log("ERRO [simencantos]", String(e), (e as Error)?.stack ?? "");
  }
  visual.ligado = true;
  (p as unknown as { disconnect(): void } | undefined)?.disconnect();
  log(`===== SIM (encantos) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simencantos") void run();
});
