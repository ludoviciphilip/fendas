/**
 * Câmera conforme a arma (0.15.22): magia e tiro em primeira pessoa, corpo a corpo na de ação. Opção do Diário, desligada por padrão.
 * O que não é arma (bloco, comida, mão vazia) não muda nada, e trocar a câmera à mão vale até pegar outro tipo de arma.
 */
import { ItemStack, Player, system, world } from "@minecraft/server";
import { CATALYSTS, weaponKind } from "../build/scaling";
import { camOcupada, forcada, reapplyCameraMode } from "../core/camera";
import { log } from "../core/util";
import { TIROS } from "./tiro_dados";

const CHAVE = "fendas:camArma";
/** ticks com a arma na mão antes de trocar: rolar a barra não fica piscando a tela */
export const FIRME = 6;
const visto = new Map<string, { tipo?: "primeira" | "acao"; desde: number; feito?: "primeira" | "acao" }>();

export function cameraPelaArma(p: Player): boolean {
  try {
    return p.getDynamicProperty(CHAVE) === true;
  } catch {
    return false;
  }
}
export function setCameraPelaArma(p: Player, v: boolean) {
  p.setDynamicProperty(CHAVE, v);
  visto.delete(p.id);
  if (!v && forcada.delete(p.id)) reapplyCameraMode(p);
}

export function cameraDoItem(it: ItemStack | undefined): "primeira" | "acao" | undefined {
  if (!it) return undefined;
  if (CATALYSTS[it.typeId] || TIROS[it.typeId]) return "primeira";
  const k = weaponKind(it);
  if (k === "bow" || k === "gun") return "primeira";
  return k && k !== "fists" ? "acao" : undefined;
}

function olha(p: Player) {
  if (!cameraPelaArma(p) || system.currentTick < (camOcupada.get(p.id) ?? 0)) return;
  const tipo = cameraDoItem(p.getComponent("minecraft:equippable")?.getEquipment("Mainhand" as never));
  if (!tipo) return void visto.set(p.id, { ...visto.get(p.id), tipo: undefined, desde: system.currentTick });
  const v = visto.get(p.id);
  if (v?.tipo !== tipo) return void visto.set(p.id, { tipo, desde: system.currentTick, feito: v?.feito });
  if (v.feito === tipo || system.currentTick - v.desde < FIRME) return;
  v.feito = tipo;
  forcada.set(p.id, tipo);
  reapplyCameraMode(p);
}

export function startCameraArma() {
  system.runInterval(() => {
    for (const p of world.getAllPlayers())
      try {
        olha(p);
      } catch (e) {
        if (system.currentTick % 200 === 0) log("câmera pela arma falhou", String(e));
      }
  }, 2);
  world.afterEvents.playerLeave.subscribe((ev) => {
    visto.delete(ev.playerId);
    forcada.delete(ev.playerId);
  });
}
