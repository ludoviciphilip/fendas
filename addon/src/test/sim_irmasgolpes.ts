/** As Três Irmãs, golpe a golpe: todos avisam antes de ferir, esquivar evita, sair a pé escapa, cada um tem o seu desenho,
 *  as investidas vão para cima (nunca duas juntas), ferro completo nunca morre de vida cheia e
 *  nunca três ao mesmo tempo (fendas:simirmasgolpes). As seis ordens de queda terminam (fendas:simirmasordens).
 *  SÓ no mundo de teste. */
import { Player, system, world } from "@minecraft/server";
import { Luta, REGRAS, irmasTeste } from "../boss/irmas";
import { DANO, EST, GOLPES, Qual, TETO, Zona, desenhado, registro, teto } from "../boss/irmas_golpes";
import { IMPACTO } from "../boss/irmas_pontas";
import { FINAIS } from "../boss/irmas_falas";
import { getRT } from "../combat/state";
import { health, living } from "../core/util";
import { ate, cura, derruba, irma, palco, vesteFerro, wait } from "./irmas_util";

const UMA_VEZ: number[] = [EST.golpe1, EST.golpe2, EST.solta, EST.area];
const NOME: Record<number, keyof typeof IMPACTO> = { [EST.golpe1]: "golpe1", [EST.golpe2]: "golpe2", [EST.solta]: "solta", [EST.area]: "area" };
const CLIPES_DE: Record<string, string[]> = {
  bracada: ["golpe1"], torta: ["golpe2"], caldo: ["solta"], lanterna: ["golpe1"], lamento: ["area"], luzes: ["solta"], chuva: ["solta"],
  fogo: ["solta", "solta"], galhada: ["golpe1", "golpe2", "golpe1"], julgamento: ["area"], cetro: ["golpe1"], raio: ["solta"],
  patada: ["golpe1"], pancada: ["area"], garrafas: ["solta", "solta", "solta"],
  salto: ["golpe1"], mergulho: ["area"], nevoa: ["golpe1"], galhos: [],
};
const DIRETO = ["bracada", "torta", "lanterna", "fogo", "galhada", "julgamento", "cetro", "raio", "patada", "pancada", "salto", "mergulho", "nevoa"];

const INVESTIDAS = ["salto", "mergulho", "nevoa", "galhos"];
/** um passo a pé (0,2 bloco) para o ponto mais perto fora de todas as marcas; parado se já está fora */
function sai(L: Luta, p: Player) {
  const o = p.location;
  if (L.zonas.every((z) => !z.dentro(o))) return;
  for (let r = 0.3; r <= 8; r += 0.3)
    for (let k = 0; k < 24; k++) {
      const c = Math.cos((k / 24) * Math.PI * 2),
        s = Math.sin((k / 24) * Math.PI * 2);
      const q = { x: o.x + c * r, y: o.y, z: o.z + s * r };
      const a = L.arena;
      if (q.x < a.x0 + 0.3 || q.x > a.x1 - 0.3 || q.z < a.z0 + 0.3 || q.z > a.z1 - 0.3) continue;
      if (L.zonas.every((z) => !z.dentro(q))) return p.teleport({ x: o.x + c * 0.2, y: o.y, z: o.z + s * 0.2 });
    }
}

/** dá para sair a pé do que vai cair? procura um ponto fora, ao alcance do tempo que resta, sem poça nem chuva */
function temSaida(L: Luta, z: Zona, p: Player): boolean {
  const o = p.location;
  const chao = L.perigos.filter((x) => x.tipo === "poca" || x.tipo === "chuva");
  const molhado = chao.some((x) => x.tipo === "chuva" && Math.hypot(o.x - x.pos.x, o.z - x.pos.z) <= x.raio);
  const anda = (molhado ? 0.17 : 0.2) * (z.ate - system.currentTick);
  const juntas = L.zonas.filter((x) => Math.abs(x.ate - z.ate) < 8);
  for (let r = 0; r <= anda; r += 0.3)
    for (let k = 0; k < 24; k++) {
      const q = { x: o.x + Math.cos((k / 24) * Math.PI * 2) * r, y: o.y, z: o.z + Math.sin((k / 24) * Math.PI * 2) * r };
      const a = L.arena;
      if (q.x < a.x0 + 0.3 || q.x > a.x1 - 0.3 || q.z < a.z0 + 0.3 || q.z > a.z1 - 0.3) continue;
      if (juntas.every((x) => !x.dentro(q)) && chao.every((x) => Math.hypot(q.x - x.pos.x, q.z - x.pos.z) > x.raio)) return true;
    }
  return false;
}

async function run(parte: "golpes" | "ordens") {
  await palco("irmas" + parte, parte === "golpes" ? 2700 : 3000, async ({ dim, s, fogo, novo, check, irmas, velas }) => {
    const p = await novo("Alvo", 0, -3);
    p.getComponent("minecraft:inventory")!.container!.clearAll();
    vesteFerro(p);
    await wait(10);
    const vida = () => health(p)!;
    let maior = 0,
      soma = 0;
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id === p.id) (maior = Math.max(maior, ev.damage)), (soma += ev.damage);
    });
    try {
      const r = irmasTeste.comeca(s);
      check("a luta começa", typeof r !== "string", String(r));
      if (typeof r === "string") return;
      const L: Luta = r;
      irmasTeste.pausa = true;
      await wait(60);
      let esquiva = false;
      let voa = false;
      let aPe = false;
      const roda = system.runInterval(() => {
        if (aPe && living(p)) sai(L, p);
        if (esquiva) getRT(p).dodgeUntil = system.currentTick + 5;
        // quem voa muda de rumo quando a linha trava: aí o teste não o segura mais no lugar
        if (voa && living(p) && !(aPe && L.zonas.length)) p.teleport({ x: fogo.x, y: fogo.y + 6, z: fogo.z - 5 });
      }, 1);

      /** um golpe isolado: a irmã a 3 blocos do fogo, o boneco a `d` dela */
      let chegou = 99;
      const um = async (q: Qual, g: string, d: number) => {
        const I = irma(L, q);
        I.papel = "principal";
        L.trocaEm = system.currentTick + 100000;
        L.fila = [];
        L.perigos = [];
        L.marcados = [];
        L.zonas = [];
        L.batido.clear();
        irmas().forEach((e, k) => e.teleport({ x: fogo.x - 12, y: fogo.y, z: fogo.z + 6 + k * 2 }));
        I.e.teleport({ x: fogo.x, y: fogo.y, z: fogo.z + 3 });
        p.teleport({ x: fogo.x, y: fogo.y + (voa ? 6 : 0), z: fogo.z + 3 - d });
        cura([p]);
        getRT(p).dodgeUntil = 0;
        await wait(12);
        cura([p]);
        registro.length = 0;
        maior = soma = 0;
        desenhado.length = 0;
        L.investeEm = 0;
        chegou = 99;
        const segue = system.runInterval(() => {
          const e = irma(L, q).e;
          if (e.isValid) chegou = Math.min(chegou, Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z));
        }, 1);
        irmasTeste.usa(L, q, g, p);
        await wait(Math.max(GOLPES[g].dura, g === "luzes" || g === "chuva" ? 120 : g === "lamento" ? 70 : 0) + 12);
        system.clearRun(segue);
        const feriu = registro.find((x) => x[0].startsWith("acerto:") || x[0].startsWith("gota:"));
        const aviso = registro.find((x) => x[0].startsWith("aviso:"));
        const meus = registro.filter((x) => x[0] === "estado:" + q);
        const clipes = meus.filter((x) => UMA_VEZ.includes(x[2]!));
        // do começo do último clipe até o dano: tem de ser o impacto dele
        const antesDoDano = feriu ? [...clipes].reverse().find((x) => x[1] <= feriu[1]) : undefined;
        const noQuadro = feriu && antesDoDano ? feriu[1] - antesDoDano[1] - IMPACTO[NOME[antesDoDano[2]!]] : undefined;
        return { clipes: clipes.map((x) => NOME[x[2]!]), noQuadro, feriu, aviso, dano: maior, soma, golpes: registro.filter((x) => x[0].startsWith("acerto:")).length };
      };
      if (parte === "golpes") {
      const casos: [Qual, string, number][] = [["hag", "bracada", 3], ["hag", "torta", 4], ["hag", "caldo", 6], ["triste", "lanterna", 2], ["triste", "lamento", 6], ["triste", "luzes", 4], ["triste", "chuva", 6], ["maj", "fogo", 6], ["maj", "galhada", 6], ["maj", "julgamento", 6], ["maj", "cetro", 2.5], ["maj", "raio", 8], ["hag", "salto", 8], ["triste", "nevoa", 9], ["maj", "galhos", 8]];
      const prova = async ([q, g, d]: [Qual, string, number]) => {
        voa = g === "raio";
        esquiva = false;
        const a = await um(q, g, d);
        check(`${g}: desenha com efeito quadro a quadro`, desenhado.length > 0, [...new Set(desenhado)].join());
        if (INVESTIDAS.includes(g)) {
          const e = irma(L, q).e.location;
          const perto = chegou; // o golpe empurra quem apanha: vale o mais perto que ela chegou
          check(`${g}: vai para cima (de ${d} blocos acaba perto)`, q === "maj" ? perto < d : perto <= 3, `${perto.toFixed(1)} blocos`);
          check(`${g}: acaba no chão, não afundada`, Math.abs(e.y - L.chao) < 0.6, (e.y - L.chao).toFixed(2));
        }
        check(`${g}: acerta quem fica parado`, !!a.feriu, `vida ${vida().currentValue.toFixed(1)}, na arena ${L.gente.length}; ${registro.slice(0, 6).map((x) => x[0]).join(",")}`);
        const antes = a.feriu && a.aviso ? a.feriu[1] - a.aviso[1] : -1;
        check(`${g}: avisa antes de ferir`, antes >= 14, `${antes} ticks`);
        check(`${g}: os clipes na ordem, sem repetir colado`, a.clipes.join() === (CLIPES_DE[g] ?? []).join(), a.clipes.join());
        if (DIRETO.includes(g)) check(`${g}: o dano sai no impacto do clipe`, a.noQuadro !== undefined && Math.abs(a.noQuadro) <= 1, String(a.noQuadro));
        check(`${g}: ferro completo aguenta de vida cheia`, a.dano < vida().effectiveMax * 0.75 && a.soma < vida().effectiveMax, `maior ${a.dano.toFixed(1)}, golpe todo ${a.soma.toFixed(1)}, de ${vida().effectiveMax}`);
        esquiva = true;
        const b = await um(q, g, d);
        check(`${g}: esquivar evita`, b.golpes === 0, `${b.golpes} golpes`);
        esquiva = false;
        // os que marcam uma área: andando para fora dela quando a marca aparece, escapa
        if (!["lamento", "luzes", "chuva"].includes(g)) {
          aPe = true;
          const c = await um(q, g, d);
          check(`${g}: sair a pé da área escapa`, c.golpes === 0 && !!c.aviso, `${c.golpes} golpes`);
          aPe = false;
        }
        voa = false;
      };
      for (const c of casos) await prova(c);
      // o véu protege as outras e um golpe nela o desfaz
      registro.length = 0;
      irmasTeste.usa(L, "triste", "veu", p);
      await wait(34);
      check("o véu cobre as irmãs", irma(L, "hag").veuAte > system.currentTick && irma(L, "maj").veuAte > system.currentTick);
      irma(L, "triste").e.applyDamage(1, { cause: "magic" as any, damagingEntity: p });
      await wait(4);
      check("um golpe nela desfaz o véu", irma(L, "hag").veuAte <= system.currentTick && registro.some((x) => x[0] === "veu:partido"));
      // ---- sozinho, um efeito de cada vez, mesmo pedindo todos ----
      L.perigos = [];
      let pico = 0;
      for (const [q, g] of [["triste", "chuva"], ["hag", "caldo"], ["triste", "lamento"], ["triste", "luzes"], ["hag", "caldo"]] as [Qual, string][]) {
        irmasTeste.usa(L, q, g, p);
        for (let i = 0; i < GOLPES[g].dura; i += 2) await wait(2), (pico = Math.max(pico, L.perigos.length)), cura([p]);
      }
      check("pedindo um atrás do outro, continua um só", pico === 1, String(pico));
      L.perigos = [];
      // ---- o passo: parada, deslocamento, pouso ----
      const tr = irma(L, "triste");
      tr.e.teleport({ x: fogo.x + 4, y: fogo.y, z: fogo.z + 4 });
      await wait(20);
      const de = { ...tr.e.location };
      const andou = () => Math.hypot(tr.e.location.x - de.x, tr.e.location.z - de.z);
      irmasTeste.salta(L, "triste", { x: de.x - 9, y: de.y, z: de.z });
      await wait(1);
      const no1 = andou();
      await wait(5);
      const no6 = andou();
      await wait(6);
      check("passo: desloca só entre 0,1 e 0,45 s", no1 < 0.1 && no6 > 2 && no6 < 8 && andou() > 8.5, `${no1.toFixed(1)} / ${no6.toFixed(1)} / ${andou().toFixed(1)}`);
      // ---- a forma do brejo ----
      const hag = irma(L, "hag");
      health(hag.e)!.setCurrentValue(health(hag.e)!.effectiveMax * 0.5);
      await ate(() => hag.brejo && hag.e.typeId.endsWith("brejo"), 120);
      await wait(90);
      check("vira a do brejo", hag.brejo);
      for (const c of [["hag", "patada", 3], ["hag", "pancada", 3], ["hag", "garrafas", 6], ["hag", "mergulho", 8]] as [Qual, string, number][]) await prova(c);
      // cortada no meio do mergulho, ela não fica dentro do chão
      L.marcados = [];
      irmasTeste.usa(L, "hag", "mergulho", p);
      await wait(18);
      const fundo = irma(L, "hag").e.location.y;
      irmasTeste.usa(L, "hag", "patada", p);
      await wait(2);
      check("mergulho cortado: ela volta à tona", fundo < L.chao - 0.8 && Math.abs(irma(L, "hag").e.location.y - L.chao) < 0.6, `${(fundo - L.chao).toFixed(1)} -> ${(irma(L, "hag").e.location.y - L.chao).toFixed(1)}`);
      await wait(50);
      check("o dano declarado fica no degrau da Clériga", Math.max(...Object.values(DANO)) <= 14, String(Math.max(...Object.values(DANO))));

      // ---- luta solta: nunca três, e dois nunca caem juntos ----
      irmasTeste.acaba(L);
      await wait(10);
      const l2 = irmasTeste.comeca(s) as Luta;
      // com a do brejo na roda, para as garrafas e a pancada entrarem na mistura
      const h2 = irma(l2, "hag");
      irmasTeste.pausa = true;
      await wait(40);
      health(h2.e)!.setCurrentValue(health(h2.e)!.effectiveMax * 0.5);
      await ate(() => h2.brejo && h2.e.typeId.endsWith("brejo"), 120);
      await wait(90);
      let maisEfeitos = 0,
        zonas = 0,
        semSaida = "";
      const vistas = new Set<Zona>();
      let duas = 0;
      const olha = system.runInterval(() => {
        duas = Math.max(duas, l2.irmas.filter((x) => x.golpe && INVESTIDAS.includes(x.golpe)).length);
        maisEfeitos = Math.max(maisEfeitos, l2.perigos.length);
        for (const z of l2.zonas) {
          if (vistas.has(z)) continue;
          vistas.add(z);
          zonas++;
          if (!temSaida(l2, z, p)) semSaida = `${z.oque}, ${z.ate - system.currentTick} ticks, ${l2.perigos.map((x) => x.tipo).join()}`;
        }
      }, 1);
      irmasTeste.pausa = false;
      esquiva = true;
      registro.length = 0;
      let juntas = 0;
      for (let i = 0; i < 1800; i += 3) {
        await wait(3);
        cura([p]);
        juntas = Math.max(juntas, l2.irmas.filter((x) => x.golpe).length);
        if (i % 300 === 0) l2.trocaEm = system.currentTick;
        if (i % 150 === 0) p.teleport({ x: fogo.x + (i % 300 ? 5 : -5), y: fogo.y, z: fogo.z - 4 });
      }
      esquiva = false;
      system.clearRun(olha);
      check("sozinho: nunca mais de um efeito na arena", maisEfeitos === 1, String(maisEfeitos));
      check("todo golpe marcado deixa saída a pé", zonas >= 15 && !semSaida, `${zonas} marcas; ${semSaida}`);
      const quedas = registro.filter((x) => x[0].startsWith("impacto:")).map((x) => ({ q: x[0].split(":")[1], g: x[0].split(":")[2], t: x[2]! }));
      let perto = 999;
      for (const a of quedas) for (const b of quedas) if (a.q !== b.q) perto = Math.min(perto, Math.abs(a.t - b.t));
      check("na luta solta elas atacam", quedas.length >= 8 && new Set(quedas.map((x) => x.q)).size >= 2, `${quedas.length} golpes`);
      check("nunca três ao mesmo tempo", juntas <= 2, String(juntas));
      const idas = registro.filter((x) => x[0].startsWith("investida:"));
      check("na luta solta a líder vai para cima (90 s)", idas.length >= 5, `${idas.length} investidas, ${new Set(idas.map((x) => x[0])).size} irmãs`);
      check("nunca duas investidas ao mesmo tempo", duas === 1, String(duas));
      check("golpes de irmãs diferentes nunca caem juntos", perto >= REGRAS.folgaSo, `${perto} ticks`);
      let junto = 999;
      for (const a of quedas) for (const b of quedas) if (a.q !== b.q && INVESTIDAS.includes(a.g)) junto = Math.min(junto, Math.abs(a.t - b.t));
      check("nada de outra irmã cai a menos de 2 s de uma investida", junto >= 40, `${junto} ticks`);
      let dois = 999;
      for (const a of quedas) for (const b of quedas) if (a.q !== b.q && GOLPES[a.g].grande && GOLPES[b.g].grande) dois = Math.min(dois, Math.abs(a.t - b.t));
      check("dois golpes grandes de irmãs diferentes nunca caem em 2 s", dois >= 40, `${dois} ticks`);
      check("partículas com teto", teto.maior <= TETO.chamadas, String(teto.maior));
      irmasTeste.acaba(l2);
      system.clearRun(roda);
      return;
      }
      irmasTeste.acaba(L);
      await wait(10);

      // ---- as seis ordens ----
      const ordens = Object.keys(FINAIS);
      for (const [n, chave] of ordens.entries()) {
        const l = irmasTeste.comeca(s) as Luta;
        irmasTeste.pausa = true;
        await wait(40);
        registro.length = 0;
        const [a, b, c] = chave.split(",") as Qual[];
        if (typeof l === "string") {
          check(`${chave}: começa`, false, l);
          break;
        }
        let ok = await derruba(l, a, p, dim, s);
        ok = ok && (await derruba(l, b, p, dim, s));
        const u = irma(l, c);
        check(`${chave}: a última herda das duas`, ok && u.papel === "final" && u.herdou.join() === `${a},${b}` && health(u.e)!.currentValue <= health(u.e)!.effectiveMax * REGRAS.ultimaNoMaximo + 0.01, `${u.papel} ${u.herdou.join()}`);
        if (n < 2) {
          // o ritual: a primeira vez é interrompido, a segunda se completa
          await ate(() => {
            cura([p]);
            if (u.e.isValid && !l.ritual) u.e.applyDamage(100000, { cause: "magic" as any, damagingEntity: p });
            return velas().length > 0;
          }, 500, 6);
          check(`${chave}: o ritual acende as velas`, velas().length >= 2, String(velas().length));
          const meia = health(u.e)!.currentValue;
          if (n === 0) {
            await derrubaVelas(p, velas, check);
            await wait(20);
            check(`${chave}: quebrar as velas interrompe`, !l.ritual && registro.some((x) => x[0] === "ritual:quebrado") && u.abertaAte > system.currentTick);
          } else {
            await ate(() => (cura([p]), !l.ritual), REGRAS.prazo + 120, 6);
            check(`${chave}: sem interromper, completa e devolve um pouco de vida`, registro.some((x) => x[0] === "ritual:completo") && health(u.e)!.currentValue > meia && velas().length === 0, `${meia.toFixed(0)} -> ${health(u.e)!.currentValue.toFixed(0)}`);
          }
        }
        ok = await derruba(l, c, p, dim, s);
        await wait(80);
        check(`${chave}: termina e tem o seu fim`, ok && registro.some((x) => x[0] === "final:" + chave) && registro.some((x) => x[0] === `fala:${c}:${FINAIS[chave]}`) && !irmasTeste.lutas.has(s.key) && irmas().length === 0 && velas().length === 0);
        irmasTeste.pausa = false;
      }
      system.clearRun(roda);
    } finally {
      world.afterEvents.entityHurt.unsubscribe(ouve);
    }
  });
}
async function derrubaVelas(p: Player, velas: () => import("@minecraft/server").Entity[], check: (n: string, ok: boolean, x?: string) => void) {
  for (let volta = 1; volta <= 2; volta++) {
    for (const v of velas()) if (living(v)) v.applyDamage(1, { cause: "entityAttack" as any, damagingEntity: p });
    await wait(12);
    if (volta === 1) check("um golpe não apaga a vela", velas().filter(living).length > 0);
  }
  check("dois golpes apagam cada vela", velas().filter(living).length === 0, String(velas().filter(living).length));
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simirmasgolpes") void run("golpes");
  if (ev.id === "fendas:simirmasordens") void run("ordens");
});
