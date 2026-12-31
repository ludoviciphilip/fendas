// ======================= INIMIGOS DO MUNDO VIVO (v0.11) =======================
// IA de combate "souls-like" (telegrafia) para os 12 inimigos do Overworld gerados por
// `scripts/art_enemies.py` (ver docs/concept/inimigos_impl.md): cada inimigo tem a
// propriedade de entidade `fendas:acao` (int) lida por uma animation controller no RP
// (windup -> attack -> recovery -> volta a 0 sozinha); o SCRIPT é quem decide quando
// trocar esse valor e quem aplica o dano de verdade (os BPs têm `minecraft:attack.damage`
// zerado de propósito — ver art_enemies.py — para o vanilla só cuidar de perseguir/mirar,
// nunca bater em dobro com o golpe scriptado).
//
// Dano real passa por `dealDamage()` (= `Entity.applyDamage`), que cai no MESMO
// `beforeEvents.entityHurt` de combat/combat.ts usado pelo resto do jogo: aplica a
// redução de armadura do jogador, os multiplicadores `fendas:dmgmul` (setados por
// `spawnMob`), e — o que mais importa aqui — a janela de esquiva perfeita/esquiva normal
// (`DODGEABLE`/`PERFECT_WINDOW`) continua funcionando contra esses golpes, exatamente como
// contra qualquer outro mob.
//
// Durações das clips: idealmente deveriam ser lidas de `animation_length` nos JSONs de RP
// gerados por `art_enemies.py` (como blade_paths.ts faz para o player), mas o script não
// lê arquivos do RP em runtime; os valores abaixo foram copiados manualmente das mesmas
// chamadas `rise+hold+fall` do Python (ver trapezoid_len em art_enemies.py) — se o Python
// mudar os tempos de uma clip, ATUALIZAR AQUI TAMBÉM (comentado o par rise/hold/fall de
// origem em cada entrada para facilitar).
import { lutaPerto } from "../boss/nevoa";
import { ganchos } from "../magia/ganchos_adivinha";
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { LAMINAS } from "./laminas";
import { antiaereo } from "../boss/antiaereo";
import { lutaRei, morreRei } from "../boss/rei_sitiado";
import { lutaCapitao, morreCapitao, orfaoDoCapitao } from "../boss/capitao";
import { lutaCleriga, morreCleriga } from "../boss/cleriga";
import { lutaGuardiao, morreGuardiao } from "../boss/guardiao";
import { lutaDevorador, morreDevorador } from "../boss/devorador";
import { getMarks } from "../combat/combat";
import { basisFromYaw, isOverworld, COL, RGBA, alive, dealDamage, distXZ, fx, living, log, msg, now, particle, playersNear, rand, ring, showTitle, sound, sub, zonasSemSpawn } from "../core/util";
import { defendeu, golpe } from "../combat/guarda_dados";
import { launch } from "../combat/projectiles";
import { bola, clarao, elementoDe, estouro } from "../magia/feiticos";
import { guardaDe, paira } from "./guardioes";
import { spawnMob } from "../realm/mobs";
import { forceGenerateStructure, SPAWN_PROTECT_DIST } from "./placement";
import { allVillages } from "./villages";
import { DISSIDENTES } from "./dissidentes_dados";
import { MANTO, freios } from "../magia/freios";
import { chamarizes, ganchosInimigo, iscas, provocados } from "../magia/seguidores";
import { Marca, ancora, atira, desisteMarca, giroAncora, lancaBrasa, limpaDe, linhaLivre, marcaVez, ondaSino, prepara, startFamilias, temVez, varre, vooDe, bateaPorta } from "./familias";
import { baixaGuarda, esqueceGuarda, passoGuarda, startGuardaInimigos, tentaGuarda } from "./guarda_inimigos";

const T = (s: number) => Math.round(s * 20); // segundos -> ticks

type MoveKind = "melee" | "ranged" | "aoe" | "pull" | "arco" | "varre" | "onda" | "linha";
interface Move {
  acaoWindup: number;
  acaoAttack: number;
  acaoRecovery?: number; // se a entidade não tiver clip de recovery dedicada, fica sem
  windup: number; // ticks
  attack: number;
  recovery: number; // 0 se não houver
  kind: MoveKind;
  range: number; // alcance de ativação/dano
  dmg: number;
  radius?: number; // aoe
  /** ticks de cada impacto depois do início do golpe (padrão: um só, a 40%) */
  impactos?: number[];
  /** impulso na direção do alvo quando o golpe começa (investidas) */
  avanca?: number;
  minPhase?: number; // só disponível a partir dessa fase (fendas:fase)
  cd: number; // cooldown pós-recovery até poder agir de novo
  color: RGBA;
  /** não começa com o alvo a menos disto */
  min?: number;
}
interface EnemyAI {
  aggro: number;
  moves: Move[];
  hitAcao: number;
  deathAcao?: number; // se existir valor dedicado no controller (nem todos têm)
  maxPhase?: number; // bosses/miniboss com fendas:fase
  // fracoes de HP (effectiveMax) em que a fase troca, em ordem: phaseHpCut[0] -> fase 1,
  // phaseHpCut[1] -> fase 2, etc. Setado via SCRIPT a cada tick (ver aiTick) em vez de
  // confiar no minecraft:environment_sensor do BP: inimigos totalmente scriptados não têm
  // nenhum minecraft:behavior.* rodando o "AI brain" que o environment_sensor depende pra
  // avaliar -- bug real achado no QA (HP cai abaixo do limiar, fendas:fase nunca muda).
  phaseHpCut?: number[];
  miniboss?: boolean;
  boss?: boolean;
  /** só começa o golpe com o alvo ao alcance (os antigos golpeiam o ar de longe) */
  paciente?: boolean;
  /** corre até o alvo e golpeia no fim (acao 6 preparo, 7 corrida, 8 golpe); tempos em ticks */
  investida?: { min: number; max: number; start: number; dura: number; cd: number; vel: number; hit: number; impacto: number; golpe: Move };
  /** flutua: o script o leva até a altura do alvo (a navegação de voo o largava no alto) */
  paira?: boolean;
  burrow?: boolean; // verme_dunas: fica "enterrado" (invisível) longe de jogadores
  pull?: boolean; // devorador_selva: puxa o alvo no attack
  // v0.11: mini-bosses do Arquipélago (matriarca_ninho, rainha_mel_cristal) — clip dedicada de
  // "enrage" (fendas:acao) tocada uma vez na troca de fase, além do bossFx padrão.
  enrageAcao?: number;
  enragePorFase?: boolean; // clipe próprio por fase: enrageAcao, enrageAcao + 1...
  /** luta própria: substitui os golpes desta tabela (boss/) */
  luta?: (e: Entity, fase: number) => void;
  enrageSpawn?: { kind: string; n: number }; // convoca ajudantes na troca de fase (ver aiTick)
}

export const ENEMY_AI: Record<string, EnemyAI> = {
  // magos do mundo (0.15.41): luta própria em world/magos.ts, com o passo e o estado deles; aqui só o registro
  mago_brasa: { aggro: 22, hitAcao: 0, deathAcao: 0, moves: [], luta: () => {} },
  mago_geada: { aggro: 22, hitAcao: 0, deathAcao: 0, moves: [], luta: () => {} },
  bandido_raso: {
    aggro: 18,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(0.7), attack: T(0.25), recovery: T(0.6), kind: "melee", range: 3, dmg: 4, cd: T(0.4), color: COL.sangue }],
  },
  bandido_arqueiro: {
    aggro: 20,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(0.8), attack: T(0.2), recovery: T(0.6), kind: "ranged", range: 16, dmg: 4, cd: T(0.5), color: COL.sangue }],
  },
  capitao_bandido: {
    luta: lutaCapitao,
    aggro: 22,
    hitAcao: 5,
    deathAcao: 6,
    maxPhase: 1, // 0 = duelo, 1 = areia e arqueiro a <=55% HP (boss/capitao.ts)
    phaseHpCut: [0.55],
    enrageAcao: 7,
    miniboss: true,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, acaoRecovery: 8, windup: T(1.0), attack: T(0.3), recovery: T(0.5), kind: "melee", range: 3.4, dmg: 9, cd: T(0.6), color: COL.sangue },
      { acaoWindup: 3, acaoAttack: 4, acaoRecovery: 9, windup: T(0.8), attack: T(0.36), recovery: T(0.7), kind: "melee", range: 4.5, avanca: 0.9, dmg: 13, cd: T(0.9), minPhase: 1, color: COL.alerta },
    ],
  },
  cultista_iniciado: {
    aggro: 16,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(1.0), attack: T(0.3), recovery: T(0.5), kind: "ranged", range: 14, dmg: 5, cd: T(0.5), color: COL.sombra }],
  },
  fanatico_adaga: {
    aggro: 18,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(0.5), attack: T(0.2), recovery: T(0.8), kind: "melee", range: 3, dmg: 6, cd: T(0.3), color: COL.sangue }],
  },
  cleriga_corrompida: {
    luta: lutaCleriga,
    maxPhase: 2, // ritual a <=60% e a <=30% HP (boss/cleriga.ts)
    phaseHpCut: [0.6, 0.3],
    aggro: 24,
    hitAcao: 7,
    deathAcao: 8,
    miniboss: true,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, windup: T(1.2), attack: T(0.4), recovery: T(0.5), kind: "aoe", range: 10, radius: 4, dmg: 8, cd: T(0.8), color: COL.sombra },
      { acaoWindup: 5, acaoAttack: 6, windup: T(0.5), attack: T(0.2), recovery: T(0.5), kind: "ranged", range: 18, dmg: 10, cd: T(0.8), color: COL.sombra },
      { acaoWindup: 3, acaoAttack: 4, windup: T(1.5), attack: T(0.6), recovery: T(0.6), kind: "melee" /* na verdade summon, ver onAttack */, range: 20, dmg: 0, cd: T(2.0), color: COL.sombra },
    ],
  },
  alcateia_sombra: {
    aggro: 20,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(0.5), attack: T(0.25), recovery: T(0.6), kind: "melee", range: 2.6, dmg: 5, cd: T(0.3), color: COL.alma }],
  },
  verme_dunas: {
    aggro: 14,
    hitAcao: 4,
    deathAcao: 5,
    burrow: true,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(0.8), attack: T(0.3), recovery: T(1.0), kind: "melee", range: 2.8, dmg: 7, cd: T(0.6), color: COL.fogo }],
  },
  urso_musgo: {
    aggro: 18,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(1.0), attack: T(0.4), recovery: T(0.8), kind: "aoe", range: 3.2, radius: 2.6, dmg: 10, cd: T(0.7), color: COL.natureza }],
  },
  guardiao_gelo: {
    luta: lutaGuardiao,
    maxPhase: 2, // anéis a <=60%, couraça rachada a <=30% (boss/guardiao.ts)
    phaseHpCut: [0.6, 0.3],
    aggro: 24,
    hitAcao: 3,
    deathAcao: 4,
    miniboss: true,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 5, windup: T(1.0), attack: T(0.2), recovery: T(0.9), kind: "aoe", range: 4.5, radius: 3.5, dmg: 10, cd: T(0.8), color: COL.gelo }],
  },
  devorador_selva: {
    luta: lutaDevorador,
    maxPhase: 2, // engole a <=60%, fome a <=30% (boss/devorador.ts)
    phaseHpCut: [0.6, 0.3],
    aggro: 24,
    hitAcao: 4,
    deathAcao: 5,
    pull: true,
    miniboss: true,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(0.9), attack: T(0.37), recovery: T(1.4), kind: "pull", range: 7, dmg: 11, cd: T(0.9), color: COL.natureza }],
  },
  rei_sitiado: {
    luta: lutaRei,
    aggro: 26,
    hitAcao: 9,
    deathAcao: 14,
    boss: true,
    maxPhase: 2,
    phaseHpCut: [0.66, 0.33],
    enrageAcao: 15, // 15 na fase 2, 16 na fase 3
    enragePorFase: true,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, acaoRecovery: 10, windup: T(0.6), attack: T(0.3), recovery: T(0.4), kind: "melee", range: 3.8, dmg: 16, cd: T(0.5), color: COL.sangue },
      { acaoWindup: 7, acaoAttack: 8, acaoRecovery: 11, windup: T(1.0), attack: T(0.5), recovery: T(0.4), kind: "melee", range: 6, dmg: 18, cd: T(1.0), color: COL.alerta },
      { acaoWindup: 5, acaoAttack: 6, acaoRecovery: 12, windup: T(1.0), attack: T(1.4), recovery: T(0.4), kind: "aoe", range: 10, radius: 7, dmg: 14, cd: T(1.2), minPhase: 1, color: COL.sombra },
      { acaoWindup: 3, acaoAttack: 4, acaoRecovery: 13, windup: T(1.0), attack: T(0.6), recovery: T(0.5), kind: "melee" /* summon */, range: 20, dmg: 0, cd: T(2.5), minPhase: 2, color: COL.sombra },
    ],
  },
  // ================= v0.11: Bestiário do Arquipélago Celeste (art_bestiario.py) =================
  // Acao maps copiados de scripts/art_bestiario.py (ver bestiario_impl.md) — se o Python mudar os
  // estados, atualizar aqui também (mesmo aviso do cabeçalho deste arquivo p/ art_enemies.py).
  gralha_tempestade: {
    aggro: 16,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(0.7), attack: T(0.25), recovery: T(0.6), kind: "melee", range: 3, dmg: 5, cd: T(0.5), color: COL.vento }],
  },
  harpia_penhasco: {
    aggro: 20,
    hitAcao: 6,
    deathAcao: 7,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(0.6), attack: T(0.3), recovery: T(0.5), kind: "melee", range: 3.5, dmg: 7, cd: T(0.5), color: COL.sagrado },
      { acaoWindup: 4, acaoAttack: 5, windup: T(0.9), attack: T(0.3), recovery: T(1.0), kind: "melee", range: 6, dmg: 9, cd: T(0.9), color: COL.sagrado },
    ],
  },
  matriarca_ninho: {
    aggro: 30,
    hitAcao: 7,
    deathAcao: 8,
    miniboss: true,
    maxPhase: 1,
    phaseHpCut: [0.4],
    enrageAcao: 6,
    enrageSpawn: { kind: "gralha_tempestade", n: 2 },
    moves: [
      { acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(0.8), attack: T(0.35), recovery: T(0.9), kind: "melee", range: 4, dmg: 12, cd: T(0.6), color: COL.vento },
      { acaoWindup: 4, acaoAttack: 5, windup: T(1.0), attack: T(0.4), recovery: T(1.2), kind: "aoe", range: 5, radius: 5, dmg: 14, cd: T(1.2), color: COL.alerta },
    ],
  },
  sentinela_marmore: {
    aggro: 16,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(0.9), attack: T(0.3), recovery: T(0.8), kind: "aoe", range: 3, radius: 3, dmg: 9, cd: T(0.6), color: COL.sagrado }],
  },
  atirador_quartzo: {
    aggro: 18,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(0.8), attack: T(0.2), recovery: T(0.6), kind: "ranged", range: 16, dmg: 4, cd: T(0.6), color: COL.gelo }],
  },
  escavador_automato: {
    aggro: 18,
    hitAcao: 5,
    deathAcao: 6,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, windup: T(0.6), attack: T(0.3), recovery: T(0.5), kind: "melee", range: 3.5, dmg: 10, cd: T(0.5), color: COL.sagrado },
      { acaoWindup: 3, acaoAttack: 4, windup: T(0.8), attack: T(0.3), recovery: T(1.0), kind: "melee", range: 5, dmg: 12, cd: T(0.9), color: COL.alerta },
    ],
  },
  vagoneta_devoradora: {
    aggro: 4, // "disfarçada": só reage perto (3 blocos no concept; margem p/ latência de tick)
    hitAcao: 5,
    deathAcao: 6,
    miniboss: true,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, windup: T(0.5), attack: T(0.3), recovery: T(0.8), kind: "pull", range: 3, dmg: 14, cd: T(0.8), color: COL.gelo },
      { acaoWindup: 3, acaoAttack: 4, windup: T(0.7), attack: T(0.5), recovery: T(1.0), kind: "melee", range: 6, dmg: 16, cd: T(1.0), color: COL.gelo },
    ],
  },
  zangao_celestial: {
    aggro: 12,
    hitAcao: 3,
    deathAcao: 4,
    moves: [{ acaoWindup: 1, acaoAttack: 2, windup: T(0.5), attack: T(0.2), recovery: T(0.4), kind: "melee", range: 2, dmg: 3, cd: T(0.3), color: COL.feerico }],
  },
  guardia_favo: {
    aggro: 16,
    hitAcao: 6,
    deathAcao: 7,
    maxPhase: 1,
    phaseHpCut: [0.5],
    moves: [
      { acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(0.7), attack: T(0.3), recovery: T(0.7), kind: "aoe", range: 3, radius: 3, dmg: 8, cd: T(0.6), color: COL.feerico },
      { acaoWindup: 4, acaoAttack: 5, windup: T(0.5), attack: T(0.25), recovery: T(0.6), kind: "melee", range: 4, dmg: 10, cd: T(0.9), minPhase: 1, color: COL.alerta },
    ],
  },
  rainha_mel_cristal: {
    aggro: 28,
    hitAcao: 8,
    deathAcao: 9,
    miniboss: true,
    maxPhase: 1,
    phaseHpCut: [0.4],
    enrageAcao: 7,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, windup: T(0.8), attack: T(0.3), recovery: T(0.5), kind: "aoe", range: 6, radius: 3, dmg: 8, cd: T(1.0), color: COL.feerico },
      { acaoWindup: 3, acaoAttack: 4, windup: T(1.2), attack: T(0.3), recovery: T(0.5), kind: "melee" /* summon */, range: 20, dmg: 0, cd: T(2.0), color: COL.feerico },
      { acaoWindup: 5, acaoAttack: 6, windup: T(0.6), attack: T(0.4), recovery: T(1.0), kind: "melee", range: 4, dmg: 14, cd: T(0.8), minPhase: 1, color: COL.alerta },
    ],
  },
  espectro_vento: {
    aggro: 18,
    hitAcao: 5,
    deathAcao: 6,
    paciente: true,
    paira: true,
    moves: [{ acaoWindup: 1, acaoAttack: 2, windup: T(0.9), attack: T(0.3), recovery: T(0.8), kind: "melee", range: 4, dmg: 8, cd: T(0.7), color: COL.vento }],
  },
};

// 0.16.10: nas famílias o dano sai no impacto do contrato; a janela de dano do jogo engole o segundo de dois golpes colados
const JANELA = 10;
const impactosDe = (s: number[]) => s.map(T).reduce<number[]>((L, t) => L.concat(L.length ? Math.max(t, L[L.length - 1] + JANELA) : t), []);
// v0.11.20: dissidentes (um golpe cada, mesmos valores de acao: 1 windup, 2 attack, 3 recovery, 4 hit, 5 death)
for (const [id, d] of Object.entries(DISSIDENTES))
  ENEMY_AI[id] = {
    aggro: 20,
    hitAcao: 4,
    deathAcao: 5,
    paciente: true,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T(d.windup), attack: T(d.attack), recovery: T(d.recovery), kind: d.kind, range: d.range, radius: d.radius || undefined, dmg: d.dmg, cd: T(d.vida >= 50 ? 0.9 : 0.5), color: COL[d.cor], impactos: d.impactos && impactosDe(d.impactos), min: d.tiro?.min }],
    investida: d.investida && {
      min: d.investida.min, max: d.investida.max, vel: d.investida.vel,
      start: T(d.investida.start), dura: T(d.investida.dura), cd: T(d.investida.cd), hit: T(d.investida.hit), impacto: T(d.investida.impacto),
      golpe: { acaoWindup: 7, acaoAttack: 8, windup: 0, attack: T(d.investida.hit), recovery: 0, kind: "aoe", range: d.range, radius: d.radius || d.range, dmg: d.investida.dmg, cd: 0, color: COL[d.cor] },
    },
  };
for (const [id, d] of Object.entries(DISSIDENTES))
  if (d.segundo) {
    const q = d.segundo;
    ENEMY_AI[id].moves.push({ acaoWindup: 9, acaoAttack: 10, acaoRecovery: 3, windup: T(q.windup), attack: T(q.attack), recovery: T(d.recovery * 0.7), impactos: q.impactos.map(T), kind: "melee", range: q.range, dmg: q.dmg, cd: T(0.6), color: COL[d.cor] });
  }
for (const [id, d] of Object.entries(DISSIDENTES))
  if (d.especial) {
    const q = d.especial;
    ENEMY_AI[id].moves.push({ acaoWindup: 14, acaoAttack: 15, acaoRecovery: 16, windup: T(q.windup), attack: T(q.attack), recovery: T(q.recovery), impactos: [T(q.impacto)], kind: q.kind, min: q.min || undefined, range: q.range, radius: q.radius || undefined, dmg: q.dmg, cd: T(1.2), color: COL[d.cor] });
  }
/** até onde o golpe alcança quando é armado: o que voa ou corre em linha vale o alcance, o resto o raio */
const alcanceDe = (m: Move) => (m.kind === "arco" || m.kind === "linha" ? m.range : Math.min(m.range, m.radius ?? m.range));
/** testes (fendas:simfamilias): só um golpe de um inimigo, pelo índice na tabela; `pausa` termina o golpe em curso e não começa outro */
export const iaTeste = { so: new Map<string, number>(), pausa: new Set<string>() };

// ---------------- estado por inimigo (em memória, como marks em combat.ts) ----------------
interface AiState {
  stage: "idle" | "windup" | "attack" | "recovery" | "preparo" | "corrida" | "golpe" | "mergulho" | "guarda";
  /** famílias: aviso e rumo do golpe em curso, e o último golpe (líder não repete em seguida) */
  marca?: Marca;
  ultimo?: number;
  investeEm: number;
  until: number;
  cooldownUntil: number;
  moveIdx: number;
  targetId?: string;
  lastPhase: number;
  /** verme: fase do mergulho (undefined = na superfície) */
  mergulho?: "entrando" | "fundo" | "aviso" | "saindo";
  mergulhoEm: number;
  saida?: Vector3;
  /** verme: o cuspe de areia em quem voa (linha do tempo do golpe e até quando ele fica ocupado) */
  ar: { vez: number };
  arAte: number;
}
const states = new Map<string, AiState>();
function stateOf(e: Entity): AiState {
  let s = states.get(e.id);
  if (!s) {
    s = { stage: "idle", investeEm: 0, until: 0, cooldownUntil: 0, moveIdx: 0, lastPhase: 0, mergulhoEm: 0, ar: { vez: 0 }, arAte: 0 };
    states.set(e.id, s);
  }
  return s;
}

/** o que a criatura está armando agora (Ler o Inimigo) */
ganchos.preparo = (e) => {
  const s = states.get(e.id);
  // os chefes com luta própria não passam por aqui: deles só se sabe que há um gesto em curso
  const ai = ENEMY_AI[String(e.getDynamicProperty("fendas:kind") ?? "")];
  if (!ai || ai.luta) return ai?.luta && e.getProperty("fendas:acao") ? "golpe" : undefined;
  if (!s) return undefined;
  if (s.mergulho) return "mergulho";
  if (s.stage === "preparo" || s.stage === "corrida") return "investida";
  if (s.stage !== "windup") return undefined;
  const k = ai.moves.filter((m) => (m.minPhase ?? 0) <= getPhase(e))[s.moveIdx]?.kind;
  return k === "arco" || k === "linha" ? "ranged" : k === "varre" ? "melee" : k === "onda" ? "aoe" : k;
};

function setAcao(e: Entity, v: number) {
  try {
    e.setProperty("fendas:acao", v);
  } catch {}
}
/** reação curta (dor, fúria): toca e volta a 0 se nenhum golpe começou nesse meio-tempo */
function pulsaAcao(e: Entity, v: number, ticks: number) {
  setAcao(e, v);
  system.runTimeout(() => {
    try {
      if (living(e) && e.getProperty("fendas:acao") === v) setAcao(e, 0);
    } catch {}
  }, ticks);
}
/** o dano sai no meio do golpe, quando a arma chega, e não no primeiro quadro */
function golpeia(e: Entity, move: Move, atraso: number, alvo?: string, marca?: Marca) {
  system.runTimeout(() => {
    if (living(e)) applyHit(e, move, alvo, marca);
  }, Math.max(1, atraso));
}
function avanca(e: Entity, forca: number, aggro: number, isca?: string) {
  const alvo = iscaViva(isca, e) ?? nearestTarget(e.dimension, e.location, aggro, e);
  const d = alvo ? distXZ(alvo.location, e.location) : 0;
  if (!alvo || d < 1.5) return; // colado no alvo: não atravessa
  if (freios.preso?.(e)) return;
  if (freios.pesado?.(e)) forca *= 0.35;
  try {
    e.applyImpulse({ x: ((alvo.location.x - e.location.x) / d) * forca, y: 0.1, z: ((alvo.location.z - e.location.z) / d) * forca });
  } catch (err) {
    log("enemies: avanca falhou", String(err));
  }
}
function getPhase(e: Entity): number {
  try {
    const v = e.getProperty("fendas:fase");
    return typeof v === "number" ? v : 0;
  } catch {
    return 0;
  }
}
/** calcula a fase pelo HP real e grava fendas:fase via script (ver phaseHpCut no
 *  comentário da interface) -- substitui o environment_sensor do BP, que nao reage pra
 *  esses mobs 100% scriptados (sem minecraft:behavior.* avaliando o sensor). */
function syncPhase(e: Entity, ai: EnemyAI): number {
  if (!ai.maxPhase || !ai.phaseHpCut?.length) return 0;
  let frac = 1;
  try {
    const h = e.getComponent("minecraft:health");
    if (h && h.effectiveMax > 0) frac = h.currentValue / h.effectiveMax;
  } catch {
    return getPhase(e);
  }
  let target = 0;
  for (const cut of ai.phaseHpCut) if (frac <= cut) target++;
  target = Math.min(target, ai.maxPhase);
  if (target !== getPhase(e)) {
    try {
      e.setProperty("fendas:fase", target);
    } catch {}
  }
  return target;
}

function nearestTarget(dim: Dimension, loc: Vector3, r: number, quem: Entity): Player | undefined {
  const ps = playersNear(dim, loc, r).filter((p) => living(p as unknown as Entity) && !p.hasTag("fendas_sumido") && !p.hasTag(MANTO) && !freios.naoVe?.(p, quem)); // Pele Miúda (races/poderes_mudapele.ts), Manto de Sombra e véu (magia/ilusao.ts)
  let best: Player | undefined;
  let bd = 1e9;
  for (const p of ps) {
    const d = distXZ(p.location, loc);
    if (d < bd) {
      bd = d;
      best = p;
    }
  }
  return best;
}

// ---------------- companheiros como alvo (magia/seguidores.ts) ----------------
/** corpo a corpo só larga o jogador por um companheiro que esteja a este passo */
const ISCA_PERTO = 5;
/** chefes e lutas próprias querem sempre o jogador */
const miraCompanheiro = (ai: EnemyAI) => !ai.luta && !ai.boss && !ai.miniboss;
const alcanceIsca = (ai: EnemyAI) => Math.max(...ai.moves.map((m) => (m.kind === "ranged" || m.kind === "arco" || m.kind === "linha" ? m.range : Math.min(ISCA_PERTO, ai.paciente ? Math.min(m.range, m.radius ?? m.range) - 0.2 : m.range))));
const iscaViva = (id: string | undefined, e: Entity) => {
  const i = id ? iscas.get(id) : undefined;
  return i && alive(i) && living(i) && i.dimension.id === e.dimension.id ? i : undefined;
};
/** o alvo do golpe: o jogador mais perto, ou o companheiro que o feriu ou está mais perto que ele */
function alvoDe(e: Entity, ai: EnemyAI, r: number): Entity | undefined {
  const p = nearestTarget(e.dimension, e.location, r, e);
  const c = chamarizes.get(e.id);
  if (c && miraCompanheiro(ai) && iscaViva(c.id, e)) return c;
  if (!miraCompanheiro(ai) || !iscas.size) return p;
  const max = alcanceIsca(ai);
  const serve = (i: Entity | undefined): i is Entity => !!i && distXZ(i.location, e.location) <= max && Math.abs(i.location.y - e.location.y) <= 3;
  const q = provocados.get(e.id);
  const quem = q && now() < q.ate ? iscaViva(q.isca, e) : undefined;
  if (serve(quem)) return quem;
  const i = [...iscas.keys()]
    .map((id) => iscaViva(id, e))
    .filter(serve)
    .sort((a, b) => distXZ(a.location, e.location) - distXZ(b.location, e.location))[0];
  return i && (!p || distXZ(i.location, e.location) < distXZ(p.location, e.location)) ? i : p;
}
ganchosInimigo.atacando = (e, ids) => {
  const s = states.get(e.id);
  return !!s?.targetId && s.stage !== "idle" && ids.includes(s.targetId);
};
ganchosInimigo.mira = (e) => {
  const ai = ENEMY_AI[String(e.getDynamicProperty("fendas:kind") ?? "")];
  return !!ai && miraCompanheiro(ai);
};

function telegraph(e: Entity, color: RGBA, big = false) {
  try {
    // quem avisa é a pose; aqui só um lampejo pequeno na altura dos olhos (sem círculo no chão)
    fx(e.dimension, "fendas:twinkle", e.getHeadLocation(), { color, count: 1, size: big ? 0.45 : 0.28, life: 0.35 });
    sound(e.dimension, big ? "mob.ravager.roar" : "mob.vindicator.ambient", e.location, 0.6, big ? 0.8 : 1.3);
  } catch {}
}

/** impacto em área: poeira baixa saindo dos pés, no lugar do círculo no chão */
function poeira(e: Entity, r: number) {
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    fx(e.dimension, "fendas:burst", { x: e.location.x + Math.cos(a) * r * 0.55, y: e.location.y + 0.15, z: e.location.z + Math.sin(a) * r * 0.55 }, { color: [0.5, 0.46, 0.4, 0.7], count: 3, speed: 1.6, size: 0.09 });
  }
}
/** atirador: vira para o alvo a cada tick até soltar o tiro (a IA do jogo o deixava de costas ao recuar) */
function encara(e: Entity, ticks: number, quem: () => Entity | undefined) {
  e.addEffect("slowness", ticks, { amplifier: 9, showParticles: false }); // para de fugir enquanto mira
  let n = 0;
  const id = system.runInterval(() => {
    if (n++ >= ticks || !living(e)) return system.clearRun(id);
    try {
      const t = quem();
      if (!t) return;
      const h = e.getHeadLocation();
      const o = t.getHeadLocation();
      const dx = o.x - h.x;
      const dz = o.z - h.z;
      e.setRotation({ x: (-Math.atan2(o.y - h.y, Math.hypot(dx, dz)) * 180) / Math.PI, y: (Math.atan2(-dx, dz) * 180) / Math.PI });
    } catch (err) {
      system.clearRun(id);
      log("enemies: encara falhou", String(err));
    }
  }, 1);
}
/** fita de luz que acompanha a lâmina de verdade (laminas.ts sai do modelo) */
function rastroLamina(e: Entity, pts: number[][]) {
  for (let i = 1; i < pts.length; i++) {
    const [q0, q] = [pts[i - 1], pts[i]];
    system.runTimeout(() => {
      if (!living(e)) return;
      const { fwd, right } = basisFromYaw(e.getRotation().y);
      const L = e.location;
      const em = (p: number[], f: number) => {
        const [x, y, z] = [0, 1, 2].map((k) => p[1 + k] + (p[4 + k] - p[1 + k]) * f);
        return { x: L.x + right.x * x + fwd.x * z, y: L.y + y, z: L.z + right.z * x + fwd.z * z };
      };
      const [a, b] = [em(q0, 1), em(q, 1)];
      const d = sub(b, a);
      const len = Math.hypot(d.x, d.y, d.z);
      if (len < 0.02) return;
      const dir = { x: d.x / len, y: d.y / len, z: d.z / len };
      for (const f of [0.1, 0.45, 0.75, 1]) fx(e.dimension, "fendas:streak", em(q, f), { color: f === 1 ? [1, 0.93, 0.85, 1] : [0.85, 0.3, 0.24, 0.75], dir, radius: Math.max(0.35, len * 1.6), size: f === 1 ? 0.09 : 0.14 + f * 0.1, life: 0.2 + f * 0.14 });
    }, Math.max(1, q[0]));
  }
}

// ---------------- cuspe de areia em quem voa (verme_dunas) ----------------
export const vermeArTeste = { pausa: false };
/** true = o cuspe está no controle deste tick: nem morde nem mergulha enquanto cospe */
function cospeAreia(e: Entity, st: AiState, t: number): boolean {
  if (t < st.arAte) return true;
  if (vermeArTeste.pausa || st.stage !== "idle" || st.mergulho || t < getMarks(e).stunUntil) return false;
  const dura = antiaereo(e, "verme", st.ar);
  if (dura) st.arAte = t + dura;
  return dura > 0;
}

// ---------------- mergulho na areia (verme_dunas) ----------------
const FOFO = /sand$|red_sand|gravel|dirt|grass_block|mud$|podzol/;
const chao = (dim: Dimension, x: number, y: number, z: number): Vector3 | undefined => {
  for (let dy = 2; dy >= -4; dy--) {
    const b = dim.getBlock({ x: Math.floor(x), y: Math.floor(y) + dy, z: Math.floor(z) });
    if (b && !b.isAir && !b.isLiquid && FOFO.test(b.typeId) && b.above(1)?.isAir && b.above(2)?.isAir) return { x, y: b.y + 1, z };
  }
  return undefined;
};
/** areia jorrando do chão; força 0..1 */
function areia(dim: Dimension, c: Vector3, forca: number) {
  for (let i = 0; i < 3 + Math.round(forca * 4); i++) {
    const a = Math.random() * Math.PI * 2;
    const r = Math.sqrt(Math.random()) * (0.5 + forca * 0.8);
    fx(dim, "fendas:burst", { x: c.x + Math.cos(a) * r, y: c.y + 0.15, z: c.z + Math.sin(a) * r }, { color: [0.88 - Math.random() * 0.12, 0.74 - Math.random() * 0.1, 0.48, 1], count: 2 + Math.round(forca * 4), speed: 1.5 + forca * 3, size: 0.1 + forca * 0.06 });
  }
}
/** true = o mergulho está no controle deste tick. Efeitos curtos e renovados: se o mundo recarregar no meio, ele não fica invisível para sempre */
function mergulha(e: Entity, st: AiState, t: number, ai: EnemyAI): boolean {
  const dim = e.dimension;
  const alvo = nearestTarget(dim, e.location, ai.aggro + (st.mergulho ? 8 : 0), e);
  if (!st.mergulho) {
    const a = e.getProperty("fendas:acao");
    if (st.stage === "idle" && (a === 6 || a === 7)) setAcao(e, 0); // recarregou no meio de um mergulho
    if (st.stage !== "idle" || t < st.cooldownUntil || t < st.mergulhoEm) return false;
    if (alvo && distXZ(alvo.location, e.location) < 5) return false; // perto: luta na superfície
    if (!chao(dim, e.location.x, e.location.y - 1, e.location.z)) return false;
    st.stage = "mergulho";
    st.mergulho = "entrando";
    st.until = t + 19;
    setAcao(e, 6);
    sound(dim, "dig.sand", e.location, 1, 0.6);
    return true;
  }
  const some = st.mergulho === "fundo" || st.mergulho === "aviso";
  if (st.mergulho !== "saindo") e.addEffect("slowness", 12, { amplifier: 9, showParticles: false });
  if (some) {
    e.addEffect("invisibility", 12, { showParticles: false });
    e.addEffect("resistance", 12, { amplifier: 4, showParticles: false });
  }
  if (st.mergulho === "entrando") {
    if (st.until - t <= 13) {
      areia(dim, e.location, 0.7);
      sound(dim, "dig.sand", e.location, 0.8, 0.7);
    }
    if (t >= st.until) {
      st.mergulho = "fundo";
      st.until = t + 16;
    }
  } else if (st.mergulho === "fundo") {
    if (!alvo || t < st.until) return true;
    // ponto de saída fixado agora, colado no alvo: quem sair dali durante o aviso escapa
    const g = Math.random() * Math.PI * 2;
    const L = alvo.location;
    st.saida = chao(dim, L.x + Math.cos(g) * 1.2, L.y - 1, L.z + Math.sin(g) * 1.2) ?? chao(dim, L.x, L.y - 1, L.z);
    if (!st.saida) {
      st.until = t + 20; // alvo em pedra, água ou telhado: espera
      return true;
    }
    st.mergulho = "aviso";
    st.until = t + 28;
  } else if (st.mergulho === "aviso" && st.saida) {
    const falta = st.until - t;
    areia(dim, st.saida, 1 - falta / 28);
    if (falta % 8 < 4) sound(dim, "dig.sand", st.saida, 0.7 + (1 - falta / 28) * 0.5, 0.5);
    if (falta <= 8 && distXZ(e.location, st.saida) > 0.3) e.teleport(st.saida, alvo ? { facingLocation: { ...alvo.location, y: st.saida.y } } : undefined);
    if (falta > 0) return true;
    st.mergulho = "saindo";
    st.until = t + 12;
    e.removeEffect("invisibility");
    e.removeEffect("resistance");
    setAcao(e, 7);
    areia(dim, st.saida, 1);
    areia(dim, st.saida, 1);
    sound(dim, "mob.ravager.roar", st.saida, 0.7, 1.4);
    golpeia(e, { ...ai.moves[0], kind: "aoe", radius: 1.9, dmg: 6 }, 3);
  } else if (t >= st.until) {
    e.removeEffect("slowness");
    st.mergulho = st.saida = undefined;
    st.stage = "idle";
    st.cooldownUntil = t + 8;
    st.mergulhoEm = t + 140;
    setAcao(e, 0);
  }
  return true;
}

function applyHit(e: Entity, move: Move, alvoId?: string, marca?: Marca) {
  const dim = e.dimension;
  try {
    // o companheiro escolhido no preparo leva o golpe se ainda estiver ao alcance; senão vale o jogador mais perto
    const isca = iscaViva(alvoId, e);
    const mira = () => (isca && distXZ(isca.location, e.location) <= move.range + 0.5 ? isca : nearestTarget(dim, e.location, move.range, e));
    const d = DISSIDENTES[e.typeId.slice(7)];
    // famílias: tiro visível, brasa, onda, âncora e varrida (world/familias.ts)
    if (move.kind === "onda") return ondaSino(e, move);
    if (move.kind === "linha") return marca && ancora(e, move, marca);
    if (move.kind === "varre") return marca && varre(e, move, marca);
    if (d?.tiro && move.kind === "arco") return marca && lancaBrasa(e, d, move, marca);
    if (d?.tiro && move.kind === "ranged") {
      const t = mira();
      return t && atira(e, d, move, t);
    }
    if (move.kind === "melee") {
      const t = mira();
      const porta = e.typeId === "fendas:procissao_carregador"; // a porta racha o chão, acertando ou não; sem a faísca comum
      if (porta) bateaPorta(e);
      if (t && dealDamage(t, move.dmg, e, "entityAttack") && !porta) {
        fx(dim, "fendas:burst", { ...t.location, y: t.location.y + 1 }, { color: move.color, count: 14, speed: 4 });
      }
    } else if (move.kind === "aoe") {
      const ancorado = e.typeId === "fendas:mare_capitao"; // o golpe dele é água e espuma (world/familias.ts), sem poeira
      for (const p of playersNear(dim, e.location, move.radius ?? move.range)) {
        if (golpe("inimigo:area", () => dealDamage(p, move.dmg, e, "entityAttack")) && !ancorado) fx(dim, "fendas:burst", { ...p.location, y: p.location.y + 1 }, { color: move.color, count: 16, speed: 4.5 });
      }
      for (const id of [...iscas.keys()]) {
        const i = iscaViva(id, e);
        if (i && distXZ(i.location, e.location) <= (move.radius ?? move.range) && Math.abs(i.location.y - e.location.y) <= 3) dealDamage(i, move.dmg, e, "entityAttack");
      }
      if (ancorado) giroAncora(e, move);
      else poeira(e, move.radius ?? move.range);
    } else if (move.kind === "pull") {
      const t = mira();
      if (t) {
        const dir = sub(e.location, t.location);
        const L = Math.hypot(dir.x, dir.z) || 1;
        try {
          t.applyKnockback({ x: (dir.x / L) * 1.3, z: (dir.z / L) * 1.3 }, 0.1);
        } catch {}
        system.runTimeout(() => {
          if (!alive(t) || !alive(e)) return;
          if (distXZ(t.location, e.location) <= move.range + 1.5) dealDamage(t, move.dmg, e, "entityAttack");
        }, 6);
      }
    } else if (move.kind === "ranged") {
      const t = mira();
      if (!t) return;
      const origin = { ...e.location, y: e.location.y + 1.3 };
      const to = { x: t.location.x - origin.x, y: t.location.y + (t.typeId === "minecraft:player" ? 0.8 : 0.35) - origin.y, z: t.location.z - origin.z };
      const L = Math.hypot(to.x, to.y, to.z) || 1;
      const speed = 0.8;
      // flecha é física; o resto do que voa é feitiço
      const nome = /arqueiro|atirador/.test(e.typeId) ? "inimigo:flecha" : "inimigo:magia";
      // corpo visível no elemento do golpe: clarão ao soltar, o feitiço voando e o estouro onde bate
      const el = elementoDe(move.color);
      const vel = { x: (to.x / L) * speed, y: (to.y / L) * speed, z: (to.z / L) * speed };
      clarao(dim, origin, el);
      const leva = bola(dim, el, origin, vel);
      launch({
        dim,
        pos: origin,
        vel,
        owner: e,
        ttl: 50,
        radius: 0.5,
        particle: "",
        trail: (pos) => {
          leva(pos);
          fx(dim, "fendas:mote", pos, { color: move.color, count: 1, speed: 0.3, size: 0.12 });
        },
        hits: "jogadores",
        tambem: t.id,
        onHit: (pos, target) => {
          estouro(dim, pos, el, 0.8);
          if (target) golpe(nome, () => dealDamage(target, move.dmg, e, "projectile"));
        },
      });
    }
  } catch (err) {
    log("enemies: applyHit falhou", String(err));
  }
}

/** ganchos especiais por tipo (summon de ajudantes, por ex.) além do dano padrão da move */
function specialOnAttack(kind: string, e: Entity, moveIdx: number) {
  if (kind === "cleriga_corrompida" && moveIdx === 2) {
    try {
      for (let i = 0; i < 2; i++) spawnMob(e.dimension, "alcateia_sombra", { x: e.location.x + rand.int(-2, 2), y: e.location.y, z: e.location.z + rand.int(-2, 2) }, { tag: "fendas_boss_add" });
      fx(e.dimension, "fendas:runes", { ...e.location, y: e.location.y + 0.5 }, { color: COL.sombra, radius: 2, count: 20 });
    } catch {}
  }
  if (kind === "rei_sitiado" && moveIdx === 3) {
    try {
      for (let i = 0; i < 3; i++) spawnMob(e.dimension, "bandido_raso", { x: e.location.x + rand.int(-3, 3), y: e.location.y, z: e.location.z + rand.int(-3, 3) }, { tag: "fendas_boss_add" });
      fx(e.dimension, "fendas:runes", { ...e.location, y: e.location.y + 0.5 }, { color: COL.sombra, radius: 3, count: 30 });
    } catch {}
  }
  // v0.11: Rainha de Mel-Cristal — "Convocar Enxame" (3 Zangões Celestiais), igual à Clériga
  if (kind === "rainha_mel_cristal" && moveIdx === 1) {
    try {
      for (let i = 0; i < 3; i++) spawnMob(e.dimension, "zangao_celestial", { x: e.location.x + rand.int(-3, 3), y: e.location.y, z: e.location.z + rand.int(-3, 3) }, { tag: "fendas_boss_add" });
      fx(e.dimension, "fendas:runes", { ...e.location, y: e.location.y + 0.5 }, { color: COL.feerico, radius: 2.5, count: 24 });
    } catch {}
  }
}

const bossAnnounced = new Set<string>();
function bossFx(kind: string, e: Entity, phase: number) {
  const nice = kind === "rei_sitiado" ? "§4O Rei Sitiado" : kind === "guardiao_gelo" ? "§bGuardião de Gelo" : kind === "cleriga_corrompida" ? "§5Clériga Corrompida" : kind === "devorador_selva" ? "§2Devorador da Selva" : "§6Capitão Bandido";
  for (const p of playersNear(e.dimension, e.location, 24)) {
    if (!bossAnnounced.has(e.id)) showTitle(p, nice, { subtitle: "§7Um mini-chefe apareceu!", fadeInDuration: 8, stayDuration: 40, fadeOutDuration: 10 });
    else showTitle(p, `${nice} — Fase ${phase + 1}`, { subtitle: "§c§lRUGIDO!", fadeInDuration: 5, stayDuration: 30, fadeOutDuration: 10 });
  }
  bossAnnounced.add(e.id);
  try {
    e.addEffect("resistance", T(1.0), { amplifier: 3, showParticles: false }); // breve invulnerabilidade na troca de fase
    poeira(e, 4);
    sound(e.dimension, "mob.ravager.roar", e.location, 1, 0.7);
  } catch {}
}

/** HUD simples de "boss bar" (sem gráfico dedicado: actionbar com HP %) — ver zefira.ts
 *  para um padrão de título mais completo quando o 0.11 tiver um boss bar real na HUD. */
function miniBossHud(e: Entity) {
  const h = e.getComponent("minecraft:health");
  if (!h) return;
  const frac = Math.max(0, h.currentValue / h.effectiveMax);
  const bar = "█".repeat(Math.round(frac * 20)).padEnd(20, "░");
  for (const p of playersNear(e.dimension, e.location, 28)) p.onScreenDisplay.setActionBar(`§f${e.nameTag ?? "???"} §7[${bar}]`);
}

/** espera a mais entre golpes de um forte sob a Maldição do Silêncio */
const CALADO_FOLGA = 30;

function aiTick(e: Entity, kind: string, ai: EnemyAI) {
  const st = stateOf(e);
  const t = now();
  if (e.getDynamicProperty("fendas:comandado")) return orfaoDoCapitao(e); // o arqueiro do Capitão é conduzido pela luta dele
  if (guardaDe(e)) return; // o guardião de um lugar de poder tem a luta dele (world/guardioes.ts)
  const phase = ai.maxPhase ? syncPhase(e, ai) : 0;
  if (ai.luta) return ai.luta(e, phase);
  if (phase > st.lastPhase) {
    st.lastPhase = phase;
    bossFx(kind, e, phase);
    // v0.11: mini-bosses do Arquipélago tocam a clip dedicada de "enrage" e podem convocar
    // ajudantes na troca de fase (Matriarca chama Gralhas; Rainha usa a move "convocar" normal).
    if (ai.enrageAcao !== undefined) pulsaAcao(e, ai.enrageAcao + (ai.enragePorFase ? phase - 1 : 0), 24);
    if (ai.enrageSpawn) {
      try {
        for (let i = 0; i < ai.enrageSpawn.n; i++) spawnMob(e.dimension, ai.enrageSpawn.kind, { x: e.location.x + rand.int(-3, 3), y: e.location.y, z: e.location.z + rand.int(-3, 3) }, { tag: "fendas_boss_add" });
      } catch {}
    }
  }
  const calado = freios.calado?.(e);
  const mudo = calado === "mudo";
  if (kind === "verme_dunas" && !mudo && cospeAreia(e, st, t)) return;
  // quem já está debaixo da areia termina o mergulho: parar no meio o deixaria preso lá
  if (ai.burrow && (!mudo || st.mergulho) && mergulha(e, st, t, ai)) return;
  // o golpe que já vinha se perde junto: quem está com medo ou atrás de uma miragem recomeça do zero
  if (!ai.miniboss && !ai.boss && !st.mergulho && freios.distraido?.(e)) {
    if (st.stage !== "idle") {
      baixaGuarda(e);
      if (st.stage === "windup") desisteMarca(e.id);
      st.stage = "idle";
      setAcao(e, 0);
    }
    return;
  }
  if ((ai.miniboss || ai.boss) && (st.stage === "windup" || st.stage === "attack" || st.stage === "recovery" || nearestTarget(e.dimension, e.location, ai.aggro, e))) {
    if (t % 40 === 0) miniBossHud(e);
  }
  const moves = ai.moves.filter((m) => (m.minPhase ?? 0) <= phase);
  const fam = DISSIDENTES[kind]?.familia ? DISSIDENTES[kind] : undefined;
  if (st.stage === "guarda") {
    const g = passoGuarda(e, nearestTarget(e.dimension, e.location, ai.aggro, e));
    if (g === "fim") {
      st.stage = "idle";
      st.cooldownUntil = t + 8;
      setAcao(e, 0);
    } else if (g === "quebrada") {
      st.stage = "recovery"; // exposto até se levantar
      st.moveIdx = 0;
      st.until = getMarks(e).stunUntil;
      setAcao(e, 3);
      e.setDynamicProperty("fendas:vulneravel", true);
    }
    return;
  }
  if (st.stage === "idle") {
    const target = alvoDe(e, ai, ai.aggro);
    if (target && fam?.tiro && !mudo) {
      // atirador: com alcance e linha livre fica no lugar; longe ou sem linha a IA do jogo o traz; colado, ele se afasta
      const d = distXZ(target.location, e.location);
      if (d >= 6 && d <= moves[0].range - 1 && linhaLivre(e, target)) e.addEffect("slowness", 10, { amplifier: 9, showParticles: false });
    }
    if (t < st.cooldownUntil || !target || iaTeste.pausa.has(e.id)) return;
    if (fam?.guarda && !mudo && tentaGuarda(e, target)) {
      st.stage = "guarda";
      return;
    }
    const companheiro = iscas.has(target.id);
    const so = iaTeste.so.get(e.id);
    const usaveis = so !== undefined ? moves.slice(so, so + 1) : mudo ? moves.slice(0, 1) : moves;
    const dist = distXZ(target.location, e.location);
    const candidates = usaveis.filter((m) => dist >= (m.min ?? 0) && dist <= (ai.paciente ? alcanceDe(m) - 0.2 : m.range + (companheiro ? 0 : 2))); // paciente: só começa de onde o golpe alcança
    if (ai.paira && !freios.preso?.(e)) {
      const d = distXZ(target.location, e.location);
      const alto = Math.abs(e.location.y - target.location.y) > 1.2;
      if (d > 3 || alto) paira(e, target, { x: (target.location.x - e.location.x) / (d || 1), y: 0, z: (target.location.z - e.location.z) / (d || 1) }, d > 3 ? 0.6 : 0);
      if (alto) return;
    }
    if (ai.paciente && !candidates.length) {
      const d = distXZ(target.location, e.location);
      const I = ai.investida;
      if (I && !companheiro && !mudo && !freios.preso?.(e) && t >= st.investeEm && d >= I.min && d <= I.max * (freios.pesado?.(e) ? 0.6 : 1) && Math.abs(target.location.y - e.location.y) < 5) {
        st.stage = "preparo";
        st.until = t + I.start;
        st.moveIdx = 0;
        setAcao(e, 6);
        telegraph(e, I.golpe.color, true);
        e.addEffect("slowness", I.start, { amplifier: 9, showParticles: false }); // finca as mãos no chão
      }
      return; // senão, continua se aproximando
    }
    let pool = candidates.length ? candidates : usaveis;
    if (fam && pool.length > 1) pool = pool.filter((m) => moves.indexOf(m) !== st.ultimo);
    const move = pool[rand.int(0, pool.length - 1)];
    st.marca = undefined;
    if (fam?.tiro && (move.kind === "ranged" || move.kind === "arco")) {
      // tiro só com linha livre, e nunca chegando junto do tiro de outro no mesmo alvo
      const chega = t + move.windup + (move.impactos?.[0] ?? 0) + vooDe(fam.tiro, dist);
      if ((move.kind === "ranged" && !linhaLivre(e, target)) || !temVez(target.id, e.id, chega)) return;
      marcaVez(target.id, e.id, chega);
    }
    st.moveIdx = st.ultimo = moves.indexOf(move);
    st.targetId = target.id;
    st.stage = "windup";
    st.until = t + move.windup;
    setAcao(e, move.acaoWindup);
    // atirador no golpe de perto: sem isto a IA do jogo foge no meio do preparo e ele nunca acerta
    if (fam?.tiro && move.kind === "melee") e.addEffect("slowness", move.windup + move.attack, { amplifier: 9, showParticles: false });
    telegraph(e, move.color, ai.miniboss || ai.boss);
    if (fam && (move.kind === "arco" || move.kind === "onda" || move.kind === "linha" || move.kind === "varre")) {
      st.marca = prepara(e, move, target, move.windup + (move.impactos?.[0] ?? 0) + 4);
      return;
    }
    // a IA do jogo continuaria virada para o jogador: o golpe num companheiro tem de se ver indo nele
    if (companheiro) encara(e, move.windup + move.attack, () => iscaViva(target.id, e));
    else if (move.kind === "ranged") encara(e, move.windup + move.attack, () => nearestTarget(e.dimension, e.location, move.range + 4, e));
    return;
  }
  const folga = calado === "lento" || freios.devagar?.(e) ? CALADO_FOLGA : 0;
  const move = moves[st.moveIdx] ?? moves[0];
  if (!move) {
    st.stage = "idle";
    return;
  }
  const I = ai.investida;
  if (I && st.stage === "preparo") {
    if (t < st.until) return;
    st.stage = "corrida";
    st.until = t + I.dura;
    setAcao(e, 7);
    e.addEffect("speed", I.dura, { amplifier: freios.pesado?.(e) ? 0 : I.vel, showParticles: false });
    return;
  }
  if (I && st.stage === "corrida") {
    const alvo = nearestTarget(e.dimension, e.location, I.max + 6, e);
    if (t % 8 === 0) {
      fx(e.dimension, "fendas:burst", e.location, { color: [0.45, 0.4, 0.36, 0.8], count: 6, speed: 2 });
      sound(e.dimension, "mob.ravager.step", e.location, 1, 0.7);
    }
    const chegou = !!alvo && distXZ(alvo.location, e.location) <= I.golpe.range;
    if (!chegou && t < st.until) return;
    e.removeEffect("speed");
    st.investeEm = t + I.cd;
    if (chegou) {
      st.stage = "golpe";
      st.until = t + I.hit;
      setAcao(e, 8);
      golpeia(e, I.golpe, I.impacto);
    } else {
      st.stage = "recovery"; // errou a corrida: fica aberto
      st.until = t + move.recovery;
      setAcao(e, 3);
    }
    return;
  }
  if (st.stage === "golpe") {
    if (t < st.until) return;
    st.stage = "recovery";
    st.until = t + move.recovery;
    setAcao(e, 3);
    try {
      e.setDynamicProperty("fendas:vulneravel", true);
    } catch {}
    return;
  }
  if (st.stage === "windup" && t >= st.until) {
    st.stage = "attack";
    st.until = t + move.attack;
    setAcao(e, move.acaoAttack);
    for (const i of move.impactos ?? [Math.round(move.attack * 0.4)]) golpeia(e, move, i, st.targetId, st.marca);
    if (move.avanca) avanca(e, move.avanca, ai.aggro, st.targetId);
    const lamina = LAMINAS[kind]?.[move.acaoAttack];
    if (lamina) rastroLamina(e, lamina);
    specialOnAttack(kind, e, st.moveIdx);
    return;
  }
  if (st.stage === "attack" && t >= st.until) {
    if (move.recovery > 0) {
      st.stage = "recovery";
      st.until = t + move.recovery;
      if (move.acaoRecovery !== undefined) setAcao(e, move.acaoRecovery);
      try {
        e.setDynamicProperty("fendas:vulneravel", true);
      } catch {}
    } else {
      st.stage = "idle";
      setAcao(e, 0);
      st.cooldownUntil = t + move.cd + folga;
    }
    return;
  }
  if (st.stage === "recovery" && t >= st.until) {
    try {
      e.setDynamicProperty("fendas:vulneravel", false);
    } catch {}
    st.stage = "idle";
    setAcao(e, 0);
    st.cooldownUntil = t + move.cd + folga;
  }
}

function kindOf(e: Entity): string | undefined {
  try {
    const k = e.getDynamicProperty("fendas:kind");
    return typeof k === "string" && ENEMY_AI[k] ? k : undefined;
  } catch {
    return undefined;
  }
}

export function startEnemyAi() {
  startFamilias();
  startGuardaInimigos();
  system.runInterval(() => {
    // v0.11: a mesma IA de telegrafia roda também no Arquipélago — bestiário próprio de lá
    // (gralha_tempestade, harpia_penhasco, ... ver ENEMY_AI acima) reaproveita este loop
    // em vez de duplicar a lógica em realm/.
    for (const dimId of ["overworld", "fendas:arquipelago"]) {
      let dim: Dimension;
      try {
        dim = world.getDimension(dimId);
      } catch {
        continue;
      }
      let ents: Entity[];
      try {
        ents = dim.getEntities({ tags: ["fendas_mob"] });
      } catch (err) {
        log("enemies: dim.getEntities falhou", String(err));
        continue;
      }
      for (const e of ents) {
        if (!living(e)) continue;
        const kind = kindOf(e);
        if (!kind) continue;
        try {
          aiTick(e, kind, ENEMY_AI[kind]);
        } catch (err) {
          log("enemies: aiTick falhou", kind, String(err));
        }
      }
    }
  }, 4);

  // hit: só interrompe o estado "default" (idle) — golpes durante windup/attack/recovery
  // não devem ser cancelados pelo flinch (mesma regra do inimigos_impl.md).
  world.afterEvents.entityHurt.subscribe((ev) => {
    try {
      const e = ev.hurtEntity;
      const kind = kindOf(e);
      if (!kind || !living(e) || ENEMY_AI[kind].luta || guardaDe(e)) return; // chefe e guardião com luta própria não se encolhem
      const st = stateOf(e);
      if (st.stage === "idle") pulsaAcao(e, ENEMY_AI[kind].hitAcao, 7);
    } catch (err) {
      log("enemies: hurt hook falhou", String(err));
    }
  });

  world.afterEvents.entityDie.subscribe((ev) => {
    try {
      const e = ev.deadEntity;
      const kind = kindOf(e);
      states.delete(e.id);
      bossAnnounced.delete(e.id);
      limpaDe(e.id);
      esqueceGuarda(e.id);
      if (!kind) return;
      if (kind === "rei_sitiado") morreRei(e);
      if (kind === "capitao_bandido") morreCapitao(e);
      if (kind === "cleriga_corrompida") morreCleriga(e);
      if (kind === "guardiao_gelo") morreGuardiao(e);
      if (kind === "devorador_selva") morreDevorador(e);
      const deathAcao = ENEMY_AI[kind].deathAcao;
      if (deathAcao !== undefined) {
        try {
          e.setProperty("fendas:acao", deathAcao); // entidade continua "isValid" por ~1s após morrer
        } catch {}
      } else {
        try {
          e.playAnimation("animation.fendas." + kind + ".death");
        } catch {}
      }
    } catch (err) {
      log("enemies: death hook falhou", String(err));
    }
  });
}

// ====================================================================================
// SPAWN NO OVERWORLD: patrulhas de bandidos (dia), cultistas (noite), bestas por bioma
// ====================================================================================
// Redesenhado no QA do playtest: as taxas antigas (beasts ~0.3-0.8%/5s, cultistas só
// 1%/5s à noite em floresta, SEM bandidos de dia) faziam os 12 inimigos novos praticamente
// nunca aparecerem andando pelo mundo (só via /fendas:invocar). Alvo: um grupo novo a
// cada ~2-4 min andando por aí (spawnTick roda a cada 100 ticks = 5s por jogador, então
// uma chance de ~0.03-0.06 por rolagem dá essa cadência média).
const WITHIN_VILLAGE_DIST = 48; // nunca spawna/gera perto de uma vila de raça
const WORLD_SPAWN_PROTECT = 64;
const SPAWN_MIN_DIST = 24; // "fora de vista" preferencialmente — 24-40 blocos do jogador
const SPAWN_MAX_DIST = 40;

export function nearAnyVillage(loc: Vector3): boolean {
  if (zonasSemSpawn.some((f) => f(loc))) return true;
  try {
    return allVillages().some((v) => distXZ(loc, v.center) < WITHIN_VILLAGE_DIST);
  } catch {
    return false;
  }
}
export function nearWorldSpawn(loc: Vector3): boolean {
  const sp = world.getDefaultSpawnLocation();
  return distXZ(loc, sp) < WORLD_SPAWN_PROTECT;
}

/** acha um ponto a SPAWN_MIN_DIST..SPAWN_MAX_DIST do jogador, em chão sólido de verdade
 *  (nunca água/folhagem), longe de vila/spawn do mundo — usado por todo spawn natural. */
export function pickSpawnSpot(dim: Dimension, loc: Vector3): Vector3 | undefined {
  for (let tries = 0; tries < 6; tries++) {
    const ang = Math.random() * Math.PI * 2;
    const d = SPAWN_MIN_DIST + Math.random() * (SPAWN_MAX_DIST - SPAWN_MIN_DIST);
    const x = Math.floor(loc.x + Math.cos(ang) * d);
    const z = Math.floor(loc.z + Math.sin(ang) * d);
    if (!dim.isChunkLoaded({ x, y: 64, z })) continue;
    let top;
    try {
      top = dim.getTopmostBlock({ x, z });
    } catch {
      continue;
    }
    if (!top) continue;
    const id = top.typeId;
    if (id.includes("water") || id.includes("leaves") || id === "minecraft:air") continue;
    const spot = { x: x + 0.5, y: top.y + 1, z: z + 0.5 };
    if (nearAnyVillage(spot) || nearWorldSpawn(spot)) continue;
    return spot;
  }
  return undefined;
}

// ---------------- patrulhas de bandidos (dia, biomas abertos) ----------------
const BANDIT_PATROL_BIOMES = ["plains", "savanna", "forest", "meadow", "taiga"];
const BANDIT_PATROL_CHANCE = 0.035; // ~1x a cada ~2.4min (5s por rolagem)
const BANDIT_PATROL_CAP_PER_PLAYER = 4;

function spawnBanditPatrol(dim: Dimension, loc: Vector3) {
  const spot = pickSpawnSpot(dim, loc);
  if (!spot) return;
  const n = 2 + Math.floor(Math.random() * 3); // 2-4
  let spawned = 0;
  for (let i = 0; i < n; i++) {
    const ang = (Math.PI * 2 * i) / n;
    const kind = Math.random() < 0.35 ? "bandido_arqueiro" : "bandido_raso";
    const px = spot.x + Math.cos(ang) * 2.5;
    const pz = spot.z + Math.sin(ang) * 2.5;
    if (spawnMob(dim, kind, { x: px, y: spot.y, z: pz }, { tag: "fendas_patrol" })) spawned++;
  }
  if (spawned) log("patrulha de bandidos: spawnada", spawned, "@", Math.round(spot.x), Math.round(spot.z));
}

// ---------------- dissidentes (v0.11.20): bandos de um povo só, cada um na sua terra ----------------
interface Bando {
  /** pedaços do nome do bioma */
  biomas: string[];
  quando: "dia" | "noite" | "sempre";
  comuns: string[];
  /** no máximo um por bando */
  forte: string;
  /** 0.16.10: no máximo um de cada por bando */
  protetor?: string;
  atirador?: string;
  /** pedaços de bioma que não valem */
  menos?: string[];
  /** só em chão seco, fora do mar e dos rios */
  emTerra?: boolean;
}
export const BANDOS: Record<string, Bando> = {
  desbotados: { biomas: ["dark_forest", "roofed", "swamp", "pale", "forest", "plains"], quando: "noite", comuns: ["desbotado_lamina", "desbotado_lanceiro"], forte: "desbotado_pranteadora", protetor: "desbotado_manto" },
  sem_volta: { biomas: ["taiga", "jungle", "savanna", "forest", "grove"], quando: "noite", comuns: ["sem_volta_fera", "sem_volta_espreitador"], forte: "sem_volta_chifrudo", atirador: "sem_volta_abutre" },
  quebra_juras: { biomas: ["flower", "birch", "cherry", "meadow", "lush", "forest"], quando: "sempre", comuns: ["quebra_jura_trapaceiro", "quebra_jura_arqueiro"], forte: "quebra_jura_enredadeira", protetor: "quebra_jura_casulo" },
  carcereiros: { biomas: ["hills", "mountain", "peaks", "slopes", "windswept", "savanna", "plateau"], quando: "dia", comuns: ["carcereiro_corrente", "carcereiro_escudo"], forte: "carcereiro_diretor", atirador: "carcereiro_besteiro" },
  ocos: { biomas: ["desert", "mesa", "badlands", "stony", "gravelly", "plains"], quando: "dia", comuns: ["oco_sentinela", "oco_rastejante"], forte: "oco_colosso", atirador: "oco_catapulta" },
  // 0.16.10: a procissão anda de noite (as lanternas se veem de longe e na neve não há culto); a maré sobe de dia à praia e ao
  // mangue, onde o grupo passa e a noite já é dos Desbotados no pântano
  procissao: { biomas: ["snowy", "frozen", "ice", "grove", "jagged", "cold_taiga", "cold_beach"], quando: "noite", comuns: ["procissao_andarilho"], forte: "procissao_guia", protetor: "procissao_carregador", atirador: "procissao_lanterneiro" },
  mare: { biomas: ["beach", "stone_beach", "stony_shore", "mangrove"], menos: ["cold_beach"], quando: "dia", comuns: ["mare_marujo"], forte: "mare_capitao", protetor: "mare_casco", atirador: "mare_arpoador", emTerra: true },
};
/** chance de cada papel novo entrar num bando */
const CHANCE_PAPEL = 0.5;
const BANDO_CHANCE = 0.025; // ~1 a cada 3-4 min em bioma com bando
const BANDO_CAP = 3;

/** bandos possíveis aqui e agora (só os que já têm modelo) */
export function bandosPara(biome: string, night: boolean): string[] {
  return Object.keys(BANDOS).filter((k) => {
    const b = BANDOS[k];
    return (b.quando === "sempre" || (b.quando === "noite") === night) && b.biomas.some((q) => biome.includes(q)) && !b.menos?.some((q) => biome.includes(q)) && b.comuns.every((q) => q in DISSIDENTES);
  });
}
/** chão seco: nem água no lugar dos pés, nem planta d'água por cima do fundo */
const MOLHADO = /water|kelp|seagrass|bubble|lily/;
function seco(dim: Dimension, p: Vector3): boolean {
  try {
    const bioma = dim.getBiome(p).id;
    if (bioma.includes("ocean") || bioma.includes("river")) return false;
    for (const dy of [0, -1]) {
      const b = dim.getBlock({ x: Math.floor(p.x), y: Math.floor(p.y) + dy, z: Math.floor(p.z) });
      if (!b || b.isLiquid || MOLHADO.test(b.typeId) || (dy && b.isAir)) return false;
    }
    return true;
  } catch {
    return false;
  }
}
/** 2 a 3 inimigos; em 1 de cada 4 bandos, um deles é o forte */
export function spawnBando(dim: Dimension, id: string, spot: Vector3, tag = "fendas_patrol"): Entity[] {
  const b = BANDOS[id];
  const n = rand.int(2, 3);
  const forte = b.forte in DISSIDENTES && rand.chance(b.forte === "oco_colosso" ? CHANCE_COLOSSO : CHANCE_FORTE) && !countNearbyOfKinds(dim, spot, 128, FORTES);
  // o forte, depois os papéis, e o resto comum: sempre sobra ao menos um comum
  const quem = forte ? [b.forte] : [];
  const papeis = [b.protetor, b.atirador].filter((k): k is string => !!k && k in DISSIDENTES && rand.chance(CHANCE_PAPEL));
  if (papeis.length > 1 && rand.chance(0.5)) papeis.reverse();
  quem.push(...papeis.slice(0, n - 1 - quem.length));
  while (quem.length < n) quem.push(b.comuns[rand.int(0, b.comuns.length - 1)]);
  const out: Entity[] = [];
  for (let i = 0; i < n; i++) {
    let a = (Math.PI * 2 * i) / n;
    let x = spot.x, z = spot.z, y = spot.y, achou = false;
    // em terra: gira em volta do ponto até achar lugar seco
    for (let k = 0; k < (b.emTerra ? 8 : 1) && !achou; k++, a += Math.PI / 4) {
      x = spot.x + Math.cos(a) * 2;
      z = spot.z + Math.sin(a) * 2;
      y = spot.y;
      try {
        const top = dim.getTopmostBlock({ x, z });
        if (top && Math.abs(top.y + 1 - spot.y) <= 3) y = top.y + 1;
      } catch {}
      achou = !b.emTerra || seco(dim, { x, y, z });
    }
    if (!achou) continue;
    const e = spawnMob(dim, quem[i], { x, y, z }, { tag });
    if (e) out.push(e);
  }
  return out;
}

// ---------------- cultistas noturnos (qualquer bioma terrestre; mais em floresta escura) ----------------
const CULTIST_CAP_PER_PLAYER = 3;
const BEAST_CAP_PER_PLAYER = 4;
const CULTIST_CHANCE_BASE = 0.03;
const CULTIST_CHANCE_DARK_FOREST = 0.06;
/** bestas por bioma ~5-10x mais frequentes que a versão original do QA (0.003-0.008) */
const BEAST_CHANCE: Record<string, number> = {
  alcateia_sombra: 0.045, // taiga / floresta à noite
  urso_musgo: 0.022, // selva / lush
  verme_dunas: 0.05, // deserto
};
/**
 * Chefe só no lar dele (Luis, 25/12: "achamos vários logo no início da run"). De 0.13.28 a 0.15.21 os quatro nasciam soltos;
 * na estrada ficam os fortes dos dissidentes, no máximo um por perto.
 */
const CHEFES = ["guardiao_gelo", "devorador_selva", "capitao_bandido", "cleriga_corrompida", "rei_sitiado"];
/** os fortes dos bandos; o Colosso Oco é bem mais duro que os outros e quase nunca aparece */
const FORTES = Object.values(BANDOS).map((b) => b.forte);
const CHANCE_FORTE = 0.25;
const CHANCE_COLOSSO = 0.05;
/** jogadores juntos contam como um: em dupla, o encontro não aparece o dobro das vezes */
const GRUPO = 64;

function countNearbyOfKinds(dim: Dimension, loc: Vector3, r: number, kinds: string[]): number {
  try {
    return dim.getEntities({ tags: ["fendas_mob"], location: loc, maxDistance: r }).filter((e) => {
      const k = e.getDynamicProperty("fendas:kind");
      return typeof k === "string" && kinds.includes(k);
    }).length;
  } catch {
    return 0;
  }
}

function isNight(_dim: Dimension): boolean {
  try {
    const t = world.getTimeOfDay();
    return t > 13000 && t < 23000;
  } catch {
    return false;
  }
}

function spawnTick() {
  const dim = world.getDimension("overworld");
  const grupos: Vector3[] = [];
  for (const p of world.getAllPlayers()) {
    if (!isOverworld(p.dimension)) continue;
    const loc = p.location;
    const acompanha = grupos.some((g) => distXZ(g, loc) < GRUPO);
    if (!acompanha) grupos.push({ ...loc });
    if (nearWorldSpawn(loc) || nearAnyVillage(loc)) continue;
    if (lutaPerto(loc, 64)) continue; // luta de chefe não recebe visita do mundo
    let biome = "";
    try {
      biome = dim.getBiome(loc).id;
    } catch {}
    if (!biome || biome.includes("ocean") || biome.includes("river")) continue; // nunca em cima d'água
    const night = isNight(dim);

    // -------- patrulha de bandidos: de dia, biomas abertos --------
    if (!night && BANDIT_PATROL_BIOMES.some((b) => biome.includes(b)) && Math.random() < BANDIT_PATROL_CHANCE) {
      if (countNearbyOfKinds(dim, loc, 56, ["bandido_raso", "bandido_arqueiro", "capitao_bandido"]) < BANDIT_PATROL_CAP_PER_PLAYER) {
        spawnBanditPatrol(dim, loc);
      }
    }

    // -------- dissidentes: bando do povo da região --------
    const bandos = bandosPara(biome, night);
    if (!acompanha && bandos.length && Math.random() < BANDO_CHANCE && countNearbyOfKinds(dim, loc, 56, Object.keys(DISSIDENTES)) < BANDO_CAP) {
      const spot = pickSpawnSpot(dim, loc);
      const id = bandos[rand.int(0, bandos.length - 1)];
      if (spot && (!BANDOS[id].emTerra || seco(dim, spot))) {
        log(`bando ${id}: ${spawnBando(dim, id, spot).length} @ ${Math.round(spot.x)} ${Math.round(spot.z)} (${biome})`);
      }
    }

    // -------- cultistas: à noite, qualquer bioma terrestre (mais em floresta escura) --------
    if (night && !biome.includes("beach") && !biome.includes("desert") && !biome.includes("snowy") && !biome.includes("ice") && !biome.includes("frozen")) {
      const chance = biome.includes("dark_forest") ? CULTIST_CHANCE_DARK_FOREST : CULTIST_CHANCE_BASE;
      if (Math.random() < chance && countNearbyOfKinds(dim, loc, 48, ["cultista_iniciado", "fanatico_adaga"]) < CULTIST_CAP_PER_PLAYER) {
        const spot = pickSpawnSpot(dim, loc);
        if (spot) {
          const kind = Math.random() < 0.7 ? "cultista_iniciado" : "fanatico_adaga";
          spawnMob(dim, kind, spot, { tag: "fendas_night" });
        }
      }
    }

    // -------- bestas por bioma (bem mais frequentes que antes) --------
    let beast: string | undefined;
    if (biome.includes("taiga") || (biome.includes("forest") && night)) beast = "alcateia_sombra";
    else if (biome.includes("jungle") || biome.includes("lush")) beast = "urso_musgo";
    else if (biome.includes("desert")) beast = "verme_dunas";
    if (beast && Math.random() < BEAST_CHANCE[beast] && countNearbyOfKinds(dim, loc, 40, [beast]) < BEAST_CAP_PER_PLAYER) {
      const spot = pickSpawnSpot(dim, loc);
      if (spot) spawnMob(dim, beast, spot, { tag: "fendas_beast" });
    }
  }
}

/** despawna inimigos de spawn natural (patrulha/cultista/besta/mini-chefe) quando ficam
 *  há um tempo a mais de ~96 blocos de TODO jogador — evita acúmulo permanente no mundo.
 *  Não mexe em mobs de acampamento/dungeon/castelo/cadeia (esses têm seu próprio ciclo
 *  de vida / limpeza dedicados). */
const DESPAWN_TAGS = ["fendas_patrol", "fendas_night", "fendas_beast"];
const DESPAWN_DIST = 96;
const DESPAWN_CHECKS_NEEDED = 2; // ~2 varreduras seguidas longe (ver intervalo abaixo)

function despawnSweep() {
  const dim = world.getDimension("overworld");
  let ents: Entity[];
  try {
    ents = dim.getEntities({ tags: ["fendas_mob"] });
  } catch {
    return;
  }
  const players = world.getAllPlayers().filter((p) => isOverworld(p.dimension));
  for (const e of ents) {
    // chefes que nasceram soltos ou de visita em acampamento até a 0.15.21
    if (e.hasTag("fendas_miniboss") || (e.hasTag("fendas_camp") && CHEFES.includes(String(e.getDynamicProperty("fendas:kind"))))) {
      try {
        e.remove();
      } catch {}
      continue;
    }
    if (!DESPAWN_TAGS.some((t) => e.hasTag(t))) continue;
    let minD = Infinity;
    for (const p of players) {
      const d = distXZ(p.location, e.location);
      if (d < minD) minD = d;
    }
    const far = players.length === 0 || minD > DESPAWN_DIST;
    try {
      const cur = (e.getDynamicProperty("fendas:fardur") as number) ?? 0;
      if (far) {
        if (cur + 1 >= DESPAWN_CHECKS_NEEDED) {
          e.remove();
          continue;
        }
        e.setDynamicProperty("fendas:fardur", cur + 1);
      } else if (cur) {
        e.setDynamicProperty("fendas:fardur", 0);
      }
    } catch {}
  }
}

export const estradaTeste = { tick: () => spawnTick(), varre: () => despawnSweep(), CHEFES, FORTES };
export function startEnemySpawning() {
  system.runInterval(() => {
    try {
      spawnTick();
    } catch (e) {
      log("enemies: spawnTick falhou", String(e));
    }
  }, 100); // a cada 5s por jogador
  system.runInterval(() => {
    try {
      despawnSweep();
    } catch (e) {
      log("enemies: despawnSweep falhou", String(e));
    }
  }, 300); // a cada ~15s
}

// ---------------- devorador_selva (mini-chefe de selva) e rei_sitiado (chefe) ----------------
// Dungeons/castelo ainda não existem (v0.12+); por ora só spawnáveis via teste/admin.
export function spawnTestEnemy(kind: string, dim: Dimension, loc: Vector3) {
  spawnMob(dim, kind, loc, { tag: "fendas_teste" });
}

export { forceGenerateStructure as forceGenerateBanditCamp, SPAWN_PROTECT_DIST };

/** Admin/teste: nomes válidos p/ `/fendas:invocar` (os 12 inimigos do Mundo Vivo). */
export const ENEMY_KINDS: string[] = Object.keys(ENEMY_AI);
