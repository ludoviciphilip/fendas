/**
 * Modo cinema (SÓ no pacote de teste): monta e filma sozinho as cenas do trailer. Contrato com a edição em
 * trailer/CONTRATO.md. scriptevent fendas:cinema <tudo | para | lista | ids...>
 */
import {
  Block,
  BlockPermutation,
  Dimension,
  EasingType,
  Entity,
  GameMode,
  InputPermissionCategory,
  Player,
  Vector3,
  WeatherType,
  system,
  world,
} from "@minecraft/server";
import { LookDuration, SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { semRequisito } from "../build/memory";
import { getRT, maxMp, maxSt, setClass } from "../combat/state";
import { tapa } from "../combat/camera_acao";
import { camOcupada, reapplyCameraMode } from "../core/camera";
import { getData } from "../core/data";
import { TITULO_CINE, foraDeCena, health, log, showTitle } from "../core/util";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

export const TAG_CINE = "fendas_cine";
const PROP = "fendas:cine_estado";
/** os mesmos nomes que test-entry.ts trata como boneco: nenhum deles vira cinegrafista pelo console */
const BONECO = /^(Sim_[A-Za-z]+|Arena|Cacador|Questeiro|Andarilho|Camera|Duelista|Exorcista|Coroinha|Isca|Amigo|Sabia|Encantado|Gelado|Pugilista|Parceiro|Nevoa|Criativo|Outro|Oficial|Mira|Luz|Mudapele|Provado|Real|TesteTerreno)\d{1,4}$/;

export interface Quadro {
  pos: Vector3;
  alvo: Vector3;
}
/** u de 0 (início da cena) a 1 (fim) */
export type Camera = (u: number) => Quadro;

export interface Cena {
  id: string;
  seg: number;
  /** vista de um lugar do mundo: a única que pode ser pulada numa rodada saudável */
  vista?: boolean;
  /** prazo para montar, em ticks */
  prazo?: number;
  /** quantos atores (bonecos, criaturas, objetos) a montagem tem de entregar */
  atores: number;
  monta: (c: Ctx) => Promise<void>;
  camera: (c: Ctx) => Camera;
  /** campo de visão em graus (o do jogador é aberto demais e deixa tudo pequeno); padrão 45, vistas 60 */
  fov?: number;
  acao?: (c: Ctx) => Promise<void>;
  limpa?: (c: Ctx) => void;
}

export interface Opcoes {
  /** teste: cenas curtas, pouca espera de carga */
  rapido?: boolean;
  /** o cinegrafista é um boneco: a câmera e a tela podem falhar */
  boneco?: boolean;
  /** vista sem lugar pronto no mundo é pulada em vez de construída */
  semConstruir?: boolean;
}

export interface Resultado {
  id: string;
  ok: boolean;
  motivo: string;
  atores: number;
  erros: string[];
  /** entidades que ficaram no palco depois da limpeza */
  sobrou: string[];
}

export const resultados: Resultado[] = [];
/** tickingareas postas pelo cinema e ainda não tiradas */
export const areas = new Set<string>();
export const cineTeste = { falhasDeTela: 0 };

class Parou extends Error {}

interface Corrida {
  p: Player;
  opc: Opcoes;
  parou: boolean;
}
let corrida: Corrida | undefined;
export const rodando = () => !!corrida;

const dorme = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), Math.max(1, t)));
export const soma = (a: Vector3, x: number, y = 0, z = 0): Vector3 => ({ x: a.x + x, y: a.y + y, z: a.z + z });

// ---------------- o que uma cena usa ----------------
export class Ctx {
  dim: Dimension = world.getDimension("overworld");
  /** centro da cena, na altura em que se pisa */
  O: Vector3 = { x: 0, y: 0, z: 0 };
  atores = 0;
  morta = false;
  erros: string[] = [];
  bonecos: SimulatedPlayer[] = [];
  entidades: Entity[] = [];
  /** dados soltos entre monta, camera e acao */
  v: Record<string, any> = {};
  private fins: (() => void)[] = [];
  private lacos: number[] = [];
  private blocos: { b: Vector3; antes: BlockPermutation }[] = [];
  private palcoEm?: { dim: Dimension; centro: Vector3 };
  private area?: { dim: Dimension; nome: string };

  constructor(
    readonly id: string,
    readonly run: Corrida,
    readonly indice: number
  ) {}
  get rapido() {
    return !!this.run.opc.rapido;
  }
  get cine() {
    return this.run.p;
  }
  confere() {
    if (this.morta || this.run.parou) throw new Parou("cena encerrada");
  }
  async espera(t: number) {
    const fim = system.currentTick + t;
    this.confere();
    while (system.currentTick < fim) {
      await dorme(Math.min(4, fim - system.currentTick));
      this.confere();
    }
  }
  async ate(cond: () => boolean, max: number): Promise<boolean> {
    for (let i = 0; i < max && !cond(); i += 4) await this.espera(4);
    return cond();
  }
  /** repete a cada `t` ticks até a cena acabar */
  cada(t: number, f: () => void) {
    this.lacos.push(
      system.runInterval(() => {
        if (this.morta || this.run.parou) return;
        try {
          f();
        } catch (e) {
          this.erro("laço", e);
        }
      }, t)
    );
  }
  erro(onde: string, e: unknown) {
    if (e instanceof Parou) return;
    if (this.erros.length < 8) {
      this.erros.push(`${onde}: ${String(e)}`);
      log("[cinema] ERRO", this.id, onde, String(e), (e as Error).stack ?? "");
    }
  }
  aoFim(f: () => void) {
    this.fins.push(f);
  }
  em(x: number, y = 0, z = 0): Vector3 {
    return soma(this.O, x, y, z);
  }

  /** leva o cinegrafista (escondido atrás do magenta) para perto da cena */
  corpo(pos: Vector3, dim = this.dim) {
    this.confere();
    this.cine.teleport(pos, { dimension: dim });
  }
  async carrega(pontos: Vector3[], max = 300) {
    const ok = await this.ate(() => pontos.every((q) => this.dim.isChunkLoaded(q)), max);
    if (!ok) throw new Error("o terreno não carregou");
  }
  async tickingarea(centro: Vector3, raio: number) {
    const nome = "cine_" + this.id;
    const [x, y, z] = [Math.floor(centro.x), Math.floor(centro.y), Math.floor(centro.z)];
    try {
      this.dim.runCommand(`tickingarea remove ${nome}`);
    } catch {} // falha quando não há sobra de uma rodada interrompida
    this.dim.runCommand(`tickingarea add ${x - raio} ${y - 6} ${z - raio} ${x + raio} ${y + 40} ${z + raio} ${nome} true`);
    this.area = { dim: this.dim, nome };
    areas.add(nome);
    guardaAreas();
  }

  /** origem de um palco próprio, longe de tudo na zona de teste */
  async zona(raio = 24) {
    this.O = { x: TEST_ZONE_X + this.indice * 176 + 0.5, y: 200, z: TEST_ZONE_Z + 6000.5 };
    await this.tickingarea(this.O, raio + 14);
    this.corpo(this.em(0, 24, -8));
    await this.carrega([this.em(-raio, 0, -raio), this.em(raio, 0, raio), this.em(-raio, 0, raio), this.em(raio, 0, -raio)]);
    this.palcoEm = { dim: this.dim, centro: this.O };
    // restos de uma rodada que caiu no meio
    for (const e of this.dim.getEntities({ location: this.O, maxDistance: 60, excludeTypes: ["minecraft:player"] })) e.remove();
    await this.espera(this.rapido ? 10 : 60);
  }
  /** só em cima de ar: nunca troca bloco que já existia, e a limpeza tira o que foi posto */
  bloco(pos: Vector3, tipo: string, estados?: Record<string, string | number | boolean>): boolean {
    const b: Block | undefined = this.dim.getBlock(pos);
    if (!b || !b.isAir) return false;
    this.blocos.push({ b: b.location, antes: b.permutation });
    b.setPermutation(BlockPermutation.resolve(tipo, estados as never));
    return true;
  }

  async boneco(pos: Vector3, opc: { olha?: Vector3; classe?: string } = {}): Promise<SimulatedPlayer> {
    this.confere();
    const s = spawnSimulatedPlayer({ dimension: this.dim, ...pos }, "Amigo" + Math.floor(Math.random() * 9000 + 1000), GameMode.Survival);
    this.bonecos.push(s);
    this.atores++;
    const p = s as unknown as Player;
    p.addTag(TAG_CINE);
    await this.espera(12);
    p.nameTag = "";
    setClass(p, opc.classe ?? "guerreiro");
    const d = getData(p);
    d.poderesLivres = true;
    for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 40;
    semRequisito.add(p.id);
    p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
    p.addEffect("saturation", 20000, { amplifier: 4, showParticles: false });
    this.enche(p);
    p.teleport(pos, { dimension: this.dim });
    if (opc.olha) this.olha(s, opc.olha);
    return s;
  }
  enche(p: Player) {
    const r = getRT(p),
      d = getData(p);
    Object.assign(r, { mp: maxMp(d), st: maxSt(d), exhaustedUntil: 0, weakUntil: 0, livreEm: 0 });
  }
  olha(s: SimulatedPlayer, alvo: Vector3) {
    const p = s as unknown as Player;
    const l = p.location;
    p.teleport(l, { facingLocation: { x: alvo.x, y: l.y + 1.6, z: alvo.z } });
    s.lookAtLocation(alvo, LookDuration.Continuous);
  }
  mob(tipo: string, pos: Vector3, o: { hpmul?: number; lento?: boolean } = {}): Entity {
    this.confere();
    const e = spawnMob(this.dim, tipo, pos, { tag: TAG_CINE, hpmul: o.hpmul });
    if (!e) throw new Error("não nasceu: " + tipo);
    if (o.lento) e.addEffect("slowness", 20000, { amplifier: 3, showParticles: false });
    e.nameTag = "";
    this.entidades.push(e);
    this.atores++;
    return e;
  }
  adota(e: Entity) {
    e.addTag(TAG_CINE);
    e.nameTag = "";
    this.entidades.push(e);
    this.atores++;
  }
  /** nomes fora da tela, ninguém morre, e nenhum bicho de fora entra no quadro */
  cuida() {
    this.cada(4, () => {
      for (const s of this.bonecos) {
        const p = s as unknown as Player;
        if (!p.isValid) continue;
        if (p.nameTag) p.nameTag = "";
        health(p)?.resetToMaxValue();
      }
      for (const e of this.entidades) if (e.isValid && e.nameTag) e.nameTag = "";
      if (!this.palcoEm) return;
      for (const m of this.dim.getEntities({ families: ["monster"], location: this.O, maxDistance: 48 })) {
        if (m.hasTag(TAG_CINE) || m.hasTag("fendas_boss_add")) {
          if (m.nameTag) m.nameTag = "";
        } else m.remove();
      }
    });
  }

  /** o cliente congela por segundos ao carregar tantos corpos, e a tela rosa comia o começo da cena (ensaio de 28/12): espera
   *  ainda no rosa e com a câmera já no lugar; depois devolve à marca quem andou enquanto isso */
  async aquece(vista: boolean) {
    if (this.rapido) return;
    const marcas = [...this.bonecos.map((s) => s as unknown as Entity), ...this.entidades].filter((e) => e.isValid).map((e) => ({ e, l: { ...e.location } }));
    await this.espera(vista ? 220 : 120 + 30 * this.bonecos.length);
    for (const { e, l } of marcas) {
      if (!e.isValid || e.getComponent("minecraft:riding") || e.getComponent("minecraft:rideable")?.getRiders().length) continue;
      const q = e.location;
      if (Math.hypot(q.x - l.x, q.y - l.y, q.z - l.z) > 0.5) e.teleport(l, { keepVelocity: false });
    }
    await this.espera(6);
  }

  /** para os laços, desfaz o que a cena registrou e tira bonecos, criaturas, projéteis, blocos e a tickingarea */
  async limpa(cena: Cena): Promise<string[]> {
    this.morta = true;
    for (const l of this.lacos.splice(0)) system.clearRun(l);
    const tenta = (onde: string, f: () => void) => {
      try {
        f();
      } catch (e) {
        this.erro("limpeza " + onde, e);
      }
    };
    tenta("da cena", () => cena.limpa?.(this));
    for (const f of this.fins.splice(0).reverse()) tenta("registrada", f);
    for (const s of this.bonecos) {
      const p = s as unknown as Player;
      tenta("boneco", () => {
        if (!p.isValid) return;
        semRequisito.delete(p.id);
        s.disconnect();
      });
    }
    for (const e of this.entidades) tenta("entidade", () => e.isValid && e.remove());
    const varre = () => {
      const P = this.palcoEm;
      if (!P) return;
      for (const e of P.dim.getEntities({ location: P.centro, maxDistance: 60, excludeTypes: ["minecraft:player"] })) e.remove();
    };
    tenta("palco", varre);
    await dorme(8);
    tenta("palco", varre);
    for (let i = this.blocos.length - 1; i >= 0; i--) {
      tenta("bloco", () => this.dim.getBlock(this.blocos[i].b)?.setPermutation(this.blocos[i].antes));
      if (i % 800 === 799) await dorme(1);
    }
    this.blocos.length = 0;
    await dorme(4);
    let sobrou: string[] = [];
    tenta("conferência", () => {
      varre();
      const P = this.palcoEm;
      if (P) sobrou = P.dim.getEntities({ location: P.centro, maxDistance: 60, excludeTypes: ["minecraft:player"] }).filter((e) => e.isValid).map((e) => e.typeId);
      sobrou.push(...this.bonecos.filter((s) => (s as unknown as Player).isValid).map(() => "boneco"));
    });
    if (this.area) {
      const a = this.area;
      tenta("tickingarea", () => a.dim.runCommand(`tickingarea remove ${a.nome}`));
      areas.delete(a.nome);
      guardaAreas();
    }
    return sobrou;
  }
}

// ---------------- curvas de câmera ----------------
/** Catmull-Rom pelos pontos, com um quarto de aceleração e freada: o movimento nunca para nem dá tranco */
export function curva(quadros: [Vector3, Vector3][]): Camera {
  const n = quadros.length - 1;
  const cr = (a: number, b: number, c: number, d: number, t: number) => 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t);
  const ponto = (k: 0 | 1, i: number, t: number): Vector3 => {
    const q = (j: number) => quadros[Math.max(0, Math.min(n, j))][k];
    const [a, b, c, d] = [q(i - 1), q(i), q(i + 1), q(i + 2)];
    return { x: cr(a.x, b.x, c.x, d.x, t), y: cr(a.y, b.y, c.y, d.y, t), z: cr(a.z, b.z, c.z, d.z, t) };
  };
  return (u) => {
    const v = 0.75 * u + 0.25 * u * u * (3 - 2 * u);
    const s = Math.max(0, Math.min(n - 1e-6, v * n));
    const i = Math.floor(s);
    return { pos: ponto(0, i, s - i), alvo: ponto(1, i, s - i) };
  };
}
/** sobe a câmera até ela não nascer dentro de bloco */
export function foraDeBloco(dim: Dimension, p: Vector3): Vector3 {
  const q = { ...p };
  const dentro = () => [0, 1, -1].some((dy) => tapa(dim, Math.floor(q.x), Math.floor(q.y) + dy, Math.floor(q.z)));
  for (let i = 0; i < 20 && dentro(); i++) q.y += 2;
  return q;
}

// ---------------- tela ----------------
function naTela(f: () => void) {
  try {
    f();
  } catch (e) {
    if (!corrida?.opc.boneco) throw e;
    if (!cineTeste.falhasDeTela++) log("[cinema] o boneco não tem tela nem câmera:", String(e));
  }
}
const COR = { red: 1, green: 0, blue: 1 };
const RENOVA = 8;
const SEGURA = 0.6;
const SOME = 0.25;
// o jogo não encurta nem cancela uma tela pintada: pinta curto e renova
let magenta: { laco: number; desde: number; ultimo: number } | undefined;
function pinta(p: Player, holdTime: number, fadeOutTime: number) {
  naTela(() => p.camera.fade({ fadeColor: COR, fadeTime: { fadeInTime: 0, holdTime, fadeOutTime } }));
}
function ligaMagenta(p: Player) {
  if (magenta) return;
  const m = { laco: 0, desde: system.currentTick, ultimo: system.currentTick };
  pinta(p, SEGURA, SOME);
  m.laco = system.runInterval(() => {
    if (!p.isValid) return;
    m.ultimo = system.currentTick;
    try {
      pinta(p, SEGURA, SOME);
    } catch (e) {
      log("[cinema] ERRO a tela magenta falhou", String(e));
    }
  }, RENOVA);
  magenta = m;
}
/** para de renovar e volta quando a tela já não tem magenta */
async function desligaMagenta() {
  const m = magenta;
  if (!m) return;
  magenta = undefined;
  system.clearRun(m.laco);
  const resta = m.ultimo + Math.ceil((SEGURA + SOME) * 20) - system.currentTick;
  if (resta > 0) await dorme(resta);
}

// ---------------- o que se guarda e se devolve ----------------
interface Estado {
  id: string;
  /** a parte do mundo já voltou: falta só a do jogador */
  mundoOk?: boolean;
  loc: Vector3;
  rot: { x: number; y: number };
  dim: string;
  modo: GameMode;
  anda: boolean;
  efeitos: [string, number, number][];
  hora: number;
  regras: boolean[];
  areas: string[];
}
const REGRAS = ["doDayLightCycle", "doWeatherCycle", "doMobSpawning", "sendCommandFeedback", "showDeathMessages"] as const;
function le(): Estado | undefined {
  const t = world.getDynamicProperty(PROP);
  return typeof t === "string" ? (JSON.parse(t) as Estado) : undefined;
}
const grava = (e: Estado | undefined) => world.setDynamicProperty(PROP, e && JSON.stringify(e));
export const estadoGuardado = () => !!le();
function guardaAreas() {
  const e = le();
  if (e) grava({ ...e, areas: [...areas] });
}

function prepara(p: Player) {
  const g = world.gameRules as unknown as Record<string, boolean>;
  grava({
    id: p.id,
    loc: p.location,
    rot: p.getRotation(),
    dim: p.dimension.id,
    modo: p.getGameMode(),
    anda: p.inputPermissions.isPermissionCategoryEnabled(InputPermissionCategory.Movement),
    efeitos: p.getEffects().map((e) => [e.typeId, e.duration, e.amplifier]),
    hora: world.getAbsoluteTime(),
    regras: REGRAS.map((r) => g[r]),
    areas: [],
  });
  for (const r of REGRAS) g[r] = false;
  world.getDimension("overworld").setWeather(WeatherType.Clear, 24000);
  foraDeCena.add(p.id);
  camOcupada.set(p.id, Number.MAX_SAFE_INTEGER);
  for (const e of p.getEffects()) p.removeEffect(e.typeId);
  p.setGameMode(GameMode.Spectator);
  p.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, false);
  escondeTela(p);
}
/** a HUD do jogo some pela API; a do mod vive no título e na actionbar, que o título-marca suspende (util.hudTitleSuppressed) */
function escondeTela(p: Player) {
  naTela(() => p.onScreenDisplay.hideAllExcept());
  showTitle(p, TITULO_CINE, { subtitle: " ", fadeInDuration: 0, stayDuration: 100, fadeOutDuration: 0 });
}

/** devolve tudo. Sem o jogador (saiu, ou o servidor reiniciou), devolve o mundo e deixa a parte dele para a volta */
export function restaura(): boolean {
  const E = le();
  if (!E) return true;
  const tenta = (onde: string, f: () => void) => {
    try {
      f();
    } catch (e) {
      log("[cinema] ERRO ao devolver", onde, String(e));
    }
  };
  if (!E.mundoOk) {
    const g = world.gameRules as unknown as Record<string, boolean>;
    tenta("hora", () => world.setAbsoluteTime(E.hora));
    tenta("regras", () => REGRAS.forEach((r, i) => (g[r] = E.regras[i])));
    for (const nome of E.areas) tenta(nome, () => world.getDimension("overworld").runCommand(`tickingarea remove ${nome}`));
    areas.clear();
    grava({ ...E, mundoOk: true, areas: [] });
  }
  const p = world.getAllPlayers().find((q) => q.id === E.id);
  if (!p?.isValid) return false;
  foraDeCena.delete(p.id);
  camOcupada.delete(p.id);
  tenta("câmera", () => {
    try {
      p.camera.setFov();
      p.camera.clear();
    } catch (e) {
      if (!BONECO.test(p.name)) throw e;
    }
    reapplyCameraMode(p);
  });
  tenta("hud", () => p.onScreenDisplay.resetHudElementsVisibility());
  tenta("título", () => showTitle(p, " ", { fadeInDuration: 0, stayDuration: 1, fadeOutDuration: 0 }));
  tenta("lugar", () => p.teleport(E.loc, { dimension: world.getDimension(E.dim), rotation: E.rot }));
  tenta("modo", () => p.setGameMode(E.modo));
  tenta("movimento", () => p.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, E.anda));
  for (const [id, dura, amp] of E.efeitos) tenta(id, () => p.addEffect(id, dura < 0 ? 20000000 : Math.max(1, dura), { amplifier: amp }));
  grava(undefined);
  return true;
}

// ---------------- a rodada ----------------
export function para() {
  if (corrida) corrida.parou = true;
}

async function roda1(cena: Cena, run: Corrida, indice: number) {
  const p = run.p;
  const c = new Ctx(cena.id, run, indice);
  const r: Resultado = { id: cena.id, ok: false, motivo: "", atores: 0, erros: c.erros, sobrou: [] };
  let laco: number | undefined;
  try {
    ligaMagenta(p);
    const inicio = system.currentTick;
    let relogio: number | undefined;
    const prazo = cena.prazo ?? 1200;
    try {
      await Promise.race([
        cena.monta(c),
        new Promise<never>((_, nao) => (relogio = system.runTimeout(() => ((c.morta = true), nao(new Error("passou do prazo"))), prazo))),
      ]);
    } finally {
      if (relogio !== undefined) system.clearRun(relogio);
    }
    c.confere();
    if (c.atores < cena.atores) throw new Error(`faltam atores: ${c.atores} de ${cena.atores}`);
    r.atores = c.atores;
    c.cuida();
    const cam = cena.camera(c);
    const total = Math.round((run.opc.rapido ? Math.min(2, cena.seg) : cena.seg) * 20);
    const poe = (u: number, suave: boolean) => {
      const q = cam(u);
      naTela(() => p.camera.setCamera("minecraft:free", { location: q.pos, facingLocation: q.alvo, ...(suave ? { easeOptions: { easeTime: 0.2, easeType: EasingType.Linear } } : {}) }));
    };
    naTela(() => p.camera.setFov({ fov: cena.fov ?? (cena.vista ? 60 : 45) }));
    poe(0, false);
    escondeTela(p);
    await c.aquece(!!cena.vista);
    poe(0, false);
    await c.espera(Math.max(1, 20 - (system.currentTick - inicio)));
    await desligaMagenta();
    c.confere();
    log("[cinema] INICIO", cena.id);
    const t0 = system.currentTick;
    laco = system.runInterval(() => {
      try {
        poe(Math.min(1, (system.currentTick - t0 + 4) / total), true);
      } catch (e) {
        c.erro("câmera", e);
      }
    }, 3);
    poe(Math.min(1, 4 / total), true);
    if (cena.acao) void cena.acao(c).catch((e) => c.erro("ação", e));
    await c.espera(total);
    ligaMagenta(p);
    log("[cinema] FIM", cena.id);
    r.ok = true;
  } catch (e) {
    r.motivo = run.parou ? "parado" : String((e as Error).message ?? e);
    if (!run.parou) {
      log("[cinema] PULOU", cena.id, r.motivo);
      if (!(e instanceof Parou)) log("[cinema] detalhe", cena.id, (e as Error).stack ?? "");
    }
    if (p.isValid) ligaMagenta(p);
  }
  if (laco !== undefined) system.clearRun(laco);
  r.atores = c.atores;
  try {
    r.sobrou = await c.limpa(cena);
  } catch (e) {
    c.erro("limpeza", e);
  }
  resultados.push(r);
}

export async function roda(p: Player, cenas: Cena[], opc: Opcoes = {}): Promise<Resultado[]> {
  if (corrida) {
    log("[cinema] já está rodando");
    return [];
  }
  if (le() && !restaura()) {
    log("[cinema] há um estado guardado de quem saiu: espere o cinegrafista voltar");
    return [];
  }
  const run: Corrida = { p, opc, parou: false };
  corrida = run;
  resultados.length = 0;
  let titulo: number | undefined;
  try {
    prepara(p);
    titulo = system.runInterval(() => {
      try {
        if (p.isValid) escondeTela(p);
      } catch (e) {
        log("[cinema] ERRO ao esconder a tela", String(e));
      }
    }, 40);
    // claquete da rodada: três magentas de 0,4 s com 0,4 s de intervalo
    for (let i = 0; i < 3 && !run.parou; i++) {
      pinta(p, 0.4, 0);
      await dorme(16);
    }
    for (let i = 0; i < cenas.length && !run.parou && p.isValid; i++) await roda1(cenas[i], run, i);
    if (!run.parou && p.isValid) {
      ligaMagenta(p);
      await dorme(20);
    }
  } catch (e) {
    log("[cinema] ERRO na rodada", String(e), (e as Error).stack ?? "");
  } finally {
    if (titulo !== undefined) system.clearRun(titulo);
    if (p.isValid) await desligaMagenta();
    else if (magenta) (system.clearRun(magenta.laco), (magenta = undefined));
    restaura();
    corrida = undefined;
    log("[cinema] TERMINOU", run.parou ? "(parado)" : "", `${resultados.filter((r) => r.ok).length}/${cenas.length}`);
  }
  return [...resultados];
}

export function startCinema(cenas: () => Cena[]) {
  world.afterEvents.playerLeave.subscribe((ev) => {
    if (corrida?.p.id === ev.playerId) corrida.parou = true;
  });
  world.afterEvents.playerSpawn.subscribe((ev) => {
    if (!corrida && le()?.id === ev.player.id) system.runTimeout(() => void (!corrida && restaura()), 40);
  });
  // o servidor caiu ou o script reiniciou no meio
  system.runTimeout(() => void (!corrida && restaura()), 60);
  system.afterEvents.scriptEventReceive.subscribe((ev) => {
    if (ev.id !== "fendas:cinema") return;
    const pedido = ev.message.trim().split(/\s+/).filter(Boolean);
    const todas = cenas();
    const de = ev.sourceEntity?.typeId === "minecraft:player" ? (ev.sourceEntity as Player) : undefined;
    const p = de ?? world.getAllPlayers().find((q) => !BONECO.test(q.name));
    const diz = (t: string) => (de ? de.sendMessage(t) : log("[cinema]", t));
    if (pedido[0] === "lista") return diz(todas.map((c) => c.id).join(" "));
    if (pedido[0] === "para") return para();
    const escolhidas = pedido[0] === "tudo" ? todas : todas.filter((c) => pedido.includes(c.id));
    const nao = pedido.filter((x) => x !== "tudo" && !todas.some((c) => c.id === x));
    if (!escolhidas.length || nao.length) return diz(`Use: tudo, para, lista ou ids. Desconhecido: ${nao.join(" ") || "(nada pedido)"}`);
    if (!p) return log("[cinema] não há jogador para filmar");
    void roda(p, escolhidas);
  });
}
