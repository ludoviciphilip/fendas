// ======================= O ANDARILHO (0.15.41) =======================
// Mago pacífico que aparece raramente em estradas e campos: conversa, conta de lugares que ainda não foram achados,
// troca coisas pequenas (nunca magia) e pede um favor curto. Não morre: atacado, protesta e some num clarão.
// Guardado: na entidade, quando nasceu e quanto já trocou com cada um; no jogador, o favor pedido (vale com ele de
// novo, outro dia). Teste: fendas:simmagos.
import { Dimension, Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { hurtHooks } from "../combat/combat";
import { worldGet, worldSet } from "../core/data";
import { distXZ, fx, isOverworld, living, log, msg, now, playersNear, rand, sound } from "../core/util";
import { rewardItems } from "../realm/mobs";
import { conversa } from "../ui/dialogo";
import { nearAnyVillage, nearWorldSpawn, pickSpawnSpot } from "../world/enemies";
import { nearbySites } from "../world/placement";
import { rumo } from "./chains";

export const TIPO_ANDARILHO = "fendas:mago_andarilho";
const NOME = "§3Andarilho§r";
const EST = { idle: 0, anda: 1, conversa: 2, some: 3 };
const CHANCE = 0.006; // a cada 10 s em estrada ou campo
const FICA_MS = 8 * 60e3;
const CAMPOS = /plains|meadow|savanna|sunflower|forest|taiga|flower|birch|cherry/;

export interface Pedido {
  item: string;
  n: number;
  nome: string;
}
export const PEDIDOS: Pedido[] = [
  { item: "minecraft:bread", n: 3, nome: "3 pães" },
  { item: "minecraft:coal", n: 8, nome: "8 carvões" },
  { item: "minecraft:paper", n: 4, nome: "4 folhas de papel" },
  { item: "minecraft:apple", n: 3, nome: "3 maçãs" },
  { item: "minecraft:feather", n: 4, nome: "4 penas de galinha" },
];
const FALA_PEDIDO = [
  "A lanterna anda reclamando de fome. Eu também, mas ela reclama mais.",
  "Meus pergaminhos pegaram chuva. A mochila diz que a culpa é minha.",
  "Prometi levar isso a alguém e comi no caminho. Em minha defesa, o caminho era longo.",
];
export const TROCAS = [
  { rotulo: "4 pães por 3 Penas", paga: 3, item: "minecraft:bread", n: 4 },
  { rotulo: "8 flechas por 3 Penas", paga: 3, item: "minecraft:arrow", n: 8 },
  { rotulo: "8 tochas por 1 Pena", paga: 1, item: "minecraft:torch", n: 8 },
];
const PENA = "fendas:pena_celeste";
const POR_PESSOA = 2;
const SAUDACOES = [
  "Ah, gente! Falei com uma pedra por uma hora. Ela é ótima ouvinte e péssima de resposta.",
  "Não repare na mochila. Ela já foi menor. Eu é que não sei jogar nada fora.",
  "Se a lanterna piscar para você, pisque de volta. Ela se ofende fácil.",
  "Ando muito. Chego pouco. É um método.",
];
/** o que ele sabe de cada lugar que ainda não foi achado */
const RUMORES: [string, string][] = [
  ["academia_magia", "Há uma escola de magos que fecha a porta para quem paga e abre para quem tenta."],
  ["abadia_alagada", "Ouvi um sino tocar baixinho, como quem toca debaixo d'água."],
  ["casa_bruxa_torta", "Uma casa que não sabe ficar em pé direito. A dona jura que é de propósito."],
  ["casa_bruxa_toco", "Dentro de um toco havia uma vela acesa. Não soprei. Tenho juízo às quintas."],
  ["casa_bruxa_palafita", "Umas lanternas sobre o brejo. Os sapos não me deixaram passar."],
  ["coven", "Três pedras e um fogo verde. Passei depressa e de bom humor nenhum."],
  ["casa_alquimica", "Uma chaminé soltando fumaça colorida. Cheirava a erro e a sopa."],
  ["circulo_druida", "Uma árvore com as quatro estações de uma vez. Peguei um resfriado só de olhar."],
  ["castelo_ruinas", "Um castelo que perdeu a discussão com o tempo. Ainda tem gente teimando lá dentro."],
  ["forte_bandidos", "Um forte de bandidos. Tentaram me cobrar pedágio. Paguei em conversa e eles desistiram."],
];
/** o rumor de um lugar que ainda não existe no mundo, com direção e distância */
export function rumor(p: Player): string {
  const achados = RUMORES.flatMap(([tipo, fala]) => {
    const s = nearbySites(p.location, { type: tipo, regions: 2 }).find((q) => q.status === "pending" && q.dist > 80);
    return s ? [{ s, fala }] : [];
  });
  if (!achados.length) return "Por estas bandas já vi tudo o que tinha para ver. Ou esqueci. Dá no mesmo.";
  const { s, fala } = rand.pick(achados);
  return `${fala} Fica ao ${rumo(s.cx - p.location.x, s.cz - p.location.z)}, a uns ${Math.round(s.dist / 50) * 50} passos. Se não for isso, me esqueça com carinho.`;
}

const conta = (p: Player, item: string) => {
  const c = p.getComponent("minecraft:inventory")!.container;
  let n = 0;
  for (let i = 0; i < c.size; i++) if (c.getItem(i)?.typeId === item) n += c.getItem(i)!.amount;
  return n;
};
function tira(p: Player, item: string, n: number): boolean {
  if (conta(p, item) < n) return false;
  const c = p.getComponent("minecraft:inventory")!.container;
  for (let i = 0; i < c.size && n > 0; i++) {
    const it = c.getItem(i);
    if (it?.typeId !== item) continue;
    const q = Math.min(n, it.amount);
    n -= q;
    if (q === it.amount) c.setItem(i, undefined);
    else (it.amount -= q), c.setItem(i, it);
  }
  return true;
}
const PROP_PEDIDO = "fendas:andarilho_pedido";
const PROP_DIA = "fendas:andarilho_dia";
export function pedidoDe(p: Player): Pedido | undefined {
  const i = p.getDynamicProperty(PROP_PEDIDO);
  return typeof i === "number" ? PEDIDOS[i] : undefined;
}
/** pede o favor (um por dia de jogo); undefined = hoje não tem mais */
export function pede(p: Player): Pedido | undefined {
  const atual = pedidoDe(p);
  if (atual) return atual;
  if (p.getDynamicProperty(PROP_DIA) === world.getDay()) return undefined;
  p.setDynamicProperty(PROP_PEDIDO, rand.int(0, PEDIDOS.length - 1));
  return pedidoDe(p);
}
export function entrega(p: Player): boolean {
  const q = pedidoDe(p);
  if (!q || !tira(p, q.item, q.n)) return false;
  p.setDynamicProperty(PROP_PEDIDO, undefined);
  p.setDynamicProperty(PROP_DIA, world.getDay());
  rewardItems(p, [new ItemStack(PENA, 4), new ItemStack(rand.pick(["minecraft:redstone", "minecraft:sugar", "minecraft:glow_berries"]), 3)]);
  sound(p.dimension, "random.orb", p.location, 0.8, 0.9);
  return true;
}
export function troca(e: Entity, p: Player, i: number): "ok" | "falta" | "acabou" {
  const k = `fendas:troca:${p.id}`;
  const feitas = Number(e.getDynamicProperty(k) ?? 0);
  if (feitas >= POR_PESSOA) return "acabou";
  const t = TROCAS[i];
  if (!t || !tira(p, PENA, t.paga)) return "falta";
  rewardItems(p, [new ItemStack(t.item, t.n)]);
  e.setDynamicProperty(k, feitas + 1);
  return "ok";
}
/** linha do Diário (Gente da estrada) enquanto há um favor em aberto */
export function notasAndarilho(p: Player): { nome: string; texto: string; sei?: string }[] {
  const q = pedidoDe(p);
  return q ? [{ nome: "O Andarilho", texto: `Um mago de manto remendado, com uma mochila maior que o juízo, me pediu ${q.nome}.`, sei: "Entrego quando cruzar com ele de novo, em alguma estrada ou campo." }] : [];
}

function poe(e: Entity, v: number) {
  try {
    if (e.getProperty("fendas:estado") !== v) e.setProperty("fendas:estado", v);
  } catch {}
}
const olha = (e: Entity, l: Vector3) => e.setRotation({ x: 0, y: (Math.atan2(-(l.x - e.location.x), l.z - e.location.z) * 180) / Math.PI });
const falando = new Set<string>();
const indo = new Set<string>();
async function fala(e: Entity, p: Player) {
  if (indo.has(e.id) || falando.has(p.id)) return;
  falando.add(p.id);
  poe(e, EST.conversa);
  olha(e, p.location);
  try {
    let corpo = rand.pick(SAUDACOES);
    for (;;) {
      if (!e.isValid || indo.has(e.id)) return;
      const q = pedidoDe(p);
      const r = await conversa(p, "Andarilho", corpo, ["Que notícias você traz?", "Vamos trocar alguma coisa", q ? `Entregar ${q.nome}` : "Precisa de ajuda?", "§7Boa estrada"]);
      if (r === 0) corpo = rumor(p);
      else if (r === 1) {
        const t = await conversa(p, "Andarilho", "Coisas pequenas e honestas. Magia eu não vendo: estraga na mão de quem não suou por ela.", [...TROCAS.map((x) => x.rotulo), "§7Voltar"]);
        const feito = e.isValid && t >= 0 && t < TROCAS.length ? troca(e, p, t) : undefined;
        corpo = feito === "ok" ? "Bom negócio. Para um de nós, pelo menos." : feito === "falta" ? "Penas, amigo. As outras moedas a lanterna morde." : feito === "acabou" ? "Chega por hoje, senão minha mochila fica leve e eu saio voando." : "Então conversemos.";
      } else if (r === 2) {
        if (q) corpo = entrega(p) ? "Você trouxe mesmo! Estou comovido. A lanterna finge que não." : `Ainda faltam coisas. Eram ${q.nome}.`;
        else {
          const n = pede(p);
          corpo = n ? `${rand.pick(FALA_PEDIDO)} Me arranja ${n.nome}?` : "Hoje você já me salvou uma vez. Duas seria abuso, e eu só abuso amanhã.";
        }
      } else return;
    }
  } finally {
    falando.delete(p.id);
    if (e.isValid && !indo.has(e.id)) poe(e, EST.idle);
  }
}

/** atacado: protesta e some num clarão. Não se fere nunca */
export function atacado(e: Entity, p: Player) {
  if (!e.isValid || indo.has(e.id)) return;
  indo.add(e.id);
  poe(e, EST.some);
  olha(e, p.location);
  const fraseo = rand.pick(["Ei! Eu vim em paz e com pão duro!", "No manto não, acabei de remendar!", "Que modos. Vou contar para a lanterna."]);
  for (const q of playersNear(e.dimension, e.location, 24)) msg(q, `${NOME}: §f"${fraseo}"`);
  sound(e.dimension, "mob.villager.no", e.location, 1, 0.8);
  const dim = e.dimension;
  const c = { ...e.location, y: e.location.y + 1.2 };
  system.runTimeout(() => {
    fx(dim, "fendas:burst", c, { color: [1, 0.95, 0.75, 1], count: 40, speed: 6, size: 0.18 });
    sound(dim, "mob.endermen.portal", c, 1, 1.4);
    indo.delete(e.id);
    if (e.isValid) e.remove();
  }, 16);
}

export function criaAndarilho(dim: Dimension, pos: Vector3): Entity {
  const e = dim.spawnEntity(TIPO_ANDARILHO as never, pos);
  e.nameTag = NOME;
  e.setDynamicProperty("fendas:nasceu", Date.now());
  return e;
}
/** /fendas:invocar mago_andarilho e o menu de testes */
export function invocaAndarilho(p: Player) {
  const v = p.getViewDirection();
  const L = Math.hypot(v.x, v.z) || 1;
  return criaAndarilho(p.dimension, { x: p.location.x + (v.x / L) * 4, y: p.location.y, z: p.location.z + (v.z / L) * 4 });
}
export function encontraAndarilho(p: Player, opts: { chance?: number; bioma?: string } = {}): Entity | undefined {
  const dim = p.dimension;
  if (!isOverworld(dim) || nearWorldSpawn(p.location) || nearAnyVillage(p.location)) return undefined;
  let bioma = opts.bioma ?? "";
  try {
    bioma ||= dim.getBiome(p.location).id;
  } catch {}
  let estrada = false;
  try {
    estrada = dim.getBlock({ x: p.location.x, y: p.location.y - 0.5, z: p.location.z })?.typeId === "minecraft:grass_path";
  } catch {}
  if ((!estrada && !CAMPOS.test(bioma)) || Math.random() >= (opts.chance ?? CHANCE * (estrada ? 3 : 1))) return undefined;
  // um por dia de jogo no mundo inteiro
  if (worldGet<number>("andarilho_dia", -1) === world.getDay() || dim.getEntities({ type: TIPO_ANDARILHO }).length) return undefined;
  const spot = pickSpawnSpot(dim, p.location);
  if (!spot || playersNear(dim, spot, 20).length) return undefined;
  const e = criaAndarilho(dim, spot);
  worldSet("andarilho_dia", world.getDay());
  for (const q of playersNear(dim, spot, 64)) msg(q, `§7Uma luzinha balança ao longe, ao §f${rumo(spot.x - q.location.x, spot.z - q.location.z)}§7.`);
  log(`andarilho @ ${Math.round(spot.x)} ${Math.round(spot.z)}`);
  return e;
}

/** passeia devagar em volta de onde está; para e olha quem chega */
function cuida(e: Entity) {
  if (indo.has(e.id)) return;
  if (e.getProperty("fendas:estado") === EST.some) return e.remove(); // o mundo reiniciou no meio do sumiço
  const nasceu = Number(e.getDynamicProperty("fendas:nasceu") ?? 0);
  const perto = playersNear(e.dimension, e.location, 80).filter((p) => living(p as unknown as Entity));
  if (Date.now() - nasceu > FICA_MS && !perto.some((p) => distXZ(p.location, e.location) < 24)) return e.remove();
  const p = perto.sort((a, b) => distXZ(a.location, e.location) - distXZ(b.location, e.location))[0];
  if (p && distXZ(p.location, e.location) < 6) {
    if (!falando.has(p.id)) poe(e, EST.idle);
    return olha(e, p.location);
  }
  const t = now() % 400;
  if (t >= 120) return poe(e, EST.idle);
  const a = (Math.floor(now() / 400) * 2.4) % (Math.PI * 2);
  const l = e.location;
  const x = l.x + Math.cos(a) * 0.2,
    z = l.z + Math.sin(a) * 0.2;
  const y = Math.floor(l.y + 0.01);
  const em = (dy: number) => e.dimension.getBlock({ x: Math.floor(x), y: y + dy, z: Math.floor(z) });
  const chao = em(-1);
  if (chao && !chao.isAir && !chao.isLiquid && em(0)?.isAir && em(1)?.isAir) {
    e.tryTeleport({ x, y, z }, { rotation: { x: 0, y: (Math.atan2(-Math.cos(a), Math.sin(a)) * 180) / Math.PI } });
    poe(e, EST.anda);
  } else poe(e, EST.idle);
}

export function startAndarilho() {
  // golpe nenhum o fere: o que vem de jogador o faz partir
  hurtHooks.push((ev) => {
    const e = ev.hurtEntity;
    if (e.typeId !== TIPO_ANDARILHO) return;
    const causa = ev.damageSource.cause as string;
    if (causa === "override" || causa === "selfDestruct") return;
    ev.cancel = true;
    const autor = ev.damageSource.damagingEntity;
    if (autor?.typeId === "minecraft:player") system.run(() => atacado(e, autor as Player));
  });
  world.afterEvents.entityHitEntity.subscribe((ev) => {
    if (ev.hitEntity?.typeId === TIPO_ANDARILHO && ev.damagingEntity.typeId === "minecraft:player") atacado(ev.hitEntity, ev.damagingEntity as Player);
  });
  world.afterEvents.projectileHitEntity.subscribe((ev) => {
    const e = ev.getEntityHit()?.entity;
    if (e?.typeId === TIPO_ANDARILHO && ev.source?.typeId === "minecraft:player") atacado(e, ev.source as Player);
  });
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    if (ev.target.typeId !== TIPO_ANDARILHO) return;
    ev.cancel = true;
    const { target, player } = ev;
    system.run(() => void fala(target, player).catch((err) => log("andarilho:", String(err))));
  });
  system.runInterval(() => {
    for (const e of world.getDimension("overworld").getEntities({ type: TIPO_ANDARILHO }))
      try {
        cuida(e);
      } catch (err) {
        log("andarilho: passo falhou", String(err));
      }
  }, 4);
  system.runInterval(() => {
    for (const p of world.getAllPlayers())
      try {
        encontraAndarilho(p);
      } catch (err) {
        log("andarilho: encontro falhou", String(err));
      }
  }, 200);
}
