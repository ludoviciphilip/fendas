/** O que a varinha muda em quem a usa: conjura mais depressa, bônus do domínio, males mais longos e projétil veloz. */
import { Entity, Player, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { School, catalystFor } from "../build/scaling";
import { ajustes, duraRuim, velProjetil } from "./ajustes";
import { sinalDe } from "./sinais";
import { VARINHA, Varinha, varinhaDe } from "./varinhas_dados";

export const noite = () => {
  const h = world.getTimeOfDay();
  return h >= 13000 && h < 23000;
};

/** a varinha que lança magias desta escola agora */
const lanca = (p: Player, school: School) => varinhaDe(catalystFor(p, school)?.cat.id);
/** varinha em qualquer das mãos (a principal primeiro): só vale para o bônus dos milagres, que saem pelo selo */
function naMao(p: Player): Varinha | undefined {
  const eq = p.getComponent("minecraft:equippable");
  return varinhaDe(eq?.getEquipment("Mainhand" as never)?.typeId) ?? varinhaDe(eq?.getEquipment("Offhand" as never)?.typeId);
}

ajustes.push((p, id, a) => {
  const m = SKILLS[id];
  if (!m || m.school === "tecnica" || m.school === "racial") return;
  const lancando = lanca(p, m.school);
  if (lancando) a.tempo *= VARINHA.tempo;
  const b = (lancando ?? (m.school === "milagre" ? naMao(p) : undefined))?.bonus;
  if (b?.sinais.includes(sinalDe(id))) a.poder *= (noite() && b.noite) || b.poder;
});

const usa = (e: Entity | undefined, id: string) => !!e?.isValid && e.typeId === "minecraft:player" && catalystFor(e as Player, "encantamento")?.cat.id === id;
duraRuim.push((fonte) => (usa(fonte, "fendas:varinha_bruxa") ? VARINHA.duraRuim : 1));
velProjetil.push((dono) => (usa(dono, "fendas:varinha_estrelas") ? VARINHA.velProjetil : 1));
