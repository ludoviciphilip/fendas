/** O que a varinha muda em quem a usa: conjura mais depressa, bônus do domínio, males mais longos e projétil veloz. */
import { Entity, Player, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { School, catalystFor } from "../build/scaling";
import { ajustes, areaDoFoco, duraRuim, velProjetil } from "./ajustes";
import { sinalDe } from "./sinais";
import { CAJADO, VARINHA, Varinha, pesoDe, varinhaDe } from "./varinhas_dados";

export const noite = () => {
  const h = world.getTimeOfDay();
  return h >= 13000 && h < 23000;
};

/** varinha em qualquer das mãos (a principal primeiro): só vale para o bônus dos milagres, que saem pelo selo */
function naMao(p: Player): Varinha | undefined {
  const eq = p.getComponent("minecraft:equippable");
  return varinhaDe(eq?.getEquipment("Mainhand" as never)?.typeId) ?? varinhaDe(eq?.getEquipment("Offhand" as never)?.typeId);
}

ajustes.push((p, id, a) => {
  const m = SKILLS[id];
  if (!m || m.school === "tecnica" || m.school === "racial") return;
  const cat = catalystFor(p, m.school)?.cat;
  const lancando = varinhaDe(cat?.id);
  const peso = pesoDe(id);
  if (lancando) {
    a.tempo *= VARINHA.tempo;
    a.recarga *= VARINHA.recarga;
    a.mana *= peso === "constante" ? VARINHA.manaContinua : VARINHA.mana;
    a.poder *= peso === "leve" ? VARINHA.poderLeve : peso === "constante" ? VARINHA.poderContinua : VARINHA.poder;
  } else if (cat?.kind === "cajado") {
    a.tempo *= CAJADO.tempo;
    a.recarga *= CAJADO.recarga;
    a.poder *= peso === "leve" ? 1 : peso === "constante" ? CAJADO.poderContinua : CAJADO.poder;
  }
  const b = (lancando ?? (m.school === "milagre" ? naMao(p) : undefined))?.bonus;
  if (b?.sinais.includes(sinalDe(id))) a.poder *= (noite() && b.noite) || b.poder;
});

areaDoFoco.push((p, id) => {
  const school = SKILLS[id]?.school;
  return school && school !== "tecnica" && pesoDe(id) !== "leve" && catalystFor(p, school)?.cat.kind === "cajado" ? CAJADO.area : 1;
});

const usa = (e: Entity | undefined, id: string) => !!e?.isValid && e.typeId === "minecraft:player" && catalystFor(e as Player, "encantamento")?.cat.id === id;
duraRuim.push((fonte) => (usa(fonte, "fendas:varinha_bruxa") ? VARINHA.duraRuim : 1));
velProjetil.push((dono) => (usa(dono, "fendas:varinha_estrelas") ? VARINHA.velProjetil : 1));
