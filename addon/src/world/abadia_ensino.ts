// ======================= ENSINO NA ABADIA =======================
// O Mestre da Abadia ensina os milagres dos Mestres Feéricos pelo mesmo sistema de aula da Academia
// (world/academia_ensino.ts): paga uma vez, a magia é emprestada e fica depois de praticada ali.
// A prática combina com o milagre: proteger não pede alvo, o Dom da Vida cura um peregrino ferido,
// e só os que ferem ganham bonecos.
import { Entity, Player, system } from "@minecraft/server";
import { CONQUISTA } from "../build/fontes";
import { hashStr, isOverworld, log, msg } from "../core/util";
import { TAG_ALVO, emAula, feridoNaAula } from "../magia/aula";
import { RACE_BY_ID } from "../races/defs";
import { confirmaCompra } from "../ui/ficha";
import { Janela } from "../ui/janela";
import { countItem, linhaDaLoja } from "../ui/menu";
import { NOME_ABADIA, Sitio, TAG_ABADIA, atende, meio, pacificaEm, pontoNoMundo } from "./abadia";
import { ABADIA } from "./abadia_dados";
import { Aula, Casa, comecaAula, janelaLicoes, linhasDoMestre } from "./academia_ensino";

const PENA = "fendas:pena_celeste";
export const TAG_FERIDO = "fendas_abad_ferido";
/** ferem: praticam em bonecos; as demais protegem e saem sem alvo */
export const EM_BONECOS = ["punho_fe", "julgamento", "lanca_solar", "raizes_vivas", "fogo_juizo", "coluna_aurora"];
export const CURA_FERIDO = "dom_vida";
export const POCOES_DA_ABADIA = ["fendas:pocao_cura_1", "fendas:pocao_cura_2"];

export const naAbadia = (s: Sitio, p: Player) => isOverworld(p.dimension) && pacificaEm(s.center, p.location);

function alvos(a: Aula) {
  const dim = a.p.dimension;
  try {
    if (a.id === CURA_FERIDO) {
      const e = dim.spawnEntity("fendas:npc", meio(pontoNoMundo(a.s.center, ABADIA.ferido)));
      for (const t of [TAG_ALVO, TAG_FERIDO, TAG_ABADIA]) e.addTag(t);
      e.triggerEvent(`fendas:set_raca_${RACE_BY_ID.get("herdeiro")!.idx}`);
      e.triggerEvent("fendas:set_papel_3");
      e.triggerEvent("fendas:fixar");
      e.nameTag = "§cPeregrino ferido";
      a.alvos.push(e);
      // a vida só muda depois que os grupos do NPC entraram
      system.runTimeout(() => {
        const h = e.isValid ? e.getComponent("minecraft:health") : undefined;
        h?.setCurrentValue(Math.max(1, h.effectiveMax * 0.25));
      }, 2);
      msg(a.p, "§7O peregrino ao lado do Mestre está ferido. Olhe para ele e entregue o dom.");
    } else if (EM_BONECOS.includes(a.id)) {
      for (const q of ABADIA.bonecos) {
        const e: Entity = dim.spawnEntity("minecraft:husk", meio(pontoNoMundo(a.s.center, q)));
        e.addTag(TAG_ALVO);
        e.addTag(TAG_ABADIA);
        e.nameTag = "§7Alvo de treino";
        for (const [ef, amp] of [["slowness", 255], ["weakness", 255], ["resistance", 4]] as const) e.addEffect(ef, 20 * 200, { amplifier: amp, showParticles: false });
        a.alvos.push(e);
      }
      msg(a.p, "§7Os alvos de treino ficam no claustro, à esquerda do Mestre.");
    } else msg(a.p, "§7É um milagre de guarda: erga-o aqui mesmo, diante do Mestre.");
  } catch (e) {
    log("abadia: alvo de aula falhou", String(e));
  }
}

export const CASA_ABADIA: Casa = { onde: "milagre", lugar: "na Abadia", dentro: (s, p) => naAbadia(s as Sitio, p), alvos };

export const comecaNaAbadia = (p: Player, s: Sitio, id: string) => comecaAula(p, s, id, CASA_ABADIA);

async function pocoes(p: Player): Promise<void> {
  const penas = countItem(p, PENA);
  const nomes = ["Poção de Cura Menor", "Poção de Cura"];
  const f = new Janela().title("Poções de cura").body(`§7Você tem §e${penas} Penas Celestes§7.`);
  POCOES_DA_ABADIA.forEach((id, i) => f.button(`${nomes[i]}\n${penas >= linhaDaLoja(id)!.preco ? "§2" : "§4"}${linhaDaLoja(id)!.preco} penas`, `textures/items/${id.slice(7)}`));
  f.button("§7Voltar");
  const r = await f.show(p);
  const id = r.selection === undefined ? undefined : POCOES_DA_ABADIA[r.selection];
  if (!id || !p.isValid) return;
  const l = linhaDaLoja(id)!;
  if (!(await confirmaCompra(p, nomes[r.selection!], id, l.preco, penas, ""))) return;
  vendePocao(p, id);
  if (p.isValid) return pocoes(p);
}

/** cobra as penas e entrega; false se faltam penas */
export function vendePocao(p: Player, id: string): boolean {
  const l = linhaDaLoja(id);
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!l || !inv || !POCOES_DA_ABADIA.includes(id)) return false;
  let resta = l.preco;
  if (countItem(p, PENA) < resta) {
    msg(p, "§cPenas insuficientes.");
    return false;
  }
  for (let i = 0; i < inv.size && resta > 0; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== PENA) continue;
    const t = Math.min(resta, it.amount);
    resta -= t;
    if (t === it.amount) inv.setItem(i, undefined);
    else {
      it.amount -= t;
      inv.setItem(i, it);
    }
  }
  const sobra = inv.addItem(l.entrega());
  if (sobra) p.dimension.spawnItem(sobra, p.location);
  return true;
}

const FALAS = ["A água sobe devagar. O sino ainda toca.", "Quem vigia aqui fala baixo.", "Cuide de quem está ao seu lado; a noite é comprida."];

const PEDRA_FALA = "Perto do altar há uma pedra que pede resposta. Eu nunca soube dar.";

async function janela(p: Player, s: Sitio, nome: string, foco?: number): Promise<void> {
  if (CONQUISTA.ligada) {
    const rosto = { titulo: "Mestre da Abadia", retrato: `r${RACE_BY_ID.get("feerico")!.idx}p1`, fala: `${FALAS[hashStr(s.key) % FALAS.length]} ${PEDRA_FALA}` };
    return janelaLicoes(p, { onde: "milagre", key: s.key, no: (a) => pontoNoMundo(s.center, a) }, rosto, {
      texto: "§cPoções de cura",
      abre: async () => {
        await pocoes(p);
        if (p.isValid) return janela(p, s, nome);
      },
    });
  }
  const linhas = linhasDoMestre(p, CASA_ABADIA);
  const penas = countItem(p, PENA);
  const fala = FALAS[hashStr(s.key) % FALAS.length];
  const f = new Janela().foco(foco).title("Mestre da Abadia").retrato(`r${RACE_BY_ID.get("feerico")!.idx}p1`)
    .body(`§f${fala} ${PEDRA_FALA}\n§7Você tem §e${penas} Penas Celestes§7. A aula empresta o milagre; ele fica com você depois de praticado na ${NOME_ABADIA}, com o selo na mão.`);
  f.button("§cPoções de cura");
  for (const l of linhas) f.button(`${l.nome}\n${l.paga ? "§2aula paga" : `${penas >= l.preco ? "§2" : "§4"}${l.preco} penas`}${l.falta.length ? ` §4· ${l.falta.join(", ")}` : ""}`, "textures/items/pergaminho");
  f.button("§7Voltar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined || !p.isValid) return;
  if (r.selection === 0) {
    await pocoes(p);
    if (p.isValid) return janela(p, s, nome, 0);
    return;
  }
  const l = linhas[r.selection - 1];
  if (!l) return;
  const bloqueio = l.falta.length ? `Falta: ${l.falta.join(", ")}.` : "";
  const sim = await confirmaCompra(p, l.nome, "skill:" + l.id, l.preco, penas, bloqueio, [l.paga ? "§aRepetir a aula\n§7sem pagar" : `§aTer a aula por ${l.preco} penas\n§7Você tem ${penas}`, "§7Voltar"]);
  if (!p.isValid) return;
  if (!sim) return janela(p, s, nome, r.selection);
  const res = comecaNaAbadia(p, s, l.id);
  if (res !== "ok") msg(p, res);
}

let ligado = false;
export function startEnsinoAbadia() {
  if (ligado) return;
  ligado = true;
  atende.mestre = (p, s, nome) => void janela(p, s, nome).catch((e) => log("abadia: janela do Mestre", String(e)));
  // o Dom da Vida precisa de alguém ferido: na aula, o peregrino serve
  feridoNaAula.f = (p) =>
    emAula.get(p.id) === CURA_FERIDO ? p.dimension.getEntities({ tags: [TAG_FERIDO], location: p.location, maxDistance: 10, closest: 1 })[0] : undefined;
}
