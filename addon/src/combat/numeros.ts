// ======================= NÚMERO DE DANO (0.16.1, peça F) =======================
// Opção do jogador, desligada por padrão. Só quem ligou vê, e só o dano que ele causou. Cada algarismo é uma
// partícula (scripts/gen_numeros.py) mandada só ao dono; todas as de um número nascem no mesmo ponto e é a
// textura que as põe lado a lado. Golpes rápidos e dano contínuo no mesmo alvo juntam em um número a cada
// 10 ticks. Só visual: nada de dano, empurrão ou postura passa por aqui.
import { Entity, EntityDamageCause, MolangVariableMap, Player, Vector3, system, world } from "@minecraft/server";
import { getData } from "../core/data";
import { aoDireto, causaDe, danoDe, danoDoMod, now, vidaExtra } from "../core/util";
import { opcoesExtras } from "../magia/ajustes";
import { golpeForte } from "./cede";
import { isBehind } from "./combat";
import { foiSombra } from "./origens";

/** chave geral de teste; a opção do jogador é `numeroDano` nos dados dele */
export const NUMEROS = { ligado: true };
/** no máximo tantos números no ar por jogador; o que passar espera e junta */
export const TETO = 8;
const JUNTA = 10;
const VIDA = 15; // ticks (0,75 s)
const BRANCO = { red: 0.9, green: 0.9, blue: 0.88 };
const DOURADO = { red: 1, green: 0.76, blue: 0.18 };
/** meia altura da partícula em blocos; o golpe forte sai 40% maior */
const TAMANHO = 0.125;

/** para o teste: o que foi mandado, porque partícula não se lê no servidor */
export const numerosTeste = { enviados: [] as { dono: string; alvo: string; valor: number; critico: boolean; forte: boolean; particulas: number; pos: Vector3; t: number }[] };

interface Soma {
  p: Player;
  alvo: Entity;
  dano: number;
  critico: boolean;
  forte: boolean;
  quando: number; // tick em que pode sair
  onde: Vector3;
  meio: number; // meia largura estimada do alvo
}
const pendentes = new Map<string, Soma>();
const ultimo = new Map<string, number>();
const noAr = new Map<string, number[]>(); // dono -> ticks em que cada número some
const vez = new Map<string, number>();
/** o que só se sabe no instante do golpe: onde o alvo estava, se foi pelas costas e se é pulso contínuo */
const golpes = new Map<string, { onde: Vector3; alto: number; extra: number; critico: boolean; continuo: boolean; t: number }>();

export const verNumeros = (p: Player) => getData(p).numeroDano === true;

opcoesExtras.push((p) => [`Número de dano: ${verNumeros(p) ? "§aligado" : "§cdesligado"}`, () => void (getData(p).numeroDano = !verNumeros(p))]);

function manda(s: Soma) {
  const t = now();
  const valor = Math.max(1, Math.min(9999, Math.round(s.dano)));
  const digitos = String(valor).split("").map(Number);
  const { p } = s;
  const n = (vez.get(p.id) ?? 0) + 1;
  vez.set(p.id, n);
  // ao lado do alvo (perpendicular a quem olha), um pouco para cá, alternando o lado e a altura para não empilhar
  let x = p.location.x - s.onde.x;
  let z = p.location.z - s.onde.z;
  const l = Math.hypot(x, z) || 1;
  x /= l;
  z /= l;
  const lado = n % 2 ? 1 : -1;
  // conta a meia largura do próprio número, para ele não cair em cima do alvo; a altura muda a cada dois
  const fora = s.meio + digitos.length * 0.08 * (s.forte ? 1.4 : 1);
  const pos = { x: s.onde.x - z * lado * fora + x * 0.35, y: s.onde.y + 0.38 * (((n - 1) >> 1) % 2) - 0.1, z: s.onde.z + x * lado * fora + z * 0.35 };
  const m = new MolangVariableMap();
  m.setColorRGB("variable.color", s.critico ? DOURADO : BRANCO);
  m.setFloat("variable.size", TAMANHO * (s.forte ? 1.4 : 1));
  m.setFloat("variable.n", digitos.length);
  m.setFloat("variable.speed", 2.1);
  m.setFloat("variable.dx", -z * lado * 0.3);
  m.setFloat("variable.dz", x * lado * 0.3);
  let particulas = 0;
  digitos.forEach((d, i) => {
    m.setFloat("variable.d", d);
    m.setFloat("variable.i", i);
    try {
      p.spawnParticle("fendas:numero", pos, m);
      particulas++;
    } catch {} // chunk fora do alcance
  });
  (noAr.get(p.id) ?? noAr.set(p.id, []).get(p.id)!).push(t + VIDA);
  numerosTeste.enviados.push({ dono: p.id, alvo: s.alvo.id, valor, critico: s.critico, forte: s.forte, particulas, pos, t });
  if (numerosTeste.enviados.length > 60) numerosTeste.enviados.shift();
}

/** solta a soma se já passou o intervalo e há vaga */
function solta(chave: string, s: Soma) {
  const t = now();
  if (t < s.quando) return;
  const vivos = (noAr.get(s.p.id) ?? []).filter((ate) => ate > t);
  noAr.set(s.p.id, vivos);
  if (vivos.length >= TETO) return; // espera vaga: o dano continua somando
  pendentes.delete(chave);
  if (!s.p.isValid) return;
  ultimo.set(chave, t);
  manda(s);
}

function acertou(p: Player, alvo: Entity, causa: EntityDamageCause, dano: number) {
  const chave = `${p.id}|${alvo.id}`;
  const g = golpes.get(chave); // não se apaga: dois golpes no mesmo tick contam os dois
  if (!g || now() - g.t > 1) return;
  const t = now();
  let s = pendentes.get(chave);
  if (!s) {
    // golpe solto sai na hora; contínuo, ou logo depois de outro número, espera completar o intervalo
    const antes = ultimo.get(chave) ?? -JUNTA;
    s = { p, alvo, dano: 0, critico: false, forte: false, quando: Math.max(antes + JUNTA, g.continuo ? t + JUNTA : t), onde: g.onde, meio: 0 };
    pendentes.set(chave, s);
  }
  s.dano += dano * g.extra;
  s.critico ||= g.critico;
  s.forte ||= !g.continuo && golpeForte(p, causa, dano >= 9);
  s.onde = { x: g.onde.x, y: g.onde.y + g.alto * 0.75, z: g.onde.z };
  s.meio = Math.max(0.55, Math.min(1.7, g.alto * 0.4));
  solta(chave, s);
}

world.beforeEvents.entityHurt.subscribe((ev) => {
  const src = ev.damageSource.damagingEntity;
  if (!NUMEROS.ligado || !(src instanceof Player) || ev.hurtEntity.typeId === "minecraft:player") return;
  try {
    if (!verNumeros(src)) return;
    const e = ev.hurtEntity;
    const causa = causaDe(ev);
    const golpe = causa === EntityDamageCause.entityAttack || causa === EntityDamageCause.projectile || causa === EntityDamageCause.magic;
    const onde = e.location;
    golpes.set(`${src.id}|${e.id}`, {
      onde,
      alto: Math.max(0.6, e.getHeadLocation().y - onde.y),
      // "override" (selos) não passa pela divisão da vida extra em combat.ts: o número já vem como o jogador sente
      extra: causa === EntityDamageCause.override ? 1 : vidaExtra(e),
      critico: (causa === EntityDamageCause.entityAttack && isBehind(src, e)) || foiSombra(e),
      continuo: !golpe || (danoDoMod.agora && !!danoDoMod.miudo),
      t: now(),
    });
    if (golpes.size > 300) golpes.clear();
  } catch {}
});

world.afterEvents.entityHurt.subscribe((ev) => {
  const src = ev.damageSource.damagingEntity;
  if (!NUMEROS.ligado || !(src instanceof Player) || ev.damage <= 0) return;
  try {
    if (verNumeros(src)) acertou(src, ev.hurtEntity, causaDe(ev), danoDe(ev));
  } catch {} // o alvo pode sumir no mesmo tick
});

aoDireto.push((alvo, fonte, causa, dano) => {
  if (NUMEROS.ligado && fonte instanceof Player && verNumeros(fonte)) acertou(fonte, alvo, causa, dano);
});

system.runInterval(() => {
  for (const [chave, s] of pendentes) solta(chave, s);
  if (ultimo.size > 300) ultimo.clear();
}, 1);
