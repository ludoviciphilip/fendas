/**
 * Luta do Devorador da Selva (chefe elite), pelas regras de docs/CHEFES.md: puxa, prende e engole.
 * Fase 1, "você sabe a distância dele?": puxão em linha, mordida, chicote e bote.
 * Fase 2 (60%), "como você sai de dentro?": engole. Sozinho sai golpeando por dentro; em grupo os outros ajudam.
 * Fase 3 (30%), "fome": raízes em linhas, botes seguidos e engolida mais rápida.
 * Prender alguém nunca pode dar defeito: `solta` é a única saída, pode ser chamada quantas vezes for, e uma varredura
 * devolve o controle a quem sobrou marcado (mundo recarregado, jogador que saiu preso, erro).
 */
import { ControlScheme, Entity, InputPermissionCategory, Player, Vector3, system, world } from "@minecraft/server";
import { chao } from "../classes/golpe_util";
import { getMarks, hurtHooks } from "../combat/combat";
import { camAtual, camOcupada, reapplyCameraMode } from "../core/camera";
import { RGBA, add, dealDamage, distXZ, fx, health, living, log, mul, now, playersNear, showTitle, sound, sub, up } from "../core/util";
import { golpe } from "../combat/guarda_dados";
import { alvoDaVez, esqueceChefe } from "./coop";
import { antiaereo } from "./antiaereo";
import { Vfx } from "../core/vfx";
import { Desenhos } from "./chefe_vfx";
import { Base, CEU, abre, acerta, alvos, aviso, cancela, conta, em, fecha, guinada, livre, lugar, mira, naLinha, noChao, noLeque, parado, porDistancia, rumo, safou, setAcao, sorteia, trava, umaVez, vira } from "./guardiao";

const FOLHA: RGBA = [0.45, 0.85, 0.25, 1];
const SEIVA: RGBA = [0.75, 0.95, 0.3, 1];
const CASCA: RGBA = [0.42, 0.3, 0.14, 0.9];
/** dano antes dos multiplicadores: leve 8, forte 12 */
export const DANO = { puxao: 8, morde: 12, chicote: 8, bote: 12, raizes: 8, cospe: 12, digere: 2 };
/** prazo dentro dele, golpes para sair e brecha de quem sai por esforço */
export const ENGOLE = { prazo: 120, forca: 6, brecha: 100 };
export const RAIZ_PRENDE = 20; // 1 s
const MARCA = "fendas:engolido";

export type Golpe = "puxao" | "morde" | "chicote" | "bote" | "engole" | "raizes" | "botes";
interface Preso {
  p: Player;
  id: string;
  dim: string;
  desde: number;
  origem: Vector3; // onde estava de pé quando foi pego: último recurso para devolver
  posto: Vector3; // onde fica preso
  forca: number;
  golpeEm: Map<string, number>;
}
export interface Luta extends Base {
  preso?: Preso;
  arte: Desenhos;
  avisos: Entity[]; // os desenhos no chão do golpe em curso: saem se ele for cortado
}
/** desenhos vivos na luta, avisos incluídos; o enfeite para 8 antes */
export const MAX_EFEITOS = 28;
const lutas = new Map<string, Luta>();
export const devTeste = { lutas, feitos: [] as string[], pausa: false, maxVivos: 0, arte: undefined as Desenhos | undefined };

// ================================ desenhos ================================
function ef(L: Luta, qual: Vfx, pos: Vector3, dir: Vector3 = CEU, o: { rola?: number; tam?: number; ticks?: number } = {}): Entity | undefined {
  const m = L.arte.poe(L.e.dimension, qual, pos, { dir, ...o });
  devTeste.maxVivos = Math.max(devTeste.maxVivos, L.arte.pico);
  return m;
}
function marcado(L: Luta, m: Entity | undefined) {
  if (m) L.avisos.push(m);
  devTeste.maxVivos = Math.max(devTeste.maxVivos, L.arte.pico);
}
function limpaAvisos(L: Luta) {
  for (const m of L.avisos) L.arte.apaga(m);
  L.avisos = [];
}
const piso = (e: Entity) => chao(e.dimension, e.location).y;
/** a boca dele */
const boca = (e: Entity, d: Vector3, frente = 0.9) => up(add(e.location, mul(d, frente)), 1.5);

// ================================ prender e soltar ================================
const presoDe = (id: string) => [...lutas.values()].find((L) => L.preso?.id === id);
function tentar(oque: string, f: () => void) {
  try {
    f();
  } catch (x) {
    log("devorador: " + oque + " falhou", String(x), (x as Error).stack ?? "");
  }
}
/** devolve controle, câmera e marca. Serve também para quem sobrou de um mundo recarregado. */
function devolve(p: Player) {
  tentar("devolver o movimento", () => p.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, true));
  tentar("apagar a marca", () => p.setDynamicProperty(MARCA, undefined));
  camOcupada.delete(p.id);
  camAtual.delete(p.id);
  tentar("devolver a câmera", () => reapplyCameraMode(p));
}
/** um lugar livre em volta do chefe para quem sai: à frente, dos lados, atrás; senão, onde estava */
function saida(L: Luta, P: Preso): Vector3 {
  try {
    if (L.e.isValid) {
      const a0 = Math.atan2(L.dir.z, L.dir.x);
      for (const r of [3, 2.2, 1.4])
        for (const d of [0, 0.7, -0.7, 1.5, -1.5, 2.3, -2.3, Math.PI]) {
          const q = lugar(L.e.dimension, add(L.e.location, { x: Math.cos(a0 + d) * r, y: 0, z: Math.sin(a0 + d) * r }), L.e.location.y);
          if (q && livre(L.e.dimension, up(L.e.location, 1.2), up(q, 1.2))) return q;
        }
    }
  } catch (x) {
    umaVez("procurar saída falhou", x);
  }
  return P.origem;
}
export type Motivo = "esforço" | "postura" | "prazo" | "morte" | "saiu" | "dimensão" | "levado" | "chefe" | "erro" | "cancelado";
/** a única saída de dentro dele. Idempotente. */
export function solta(L: Luta, motivo: Motivo) {
  const P = L.preso;
  if (!P) return;
  L.preso = undefined; // primeiro: nada abaixo pode deixar o estado preso
  conta(L, "solta:" + motivo);
  tentar("soltar", () => {
    if (!P.p.isValid) return; // saiu do jogo: a marca fica e a volta dele devolve o controle
    devolve(P.p);
    P.p.removeEffect("invisibility");
    // quem morreu, mudou de dimensão ou foi levado por outra coisa não é teleportado
    if (motivo === "dimensão" || motivo === "levado" || !living(P.p) || P.p.dimension.id !== P.dim) return;
    const q = saida(L, P);
    P.p.teleport(q);
    sound(P.p.dimension, "mob.slime.big", q, 1, 0.6);
    fx(P.p.dimension, "fendas:burst", up(q, 1), { color: SEIVA, count: 24, speed: 5, size: 0.14 });
  });
}
/** golpe de quem está dentro (clique de atacar) */
export function golpeDeDentro(p: Player): boolean {
  const L = presoDe(p.id);
  const P = L?.preso;
  if (!L || !P) return false;
  const t = now();
  if (t - (P.golpeEm.get(p.id) ?? -99) < 2) return false;
  P.golpeEm.set(p.id, t);
  P.forca++;
  conta(L, "golpe:dentro");
  return true;
}
function mostra(P: Preso) {
  const cheio = Math.min(ENGOLE.forca, P.forca);
  tentar("aviso de preso", () => P.p.onScreenDisplay.setActionBar(`§eGolpeie para sair! §a${"■".repeat(cheio)}§8${"■".repeat(ENGOLE.forca - cheio)} §7${Math.max(0, Math.ceil((P.desde + ENGOLE.prazo - now()) / 20))} s`));
}
function engolido(L: Luta, p: Player) {
  const e = L.e;
  const d = L.dir;
  const frente = lugar(e.dimension, add(e.location, mul(d, 1.7)), e.location.y);
  const posto = frente && livre(e.dimension, up(e.location, 1.2), up(frente, 1.2)) ? frente : { ...e.location };
  // a marca vem antes de tudo: se o resto falhar ou o mundo cair, a varredura devolve o controle
  p.setDynamicProperty(MARCA, true);
  L.preso = { p, id: p.id, dim: p.dimension.id, desde: now(), origem: { ...p.location }, posto, forca: 0, golpeEm: new Map() };
  L.golpe = "digere";
  L.ocupadoAte = L.livreEm = now() + 1e7;
  conta(L, "engoliu");
  p.inputPermissions.setPermissionCategory(InputPermissionCategory.Movement, false);
  // câmera: a presa no alvo ficaria girando a um palmo dele. Enquanto durar, a visão comum do jogo, que não tira o clique.
  camOcupada.set(p.id, now() + ENGOLE.prazo + 4);
  camAtual.delete(p.id);
  tentar("câmera", () => {
    p.camera.clear();
    p.setControlScheme(ControlScheme.LockedPlayerRelativeStrafe); // o controle comum (CORPO em camera_acao.ts)
  });
  p.clearVelocity();
  p.teleport(posto, { facingLocation: up(e.location, 2) });
  sound(e.dimension, "mob.ravager.bite", e.location, 1, 0.5);
  sound(e.dimension, "random.burp", e.location, 1, 0.5);
  showTitle(p, " ", { subtitle: "§cEle te engoliu! §eAtaque para sair", fadeInDuration: 2, stayDuration: 40, fadeOutDuration: 8 });
  mostra(L.preso);
  em(L, 4, () => setAcao(e, 14));
}
/** depois que sai: cospe, e se foi por esforço ele fica aberto */
function cospe(L: Luta, aberto: boolean) {
  L.vez++;
  L.golpe = "cospe";
  setAcao(L.e, 15);
  sound(L.e.dimension, "mob.llama.spit", L.e.location, 1, 0.5);
  ef(L, "dv_esporos", boca(L.e, L.dir, 1.4), L.dir);
  if (aberto) return fecha(L, 8, ENGOLE.brecha, 18);
  em(L, 16, () => {
    L.golpe = undefined;
    setAcao(L.e, 0);
  });
  L.ocupadoAte = now() + 16;
  L.livreEm = now() + 30;
}
/** um tick de quem está preso */
function cuidaPreso(L: Luta) {
  const P = L.preso!;
  const e = L.e;
  const p = P.p;
  const t = now();
  if (!e.isValid || !living(e)) return solta(L, "chefe");
  if (!p.isValid) return acabou(L, "saiu");
  if (!living(p)) return acabou(L, "morte");
  if (p.dimension.id !== P.dim) return acabou(L, "dimensão");
  if (distXZ(p.location, P.posto) > 6 || Math.abs(p.location.y - P.posto.y) > 6) return acabou(L, "levado");
  // postura quebrada: o atordoamento já é a brecha
  if (t < getMarks(e).stunUntil) return acabou(L, "postura");
  if (P.forca >= ENGOLE.forca) {
    solta(L, "esforço");
    return cospe(L, true);
  }
  if (t >= P.desde + ENGOLE.prazo) {
    solta(L, "prazo");
    cospe(L, false);
    golpe("devorador:cospe", () => dealDamage(p, DANO.cospe, e, "entityAttack"));
    return void tentar("cuspe", () => p.applyKnockback({ x: L.dir.x * 1.4, z: L.dir.z * 1.4 }, 0.45));
  }
  parado(e, 6);
  e.setRotation(guinada(L.dir));
  if (Math.hypot(p.location.x - P.posto.x, p.location.z - P.posto.z) > 0.2 || Math.abs(p.location.y - P.posto.y) > 0.6) p.teleport(P.posto);
  const dentro = t - P.desde;
  if (dentro % 5 === 0) mostra(P);
  if (dentro && dentro % 20 === 0) {
    sound(e.dimension, "random.eat", e.location, 1, 0.5);
    fx(e.dimension, "fendas:burst", up(P.posto, 1), { color: SEIVA, count: 10, speed: 1.5, size: 0.12 });
    // digestão: incomoda, mas não mata
    if ((health(p)?.currentValue ?? 0) > 6) golpe("devorador:digere", () => dealDamage(p, DANO.digere, e, "entityAttack"));
  }
}
/** o preso sumiu por fora: solta e volta à luta sem brecha */
function acabou(L: Luta, motivo: Motivo) {
  solta(L, motivo);
  if (L.e.isValid && living(L.e)) cancela(L);
}

system.runInterval(() => {
  for (const [id, L] of lutas) {
    if (!L.preso) {
      if (!L.e.isValid) (L.vez++, L.arte.limpa(), lutas.delete(id), esqueceChefe(id));
      continue;
    }
    try {
      cuidaPreso(L);
    } catch (x) {
      log("devorador: erro com alguém preso, soltando", String(x), (x as Error).stack ?? "");
      solta(L, "erro");
      tentar("cancelar", () => L.e.isValid && cancela(L));
    }
  }
}, 1);
// quem ficou marcado sem ninguém segurando (mundo recarregado, saiu preso): devolve o controle
function varreMarcados() {
  for (const p of world.getAllPlayers())
    tentar("varrer presos", () => {
      if (p.getDynamicProperty(MARCA) && !presoDe(p.id)) devolve(p);
    });
}
system.runInterval(varreMarcados, 20);
world.afterEvents.playerSpawn.subscribe(() => system.runTimeout(varreMarcados, 6));
world.afterEvents.playerLeave.subscribe((ev) => {
  const L = presoDe(ev.playerId);
  if (L) acabou(L, "saiu");
});
world.afterEvents.playerDimensionChange.subscribe((ev) => {
  const L = presoDe(ev.player.id);
  if (L) acabou(L, "dimensão");
});
world.afterEvents.entityDie.subscribe((ev) => {
  const L = presoDe(ev.deadEntity.id);
  if (L) acabou(L, "morte");
});
world.afterEvents.playerSwingStart.subscribe((ev) => {
  if (ev.swingSource === "Attack" || ev.swingSource === "Mine") golpeDeDentro(ev.player);
});

// ================================ golpes ================================
/** cipó em linha: saia da linha, ou será puxado até a boca */
function puxao(L: Luta, alvo: Player) {
  const e = L.e;
  em(L, 1, () => {
    setAcao(e, 1);
    parado(e, 24);
    vira(L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.ravager.ambient", e.location, 1, 1.2);
    ef(L, "dv_clarao", boca(e, L.dir), L.dir, { tam: 1.6 });
  });
  mira(L, alvo, 1, 22, 9);
  /** até onde o cipó chega antes da parede, de meio em meio bloco como o golpe confere */
  const alcance = (d: Vector3) => {
    let k = 2;
    while (k < 10 && livre(e.dimension, up(e.location, 1.5), up(add(e.location, mul(d, k + 0.5)), 1))) k += 0.5;
    return k;
  };
  // a mira travou no 13
  em(L, 14, () => marcado(L, L.arte.faixa(e.dimension, "dv", { x: e.location.x, y: piso(e), z: e.location.z }, L.dir, 0, alcance(L.dir), 1.1, 12)));
  for (const t of [14, 18])
    em(L, t, () => {
      for (let k = 2; k <= 10; k += 1.5) fx(e.dimension, "fendas:mote", up(add(e.location, mul(L.dir, k)), 0.3), { color: CASCA, count: 2, speed: 0.4, size: 0.1 });
    });
  em(L, 19, () => (setAcao(e, 2), void trava(L)));
  em(L, 23, () => {
    const d = trava(L);
    conta(L, "solta:puxao");
    sound(e.dimension, "item.trident.throw", e.location, 1, 0.6);
    for (let k = 2; k <= 10; k++) if (livre(e.dimension, up(e.location, 1.2), up(add(e.location, mul(d, k)), 1.2))) fx(e.dimension, "fendas:streak", up(add(e.location, mul(d, k)), 1.1), { color: FOLHA, dir: d, radius: 1.2, size: 0.14, life: 0.3 });
    L.arte.fio(e.dimension, "dv_vinha", boca(e, d), up(add(e.location, mul(d, alcance(d))), 1), 9, 1.3);
    ef(L, "dev_cipo", add(up(e.location, 1.2), mul(d, 4)), d, { tam: 2 });
    for (const p of alvos(e, 11)) {
      const r = naLinha(e.location, d, p.location);
      if (r.frente < 0 || r.frente > 10 || r.lado > 1.1 || Math.abs(p.location.y - e.location.y) > 2.5 || !livre(e.dimension, up(e.location, 1.5), up(p.location, 1))) continue;
      const volta = rumo(p.location, e.location);
      const forca = Math.max(0, Math.min(2.2, (r.frente - 2.5) * 0.3)); // para antes de entrar nele
      acerta(L, p, DANO.puxao, volta, forca, 0.25, "puxao", FOLHA, () => {
        ef(L, "dv_impacto", up(p.location, 1), d, { tam: 0.8 });
        L.arte.fio(e.dimension, "dv_vinha", boca(e, d), up(p.location, 1), 6);
      });
    }
  });
  fecha(L, 30, 28, 3);
}
/** mordida curta: recue ou saia da frente */
function morde(L: Luta, alvo: Player) {
  const e = L.e;
  em(L, 1, () => {
    setAcao(e, 6);
    parado(e, 22);
    vira(L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.wolf.growl", e.location, 1, 0.5);
  });
  mira(L, alvo, 1, 13, 7);
  em(L, 11, () => (setAcao(e, 7), void trava(L)));
  em(L, 13, () => {
    const d = trava(L);
    conta(L, "solta:morde");
    ef(L, "dev_mordida", up(add(e.location, mul(d, 1.6)), 1.3), d, { rola: 90, tam: 1.2 });
    sound(e.dimension, "mob.ravager.bite", e.location, 1, 0.8);
    for (const p of noLeque(e, d, 3.6, 0.5, 1)) acerta(L, p, DANO.morde, d, 0.7, 0.3, "morde", SEIVA);
  });
  em(L, 24, () => {
    L.golpe = undefined;
    setAcao(e, 0);
  });
  L.ocupadoAte = now() + 24;
  L.livreEm = L.ocupadoAte + (L.fase >= 2 ? 2 : 10);
}
/** chicote rasteiro em arco: pule, vá para trás dele ou saia do alcance */
function chicote(L: Luta, alvo: Player) {
  const e = L.e;
  em(L, 1, () => {
    setAcao(e, 8);
    parado(e, 22);
    vira(L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.ravager.ambient", e.location, 1, 0.8);
  });
  mira(L, alvo, 1, 16, 8);
  em(L, 13, () => (setAcao(e, 9), void trava(L)));
  em(L, 16, () => {
    const d = trava(L);
    conta(L, "solta:chicote");
    ef(L, "dev_chicote", up(add(e.location, mul(d, 1.5)), 0.5), d, { tam: 2.4 });
    sound(e.dimension, "item.trident.riptide_1", e.location, 1, 1.3);
    for (const p of noLeque(e, d, 5.5, -0.2, 1)) if (noChao(e.dimension, p)) acerta(L, p, DANO.chicote, rumo(e.location, p.location), 1, 0.35, "chicote", FOLHA);
  });
  fecha(L, 24, 20, 18);
}
/** um salto até onde a pessoa estava quando ele travou: saia dali */
function salto(L: Luta, alvo: Player, t0: number) {
  const e = L.e;
  let de: Vector3 = e.location;
  let para: Vector3 = e.location;
  em(L, t0, () => {
    setAcao(e, 10);
    parado(e, 30);
    vira(L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.ravager.roar", e.location, 0.6, 1.3);
  });
  for (let t = 1; t <= 9; t++)
    em(L, t0 + t, () => {
      if (living(alvo)) vira(L, rumo(e.location, alvo.location));
    });
  em(L, t0 + 10, () => {
    // o ponto de queda trava aqui: até lá são 17 ticks para sair dele
    de = { ...e.location };
    const q = living(alvo) ? alvo.location : de;
    const d = rumo(de, q);
    vira(L, d);
    para = de;
    for (let r = Math.min(14, distXZ(de, q)); r > 0; r -= 1) {
      const c = lugar(e.dimension, add(de, mul(d, r)), q.y);
      if (c && livre(e.dimension, up(de, 1.5), up(c, 1.5))) {
        para = c;
        break;
      }
    }
    fx(e.dimension, "fendas:burst", up(de, 0.2), { color: CASCA, count: 16, speed: 2.5, size: 0.12 });
    // investida: o aro é o raio da queda (2,8)
    marcado(L, L.arte.aro(e.dimension, "dv", para, 2.8, 17));
  });
  em(L, t0 + 16, () => {
    setAcao(e, 11);
    conta(L, "solta:bote");
    sound(e.dimension, "mob.enderdragon.flap", e.location, 1, 0.8);
  });
  for (let k = 1; k <= 11; k++)
    em(L, t0 + 16 + k, () => {
      const f = k / 11;
      const q = { x: de.x + (para.x - de.x) * f, y: de.y + (para.y - de.y) * f, z: de.z + (para.z - de.z) * f };
      const alto = up(q, Math.sin(f * Math.PI) * 2.5);
      // teto baixo: o arco achata
      e.teleport(k < 11 && livre(e.dimension, up(q, 1), up(alto, 3)) ? alto : q, { rotation: guinada(L.dir) });
      e.clearVelocity();
    });
  em(L, t0 + 27, () => {
    const c = e.location;
    ef(L, "dev_onda", up(c, 0.1), CEU, { tam: 0.7 });
    sound(e.dimension, "mob.ravager.step", c, 1, 0.4);
    sound(e.dimension, "random.explode", c, 0.5, 0.9);
    for (const p of alvos(e, 4)) if (distXZ(p.location, c) <= 2.8 && Math.abs(p.location.y - c.y) < 2) acerta(L, p, DANO.bote, rumo(c, p.location), 0.9, 0.35, "bote", SEIVA);
  });
  return t0 + 28;
}
function bote(L: Luta, alvo: Player) {
  fecha(L, salto(L, alvo, 1), 30, 18);
}
function botes(L: Luta, alvo: Player) {
  let t = 1;
  for (let i = 0; i < 3; i++) t = salto(L, alvo, t) + 4;
  fecha(L, t - 4, 50, 18);
}
/** aviso longo e a boca se fecha: saia da frente. Quem é pego fica dentro. */
function engole(L: Luta, alvo: Player) {
  const e = L.e;
  const w = L.fase >= 2 ? 17 : 22;
  em(L, 1, () => {
    setAcao(e, 12);
    parado(e, w + 10);
    vira(L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.warden.sniff", e.location, 1, 0.7);
  });
  for (let t = 3; t < w; t += 5)
    em(L, t, () => {
      sound(e.dimension, "random.breath", e.location, 1, 0.4);
      fx(e.dimension, "fendas:converge", up(add(e.location, mul(L.dir, 2.2)), 1.3), { color: SEIVA, count: 16, radius: 1.8 });
    });
  mira(L, alvo, 1, w + 5, 11);
  em(L, w + 1, () => (setAcao(e, 13), void trava(L)));
  em(L, w + 5, () => {
    const d = trava(L);
    conta(L, "solta:engole");
    const q = lugar(e.dimension, add(e.location, mul(d, 1)), e.location.y);
    if (q && livre(e.dimension, up(e.location, 1.5), up(add(e.location, mul(d, 1.8)), 1.5))) e.teleport({ x: e.location.x + d.x, y: q.y, z: e.location.z + d.z }, { rotation: guinada(d) });
    ef(L, "dev_mordida", up(add(e.location, mul(d, 1.6)), 1.3), d, { rola: 90, tam: 1.8 });
    sound(e.dimension, "mob.ravager.bite", e.location, 1, 0.5);
    const pego = porDistancia(e, noLeque(e, d, 3.6, 0.75, 0.8)).find((p) => !safou(p) && !p.getDynamicProperty(MARCA));
    if (!pego) return;
    L.vez++; // o fim "errou" deixa de valer
    engolido(L, pego);
  });
  fecha(L, w + 10, 30, 18);
}
/** raízes em três linhas que abrem em leque: fique entre elas */
function raizes(L: Luta, alvo: Player) {
  const e = L.e;
  em(L, 1, () => {
    setAcao(e, 16);
    parado(e, 40);
    vira(L, rumo(e.location, alvo.location));
    sound(e.dimension, "mob.warden.roar", e.location, 0.7, 1.4);
    ef(L, "dv_clarao", up(e.location, 2), L.dir, { tam: 2 });
  });
  mira(L, alvo, 1, 9, 1);
  let linhas: Vector3[] = [];
  em(L, 9, () => {
    sound(e.dimension, "dig.grass", e.location, 1, 0.5);
    const a = Math.atan2(L.dir.z, L.dir.x);
    linhas = [-0.75, 0, 0.75].map((d) => ({ x: Math.cos(a + d), y: 0, z: Math.sin(a + d) }));
    ef(L, "dv_esporos", up(e.location, 0.2), L.dir, { tam: 1.2 });
    // cada faixa vai até onde a linha de raízes vai (parede e barranco cortam), com 0,8 para cada lado
    for (const d of linhas) {
      let n = 0;
      for (; n < 8; n++) {
        const q = chao(e.dimension, add(e.location, mul(d, (n + 1) * 1.5)));
        if (Math.abs(q.y - e.location.y) > 2 || !livre(e.dimension, up(e.location, 1.2), up(q, 0.8))) break;
      }
      if (n) marcado(L, L.arte.faixa(e.dimension, "dv", { x: e.location.x, y: piso(e), z: e.location.z }, d, 0, n * 1.5 + 0.4, 0.8, 22 + n - 9));
    }
  });
  for (const t of [10, 14, 18])
    em(L, t, () => {
      for (const d of linhas) for (let k = 1.5; k <= 12; k += 1.5) fx(e.dimension, "fendas:burst", up(chao(e.dimension, add(e.location, mul(d, k))), 0.1), { color: CASCA, count: 2, speed: 0.8, size: 0.09 });
    });
  const ja = new Set<string>();
  const paradas = new Set<number>();
  for (let k = 1; k <= 8; k++)
    em(L, 22 + k, () => {
      const r = k * 1.5;
      linhas.forEach((d, i) => {
        if (paradas.has(i)) return;
        const q = chao(e.dimension, add(e.location, mul(d, r)));
        if (Math.abs(q.y - e.location.y) > 2 || !livre(e.dimension, up(e.location, 1.2), up(q, 0.8))) return void paradas.add(i);
        if (k % 2 === 0 || i === 1) ef(L, "dev_raiz", q, d, { tam: 0.9 });
        fx(e.dimension, "fendas:shards", up(q, 0.4), { color: FOLHA, count: 6, speed: 2.5, size: 0.11 });
      });
      if (k === 1) conta(L, "solta:raizes");
      sound(e.dimension, "dig.wood", add(e.location, mul(L.dir, r)), 1, 0.6);
      for (const p of alvos(e, r + 1.5)) {
        if (ja.has(p.id) || !noChao(e.dimension, p)) continue;
        const pega = linhas.some((d, i) => {
          const n = naLinha(e.location, d, p.location);
          return !paradas.has(i) && n.lado <= 0.8 && n.frente > 0 && n.frente <= r + 0.4 && n.frente > r - 1.9;
        });
        if (!pega) continue;
        ja.add(p.id);
        acerta(L, p, DANO.raizes, CEU, 0, 0, "raizes", FOLHA, () => {
          ef(L, "dv_impacto", up(p.location, 0.6), CEU, { tam: 0.8 });
          L.arte.segue(ef(L, "dv_laco", p.location, CEU, { ticks: RAIZ_PRENDE }), () => (living(p) ? { pos: p.location } : undefined));
          p.clearVelocity();
          p.addEffect("slowness", RAIZ_PRENDE, { amplifier: 7, showParticles: false });
          for (const h of [0.2, 0.7]) fx(p.dimension, "fendas:runes", up(p.location, h), { color: FOLHA, radius: 0.6, count: 8 });
        });
      }
    });
  fecha(L, 34, 34, 18);
}

export function comeca(L: Luta, g: Golpe, alvo: Player) {
  cancela(L);
  L.golpe = g;
  L.ultimo = g;
  conta(L, "usa:" + g);
  const ate = ({ puxao: 90, bote: 90, engole: L.fase >= 2 ? 240 : 320, raizes: 170, botes: 220 } as Partial<Record<Golpe, number>>)[g];
  if (ate) L.recarga[g] = now() + ate;
  if (g === "puxao") puxao(L, alvo);
  else if (g === "morde") morde(L, alvo);
  else if (g === "chicote") chicote(L, alvo);
  else if (g === "bote") bote(L, alvo);
  else if (g === "engole") engole(L, alvo);
  else if (g === "raizes") raizes(L, alvo);
  else botes(L, alvo);
}

function escolhe(L: Luta, alvo: Player): Golpe | undefined {
  const d = distXZ(alvo.location, L.e.location);
  const op: [Golpe, number][] = [];
  if (d <= 3.6) op.push(["morde", 5], ["chicote", 3]);
  else if (d <= 5.5) op.push(["chicote", 4], ["puxao", 3], ["bote", 2]);
  else if (d <= 10) op.push(["puxao", 5], ["bote", 4]);
  else if (d <= 18) op.push(["bote", 5]);
  if (L.fase >= 1 && d <= 5) op.push(["engole", 8]);
  if (L.fase >= 2 && d <= 12) op.push(["raizes", 6], ["botes", 5]);
  return sorteia(L, op) as Golpe | undefined;
}

const SUBTITULOS = ["§7A mata prende a respiração.", "§aNada volta das raízes.", "§cFome"];
function trocaFase(L: Luta, fase: number) {
  const e = L.e;
  if (fase) cancela(L);
  L.fase = fase;
  conta(L, "fase" + (fase + 1));
  aviso(alvos(e, 40), "§2Devorador da Selva", SUBTITULOS[fase]);
  if (!fase) {
    L.livreEm = now() + 24;
    return void sound(e.dimension, "mob.ravager.ambient", e.location, 1, 0.6);
  }
  L.golpe = "grito";
  L.ocupadoAte = now() + 30;
  L.livreEm = now() + 36;
  L.recarga = {};
  e.addEffect("resistance", 26, { amplifier: 3, showParticles: false });
  parado(e, 30);
  em(L, 1, () => {
    setAcao(e, 17);
    sound(e.dimension, "mob.warden.roar", e.location, 1, 1);
    ef(L, "dev_onda", up(e.location, 0.1), CEU, { tam: 1.8 });
    ef(L, "dev_racha", e.location, L.dir, { tam: 1.5 });
    ef(L, "dv_esporos", up(e.location, 0.2), L.dir, { tam: 2.2 });
    ef(L, "dv_clarao", up(e.location, 2.2), L.dir, { tam: 3 });
    for (const p of alvos(e, 5)) tentar("abrir espaço", () => p.applyKnockback({ x: rumo(e.location, p.location).x * 1.3, z: rumo(e.location, p.location).z * 1.3 }, 0.35));
  });
  em(L, 28, () => {
    L.golpe = undefined;
    setAcao(e, 0);
  });
}

/** chamado por enemies.ts no lugar da IA comum */
export function lutaDevorador(e: Entity, fase: number) {
  if (lutas.get(e.id)?.preso) return void (lutas.get(e.id)!.vistoEm = now()); // com alguém dentro, quem manda é `cuidaPreso`
  const a = abre<Luta>(
    lutas,
    e,
    (b) => {
      const L: Luta = Object.assign(b, { arte: (devTeste.arte = new Desenhos(MAX_EFEITOS, 8)), avisos: [] as Entity[] });
      L.aoCancelar = () => (limpaAvisos(L), solta(L, "cancelado"));
      return L;
    },
    devTeste.feitos,
    "devorador",
  );
  if (!a) return;
  const { L, alvo } = a;
  const t = now();
  if (!L.apresentado) {
    L.apresentado = true;
    return trocaFase(L, 0);
  }
  if (fase > L.fase && L.golpe !== "grito") return trocaFase(L, L.fase + 1);
  if (t < getMarks(e).stunUntil) {
    if (L.golpe) cancela(L);
    return;
  }
  const d = distXZ(alvo.location, e.location);
  if (t >= L.ocupadoAte) {
    vira(L, rumo(e.location, alvo.location));
    if (L.fase >= 2 || d > 8) e.addEffect("speed", 10, { amplifier: L.fase >= 2 ? 2 : 1, showParticles: false });
  }
  if (t < L.livreEm || devTeste.pausa) return;
  const ar = antiaereo(e, "devorador", L); // o cipó alcança o ar
  if (ar) return void ((L.aberto = false), (L.golpe = undefined), (L.ocupadoAte = L.livreEm = t + ar));
  const vez = alvoDaVez(e, porDistancia(e, alvos(e, 28)), L.alvo) ?? alvo;
  const g = escolhe(L, vez);
  if (!g) return;
  L.alvo = vez.id;
  comeca(L, g, vez);
}
/** morte do chefe ou luta desfeita: quem estiver dentro sai na hora */
export function morreDevorador(e: Entity) {
  const L = lutas.get(e.id);
  if (!L) return;
  esqueceChefe(e.id);
  solta(L, "chefe");
  L.vez++;
  L.arte.limpa();
  lutas.delete(e.id);
}
hurtHooks.push((ev) => {
  const causa = ev.damageSource.cause as string;
  if (causa === "override" || causa === "selfDestruct" || causa === "void") return;
  // preso não sufoca
  if (causa === "suffocation" && presoDe(ev.hurtEntity.id)) return void (ev.cancel = true);
  const L = lutas.get(ev.hurtEntity.id);
  if (!L) return;
  if (L.aberto) ev.damage *= 1.25;
  // em grupo, quem bate nele ajuda a soltar
  const P = L.preso;
  const a = ev.damageSource.damagingEntity;
  if (!P || a?.typeId !== "minecraft:player" || a.id === P.id || now() - (P.golpeEm.get(a.id) ?? -99) < 4) return;
  P.golpeEm.set(a.id, now());
  P.forca++;
  conta(L, "golpe:fora");
});
