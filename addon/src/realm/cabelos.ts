/** Cabelos 3D (0.13.43): só visual. Corte e cor são escolhas separadas, livres para todo povo que tem cabelo. Desenho em scripts/gen_cabelos.py. */
import { Player } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import { log, msg } from "../core/util";
import { Janela } from "../ui/janela";
import { CORES, CORTES } from "./cabelos_dados";

const COM_CABELO = ["herdeiro", "shadar", "feerico", "ventano"];
/** Mudapele tem pelagem e Forjado é de pedra: a escolha fica guardada, mas não aparece */
export const temCabelo = (p: Player): boolean => COM_CABELO.includes(getData(p).race ?? "");

let temProp = true;
export function aplicaCabelo(p: Player) {
  if (!temProp) return;
  const d = getData(p);
  const n = temCabelo(p) ? CORTES.find((c) => c.id === d.cabelo)?.n ?? 0 : 0;
  const cor = CORES.find((c) => c.id === d.cabeloCor)?.n ?? 0;
  try {
    if (p.getProperty("fendas:cabelo") !== n) p.setProperty("fendas:cabelo", n);
    if (p.getProperty("fendas:cabelo_cor") !== cor) p.setProperty("fendas:cabelo_cor", cor);
  } catch (e) {
    temProp = false;
    log("cabelos: propriedade ausente", String(e));
  }
}

const icone = (corte: string, cor: string) => `textures/ui/cabelos/${corte}_${cor}`;

/** a janela fica aberta: cada clique já muda o personagem */
export async function cabeloMenu(p: Player, fim = "Voltar"): Promise<void> {
  if (!temCabelo(p)) return msg(p, "§7Seu povo não tem cabelo. §8(Mudapele tem pelagem, e Forjado é de pedra.)");
  let foco: number | undefined;
  for (;;) {
    const d = getData(p);
    const cor = CORES.find((c) => c.id === d.cabeloCor) ?? CORES[0];
    const f = new Janela().title("Cabelo").foco(foco).body("§7Só visual, e dá para trocar de graça com o Ferreiro do Santuário. Elmo fechado esconde o cabelo; coroa, tiara e chapéu deixam à vista.");
    f.button(`Cor\n§7${cor.nome}`, `textures/ui/cabelos/cor_${cor.id}`);
    f.button(`${d.cabelo ? "" : "§e"}Da minha skin\n§7Sem cabelo 3D`);
    for (const c of CORTES) f.button(`${d.cabelo === c.id ? "§e" : ""}${c.nome}`, icone(c.id, cor.id));
    f.button(`§7${fim}`);
    const r = await f.show(p);
    if (!p.isValid || r.canceled || r.selection === undefined || r.selection > CORTES.length + 1) return;
    foco = r.selection;
    if (foco === 0) {
      await corMenu(p);
      if (!p.isValid) return;
      continue;
    }
    d.cabelo = foco === 1 ? undefined : CORTES[foco - 2].id;
    markDirty(p);
    aplicaCabelo(p);
  }
}

async function corMenu(p: Player): Promise<void> {
  let foco: number | undefined;
  for (;;) {
    const d = getData(p), atual = d.cabeloCor ?? CORES[0].id;
    const f = new Janela().title("Cor do cabelo").foco(foco).body("§7Clique para experimentar. A janela continua aberta.");
    for (const c of CORES) f.button(`${atual === c.id ? "§e" : ""}${c.nome}`, d.cabelo ? icone(d.cabelo, c.id) : `textures/ui/cabelos/cor_${c.id}`);
    f.button("§7Voltar");
    const r = await f.show(p);
    if (!p.isValid || r.canceled || r.selection === undefined || r.selection >= CORES.length) return;
    foco = r.selection;
    d.cabeloCor = CORES[foco].id;
    markDirty(p);
    aplicaCabelo(p);
  }
}

/** /fendas:cabelo [corte] [cor]; sem nada, abre a janela */
export function comandoCabelo(p: Player, corte = "", cor = "") {
  const d = getData(p);
  if (!corte) return void cabeloMenu(p, "Sair").catch((e) => log("cabelo:", String(e)));
  if (corte !== "skin" && !CORTES.some((c) => c.id === corte)) return msg(p, `§7Cortes: §fskin ${CORTES.map((c) => c.id).join(" ")}\n§7Cores: §f${CORES.map((c) => c.id).join(" ")}`);
  if (cor && !CORES.some((c) => c.id === cor)) return msg(p, `§7Cores: §f${CORES.map((c) => c.id).join(" ")}`);
  d.cabelo = corte === "skin" ? undefined : corte;
  if (cor) d.cabeloCor = cor;
  markDirty(p);
  aplicaCabelo(p);
  if (!temCabelo(p)) msg(p, "§7Escolha guardada, mas o seu povo não tem cabelo.");
}
