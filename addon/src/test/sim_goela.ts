/** O sopro da Goela da Fornalha: a camada da boca liga, apaga no fim, na morte, na troca de arma e na interrupção; o dano não muda com ela.
 *  scriptevent fendas:simgoela (SÓ no mundo de teste). O desenho só o cliente mostra. */
import { Entity, EntityHurtAfterEvent, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { BAFO_DITO, BAFO_FIM, BAFO_OLHAR } from "../classes/arsenal";
import { potencia } from "../classes/abilities";
import { sequencia } from "../classes/cinzas4";
import { depois } from "../classes/golpe_util";
import { PROPRIAS } from "../build/memory";
import { playAct } from "../combat/anim";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { JORRO } from "../core/camadas";
import { health, log } from "../core/util";
import { tryTech } from "../main";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const GOELA = "fendas:goela_fornalha";

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simgoela]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 620, 220, TEST_ZONE_Z + 500];
  let p: Player | undefined;
  try {
    await withArea(dim, "simgoela", { x: X - 14, y: Y - 2, z: Z - 14 }, { x: X + 14, y: Y + 8, z: Z + 14 }, async () => {
      await wait(20);
      for (let x = -12; x <= 12; x++) for (let z = -12; z <= 12; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
      const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 3.5 }, "Andarilho" + (system.currentTick % 1000), GameMode.Survival);
      const q = (p = s as unknown as Player);
      await wait(20);
      setClass(q, "paladino");
      const r = getRT(q);
      const eq = q.getComponent("minecraft:equippable")!;
      const camada = () => Number(q.getProperty(JORRO));
      const acesa = () => camada() === BAFO_OLHAR || camada() === BAFO_DITO;
      const sopra = async () => {
        q.teleport({ x: X + 0.5, y: Y, z: Z - 3.5 });
        eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(GOELA, 1));
        await wait(12);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.2, z: Z + 6 });
        await wait(6);
        r.cd.clear();
        r.exhaustedUntil = 0;
        r.livreEm = 0;
        r.st = maxSt(getData(q));
        return tryTech(q);
      };

      // ---- inteiro, contra um alvo: liga, segue ligada, apaga no fim e o dano é o de sempre ----
      const alvo = spawnMob(dim, "sentinela", { x: X + 0.5, y: Y, z: Z + 0.5 }, { tag: "fendas_teste" })!;
      alvo.addEffect("slowness", 2000, { amplifier: 10 });
      alvo.addEffect("weakness", 2000, { amplifier: 10 });
      const golpes: number[] = [];
      const cheio = (e: Entity) => e.isValid && (health(e)?.currentValue ?? 0) > 0 && health(e)?.resetToMaxValue();
      const ouve = world.afterEvents.entityHurt.subscribe((ev: EntityHurtAfterEvent) => {
        if (ev.hurtEntity.id === alvo.id && ev.damageSource.damagingEntity?.id === q.id) golpes.push(ev.damage), cheio(alvo);
      });
      check("o botão direito dispara", await sopra());
      await wait(3);
      check("a camada liga no começo", acesa(), String(camada()));
      let jatos = 0;
      for (let i = 0; i < BAFO_FIM - 15; i++) {
        await wait(1);
        jatos = Math.max(jatos, dim.getEntities({ type: "fendas:vfx_jato", location: q.location, maxDistance: 20 }).length);
      }
      check("continua ligada no último sopro", acesa(), String(camada()));
      check("alvo pego pela mira: direção ditada", camada() === BAFO_DITO && Math.abs(Number(q.getProperty("fendas:jorro_y"))) < 3, `${camada()} ${q.getProperty("fendas:jorro_y")}`);
      check("sem jato solto em entidade", jatos === 0, String(jatos));
      await wait(20);
      check("apaga no fim", camada() === 0, String(camada()));
      world.afterEvents.entityHurt.unsubscribe(ouve);
      const total = golpes.reduce((a, b) => a + b, 0);
      check("o alvo aguentou até o fim", alvo.isValid && (health(alvo)?.currentValue ?? 0) > 0);
      if (alvo.isValid) alvo.remove();
      // o mesmo calendário de golpes da técnica (8 sopros de d*0,1 e a explosão de d*0,6), sem chama nenhuma: o dano é o de antes
      const outro = spawnMob(dim, "sentinela", { x: X + 0.5, y: Y, z: Z + 0.5 }, { tag: "fendas_teste" })!;
      outro.addEffect("slowness", 2000, { amplifier: 10 });
      await wait(20);
      const ref: number[] = [];
      const ouve2 = world.afterEvents.entityHurt.subscribe((ev: EntityHurtAfterEvent) => {
        if (ev.hurtEntity.id === outro.id && ev.damageSource.damagingEntity?.id === q.id) ref.push(ev.damage), cheio(outro);
      });
      const d = PROPRIAS.bafo_fornalha.base * potencia();
      const bate = sequencia(q, "fogo", 41);
      for (let k = 10; k <= 38; k += 4) depois(q, k, () => void bate(outro, d * 0.1, 4));
      depois(q, 41, () => void bate(outro, d * 0.6, 30));
      await wait(70);
      world.afterEvents.entityHurt.unsubscribe(ouve2);
      const antes = ref.reduce((a, b) => a + b, 0);
      check("o dano sai igual", antes > 0 && Math.abs(total / antes - 1) < 0.08, `técnica ${total.toFixed(2)} (${golpes.length} golpes), calendário ${antes.toFixed(2)} (${ref.length})`);
      if (outro.isValid) outro.remove();

      // ---- sem alvo: segue o olhar ----
      await sopra();
      await wait(12);
      check("sem alvo: segue o olhar", camada() === BAFO_OLHAR, String(camada()));
      // ---- troca de arma no meio ----
      eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
      await wait(4);
      check("apaga na troca de arma", camada() === 0, String(camada()));
      eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(GOELA, 1));
      await wait(4);
      check("não reacende ao pegar de volta", camada() === 0, String(camada()));
      await wait(50);
      // ---- outro gesto toma o corpo ----
      await sopra();
      await wait(12);
      playAct(q, "dodge");
      await wait(4);
      check("apaga se o golpe é interrompido", camada() === 0, String(camada()));
      await wait(50);
      // ---- morte no meio ----
      await sopra();
      await wait(12);
      check("acesa antes da morte", acesa(), String(camada()));
      q.kill();
      await wait(4);
      check("apaga na morte", (health(q)?.currentValue ?? 0) <= 0 && camada() === 0, `vida ${health(q)?.currentValue}, ${camada()}`);
      s.respawn();
      await wait(20);
      check("renasce apagada", camada() === 0, String(camada()));
    });
  } catch (e) {
    fails++;
    log("ERRO [simgoela]", String(e), (e as Error).stack ?? "");
  }
  try {
    if (p?.isValid) (p as unknown as { disconnect(): void }).disconnect();
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 30 })) e.remove();
  } catch {}
  log(`===== SIM (goela) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simgoela") void run();
});
