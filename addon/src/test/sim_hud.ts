/** HUD: formato do título e corações do jogo escondidos só com a HUD ligada. Disparo: scriptevent fendas:simhud */
import { GameMode, HudElement, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { addXp } from "../combat/state";
import { getData } from "../core/data";
import { log } from "../core/util";
import { devolvePonto, gastaPonto } from "../ui/menu";
import { HUD_CAMPOS, buildHudString } from "../ui/hud";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simhud]", n, x));
  const p = spawnSimulatedPlayer({ dimension: world.getDimension("overworld"), x: TEST_ZONE_X, y: 200, z: TEST_ZONE_Z }, "Andarilho" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  try {
    const d = getData(p);
    d.hud = true;
    await wait(60);
    const s = buildHudString(p) ?? "";
    check("campos no formato", /^fhud:([a-d][a-z]){4}[a-d]{3}[nx]Vida [\d/ ]{11}Mana [\d/ ]{11}Stamina [\d/ ]{8} *Nv ?\d+ */.test(s) && s.length > HUD_CAMPOS && s.slice(65, 72).includes("Nv"), JSON.stringify(s));
    addXp(p, 10, "teste");
    addXp(p, 5, "teste");
    const x = (buildHudString(p) ?? "").slice(72, HUD_CAMPOS - 1);
    check("XP na HUD: barra, falta e ganho", x.length === 22 && /^[a-d][a-z]XP \d+\/\d+ \+15 *$/.test(x), JSON.stringify(x));
    const [lv, cx] = [d.lvl, d.xp];
    Object.assign(d, { lvl: 150, xp: 140500 });
    const alto = buildHudString(p) ?? "";
    check("XP em nível alto cabe no campo", /XP 140,5k\/141,0k( \+\d+)? *$/.test(alto.slice(72, HUD_CAMPOS - 1)) && alto.slice(65, 72).includes("Nv150"), JSON.stringify(alto.slice(65, HUD_CAMPOS - 1)));
    Object.assign(d, { lvl: lv, xp: cx });
    check("HUD ligada esconde corações e bonequinho", p.onScreenDisplay.isForcedHidden(HudElement.Health) && p.onScreenDisplay.isForcedHidden(HudElement.PaperDoll));
    check("HUD ligada esconde a barra de armadura", p.onScreenDisplay.isForcedHidden(HudElement.Armor));
    check("fome continua", !p.onScreenDisplay.isForcedHidden(HudElement.Hunger));
    d.pts = 2;
    const antes = d.bonus.for;
    const g = [gastaPonto(p, "for"), gastaPonto(p, "for"), gastaPonto(p, "for")];
    check("gasta só os pontos que tem", g.join() === "true,true,false" && d.bonus.for === antes + 2 && d.pts === 0, g.join());
    check("desfazer devolve", devolvePonto(p, "for") && d.bonus.for === antes + 1 && d.pts === 1);
    d.hud = false;
    await wait(20);
    check("HUD desligada devolve os dois", !p.onScreenDisplay.isForcedHidden(HudElement.Health) && !p.onScreenDisplay.isForcedHidden(HudElement.PaperDoll));
  } catch (e) {
    fails++;
    log("ERRO [simhud]", String(e));
  }
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (hud) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simhud") void run();
});
