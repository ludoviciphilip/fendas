import { Player } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { getData, markDirty } from "../core/data";
import { msg, showTitle } from "../core/util";
import { CFG, OFICIOS, OficioDef, OficioId, hasPerk, ofCap, ofLvl } from "../oficios/oficios";
import { countItem, takeItem } from "./menu";

const bar = (v: number, max: number, n = 12) => {
  const k = Math.max(0, Math.min(n, Math.round((v / Math.max(1, max)) * n)));
  return "§a" + "|".repeat(k) + "§8" + "|".repeat(n - k);
};

/** Diário → Ofícios */
export async function oficiosMenu(p: Player, back?: () => Promise<void>): Promise<void> {
  const d = getData(p);
  const f = new ActionFormData()
    .title("Ofícios")
    .body(
      `§7Todo ofício evolui fazendo a atividade. Os comuns vão até o §fnível ${CFG.capNormal}§7;\n` +
        `§7o seu ofício de §6Mestre§7 vai até §f${CFG.capMestre}§7 e libera as técnicas finais.\n\n` +
        `§6Mestre: §f${d.mestre ? OFICIOS.find((o) => o.id === d.mestre)!.name : "§7nenhum — escolha um!"}`
    );
  for (const o of OFICIOS) {
    const l = ofLvl(p, o.id);
    const xp = d.ofi[o.id]?.xp ?? 0;
    f.button(`${o.color}${o.name}${d.mestre === o.id ? " §6★" : ""} §8nv ${l}/${ofCap(p, o.id)}\n${bar(xp, CFG.xpTo(l))}`, o.icon);
  }
  f.button("§7Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  if (res.selection >= OFICIOS.length) return back?.();
  return oficioDetail(p, OFICIOS[res.selection], back);
}

async function oficioDetail(p: Player, o: OficioDef, back?: () => Promise<void>): Promise<void> {
  const d = getData(p);
  const l = ofLvl(p, o.id);
  const isM = d.mestre === o.id;
  const lines = o.perks.map((k) => {
    const mestreOnly = k.lvl > CFG.capNormal;
    const unlocked = l >= k.lvl && (!mestreOnly || isM);
    const off = d.ofOff.includes(`${o.id}:${k.lvl}`);
    const tag = unlocked ? (off ? "§c[desligada]" : "§a[ativa]") : mestreOnly && !isM ? "§8[só Mestre]" : `§8[nv ${k.lvl}]`;
    return `${unlocked ? "§f" : "§7"}Nv ${k.lvl} — ${k.name} ${tag}\n§7${k.desc}`;
  });
  const f = new ActionFormData()
    .title(`${o.color}${o.name}${isM ? " §6★ Mestre" : ""}`)
    .body(`§7Como evoluir: §f${o.how}\n§7Nível §f${l}/${ofCap(p, o.id)}§7 · XP §f${Math.floor(d.ofi[o.id]?.xp ?? 0)}/${CFG.xpTo(l)}\n\n${lines.join("\n\n")}`);
  const unlockedPerks = o.perks.filter((k) => hasPerkRaw(p, o.id, k.lvl));
  for (const k of unlockedPerks) f.button(`${d.ofOff.includes(`${o.id}:${k.lvl}`) ? "§aLigar" : "§cDesligar"} §r${k.name}`);
  const canMestre = !isM;
  if (canMestre) f.button(d.mestre ? "§6Tornar Mestre §8(1 Cristal de Brisa)" : "§6Tornar Mestre §8(grátis)", "textures/items/nether_star");
  f.button("§7Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === undefined) return;
  const s = res.selection;
  if (s < unlockedPerks.length) {
    const key = `${o.id}:${unlockedPerks[s].lvl}`;
    d.ofOff = d.ofOff.includes(key) ? d.ofOff.filter((x) => x !== key) : [...d.ofOff, key];
    markDirty(p);
    return oficioDetail(p, o, back);
  }
  if (canMestre && s === unlockedPerks.length) {
    await chooseMestre(p, o);
    return oficioDetail(p, o, back);
  }
  return oficiosMenu(p, back);
}

/** técnica liberada (ignora se está desligada) */
function hasPerkRaw(p: Player, id: OficioId, lvl: number) {
  const d = getData(p);
  return ofLvl(p, id) >= lvl && (lvl <= CFG.capNormal || d.mestre === id);
}

async function chooseMestre(p: Player, o: OficioDef) {
  const d = getData(p);
  const paid = !!d.mestre;
  if (paid && countItem(p, CFG.mestreChangeCost) < 1) {
    msg(p, "§7Trocar de Mestre custa §b1 Cristal de Brisa§7.");
    return;
  }
  const old = OFICIOS.find((x) => x.id === d.mestre);
  const conf = await new MessageFormData()
    .title("Ofício de Mestre")
    .body(
      `§7Tornar-se §6Mestre ${o.color}${o.name}§7?\n\n§7Ele poderá ir até o nível §f${CFG.capMestre}§7.` +
        (old ? `\n§c${old.name} volta ao limite ${CFG.capNormal}§7 (o XP acima fica guardado, mas as técnicas de Mestre desligam).` : "") +
        (paid ? "\n\n§bCusto: 1 Cristal de Brisa" : "\n\n§aA primeira escolha é grátis.")
    )
    .button1("§6Confirmar")
    .button2("§7Cancelar")
    .show(p);
  if (conf.canceled || conf.selection !== 0) return;
  if (paid && !takeItem(p, CFG.mestreChangeCost, 1)) return;
  d.mestre = o.id;
  if (paid) d.mestreTroca++;
  markDirty(p);
  msg(p, `§6§lVocê agora é Mestre ${o.color}${o.name}§6!`);
  try {
    showTitle(p, `§6Mestre ${o.name}`, { subtitle: `§7limite de nível: ${CFG.capMestre}`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
  } catch {}
}
