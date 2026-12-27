/**
 * Entrega do que se conquista (build/fontes.ts): uma vez por jogador, anotada em `data.conquistas` e salva na hora.
 * Magia e técnica de memória são aprendidas; técnica presa à arma vem como Cinza de Guerra. A Cinza que não couber na
 * mochila fica em `data.entregas` e chega sozinha quando houver vaga, então nunca se perde no chão.
 */
import { ItemStack, Player, system, world } from "@minecraft/server";
import { SKILLS, learn, makeAsh, makeScroll, migrate, missingReq } from "../build/memory";
import { ABILITIES } from "../classes/abilities";
import { getData, markDirty, saveData } from "../core/data";
import { log, msg, showTitle, sound } from "../core/util";

const nomeDe = (id: string) => ABILITIES.get(id)?.name ?? id;
/** quantas marcas de "primeira vez" cada jogador guarda (limite de tamanho das propriedades) */
const MAX_PREMIOS = 300;

export function temConquista(p: Player, id: string): boolean {
  const d = getData(p);
  return !!d.conquistas?.includes(id) || !!d.ensino?.supremas?.includes(id);
}

function anota(p: Player, id: string) {
  const L = (getData(p).conquistas ??= []);
  if (!L.includes(id)) L.push(id);
  markDirty(p);
}

/** com inimigo por perto, o título no meio da tela atrapalharia a luta */
function emLuta(p: Player): boolean {
  try {
    return p.dimension.getEntities({ location: p.location, maxDistance: 14, families: ["monster"], closest: 1 }).length > 0;
  } catch {
    return false;
  }
}

/** dá a habilidade; false = id desconhecido ou já conquistada */
export function conquista(p: Player, id: string): boolean {
  if (!SKILLS[id] || temConquista(p, id)) return false;
  migrate(p);
  const d = getData(p);
  const cinza = !!SKILLS[id].art;
  const sabia = d.learned!.includes(id);
  anota(p, id);
  if (cinza) (d.entregas ??= []).push(id);
  else if (!sabia) learn(p, id);
  saveData(p);
  // quem já sabia a magia só fica com a anotação
  if (sabia && !cinza) return true;
  if (!emLuta(p)) showTitle(p, cinza ? "§6Cinza de Guerra" : "§bHabilidade conquistada", { subtitle: `§f${nomeDe(id)}`, fadeInDuration: 8, stayDuration: 50, fadeOutDuration: 12 });
  sound(p.dimension, "random.levelup", p.location, 1, 0.9);
  msg(p, `§aVocê conquistou §f${nomeDe(id)}§a.`);
  if (cinza) {
    entregaPendentes(p);
    if (d.entregas?.length) msg(p, "§eMochila cheia: abra uma vaga que a Cinza chega sozinha.");
  } else {
    const falta = missingReq(p, id);
    if (falta.length) msg(p, `§7Para usar, falta: ${falta.join(", ")}.`);
    else if (!d.equip?.includes(id)) msg(p, "§7Sem vaga livre: equipe no Diário, em Habilidades e Memória.");
  }
  return true;
}

/** põe na mochila as Cinzas que esperavam vaga */
export function entregaPendentes(p: Player): void {
  const d = getData(p);
  if (!d.entregas?.length) return;
  const box = p.getComponent("minecraft:inventory")?.container;
  if (!box) return;
  while (d.entregas.length) {
    const id = d.entregas[0];
    let item: ItemStack | undefined;
    if (SKILLS[id]) item = makeAsh(id, nomeDe(id));
    if (item && box.addItem(item)) return;
    d.entregas.shift();
    markDirty(p);
    saveData(p);
  }
  delete d.entregas;
  saveData(p);
}

/** o pergaminho de um prêmio certo (supremas): uma vez só; undefined se já recebeu ou já sabe */
export function premioEmPergaminho(p: Player, id: string): ItemStack | undefined {
  const d = getData(p);
  if (d.learned?.includes(id) || temConquista(p, id)) return undefined;
  ((d.ensino ??= {}).supremas ??= []).push(id);
  anota(p, id);
  saveData(p);
  return makeScroll(id, nomeDe(id));
}

/** primeira vez desta chave curta para este jogador (1º baú de um lugar, 1ª vitória); marca e responde true só uma vez */
export function primeiraVez(p: Player, chave: string): boolean {
  const L = (getData(p).premios ??= []);
  if (L.includes(chave)) return false;
  L.push(chave);
  if (L.length > MAX_PREMIOS) L.shift();
  markDirty(p);
  saveData(p);
  return true;
}

let ligado = false;
export function startConcede() {
  if (ligado) return;
  ligado = true;
  system.runInterval(() => {
    for (const p of world.getAllPlayers())
      try {
        entregaPendentes(p);
      } catch (e) {
        log("conquista: não entreguei", p.name, String(e));
      }
  }, 100);
}
