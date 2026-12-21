// ======================= ATO I — trilha principal do Arquipélago (v0.10) =======================
// Os passos são deduzidos do estado do jogo (nada de "missão aceita"): sempre dá para saber o próximo passo.
import { Player, system, world } from "@minecraft/server";
import { getData, markDirty, worldGet } from "../core/data";
import { msg, showTitle, sound } from "../core/util";
import { ISLANDS } from "../realm/arquipelago";

export interface Step {
  title: string;
  how: string;
  done: (p: Player) => boolean;
}
function countItem(p: Player, id: string) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  let n = 0;
  if (inv) for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === id) n += inv.getItem(i)!.amount;
  return n;
}
const resourceIslands = () => ISLANDS.filter((i) => i.kind === "recurso");
const zefiraDown = () => worldGet<boolean>("zefira_derrotada", false);

export const STEPS: Step[] = [
  { title: "Escolha seu povo e sua origem", how: "Use o §fEmblema§7 (clique com ele na mão).", done: (p) => !!getData(p).race && !!getData(p).cls },
  { title: "Atravesse a Fenda", how: "Use o §fFragmento de Fenda§7 para ir ao §bSantuário dos Ventos§7.", done: (p) => getData(p).visited.includes("santuario") },
  {
    title: "Explore as ilhas do Arquipélago",
    how: "No Santuário, fique sobre um §bladrilho azul§7 e §fagache§7 para viajar. Visite todas as ilhas de recurso.",
    done: (p) => resourceIslands().every((i) => getData(p).visited.includes(i.id)),
  },
  { title: "Fique mais forte (nível 5)", how: "Cace nas ilhas, faça missões do §fQuadro§7 no Santuário e distribua atributos no Diário.", done: (p) => getData(p).lvl >= 5 },
  {
    title: "Arme-se no Santuário",
    how: "Fale com o §eMercador§7: catalisadores, armas, pergaminhos e Cinzas de Guerra custam §bPenas Celestes§7 (drop dos mobs).",
    done: (p) => (getData(p).learned?.length ?? 0) >= 2 || zefiraDown(),
  },
  {
    title: "Junte 3 Selos do Vento",
    how: "§cNomeados§7 (inimigos com título, que aparecem nas ilhas) derrubam Selos do Vento. Peça missões de caça no Quadro.",
    done: (p) => countItem(p, "fendas:selo_vento") >= 3 || zefiraDown(),
  },
  {
    title: "Desafie Zéfira, a Rainha da Tempestade",
    how: "Agache no ladrilho do §6Trono§7 com os 3 Selos e toque o §6sino§7 da arena com o grupo inteiro dentro.",
    done: () => zefiraDown(),
  },
];

export function currentStep(p: Player): number {
  for (let i = 0; i < STEPS.length; i++) if (!STEPS[i].done(p)) return i;
  return STEPS.length;
}

export function ato1Text(p: Player): string {
  const cur = currentStep(p);
  const lines = STEPS.map((s, i) => (i < cur ? `§a✔ §7${s.title}` : i === cur ? `§e➜ §f§l${s.title}§r\n   §7${s.how}` : `§8• ${s.title}`));
  if (cur >= STEPS.length) lines.push("\n§6Ato I concluído! §7A Era II está aberta (nível máximo 35).");
  return lines.join("\n");
}

export function startAto1() {
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) {
      try {
        const d = getData(p);
        const cur = currentStep(p);
        const prev = d.ato1 ?? -1;
        if (cur === prev) continue;
        d.ato1 = cur;
        markDirty(p);
        if (prev < 0) continue; // primeira leitura: sem alarde
        if (cur > prev) {
          sound(p.dimension, "random.levelup", p.location, 0.5, 1.6);
          if (cur < STEPS.length) {
            showTitle(p, "§a✔ " + STEPS[prev]?.title, { subtitle: `§7Próximo: §e${STEPS[cur].title}`, fadeInDuration: 5, stayDuration: 60, fadeOutDuration: 15 });
            msg(p, `§6[Ato I] §e${STEPS[cur].title}§7 — ${STEPS[cur].how}`);
          } else showTitle(p, "§6Ato I concluído", { subtitle: "§7A Era II começou", fadeInDuration: 5, stayDuration: 70, fadeOutDuration: 15 });
        }
      } catch {}
    }
  }, 100);
}
