// ======================= DUNGEONS PROCEDURAIS DO OVERWORLD (v0.11) =======================
// Entrada visível na superfície (nunca teleporte escondido) descendo para um grafo de salas
// SUBTERRÂNEO construído em lugar no Overworld (ao contrário das Expedições, que vivem numa
// dimensão própria — ver addon/src/dungeon/expedicao.ts, cuja lógica de sala/corredor/path
// este arquivo reaproveita em versão compacta). Registradas em world/placement.ts com
// group: "dungeon_overworld" — por região, só UM tema vence (escolhido pelo bioma, igual às
// vilas de raça), dando a raridade ~1 a cada 900 blocos pedida.
//
// Infra compartilhada com world/castles.ts: registerBossSite()/registerDiscoverySite() ficam
// aqui porque dungeons.ts carrega antes (ver main.ts) e castles.ts importa deste módulo.
import { MATERIAL_POR_VITORIA, materialDoChefe } from "../realm/armaduras";
import { MATERIAIS_CHEFE } from "../realm/armaduras_dados";
import { BlockPermutation, BlockVolume, Dimension, Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { isOverworld, COL, broadcast, distXZ, fx, hashStr, living, log, msg, now, playersNear, rng, showTitle, sound } from "../core/util";
import { getData, markDirty, worldGet, worldSet } from "../core/data";
import { registerStructureType, structureSites, forceGenerateStructure } from "./placement";
import { spawnMob, rewardItems } from "../realm/mobs";
import { avisaAusentes, premiados } from "../boss/premiados";
import { morreRei } from "../boss/rei_sitiado";
import { morreCapitao } from "../boss/capitao";
import { morreCleriga } from "../boss/cleriga";
import { morreGuardiao } from "../boss/guardiao";
import { morreDevorador } from "../boss/devorador";
import { ajustaGrupo } from "../boss/coop";
import { FAIXA_PROPRIA } from "../realm/faixas";
import { abreNevoa, esqueceArena, vigiaArena } from "../boss/nevoa";
import { ABILITIES } from "../classes/abilities";
import { makeAsh, makeScroll, propriaDe, SKILLS } from "../build/memory";
import { saiEmPergaminho } from "../magia/onde_aprende";
import { cinzasPara, listaDoLugar, pergaminhosPara, premioDoBau, premioDoChefe, premioSupremo } from "../magia/supremas";
import { CONQUISTA, type Tema } from "../build/fontes";
import { ensinaDoChefe } from "../build/tecnicas_tiro";
import { primeiraVez } from "../quests/concede";
import { entregaUnico } from "../core/entregas";
import { CUSTOM_WEAPONS, GUARDADAS } from "../build/scaling";
import { entregaDoLugar, premioDoArtefato } from "../magia/artefatos_dados";
import { premioDaVarinha } from "../magia/varinhas_dados";
import { buildLayout } from "./estruturas";
import { CELL, H, DIRS, MEIO, QUEDA_SALAO, SALAO_RAIO, TEMAS_SALAO, arenaDe, distMinima, examina, limitesDe, montaAndar, obraSalao, planejaSalao, portaDe, volumes, type Dir, type DRoom, type Porta, type RoomType, type Salao } from "./arenas";
import { awaitJob, withArea } from "../realm/arquipelago";
import { acenderVila, reforcarLuzes } from "./atmosfera";
import { MARCOS, VILA_LAYOUTS, type Marco } from "./vila_layouts";

function dim(): Dimension {
  return world.getDimension("overworld");
}

// ================================================================================
// INFRA COMPARTILHADA: sala de chefe (spawn ao entrar na arena, respawn após N dias)
// e descoberta ("NOVA ÁREA DESCOBERTA" ao se aproximar), reconstruída no boot a partir
// dos sítios já persistidos por placement.ts (centros são determinísticos por offset
// fixo em relação ao centro do sítio, então dá pra recalcular sem guardar funções).
// ================================================================================
export interface BossSite {
  siteId: string;
  kind: string; // chave em realm/mobs.ts MOBS
  label: string;
  arena: Vector3;
  radius: number;
  hpBoost?: number;
  /** quem não é chefe fora daqui e vira um nesta sala: faixa de elite, a barra de postura e o evento `fendas:sala` */
  elite?: { postura: number };
}
const bossSites = new Map<string, BossSite>();
export function registerBossSite(site: BossSite) {
  bossSites.set(site.siteId, site);
}
export function bossSiteOf(siteId: string): BossSite | undefined {
  return bossSites.get(siteId);
}
/** acha o siteId real a partir da tag `bossof_<...>` que o mob carrega (a tag sanitiza o id,
 *  então não dá pra desfazer a substituição sem varrer os sítios registrados). */
export function bossSiteIdForTag(tag: string): string | undefined {
  for (const id of bossSites.keys()) if (bossTag(id) === tag) return id;
  return undefined;
}
/** acha a sala de chefe mais próxima de um ponto XZ (uso de teste: localizar a arena de uma
 *  estrutura recém-gerada sem conhecer o siteId exato, que tem um sufixo aleatório). */
export function bossSiteNearXZ(x: number, z: number, maxDist = 220): BossSite | undefined {
  let best: BossSite | undefined;
  let bd = maxDist;
  for (const s of bossSites.values()) {
    const d = Math.hypot(s.arena.x - x, s.arena.z - z);
    if (d < bd) {
      bd = d;
      best = s;
    }
  }
  return best;
}

/** contagem simples de baús de loot colocados por sítio (chave: centro arredondado — o mesmo
 *  objeto Vector3 recebido por build() e devolvido por forceGenerateStructure/placement.ts). */
const chestCounts = new Map<string, number>();
function chestKey(c: Vector3) {
  return `${Math.round(c.x)},${Math.round(c.z)}`;
}
export function recordChest(center: Vector3) {
  const k = chestKey(center);
  chestCounts.set(k, (chestCounts.get(k) ?? 0) + 1);
}
export function resetChestCount(center: Vector3) {
  chestCounts.delete(chestKey(center));
}
export function chestCountNear(center: Vector3): number {
  return chestCounts.get(chestKey(center)) ?? 0;
}

interface DiscoverySite {
  label: string;
  center: Vector3;
}
const discoverySites = new Map<string, DiscoverySite>();
export function registerDiscoverySite(id: string, label: string, center: Vector3) {
  discoverySites.set(id, { label, center });
}

/** Bug real achado no QA de simdungeon: `forceGenerateStructure` sempre gera um siteId
 *  novo e aleatório (`tipo:force:<ts><rnd>`) mesmo quando chamado de novo NA MESMA posição
 *  (como o teste faz, e como fará `/fendas:irpara` ao regenerar um candidato). O site
 *  ANTERIOR nunca saia de `bossSites`/`discoverySites` -- ficava "conquistado" travado lá,
 *  e `bossSiteNearXZ` podia devolver esse registro velho (mesma distância do novo) em vez
 *  do site recém-criado, fazendo o chefe não aparecer (achava o antigo já conquistado) ou
 *  a recompensa/estado "conquistado" resolverem pro siteId errado. Chamado no início de
 *  cada build() antes de registrar o novo site. */
export function clearStaleSitesNear(center: Vector3, radius: number): void {
  const d = dim();
  for (const [id, site] of [...bossSites]) {
    if (Math.hypot(site.arena.x - center.x, site.arena.z - center.z) <= radius) {
      bossSites.delete(id);
      esqueceArena(id);
    }
  }
  for (const [id, site] of [...discoverySites]) {
    if (Math.hypot(site.center.x - center.x, site.center.z - center.z) <= radius) discoverySites.delete(id);
  }
  // varre por LOCALIZAÇÃO (não por siteId registrado): um chefe de uma regeneração
  // anterior pode sobreviver a reinícios do servidor sem NUNCA mais aparecer em
  // `bossSites` (o boot só restaura o siteId canônico "tipo:rx,rz"), então ele vira um
  // órfão invisível pros registros mas ainda vivo e tagueado no mundo -- a próxima
  // regeneração spawna um chefe NOVO do lado do velho, e dá pra matar o errado sem
  // querer (causa real de "recompensa"/"conquistado" resolverem pro siteId errado).
  try {
    for (const e of d.getEntities({ location: center, maxDistance: radius, tags: ["fendas_boss_arena"] })) e.remove();
  } catch {}
}


const RESPAWN_TICKS = 72000; // 3 dias in-game (24000 ticks/dia)
interface BossState {
  conquered: boolean;
  conqueredAt: number;
}
function bossStates(): Record<string, BossState> {
  return worldGet("dungeon_boss_state", {});
}
function setBossState(id: string, st: BossState) {
  const all = bossStates();
  all[id] = st;
  worldSet("dungeon_boss_state", all);
}
export function isBossConquered(siteId: string): boolean {
  return bossStates()[siteId]?.conquered ?? false;
}

function bossTag(siteId: string) {
  return "bossof_" + siteId.replace(/[^a-z0-9]/gi, "_");
}

/** Como nos Souls: sem ninguém de pé na luta, o chefe some e volta inteiro para quem entrar de novo na arena. */
const LUTA_RAIO = 40;
const LUTA_ESPERA = 200; // 10 s
/** último tick com alguém de pé por perto; ausente = o mundo acabou de abrir, a luta antiga não vale mais */
const comGente = new Map<string, number>();
function recolhe(site: BossSite, chefes: Entity[]) {
  abreNevoa(site.siteId, "luta desfeita");
  for (const e of chefes) {
    fx(e.dimension, "fendas:smoke", { ...e.location, y: e.location.y + 1.2 }, { color: [0.12, 0.1, 0.14, 0.9], count: 26, radius: 1.2, size: 1, speed: 0.7 });
    morreRei(e);
    morreCapitao(e);
    morreCleriga(e);
    morreGuardiao(e);
    morreDevorador(e);
    e.remove();
  }
  for (const g of dim().getEntities({ tags: ["fendas_boss_add"], location: site.arena, maxDistance: LUTA_RAIO })) g.remove();
  log("sala de chefe: ninguém de pé, luta desfeita", site.siteId);
}

/** a porta de névoa (boss/nevoa.ts) acompanha o chefe deste lugar */
function nevoa(site: BossSite, chefe: Entity) {
  vigiaArena({ siteId: site.siteId, centro: site.arena, raio: site.radius, chefe, limites: limitesDaArena(site.siteId), porta: portaDaArena(site.siteId) });
}

function bossTick() {
  const d = dim();
  const states = bossStates();
  let dirty = false;
  for (const site of bossSites.values()) {
    const st = states[site.siteId] ?? { conquered: false, conqueredAt: 0 };
    if (st.conquered && now() - st.conqueredAt > RESPAWN_TICKS) {
      st.conquered = false;
      states[site.siteId] = st;
      dirty = true;
      log("dungeon/castelo: timer de respawn expirou, área pode ser refeita:", site.siteId);
    }
    if (st.conquered) continue;
    if (!d.isChunkLoaded(site.arena)) continue;
    const visto = comGente.get(site.siteId);
    const abandonada = visto === undefined || now() - visto > LUTA_ESPERA;
    if (playersNear(d, site.arena, LUTA_RAIO).some(living)) comGente.set(site.siteId, now());
    let chefes: Entity[] = [];
    try {
      chefes = d.getEntities({ tags: [bossTag(site.siteId)] }).filter(living);
    } catch {}
    if (chefes.length && !abandonada) {
      // amigo que chega depois também conta
      const n = playersNear(d, site.arena, 32).filter(living).length;
      for (const c of chefes) ajustaGrupo(c, n);
      nevoa(site, chefes[0]);
      continue;
    }
    if (chefes.length) {
      recolhe(site, chefes);
      continue; // quem já está na arena o encontra na próxima passada
    }
    if (!playersNear(d, site.arena, site.radius).some(living)) continue;
    const grupo = Math.max(1, playersNear(d, site.arena, 32).length);
    const e = spawnMob(d, site.kind, site.arena, { tag: bossTag(site.siteId), hpmul: site.hpBoost ?? 1, couraca: site.hpBoost ? 3 : undefined, evento: site.elite ? "fendas:sala" : undefined });
    if (e) {
      if (site.elite) {
        // as proteções de chefe (não executa, não congela inteiro, não é puxado nem pregado): a faixa aqui, a família no evento
        e.setDynamicProperty(FAIXA_PROPRIA, "elite");
        e.setDynamicProperty("fendas:postmax", site.elite.postura); // antes do grupo, que multiplica
      }
      e.setDynamicProperty("fendas:grupo", 1);
      ajustaGrupo(e, grupo);
      e.addTag("fendas_boss_arena");
      nevoa(site, e);
      log("sala de chefe: spawn", site.siteId, site.kind, "@", Math.round(site.arena.x), Math.round(site.arena.z));
    }
  }
  if (dirty) worldSet("dungeon_boss_state", states);
}

/** Onde se acha cada arma especial: chefe da área -> armas que ele guarda (0.13.34). Toda arma de PROPRIAS mora em um só lugar. */
export const LAR_ESPECIAIS: Record<string, string[]> = {
  guardiao_gelo: ["fendas:ceifa_inverno", "fendas:gale_spear", "fendas:noctambula"],
  devorador_selva: ["fendas:rosa_negra", "fendas:asa_osso", "fendas:runic_axe"],
  verme_dunas: ["fendas:espinha_dragao", "fendas:punho_colosso", "fendas:sol_morto"],
  cleriga_corrompida: ["fendas:orgao", "fendas:coral_abissal", "fendas:dawn_mace", "fendas:asa_corvo", "fendas:colheita_estrelas"],
  rei_sitiado: ["fendas:celeste_sword", "fendas:estilhaco", "fendas:epitafio", "fendas:rei_partido"],
  capitao_bandido: ["fendas:goela_fornalha", "fendas:luvas_pistao"],
};
const CHANCE_ESPECIAL = 0.35;
/** primeira vitória no lugar: garantida; depois, por sorte. Não repete enquanto faltar alguma. */
export function especialDe(kind: string, ganhas: string[], R: { next(): number }): string | undefined {
  const lar = LAR_ESPECIAIS[kind];
  if (!lar) return undefined;
  if (lar.some((id) => ganhas.includes(id)) && R.next() >= CHANCE_ESPECIAL) return undefined;
  const faltam = lar.filter((id) => !ganhas.includes(id));
  const de = faltam.length ? faltam : lar;
  return de[Math.min(de.length - 1, Math.floor(R.next() * de.length))];
}

/** com a chave ligada, Cinza e pergaminho saem só do que o registro deixa sortear, de preferência o que `p` não tem */
export function randomRareReward(R: ReturnType<typeof rng>, p?: Player): ItemStack {
  const roll = R.next();
  if (roll < 0.35) {
    const ids = Object.keys(CUSTOM_WEAPONS).filter((id) => !propriaDe(id) && !GUARDADAS.has(id)); // as especiais têm lugar próprio
    return new ItemStack(R.pick(ids), 1);
  } else if (roll < 0.7) {
    const artIds = CONQUISTA.ligada ? cinzasPara(p) : Object.keys(SKILLS).filter((id) => SKILLS[id].art);
    const id = R.pick(artIds.length ? artIds : Object.keys(SKILLS));
    return makeAsh(id, ABILITIES.get(id)?.name ?? id);
  } else {
    const ids = CONQUISTA.ligada ? pergaminhosPara(p) : Object.keys(SKILLS).filter((id) => saiEmPergaminho(id));
    const id = R.pick(ids);
    return makeScroll(id, ABILITIES.get(id)?.name ?? id);
  }
}

function startBossDeathHook() {
  world.afterEvents.entityDie.subscribe((ev) => {
    const d = ev.deadEntity;
    let loc: Vector3;
    let tags: string[];
    try {
      tags = d.getTags();
      loc = d.location;
    } catch {
      return;
    }
    for (const [id, site] of bossSites) {
      if (!tags.includes(bossTag(id))) continue;
      setBossState(id, { conquered: true, conqueredAt: now() });
      const theDim = world.getDimension("overworld");
      const perto = playersNear(theDim, loc, 28);
      const players = premiados();
      avisaAusentes(perto, site.label);
      const R = rng((hashStr(id) ^ now()) >>> 0);
      for (const p of players) {
        const Rp = rng((hashStr(id + p.id) ^ now()) >>> 0);
        const premio = [randomRareReward(Rp, p)];
        const dados = getData(p);
        const arma = especialDe(site.kind, dados.especiais ?? [], Rp);
        if (arma) {
          msg(p, `§6Arma especial: §f${CUSTOM_WEAPONS[arma].name}`);
          // a primeira de cada uma é prêmio único; a repetida, por sorte, pode cair aos pés
          if (dados.especiais?.includes(arma)) premio.push(new ItemStack(arma, 1));
          else {
            (dados.especiais ??= []).push(arma);
            entregaUnico(p, "item:" + arma);
          }
        }
        const mat = materialDoChefe(site.kind);
        if (mat) {
          premio.push(new ItemStack(mat, MATERIAL_POR_VITORIA));
          msg(p, `§b${MATERIAIS_CHEFE[mat].nome} x${MATERIAL_POR_VITORIA}§7: o Ferreiro do Santuário sabe o que fazer com isto.`);
        }
        premioDoArtefato(p, site.kind);
        premioDaVarinha(p, site.kind);
        if (premioSupremo(p, site.kind)) msg(p, "§6Um saber raro chegou num pergaminho.");
        rewardItems(p, premio);
        // o aviso da conquista (quests/concede.ts) toma o lugar do título da área
        const conquistou = CONQUISTA.ligada && premioDoChefe(p, site.kind);
        if (!conquistou)
          try {
            showTitle(p, "§6Área conquistada", { subtitle: `§7${site.label} derrotado — a área poderá ser refeita em alguns dias`, fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 15 });
          } catch {}
        ensinaDoChefe(p, site.kind, 90); // depois do título da área ou da conquista
        sound(p.dimension, "random.levelup", p.location, 1, 1.1);
      }
      void R;
      const tema = CONQUISTA.ligada ? temaDe(id) : undefined;
      if (tema && players.length) {
        for (const p of players) if (!venceuAqui(p, id)) primeiraVez(p, marcaVitoria(id));
        const morte = { ...loc };
        system.run(() => poeBauDoFundo(id, site.arena, morte));
      }
      if (perto.length) broadcast(`§6${perto.map((p) => p.name).join(", ")} ${perto.length > 1 ? "derrotaram" : "derrotou"} ${site.label}!`);
      fx(theDim, "fendas:ring", { ...loc, y: loc.y + 0.2 }, { color: COL.sagrado, radius: 5, count: 40 });
    }
  });
}

// ---------------- o baú do fundo do salão (só com a chave ligada) ----------------
/** nasce quando o guardião cai e fica no lugar: quem o venceu leva uma habilidade do tema, uma vez */
const temaDe = (siteId: string) => THEMES.find((t) => siteId.startsWith(t.id + ":"));
const marcaVitoria = (siteId: string) => "v" + hashStr(siteId).toString(36);
const venceuAqui = (p: Player, siteId: string) => !!getData(p).premios?.includes(marcaVitoria(siteId));
const bausDoFundo = () => worldGet<Record<string, Vector3>>("dungeon_bau_fundo", {});
export const bauDoFundoDe = (siteId: string): Vector3 | undefined => bausDoFundo()[siteId];

/** encostado na parede do fundo, fora do caminho da luta; na sala antiga, num canto */
function* lugaresDoBau(siteId: string, arena: Vector3, morte: Vector3): Generator<Vector3> {
  const m = marcaSalao(siteId);
  if (m?.estado === "feito") {
    const S = m.salao!;
    for (const v of [MEIO, MEIO - 1])
      for (const u of [4, -4, 7, -7, 0]) yield { x: S.cx - u * S.dz + v * S.dx, y: S.y + 1, z: S.cz + u * S.dx + v * S.dz };
  }
  for (const de of [arena, morte])
    for (const r of [3, 2, 1, 0])
      for (const [dx, dz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) yield { x: Math.floor(de.x) + dx * r, y: Math.floor(de.y), z: Math.floor(de.z) + dz * r };
}

export function poeBauDoFundo(siteId: string, arena: Vector3, morte: Vector3): Vector3 | undefined {
  const d = dim();
  const todos = bausDoFundo();
  try {
    let q: Vector3 | undefined = todos[siteId];
    if (q && d.getBlock(q)?.typeId === "minecraft:chest") return q;
    q = undefined;
    for (const c of lugaresDoBau(siteId, arena, morte)) {
      const b = d.getBlock(c), chao = d.getBlock({ x: c.x, y: c.y - 1, z: c.z });
      if (!b?.isAir || !chao || chao.isAir || chao.isLiquid) continue;
      b.setType("minecraft:chest");
      q = c;
      break;
    }
    if (!q) {
      log("salão: sem lugar para o baú do fundo", siteId);
      return undefined;
    }
    todos[siteId] = q;
    worldSet("dungeon_bau_fundo", todos);
    fx(d, "fendas:column", { x: q.x + 0.5, y: q.y + 1, z: q.z + 0.5 }, { color: COL.sagrado, radius: 0.5, count: 14, speed: 1.6 });
    for (const p of playersNear(d, q, 32)) msg(p, "§eUm baú surgiu no fundo do salão.");
    return q;
  } catch (e) {
    log("salão: baú do fundo falhou", siteId, String(e));
    return undefined;
  }
}

const bauDoFundoEm = (q: Vector3) => Object.entries(bausDoFundo()).find(([, b]) => b.x === q.x && b.y === q.y && b.z === q.z)?.[0];

export function abreBauDoFundo(p: Player, siteId: string): "habilidade" | "compensacao" | "ja" | "fora" {
  const tema = temaDe(siteId);
  if (!tema || !venceuAqui(p, siteId)) {
    msg(p, "§7O baú não cede: só leva algo daqui quem venceu o guardião.");
    return "fora";
  }
  entregaDoLugar(p, tema.id.slice("dungeon_".length));
  const r = premioDoBau(p, "m" + hashStr(siteId).toString(36), listaDoLugar("masmorra", tema.id.slice("dungeon_".length) as Tema));
  if (r === "ja") msg(p, "§7Não há mais nada seu aqui.");
  return r;
}

const ehBauDoFundo = (b: { typeId: string; location: Vector3; dimension: Dimension }) =>
  CONQUISTA.ligada && b.typeId === "minecraft:chest" && isOverworld(b.dimension) ? bauDoFundoEm(b.location) : undefined;
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  const siteId = ehBauDoFundo(ev.block);
  if (!siteId) return;
  ev.cancel = true;
  const p = ev.player;
  if (ev.isFirstEvent) system.run(() => void (p.isValid && abreBauDoFundo(p, siteId)));
});
world.beforeEvents.playerBreakBlock.subscribe((ev) => {
  if (ehBauDoFundo(ev.block)) ev.cancel = true;
});
world.beforeEvents.explosion.subscribe((ev) => {
  if (!CONQUISTA.ligada) return;
  const todos = ev.getImpactedBlocks();
  const fica = todos.filter((b) => !ehBauDoFundo(b));
  if (fica.length !== todos.length) ev.setImpactedBlocks(fica);
});

function discoveryTick() {
  for (const p of world.getAllPlayers()) {
    if (!isOverworld(p.dimension)) continue;
    const d = getData(p);
    if (!d.discoveries) d.discoveries = [];
    for (const [id, site] of discoverySites) {
      if (d.discoveries.includes(id)) continue;
      if (distXZ(p.location, site.center) > 48 || Math.abs(p.location.y - site.center.y) > 40) continue;
      d.discoveries.push(id);
      markDirty(p);
      try {
        showTitle(p, "§e§lNOVA ÁREA DESCOBERTA", { subtitle: `§f${site.label}`, fadeInDuration: 12, stayDuration: 55, fadeOutDuration: 18 });
      } catch {}
      sound(p.dimension, "random.levelup", p.location, 0.7, 1.4);
      log("descoberta:", p.name, "->", site.label);
    }
  }
}

/** registro genérico de "como recriar bossSite/discoverySite ao religar" por tipo de
 *  estrutura — world/castles.ts usa o mesmo mecanismo para castelo/forte/torre. */
export type RestoreFn = (center: Vector3, siteId: string) => void;
const restoreHandlers = new Map<string, RestoreFn>();
export function registerRestoreHandler(typeId: string, fn: RestoreFn) {
  restoreHandlers.set(typeId, fn);
}

/** reconstrói bossSites/discoverySites a partir dos sítios já persistidos (placement.ts) —
 *  chamado uma vez no boot, já que os Map em memória não sobrevivem a um restart. */
function rebuildFromPersistedSites() {
  for (const rec of structureSites()) {
    if (rec.status !== "done" || !rec.center) continue;
    const fn = restoreHandlers.get(rec.type);
    if (fn) fn(rec.center, `${rec.type}:${rec.rx},${rec.rz}`);
  }
}

// ================================================================================
// SALÃO DO CHEFE (desenhos em arenas.ts)
// ================================================================================
/** o que foi feito com a sala do chefe de cada masmorra; sem registro = sala antiga, ainda por ampliar */
export interface MarcaSalao {
  estado: "obra" | "feito" | "recusado";
  salao?: Salao;
  motivo?: string;
}
export const marcaSalao = (siteId: string) => worldGet<MarcaSalao | undefined>("dungeon_salao:" + siteId, undefined);
function marca(siteId: string, m: MarcaSalao) {
  worldSet("dungeon_salao:" + siteId, m);
  if (m.estado === "feito") worldSet("dungeon_porta:" + siteId, portaDe(m.salao!));
}
/** entrada do salão (3 × 4), para a porta de névoa; undefined = sala sem salão */
export const portaDaArena = (siteId: string) => worldGet<Porta | undefined>("dungeon_porta:" + siteId, undefined);
/** cantos mínimo e máximo do espaço livre do salão; undefined = sala sem salão */
export function limitesDaArena(siteId: string): { min: Vector3; max: Vector3 } | undefined {
  const m = marcaSalao(siteId);
  if (m?.estado !== "feito") return undefined;
  const tema = THEMES.find((t) => siteId.startsWith(t.id + ":"));
  return tema && limitesDe(m.salao!, TEMAS_SALAO[tema.id].altura);
}

/** espera (sem travar) a área da obra carregar, criando uma área própria se a de quem chamou não alcançou */
function* comArea(dim: Dimension, id: string, vols: [Vector3, Vector3][], obra: () => Generator<void, void, void>): Generator<void, boolean, void> {
  const xs = vols.flatMap(([a, b]) => [a.x, b.x]), zs = vols.flatMap(([a, b]) => [a.z, b.z]);
  const de = { x: Math.min(...xs), y: vols[0][0].y, z: Math.min(...zs) };
  const ate = { x: Math.max(...xs), y: vols[0][1].y, z: Math.max(...zs) };
  const carregada = () => {
    for (let x = de.x; x < ate.x + 16; x += 16)
      for (let z = de.z; z < ate.z + 16; z += 16) if (!dim.isChunkLoaded({ x: Math.min(x, ate.x), y: de.y, z: Math.min(z, ate.z) })) return false;
    return true;
  };
  const area = "fendas_salao_" + id.replace(/[^a-z0-9]/gi, "_");
  let criada = false;
  if (!carregada()) {
    try {
      world.tickingAreaManager.createTickingArea(area, { dimension: dim, from: de, to: ate }).catch((e) => log("salão: área não criada", id, String(e)));
      criada = true;
    } catch (e) {
      log("salão: área não criada", id, String(e));
    }
    const limite = system.currentTick + 400;
    while (!carregada() && system.currentTick < limite) yield;
  }
  const ok = carregada();
  if (ok) yield* obra();
  else log("salão: FALHA, área não carregou; nada foi construído", id, JSON.stringify(de), JSON.stringify(ate));
  if (criada) {
    try {
      world.tickingAreaManager.removeTickingArea(area);
    } catch {}
  }
  return ok;
}

/** salões de chefe já abertos, para a luz deles (world/lugares_luz.ts) */
export function saloesFeitos(): { tema: string; salao: Salao }[] {
  return [...bossSites.keys()].flatMap((id) => {
    const m = marcaSalao(id), t = temaDe(id);
    return t && m?.estado === "feito" ? [{ tema: t.id.slice("dungeon_".length), salao: m.salao! }] : [];
  });
}

function registraChefe(siteId: string, theme: DungeonTheme, arena: Vector3, radius: number) {
  registerBossSite({ siteId, kind: theme.miniboss, label: theme.displayName, arena, radius, hpBoost: theme.hpBoost, elite: theme.elite });
  worldSet("dungeon_arena:" + siteId, arena); // para o chefe continuar existindo depois de reiniciar o servidor
}

/** masmorras com a sala antiga (8 × 8), esperando alguém chegar perto para ganhar o salão */
const antigas = new Map<string, DungeonTheme>();
const ampliando = new Set<string>();
/** tick a partir do qual vale tentar de novo uma ampliação adiada */
const adiado = new Map<string, number>();
const PERTO_PARA_AMPLIAR = 28;

/** a sala antiga vira antecâmara: o salão vai para o lado em que o terreno é todo natural.
 *  Faz uma vez só; se nenhum lado for seguro, fica como está. */
export async function ampliaSala(siteId: string, theme: DungeonTheme): Promise<MarcaSalao | undefined> {
  const d = dim();
  const site = bossSites.get(siteId);
  if (!site || ampliando.has(siteId)) return undefined;
  ampliando.add(siteId);
  bossSites.delete(siteId); // durante a obra o chefe não nasce
  const T = TEMAS_SALAO[theme.id];
  let m = marcaSalao(siteId);
  let arena = site.arena;
  let raio = site.radius;
  try {
    if (m?.estado !== "obra") {
      const ax = Math.floor(arena.x), az = Math.floor(arena.z), y = Math.floor(arena.y) - 1;
      const o = { x: ax - Math.floor(CELL / 2), z: az - Math.floor(CELL / 2) };
      const propria = (p: Vector3) => p.x >= o.x && p.x <= o.x + CELL && p.z >= o.z && p.z <= o.z + CELL && p.y >= y && p.y <= y + H;
      const R = rng(hashStr(siteId + ":salao"));
      const lados = DIRS.map(([dx, dz]) => ({ dx, dz, k: R.next() })).sort((a, b) => a.k - b.k);
      let motivo = "";
      let adiar = "";
      m = undefined;
      busca: for (let passo = 0; passo <= 30; passo += 3)
        for (const { dx, dz } of lados) {
          const dist = distMinima(dx, dz) + passo;
          const S: Salao = { cx: ax + dx * dist, cz: az + dz * dist, y, dx, dz, dist };
          const xs = volumes(S, T).flatMap(([a, b]) => [a.x, b.x]), zs = volumes(S, T).flatMap(([a, b]) => [a.z, b.z]);
          let achou: string | undefined;
          await withArea(d, "fendas_exame_salao", { x: Math.min(...xs), y: y - 1, z: Math.min(...zs) }, { x: Math.max(...xs), y: y + T.altura + 2, z: Math.max(...zs) }, async () => {
            await awaitJob(
              (function* () {
                achou = yield* examina(d, T, S, propria);
              })()
            );
          });
          const gente = world.getAllPlayers().some((p) => isOverworld(p.dimension) && Math.abs(p.location.x - S.cx) <= 13 && Math.abs(p.location.z - S.cz) <= 13 && Math.abs(p.location.y - y - 5) <= 8);
          if (achou === "" && !gente) {
            m = { estado: "obra", salao: S };
            break busca;
          }
          // lugar bom com gente dentro, ou área sem carregar: não é recusa, tenta outra vez depois
          if (achou === "") adiar = "jogador dentro do lugar da obra";
          else if (achou === undefined || achou.startsWith("área não carregada")) adiar = achou ?? "exame não terminou";
          else motivo = achou;
        }
      if (!m && adiar) {
        adiado.set(siteId, system.currentTick + 600);
        log("salão: ampliação adiada", siteId, adiar);
        return undefined;
      }
      if (!m) {
        m = { estado: "recusado", motivo };
        marca(siteId, m);
        antigas.delete(siteId);
        log("salão: sala antiga mantida como está (sem lugar seguro)", siteId, motivo);
        return m;
      }
      marca(siteId, m); // obra interrompida continua no mesmo lugar depois de reiniciar
    }
    const S = m.salao!;
    let ok = false;
    await awaitJob(
      (function* () {
        ok = yield* comArea(d, siteId, volumes(S, T), () => obraSalao(d, T, S, (a, e) => log(a, siteId, e)));
      })()
    );
    if (!ok) return undefined;
    arena = arenaDe(S);
    raio = SALAO_RAIO;
    m = { estado: "feito", salao: S };
    marca(siteId, m);
    antigas.delete(siteId);
    log("salão: sala antiga ampliada", siteId, "@", S.cx, S.y, S.cz);
    return m;
  } finally {
    registraChefe(siteId, theme, arena, raio);
    ampliando.delete(siteId);
  }
}

/** para os testes: põe uma sala antiga na fila de ampliação, como o boot faz */
export function registraSalaAntiga(siteId: string, theme: DungeonTheme, arena: Vector3) {
  registraChefe(siteId, theme, arena, 6);
  antigas.set(siteId, theme);
}

function ampliaTick() {
  const d = dim();
  for (const [id, theme] of antigas) {
    const site = bossSites.get(id);
    if (!site || ampliando.has(id) || isBossConquered(id) || system.currentTick < (adiado.get(id) ?? 0)) continue;
    if (!d.isChunkLoaded(site.arena)) continue;
    if (!playersNear(d, site.arena, PERTO_PARA_AMPLIAR).some(living)) continue;
    if (d.getEntities({ tags: [bossTag(id)] }).some(living)) continue; // luta em andamento
    void ampliaSala(id, theme).catch((e) => log("salão: ampliação falhou", id, String(e)));
    return; // uma obra por vez
  }
}

export function startStructureSystems() {
  rebuildFromPersistedSites();
  startBossDeathHook();
  system.runInterval(() => {
    try {
      bossTick();
    } catch (e) {
      log("boss site tick falhou", String(e));
    }
  }, 40);
  system.runInterval(() => {
    try {
      discoveryTick();
    } catch (e) {
      log("discovery tick falhou", String(e));
    }
  }, 30);
  system.runInterval(() => {
    try {
      ampliaTick();
    } catch (e) {
      log("salão: tick falhou", String(e));
    }
  }, 40);
}

// ================================================================================
// TEMAS DE DUNGEON (ver docs/concept/estruturas.md §4)
// ================================================================================
interface Palette {
  wall: string;
  floor: string;
  accent: string;
  light: string;
}
export interface DungeonTheme {
  id: string;
  displayName: string;
  biomePrefer: string[];
  biomeAvoid?: string[];
  palette: Palette;
  miniboss: string; // chave em MOBS
  hpBoost?: number;
  elite?: { postura: number };
  mobPool: string[]; // roster de inimigos.ts + vanilla (MOBS) para as salas de combate
  trapBlock: string; // bloco de perigo usado nas salas de armadilha
  /** vegetação rasteira em volta da entrada (a entrada em si é desenhada em art/vilas/<tema>.py) */
  plants: [string, number][];
}

export const THEMES: DungeonTheme[] = [
  {
    id: "dungeon_cripta_neve",
    displayName: "Cripta de Neve",
    biomePrefer: ["snow", "frozen", "ice", "taiga", "cold"],
    biomeAvoid: ["desert", "jungle", "savanna"],
    palette: { wall: "minecraft:packed_ice", floor: "minecraft:blue_ice", accent: "minecraft:deepslate_bricks", light: "minecraft:sea_lantern" },
    miniboss: "guardiao_gelo",
    mobPool: ["arqueiro_partido", "esqueleto_ruina"],
    trapBlock: "minecraft:powder_snow",
    plants: [["minecraft:short_grass", 0.05]],
  },
  {
    id: "dungeon_templo_selva",
    displayName: "Templo da Selva",
    biomePrefer: ["jungle"],
    biomeAvoid: ["desert", "snow", "frozen", "ice"],
    palette: { wall: "minecraft:mossy_cobblestone", floor: "minecraft:chiseled_stone_bricks", accent: "minecraft:cracked_stone_bricks", light: "minecraft:shroomlight" },
    miniboss: "devorador_selva",
    mobPool: ["morto_ruina", "andarilho"],
    trapBlock: "minecraft:cobweb",
    plants: [["minecraft:fern", 6], ["minecraft:short_grass", 4]],
  },
  {
    id: "dungeon_mina_deserto",
    displayName: "Mina do Deserto",
    biomePrefer: ["desert"],
    biomeAvoid: ["jungle", "snow", "frozen", "ice", "swamp"],
    palette: { wall: "minecraft:sandstone", floor: "minecraft:smooth_sandstone", accent: "minecraft:chiseled_sandstone", light: "minecraft:ochre_froglight" },
    miniboss: "verme_dunas",
    hpBoost: 11, // verme_dunas não é miniboss "oficial" em enemies.ts — reforçado para guardar a sala final: 370 de vida
    elite: { postura: 340 }, // barra 680, como o Guardião de Gelo; o Verme do deserto segue comum
    mobPool: ["esqueleto_ruina", "morto_ruina"],
    trapBlock: "minecraft:suspicious_sand",
    plants: [["minecraft:deadbush", 1]],
  },
  {
    id: "dungeon_cripta_afundada",
    displayName: "Cripta Afundada",
    biomePrefer: ["swamp", "dark_forest", "forest", "plains"], // última opção: tema genérico que aceita quase qualquer bioma seco
    palette: { wall: "minecraft:mud_bricks", floor: "minecraft:packed_mud", accent: "minecraft:deepslate_bricks", light: "minecraft:verdant_froglight" },
    miniboss: "cleriga_corrompida",
    mobPool: ["cultista_iniciado", "fanatico_adaga"],
    trapBlock: "minecraft:magma",
    plants: [["minecraft:fern", 4], ["minecraft:short_grass", 4], ["minecraft:brown_mushroom", 1], ["minecraft:blue_orchid", 1]],
  },
];

// ================================================================================
// CONSTRUÇÃO DO GRAFO SUBTERRÂNEO (versão compacta do montador de expedicao.ts)
// ================================================================================
function cellOrigin(floorOrigin: Vector3, r: { i: number; j: number }, y: number): Vector3 {
  return { x: floorOrigin.x + r.i * CELL, y, z: floorOrigin.z + r.j * CELL };
}
function doorBox(o: Vector3, d: Dir): [Vector3, Vector3] {
  switch (d) {
    case "N":
      return [{ x: o.x + 3, y: o.y + 1, z: o.z }, { x: o.x + 5, y: o.y + 2, z: o.z }];
    case "S":
      return [{ x: o.x + 3, y: o.y + 1, z: o.z + CELL }, { x: o.x + 5, y: o.y + 2, z: o.z + CELL }];
    case "W":
      return [{ x: o.x, y: o.y + 1, z: o.z + 3 }, { x: o.x, y: o.y + 2, z: o.z + 5 }];
    default:
      return [{ x: o.x + CELL, y: o.y + 1, z: o.z + 3 }, { x: o.x + CELL, y: o.y + 2, z: o.z + 5 }];
  }
}

function box(dim: Dimension, a: Vector3, b: Vector3, id: string) {
  try {
    dim.fillBlocks(new BlockVolume(a, b), id);
  } catch (e) {
    log("masmorra: bloco não posto", id, `${a.x},${a.y},${a.z}`, String(e));
  }
}

interface RoomInfo {
  type: RoomType;
  center: Vector3;
  floor: number;
}

export function* buildDRoom(dim: Dimension, floorOrigin: Vector3, y: number, r: DRoom, theme: DungeonTheme, R: ReturnType<typeof rng>, out: RoomInfo[], floorIdx: number, structCenter: Vector3): Generator<void, void, void> {
  const o = cellOrigin(floorOrigin, r, y);
  const P = theme.palette;
  box(dim, o, { x: o.x + CELL, y: o.y + H, z: o.z + CELL }, P.wall);
  yield;
  box(dim, { x: o.x + 1, y: o.y + 1, z: o.z + 1 }, { x: o.x + CELL - 1, y: o.y + H - 1, z: o.z + CELL - 1 }, "minecraft:air");
  box(dim, { x: o.x + 1, y: o.y, z: o.z + 1 }, { x: o.x + CELL - 1, y: o.y, z: o.z + CELL - 1 }, P.floor);
  for (const [dx, dz] of [[2, 2], [CELL - 3, 2], [2, CELL - 3], [CELL - 3, CELL - 3]]) dim.setBlockType({ x: o.x + dx, y: o.y + H - 1, z: o.z + dz }, P.light);
  for (const d of r.doors) {
    const [a, b] = doorBox(o, d);
    box(dim, a, b, "minecraft:air");
  }
  const c = { x: o.x + Math.floor(CELL / 2), y: o.y, z: o.z + Math.floor(CELL / 2) };
  switch (r.type) {
    case "armadilha":
      // o piso da sala tem um bloco só, com caverna possível embaixo: placa e areia suspeita caíam
      box(dim, { x: c.x - 1, y: o.y - 1, z: c.z - 1 }, { x: c.x + 1, y: o.y - 1, z: c.z + 1 }, P.wall);
      if (R.chance(0.5)) {
        box(dim, { x: c.x - 1, y: o.y, z: c.z - 1 }, { x: c.x + 1, y: o.y, z: c.z + 1 }, theme.trapBlock);
      } else {
        try {
          dim.setBlockType({ x: c.x, y: o.y + 1, z: c.z - 2 }, "minecraft:dispenser");
          dim.getBlock({ x: c.x, y: o.y + 1, z: c.z - 2 })?.getComponent("minecraft:inventory")?.container?.setItem(0, new ItemStack("minecraft:arrow", 64));
          dim.setBlockType({ x: c.x, y: o.y, z: c.z }, "minecraft:stone_pressure_plate");
        } catch {}
      }
      break;
    case "tesouro": {
      try {
        dim.setBlockType(c, "minecraft:chest");
        const inv = dim.getBlock(c)?.getComponent("minecraft:inventory")?.container;
        if (inv) {
          inv.addItem(new ItemStack("fendas:pena_celeste", 4 + R.int(0, 6)));
          inv.addItem(new ItemStack(R.pick(["minecraft:iron_ingot", "minecraft:gold_ingot", "minecraft:emerald"]), R.int(1, 5)));
          if (R.chance(0.22)) inv.addItem(randomRareReward(R));
        }
      } catch {}
      recordChest(structCenter);
      fx(dim, "fendas:column", { ...c, y: c.y + 1 }, { color: COL.sagrado, radius: 0.5, count: 14, speed: 1.6 });
      break;
    }
    case "arena":
      box(dim, { x: c.x - 1, y: o.y, z: c.z - 1 }, { x: c.x + 1, y: o.y, z: c.z + 1 }, P.accent);
      break;
    default:
      break;
  }
  out.push({ type: r.type, center: { x: c.x + 0.5, y: o.y + 1, z: c.z + 0.5 }, floor: floorIdx });
  yield;
}

/** poço com escada de mão entre dois pisos. `yFloor` = bloco de piso de cima (o poço o atravessa), `yRoof` = teto da
 *  sala de baixo, `yBottom` = piso da sala de baixo. A escada fica em x-1, sempre com um bloco atrás (x-2). */
function* digShaft(dim: Dimension, at: Vector3, yFloor: number, yRoof: number, yBottom: number, P: Palette): Generator<void, void, void> {
  const x = Math.floor(at.x);
  const z = Math.floor(at.z);
  // camisa de pedra no trecho entre os dois andares: sem terra, água ou caverna aparecendo
  if (yFloor - 1 >= yRoof) box(dim, { x: x - 2, y: yRoof, z: z - 1 }, { x: x + 2, y: yFloor - 1, z: z + 1 }, P.wall);
  box(dim, { x: x - 2, y: yBottom + 1, z }, { x: x - 2, y: yRoof, z }, P.accent); // coluna que segura a escada na sala
  // placa de armadilha em cima do poço cairia como item solto
  for (let k = x - 1; k <= x + 1; k++)
    try {
      if (dim.getBlock({ x: k, y: yFloor + 1, z })?.typeId === "minecraft:stone_pressure_plate") dim.setBlockType({ x: k, y: yFloor + 1, z }, "minecraft:air");
    } catch {}
  box(dim, { x: x - 1, y: yBottom + 1, z }, { x: x + 1, y: yFloor, z }, "minecraft:air");
  const ladder = BlockPermutation.resolve("minecraft:ladder", { facing_direction: 5 }); // apoiada no bloco a oeste
  for (let y = yFloor; y > yBottom; y--) {
    try {
      dim.setBlockPermutation({ x: x - 1, y, z }, ladder);
    } catch {}
  }
  yield;
}

/** patamar da escadaria: bloco de piso 5 abaixo do chão (ver `landing` nos marcos das entradas) */
const LANDING_FLOOR = 5;
/** as entradas têm 6 camadas enterradas: o teto do 1º andar fica logo abaixo delas */
const FIRST_FLOOR_DEPTH = 6 + 1 + H;

/** planta da última construção de cada sítio (nesta sessão), para os testes */
export interface Planta {
  salas: { x: number; z: number; y: number }[];
  salao: Salao;
  /** onde se chega ao andar do chefe (pé da escada) */
  chegada: Vector3;
}
export const plantas = new Map<string, Planta>();

export function* buildDungeon(dim: Dimension, center: Vector3, siteId: string, theme: DungeonTheme): Generator<void, void, void> {
  const R = rng(hashStr(siteId));
  clearStaleSitesNear(center, 90);
  resetChestCount(center);
  const surfY = Math.floor(center.y) - 1;
  const base = { x: Math.floor(center.x), y: surfY, z: Math.floor(center.z) };
  const arte = theme.id.slice("dungeon_".length);
  yield* buildLayout(dim, center, VILA_LAYOUTS[arte], { seed: hashStr(siteId), rnd: () => R.next(), plants: theme.plants, loot: {}, fillChest: () => {} });
  const luzes = acenderVila(dim, center, arte) + (yield* reforcarLuzes(dim, center, VILA_LAYOUTS[arte]));
  const noMundo = (m: Marco): Vector3 => ({ x: base.x + m.dx, y: surfY + m.dy, z: base.z + m.dz });
  for (const m of MARCOS[arte].chests) {
    const inv = dim.getBlock(noMundo(m))?.getComponent("minecraft:inventory")?.container;
    if (!inv) {
      log(`dungeon ${theme.id}: baú da entrada não encontrado`, JSON.stringify(noMundo(m)));
      continue;
    }
    inv.setItem(R.int(0, 12), new ItemStack("minecraft:torch", R.int(4, 10)));
    inv.setItem(R.int(13, 26), new ItemStack("minecraft:bread", R.int(2, 4)));
    recordChest(center);
  }

  const floors = R.int(2, 3);
  const rooms: RoomInfo[] = [];
  // cavados só no fim: a sala de baixo é construída depois e taparia o poço
  const shafts: { at: Vector3; yFloor: number; yRoof: number; yBottom: number }[] = [];
  // a 1ª sala fica centrada no poço (antes ele caía na quina da parede)
  const half = Math.floor(CELL / 2);
  let floorOriginWorld: Vector3 = { x: base.x - half, y: 0, z: base.z - half };
  let floorY = surfY - FIRST_FLOOR_DEPTH;
  const firstFloorY = floorY;

  const salas: Planta["salas"] = [];
  let salao: Salao | undefined;
  let chegada: Vector3 = base;
  for (let f = 0; f < floors; f++) {
    const isLast = f === floors - 1;
    const { salas: drooms, fim } = montaAndar(R, isLast);
    for (const r of drooms) {
      yield* buildDRoom(dim, floorOriginWorld, floorY, r, theme, R, rooms, f, center);
      const o = cellOrigin(floorOriginWorld, r, floorY);
      salas.push({ x: o.x, z: o.z, y: floorY });
    }
    const last = drooms[fim]; // sempre o fim do caminho principal (nunca o ramo)
    const lastWorld = cellOrigin(floorOriginWorld, last, floorY);
    const lastCenter = { x: lastWorld.x + Math.floor(CELL / 2), y: floorY, z: lastWorld.z + Math.floor(CELL / 2) };
    if (!isLast) {
      // o andar do chefe fica mais fundo: o salão é alto e não pode entrar nas salas de cima
      const nextFloorY = floorY - (f === floors - 2 ? QUEDA_SALAO : H + 2);
      shafts.push({ at: lastCenter, yFloor: floorY, yRoof: nextFloorY + H, yBottom: nextFloorY });
      floorOriginWorld = { x: lastWorld.x, y: 0, z: lastWorld.z };
      floorY = nextFloorY;
    } else {
      // salão do chefe ao lado do andar; registra o sítio (spawn/respawn cuidados por startStructureSystems)
      const T = TEMAS_SALAO[theme.id];
      const S = planejaSalao(drooms, fim, floorOriginWorld, floorY, base, R);
      salao = { cx: S.cx, cz: S.cz, y: S.y, dx: S.dx, dz: S.dz, dist: S.dist };
      chegada = { x: floorOriginWorld.x + Math.floor(CELL / 2), y: floorY + 1, z: floorOriginWorld.z + Math.floor(CELL / 2) };
      const feito = yield* comArea(dim, siteId, volumes(salao, T), () => obraSalao(dim, T, salao!, (a, e) => log(a, siteId, e)));
      if (feito) {
        marca(siteId, { estado: "feito", salao });
        antigas.delete(siteId);
        registraChefe(siteId, theme, arenaDe(salao), SALAO_RAIO);
      } else {
        // fica a antecâmara como sala de chefe e a ampliação tenta de novo quando alguém chegar
        marca(siteId, { estado: "obra", salao });
        registraSalaAntiga(siteId, theme, { x: lastCenter.x + 0.5, y: floorY + 1, z: lastCenter.z + 0.5 });
      }
    }
  }
  plantas.set(siteId, { salas, salao: salao!, chegada });
  // conecta a entrada de superfície até a primeira sala
  shafts.push({ at: base, yFloor: surfY - LANDING_FLOOR, yRoof: firstFloorY + H, yBottom: firstFloorY });
  for (const q of shafts) yield* digShaft(dim, q.at, q.yFloor, q.yRoof, q.yBottom, theme.palette);
  for (const m of MARCOS[arte].guards) {
    const g = noMundo(m);
    spawnMob(dim, R.pick(theme.mobPool), { x: g.x + 0.5, y: g.y, z: g.z + 0.5 }, { tag: "fendas_dungeon_mob:" + siteId });
  }

  // povoa salas de combate/armadilha com o roster do tema (inimigos.ts + vanilla via MOBS)
  for (const ri of rooms) {
    if (ri.type === "combate") {
      const n = 1 + R.int(0, 2);
      for (let k = 0; k < n; k++) {
        const a = R.next() * Math.PI * 2;
        const pt = { x: ri.center.x + Math.cos(a) * 2.5, y: ri.center.y, z: ri.center.z + Math.sin(a) * 2.5 };
        spawnMob(dim, R.pick(theme.mobPool), pt, { tag: "fendas_dungeon_mob:" + siteId });
      }
    } else if (ri.type === "armadilha" && R.chance(0.5)) {
      spawnMob(dim, R.pick(theme.mobPool), ri.center, { tag: "fendas_dungeon_mob:" + siteId });
    }
  }
  registerDiscoverySite(siteId, theme.displayName, { x: base.x + 0.5, y: base.y, z: base.z + 0.5 });
  log(`dungeon ${theme.id} (${siteId}) montada: ${floors} andar(es), ${rooms.length} salas, ${luzes} luzes`);
}

function restoreDungeon(center: Vector3, siteId: string, theme: DungeonTheme) {
  // no restore do boot a estrutura já existe no mundo — só precisamos recriar os registros
  // em memória; os offsets abaixo têm que bater com os usados em buildDungeon() acima.
  const base = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
  registerDiscoverySite(siteId, theme.displayName, { x: base.x + 0.5, y: base.y, z: base.z + 0.5 });
  const arena = worldGet<Vector3 | undefined>("dungeon_arena:" + siteId, undefined);
  if (!arena) return;
  const m = marcaSalao(siteId);
  if (m?.estado === "feito") registraChefe(siteId, theme, arena, SALAO_RAIO);
  else if (m?.estado === "recusado") registraChefe(siteId, theme, arena, 6);
  else registraSalaAntiga(siteId, theme, arena);
}

for (const theme of THEMES) {
  registerStructureType({
    id: theme.id,
    group: "dungeon_overworld",
    regionSize: 900,
    triggerRadius: 140,
    footprint: VILA_LAYOUTS[theme.id.slice("dungeon_".length)].footprint, // só o que é nivelado
    loadRadius: 96, // salas derivam entre andares e o salão do chefe fica ao lado do último (até ~85)
    biomePrefer: theme.biomePrefer,
    biomeAvoid: theme.biomeAvoid,
    build: (dim, center, siteId) => buildDungeon(dim, center, siteId, theme),
  });
  registerRestoreHandler(theme.id, (center, siteId) => restoreDungeon(center, siteId, theme));
}

export { forceGenerateStructure };
