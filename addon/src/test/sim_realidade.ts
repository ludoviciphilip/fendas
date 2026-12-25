/** Domínio Realidade: ponte de mana, mão de mana, flutuar e voar. scriptevent fendas:simrealidade (SÓ no mundo de teste) */
import { BlockVolume, Entity, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { LookDuration, SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { voando } from "../boss/antiaereo";
import { capTeste } from "../boss/capitao";
import { abreNevoa, nevoaTeste, vigiaArena } from "../boss/nevoa";
import { semRequisito } from "../build/memory";
import { ABILITIES, abilitiesFor } from "../classes/abilities";
import { getRT, maxMp, setClass } from "../combat/state";
import { getData } from "../core/data";
import { health, living, log } from "../core/util";
import { VOO as VOO_CAMADA } from "../core/camadas";
import { CUSTO, arremessa, realidadeTeste as R } from "../magia/realidade";
import { sustentando } from "../magia/sustenta";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simrealidade]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 3200, 180, TEST_ZONE_Z + 900];
  const C = { x: X + 0.5, y: Y, z: Z + 0.5 };
  const bonecos: SimulatedPlayer[] = [];
  const bichos: Entity[] = [];
  const pausa = capTeste.pausa;
  const fim: (() => void)[] = [];
  try {
    await withArea(dim, "simrealidade", { x: X - 40, y: Y - 8, z: Z - 40 }, { x: X + 40, y: Y + 30, z: Z + 40 }, async () => {
      await wait(20);
      // chão até z+4; dali para a frente é vazio, onde a ponte nasce
      const caixa = (h: number, z0: number, z1: number, b: string) => dim.fillBlocks(new BlockVolume({ x: X - 30, y: Y + h, z: Z + z0 }, { x: X + 30, y: Y + h, z: Z + z1 }), b);
      for (let h = -8; h <= 20; h++) caixa(h, -30, 30, "minecraft:air");
      caixa(-1, -30, 4, "minecraft:stone");
      caixa(-8, -30, 30, "minecraft:stone"); // rede para o boneco não sumir se a ponte falhar

      const boneco = (nome: string, at: Vector3) => {
        const s = spawnSimulatedPlayer({ dimension: dim, ...at }, nome + (system.currentTick % 1000), GameMode.Survival);
        bonecos.push(s);
        return s;
      };
      const s = boneco("Real", C);
      const p = s as unknown as Player;
      await wait(120); // o kit de boas-vindas chega com atraso
      setClass(p, "mago");
      const d = getData(p);
      d.bonus.int = 30;
      d.bonus.men = 20;
      d.learned = ["ponte_mana", "mao_mana", "flutuar", "voar"];
      d.equip = [...d.learned];
      semRequisito.add(p.id);
      const inv = p.getComponent("minecraft:inventory")!.container;
      inv.clearAll();
      inv.setItem(0, new ItemStack("fendas:cajado_aprendiz", 1));
      p.selectedSlotIndex = 0;
      const r = getRT(p);
      const enche = () => ((r.mp = maxMp(d)), r.cd.clear());
      const olha = (x: number, y: number, z: number) => s.lookAtLocation({ x, y, z }, LookDuration.Continuous);
      const usa = async (id: string) => {
        r.cd.clear();
        ABILITIES.get(id)!.cast(p);
        await wait(4);
      };
      // monstro que nasce na arena fere o boneco e parece defeito do pouso
      const vigia = system.runInterval(() => {
        for (const e of dim.getEntities({ families: ["monster"], location: C, maxDistance: 45 })) if (!bichos.some((b) => b.id === e.id)) e.remove();
      }, 10);
      const dor = world.afterEvents.entityHurt.subscribe((ev) => {
        if (bonecos.some((b) => b.id === ev.hurtEntity.id)) log("[simrealidade] dor", (ev.hurtEntity as Player).name, ev.damageSource.cause, ev.damageSource.damagingEntity?.typeId ?? "-", ev.damage.toFixed(1), `y ${(ev.hurtEntity.location.y - Y).toFixed(1)}`);
      });
      fim.push(() => (system.clearRun(vigia), world.afterEvents.entityHurt.unsubscribe(dor)));
      const lista = abilitiesFor(p).map((a) => a.id);
      check("as quatro aparecem com o cajado na mão", ["ponte_mana", "mao_mana", "flutuar", "voar"].every((i) => lista.includes(i)), lista.join(","));
      const poe = async (at: Vector3 = C) => {
        s.stopMoving();
        p.teleport(at);
        p.clearVelocity();
        olha(X + 0.5, at.y + 1.6, Z + 30);
        health(p)?.resetToMaxValue();
        enche();
        await wait(10);
      };

      // ---------------- ponte ----------------
      const placas = () => {
        let n = 0;
        for (let x = X - 6; x <= X + 6; x++)
          for (let y = Y - 4; y <= Y + 6; y++)
            for (let z = Z - 6; z <= Z + 30; z++) if (dim.getBlock({ x, y, z })?.typeId === "fendas:ponte_mana") n++;
        return n;
      };
      await poe();
      const marco = { x: X, y: Y - 1, z: Z + 8 };
      dim.getBlock(marco)!.setType("minecraft:gold_block");
      const gasto = async () => {
        enche();
        r.mp -= 30; // abaixo do teto, para a regeneração contar igual nas duas medidas
        const antes = r.mp;
        await wait(20);
        return antes - r.mp;
      };
      await usa("ponte_mana");
      const pequena = placas();
      const gasto1 = await gasto();
      s.moveRelative(0, 1, 0.5);
      for (let i = 0; i < 60; i += 5) {
        enche();
        await wait(5);
      }
      s.stopMoving();
      await wait(6);
      const grande = placas();
      check("ponte: aparece e cresce andando", grande > pequena + 6, `${pequena} -> ${grande}`);
      check("ponte: segura quem anda no vazio", p.location.z > Z + 7 && p.location.y > Y - 1.5, `${p.location.y.toFixed(1)} em z ${(p.location.z - Z).toFixed(1)}`);
      check("ponte: não troca bloco que já existe", dim.getBlock(marco)?.typeId === "minecraft:gold_block");
      check("ponte: anotada no mundo", R.registro().size === grande, `${R.registro().size} anotados, ${grande} no mundo`);
      const gasto2 = await gasto();
      check("ponte: maior custa mais", gasto2 > gasto1 + 0.5, `${gasto1.toFixed(1)} -> ${gasto2.toFixed(1)} por segundo`);
      p.teleport(C);
      await usa("ponte_mana");
      check("ponte: usar de novo solta, sem sumir na hora", !sustentando(p) && placas() > grande / 2, `${placas()}`);
      await wait(60 + grande * 3 + 20);
      check("ponte: some depois do aviso", placas() === 0 && R.registro().size === 0, `${placas()} no mundo, ${R.registro().size} anotados`);
      // reinício
      await poe({ x: X + 0.5, y: Y, z: Z + 4.5 });
      await usa("ponte_mana");
      await wait(10);
      const antes = placas();
      R.esquece();
      R.varre();
      await wait(2);
      check("ponte: limpa depois de um reinício", antes > 0 && placas() === 0 && R.registro().size === 0, `${antes} -> ${placas()}`);
      dim.getBlock(marco)!.setType("minecraft:air");
      caixa(-1, -30, 30, "minecraft:stone");

      // ---------------- mão ----------------
      const cria = (tipo: string, at: Vector3, inimigo = false) => {
        const e = dim.spawnEntity(tipo as never, at);
        e.addTag("fendas_teste");
        if (inimigo) e.addTag("fendas_inimigo");
        e.addEffect("slowness", 20000, { amplifier: 255, showParticles: false });
        e.addEffect("fire_resistance", 20000, { showParticles: false });
        bichos.push(e);
        return e;
      };
      const mira = async (q: Vector3) => {
        await poe();
        s.lookAtLocation(q, LookDuration.Continuous);
        await wait(10);
      };
      const vaca = cria("minecraft:cow", { x: C.x, y: Y, z: C.z + 4 });
      await mira({ x: C.x, y: Y + 0.8, z: C.z + 4 });
      await usa("mao_mana");
      check("mão: prende a criatura", R.maos.get(p.id)?.e.id === vaca.id);
      olha(C.x + 6, Y + 4, C.z);
      await wait(20);
      check("mão: carrega com o olhar", vaca.location.x > C.x + 2 && vaca.location.y > Y + 1, `${(vaca.location.x - C.x).toFixed(1)}, ${(vaca.location.y - Y).toFixed(1)}`);
      const vida = health(vaca)!.currentValue;
      await usa("mao_mana");
      await wait(60);
      check("mão: usar de novo solta sem machucar", !R.maos.size && health(vaca)!.currentValue >= vida, `${vida} -> ${health(vaca)!.currentValue}`);
      vaca.remove();

      const inimigo = cria("minecraft:villager_v2", { x: C.x, y: Y, z: C.z + 4 }, true);
      await mira({ x: C.x, y: Y + 1, z: C.z + 4 });
      await usa("mao_mana");
      olha(C.x, Y + 2, C.z + 20);
      await wait(10);
      const h0 = health(inimigo)!.currentValue;
      check("mão: o ataque arremessa", arremessa(p));
      check("mão: o clique não mexe no mundo na hora (vem de dentro do evento de dano)", R.maos.has(p.id));
      await wait(2);
      check("mão: logo depois a mão está vazia", !R.maos.has(p.id));
      await wait(50);
      check("mão: o impacto fere o inimigo", !inimigo.isValid || health(inimigo)!.currentValue < h0, inimigo.isValid ? `${h0} -> ${health(inimigo)!.currentValue}` : "morreu");
      if (inimigo.isValid) inimigo.remove();

      capTeste.pausa = true;
      const chefe = spawnMob(dim, "capitao_bandido", { x: C.x, y: Y, z: C.z + 5 }, { tag: "fendas_teste" })!;
      chefe.addEffect("slowness", 20000, { amplifier: 255, showParticles: false });
      bichos.push(chefe);
      await mira({ x: C.x, y: Y + 1, z: C.z + 5 });
      await usa("mao_mana");
      check("mão: chefe não é carregado", !R.maos.size && !sustentando(p));
      chefe.remove();

      const b = { x: X, y: Y, z: Z + 4 };
      const poeBloco = async (tipo: string) => {
        dim.getBlock(b)!.setType(tipo);
        await mira({ x: b.x + 0.5, y: b.y + 0.5, z: b.z + 0.5 });
        await usa("mao_mana");
      };
      await poeBloco("minecraft:chest");
      check("mão: recusa o baú", !R.maos.size && dim.getBlock(b)?.typeId === "minecraft:chest");
      await poeBloco("minecraft:bedrock");
      check("mão: recusa o inquebrável", !R.maos.size && dim.getBlock(b)?.typeId === "minecraft:bedrock");
      await poeBloco("fendas:cloudstone");
      check("mão: recusa bloco do Fendas", !R.maos.size && dim.getBlock(b)?.typeId === "fendas:cloudstone");
      await poeBloco("minecraft:stone_bricks");
      check("mão: o bloco sai do lugar, anotado", R.maos.size === 1 && !!dim.getBlock(b)?.isAir && R.lerGuardados().length === 1);
      const conta = () => {
        let n = 0;
        for (let x = X - 8; x <= X + 8; x++) for (let y = Y; y <= Y + 8; y++) for (let z = Z - 8; z <= Z + 10; z++) if (dim.getBlock({ x, y, z })?.typeId === "minecraft:stone_bricks") n++;
        return n;
      };
      await usa("mao_mana");
      check("mão: o bloco volta a ser bloco, um só", conta() === 1 && !R.lerGuardados().length && !dim.getEntities({ type: "fendas:bloco_mana", location: C, maxDistance: 30 }).length, `${conta()}`);
      dim.fillBlocks(new BlockVolume({ x: X - 8, y: Y, z: Z - 8 }, { x: X + 8, y: Y + 8, z: Z + 10 }), "minecraft:air");
      await poeBloco("minecraft:stone_bricks");
      R.esquece();
      R.varre();
      await wait(2);
      check("mão: depois de um reinício o bloco volta à origem", dim.getBlock(b)?.typeId === "minecraft:stone_bricks" && !R.lerGuardados().length && !dim.getEntities({ type: "fendas:bloco_mana", location: C, maxDistance: 30 }).length);
      dim.getBlock(b)!.setType("minecraft:air");

      const amigo = boneco("Amigo", { x: C.x, y: Y, z: C.z + 4 });
      const q = amigo as unknown as Player;
      await wait(40);
      q.teleport({ x: C.x, y: Y, z: C.z + 4 });
      amigo.isSneaking = true;
      await mira({ x: C.x, y: Y + 1, z: C.z + 4 });
      await usa("mao_mana");
      check("mão: amigo agachado recusa", !R.maos.size);
      amigo.isSneaking = false;
      await mira({ x: C.x, y: Y + 1.2, z: C.z + 4 });
      const hq = health(q)!.currentValue;
      await usa("mao_mana");
      olha(C.x, Y + 8, C.z + 3);
      await wait(30);
      check("mão: leva o amigo", R.maos.get(p.id)?.e.id === q.id && q.location.y > Y + 2, `${(q.location.y - Y).toFixed(1)}`);
      await usa("mao_mana");
      await wait(120);
      check("mão: o amigo desce sem dano", q.isOnGround && health(q)!.currentValue >= hq, `${hq} -> ${health(q)!.currentValue}`);
      q.teleport({ x: C.x + 15, y: Y, z: C.z });

      // ---------------- flutuar ----------------
      await poe({ x: C.x, y: Y + 12, z: C.z });
      await usa("flutuar");
      R.comandos.set(p.id, { frente: 0, pulo: true, agacha: false, corre: false });
      await wait(10);
      const y1 = p.location.y;
      await wait(30);
      check("flutuar: paira", Math.abs(p.location.y - y1) < 1.5, `${y1.toFixed(1)} -> ${p.location.y.toFixed(1)}`);
      check("flutuar: o antiaéreo enxerga", voando(p));
      await usa("flutuar");
      await wait(150);
      check("flutuar: pousa vivo e sem dano", living(p) && p.isOnGround && health(p)!.currentValue >= health(p)!.effectiveMax - 0.5);

      // ---------------- voo ----------------
      await poe();
      await usa("voar");
      const voo = (frente: number, pulo = false) => R.comandos.set(p.id, { frente, pulo, agacha: false, corre: false });
      voo(0, true);
      await wait(30);
      voo(0);
      check("voo: sobe", p.location.y - Y > 3, `${(p.location.y - Y).toFixed(1)}`);
      check("voo: a aura acende no corpo", Number(p.getProperty(VOO_CAMADA)) > 0, String(p.getProperty(VOO_CAMADA)));
      await wait(20);
      const parado = { ...p.location };
      await wait(20);
      check("voo: para no ar", Math.hypot(p.location.x - parado.x, p.location.y - parado.y, p.location.z - parado.z) < 1.5);
      enche();
      voo(1);
      const z0 = p.location.z;
      await wait(45);
      check("voo: anda para onde olha", p.location.z - z0 > 9, `${(p.location.z - z0).toFixed(1)}`);
      check("voo: o antiaéreo enxerga", voando(p));
      voo(0);
      r.mp = CUSTO.voar.base / 4;
      await wait(20);
      check("voo: acaba sem mana", !sustentando(p));
      check("voo: a aura apaga", p.getProperty(VOO_CAMADA) === 0, String(p.getProperty(VOO_CAMADA)));
      await wait(200);
      check("voo: pousa vivo", living(p) && p.isOnGround && health(p)!.currentValue >= health(p)!.effectiveMax - 0.5);
      check("voo: sem mana tem preço", (r.cd.get("voar") ?? 0) > system.currentTick);

      // arena trancada: não sai pelos lados nem por cima
      await poe();
      const guarda = spawnMob(dim, "capitao_bandido", { x: C.x + 6, y: Y, z: C.z }, { tag: "fendas_teste" })!;
      guarda.addEffect("slowness", 20000, { amplifier: 255, showParticles: false });
      bichos.push(guarda);
      p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
      vigiaArena({ siteId: "simrealidade", centro: C, raio: 12, chefe: guarda, limites: { min: { x: X - 12, y: Y, z: Z - 12 }, max: { x: X + 12, y: Y + 8, z: Z + 12 } } });
      await wait(30);
      const A = nevoaTeste.arenas.get("simrealidade");
      check("arena: trancou com o boneco dentro", !!A?.fechada && A.dentro.has(p.id));
      await usa("voar");
      let alto = 0, fora = 0;
      voo(1, true);
      for (let i = 0; i < 90; i += 3) {
        enche();
        await wait(3);
        alto = Math.max(alto, p.location.y - Y);
      }
      voo(1);
      for (let i = 0; i < 90; i += 3) {
        enche();
        await wait(3);
        fora = Math.max(fora, p.location.z - (Z + 13));
      }
      check("arena: voa dentro sem atravessar", !!A && alto > 2 && alto < A.forma.y1 - Y && fora <= 0, `máx ${alto.toFixed(1)}, passou ${fora.toFixed(1)}`);
      await usa("voar");
      abreNevoa("simrealidade", "fim do teste");
      semRequisito.delete(p.id);
      p.getComponent("minecraft:equippable")?.setEquipment(EquipmentSlot.Mainhand, undefined);
    });
  } catch (x) {
    fails++;
    log("ERRO [simrealidade]", String(x), (x as Error).stack ?? "");
  }
  capTeste.pausa = pausa;
  for (const f of fim) f();
  try {
    abreNevoa("simrealidade", "fim do teste");
    for (const e of bichos) if (e.isValid) e.remove();
    for (const s of bonecos) s.disconnect();
    R.varre();
  } catch (e) {
    log("[simrealidade] limpeza falhou", String(e));
  }
  log(`===== SIM (realidade) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simrealidade") void run();
});
