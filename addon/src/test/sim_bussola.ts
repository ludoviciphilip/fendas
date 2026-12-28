/**
 * A bússola da HUD (ui/hud.ts): as oito direções, a folga na divisa, o campo que vai no título, a opção e a HUD desligada.
 * scriptevent fendas:simbussola
 */
import { system } from "@minecraft/server";
import { getData } from "../core/data";
import { HUD_CAMPOS, buildHudString, rumoDaBussola } from "../ui/hud";
import { palco, wait } from "./sim_poderes_shadar";

/** yaw do jogo para olhar em cada uma das oito direções, a partir do norte */
const YAW = [180, -135, -90, -45, 0, 45, 90, 135];
const NOMES = ["norte", "nordeste", "leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste"];

async function run() {
  await palco("bussola", "herdeiro", 20900, async (T) => {
    const { check, p } = T;
    check("oito direções", YAW.every((y, i) => rumoDaBussola(y) === i && rumoDaBussola(y + 360) === i && rumoDaBussola(y - 360) === i), YAW.map((y) => rumoDaBussola(y)).join(""));
    check("na divisa segura a anterior", rumoDaBussola(180 + 25, 0) === 0 && rumoDaBussola(180 + 25) === 1 && rumoDaBussola(180 + 28, 0) === 1);

    const d = getData(p);
    d.hud = true;
    d.bussola = undefined;
    const letra = () => buildHudString(p)?.[HUD_CAMPOS - 1];
    const vistas: string[] = [];
    for (let i = 0; i < 8; i++) {
      p.teleport(p.location, { rotation: { x: 0, y: YAW[i] } });
      // o boneco não aceita giro por teleporte: olhar para um ponto
      const a = (i * Math.PI) / 4;
      T.eu.s.lookAtLocation({ x: p.location.x + Math.sin(a) * 6, y: p.location.y + 1.6, z: p.location.z - Math.cos(a) * 6 });
      await wait(6);
      const l = letra();
      vistas.push(`${NOMES[i]}=${l}`);
      check(`olhando para ${NOMES[i]}`, l === "abcdefgh"[i], `${l} yaw ${p.getRotation().y.toFixed(0)}`);
    }
    d.bussola = false;
    check("escondida pela opção", letra() === "z", vistas.join(" "));
    d.bussola = true;
    check("volta a aparecer", letra() !== "z");
    d.hud = false;
    check("sem a HUD do mod não há bússola", buildHudString(p) === undefined);
    d.hud = true;
    d.bussola = undefined;
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simbussola") void run();
});
