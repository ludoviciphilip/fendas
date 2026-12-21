import { Entity, MolangVariableMap, Player, Vector3, system, world } from "@minecraft/server";
import { getData } from "../core/data";
import { COL, isEnemy, living, msg } from "../core/util";

// ======================= TRAVA DE MIRA (lock-on) =======================
// Gatilho: agachar 2× rápido (ou 3× se a esquiva estiver em "agachar duas vezes").
// Trava no inimigo mais próximo da mira (até 20 blocos, cone de 40°); a câmera
// acompanha o alvo. Solta: repetir o gesto, alvo morre, fica longe (>26) ou
// some de vista por 2 s.  ⚖ números em CFG.
export const LOCK_CFG = {
  range: 20,
  breakRange: 26,
  coneDeg: 40,
  tapWindow: 8, // ticks entre toques
  smooth: 0.45, // 0..1 por tick (1 = instantâneo)
  losGrace: 40,
};

interface Lock {
  target: Entity;
  lostTicks: number;
}
const locks = new Map<string, Lock>();
const taps = new Map<string, number[]>();

export const lockTarget = (p: Player) => locks.get(p.id)?.target;

function aimPoint(e: Entity): Vector3 {
  try {
    const h = e.getHeadLocation();
    return { x: h.x, y: (h.y + e.location.y) / 2 + 0.3, z: h.z };
  } catch {
    return { ...e.location, y: e.location.y + 1 };
  }
}

function anglesTo(p: Player, to: Vector3) {
  const eye = p.getHeadLocation();
  const dx = to.x - eye.x,
    dy = to.y - eye.y,
    dz = to.z - eye.z;
  const yaw = (Math.atan2(-dx, dz) * 180) / Math.PI;
  const pitch = (-Math.atan2(dy, Math.hypot(dx, dz)) * 180) / Math.PI;
  return { yaw, pitch };
}
const wrap = (a: number) => ((((a + 180) % 360) + 360) % 360) - 180;

function pickTarget(p: Player): Entity | undefined {
  const eye = p.getHeadLocation();
  const v = p.getViewDirection();
  let best: Entity | undefined;
  let bestScore = 1e9;
  for (const e of p.dimension.getEntities({ location: p.location, maxDistance: LOCK_CFG.range })) {
    if (e.id === p.id || !isEnemy(e) || !living(e)) continue;
    const a = aimPoint(e);
    const d = { x: a.x - eye.x, y: a.y - eye.y, z: a.z - eye.z };
    const len = Math.hypot(d.x, d.y, d.z) || 1;
    const cos = (d.x * v.x + d.y * v.y + d.z * v.z) / len;
    const ang = (Math.acos(Math.max(-1, Math.min(1, cos))) * 180) / Math.PI;
    if (ang > LOCK_CFG.coneDeg) continue;
    const score = ang * 2 + len; // prioriza o que está na mira, depois o mais perto
    if (score < bestScore) {
      bestScore = score;
      best = e;
    }
  }
  return best;
}

export function toggleLock(p: Player) {
  if (locks.has(p.id)) {
    release(p, "§7Mira solta.");
    return;
  }
  const t = pickTarget(p);
  if (!t) {
    p.onScreenDisplay.setActionBar("§7Nenhum inimigo na mira para travar.");
    return;
  }
  locks.set(p.id, { target: t, lostTicks: 0 });
  let name = t.typeId.replace(/^\w+:/, "");
  try {
    if (t.nameTag) name = t.nameTag;
  } catch {}
  p.onScreenDisplay.setActionBar(`§c◎ §fTravado em §e${name}`);
  try {
    p.playSound("random.click", { pitch: 1.6, volume: 0.6 });
  } catch {}
}

function release(p: Player, why?: string) {
  locks.delete(p.id);
  if (why)
    try {
      p.onScreenDisplay.setActionBar(why);
    } catch {}
}

/** chamado pelo combate a cada toque de agachar */
export function onSneakTap(p: Player) {
  const t = system.currentTick;
  const need = getData(p).dodge === "dd" ? 3 : 2;
  const arr = (taps.get(p.id) ?? []).filter((x) => t - x <= LOCK_CFG.tapWindow * (need - 1));
  arr.push(t);
  if (arr.length >= need) {
    taps.set(p.id, []);
    toggleLock(p);
    return true;
  }
  taps.set(p.id, arr);
  return false;
}

function marker(p: Player, e: Entity) {
  try {
    const m = new MolangVariableMap();
    m.setColorRGBA("variable.color", { red: COL.sangue[0], green: COL.sangue[1], blue: COL.sangue[2], alpha: 1 });
    m.setFloat("variable.size", 0.35);
    m.setFloat("variable.life", 0.12);
    const h = e.getHeadLocation();
    // só o jogador que travou vê o marcador
    p.spawnParticle("fendas:orb", { x: h.x, y: h.y + 0.9, z: h.z }, m);
  } catch {}
}

export function startLockOn() {
  system.runInterval(() => {
    for (const [id, L] of locks) {
      const p = world.getEntity(id) as Player | undefined;
      if (!p || !p.isValid) {
        locks.delete(id);
        continue;
      }
      const e = L.target;
      if (!living(e) || e.dimension.id !== p.dimension.id) {
        release(p, "§7Alvo perdido.");
        continue;
      }
      const dist = Math.hypot(e.location.x - p.location.x, e.location.y - p.location.y, e.location.z - p.location.z);
      if (dist > LOCK_CFG.breakRange) {
        release(p, "§7Alvo longe demais.");
        continue;
      }
      // linha de visão
      let visible = true;
      try {
        const eye = p.getHeadLocation();
        const a = aimPoint(e);
        const dir = { x: a.x - eye.x, y: a.y - eye.y, z: a.z - eye.z };
        const len = Math.hypot(dir.x, dir.y, dir.z);
        const hit = p.dimension.getBlockFromRay(eye, { x: dir.x / len, y: dir.y / len, z: dir.z / len }, { maxDistance: len, includePassableBlocks: false });
        if (hit) visible = false;
      } catch {}
      L.lostTicks = visible ? 0 : L.lostTicks + 1;
      if (L.lostTicks > LOCK_CFG.losGrace) {
        release(p, "§7Alvo fora de vista.");
        continue;
      }
      // gira a visão suavemente até o alvo
      try {
        const want = anglesTo(p, aimPoint(e));
        const cur = p.getRotation();
        const k = LOCK_CFG.smooth;
        const yaw = cur.y + wrap(want.yaw - cur.y) * k;
        const pitch = cur.x + (Math.max(-60, Math.min(60, want.pitch)) - cur.x) * k;
        p.setRotation({ x: pitch, y: yaw });
      } catch {}
      if (system.currentTick % 2 === 0) marker(p, e);
    }
  }, 1);
  world.afterEvents.playerLeave.subscribe((ev) => locks.delete(ev.playerId));
}
