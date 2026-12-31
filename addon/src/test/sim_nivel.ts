/**
 * Nível sem limite e XP de luta (combat/xp.ts, combat/curva.ts). Jogadores e inimigos são de mentira (objetos do próprio
 * teste), então roda no servidor e no node. Imprime a tabela de dano por classe. scriptevent fendas:simnivel
 */
import { ItemStack, Player, system } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { CATALYSTS, curve, potenciaDe, weaponMult } from "../build/scaling";
import { CLASSES, CLASS_BY_ID } from "../classes/defs";
import { danoReal } from "../combat/combat";
import { ATTR_MAX } from "../combat/curva";
import { addXp, total, vidaMaxima, xpToNext } from "../combat/state";
import { GERADOR, XP, esquece, fatorNivel, feriu, lutou, marcaGerador, nivelDoInimigo, xpDaMorte, xpDeChefe, xpMundo, xpTeste } from "../combat/xp";
import { AttrKey, freshData, getData } from "../core/data";
import { log } from "../core/util";
import { soltou } from "../magia/ajustes";
import { liberado } from "../races/poderes";

export const NIVEIS = [1, 10, 20, 40, 80, 150];

let serie = 0;
const nada = () => {};
export const dimFalsa = (id = "minecraft:overworld", gerador = false) =>
  ({ id, playSound: nada, spawnParticle: nada, containsBlock: () => gerador, getEntities: () => [], getPlayers: () => [] }) as never;

/** jogador de mentira: só o que a ficha, a XP e o dano perguntam. `salvo` = ficha gravada */
export function jogador(x = 0, z = 0, salvo?: string, mao?: string) {
  const props = new Map<string, unknown>(salvo ? [["fendas:p", salvo]] : []);
  const avisos: string[] = [];
  const equip = { getEquipment: (s: string) => (s === "Mainhand" && p.mao ? item(p.mao) : undefined) };
  const p = {
    id: `sim_nivel_${++serie}`,
    name: "Sim",
    typeId: "minecraft:player",
    isValid: true,
    mao,
    avisos,
    location: { x, y: 64, z },
    dimension: dimFalsa(),
    getDynamicProperty: (k: string) => props.get(k),
    setDynamicProperty: (k: string, v: unknown) => void props.set(k, v),
    getComponent: (k: string) => (k === "minecraft:equippable" ? equip : undefined),
    getEffect: () => undefined,
    sendMessage: (t: string) => void avisos.push(t),
    onScreenDisplay: { setTitle: nada, updateSubtitle: nada, setActionBar: nada },
  };
  return p as typeof p & Player;
}
const item = (id: string) => ({ typeId: id, getLore: () => [], getComponent: () => undefined }) as unknown as ItemStack;

export function inimigo(kind: string, vida: number, extra: Record<string, unknown> = {}, x = 0, z = 0, dim = "minecraft:overworld") {
  const props = new Map<string, unknown>(Object.entries({ "fendas:kind": kind, ...extra }));
  return {
    id: `sim_mob_${++serie}`,
    typeId: "fendas:" + kind,
    isValid: true,
    location: { x, y: 64, z },
    dimension: dimFalsa(dim),
    getDynamicProperty: (k: string) => props.get(k),
    setDynamicProperty: (k: string, v: unknown) => void props.set(k, v),
    getComponent: (k: string) => (k === "minecraft:health" ? { effectiveMax: vida } : undefined),
    matches: () => true,
  } as never as import("@minecraft/server").Entity;
}

/** XP total acumulada: serve para comparar antes e depois, mesmo subindo de nível */
const soma = (p: Player) => {
  const d = getData(p);
  let s = d.xp;
  for (let l = 1; l < d.lvl; l++) s += xpToNext(l);
  return s;
};

function ficha(p: Player, lvl: number) {
  const d = getData(p);
  Object.assign(d, { lvl, xp: 0, rest: 0 });
  return d;
}

// ---------------- tabela de dano ----------------
/** onde cada origem põe os pontos (em ordem, até 99) e o que ela usa para bater */
export const BUILD: Record<string, { pontos: AttrKey[]; corpo?: AttrKey[]; arma?: string; foco?: string; magia?: string }> = {
  guerreiro: { pontos: ["for", "des", "vig"], arma: "minecraft:iron_sword" },
  paladino: { pontos: ["fe", "for", "vig"], corpo: ["for", "fe", "vig"], arma: "fendas:maca_ferro", foco: "fendas:selo_sagrado", magia: "luz" },
  arqueiro: { pontos: ["des", "for", "vig"], arma: "fendas:arco_curto" },
  assassino: { pontos: ["des", "for", "vig"], arma: "fendas:adaga_ferro" },
  monge: { pontos: ["des", "for", "vig"], arma: "fendas:luvas_ferro" },
  mago: { pontos: ["int", "fe", "men"], foco: "fendas:cajado_aprendiz", magia: "orbe" },
  feiticeiro: { pontos: ["int", "fe", "men"], foco: "fendas:varinha_aprendiz", magia: "lanca_raios" },
  bruxo: { pontos: ["pre", "int", "fe"], foco: "fendas:varinha_aprendiz", magia: "fogo_fatuo" },
  druida: { pontos: ["fe", "int", "men"], foco: "fendas:selo_sagrado", magia: "luz" },
  bardo: { pontos: ["fe", "des", "men"], foco: "fendas:violino_tempestade", magia: "estrondo" },
};

/** dano de um golpe leve e de uma magia, com 2 pontos por nível no atributo principal (híbrido: um personagem para cada) */
export function danos(cls: string, lvl: number): { golpe?: number; magia?: number } {
  const b = BUILD[cls];
  const monta = (ordem: AttrKey[]) => {
    const p = jogador(0, 0, undefined, b.arma);
    const d = getData(p);
    const c = CLASS_BY_ID.get(cls)!;
    Object.assign(d, { cls, lvl });
    for (const k of Object.keys(d.attr) as AttrKey[]) d.attr[k] = 1 + (c.attrs[k] ?? 0);
    let livres = 2 * (lvl - 1);
    for (const k of ordem) {
      const n = Math.min(livres, ATTR_MAX - total(d, k));
      d.bonus[k] += n;
      livres -= n;
    }
    return p;
  };
  const golpe = b.arma ? danoReal(monta(b.corpo ?? b.pontos), item(b.arma)) : undefined;
  const cat = b.foco ? CATALYSTS[b.foco] : undefined;
  const magia = cat && b.magia ? SKILLS[b.magia].base * potenciaDe(monta(b.pontos), cat, cls === "bruxo") : undefined;
  return { golpe, magia };
}

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simnivel]", n, x));
  log("----- sim nivel começou -----");
  const mundo = { ...xpMundo };
  let relogio = 100000;
  let gente: Player[] = [];
  xpMundo.agora = () => relogio;
  xpMundo.jogadores = () => gente;
  const usados: Player[] = [];
  const novo = (lvl: number, x = 0, z = 0) => {
    const p = jogador(x, z);
    ficha(p, lvl);
    usados.push(p);
    return p;
  };
  const mata = (p: Player, o: Partial<{ x: number; z: number; kind: string; vida: number; base: number; extra: Record<string, unknown> }> = {}) => {
    const m = inimigo(o.kind ?? "bandido_raso", o.vida ?? 28, o.extra, o.x ?? p.location.x, o.z ?? p.location.z);
    feriu(m, p, 5);
    const antes = soma(p);
    xpDaMorte(m, p, o.kind ?? "bandido_raso", o.base ?? 100);
    return soma(p) - antes;
  };
  try {
    // ---- sem limite de nível ----
    const a = novo(19);
    gente = [a];
    let precisa = 0;
    for (let l = 19; l < 150; l++) precisa += xpToNext(l);
    addXp(a, precisa);
    check("passa do 20 e chega ao 150", getData(a).lvl === 150 && getData(a).xp === 0, `nível ${getData(a).lvl}`);
    check("cada nível dá 2 pontos", getData(a).pts === 2 * 131, String(getData(a).pts));
    const d = getData(a);
    d.attr.int = 10;
    d.bonus.int = 200;
    check("atributo para em 99", total(d, "int") === 99, String(total(d, "int")));
    Object.assign(d, { cls: "guerreiro" });
    d.bonus.vig = 98;
    check("vida no máximo cabe no coração extra", vidaMaxima(d) <= 20 + 4 * 256 && vidaMaxima(d) > 100, String(vidaMaxima(d)));
    check("curva igual à antiga até 40", [1, 10, 20, 30, 40].every((v) => Math.abs(curve(v) - [0, 0.225, 0.475, 0.6, 0.725][[1, 10, 20, 30, 40].indexOf(v)]) < 1e-9));
    const g = (1 + 1.25 * curve(99)) / (1 + 1.25 * curve(40));
    check("de 40 a 99 um cajado A ganha bem mais que antes", g > 1.35 && g < 1.45, g.toFixed(3));
    check("5º poder pede a vitória sobre a Zéfira", (() => {
      const q = novo(150);
      const e = getData(q);
      e.race = "herdeiro";
      e.rep.herdeiro = 100;
      e.provas = ["qualquer"];
      return !liberado(q, "qualquer");
    })());

    // ---- dado antigo ----
    const velho = freshData() as unknown as Record<string, any>;
    delete velho.attr.pre;
    delete velho.bonus.pre;
    Object.assign(velho, { v: 1, cls: "bruxo", lvl: 20, pts: 3, learned: ["maldicao", "fogo_fatuo", "erguer_ossos"] });
    Object.assign(velho.attr, { fe: 8, men: 6, vig: 6, int: 4 });
    Object.assign(velho.bonus, { fe: 10, int: 25 });
    const v = getData(jogador(0, 0, JSON.stringify(velho)));
    check("ficha antiga: ganha Presságio 1", v.attr.pre === 1 && v.bonus.pre === 0 && total(v, "pre") === 1, `${v.attr.pre}`);
    check("ficha antiga: não perde pontos nem nível", v.attr.fe === 8 && v.bonus.fe === 10 && v.bonus.int === 25 && v.pts === 3 && v.lvl === 20);
    check("ficha antiga: o que já sabia não passa a pedir Presságio", ["maldicao", "fogo_fatuo", "erguer_ossos"].every((i) => v.preLivre?.includes(i)));
    const semNada = freshData() as unknown as Record<string, any>;
    delete semNada.attr.pre;
    check("ficha antiga sem origem fica como estava", getData(jogador(0, 0, JSON.stringify(semNada))).attr.pre === 3);

    // ---- origens ----
    const pontos = CLASSES.map((c) => Object.values(c.attrs).reduce((s, n) => s + n!, 0));
    const bruxo = CLASS_BY_ID.get("bruxo")!;
    const doBruxo = Object.values(bruxo.attrs).reduce((s, n) => s + n!, 0);
    check("Bruxo tem Presságio sem somar mais que as outras", !!bruxo.attrs.pre && doBruxo <= Math.max(...pontos.filter((_, i) => CLASSES[i].id !== "bruxo")), `${doBruxo} de ${pontos.join(",")}`);

    // ---- nível do inimigo ----
    for (const [kind, n] of [["reitor", 18], ["irma_triste", 18], ["cleriga_corrompida", 15], ["devorador_selva", 18], ["experimento", 16]] as const)
      check(`referência ${kind} ${n}`, nivelDoInimigo(inimigo(kind, 100), kind) === n);
    const comum = nivelDoInimigo(inimigo("bandido_raso", 20, { "fendas:hpmul": 1.4 }), "bandido_raso");
    const nas = nivelDoInimigo(inimigo("bandido_raso", 20, { "fendas:hpmul": 1.4 }, 0, 0, "fendas:arquipelago"), "bandido_raso");
    check("comum sai da vida, do dano e da região", comum === 4 && nas === 12, `${comum} e ${nas}`);
    check("muito abaixo rende quase nada", fatorNivel(4, 4) === 1 && fatorNivel(19, 4) === 0.2 && fatorNivel(150, 4) === XP.piso, `${fatorNivel(19, 4)} ${fatorNivel(150, 4)}`);
    const forte = novo(40);
    gente = [forte];
    check("nível 40 em inimigo 4 ganha quase nada", mata(forte) <= 4);

    // ---- participação ----
    const lutador = novo(4), parado = novo(4, 3, 0), apoio = novo(4, 6, 0);
    gente = [lutador, parado, apoio];
    const m = inimigo("bandido_raso", 28);
    feriu(m, lutador, 5);
    soltou(apoio, "dom_vida");
    xpDaMorte(m, lutador, "bandido_raso", 100);
    check("quem feriu ganha", soma(lutador) - soma(novo(4)) === 100);
    check("quem só apoiou ganha a parte do grupo", soma(apoio) - soma(novo(4)) === 70, String(soma(apoio) - soma(novo(4))));
    check("quem ficou parado não ganha", soma(parado) === soma(novo(4)) && !lutou(parado));
    const dono = novo(4);
    gente = [dono];
    const m2 = inimigo("bandido_raso", 28);
    feriu(m2, { typeId: "fendas:fam_lobo", getComponent: () => undefined, getDynamicProperty: () => dono.id } as never, 3);
    const d0 = soma(dono);
    xpDaMorte(m2, undefined, "bandido_raso", 100);
    check("familiar fere pelo dono, e a morte sem matador ainda paga", soma(dono) - d0 === 100);
    const tarde = novo(4), outro = novo(4);
    gente = [tarde, outro];
    const m3 = inimigo("bandido_raso", 28);
    feriu(m3, tarde, 5);
    relogio += XP.janela + 1;
    feriu(m3, outro, 5);
    const t0 = soma(tarde);
    xpDaMorte(m3, outro, "bandido_raso", 100);
    check("golpe antigo demais não conta", soma(tarde) === t0);
    const m4 = inimigo("bandido_raso", 28);
    feriu(m4, outro, 5);
    relogio += XP.janela + 1;
    const semLuta = novo(4);
    gente = [semLuta];
    soltou(semLuta, "dom_vida");
    check("magia sem luta em andamento não é apoio", !lutou(semLuta));

    // ---- quem está abaixo ----
    const alto = novo(20), baixo = novo(4, 2, 0);
    gente = [alto, baixo];
    const m5 = inimigo("capitao_bandido", 170);
    feriu(m5, alto, 5);
    feriu(m5, baixo, 5);
    const [a0, b0] = [soma(alto), soma(baixo)];
    xpDaMorte(m5, alto, "capitao_bandido", 100);
    check("quem está bem abaixo do grupo ganha extra", soma(baixo) - b0 === 140 && soma(alto) - a0 === 74, `baixo ${soma(baixo) - b0}, alto ${soma(alto) - a0}`);

    // ---- gerador ----
    const g1 = novo(4);
    gente = [g1];
    check("nascido de gerador rende pouco", mata(g1, { extra: { [GERADOR]: true } }) === 15);
    const bicho = { isValid: true, typeId: "minecraft:zombie", location: { x: 0, y: 64, z: 0 }, dimension: dimFalsa("minecraft:overworld", true), matches: () => true, marca: false, setDynamicProperty(this: { marca: boolean }) { this.marca = true; } };
    marcaGerador(bicho as never, "Spawned");
    const solto = { ...bicho, dimension: dimFalsa(), marca: false };
    marcaGerador(solto as never, "Spawned");
    check("marca quem nasce ao lado de um gerador, e só ele", bicho.marca && !solto.marca);

    // ---- mesmo ponto ----
    const f = novo(4);
    gente = [f];
    const serieXp: number[] = [];
    for (let i = 0; i < 60; i++) {
      relogio += 40;
      ficha(f, 4);
      serieXp.push(mata(f, { x: 500, z: 500 }));
      f.location.x = f.location.z = 500;
    }
    check("exploração normal não perde (30 no mesmo ponto)", serieXp.slice(0, 30).every((n) => n === 100), serieXp.slice(0, 30).join(","));
    check("matar sem parar rende cada vez menos", serieXp[40] < serieXp[33] && serieXp[59] <= 25, `${serieXp[33]} ${serieXp[40]} ${serieXp[59]}`);
    check("avisa uma vez só", f.avisos.filter((t) => t.includes("quase não rende")).length === 1, String(f.avisos.length));
    ficha(f, 4);
    f.location.x = 900;
    check("mudando de lugar volta a render", mata(f, { x: 900, z: 500 }) === 100);
    f.location.x = 500;
    relogio += XP.ponto.volta * 60;
    ficha(f, 4);
    check("com o tempo o lugar se recupera", mata(f, { x: 500, z: 500 }) === 100);
    for (let i = 0; i < 40; i++) {
      f.location.x = 2000 + i * 100;
      mata(f, {});
    }
    check("memória de pontos tem limite", (xpTeste.pontos.get(f.id)?.length ?? 0) <= XP.ponto.guarda);
    esquece(f.id);
    check("ao sair, a memória some", !xpTeste.pontos.has(f.id) && !xpTeste.ativo.has(f.id) && !xpTeste.chefes.has(f.id));

    // ---- chefe repetido ----
    const c = novo(18);
    gente = [c];
    const ganhos: number[] = [];
    for (let i = 0; i < 5; i++) {
      ficha(c, 18);
      feriu(inimigo("reitor", 900), c, 5);
      const antes = soma(c);
      xpDeChefe([c], "reitor", 400, "");
      ganhos.push(soma(c) - antes);
    }
    check("repetir o chefe rende menos, com mínimo", ganhos.join(",") === "400,280,160,100,100", ganhos.join(","));
    relogio += XP.chefe.volta * 6;
    ficha(c, 18);
    feriu(inimigo("reitor", 900), c, 5);
    const antes = soma(c);
    xpDeChefe([c], "reitor", 400, "");
    check("depois de um tempo o chefe volta a valer inteiro", soma(c) - antes === 400);
    const q = novo(18);
    const q0 = soma(q);
    xpDeChefe([q], "reitor", 400, "");
    check("parado na sala do chefe não ganha", soma(q) === q0);

    // ---- dano por classe ----
    log("[simnivel] TABELA nível: " + NIVEIS.join(" | "));
    const t: Record<string, ReturnType<typeof danos>[]> = {};
    for (const id of Object.keys(BUILD)) {
      t[id] = NIVEIS.map((l) => danos(id, l));
      for (const k of ["golpe", "magia"] as const)
        if (t[id][0][k] !== undefined) log(`[simnivel] TABELA ${id} ${k}: ` + t[id].map((x) => x[k]!.toFixed(1)).join(" | ") + `  (20/1 ${(t[id][2][k]! / t[id][0][k]!).toFixed(2)}x, 150/1 ${(t[id][5][k]! / t[id][0][k]!).toFixed(2)}x)`);
    }
    check("o dano nunca cai ao subir", Object.values(t).every((l) => l.every((x, i) => !i || ((x.golpe ?? 0) >= (l[i - 1].golpe ?? 0) && (x.magia ?? 0) >= (l[i - 1].magia ?? 0)))));
  } catch (e) {
    fails++;
    log("FALHA [simnivel] erro", String(e), (e as Error).stack ?? "");
  }
  Object.assign(xpMundo, mundo);
  for (const p of usados) esquece(p.id);
  xpTeste.lutas.clear();
  log(`===== SIM (nivel) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simnivel") void run();
});
