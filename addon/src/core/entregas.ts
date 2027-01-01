/**
 * Prêmio que só se ganha uma vez nunca cai no chão: espera em `data.entregas` até caber na mochila.
 * A ficha é o id da técnica (Cinza, formato de sempre), "perg:<id>" (pergaminho), "item:<typeId>" ou,
 * para as sobras de um saque que só se abre uma vez, "item:<typeId>*<quantos>".
 * A entrega põe na mochila e só depois tira da fila, na mesma volta do servidor: se ele morrer exatamente no meio,
 * o pior que acontece é o prêmio chegar duas vezes, nunca sumir.
 */
import { ItemStack, Player, Vector3, system } from "@minecraft/server";
import { getData, saveData } from "./data";
import { msg } from "./util";

export const CHEIA = "§eMochila cheia: abra uma vaga que o prêmio chega sozinho.";
export const CAIDO = "§eSeu prêmio chega quando você se levantar.";

/** o que entra na mochila de um morto pode se perder */
export function caido(p: Player): boolean {
  const vida = p.getComponent("minecraft:health") as { currentValue: number } | undefined;
  return !!vida && vida.currentValue <= 0;
}

/** quem sabe montar cada tipo de prêmio; sem nenhum, "item:" vira o item puro */
export const montadores: ((ficha: string) => ItemStack | undefined)[] = [];

function monta(ficha: string): ItemStack | undefined {
  try {
    for (const f of montadores) {
      const it = f(ficha);
      if (it) return it;
    }
    if (!ficha.startsWith("item:")) return undefined;
    const [id, n] = ficha.slice(5).split("*");
    return new ItemStack(id, Number(n) || 1);
  } catch {
    return undefined;
  }
}

/** põe na mochila o que esperava vaga */
export function entregaPendentes(p: Player): void {
  const d = getData(p);
  if (!d.entregas?.length) return;
  // quem está caído não recebe: o que entra na mochila de um morto pode se perder
  if (caido(p)) return;
  const box = p.getComponent("minecraft:inventory")?.container;
  if (!box) return;
  let mudou = false;
  for (let i = 0; i < d.entregas.length; ) {
    const item = monta(d.entregas[i]);
    // ficha que este pacote não sabe montar continua guardada
    if (!item) i++;
    else {
      const sobra = box.addItem(item);
      if (sobra) {
        // pilha que coube em parte: fica na fila só o que falta
        if (sobra.amount < item.amount) {
          d.entregas[i] = `item:${sobra.typeId}*${sobra.amount}`;
          mudou = true;
        }
        break;
      }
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
  if (getData(p).entregas?.includes(ficha)) msg(p, caido(p) ? CAIDO : CHEIA);
}

/** as fichas que sabem refazer um item qualquer de saque (pergaminho, Cinza ou item sem nada escrito) */
export const fichadores: ((it: ItemStack) => string | undefined)[] = [];

/** entrega o que veio de um saque ou pagamento de uma vez só: o que não couber espera na fila */
export function daOuGuarda(p: Player, it: ItemStack): void {
  if (caido(p)) return aoLevantar(p, it);
  const box = p.getComponent("minecraft:inventory")?.container;
  const sobra = box ? box.addItem(it) : it;
  // item com texto próprio que ninguém sabe refazer: melhor aos pés do que perdido
  if (sobra && !guarda(p, sobra)) insiste(p, sobra, 60);
}

function guarda(p: Player, sobra: ItemStack): boolean {
  let ficha: string | undefined;
  for (const f of fichadores) ficha ??= f(sobra);
  if (!ficha && !sobra.nameTag && !sobra.getLore().length) ficha = `item:${sobra.typeId}*${sobra.amount}`;
  if (!ficha) return false;
  (getData(p).entregas ??= []).push(ficha);
  saveData(p);
  msg(p, caido(p) ? CAIDO : CHEIA);
  return true;
}

/** prêmio de quem está caído: fica na fila gravada; o item que a fila não sabe refazer espera na memória até ele se levantar */
export function aoLevantar(p: Player, it: ItemStack, vezes = 600): void {
  if (!p.isValid) return;
  if (!caido(p)) return daOuGuarda(p, it);
  if (vezes === 600 && guarda(p, it)) return;
  if (vezes > 0) system.runTimeout(() => aoLevantar(p, it, vezes - 1), 20);
}

/** larga aos pés; se o lugar ainda não carregou, tenta de novo a cada segundo */
function insiste(p: Player, it: ItemStack, vezes: number): void {
  try {
    p.dimension.spawnItem(it, p.location);
  } catch {
    if (vezes > 0 && p.isValid) system.runTimeout(() => insiste(p, it, vezes - 1), 20);
  }
}

/**
 * Sobra de prêmio comum: cai aos pés. Se o lugar não está carregado (quem acabou de ser levado para longe),
 * espera na fila em vez de dar erro, porque o erro interrompia também o prêmio dos companheiros.
 */
export function noChaoOuGuarda(p: Player, sobra: ItemStack, onde: Vector3 = p.location): void {
  try {
    p.dimension.spawnItem(sobra, onde);
  } catch {
    if (!guarda(p, sobra)) insiste(p, sobra, 60);
  }
}
