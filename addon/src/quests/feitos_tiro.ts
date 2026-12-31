/** Técnicas de tiro que se aprendem fazendo, com a própria arma na mão. Cada pessoa conta a sua. */
import { Entity, Player } from "@minecraft/server";
import { TECNICAS_TIRO, aprendeTecnica } from "../build/tecnicas_tiro";
import { CUSTOM_WEAPONS } from "../build/scaling";
import { preparando } from "../classes/tiro_polvora";
import { aoAcertarTiro } from "../combat/distancia";
import { mao } from "../combat/golpes";
import { TIROS } from "../combat/tiro_dados";
import { getData, markDirty, saveData } from "../core/data";
import { msg } from "../core/util";
import { MOBS, killHooks } from "../realm/mobs";

export const FEITOS = {
  /** abates com o inimigo a até `raio` blocos */
  revoo_curto: { quantos: 5, raio: 4 },
  /** tiros que encostam em quem está preparando um golpe */
  tiro_quebra: { quantos: 3 },
  /** inimigos de espécies diferentes abatidos */
  seis_nomes: { quantos: 6 },
};

/** soma `marca` ao feito; marca repetida não conta duas vezes. No último, ensina */
function conta(p: Player, id: keyof typeof FEITOS, marca: string) {
  const d = getData(p);
  if (d.tecTiro?.includes(id)) return;
  const L = d.tecFeito?.[id] ?? [];
  if (L.includes(marca)) return;
  (d.tecFeito ??= {})[id] = [...L, marca];
  markDirty(p);
  saveData(p);
  const n = L.length + 1;
  const { quantos } = FEITOS[id];
  if (n >= quantos) aprendeTecnica(p, id);
  else msg(p, `§7§o${CUSTOM_WEAPONS[TECNICAS_TIRO[id].arma].name}: algo responde.§r§7 (${n} de ${quantos})`);
}

const vez = (p: Player, id: keyof typeof FEITOS) => String(getData(p).tecFeito?.[id]?.length ?? 0);

function abate(p: Player, morto: Entity, especie: string) {
  const arma = mao(p)?.typeId;
  if (arma !== TECNICAS_TIRO.revoo_curto.arma && arma !== TECNICAS_TIRO.seis_nomes.arma) return;
  if (!MOBS[especie] && !especie.startsWith("nomeado:") && !morto.matches({ families: ["monster"] })) return;
  if (arma === TECNICAS_TIRO.seis_nomes.arma) return conta(p, "seis_nomes", especie);
  const a = p.location;
  const b = morto.location;
  if (Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z) <= FEITOS.revoo_curto.raio) conta(p, "revoo_curto", vez(p, "revoo_curto"));
}

let ligado = false;
export function startFeitosTiro() {
  if (ligado) return;
  ligado = true;
  killHooks.push(abate);
  // o preparo é visto antes do dano (que pode interrompê-lo); só conta se o tiro entrou
  aoAcertarTiro.push((p, alvo, _dano, T) => {
    if (T !== TIROS[TECNICAS_TIRO.tiro_quebra.arma] || !preparando(alvo)) return undefined;
    return { mult: 1, feito: () => conta(p, "tiro_quebra", vez(p, "tiro_quebra")) };
  });
}
