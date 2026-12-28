/** Página da maestria no Diário: nível de cada magia, o que o próximo dá e a escolha do caminho no quinto. */
import { Player } from "@minecraft/server";
import { atRestPlace } from "../build/memory";
import { ABILITIES } from "../classes/abilities";
import { getData } from "../core/data";
import { msg, sound } from "../core/util";
import { MAX_NIVEL, PONTOS, Via, caminhosDe, defineNivel, ehMagia, escolheVia, nivelDe, pontosDe, sobe, textoDaMagia, textoFoco, textoProximo } from "../magia/maestria";
import { Janela } from "./janela";

const nomeDe = (id: string) => ABILITIES.get(id)?.name ?? id;
const barra = (n: number) => `§b${"◆".repeat(n)}§8${"◆".repeat(MAX_NIVEL - n)}§r`;

sobe.f = (p, id, n) => msg(p, `§b${nomeDe(id)}§r§7 chegou à maestria ${n}. ${n === MAX_NIVEL ? "§eEscolha um caminho no Diário, em Memória, Maestria." : `Agora: ${textoDaMagia(id, n)}.`}`);

export async function maestriaMenu(p: Player): Promise<void> {
  let foco: number | undefined;
  for (;;) {
    const d = getData(p);
    const ids = (d.learned ?? []).filter(ehMagia).sort((a, b) => pontosDe(d, b) - pontosDe(d, a) || nomeDe(a).localeCompare(nomeDe(b)));
    const f = new Janela().title("Maestria").foco(foco).body(ids.length ? "§7Cada magia melhora com o uso contra inimigos. Chefes ensinam o dobro. No quinto nível você escolhe um caminho para ela." : "§7Você ainda não aprendeu nenhuma magia.");
    for (const id of ids) {
      const n = nivelDe(d, id), via = d.maestria?.[id]?.via;
      f.button(`${nomeDe(id)}  ${barra(n)}\n§7${n < MAX_NIVEL ? `${pontosDe(d, id)} de ${PONTOS[n]} para o próximo` : via ? caminhosDe(id)[via].nome : "§eescolha um caminho"}`);
    }
    f.button("§7Voltar");
    const r = await f.show(p);
    if (!p.isValid || r.canceled || r.selection === undefined || r.selection >= ids.length) return;
    foco = r.selection;
    await pagina(p, ids[foco]);
    if (!p.isValid) return;
  }
}

async function pagina(p: Player, id: string): Promise<void> {
  let aviso = "";
  for (;;) {
    const d = getData(p);
    const n = nivelDe(d, id), via = d.maestria?.[id]?.via, c = caminhosDe(id);
    const linhas = [barra(n), "", `§6Agora:§r ${textoDaMagia(id, n, via)}`];
    if (n < MAX_NIVEL) linhas.push(`§6Próximo nível:§r ${textoProximo(id, n)}`, `§7Faltam ${PONTOS[n] - pontosDe(d, id)} pontos.`);
    const foco = textoFoco(id);
    if (foco) linhas.push("", "§6Varinha e cajado", foco);
    linhas.push("", "§6Caminhos do quinto nível", `§e${c.a.nome}:§r ${c.a.desc}`, `§e${c.b.nome}:§r ${c.b.desc}`);
    if (via) linhas.push("", "§7Para trocar de caminho, vá ao Santuário ou perto de uma cama.");
    if (aviso) linhas.push("", aviso);
    const f = new Janela().title(nomeDe(id)).body(linhas.join("\n"));
    const vias: Via[] = n >= MAX_NIVEL ? ["a", "b"] : [];
    for (const v of vias) f.button(`${via === v ? "§a" : ""}${c[v].nome}\n§7${via === v ? "caminho atual" : "seguir este caminho"}`);
    f.button("§7Voltar");
    const r = await f.show(p);
    if (!p.isValid || r.canceled || r.selection === undefined || r.selection >= vias.length) return;
    const v = vias[r.selection];
    if (v === via) continue;
    if (via && !atRestPlace(p)) aviso = "§cAqui não dá para trocar de caminho.";
    else if (escolheVia(p, id, v)) {
      aviso = `§a${nomeDe(id)} segue agora o caminho da ${c[v].nome}.`;
      sound(p.dimension, "beacon.power", p.location, 0.6, 1.3);
    }
  }
}

export function maestriaDeTeste(p: Player, qual = "", nivel = MAX_NIVEL) {
  const ids = defineNivel(p, qual, nivel);
  msg(p, ids.length ? `§a${ids.length === 1 ? nomeDe(ids[0]) : `${ids.length} magias`} na maestria ${nivelDe(getData(p), ids[0])}.` : "§eUse o nome interno da magia, ou §ftudo§e para as que você já aprendeu.");
}
