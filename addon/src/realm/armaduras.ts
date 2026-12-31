/**
 * Armaduras (0.13.36): aparência livre, habilidade do conjunto completo e o ferreiro.
 * O visual é desenhado no jogador pelas propriedades fendas:arm_<peça> (scripts/gen_armaduras.py); a proteção vem do item vestido.
 * Habilidade: só com as quatro peças do mesmo conjunto VESTIDAS; a aparência escolhida não muda nada nela.
 */
import { aplicaCabelo, cabeloMenu, temCabelo } from "./cabelos";
import { aplicaCorpo } from "./corpos";
import { Entity, EntityDamageCause, EntityHurtBeforeEvent, EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import { semHabilidade, COL, alive, dealDamage, enemiesNear, fx, health, living, log, msg, now, playersNear, sound } from "../core/util";
import { addPostureExt, aoEsquivar, aoEsquivarBem, custoDaEsquiva, hurtHooks } from "../combat/combat";
import { getRT, maxMp } from "../combat/state";
import { aoCurar } from "../core/cura";
import { aoAtirar, ganhaBala, ritmoDaRecarga } from "../combat/distancia";
import { Janela } from "../ui/janela";
import { CONJUNTOS, MATERIAIS_CHEFE, Peca } from "./armaduras_dados";

export const PECAS: Peca[] = ["elmo", "peito", "calca", "bota"];
const SLOT: Record<Peca, EquipmentSlot> = { elmo: EquipmentSlot.Head, peito: EquipmentSlot.Chest, calca: EquipmentSlot.Legs, bota: EquipmentSlot.Feet };
const NOME_PECA: Record<Peca, string> = { elmo: "Elmo", peito: "Peitoral", calca: "Calças", bota: "Botas" };
const MC: Record<Peca, string> = { elmo: "helmet", peito: "chestplate", calca: "leggings", bota: "boots" };

/** item vestido -> conjunto */
const DE_ITEM = new Map<string, string>();
for (const [id, c] of Object.entries(CONJUNTOS)) for (const p of PECAS) DE_ITEM.set(itemDe(id, p), id);
export function itemDe(id: string, p: Peca): string {
  const mc = CONJUNTOS[id]?.mc;
  return mc ? `minecraft:${mc}_${MC[p]}` : `fendas:arm_${id}_${p}`;
}

export const HABILIDADE: Record<string, { nome: string; desc: string; lore: string }> = {
  rei_sitiado: { nome: "Cerco", desc: "Cada inimigo em volta aumenta o seu dano, até cinco deles.", lore: "O castelo caiu. A coroa não achou motivo para descer." },
  samurai_lua: { nome: "Maré de Lua", desc: "Esquivar na hora certa devolve mana e fortalece muito o próximo golpe.", lore: "Ele estudava as fases da lua. Ela, as dele." },
  rosa_negra: { nome: "Espinhos", desc: "Quem bate em você de perto sangra, e parte desse sangue vira vida sua.", lore: "Regada com o que houvesse por perto." },
  sol_morto: { nome: "Calor Guardado", desc: "Cada golpe sofrido acumula calor. O próximo golpe pesado solta tudo numa explosão.", lore: "Apagou-se há muito tempo. Ainda queima quem não acredita." },
  cacador: { nome: "Revoar", desc: "Depois de uma esquiva, o próximo tiro sai bem mais forte.", lore: "Uma asa só. A outra ficou com quem ele caçava." },
  catedral: { nome: "Coro", desc: "As curas que você recebe das próprias habilidades também alcançam os amigos próximos.", lore: "O último sino da catedral aprendeu a andar." },
  inverno: { nome: "Geada Viva", desc: "Quem luta colado em você vai ficando cada vez mais lento.", lore: "Não faz frio dentro dela. É dali que o frio sai." },
  colosso: { nome: "Raiz de Pedra", desc: "Você não é empurrado e sofre menos parado, mas a esquiva custa mais.", lore: "Montanhas também já foram gente teimosa." },
  dragao: { nome: "Última Brasa", desc: "Com pouca vida, os seus golpes queimam.", lore: "O crânio ainda sonha que está mastigando." },
  pistoleiro: { nome: "Dedo Leve", desc: "Recarrega mais rápido, e cada esquiva põe uma bala na arma.", lore: "Contava os tiros em voz alta, para o outro saber quantos faltavam." },
  opera_tempestade: { nome: "Clímax", desc: "Os instrumentos e as canções causam mais dano de Tempestade.", lore: "A última nota ainda não foi cantada." },
  carrilhao: { nome: "Repique", desc: "Os instrumentos e as canções quebram a postura muito mais depressa.", lore: "Cada hora que passou ainda ressoa em algum lugar." },
  fiandeira: { nome: "Trama", desc: "Os inimigos ficam mais tempo presos às suas canções, e as canções sustentadas gastam menos mana.", lore: "Ninguém viu o primeiro fio. Todos já pisaram nele." },
  viuva_lua: { nome: "Luto", desc: "Com pouca vida, as suas magias custam metade da mana. Com um cajado ou selo na mão, você pode invocar a Lua da Viúva.", lore: "Ela não chora a lua. Chora quem a apagou." },
  rainha_lua: { nome: "Duas Luas", desc: "Radiante: gelo e área mais fortes, estrelas que se ligam e a Queda da Lua, mas golpes de perto doem mais. Sangue: arma de perto mais forte, mana a cada golpe e um golem de gelo, mas magia de longe enfraquece. Troque com Virar a Lua ou nas Opções do Diário. Em noite de lua cheia: a Radiante alarga as magias e as estrelas duram mais; o Sangue devolve mais mana e o golem aguenta mais. No Sangue, a lua do céu fica vermelha para todos.", lore: "Reina sobre uma biblioteca que ninguém mais sabe onde afundou." },
  astronomo: { nome: "Conjunção", desc: "A cada três magias soltas, a próxima sai quase na hora.", lore: "Vendou os olhos para parar de contar as estrelas que faltavam." },
  vidraca: { nome: "Estilhaço", desc: "Quando uma barreira sua quebra, os cacos ferem quem está em volta.", lore: "O vitral contava uma história. Sobraram os pedaços que cortam." },
  bruxa_pantano: { nome: "Herança Maldita", desc: "Quando um inimigo amaldiçoado por você morre, a maldição passa para outro que esteja perto.", lore: "No pântano nada se perde. Só muda de dono." },
  coracao_bosque: { nome: "Enraizar", desc: "Parado, você cria raízes: a vida volta aos poucos, e um golpe de tempos em tempos não desfaz a sua magia.", lore: "Plantaram nele a última semente. Ele ainda não sabe de quê." },
  mago_astronomo: { nome: "Lua Amiga", desc: "As magias favorecidas pela lua da noite gastam um pouco menos de mana. O desconto total tem o mesmo limite de sempre.", lore: "Quem veste passa a olhar para cima antes de falar." },
  mago_viajante: { nome: "Pé na Estrada", desc: "Fora de luta a mana volta mais depressa, e a investida e o deslize gastam menos fôlego.", lore: "Remendado tantas vezes que já não sobrou pano da primeira viagem." },
  mago_arquimago: { nome: "Mente Descansada", desc: "Depois de descansar (dormindo, ou um tempo em paz perto de uma cama ou no Santuário), a primeira magia sai bem mais rápida.", lore: "A corte já não se reúne. O traje continua pronto." },
  pele_estacoes: { nome: "Roda do Ano", desc: "Cada magia de um tipo diferente da anterior sai mais forte, até quatro seguidas. Repetir recomeça.", lore: "Troca de pele quatro vezes por ano, e nunca devolve a antiga." },
};

// ---------------- o que cada um veste ----------------
interface Veste {
  peca: Partial<Record<Peca, string>>;
  completo: string;
}
const vestes = new Map<string, Veste>();
/** conjunto completo que o jogador veste ("" = nenhum) */
export const conjuntoDe = (p: Player): string => vestes.get(p.id)?.completo ?? "";
let temProp = true;
/** corte que aparece: o escolhido no ferreiro ou, sem escolha, o do corpo */
export const corteDe = (d: ReturnType<typeof getData>): "m" | "f" =>
  d.corte ?? (d.race === "forjado" ? "m" : d.corpo) ?? "m"; // Forjado não tem sexo: vestido, só se escolher no ferreiro
/** número do desenho de um conjunto no corte do jogador; quem não tem corte feminino mostra o comum */
export function desenho(d: ReturnType<typeof getData>, id: string | undefined): number {
  const c = CONJUNTOS[id ?? ""];
  if (!c) return 0;
  const l = visuaisDe(id!, corteDe(d));
  return l[d.visual?.[id!] ?? 0] ?? l[0];
}
/** todos os desenhos de um conjunto num corte */
export const visuaisDe = (id: string, corte: "m" | "f"): number[] => {
  const c = CONJUNTOS[id];
  return corte === "f" && c.fem?.length ? c.fem : [c.n, ...(c.masc ?? [])];
};
const NOME_VISUAL: Record<string, string[]> = {
  rei_sitiado: ["de gala, com capa", "de batalha, com fenda"],
  vidraca: ["asas de vidro", "rosácea"],
  bruxa_pantano: ["chapéu de velas", "chapéu de ervas", "duas pontas e corvos"],
};
/** conjuntos com mais de um visual: cada clique passa para o próximo */
async function visuaisMenu(p: Player): Promise<void> {
  let foco: number | undefined;
  for (;;) {
    const d = getData(p);
    const ids = Object.keys(CONJUNTOS).filter((id) => visuaisDe(id, corteDe(d)).length > 1);
    const f = new Janela().title("Visuais").foco(foco).body("§7O mesmo conjunto, com outro desenho. Cada clique mostra o próximo.");
    for (const id of ids) f.button(`${CONJUNTOS[id].nome}\n§7${NOME_VISUAL[id]?.[d.visual?.[id] ?? 0] ?? `visual ${(d.visual?.[id] ?? 0) + 1}`}`, icone(id, "peito"));
    f.button("§7Voltar");
    const r = await f.show(p);
    if (!p.isValid || r.canceled || r.selection === undefined || r.selection >= ids.length) return;
    foco = r.selection;
    const id = ids[foco];
    (d.visual ??= {})[id] = ((d.visual[id] ?? 0) + 1) % visuaisDe(id, corteDe(d)).length;
    markDirty(p);
    atualiza(p);
  }
}

/** quem está no criador de personagem: a armadura continua vestida, só não é desenhada */
export const semDesenho = new Set<string>();
/** "Mudar aparência" do ferreiro (ui/criador.ts); o main liga, para este módulo não importar a janela */
export const ferreiro: { aparencia?: (p: Player) => Promise<unknown> } = {};
/** lê as quatro vagas, libera a aparência do que foi vestido e atualiza o desenho */
export function atualiza(p: Player) {
  const eq = p.getComponent("minecraft:equippable");
  if (!eq) return;
  const d = getData(p);
  aplicaCabelo(p);
  aplicaCorpo(p);
  const v: Veste = { peca: {}, completo: "" };
  for (const q of PECAS) {
    const it = eq.getEquipment(SLOT[q]);
    const id = it && DE_ITEM.get(it.typeId);
    if (id) {
      v.peca[q] = id;
      const chave = `${id}:${q}`;
      if (!d.visuais?.includes(chave)) (d.visuais ??= []).push(chave), markDirty(p);
    }
    // élitro, casco e abóbora têm desenho próprio: a aparência não entra por cima
    const outro = !!it && !id;
    const quer = d.aparencia?.[q];
    const mostra = semDesenho.has(p.id) || outro || quer === "nada" ? 0 : desenho(d, quer) || desenho(d, id);
    if (temProp)
      try {
        if (p.getProperty(`fendas:arm_${q}`) !== mostra) p.setProperty(`fendas:arm_${q}`, mostra);
      } catch (e) {
        temProp = false;
        log("armaduras: propriedade ausente", String(e));
      }
  }
  const um = v.peca.elmo;
  if (um && HABILIDADE[um] && PECAS.every((q) => v.peca[q] === um)) v.completo = um;
  if (v.completo && v.completo !== (vestes.get(p.id)?.completo ?? "")) {
    if (vestes.has(p.id)) msg(p, `§6${CONJUNTOS[um!].nome}: §e${HABILIDADE[um!].nome}§r§7. ${HABILIDADE[um!].desc}${CONJUNTOS[um!].roupa ? `\n§7§o${HABILIDADE[um!].lore}` : ""}`);
  }
  if (v.completo !== vestes.get(p.id)?.completo) calor.delete(p.id);
  vestes.set(p.id, v);
}

// ---------------- habilidades ----------------
const calor = new Map<string, number>();
const maisForte = new Map<string, { ate: number; mult: number; so: "corpo" | "tiro" }>();
const sangrou = new Map<string, number>();
const MAX_CALOR = 24;
export const armTeste = { calor, maisForte };

// ---- dureza: diamante e netherite resistem melhor a golpes fortes, e o Bedrock não deixa um add-on dar isso às próprias armaduras
const PROT: Record<string, number[]> = { leather: [1, 3, 2, 1], copper: [2, 4, 3, 1], chainmail: [2, 5, 4, 1], iron: [2, 6, 5, 2], golden: [2, 5, 3, 1], diamond: [3, 8, 6, 3], netherite: [3, 8, 6, 3], turtle: [2, 0, 0, 0] };
const DUREZA: Record<string, number> = { diamond: 2, netherite: 3 };
const depois = (d: number, a: number, t: number) => d * (1 - Math.min(20, Math.max(a / 5, a - d / (2 + t / 4))) / 25);
/** quanto do dano sobra por causa da dureza das peças especiais (1 = nada muda) */
export function fatorDureza(p: Player, dano: number): number {
  const eq = p.getComponent("minecraft:equippable");
  if (!eq || dano <= 0) return 1;
  let a = 0, t = 0, extra = 0;
  PECAS.forEach((q, i) => {
    const id = eq.getEquipment(SLOT[q])?.typeId;
    if (!id) return;
    const c = CONJUNTOS[DE_ITEM.get(id) ?? ""];
    if (c?.prot) (a += c.prot[i]), (extra += c.dureza ?? 0);
    else {
      const mat = id.replace("minecraft:", "").split("_")[0];
      a += PROT[mat]?.[i] ?? 0;
      t += DUREZA[mat] ?? 0;
    }
  });
  if (!extra) return 1;
  // o evento traz o dano já descontado da armadura: acha o original e refaz a conta
  let lo = dano, hi = dano * 6;
  for (let i = 0; i < 18; i++) {
    const x = (lo + hi) / 2;
    if (depois(x, a, t) < dano) lo = x;
    else hi = x;
  }
  return depois(lo, a, t + extra) / dano;
}
const COM_ARMADURA = new Set<string>([EntityDamageCause.entityAttack, EntityDamageCause.projectile, EntityDamageCause.entityExplosion, EntityDamageCause.blockExplosion]);

const doCorpo = (c: string) => c === EntityDamageCause.entityAttack;

function aoFerir(ev: EntityHurtBeforeEvent) {
  const alvo = ev.hurtEntity, src = ev.damageSource.damagingEntity, causa = ev.damageSource.cause;
  if (alvo.typeId === "minecraft:player") sofre(ev, alvo as Player, src, causa);
  else if (src?.typeId === "minecraft:player") bate(ev, src as Player, alvo, causa);
}

function sofre(ev: EntityHurtBeforeEvent, p: Player, src: Entity | undefined, causa: string) {
  if (COM_ARMADURA.has(causa)) ev.damage *= fatorDureza(p, ev.damage);
  const c = conjuntoDe(p);
  if (!c || !src || src.id === p.id) return;
  if (c === "colosso") {
    const v = p.getVelocity();
    if (Math.hypot(v.x, v.z) < 0.06) ev.damage *= 0.8;
    // o empurrão chega no tick seguinte ao dano; quem está esquivando não é freado
    const segura = () => {
      try {
        if (alive(p) && now() > getRT(p).dodgeStartTick + 8) p.clearVelocity();
      } catch {}
    };
    system.run(segura);
    system.runTimeout(segura, 2);
  } else if (c === "sol_morto") {
    const antes = calor.get(p.id) ?? 0;
    const agora = Math.min(MAX_CALOR, antes + ev.damage * 1.5);
    calor.set(p.id, agora);
    if (antes < MAX_CALOR && agora >= MAX_CALOR) system.run(() => alive(p) && sound(p.dimension, "mob.blaze.breathe", p.location, 0.8, 0.7));
  } else if (c === "rosa_negra" && doCorpo(causa) && now() >= (sangrou.get(src.id) ?? 0)) {
    sangrou.set(src.id, now() + 30);
    if (sangrou.size > 200) sangrou.clear();
    system.run(() => sangra(p, src, 3));
  }
}

function sangra(p: Player, e: Entity, vezes: number) {
  if (!vezes || !alive(p) || !alive(e) || !living(e)) return;
  const c = { ...e.location, y: e.location.y + 1 };
  fx(e.dimension, "fendas:burst", c, { color: COL.sangue, count: 12, speed: 3, size: 0.1 });
  if (semHabilidade(() => dealDamage(e, 2.5, p, "magic", "fisico"))) {
    const h = health(p);
    if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 0.8));
  }
  system.runTimeout(() => sangra(p, e, vezes - 1), 14);
}

function bate(ev: EntityHurtBeforeEvent, p: Player, e: Entity, causa: string) {
  const c = conjuntoDe(p);
  if (!c) return;
  const corpo = doCorpo(causa);
  if (c === "rei_sitiado") {
    ev.damage *= 1 + 0.06 * Math.min(5, enemiesNear(p.dimension, p.location, 8).length);
    return;
  }
  const f = maisForte.get(p.id);
  if (f && now() <= f.ate && (f.so === "corpo" ? corpo : causa === EntityDamageCause.projectile || (causa === EntityDamageCause.magic && now() - tiroEm(p) <= 1))) {
    ev.damage *= f.mult;
    // o bacamarte acerta vários de uma vez: todos os do mesmo instante contam
    if (f.ate > now() + 1) f.ate = now() + 1;
    system.run(() => alive(e) && fx(e.dimension, "fendas:ring", { ...e.location, y: e.location.y + 1 }, { color: c === "cacador" ? [0.75, 0.35, 0.95, 1] : [0.75, 0.88, 1, 1], radius: 1.4, count: 22 }));
  }
  if (c === "sol_morto" && corpo && now() < getRT(p).heavyUntil && (calor.get(p.id) ?? 0) >= 6) {
    const q = calor.get(p.id)!;
    calor.delete(p.id);
    system.run(() => explode(p, e, q));
  }
  if (c === "dragao" && corpo) {
    const h = health(p);
    if (h && h.currentValue <= h.effectiveMax * 0.4) {
      ev.damage *= 1.15;
      system.run(() => {
        if (!alive(e)) return;
        try {
          e.setOnFire(4, true);
        } catch {}
        fx(e.dimension, "fendas:embers", { ...e.location, y: e.location.y + 1 }, { count: 16, radius: 0.5 });
      });
    }
  }
}

function explode(p: Player, e: Entity, q: number) {
  if (!alive(p)) return;
  const dim = p.dimension, c = alive(e) ? { ...e.location } : { ...p.location };
  fx(dim, "fendas:ring", { ...c, y: c.y + 0.3 }, { color: [1, 0.65, 0.15, 1], radius: 4, count: 48 });
  fx(dim, "fendas:burst", { ...c, y: c.y + 1 }, { color: [1, 0.75, 0.25, 1], count: 40, speed: 7, size: 0.14 });
  sound(dim, "random.explode", c, 0.7, 1.3);
  // espera o golpe pesado assentar: o jogo engole dois danos no mesmo meio segundo
  system.runTimeout(() => {
    if (!alive(p)) return;
    for (const o of enemiesNear(dim, c, 4, p)) if (living(o) && semHabilidade(() => dealDamage(o, q * 0.7, p, "magic", "fogo")) && living(o)) addPostureExt(o, 20);
  }, 10);
}

const ultimoTiro = new Map<string, number>();
const tiroEm = (p: Player) => ultimoTiro.get(p.id) ?? -99;

function geada() {
  for (const p of world.getAllPlayers()) {
    if (conjuntoDe(p) !== "inverno" || !alive(p)) continue;
    for (const e of enemiesNear(p.dimension, p.location, 3.5)) {
      const n = e.getEffect("slowness");
      const a = n && n.amplifier >= 0 ? Math.min(2, n.amplifier + 1) : 0;
      if (n && n.amplifier > 2) continue; // atordoado: não encurtar
      e.addEffect("slowness", 60, { amplifier: a, showParticles: false });
      fx(e.dimension, "fendas:mote", { ...e.location, y: e.location.y + 0.8 }, { color: [0.75, 0.92, 1, 1], count: 4 + 3 * a, speed: 0.5, size: 0.09 });
    }
  }
}

export function startArmaduras() {
  hurtHooks.push(aoFerir);
  custoDaEsquiva.push((p) => (conjuntoDe(p) === "colosso" ? 1.4 : 1));
  aoEsquivar.push((p) => {
    const c = conjuntoDe(p);
    if (c === "cacador") maisForte.set(p.id, { ate: now() + 80, mult: 1.4, so: "tiro" });
    else if (c === "pistoleiro") ganhaBala(p);
  });
  aoEsquivarBem.push((p) => {
    if (conjuntoDe(p) !== "samurai_lua") return;
    const r = getRT(p);
    r.mp = Math.min(maxMp(getData(p)), r.mp + 14);
    maisForte.set(p.id, { ate: now() + 60, mult: 1.35, so: "corpo" });
    system.run(() => fx(p.dimension, "fendas:converge", { ...p.location, y: p.location.y + 1.2 }, { color: [0.7, 0.82, 1, 1], radius: 1.4, life: 0.35, count: 22 }));
  });
  aoAtirar.push((p) => void ultimoTiro.set(p.id, now()));
  ritmoDaRecarga.push((p) => (conjuntoDe(p) === "pistoleiro" ? 0.7 : 1));
  aoCurar.push((e, n) => {
    if (e.typeId !== "minecraft:player" || conjuntoDe(e as Player) !== "catedral") return;
    for (const o of playersNear(e.dimension, e.location, 8)) {
      if (o.id === e.id || !alive(o)) continue;
      const h = health(o);
      if (!h || h.currentValue <= 0) continue;
      h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + n * 0.6));
      fx(o.dimension, "fendas:mote", { ...o.location, y: o.location.y + 1 }, { color: COL.sagrado, count: 8, speed: 0.6, size: 0.09 });
    }
  });
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) {
      try {
        atualiza(p);
        const q = calor.get(p.id) ?? 0;
        if (q >= 6) fx(p.dimension, "fendas:embers", { ...p.location, y: p.location.y + 1 }, { count: Math.round(q / 6), radius: 0.4 });
      } catch (e) {
        log("armaduras:", String(e));
      }
    }
  }, 5);
  system.runInterval(geada, 20);
  world.afterEvents.playerLeave.subscribe((ev) => {
    for (const m of [vestes, calor, maisForte, ultimoTiro]) m.delete(ev.playerId);
  });
}

// ---------------- ferreiro ----------------
const FORJA: Record<Peca, { mat: number; ferro: number; dima: number; penas: number }> = {
  elmo: { mat: 1, ferro: 5, dima: 2, penas: 6 },
  peito: { mat: 2, ferro: 8, dima: 4, penas: 10 },
  calca: { mat: 2, ferro: 7, dima: 3, penas: 8 },
  bota: { mat: 1, ferro: 4, dima: 2, penas: 5 },
};
/** material que o chefe entrega a cada jogador por vitória: o conjunto pede 6, então são duas vitórias */
export const MATERIAL_POR_VITORIA = 3;
export const materialDoChefe = (kind: string) => Object.keys(MATERIAIS_CHEFE).find((m) => MATERIAIS_CHEFE[m].chefe === kind);

function conta(p: Player, id: string): number {
  const inv = p.getComponent("minecraft:inventory")?.container;
  let n = 0;
  for (let i = 0; inv && i < inv.size; i++) {
    const it = inv.getItem(i);
    if (it?.typeId === id) n += it.amount;
  }
  return n;
}
function tira(p: Player, id: string, n: number) {
  const inv = p.getComponent("minecraft:inventory")!.container!;
  for (let i = 0; i < inv.size && n > 0; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== id) continue;
    const q = Math.min(n, it.amount);
    n -= q;
    if (q === it.amount) inv.setItem(i, undefined);
    else (it.amount -= q), inv.setItem(i, it);
  }
}
const custo = (id: string, q: Peca): [string, string, number][] => [
  [CONJUNTOS[id].material!, MATERIAIS_CHEFE[CONJUNTOS[id].material!].nome, FORJA[q].mat],
  ["minecraft:iron_ingot", "Lingote de Ferro", FORJA[q].ferro],
  ["minecraft:diamond", "Diamante", FORJA[q].dima],
  ["fendas:pena_celeste", "Pena Celeste", FORJA[q].penas],
];
/** forja sem janela (usada pelo ferreiro e pelo teste) */
export function forja(p: Player, id: string, q: Peca): string {
  if (!CONJUNTOS[id]?.material) return "§cO ferreiro não conhece esta peça.";
  const C = custo(id, q);
  const falta = C.find(([it, , n]) => conta(p, it) < n);
  if (falta) return `§cFalta ${falta[1]}.`;
  for (const [it, , n] of C) tira(p, it, n);
  const resto = p.getComponent("minecraft:inventory")!.container!.addItem(new ItemStack(itemDe(id, q), 1));
  if (resto) p.dimension.spawnItem(resto, p.location);
  return "ok";
}

const ONDE: Record<string, string> = {
  guardiao_gelo: "Cripta de Neve", devorador_selva: "Templo da Selva", verme_dunas: "Mina do Deserto",
  cleriga_corrompida: "Cripta Afundada", rei_sitiado: "Castelo em Ruínas", capitao_bandido: "Forte de Bandidos",
};
const especiais = () => Object.keys(CONJUNTOS).filter((id) => CONJUNTOS[id].material);
const icone = (id: string, q: Peca) => `textures/items/${CONJUNTOS[id].mc ? `${CONJUNTOS[id].mc!.replace("golden", "gold")}_${MC[q]}` : `arm_${id}_${q}`}`;

export async function ferreiroMenu(p: Player): Promise<void> {
  let foco: number | undefined;
  for (;;) {
    const ids = especiais();
    const f = new Janela().title("Ferreiro do Santuário").retrato("r5p0").foco(foco).body("§o\"Traga o que o chefe deixou cair. O resto é martelo.\"§r\n\n§7Cada chefe de área entrega um material próprio. Com ele eu forjo as peças.");
    f.button("§eMudar aparência\n§7Corpo, rosto e cabelo, de graça", "textures/items/diario");
    f.button("Armaduras à vista\n§7Vista um conjunto e mostre outro", "textures/items/arm_rei_sitiado_peito");
    for (const id of ids) {
      const m = CONJUNTOS[id].material!;
      f.button(`${CONJUNTOS[id].nome}\n§7${MATERIAIS_CHEFE[m].nome}: §f${conta(p, m)}`, icone(id, "peito"));
    }
    f.button("§7Sair");
    const r = await f.show(p);
    if (r.canceled || r.selection === undefined || r.selection > ids.length + 1) return;
    foco = r.selection;
    if (foco === 0) await ferreiro.aparencia?.(p);
    else if (foco === 1) await aparenciaMenu(p);
    else await conjuntoMenu(p, ids[foco - 2]);
    if (!p.isValid) return;
  }
}

async function conjuntoMenu(p: Player, id: string): Promise<void> {
  const h = HABILIDADE[id], m = CONJUNTOS[id].material!;
  let foco: number | undefined, aviso = "";
  for (;;) {
    const f = new Janela().title(CONJUNTOS[id].nome).foco(foco);
    f.body(`§7§o${h.lore}§r\n\n§6${h.nome}§r (com as quatro peças)\n${h.desc}\n\n§6${MATERIAIS_CHEFE[m].nome}:§r você tem ${conta(p, m)}. Vem do chefe em ${ONDE[MATERIAIS_CHEFE[m].chefe] ?? "uma área perigosa"}.${aviso ? "\n\n" + aviso : ""}`);
    for (const q of PECAS) {
      const C = custo(id, q);
      f.button(`${NOME_PECA[q]}\n${C.map(([it, , n]) => `${conta(p, it) >= n ? "§2" : "§4"}${n}`).join("§8 / ")}`, icone(id, q));
    }
    f.button("§7Voltar");
    const r = await f.show(p);
    if (r.canceled || r.selection === undefined || r.selection >= PECAS.length) return;
    foco = r.selection;
    const q = PECAS[foco];
    const pode = custo(id, q).every(([it, , n]) => conta(p, it) >= n);
    const c = new Janela().title(`${NOME_PECA[q]}: ${CONJUNTOS[id].nome}`).body(custo(id, q).map(([it, nome, n]) => `${conta(p, it) >= n ? "§a" : "§c"}${nome}: ${n} §7(você tem ${conta(p, it)})`).join("\n"));
    if (pode) c.button("§aForjar");
    c.button("§7Voltar");
    const s = await c.show(p);
    if (!p.isValid) return;
    if (!pode || s.canceled || s.selection !== 0) continue;
    const ok = forja(p, id, q);
    aviso = ok === "ok" ? `§aForjado: ${NOME_PECA[q]}.` : ok;
    if (ok === "ok") sound(p.dimension, "random.anvil_use", p.location, 0.8, 1);
  }
}

/** aparência por peça: a do item vestido, qualquer uma já vestida antes, ou nenhuma */
export async function aparenciaMenu(p: Player): Promise<void> {
  let foco: number | undefined;
  for (;;) {
    const d = getData(p);
    const nome = (q: Peca) => (d.aparencia?.[q] === "nada" ? "escondido" : CONJUNTOS[d.aparencia?.[q] ?? ""]?.nome ?? "igual ao que visto");
    const f = new Janela().title("Aparência").foco(foco).body("§7A proteção e a habilidade continuam sendo as do que você veste. Aqui muda só o que os outros veem.\n\nCada peça que você veste uma vez fica liberada para sempre.");
    for (const q of PECAS) f.button(`${NOME_PECA[q]}\n§7${nome(q)}`, icone(CONJUNTOS[d.aparencia?.[q] ?? ""] ? d.aparencia![q]! : "ferro", q));
    f.button("Conjunto inteiro\n§7Muda as quatro de uma vez").button("Mostrar o que visto\n§7Desfaz as escolhas");
    f.button(`Corpo\n§7${d.corpo === "f" ? "feminino" : "masculino"}`);
    f.button(`Corte das armaduras\n§7${d.corte ? (d.corte === "f" ? "feminino" : "masculino") : "o do corpo"}`);
    f.button("Visuais dos conjuntos\n§7Alguns têm mais de um desenho");
    f.button(`Cabelo\n§7${temCabelo(p) ? "corte e cor" : "seu povo não tem"}`).button("§7Voltar");
    const r = await f.show(p);
    if (r.canceled || r.selection === undefined || r.selection > 9) return;
    foco = r.selection;
    if (foco === 9) {
      await cabeloMenu(p);
      if (!p.isValid) return;
      continue;
    }
    if (foco > 5) {
      if (foco === 6) d.corpo = d.corpo === "f" ? "m" : "f";
      else if (foco === 7) d.corte = d.corte === undefined ? "f" : d.corte === "f" ? "m" : undefined;
      else {
        await visuaisMenu(p);
        if (!p.isValid) return;
        continue;
      }
      markDirty(p);
      atualiza(p);
      continue;
    }
    if (foco === 5) {
      d.aparencia = {};
      markDirty(p);
      atualiza(p);
      continue;
    }
    const alvo = foco === 4 ? PECAS : [PECAS[foco]];
    let f2: number | undefined;
    for (;;) {
      const ids = Object.keys(CONJUNTOS).filter((id) => alvo.some((q) => d.visuais?.includes(`${id}:${q}`)));
      const g = new Janela().title(foco === 4 ? "Conjunto inteiro" : NOME_PECA[alvo[0]]).foco(f2).body("§7Clique para experimentar. A janela continua aberta.");
      g.button("Igual ao que visto").button("Esconder");
      for (const id of ids) g.button(`${alvo.every((q) => d.aparencia?.[q] === id) ? "§e" : ""}${CONJUNTOS[id].nome}`, icone(id, alvo.length > 1 ? "peito" : alvo[0]));
      g.button("§7Voltar");
      const s = await g.show(p);
      if (!p.isValid) return;
      if (s.canceled || s.selection === undefined || s.selection > ids.length + 1) break;
      f2 = s.selection;
      d.aparencia ??= {};
      for (const q of alvo) {
        if (f2 === 0) delete d.aparencia[q];
        else if (f2 === 1) d.aparencia[q] = "nada";
        else if (d.visuais?.includes(`${ids[f2 - 2]}:${q}`)) d.aparencia[q] = ids[f2 - 2];
      }
      markDirty(p);
      atualiza(p);
    }
  }
}

/** /fendas:armaduras: veste o conjunto pedido, libera todas as aparências e entrega materiais (admin, teste) */
export function kitArmaduras(p: Player, id = "", corte = "") {
  const d = getData(p);
  // "f", "m" e o número do visual ("f2", "m3"): já troca o corpo, para testar rápido
  if (/^[fm]/.test(corte)) (d.corpo = corte[0] as "f" | "m"), (d.corte = undefined), CONJUNTOS[id] && ((d.visual ??= {})[id] = Math.max(0, (Number(corte[1]) || 1) - 1));
  d.visuais = Object.keys(CONJUNTOS).flatMap((c) => PECAS.map((q) => `${c}:${q}`));
  markDirty(p);
  if (CONJUNTOS[id]) {
    for (const q of PECAS) p.getComponent("minecraft:equippable")!.setEquipment(SLOT[q], new ItemStack(itemDe(id, q), 1));
    atualiza(p);
    return;
  }
  const inv = p.getComponent("minecraft:inventory")!.container!;
  for (const [it, n] of [...Object.keys(MATERIAIS_CHEFE).map((m) => [m, 12]), ["minecraft:iron_ingot", 64], ["minecraft:diamond", 40], ["fendas:pena_celeste", 64]] as [string, number][]) {
    const resto = inv.addItem(new ItemStack(it, n));
    if (resto) p.dimension.spawnItem(resto, p.location);
  }
  msg(p, `§eAparências liberadas e materiais entregues. §7Para vestir: /fendas:armaduras <${Object.keys(CONJUNTOS).join("|")}>`);
  void ferreiroMenu(p).catch((e) => log("ferreiro:", String(e)));
}
