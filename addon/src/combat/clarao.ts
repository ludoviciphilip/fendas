// ======================= CLARÃO NO IMPACTO (0.16.0, peça A) =======================
// O alvo de um golpe de jogador pisca em branco por 0,1 s. O script só toca um clipe sem ossos no alvo;
// a linha do tempo dele grava a força em variáveis do cliente e o render controller faz o branco
// (scripts/gen_clarao.py). Só visual: nada de dano, tempo, empurrão ou postura passa por aqui.
import { Entity, EntityDamageCause, Player, world } from "@minecraft/server";
import { danoDoMod, now, vidaExtra } from "../core/util";
import { actNow, lastAct } from "./anim";
import { getRT } from "./state";

export const CLARAO = { ligado: true };
/** para o teste: os últimos clarões pedidos */
export const claraoTeste = { pedidos: [] as { alvo: string; forte: boolean }[] };

/** golpe final, pesado e carregado da arma na mão */
const GOLPE_CHEIO = /_(fin|heavy|charged)$/;
/** clipes das técnicas (Cinzas e armas especiais) */
const TECNICA = /^arte_|_arte\d?$|^(gs_eclipse|gs_tumulo|gl_pistao|h_nevasca|hx_revoada|sp_dragao|s_rosa|ss_partido|g_tocata|t_abismo|couraca_investida|canhao_disparo)$/;
/** quanto tempo depois do gesto a técnica ainda acerta */
const DURA_TECNICA = 60;
/** dano de script menor que esta parte do maior acerto recente é sobra dele (brasa, sangramento), não um golpe */
const ECO = 0.4;
const ECO_TICKS = 60;

/** pulsos marcados pelo mod como contínuos (`miudo`): só dá para saber enquanto o dano é aplicado */
const pulsos = new Map<string, number>();
const maiores = new Map<string, { d: number; t: number }>();

export function startClarao() {
  world.beforeEvents.entityHurt.subscribe((ev) => {
    const src = ev.damageSource.damagingEntity;
    if (src && danoDoMod.agora && danoDoMod.miudo) pulsos.set(`${src.id}|${ev.hurtEntity.id}`, now());
  });
  world.afterEvents.entityDie.subscribe((ev) => {
    for (const k of maiores.keys()) if (k.endsWith(ev.deadEntity.id)) maiores.delete(k);
  });
}

/** um golpe do jogador tirou vida de `alvo`: decide se pisca e com que força. `big` é o das reações */
export function clarao(p: Player, alvo: Entity, causa: EntityDamageCause, dano: number, big: boolean) {
  try {
    if (!CLARAO.ligado || !alvo.isValid || alvo.typeId === "minecraft:player" || dano <= 0) return;
    const corpo = causa === EntityDamageCause.entityAttack;
    const magia = causa === EntityDamageCause.magic;
    // fogo, veneno, definhar e afins não são golpe
    if (!corpo && !magia && causa !== EntityDamageCause.projectile) return;
    const chave = `${p.id}|${alvo.id}`;
    const t = now();
    const pulso = pulsos.get(chave);
    pulsos.delete(chave);
    if (pulso !== undefined && t - pulso <= 1) return;
    const bruto = dano * vidaExtra(alvo);
    const antes = maiores.get(chave);
    const recente = antes && t - antes.t <= ECO_TICKS ? antes.d : 0;
    if (magia && bruto < recente * ECO) return;
    if (maiores.size > 300) maiores.clear();
    if (bruto >= recente) maiores.set(chave, { d: bruto, t });

    const gesto = actNow.get(p.id);
    const tecnica = !!gesto && t - gesto.start <= DURA_TECNICA && TECNICA.test(gesto.name);
    const forte = tecnica || (corpo ? GOLPE_CHEIO.test(lastAct.get(p.id) ?? "") || t < getRT(p).heavyUntil : big);
    alvo.playAnimation(`animation.fendas.clarao_${forte ? "forte" : "fraco"}`, { controller: "fendas_clarao", stopExpression: "query.any_animation_finished" });
    claraoTeste.pedidos.push({ alvo: alvo.id, forte });
    if (claraoTeste.pedidos.length > 40) claraoTeste.pedidos.shift();
  } catch {} // o alvo pode sumir no mesmo tick
}
