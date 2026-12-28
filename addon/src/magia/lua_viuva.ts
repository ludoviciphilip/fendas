/**
 * Lua da Viúva (0.15.13): a magia especial do conjunto Viúva da Lua. Não se aprende, não se compra e não ocupa memória:
 * entra na lista de quem tem um catalisador na mão enquanto veste as quatro peças.
 * O desenho é uma camada do próprio jogador (scripts/gen_lua.py), comandada pela propriedade `fendas:lua`.
 */
import { EntityDamageCause, EntityHurtBeforeEvent, EquipmentSlot, Player, system, world } from "@minecraft/server";
import { ABILITIES, magiasDeConjunto } from "../classes/abilities";
import { hurtHooks, tipoDaMao } from "../combat/combat";
import { camada } from "../core/camadas";
import { flash } from "../core/light";
import { danoDoMod, fx, living, log, now, sound, up } from "../core/util";
import { Tipo, tiposDoGolpe } from "../realm/afinidades";
import { PECAS, conjuntoDe, itemDe } from "../realm/armaduras";
import { cancela, conjurandoQual, defineConjuracao } from "./conjuracao";
import { dura } from "./favores";

/** números da magia (a força "suprema", em forcas.ts, dá o tempo de canto) */
export const LUA = {
  id: "lua_viuva",
  nome: "Lua da Viúva",
  conjunto: "viuva_lua",
  mana: 70,
  descanso: 1200,
  dura: 400,
  /** últimos ticks, em que a lua míngua */
  mingua: 100,
  /** quanto a mais nos danos de Trevas e Sagrado de quem está sob a lua */
  bonus: 0.2,
  /** quanto a menos no dano Sagrado recebido */
  resiste: 0.3,
};
/** valor de `fendas:lua` (scripts/gen_lua.py) */
export const PROP = "fendas:lua";
const CANTO = 1, CHEIA = 2, MINGUA = 3;
const REFORCADOS: ReadonlySet<Tipo> = new Set<Tipo>(["trevas", "sagrado"]);

interface Ativa {
  p: Player;
  fim: number;
  dim: string;
  avisou: boolean;
}
const ativas = new Map<string, Ativa>();

const SLOTS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet];
/** as quatro peças agora (`conjuntoDe` só relê de 5 em 5 ticks) */
function vestida(p: Player): boolean {
  const eq = p.getComponent("minecraft:equippable");
  return !!eq && PECAS.every((q, i) => eq.getEquipment(SLOTS[i])?.typeId === itemDe(LUA.conjunto, q));
}

const vale = (a: Ativa) => now() < a.fim && a.p.dimension.id === a.dim;
export function sobALua(p: Player): boolean {
  const a = ativas.get(p.id);
  return !!a && vale(a);
}

const barra = (p: Player, t: string) => {
  try {
    p.onScreenDisplay.setActionBar(t);
  } catch {}
};

export function ativaLua(p: Player) {
  ativas.set(p.id, { p, fim: now() + dura(p, LUA.id, LUA.dura), dim: p.dimension.id, avisou: false });
  camada(p, PROP, CHEIA);
}

export function encerraLua(p: Player) {
  if (!ativas.delete(p.id) || !p.isValid) return;
  camada(p, PROP, 0);
  barra(p, "§7A Lua da Viúva se apagou.");
  sound(p.dimension, "block.beacon.deactivate", p.location, 0.6, 1.4);
}

ABILITIES.set(LUA.id, {
  id: LUA.id,
  name: LUA.nome,
  desc: "Canaliza uma lua prateada às suas costas. Por 20 segundos, os seus danos de Trevas e de Sagrado saem 20% mais fortes e você sofre 30% menos dano Sagrado. Só com o conjunto Viúva da Lua. Descansa por um minuto.",
  mp: LUA.mana,
  cd: LUA.descanso,
  cast: (p) => {
    if (!vestida(p)) return false;
    ativaLua(p);
    barra(p, "§bA Lua da Viúva está com você.");
    sound(p.dimension, "beacon.activate", p.location, 0.8, 1.5);
    sound(p.dimension, "block.bell.hit", p.location, 0.7, 0.6);
    fx(p.dimension, "fendas:mote", up(p.location, 2.3), { color: [0.75, 0.87, 1, 1], count: 10, speed: 1.2, size: 0.08 });
    flash(p.dimension, up(p.location, 2), 12, 6);
    return true;
  },
});
defineConjuracao(LUA.id, { cor: [0.75, 0.87, 1, 1], som: "beacon.ambient", tom: 0.7 });
magiasDeConjunto.push((p) => (conjuntoDe(p) === LUA.conjunto ? LUA.id : undefined));

// ---------------- dano ----------------
/** parte do golpe que é dos tipos pedidos (arma com dois tipos conta a metade, como nas fraquezas) */
const parte = (tipos: Tipo[], quais: ReadonlySet<Tipo>) => tipos.filter((t) => quais.has(t)).length / tipos.length;
const SAGRADO: ReadonlySet<Tipo> = new Set<Tipo>(["sagrado"]);
/** repasses de dano já contado (elo, sentença) e mortes por comando não têm tipo */
const SEM_TIPO = new Set<string>([EntityDamageCause.override, EntityDamageCause.void, EntityDamageCause.selfDestruct]);

/** os tipos do golpe: o que o mod disse ou, no golpe de outra pessoa, os da arma na mão (a mesma conta de combat.ts) */
export function tiposDe(ev: EntityHurtBeforeEvent): Tipo[] {
  const fonte = ev.damageSource.damagingEntity;
  const dito = danoDoMod.agora ? (danoDoMod.tipo as Tipo | undefined) : undefined;
  if (fonte?.typeId !== "minecraft:player") return dito ? [dito] : [];
  const p = fonte as Player;
  return tiposDoGolpe(p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand), ev.damageSource.cause, dito ?? tipoDaMao.f?.(p));
}

hurtHooks.push((ev) => {
  if (!ativas.size || SEM_TIPO.has(ev.damageSource.cause)) return;
  const alvo = ev.hurtEntity, fonte = ev.damageSource.damagingEntity;
  if (fonte && fonte.id === alvo.id) return;
  const bate = fonte?.typeId === "minecraft:player" && sobALua(fonte as Player);
  const sofre = alvo.typeId === "minecraft:player" && sobALua(alvo as Player);
  if (!bate && !sofre) return;
  const tipos = tiposDe(ev);
  if (!tipos.length) return;
  if (bate) ev.damage *= 1 + LUA.bonus * parte(tipos, REFORCADOS);
  if (sofre) ev.damage *= 1 - LUA.resiste * parte(tipos, SAGRADO);
});

// ---------------- duração e desenho ----------------
/** outros donos de `fendas:lua` (magia/rainha_lua.ts): este é o único lugar que escreve a propriedade a cada volta */
export const outraLua: ((p: Player) => number)[] = [];
function passo() {
  for (const p of world.getAllPlayers()) {
    const a = ativas.get(p.id);
    const cantando = conjurandoQual(p) === LUA.id;
    if (cantando && !vestida(p)) cancela(p, "item");
    if (a && (!vale(a) || !living(p) || !vestida(p))) encerraLua(p);
    const viva = ativas.get(p.id);
    let v = 0;
    if (conjurandoQual(p) === LUA.id) v = CANTO;
    else if (viva) {
      v = viva.fim - now() <= LUA.mingua ? MINGUA : CHEIA;
      if (v === MINGUA && !viva.avisou) {
        viva.avisou = true;
        barra(p, "§7A Lua da Viúva está minguando.");
      }
    }
    // também apaga o que ficou salvo de uma queda do servidor
    camada(p, PROP, v || outraLua.reduce((a, f) => a || f(p), 0));
  }
}
world.afterEvents.worldLoad.subscribe(
  () =>
    void system.runInterval(() => {
      try {
        passo();
      } catch (e) {
        log("lua da viúva:", String(e));
      }
    }, 2),
);
world.afterEvents.entityDie.subscribe((ev) => {
  if (ev.deadEntity.typeId === "minecraft:player") encerraLua(ev.deadEntity as Player);
});
world.afterEvents.playerDimensionChange.subscribe((ev) => encerraLua(ev.player));
world.afterEvents.playerLeave.subscribe((ev) => void ativas.delete(ev.playerId));

export const luaTeste = { ativas, vestida };
