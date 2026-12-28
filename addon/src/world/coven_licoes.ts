/**
 * Coven com a chave CONQUISTA ligada: a Voz das Pedras, perto da entrada, ensina as lições dali depois que os cultistas
 * caem. Na noite de ritual ela se cala e a lição em curso acaba: nada daqui mexe no ritual.
 */
import { Entity, Player, system, world } from "@minecraft/server";
import { CONQUISTA } from "../build/fontes";
import { isOverworld, log, msg } from "../core/util";
import { cancela, missaoTeste } from "../quests/etapas";
import { Mostra, Voz, conversaLicoes, licoesEm } from "../quests/ensino";
import { conversa } from "../ui/dialogo";
import { Sitio, covens, guardasDePe, meio, pontoNoMundo } from "./coven";
import { COVEN } from "./coven_dados";
import { noiteDeRitual } from "./coven_ritual";

export const TAG_VOZ = "fendas_coven_voz";
export const VOZ_COVEN: Voz = {
  oi: "§5\"Três pedras, e nenhuma vende nada. Fique, e aprenda.\"",
  nada: "§5\"Não temos mais o que dizer a você.\"",
  cedo: "§5\"Você ainda não aguenta ouvir isto.\"",
  vai: "§7As pedras se calam para escutar.",
};
const posto = (s: Sitio) => meio(pontoNoMundo(s.center, { dx: 4, dy: COVEN.entrada.dy, dz: -24 }));
const chave = (s: Sitio) => `coven:${s.key}`;

/** a voz no lugar (ou fora dele, na noite de ritual e com a chave desligada) */
export function cuidaVoz(s: Sitio): Entity | undefined {
  const dim = world.getDimension("overworld");
  const pos = posto(s);
  if (!dim.isChunkLoaded(pos) || !dim.getBlock(pos)) return;
  const tag = `${TAG_VOZ}:${s.key}`;
  const achadas = dim.getEntities({ tags: [tag] });
  const fica = CONQUISTA.ligada && !noiteDeRitual();
  achadas.slice(fica ? 1 : 0).forEach((e) => e.remove());
  if (!fica) return;
  let e: Entity | undefined = achadas[0];
  if (!e) {
    e = dim.spawnEntity("fendas:npc", pos);
    e.addTag(tag);
    e.addTag(TAG_VOZ);
    e.triggerEvent("fendas:set_raca_1");
    e.triggerEvent("fendas:set_papel_1");
    e.triggerEvent("fendas:fixar");
  }
  e.nameTag = "§5Voz das Pedras";
  e.teleport(pos);
  return e;
}

export async function falaComVoz(p: Player, s: Sitio, mostra?: Mostra): Promise<void> {
  const m: Mostra = mostra ?? ((fala, resp) => conversa(p, "Voz das Pedras", fala, resp));
  if (noiteDeRitual()) return void (await m("§5\"Hoje as pedras são deles. Volte quando o fogo baixar.\"", ["Vou embora"]));
  if (guardasDePe(p.dimension, s)) return void (await m("§5\"Com os encapuzados de pé não se ensina nada. Cale-os primeiro.\"", ["Entendi"]));
  const origem = meio(pontoNoMundo(s.center, { dx: 0, dy: COVEN.entrada.dy, dz: -18 }));
  await conversaLicoes(p, m, () => licoesEm(p, ["coven"]), VOZ_COVEN, { key: chave(s), origem, frente: { x: 0, z: -1 } });
}

/** o ritual começou: a lição ali acaba, sem perda */
export function calaNoRitual() {
  if (!noiteDeRitual()) return;
  for (const t of [...missaoTeste.tentativas]) if (t.lugar.startsWith("coven:")) cancela(t, "As pedras têm mais o que fazer esta noite. Volte quando o fogo baixar.");
}

let ligado = false;
export function startCovenLicoes() {
  if (ligado) return;
  ligado = true;
  system.runInterval(() => {
    try {
      calaNoRitual();
      for (const s of covens()) cuidaVoz(s);
    } catch (e) {
      log("coven: voz", String(e));
    }
  }, 40);
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    if (!ev.target.hasTag(TAG_VOZ)) return;
    ev.cancel = true;
    const p = ev.player,
      tags = ev.target.getTags();
    system.run(() => {
      const s = covens().find((x) => tags.includes(`${TAG_VOZ}:${x.key}`));
      if (s && p.isValid && isOverworld(p.dimension)) void falaComVoz(p, s).catch((e) => {
        msg(p, "§7A voz se perdeu no vento.");
        log("coven: conversa", String(e));
      });
    });
  });
}
