// ======================= NPCs DO SANTUÁRIO (v0.9.2) =======================
// Antes o Mercador era só um barril. Agora há NPCs fixos (recolocados se sumirem):
//   Mercador (Herdeiro) — loja de penas (catalisadores, armas, pergaminhos, Cinzas)
//   Oráculo Ventana     — troca de povo (raça)
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { DIM_ARQ, fx, log } from "../core/util";
import { SHOP_POS } from "./arquipelago";
import { ferreiroMenu } from "./armaduras";
import { encantadorMenu } from "./encantador";
import { raceChangeMenu, shopMenu } from "../ui/menu";

interface NpcDef {
  tag: string;
  name: string;
  raceEvent: string;
  pos: Vector3;
  open: (p: Player) => void;
  /** papel visual quando não é o do próprio posto (0 mercador, 1 mestre, 2 missões) */
  papel?: string;
}
const NPCS: NpcDef[] = [
  { tag: "fendas_mercador", name: "§eMercador do Santuário\n§7toque para comprar", raceEvent: "fendas:set_raca_0", pos: { x: SHOP_POS.x + 0.5, y: SHOP_POS.y, z: SHOP_POS.z + 1.5 }, open: (p) => void shopMenu(p) },
  { tag: "fendas_oraculo", name: "§bOráculo Ventana\n§7troca de povo", raceEvent: "fendas:set_raca_4", pos: { x: -5.5, y: 101, z: 5.5 }, open: (p) => void raceChangeMenu(p) },
  { tag: "fendas_ferreiro", name: "§6Ferreiro do Santuário\n§7armaduras e aparência", raceEvent: "fendas:set_raca_5", pos: { x: 8.5, y: 101, z: 2.5 }, open: (p) => void ferreiroMenu(p).catch(() => {}) },
  { tag: "fendas_encantador", name: "§dEncantador do Santuário\n§7grava os níveis altos", raceEvent: "fendas:set_raca_0", papel: "fendas:set_papel_2", pos: { x: -7.5, y: 101, z: 1.5 }, open: (p) => void encantadorMenu(p).catch((e) => log("encantador:", String(e))) },
];

function ensure() {
  let dim;
  try {
    dim = world.getDimension(DIM_ARQ);
  } catch {
    return;
  }
  // só quando há alguém no Arquipélago (o Santuário precisa estar carregado)
  if (!world.getAllPlayers().some((p) => p.dimension.id === DIM_ARQ)) return;
  for (const n of NPCS) {
    try {
      if (!dim.isChunkLoaded(n.pos)) continue;
      const found = dim.getEntities({ tags: [n.tag] });
      if (found.length > 1) found.slice(1).forEach((e) => e.remove());
      let e: Entity | undefined = found[0];
      if (!e) {
        e = dim.spawnEntity("fendas:npc", n.pos);
        e.addTag(n.tag);
        e.triggerEvent(n.raceEvent);
      }
      if (!e.hasTag("fendas_papel")) {
        e.triggerEvent(n.papel ?? (n.tag === "fendas_oraculo" ? "fendas:set_papel_1" : "fendas:set_papel_0"));
        e.addTag("fendas_papel");
      }
      if (!e.hasTag("fendas_fixo")) {
        e.triggerEvent("fendas:fixar");
        e.addTag("fendas_fixo");
        e.teleport(n.pos);
      }
      e.nameTag = n.name;
      // fica no posto
      const d = Math.hypot(e.location.x - n.pos.x, e.location.z - n.pos.z);
      if (d > 2.5) e.teleport(n.pos);
      if (system.currentTick % 40 === 0) fx(dim, "fendas:twinkle", { x: e.location.x, y: e.location.y + 2.3, z: e.location.z }, { color: [1, 0.9, 0.5, 1], size: 0.2, life: 0.6 });
    } catch {}
  }
}

export function startSantuarioNpcs() {
  system.runInterval(ensure, 20);
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    const n = NPCS.find((x) => ev.target.hasTag(x.tag));
    if (!n) return;
    ev.cancel = true;
    const p = ev.player;
    system.run(() => n.open(p));
  });
}
