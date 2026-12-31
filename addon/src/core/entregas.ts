/**
 * Prêmio que só se ganha uma vez nunca cai no chão: espera em `data.entregas` até caber na mochila.
 * A ficha é o id da técnica (Cinza, formato de sempre), "perg:<id>" (pergaminho) ou "item:<typeId>".
 * A entrega põe na mochila e só depois tira da fila, na mesma volta do servidor: se ele morrer exatamente no meio,
 * o pior que acontece é o prêmio chegar duas vezes, nunca sumir.
 */
import { ItemStack, Player } from "@minecraft/server";
import { getData, saveData } from "./data";
import { msg } from "./util";

export const CHEIA = "§eMochila cheia: abra uma vaga que o prêmio chega sozinho.";

/** quem sabe montar cada tipo de prêmio; sem nenhum, "item:" vira o item puro */
export const montadores: ((ficha: string) => ItemStack | undefined)[] = [];

function monta(ficha: string): ItemStack | undefined {
  try {
    for (const f of montadores) {
      const it = f(ficha);
      if (it) return it;
    }
    return ficha.startsWith("item:") ? new ItemStack(ficha.slice(5), 1) : undefined;
  } catch {
    return undefined;
  }
}

/** põe na mochila o que esperava vaga */
export function entregaPendentes(p: Player): void {
  const d = getData(p);
  if (!d.entregas?.length) return;
  // quem está caído não recebe: o que entra na mochila de um morto pode se perder
  const vida = p.getComponent("minecraft:health") as { currentValue: number } | undefined;
  if (vida && vida.currentValue <= 0) return;
  const box = p.getComponent("minecraft:inventory")?.container;
  if (!box) return;
  let mudou = false;
  for (let i = 0; i < d.entregas.length; ) {
    const item = monta(d.entregas[i]);
    // ficha que este pacote não sabe montar continua guardada
    if (!item) i++;
    else if (box.addItem(item)) break;
    else {
      d.entregas.splice(i, 1);
      mudou = true;
    }
  }
  if (!d.entregas.length) delete d.entregas;
  if (mudou) saveData(p);
}

/** o item está com a pessoa ou esperando vaga */
export function temPremio(p: Player, typeId: string): boolean {
  if (getData(p).entregas?.includes("item:" + typeId)) return true;
  const inv = p.getComponent("minecraft:inventory")?.container;
  for (let i = 0; inv && i < inv.size; i++) if (inv.getItem(i)?.typeId === typeId) return true;
  return false;
}

/** anota o prêmio e entrega já se couber; a marca de "já ganhou" de quem chama é gravada junto */
export function entregaUnico(p: Player, ficha: string): void {
  const L = (getData(p).entregas ??= []);
  if (!L.includes(ficha)) L.push(ficha);
  saveData(p);
  entregaPendentes(p);
  if (getData(p).entregas?.includes(ficha)) msg(p, CHEIA);
}
