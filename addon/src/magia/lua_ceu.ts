/**
 * Lua do céu vermelha: enquanto alguém no Overworld usa a Rainha da Lua na Lua de Sangue, cada jogador dali vê, à noite,
 * uma lua vermelha por cima da lua do jogo. Não há como trocar a textura da lua em tempo real: é uma partícula que só o
 * próprio jogador vê (scripts/gen_lua_ceu.py), posta na direção da lua a partir dos olhos dele. O relevo a tapa porque ela
 * está a LUA_CEU.distancia blocos; o encaixe sobre a lua só se confirma no jogo (/fendas:teste > Lua vermelha).
 */
import { MolangVariableMap, Player, Vector3, WeatherType, system, world } from "@minecraft/server";
import { isOverworld, living, log } from "../core/util";
import { lua, modoDe } from "./rainha_lua";
import { raioBloco } from "../core/raio";

/** números de ajuste (graus, blocos, ticks) */
export const LUA_CEU = {
  /** correção ao longo do caminho da lua e para o lado dele */
  angulo: 0,
  desvio: 0,
  /** metade da largura do disco: tem de cobrir o quadrado da lua do jogo */
  raio: 7.8,
  /** longe o bastante para o relevo tapar, perto o bastante para aparecer com pouca distância de visão */
  distancia: 96,
  halo: 2.3,
  passo: 2,
  /** três passos de folga: um engasgo do servidor não abre buraco */
  vida: 0.35,
  /** quanto do movimento do jogador se adianta, em ticks */
  adianta: 2,
  /** quanto aparece ou some a cada passo (1 = inteira) */
  surge: 0.1,
  /** o pulo não mexe a lua: só acompanha a altura além disto */
  pulo: 1.6,
  /** leituras seguidas do relevo para mudar de ideia (cada uma leva meio segundo) */
  firme: 3,
  elevacao: 3,
  inicio: 12600,
  fim: 23400,
};

const CLIMA = "fendas:clima";
export const luaCeu = {
  /** teste: liga sem ninguém na Lua de Sangue */
  forcada: false,
  /** o jogo não deixa ler o tempo: guarda a última mudança */
  limpo: (): boolean => world.getDynamicProperty(CLIMA) !== true,
};

/** quanto cada um está vendo a lua vermelha (0 a 1) */
export const vendo = new Map<string, number>();
const encoberta = new Map<string, boolean>();
const contra = new Map<string, number>();
const base = new Map<string, number>();

/** altura dos olhos sem o sobe e desce do pulo */
export function firmaAltura(antes: number | undefined, y: number, noChao: boolean): number {
  if (antes === undefined || noChao || Math.abs(y - antes) > LUA_CEU.pulo) return y;
  return antes;
}
function olhos(p: Player): Vector3 {
  const o = p.getHeadLocation();
  return { x: o.x, y: base.get(p.id) ?? o.y, z: o.z };
}
/** o relevo só tapa ou destapa depois de leituras seguidas iguais: um pico na beira não faz a lua piscar */
export function firmaRelevo(id: string, leitura: boolean) {
  const antes = encoberta.get(id);
  if (antes === undefined || antes === leitura) {
    if (antes === undefined) encoberta.set(id, leitura);
    contra.delete(id);
    return;
  }
  const n = (contra.get(id) ?? 0) + 1;
  if (n < LUA_CEU.firme) return void contra.set(id, n);
  encoberta.set(id, leitura);
  contra.delete(id);
}
export const estaEncoberta = (id: string) => encoberta.get(id) === true;
export function esqueceRelevo(id: string) {
  for (const m of [encoberta, contra, base] as Map<string, unknown>[]) m.delete(id);
}

/** direção da lua no céu: o mesmo ângulo celeste do jogo, com a lua oposta ao sol; o sol nasce em +x */
export function direcaoDaLua(hora: number): Vector3 {
  const f = (((hora / 24000 - 0.25) % 1) + 1) % 1;
  const g = 0.5 - Math.cos(f * Math.PI) / 2;
  const a = ((f * 2 + g) / 3) * Math.PI * 2 + (LUA_CEU.angulo * Math.PI) / 180;
  const l = (LUA_CEU.desvio * Math.PI) / 180;
  return { x: Math.sin(a) * Math.cos(l), y: -Math.cos(a) * Math.cos(l), z: Math.sin(l) };
}

/** há alguém vivo na Lua de Sangue no Overworld */
export const alguemNoSangue = (): boolean => world.getAllPlayers().some((p) => isOverworld(p.dimension) && living(p) && modoDe(p) === "sangue");

/** 0 a 1: perto do horizonte a lua entra aos poucos */
function altura(dir: Vector3): number {
  const graus = (Math.asin(Math.max(-1, Math.min(1, dir.y))) * 180) / Math.PI;
  return Math.max(0, Math.min(1, (graus - LUA_CEU.elevacao) / 4));
}

/**
 * Some quando há morro atrás de onde a partícula ficaria (ela passaria na frente dele) ou quando o jogador está debaixo do
 * chão sem céu naquela direção. O que está mais perto que a partícula o próprio jogo já tapa.
 */
function tapada(p: Player, dir: Vector3): boolean {
  try {
    const olho = olhos(p);
    const hit = raioBloco(p.dimension, olho, dir, 200, { includeLiquidBlocks: false, includePassableBlocks: false });
    if (!hit) return false;
    const b = hit.block.location;
    if (Math.hypot(b.x + 0.5 - olho.x, b.y + 0.5 - olho.y, b.z + 0.5 - olho.z) > LUA_CEU.distancia) return true;
    const topo = p.dimension.getTopmostBlock({ x: olho.x, z: olho.z });
    return !!topo && topo.location.y > olho.y + 8;
  } catch {
    return false; // trecho não carregado
  }
}

function desenha(p: Player, dir: Vector3, alfa: number) {
  const v = p.getVelocity();
  const olho = olhos(p);
  const de = { x: olho.x + v.x * LUA_CEU.adianta, y: olho.y, z: olho.z + v.z * LUA_CEU.adianta };
  const vel = Math.hypot(v.x, v.z) * 20;
  const m = new MolangVariableMap();
  // o emissor fica nos olhos (sempre carregado); o deslocamento leva a partícula até o céu
  m.setFloat("variable.ox", dir.x * LUA_CEU.distancia);
  m.setFloat("variable.oy", dir.y * LUA_CEU.distancia);
  m.setFloat("variable.oz", dir.z * LUA_CEU.distancia);
  m.setFloat("variable.vx", vel > 0.01 ? (v.x * 20) / vel : 0);
  m.setFloat("variable.vy", vel > 0.01 ? 0 : 1);
  m.setFloat("variable.vz", vel > 0.01 ? (v.z * 20) / vel : 0);
  m.setFloat("variable.v", vel > 0.01 ? vel : 0);
  m.setFloat("variable.raio", LUA_CEU.raio);
  m.setFloat("variable.halo", LUA_CEU.raio * LUA_CEU.halo);
  m.setFloat("variable.alfa", alfa);
  m.setFloat("variable.fase", lua.fase());
  m.setFloat("variable.vida", LUA_CEU.vida);
  p.spawnParticle("fendas:lua_sangue", de, m);
  p.spawnParticle("fendas:lua_sangue_halo", de, m);
}

let volta = 0;
/** um passo para todos os jogadores (a cada LUA_CEU.passo ticks) */
export function passoDaLua() {
  volta++;
  const todos = world.getAllPlayers();
  const hora = lua.hora();
  const noite = hora >= LUA_CEU.inicio && hora <= LUA_CEU.fim;
  const liga = noite && luaCeu.limpo() && (luaCeu.forcada || alguemNoSangue());
  if (!liga && !vendo.size) return;
  const dir = direcaoDaLua(hora);
  const h = altura(dir);
  for (const p of todos) {
    if (!isOverworld(p.dimension)) {
      vendo.delete(p.id);
      continue;
    }
    base.set(p.id, firmaAltura(base.get(p.id), p.getHeadLocation().y, p.isOnGround));
    // meio segundo basta para o relevo; cada um numa volta, para não somar os raios
    if (liga && (!encoberta.has(p.id) || volta % 5 === 0)) firmaRelevo(p.id, tapada(p, dir));
    const quer = liga && h > 0 && !encoberta.get(p.id) ? 1 : 0;
    const antes = vendo.get(p.id) ?? 0;
    const agora = quer ? Math.min(1, antes + LUA_CEU.surge) : Math.max(0, antes - LUA_CEU.surge);
    if (agora <= 0.001) {
      vendo.delete(p.id);
      continue;
    }
    vendo.set(p.id, agora);
    if (h > 0) desenha(p, dir, agora * h);
  }
}

world.afterEvents.weatherChange.subscribe((ev) => {
  if (isOverworld({ id: ev.dimension })) world.setDynamicProperty(CLIMA, ev.newWeather !== WeatherType.Clear);
});
world.afterEvents.playerLeave.subscribe((ev) => {
  vendo.delete(ev.playerId);
  esqueceRelevo(ev.playerId);
});
let avisou = false;
world.afterEvents.worldLoad.subscribe(() => {
  system.runInterval(() => {
    try {
      passoDaLua();
    } catch (e) {
      if (!avisou) log("lua do céu:", String(e));
      avisou = true;
    }
  }, LUA_CEU.passo);
});
