/** Vida inicial por origem, +2 por ponto de Vigor, troca sem cura nem morte, renascer cheio e reentrada. scriptevent fendas:simvida */
import { EntityDamageCause, GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { CLASSES, CLASS_BY_ID, vidaDaOrigem } from "../classes/defs";
import { applyVigor, dropRT, getRT, setClass, vidaMaxima } from "../combat/state";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
/** nível 1, sem povo: o que o dono pediu */
const ALVO: Record<string, number> = { mago: 16, feiticeiro: 14, bardo: 16, druida: 18, bruxo: 18, arqueiro: 24, assassino: 24, monge: 24, guerreiro: 32, paladino: 32 };

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x: unknown = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simvida]", n, String(x)));
  const dim = world.getDimension("overworld"), X = TEST_ZONE_X + 1760, Y = 200, Z = TEST_ZONE_Z;
  dim.runCommand(`tickingarea add circle ${X} ${Y} ${Z} 2 simvida true`);
  await wait(60);
  dim.runCommand(`fill ${X - 4} ${Y - 1} ${Z - 4} ${X + 4} ${Y - 1} ${Z + 4} stone`);
  const p = spawnSimulatedPlayer({ dimension: dim, x: X, y: Y, z: Z }, "Cacador55", GameMode.Survival) as unknown as Player;
  try {
    await wait(40);
    const d = getData(p);
    const h = () => health(p)!;
    const agora = () => `${h().currentValue.toFixed(1)}/${h().effectiveMax}`;
    const aplica = async () => {
      applyVigor(p);
      await wait(20);
    };
    d.race = "";
    d.cls = "";
    await aplica();
    check("sem origem: 20", h().effectiveMax === 20, agora());
    d.race = "mudapele";
    await aplica();
    check("sem origem, o povo não mexe: 20", h().effectiveMax === 20, agora());
    d.race = "";

    check("todas as origens na tabela", CLASSES.every((c) => ALVO[c.id] !== undefined) && CLASSES.length === Object.keys(ALVO).length);
    for (const c of CLASSES) {
      d.bonus.vig = 0;
      setClass(p, c.id);
      await wait(20);
      check(`${c.id}: nível 1`, h().effectiveMax === ALVO[c.id] && vidaDaOrigem(c) === ALVO[c.id], agora());
      for (let k = 1; k <= 3; k++) {
        d.bonus.vig = k;
        await aplica();
        check(`${c.id}: +${k} de Vigor vale +${2 * k}`, h().effectiveMax === ALVO[c.id] + 2 * k, agora());
      }
    }

    // qualquer par a partir de 14 (a versão seguinte pode baixar as bases)
    d.bonus.vig = 0;
    setClass(p, "mago");
    await wait(20);
    const mago = CLASS_BY_ID.get("mago")!, base = mago.vida;
    try {
      for (const T of [14, 16, 18, 20, 22, 24, 26, 28, 40, 14]) {
        mago.vida = T - 2 * (mago.attrs.vig ?? 0);
        await aplica();
        check(`máximo ${T}`, h().effectiveMax === T && vidaMaxima(d) === T, agora());
      }
    } finally {
      mago.vida = base;
    }

    // trocar o bônus: não cura, não mata, não corta
    setClass(p, "druida");
    await wait(20);
    for (const [vida, bonus] of [[5, 1], [5, 2], [5, 9], [5, 0], [1, 1], [1, 0], [18, 1], [18, 8], [18, 0]]) {
      h().setCurrentValue(vida);
      d.bonus.vig = bonus;
      await aplica();
      check(`vida ${vida}, Vigor +${bonus}: fica igual`, h().currentValue > vida - 0.01 && h().currentValue < vida + 1 && h().effectiveMax === 18 + 2 * bonus, agora());
    }
    d.bonus.vig = 9;
    await aplica();
    h().setCurrentValue(30);
    d.bonus.vig = 0;
    await aplica();
    check("máximo menor que a vida: fica no máximo", h().currentValue === 18, agora());

    // golpe no meio da troca vale (dois pedidos seguidos também não se atrapalham)
    for (const [bonus, atraso] of [[1, 1], [4, 2], [5, 3]]) {
      h().setCurrentValue(16);
      let levou = 0;
      const ouve = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === p.id && (levou += ev.damage)));
      d.bonus.vig = bonus;
      applyVigor(p);
      applyVigor(p);
      await wait(atraso);
      p.applyDamage(4, { cause: EntityDamageCause.override });
      await wait(14);
      world.afterEvents.entityHurt.unsubscribe(ouve);
      check(`golpe ${atraso} tick(s) depois da troca`, levou > 0 && h().currentValue > 16 - levou - 0.01 && h().currentValue < 16 - levou + 1, `${agora()}, levou ${levou}`);
      await wait(20);
    }

    // reentrada: o mesmo caminho da entrada no mundo (estado da sessão zerado)
    h().setCurrentValue(7);
    dropRT(p.id);
    getRT(p).vigorApplied = -1;
    await aplica();
    check("reentrar não cura nem perde o máximo", h().currentValue >= 7 && h().currentValue < 8 && h().effectiveMax === vidaMaxima(d), agora());
    // personagem antigo: corpo sem a vida do mod
    p.removeEffect("health_boost");
    p.triggerEvent("fendas:vida_limpa");
    await wait(10);
    log("[simvida] sem o corpo do mod:", agora());
    await aplica();
    await wait(60);
    check("personagem antigo chega ao máximo", h().effectiveMax === vidaMaxima(d), agora());

    for (const [cls, bonus] of [["mago", 0], ["guerreiro", 3]] as const) {
      d.bonus.vig = bonus;
      setClass(p, cls);
      await wait(20);
      p.kill();
      await wait(40);
      check(`${cls}: /kill mata`, (health(p)?.currentValue ?? 0) <= 0);
      (p as unknown as { respawn(): boolean }).respawn();
      await wait(60);
      check(`${cls}: renasce cheio`, h().currentValue === h().effectiveMax && h().effectiveMax === ALVO[cls] + 2 * bonus, agora());
    }
  } catch (e) {
    check("sem erro", false, String((e as Error)?.stack ?? e));
  }
  (p as unknown as { disconnect(): void }).disconnect();
  dim.runCommand("tickingarea remove simvida");
  log(`===== SIM (vida) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simvida") void run();
});
