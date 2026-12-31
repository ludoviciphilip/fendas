/** Bênçãos para o grupo (milagres, FÉ) e maldições nos inimigos (encantamentos, INT+FÉ). */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, Ability, afterSpell, eyeRay } from "../classes/abilities";
import { depoisDasBarreiras, hurtHooks } from "../combat/combat";
import { BENCAO, acende, camada, lampejo } from "../core/camadas";
import { VFX_DURA } from "../core/vfx_dados";
import { cura } from "../core/cura";
import { flash } from "../core/light";
import { estadoHud } from "../ui/estado_hud";
import { vfx, type Vfx } from "../core/vfx";
import { danoDe, causaDe, COL, RGBA, alive, dealDamage, enemiesNear, fx, living, log, msg, norm, now, playersNear, sound, sub, up, vidaNoGolpe } from "../core/util";
import { duraPraga, herdaPraga, novaPraga } from "./passivas";
import { defineConjuracao } from "./conjuracao";
import { forte } from "./estados";
import { projetil } from "./formas";
import { freios } from "./freios";
import { herdeiro } from "./herdeiro";
import { estica, junto, porte, rumoDe, tira, viajante } from "./vfx_segue";
import { dura } from "./favores";
/** a duração com a lua, quando há quem lançou */
const luaDura = (dono: Player | undefined, id: string, ticks: number) => (dono?.isValid ? dura(dono, id, ticks) : ticks);

const def = (a: Ability) => ABILITIES.set(a.id, a);
const ALVORADA: RGBA = [1, 0.72, 0.45, 0.95];
const AMPARO: RGBA = [0.95, 0.93, 0.8, 0.9];
const VIGILIA: RGBA = [1, 0.95, 0.6, 1];
const PESO: RGBA = [0.3, 0.22, 0.42, 0.95];
const MUDEZ: RGBA = [0.62, 0.55, 0.72, 0.9];
const ELO: RGBA = [0.7, 0.15, 0.35, 0.95];

// ======================= BÊNÇÃOS =======================
export type Bencao = "forca" | "amparo" | "vigilia";
const BENCAOS: Record<Bencao, { nome: string; curto: string; dura: number; cor: RGBA; bit: number; aviso: string }> = {
  forca: { nome: "Bênção da Força", curto: "§6Força", dura: 1200, cor: ALVORADA, bit: 1, aviso: "seus golpes ferem mais por 1 minuto" },
  amparo: { nome: "Bênção do Amparo", curto: "§fAmparo", dura: 1200, cor: AMPARO, bit: 2, aviso: "você sofre menos dano por 1 minuto" },
  vigilia: { nome: "Bênção da Vigília", curto: "§eVigília", dura: 6000, cor: VIGILIA, bit: 4, aviso: "a próxima queda será segurada, por 5 minutos" },
};
const QUAIS = Object.keys(BENCAOS) as Bencao[];
export const MAX_BENCAOS = 2;
export const FORCA_MULT = 1.15;
export const AMPARO_MULT = 0.8;
export const VIGILIA_VIDA = 0.3;
export const ALCANCE_GRUPO = 12;
/** descanso de quem foi salvo pela Vigília, em tempo real: sair e voltar não zera */
export const VIGILIA_DESCANSO = 600_000;
const CHAVE_DESCANSO = "fendas:vigilia";
/** por jogador, na ordem em que chegaram: a mais antiga sai quando entra uma terceira */
const bencaos = new Map<string, Map<Bencao, number>>();
/** logo depois de salvo: o mesmo golpe múltiplo não pode matar em seguida */
const poupado = new Map<string, number>();

export function temBencao(p: Entity, b: Bencao): boolean {
  return now() < (bencaos.get(p.id)?.get(b) ?? 0);
}

/** o que o jogador mostrava da última vez: serve para avisar o que acabou */
const mostradas = new Map<string, number>();
const bitsDe = (p: Player) => QUAIS.reduce((s, b) => s | (temBencao(p, b) ? BENCAOS[b].bit : 0), 0);
/** liga no corpo as bênçãos em vigor e avisa as que terminaram */
function marca(p: Player) {
  const bits = bitsDe(p);
  const antes = mostradas.get(p.id) ?? 0;
  if (bits) mostradas.set(p.id, bits);
  else mostradas.delete(p.id);
  camada(p, BENCAO, bits);
  const fim = QUAIS.filter((b) => antes & ~bits & BENCAOS[b].bit);
  if (fim.length && living(p)) p.onScreenDisplay.setActionBar(`§7${fim.map((b) => `A ${BENCAOS[b].nome}`).join(" e ")} ${fim.length > 1 ? "acabaram" : "acabou"}.`);
}
/** linha da HUD: quem está em 1ª pessoa sabe o que carrega sem nada na frente dos olhos */
estadoHud.push((p) =>
  QUAIS.filter((b) => temBencao(p, b))
    .map((b) => `§l✦§r${BENCAOS[b].curto} §7${Math.ceil((bencaos.get(p.id)!.get(b)! - now()) / 20)}s `)
    .join(""),
);

export function abencoa(p: Player, b: Bencao, tempo = BENCAOS[b].dura): boolean {
  if (b === "vigilia" && Date.now() < Number(p.getDynamicProperty(CHAVE_DESCANSO) ?? 0)) return false;
  let m = bencaos.get(p.id);
  if (!m) bencaos.set(p.id, (m = new Map()));
  for (const [k, ate] of m) if (now() >= ate) m.delete(k);
  m.delete(b);
  if (m.size >= MAX_BENCAOS) {
    const velha = m.keys().next().value!;
    m.delete(velha);
    msg(p, `§7A ${BENCAOS[velha].nome} deu lugar a outra.`);
  }
  m.set(b, now() + tempo);
  // quem deu lugar a outra já foi avisado: não anunciar também como terminada
  mostradas.set(p.id, bitsDe(p));
  camada(p, BENCAO, bitsDe(p));
  return true;
}

function concede(p: Player, b: Bencao): boolean {
  const dim = p.dimension;
  const { cor, nome, aviso } = BENCAOS[b];
  const grupo = playersNear(dim, p.location, ALCANCE_GRUPO).filter((q) => living(q));
  let n = 0;
  for (const q of grupo) {
    if (!abencoa(q, b, dura(p, `bencao_${b}`, BENCAOS[b].dura))) continue;
    n++;
    if (b === "forca") acende(q, "forca", VFX_DURA.mg_forca);
    else if (b === "amparo") acende(q, "amparo", VFX_DURA.mg_amparo);
    else acende(q, "asas", VFX_DURA.mg_asas);
    lampejo(q, BENCAOS[b].bit, 16);
    system.runTimeout(() => {
      if (!q.isValid) return;
      fx(q.dimension, "fendas:mote", up(q.location, 2.2), { color: cor, count: 12, speed: 0.9, size: 0.1 });
      fx(q.dimension, "fendas:burst", up(q.location, 1.1), { color: cor, count: 16, speed: 2.5, size: 0.09 });
      flash(q.dimension, up(q.location, 1.5), 13, 5);
    }, 7);
    if (q.id !== p.id) msg(q, `§6${p.name} lhe deu a ${nome}.`);
    q.onScreenDisplay.setActionBar(`§6${nome}: §f${aviso}.`);
  }
  if (!n) {
    msg(p, "§7Ninguém por perto pode receber esta bênção agora.");
    return false;
  }
  msg(p, `§6${nome} §7concedida.`);
  sound(dim, "block.bell.hit", p.location, 0.8, b === "forca" ? 0.9 : b === "amparo" ? 0.7 : 1.3);
  sound(dim, "beacon.power", p.location, 0.5, 1.5);
  afterSpell(p);
  return true;
}

defineConjuracao("bencao_forca", { tempo: 14, gesto: "cast_raise", cor: ALVORADA, som: "beacon.activate", tom: 1 });
def({
  id: "bencao_forca",
  name: "Bênção da Força",
  desc: "Você e os amigos por perto ferem 15% mais por 1 minuto. Cada pessoa carrega no máximo duas bênçãos.",
  mp: 30,
  cd: 600,
  cast: (p) => concede(p, "forca"),
});
defineConjuracao("bencao_amparo", { tempo: 14, gesto: "cast_raise", cor: AMPARO, som: "beacon.activate", tom: 0.8 });
def({
  id: "bencao_amparo",
  name: "Bênção do Amparo",
  desc: "Você e os amigos por perto sofrem 20% menos dano por 1 minuto. Cada pessoa carrega no máximo duas bênçãos.",
  mp: 32,
  cd: 600,
  cast: (p) => concede(p, "amparo"),
});
defineConjuracao("bencao_vigilia", { tempo: 24, gesto: "cast_raise", cor: VIGILIA, som: "beacon.activate", tom: 1.4, interrompe: true });
def({
  id: "bencao_vigilia",
  name: "Bênção da Vigília",
  desc: "Por 5 minutos, o próximo golpe que mataria você ou um amigo por perto é segurado, deixando 30% da vida. Quem foi salvo só pode receber outra depois de 10 minutos.",
  mp: 55,
  cd: 6000,
  cast: (p) => concede(p, "vigilia"),
});

function salva(p: Player) {
  if (!p.isValid) return;
  const h = p.getComponent("minecraft:health");
  if (h) cura(p, Math.max(0, h.effectiveMax * VIGILIA_VIDA - h.currentValue));
  p.setDynamicProperty(CHAVE_DESCANSO, Date.now() + VIGILIA_DESCANSO);
  const dim = p.dimension;
  lampejo(p, BENCAOS.vigilia.bit, 30);
  marca(p);
  p.onScreenDisplay.setActionBar("§6A Vigília segurou a sua queda.");
  // presas ao corpo; com a auréola (atrás da cabeça) as asas saem em tamanho cheio
  acende(p, "asas", VFX_DURA.mg_asas);
  acende(p, "halo", VFX_DURA.mg_asas);
  vfx(dim, "mg_penas", p.location, p.getViewDirection());
  flash(dim, up(p.location, 1), 15, 10);
  sound(dim, "random.totem", p.location, 0.6, 1.3);
  msg(p, "§6A Vigília segurou a sua queda.");
}

// ======================= MALDIÇÕES =======================
export type Maldicao = "peso" | "silencio";
export const MALDICAO_DURA: Record<Maldicao, number> = { peso: 200, silencio: 160 };
export const ELO_DURA = 200;
export const ELO_PARTE = 0.4;
export const ELO_ALCANCE = 8;
/** o jogo descarta golpes muito próximos: o elo junta o dano e entrega em parcelas */
const ELO_CADA = 12;
const malditos = new Map<string, { e: Entity; ate: Partial<Record<Maldicao, number>>; dono?: Player; pulos?: number }>();
const elos = new Map<string, { a: Entity; b: Entity; dono: Player; ate: number; junto: number }>();

export function sofre(e: Entity, m: Maldicao): boolean {
  return now() < (malditos.get(e.id)?.ate[m] ?? 0);
}
export function amaldicoa(e: Entity, m: Maldicao, dono?: Player, resta?: number) {
  if (!living(e) || e.typeId === "minecraft:player") return;
  let x = malditos.get(e.id);
  if (!x) malditos.set(e.id, (x = { e, ate: {} }));
  const dura = resta ?? duraPraga(dono, luaDura(dono, `maldicao_${m}`, MALDICAO_DURA[m]));
  x.ate[m] = now() + dura;
  if (dono) x.dono = dono;
  if (m === "peso") e.addEffect("slowness", dura, { amplifier: forte(e) ? 0 : 2, showParticles: false });
}
freios.calado = (e) => (sofre(e, "silencio") ? (forte(e) ? "lento" : "mudo") : undefined);
freios.pesado = (e) => sofre(e, "peso") && !forte(e);

/** a maldição viaja em forma própria; só pega quando encosta */
function lanca(p: Player, cor: RGBA, qual: Vfx, aoTocar: (alvo: Entity) => void): boolean {
  const dim = p.dimension;
  let tiro: ((q: Vector3) => void) | undefined;
  const ok = projetil(p, { dominio: "sombra", dano: 0, aoTocar }, {
    vel: 1.3,
    vida: 16,
    raio: 0.8,
    rastro: (q, dir) => {
      (tiro ??= viajante(dim, qual, q, dir))(q);
      fx(dim, "fendas:mote", q, { color: cor, count: 1, speed: 0.2, size: 0.07 });
    },
    fim: (q) => fx(dim, "fendas:burst", q, { color: cor, count: 8, speed: 2, size: 0.08 }),
  });
  if (!ok) return false;
  sound(dim, "mob.evocation_illager.cast_spell", p.location, 0.4, 0.6);
  afterSpell(p);
  return true;
}

defineConjuracao("maldicao_peso", { tempo: 9, gesto: "cast_forward", cor: PESO, som: "mob.elderguardian.curse", tom: 1.1 });
def({
  id: "maldicao_peso",
  name: "Maldição do Peso",
  desc: "Por 10 segundos o alvo arrasta o próprio corpo: anda devagar, mal salta e investe curto. Nos chefes pesa pouco.",
  mp: 18,
  cd: 160,
  cast: (p) =>
    lanca(p, PESO, "mg_praga_peso", (e) => {
      amaldicoa(e, "peso", p);
      junto(e, "mg_bigorna", 0, { tam: porte(e) });
      sound(e.dimension, "random.anvil_land", e.location, 0.3, 0.5);
    }),
});
defineConjuracao("maldicao_silencio", { tempo: 11, gesto: "cast_forward", cor: MUDEZ, som: "block.bell.hit", tom: 0.5 });
def({
  id: "maldicao_silencio",
  name: "Maldição do Silêncio",
  desc: "Por 8 segundos um inimigo comum esquece os golpes especiais. Os mais fortes apenas demoram mais entre um golpe e outro, e há chefes que nem isso.",
  mp: 26,
  cd: 240,
  cast: (p) =>
    lanca(p, MUDEZ, "mg_praga_silencio", (e) => {
      amaldicoa(e, "silencio", p);
      // acima da cabeça, para não esconder o rosto
      junto(e, "mg_selo", e.getHeadLocation().y - e.location.y + 0.8);
      sound(e.dimension, "beacon.deactivate", e.location, 0.7, 0.6);
    }),
});

/** a corrente desenhada entre os dois, do peito de um ao do outro */
function corrente(a: Entity, x: { b: Entity }) {
  const meio = (e: Entity) => ({ x: e.location.x, y: e.location.y + porte(e), z: e.location.z });
  const c = vfx(a.dimension, "mg_corrente", meio(a), rumoDe(a.location, x.b.location));
  const aperta = () => {
    if (elos.get(a.id) !== x || !a.isValid || !x.b.isValid) return false;
    estica(c, meio(a), meio(x.b));
    return true;
  };
  aperta();
  const id = system.runInterval(() => {
    if (c?.isValid && aperta()) return;
    system.clearRun(id);
    tira(c);
  }, 2);
}
export function liga(dono: Player, a: Entity, b: Entity) {
  if (!living(a) || !living(b) || a.id === b.id) return;
  const x = { a, b, dono, ate: now() + duraPraga(dono, luaDura(dono, "maldicao_elo", ELO_DURA)), junto: 0 };
  elos.set(a.id, x);
  corrente(a, x);
  sound(a.dimension, "random.anvil_use", a.location, 0.2, 0.6);
}
const par = (a: Entity) =>
  enemiesNear(a.dimension, a.location, ELO_ALCANCE)
    .filter((e) => e.id !== a.id && living(e))
    .sort((x, y) => Math.hypot(x.location.x - a.location.x, x.location.z - a.location.z) - Math.hypot(y.location.x - a.location.x, y.location.z - a.location.z))[0];

defineConjuracao("maldicao_elo", { tempo: 12, gesto: "cast_forward", cor: ELO, som: "mob.evocation_illager.prepare_wololo", tom: 0.7 });
def({
  id: "maldicao_elo",
  name: "Maldição do Elo",
  desc: "Prende o alvo ao inimigo mais próximo por 10 segundos: parte do dano que o primeiro sofre fere também o segundo. Chefes recebem menos.",
  mp: 28,
  cd: 240,
  cast: (p) => {
    const alvo = eyeRay(p, 18);
    if (!alvo || !par(alvo)) {
      msg(p, alvo ? "§7Não há outro inimigo perto para prender a este." : "§7Nenhum alvo à vista.");
      return false;
    }
    return lanca(p, ELO, "mg_praga_elo", (e) => {
      const outro = par(e);
      if (outro) liga(p, e, outro);
    });
  },
});

// ======================= GANCHOS =======================
const LIVRE_DE_BENCAO = new Set(["override", "void", "selfDestruct"]);
function aoFerir(ev: Parameters<(typeof hurtHooks)[number]>[0]) {
  const alvo = ev.hurtEntity;
  const causa = ev.damageSource.cause as string;
  const a = ev.damageSource.damagingEntity;
  if (a?.typeId === "minecraft:player" && alvo.typeId !== "minecraft:player" && temBencao(a, "forca") && !LIVRE_DE_BENCAO.has(causa)) {
    ev.damage *= FORCA_MULT;
    system.run(() => lampejo(a as Player, BENCAOS.forca.bit));
  }
  if (alvo.typeId !== "minecraft:player" || LIVRE_DE_BENCAO.has(causa)) return;
  if (now() < (poupado.get(alvo.id) ?? 0)) {
    ev.cancel = true;
    return;
  }
  if (temBencao(alvo, "amparo")) {
    ev.damage *= AMPARO_MULT;
    system.run(() => lampejo(alvo as Player, BENCAOS.amparo.bit));
  }
}
/** roda depois das barreiras: a Vigília não se gasta num golpe que o escudo segura */
function aoCair(ev: Parameters<(typeof hurtHooks)[number]>[0]) {
  const alvo = ev.hurtEntity;
  if (alvo.typeId !== "minecraft:player" || LIVRE_DE_BENCAO.has(ev.damageSource.cause as string) || !temBencao(alvo, "vigilia")) return;
  const h = alvo.getComponent("minecraft:health");
  if (!h || ev.damage < vidaNoGolpe(alvo)) return;
  ev.cancel = true;
  bencaos.get(alvo.id)!.delete("vigilia");
  poupado.set(alvo.id, now() + 20);
  system.run(() => salva(alvo as Player));
}

function passaAdiante(dono: Player, morto: Entity, ate: Partial<Record<Maldicao, number>>, pulos = 0) {
  try {
    const m = (Object.keys(ate) as Maldicao[]).filter((k) => now() < ate[k]!);
    if (!m.length) return;
    const doConjunto = herdeiro.f?.(dono, morto.id, morto.location);
    const o = doConjunto ?? herdaPraga(dono, morto.id, morto.location, pulos, (x) => !malditos.has(x.id));
    if (!o) return;
    for (const k of m) amaldicoa(o, k, dono, doConjunto ? undefined : ate[k]! - now());
    const x = malditos.get(o.id);
    if (x) x.pulos = pulos + 1;
  } catch (e) {
    log("maldição não passou adiante", String(e));
  }
}

function esquece(id: string) {
  malditos.delete(id);
  elos.delete(id);
  for (const [k, x] of elos) if (x.b.id === id) elos.delete(k);
}

function passoElos() {
  for (const [id, x] of elos) {
    if (!alive(x.a) || !alive(x.b) || !living(x.b)) {
      elos.delete(id);
      continue;
    }
    if (x.junto > 0) {
      const parte = x.junto;
      x.junto = 0;
      // "override": o valor já passou pelas contas do primeiro alvo, e não volta a alimentar um elo
      dealDamage(x.b, parte, x.dono.isValid ? x.dono : undefined, "override");
      vfx(x.b.dimension, "mg_estala", up(x.b.location, porte(x.b)), rumoDe(x.b.location, x.a.location));
    }
    // o último golpe ainda é entregue antes de o elo acabar
    if (now() >= x.ate || !living(x.a)) elos.delete(id);
  }
}

function passoMarcas() {
  let desenhos = 16;
  for (const [id, x] of malditos) {
    if (!alive(x.e) || !living(x.e) || Object.values(x.ate).every((t) => now() >= t!)) {
      malditos.delete(id);
      continue;
    }
    if (desenhos-- <= 0) continue;
    if (sofre(x.e, "peso")) junto(x.e, "mg_grilhao", 0, { tam: porte(x.e), enquanto: () => sofre(x.e, "peso") });
    if (sofre(x.e, "silencio")) junto(x.e, "mg_selo_marca", x.e.getHeadLocation().y - x.e.location.y + 0.7, { enquanto: () => sofre(x.e, "silencio") });
  }
  for (const [id, m] of bencaos) {
    for (const [b, ate] of m) if (now() >= ate) m.delete(b);
    if (!m.size) bencaos.delete(id);
  }
}

/** salto cortado: a API não deixa impedir o pulo, só puxar de volta quem já saiu do chão */
function seguraSaltos() {
  for (const x of malditos.values()) {
    if (!alive(x.e) || !sofre(x.e, "peso") || forte(x.e)) continue;
    const v = x.e.getVelocity();
    if (v.y > 0.25) x.e.applyImpulse({ x: -v.x * 0.5, y: -v.y * 0.7, z: -v.z * 0.5 });
  }
}

const seguro = (nome: string, f: () => void) => () => {
  try {
    f();
  } catch (e) {
    log(nome, String(e));
  }
};
function inicia() {
  // depois dos demais ganchos: a Vigília precisa ver o dano já com as outras reduções
  hurtHooks.push((ev) => {
    try {
      aoFerir(ev);
    } catch (e) {
      log("bênção falhou", String(e));
    }
  });
  depoisDasBarreiras.push((ev) => {
    try {
      aoCair(ev);
    } catch (e) {
      log("vigília falhou", String(e));
    }
  });
  system.runInterval(seguro("elo falhou", passoElos), ELO_CADA);
  system.runInterval(seguro("marcas falharam", passoMarcas), 20);
  system.runInterval(seguro("bênçãos no corpo falharam", () => world.getAllPlayers().forEach(marca)), 5);
  system.runInterval(seguro("peso falhou", seguraSaltos), 2);
  world.afterEvents.entityHurt.subscribe((ev) => {
    const x = elos.get(ev.hurtEntity.id);
    if (!x || (causaDe(ev) as string) === "override" || now() >= x.ate) return;
    x.junto += danoDe(ev) * ELO_PARTE * (alive(x.b) && forte(x.b) ? 0.5 : 1);
  });
  world.afterEvents.entityDie.subscribe((ev) => {
    const id = ev.deadEntity.id;
    bencaos.delete(id);
    mostradas.delete(id);
    if (ev.deadEntity.typeId === "minecraft:player") camada(ev.deadEntity as Player, BENCAO, 0);
    const x = malditos.get(id);
    malditos.delete(id);
    if (x?.dono?.isValid) passaAdiante(x.dono, ev.deadEntity, x.ate, x.pulos);
    // o golpe que matou o primeiro alvo do elo ainda passa na próxima parcela
    for (const [k, x] of elos) if (x.b.id === id) elos.delete(k);
  });
  world.afterEvents.entityRemove.subscribe((ev) => esquece(ev.removedEntityId));
  world.beforeEvents.playerLeave.subscribe((ev) => {
    const id = ev.player.id;
    system.run(() => {
      bencaos.delete(id);
      mostradas.delete(id);
      poupado.delete(id);
    });
  });
}
world.afterEvents.worldLoad.subscribe(() => system.run(inicia));

export const bencaosTeste = { bencaos, malditos, elos, poupado, CHAVE_DESCANSO };
