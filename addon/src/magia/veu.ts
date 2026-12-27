/**
 * Véu de Aprendiz: a barreira das origens mágicas. Conta golpes (1 a 3, pela maestria), cada um até `VEU.limite`;
 * o que passa fere. Não escala com catalisador nem sobrecarga, não reflete e não se soma com as outras barreiras.
 * Dano contínuo (fogo no corpo, veneno, fome...) não gasta nem é segurado.
 */
import { Entity, Player, system, world } from "@minecraft/server";
import { ABILITIES, Ability, afterSpell } from "../classes/abilities";
import { getRT } from "../combat/state";
import { getData } from "../core/data";
import { flash } from "../core/light";
import { vfx, type Vfx } from "../core/vfx";
import { RGBA, fx, living, log, now, sound, up } from "../core/util";
import { ajusteDe, aoSoltar } from "./ajustes";
import { aoTrocarBarreira, registraBarreira, trocaBarreira, type Golpe } from "./barreiras";
import { PARADO, defineConjuracao } from "./conjuracao";
import { segue } from "./efeitos";
import { nivelDe } from "./maestria";
import { registraSinal } from "./sinais";
import { VEU, golpesDoVeu } from "./veu_dados";

const PEROLA: RGBA = [0.86, 0.91, 1, 0.9];
const FRENTE = { x: 0, y: 0, z: 1 };

interface Veu {
  p: Player;
  restam: number;
  ate: number;
  e?: Entity;
  solta?: () => void;
}
const veus = new Map<string, Veu>();
/** o golpe que está sendo segurado: o que ainda cabe nele vale para o resto do mesmo ataque */
const janelas = new Map<string, { autor: string; ate: number; resto: number }>();
export const veuDe = (p: Player) => veus.get(p.id);

const ignora = (g: Golpe) => PARADO.has(g.causa) || (g.causa === "magic" && !g.autor); // o veneno chega como "magic" sem autor

function desenha(s: Veu) {
  s.solta?.();
  s.e = vfx(s.p.dimension, `mg_veu_${s.restam}` as Vfx, s.p.location, FRENTE);
  s.solta = segue(s.e, () => (s.p.isValid ? s.p.location : undefined), Math.max(1, s.ate - now()));
}

/** a recarga conta a partir de agora: chamada quando o véu cai antes da hora */
function recarrega(p: Player) {
  getRT(p).cd.set(VEU.id, now() + Math.round(VEU.cd * ajusteDe(p, VEU.id).recarga));
}

/** tira o véu sem estilhaçar (venceu, outra barreira, morte) */
export function desfazVeu(p: Player, cedo = true) {
  janelas.delete(p.id);
  const s = veus.get(p.id);
  if (!s) return;
  veus.delete(p.id);
  s.solta?.();
  if (!p.isValid) return;
  if (cedo) recarrega(p);
  if (living(p)) sound(p.dimension, "dig.cloth", p.location, 0.5, 1.5);
}

function aviso(p: Player, texto: string) {
  try {
    p.onScreenDisplay.setActionBar(texto);
  } catch {}
}

/** o desenho e o som de um golpe segurado; roda fora do evento de dano */
function segurou(s: Veu) {
  const p = s.p;
  if (!p.isValid) return;
  const dim = p.dimension;
  fx(dim, "fendas:burst", up(p.location, 0.9), { color: PEROLA, count: 4, speed: 1.8, size: 0.06 });
  sound(dim, "block.amethyst_block.hit", p.location, 0.7, 1.7);
  sound(dim, "dig.cloth", p.location, 0.6, 1.3);
  if (s.restam > 0) {
    if (veus.get(p.id) !== s) return;
    vfx(dim, "mg_veu_golpe", p.location, p.getViewDirection());
    desenha(s);
    aviso(p, `§fVéu: §7resta${s.restam === 1 ? "" : "m"} ${s.restam} golpe${s.restam === 1 ? "" : "s"}.`);
    return;
  }
  s.solta?.();
  vfx(dim, "mg_veu_estoura", p.location, FRENTE);
  sound(dim, "random.glass", p.location, 0.5, 1.7);
  flash(dim, up(p.location, 1), 9, 3);
  recarrega(p);
  aviso(p, "§7O Véu de Aprendiz se rasgou.");
}

registraBarreira("veu", (p, dano, g) => {
  if (!g || dano <= 0 || ignora(g)) return dano;
  const t = now();
  const autor = g.autor ?? g.causa;
  const j = janelas.get(p.id);
  if (j && t < j.ate && j.autor === autor) {
    const pego = Math.min(j.resto, dano);
    j.resto -= pego;
    return dano - pego;
  }
  const s = veus.get(p.id);
  if (!s || t >= s.ate) return dano;
  const pego = Math.min(VEU.limite, dano);
  s.restam--;
  janelas.set(p.id, { autor, ate: t + VEU.janela, resto: VEU.limite - pego });
  if (s.restam <= 0) veus.delete(p.id);
  system.run(() => segurou(s));
  return dano - pego;
});
aoTrocarBarreira("veu", (p) => desfazVeu(p));

export function ergueVeu(p: Player) {
  veus.get(p.id)?.solta?.();
  veus.delete(p.id);
  janelas.delete(p.id);
  trocaBarreira(p, "veu");
  // o caminho do Fio Longo dobra a duração
  const d = getData(p);
  const longo = nivelDe(d, VEU.id) >= 5 && d.maestria?.[VEU.id]?.via === "b";
  const s: Veu = { p, restam: golpesDoVeu(nivelDe(d, VEU.id)), ate: now() + VEU.dura * (longo ? 2 : 1) };
  veus.set(p.id, s);
  desenha(s);
}

defineConjuracao(VEU.id, { gesto: "cast_raise", cor: PEROLA, som: "block.amethyst_block.chime", tom: 1.7 });
registraSinal(VEU.id, "realidade");
const def = (a: Ability) => ABILITIES.set(a.id, a);
def({
  id: VEU.id,
  name: "Véu de Aprendiz",
  desc: `Um véu fino cobre você e segura golpes por até 20 segundos: um no começo, dois na maestria 3 e três na maestria 5. Cada golpe segurado vai até ${VEU.limite} de dano, e o que passar fere. Não segura fogo no corpo, veneno nem fome, e não reflete. O que ele segura inteiro não desfaz a magia que você estiver conjurando. A recarga só começa quando o véu cai.`,
  mp: VEU.mana,
  cd: VEU.cd,
  cast: (p) => {
    ergueVeu(p);
    sound(p.dimension, "block.amethyst_block.chime", p.location, 0.6, 1.6);
    sound(p.dimension, "dig.cloth", p.location, 0.7, 1.2);
    flash(p.dimension, up(p.location, 1), 8, 3);
    afterSpell(p);
    return true;
  },
});

// `castSelected` acabou de marcar a recarga: ela passa para depois do fim do véu
aoSoltar.push((p, id) => {
  const s = id === VEU.id ? veus.get(p.id) : undefined;
  if (!s) return;
  const r = getRT(p);
  r.cd.set(id, s.ate + Math.round(VEU.cd * ajusteDe(p, id).recarga));
});

world.afterEvents.worldLoad.subscribe(() =>
  system.run(() => {
    system.runInterval(() => {
      for (const s of veus.values())
        try {
          if (!s.p.isValid || !living(s.p)) {
            s.solta?.();
            veus.delete(s.p.id);
          } else if (now() >= s.ate) desfazVeu(s.p, false);
          // o desenho sai sozinho junto com o chunk, na troca de dimensão ou no fim da entidade
          else if (s.e && !s.e.isValid) desenha(s);
        } catch (e) {
          log("véu falhou", String(e));
        }
    }, 5);
    world.afterEvents.entityDie.subscribe((ev) => {
      const e = ev.deadEntity;
      if (e.typeId === "minecraft:player") desfazVeu(e as Player);
    });
    world.afterEvents.playerLeave.subscribe((ev) => {
      veus.get(ev.playerId)?.solta?.();
      veus.delete(ev.playerId);
      janelas.delete(ev.playerId);
    });
  })
);

export const veuTeste = { veus, janelas, limpa: () => [...veus.values()].forEach((s) => desfazVeu(s.p, false)) };
