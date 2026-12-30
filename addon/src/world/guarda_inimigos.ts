// ================ GUARDA DOS PROTETORES (0.16.10) ================
// Manto, casulo, porta e casco: erguem por uns 3 s quando há aliado perto ou quando o jogador atira ou conjura, com pausa
// entre uma guarda e outra. Golpe na guarda gasta a postura; quebrar a postura abre a guarda. O dano passa por um gancho só
// (hurtHooks), que vale para golpe, flecha, arma de fogo, magia e os pulsos de magia; o que já queima ou envenena o corpo passa.
import { Entity, EntityHurtBeforeEvent, Player, system, world } from "@minecraft/server";
import { addPostureExt, getMarks, hurtHooks } from "../combat/combat";
import { aoLancar } from "../combat/projectiles";
import { TIROS } from "../combat/tiro_dados";
import { danoDoMod, distXZ, living, log, msg, now, sound } from "../core/util";
import { estaConjurando } from "../magia/conjuracao";
import { acompanha, desenha } from "./familias";
import { DISSIDENTES } from "./dissidentes_dados";

export const GUARDA_INI = {
  entra: 8,
  fica: 60,
  sai: 8,
  /** depois de abrir, só ergue de novo passado isto */
  pausa: 100,
  aliado: 8,
  alcance: 14,
  /** cosseno do meio ângulo protegido na frente (uns 75 graus para cada lado) */
  frente: 0.25,
  /** graus que ele gira atrás de quem ameaça, por passo da IA (4 ticks): correndo em volta se chega às costas */
  virar: 9,
  /** postura que cada golpe segurado gasta, além da do próprio golpe */
  postura: 18,
  /** meia largura do que protege quem está atrás */
  largura: 1.1,
  /** parte que passa pela casca do casulo */
  casulo: 0.1,
};

interface Guarda {
  e: Entity;
  /** a guarda barra entre `de` e `ate`, mesmo que a IA pare: nunca fica fechada para sempre */
  de: number;
  ate: number;
  fim: number;
  livre: number;
  /** para onde o escudo aponta, em graus */
  guinada: number;
  segurou: number;
  som: number;
  /** o sinal de guarda quebrada já saiu */
  rachou?: boolean;
}
const guardas = new Map<string, Guarda>();
/** jogador -> até quando conta como quem está atirando */
const atirou = new Map<string, number>();

const dadosDe = (e: Entity) => DISSIDENTES[e.typeId.slice(7)]?.guarda;
const quebrada = (e: Entity) => now() < getMarks(e).stunUntil;
export const fechada = (e: Entity) => {
  const g = guardas.get(e.id);
  return !!g && now() >= g.de && now() < g.ate && !quebrada(e);
};
const guinadaPara = (e: Entity, q: Entity) => (Math.atan2(-(q.location.x - e.location.x), q.location.z - e.location.z) * 180) / Math.PI;
const frenteDe = (graus: number) => ({ x: -Math.sin((graus * Math.PI) / 180), z: Math.cos((graus * Math.PI) / 180) });
const atirando = (p: Entity) => p.typeId === "minecraft:player" && (estaConjurando(p as Player) || now() < (atirou.get(p.id) ?? 0));
function aliadoPerto(e: Entity) {
  return e.dimension.getEntities({ tags: ["fendas_mob"], location: e.location, maxDistance: GUARDA_INI.aliado }).some((o) => o.id !== e.id && living(o));
}
function acao(e: Entity, v: number) {
  try {
    e.setProperty("fendas:acao", v);
  } catch (err) {
    log("guarda: fendas:acao", String(err));
  }
}
function vira(e: Entity, graus: number) {
  try {
    e.setRotation({ x: 0, y: graus });
  } catch (err) {
    log("guarda: virar falhou", String(err));
  }
}

function ergue(e: Entity, alvo: Entity) {
  const t = now();
  const g: Guarda = { e, de: t + GUARDA_INI.entra / 2, ate: t + GUARDA_INI.entra + GUARDA_INI.fica, fim: t + GUARDA_INI.entra + GUARDA_INI.fica + GUARDA_INI.sai, livre: 0, guinada: guinadaPara(e, alvo), segurou: 0, som: 0 };
  g.livre = g.fim + GUARDA_INI.pausa;
  guardas.set(e.id, g);
  acao(e, 11);
  vira(e, g.guinada);
  e.addEffect("slowness", GUARDA_INI.entra + 4, { amplifier: 9, showParticles: false });
  sound(e.dimension, "item.shield.block", e.location, 0.8, 0.6);
}

/** quer erguer agora? Só com alguém por perto para proteger ou um tiro/magia vindo */
export function tentaGuarda(e: Entity, alvo: Entity): boolean {
  if (!dadosDe(e) || quebrada(e) || alvo.typeId !== "minecraft:player") return false;
  if (now() < (guardas.get(e.id)?.livre ?? 0) || distXZ(e.location, alvo.location) > GUARDA_INI.alcance) return false;
  if (!atirando(alvo) && !aliadoPerto(e)) return false;
  ergue(e, alvo);
  return true;
}

/** cada protetor segura do seu jeito (desenhos fm_ de scripts/gen_vfx.py) */
const SINAL = { desbotado_manto: "fm_g_manto", quebra_jura_casulo: "fm_g_petala", procissao_carregador: "fm_g_gelo", mare_casco: "fm_g_craca" } as const;
/** a guarda rachou: o escudo partido fica sobre a cabeça enquanto ele está exposto */
function rachou(g: Guarda) {
  if (g.rachou) return;
  g.rachou = true;
  const e = g.e;
  const acima = () => ({ x: e.location.x, y: e.location.y + 2.85, z: e.location.z });
  const ticks = Math.min(120, getMarks(e).stunUntil - now());
  const a = desenha(e, "fm_quebrada", acima(), { dir: frenteDe3(g.guinada), ticks, aviso: true });
  acompanha(a, () => (living(e) && quebrada(e) ? acima() : undefined));
  sound(e.dimension, "random.break", e.location, 1, 0.6);
}
const frenteDe3 = (graus: number) => ({ ...frenteDe(graus), y: 0 });

/** um passo da IA com a guarda no ar; "quebrada" = a postura caiu e ele fica exposto */
export function passoGuarda(e: Entity, alvo: Entity | undefined): "guarda" | "fim" | "quebrada" {
  const g = guardas.get(e.id);
  if (!g) return "fim";
  const t = now();
  if (quebrada(e)) {
    g.ate = 0;
    g.livre = getMarks(e).stunUntil + GUARDA_INI.pausa;
    rachou(g);
    return "quebrada";
  }
  if (t >= g.fim) return "fim";
  if (t >= g.ate) {
    acao(e, 13);
    return "guarda";
  }
  if (t >= g.de + GUARDA_INI.entra / 2) acao(e, 12);
  if (alvo && !dadosDe(e)?.volta) {
    const falta = ((((guinadaPara(e, alvo) - g.guinada) % 360) + 540) % 360) - 180;
    g.guinada += Math.max(-GUARDA_INI.virar, Math.min(GUARDA_INI.virar, falta));
  }
  vira(e, g.guinada);
  e.addEffect("slowness", 8, { amplifier: 9, showParticles: false });
  return "guarda";
}

/** a IA largou o golpe (medo, miragem): a guarda cai junto */
export function baixaGuarda(e: Entity) {
  const g = guardas.get(e.id);
  if (g) g.ate = g.fim = 0;
}
export function esqueceGuarda(id: string) {
  guardas.delete(id);
}

/** `q` está na frente do escudo deste protetor */
function naFrente(g: Guarda, x: number, z: number) {
  const dx = x - g.e.location.x, dz = z - g.e.location.z, l = Math.hypot(dx, dz);
  if (l < 0.05) return true;
  const f = frenteDe(g.guinada);
  return (dx * f.x + dz * f.z) / l >= GUARDA_INI.frente;
}
/** o escudo de `g` está no caminho de `de` até `ate` */
function noCaminho(g: Guarda, de: Entity, ate: Entity) {
  const A = de.location, B = ate.location, G = g.e.location;
  const x = B.x - A.x, z = B.z - A.z, l2 = x * x + z * z;
  if (l2 < 0.25) return false;
  const u = ((G.x - A.x) * x + (G.z - A.z) * z) / l2;
  if (u <= 0.05 || u >= 0.98 || Math.abs(G.y - B.y) > 2.5) return false;
  if (Math.hypot(A.x + x * u - G.x, A.z + z * u - G.z) > GUARDA_INI.largura) return false;
  return naFrente(g, A.x, A.z) && !naFrente(g, B.x, B.z);
}

function segura(g: Guarda, ev: EntityHurtBeforeEvent, fonte: Entity, miudo: boolean) {
  const casulo = !!dadosDe(g.e)?.volta;
  if (casulo) ev.damage *= GUARDA_INI.casulo;
  else ev.cancel = true;
  g.segurou++;
  const e = g.e;
  system.run(() => {
    if (!living(e)) return;
    addPostureExt(e, miudo ? 3 : GUARDA_INI.postura);
    const t = now();
    if (t < g.som) return;
    g.som = t + (miudo ? 10 : 3);
    let f = frenteDe3(g.guinada);
    // o casulo fechado segura de todo lado: o sinal sai virado para quem bateu
    if (casulo && fonte.isValid) {
      const x = fonte.location.x - e.location.x, z = fonte.location.z - e.location.z, l = Math.hypot(x, z) || 1;
      f = { x: x / l, z: z / l, y: 0 };
    }
    const c = { x: e.location.x + f.x * 0.7, y: e.location.y + 1.2, z: e.location.z + f.z * 0.7 };
    const sinal = SINAL[e.typeId.slice(7) as keyof typeof SINAL];
    if (sinal) desenha(e, sinal, c, { dir: f });
    sound(e.dimension, casulo ? "dig.stone" : "item.shield.block", c, 1, casulo ? 0.6 : 0.9);
    if (fonte.typeId === "minecraft:player" && fonte.isValid && t >= (avisado.get(fonte.id) ?? 0)) {
      avisado.set(fonte.id, t + 200);
      msg(fonte as Player, casulo ? "§7A casca segurou. Espere ele se abrir ou quebre a postura." : "§7A guarda segurou. Dê a volta ou quebre a postura.");
    }
  });
}
const avisado = new Map<string, number>();

/** o que já está no corpo (queimando, envenenado) não vem de um lado */
const DO_CORPO = new Set(["override", "selfDestruct", "void", "fire", "fireTick", "wither", "starve", "drowning", "fall", "suffocation"]);

function aoFerir(ev: EntityHurtBeforeEvent) {
  if (!guardas.size) return;
  const alvo = ev.hurtEntity;
  const causa = ev.damageSource.cause as string;
  if (alvo.typeId === "minecraft:player" || DO_CORPO.has(causa)) return;
  const fonte = ev.damageSource.damagingEntity ?? ev.damageSource.damagingProjectile;
  if (!fonte?.isValid || fonte.hasTag("fendas_mob") || !alvo.hasTag("fendas_mob")) return;
  const miudo = !!danoDoMod.agora && !!danoDoMod.miudo;
  const g = guardas.get(alvo.id);
  if (g && fechada(alvo) && (dadosDe(alvo)?.volta || naFrente(g, fonte.location.x, fonte.location.z))) return segura(g, ev, fonte, miudo);
  // golpe de arma de perto não atravessa o protetor; tiro, magia e técnica de longe, sim
  const perto = causa === "entityAttack" && !danoDoMod.tiro && !ev.damageSource.damagingProjectile && distXZ(fonte.location, alvo.location) <= 4.5;
  if (perto) return;
  for (const [id, o] of guardas) {
    if (id === alvo.id || !living(o.e) || o.e.dimension.id !== alvo.dimension.id || !dadosDe(o.e)?.atras || !fechada(o.e)) continue;
    if (noCaminho(o, fonte, alvo)) return segura(o, ev, fonte, miudo);
  }
}

/** marca o jogador como quem está atirando se há protetor por perto para ligar para isso */
function tiroDe(p: Entity, ticks = 50) {
  if (p.typeId === "minecraft:player") atirou.set(p.id, now() + ticks);
}
const ARMA_DE_TIRO = /bow$|crossbow|trident|snowball|egg$/;

export const guardaInimigoTeste = {
  estado: (e: Entity) => guardas.get(e.id),
  ergue,
  atirou: tiroDe,
  atirando,
};

export function startGuardaInimigos() {
  hurtHooks.push((ev) => {
    // quem leva um tiro ou magia de um jogador já sabe que ele está atirando, mesmo que o golpe passe
    const f = ev.damageSource.damagingEntity;
    if (f?.typeId === "minecraft:player" && ev.hurtEntity.hasTag("fendas_mob") && (danoDoMod.tiro || ev.damageSource.damagingProjectile || (ev.damageSource.cause as string) === "magic")) tiroDe(f);
    aoFerir(ev);
  });
  world.afterEvents.itemStartUse.subscribe((ev) => {
    if (ARMA_DE_TIRO.test(ev.itemStack.typeId) || ev.itemStack.typeId in TIROS) tiroDe(ev.source);
  });
  world.afterEvents.itemUse.subscribe((ev) => {
    if (ev.itemStack.typeId in TIROS) tiroDe(ev.source);
  });
  aoLancar.push((p) => {
    if (p.hits === "inimigos" && p.owner) tiroDe(p.owner);
  });
  system.runInterval(() => {
    for (const [id, g] of guardas) if (!living(g.e)) guardas.delete(id);
    if (atirou.size > 20) for (const [id, t] of atirou) if (t < now()) atirou.delete(id);
  }, 100);
}
