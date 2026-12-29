// ======================= ALVO QUE CEDE (0.16.1, peça E) =======================
// O corpo do inimigo entorta para longe do golpe e volta com peso. O script só escolhe o lado e a força e toca
// o clipe da criatura (scripts/gen_cede.py, um jogo por geometria) no mesmo controlador das reações antigas.
// O clipe soma por cima do ataque e do preparo. Só visual: nada de dano, empurrão, postura ou IA passa por aqui.
import { Entity, EntityDamageCause, Player, Vector3, world } from "@minecraft/server";
import { basisFromYaw, danoDoMod, now } from "../core/util";
import { actNow, lastAct } from "./anim";
import { BLADE } from "./blade_paths";
import { IMPACTO } from "./golpes";
import { getRT } from "./state";

export const CEDE = { ligado: true };

export type Lado = "esq" | "dir" | "frente" | "tras" | "cima";
/** para o teste: os últimos corpos que cederam */
export const cedeTeste = { pedidos: [] as { alvo: string; lado: Lado; forte: boolean; chefe: boolean; clipe: string }[] };

/** monstros do Minecraft com clipe próprio: a mesma lista de VANILLA em scripts/gen_cede.py (o gerador confere) */
const DO_JOGO = new Set(
  "zombie husk drowned skeleton wither_skeleton stray bogged spider cave_spider creeper enderman endermite phantom witch pillager vindicator evocation_illager piglin piglin_brute zombie_pigman".split(" ")
);
/** golpe final, pesado, carregado e técnicas: as mesmas regras do clarão (clarao.ts) */
const GOLPE_CHEIO = /_(fin|heavy|charged)$/;
const TECNICA = /^arte_|_arte\d?$|^(gs_eclipse|gs_tumulo|gl_pistao|h_nevasca|hx_revoada|sp_dragao|s_rosa|ss_partido|g_tocata|t_abismo|couraca_investida|canhao_disparo)$/;
const DURA_TECNICA = 60;
/** quanto tempo depois do gesto a lâmina ainda diz de onde veio o golpe */
const DURA_GOLPE = 30;
/** quanto o sentido do corte pesa contra a posição de quem bate */
const PESO_DO_CORTE = 1.6;

/** pulsos de dano contínuo (`miudo`): só dá para saber enquanto o dano é aplicado */
const pulsos = new Map<string, number>();

/** por onde a ponta vai no instante do impacto, em (direita, cima, frente) de quem bate */
function corte(act: string): number[] | undefined {
  const lamina = BLADE[act];
  const t = IMPACTO[act];
  if (!lamina || t === undefined || lamina.length < 2) return;
  const k = Math.max(1, Math.min(lamina.length - 1, t));
  return [3, 4, 5].map((i) => lamina[k][i] - lamina[k - 1][i]);
}

/** de onde o golpe vem, visto pelo alvo. `act` é o gesto de corpo a corpo, se houver */
export function ladoDoGolpe(alvoPos: Vector3, alvoYaw: number, quemPos: Vector3, quemYaw: number, act?: string): Lado {
  if (quemPos.y - alvoPos.y > 1.6) return "cima";
  // para onde o corpo é jogado: do atacante para o alvo, mais o sentido lateral do corte
  let x = alvoPos.x - quemPos.x;
  let z = alvoPos.z - quemPos.z;
  const l = Math.hypot(x, z) || 1;
  x /= l;
  z /= l;
  const c = act ? corte(act) : undefined;
  if (c) {
    const [r, u, f] = c;
    if (u < 0 && -u > Math.hypot(r, f)) return "cima";
    if (Math.abs(r) > 0.7 * Math.abs(f) && Math.abs(r) > 0.8 * Math.abs(u)) {
      const { right } = basisFromYaw(quemYaw);
      x += right.x * Math.sign(r) * PESO_DO_CORTE;
      z += right.z * Math.sign(r) * PESO_DO_CORTE;
    }
  }
  const { fwd, right } = basisFromYaw(alvoYaw);
  const frente = -(x * fwd.x + z * fwd.z);
  const direita = -(x * right.x + z * right.z);
  if (Math.abs(direita) > Math.abs(frente)) return direita > 0 ? "dir" : "esq";
  return frente >= 0 ? "frente" : "tras";
}

/** golpe final, pesado, carregado ou técnica: mesmas regras do clarão. `big` é o das reações */
export function golpeForte(p: Player, causa: EntityDamageCause, big: boolean): boolean {
  const gesto = actNow.get(p.id);
  if (gesto && now() - gesto.start <= DURA_TECNICA && TECNICA.test(gesto.name)) return true;
  return causa === EntityDamageCause.entityAttack ? GOLPE_CHEIO.test(lastAct.get(p.id) ?? "") || now() < getRT(p).heavyUntil : big;
}

const ehChefe = (e: Entity) => ["fendas_boss", "boss", "fendas_miniboss"].some((f) => e.matches({ families: [f] }));

/** tem clipe próprio: inimigo do Fendas (família monster) ou monstro do jogo da lista */
function temCede(e: Entity): boolean {
  const [ns, nome] = e.typeId.split(":");
  if (ns === "minecraft") return DO_JOGO.has(nome);
  return ns === "fendas" && e.matches({ families: ["monster"] });
}

/** um golpe do jogador acertou `alvo`. Devolve true quando cuida da reação no lugar do recuo antigo */
export function cede(p: Player, alvo: Entity, causa: EntityDamageCause, big: boolean): boolean {
  try {
    if (!CEDE.ligado || !alvo.isValid || !temCede(alvo)) return false;
    const chave = `${p.id}|${alvo.id}`;
    const t = now();
    const pulso = pulsos.get(chave);
    pulsos.delete(chave);
    const corpo = causa === EntityDamageCause.entityAttack;
    // dano contínuo, fogo, veneno e afins não são golpe: ninguém cede
    if (pulso !== undefined && t - pulso <= 1) return true;
    if (!corpo && causa !== EntityDamageCause.projectile && causa !== EntityDamageCause.magic) return true;

    const gesto = actNow.get(p.id);
    const desde = gesto ? t - gesto.start : Infinity;
    const forte = golpeForte(p, causa, big);
    const lado = ladoDoGolpe(alvo.location, alvo.getRotation().y, p.location, p.getRotation().y, corpo && desde <= DURA_GOLPE ? lastAct.get(p.id) : undefined);
    const clipe = `animation.fendas.cede.${alvo.typeId.replace(":", ".")}.${lado}_${forte ? "forte" : "leve"}`;
    alvo.playAnimation(clipe, { controller: "fendas_react", blendOutTime: 0.1, stopExpression: "query.any_animation_finished" });
    cedeTeste.pedidos.push({ alvo: alvo.id, lado, forte, chefe: ehChefe(alvo), clipe });
    if (cedeTeste.pedidos.length > 40) cedeTeste.pedidos.shift();
    return true;
  } catch {
    return true; // o alvo pode sumir no mesmo tick
  }
}

export function startCede() {
  world.beforeEvents.entityHurt.subscribe((ev) => {
    const src = ev.damageSource.damagingEntity;
    if (src && danoDoMod.agora && danoDoMod.miudo) pulsos.set(`${src.id}|${ev.hurtEntity.id}`, now());
    if (pulsos.size > 300) pulsos.clear();
  });
}
