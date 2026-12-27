/** As Três Irmãs, golpe a golpe: todos avisam antes de ferir, esquivar evita, ferro completo nunca morre de vida cheia e
 *  nunca três ao mesmo tempo (fendas:simirmasgolpes). As seis ordens de queda terminam (fendas:simirmasordens).
 *  SÓ no mundo de teste. */
import { Player, system, world } from "@minecraft/server";
import { Luta, REGRAS, irmasTeste } from "../boss/irmas";
import { DANO, GOLPES, Qual, TETO, registro, teto } from "../boss/irmas_golpes";
import { FINAIS } from "../boss/irmas_falas";
import { getRT } from "../combat/state";
import { health, living } from "../core/util";
import { ate, cura, derruba, irma, palco, vesteFerro, wait } from "./irmas_util";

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
      const roda = system.runInterval(() => {
        if (esquiva) getRT(p).dodgeUntil = system.currentTick + 5;
        if (voa && living(p)) p.teleport({ x: fogo.x, y: fogo.y + 6, z: fogo.z - 5 });
      }, 1);

      /** um golpe isolado: a irmã a 3 blocos do fogo, o boneco a `d` dela */
      const um = async (q: Qual, g: string, d: number) => {
        const I = irma(L, q);
        I.papel = "principal";
        L.trocaEm = system.currentTick + 100000;
        L.fila = [];
        L.perigos = [];
        L.marcados = [];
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
        irmasTeste.usa(L, q, g, p);
        await wait(Math.max(GOLPES[g].dura, g === "luzes" || g === "chuva" ? 120 : g === "lamento" ? 70 : 0) + 12);
        const feriu = registro.find((x) => x[0].startsWith("acerto:") || x[0].startsWith("gota:"));
        const aviso = registro.find((x) => x[0].startsWith("aviso:"));
        return { feriu, aviso, dano: maior, soma, golpes: registro.filter((x) => x[0].startsWith("acerto:")).length };
      };
      if (parte === "golpes") {
      const casos: [Qual, string, number][] = [["hag", "bracada", 3], ["hag", "torta", 4], ["hag", "caldo", 6], ["triste", "lanterna", 2], ["triste", "lamento", 6], ["triste", "luzes", 4], ["triste", "chuva", 6], ["maj", "fogo", 6], ["maj", "galhada", 6], ["maj", "julgamento", 6], ["maj", "cetro", 2.5], ["maj", "raio", 8]];
      const prova = async ([q, g, d]: [Qual, string, number]) => {
        voa = g === "raio";
        esquiva = false;
        const a = await um(q, g, d);
        check(`${g}: acerta quem fica parado`, !!a.feriu, `vida ${vida().currentValue.toFixed(1)}, na arena ${L.gente.length}; ${registro.slice(0, 6).map((x) => x[0]).join(",")}`);
        const antes = a.feriu && a.aviso ? a.feriu[1] - a.aviso[1] : -1;
        check(`${g}: avisa antes de ferir`, antes >= 14, `${antes} ticks`);
        check(`${g}: ferro completo aguenta de vida cheia`, a.dano < vida().effectiveMax * 0.75 && a.soma < vida().effectiveMax, `maior ${a.dano.toFixed(1)}, golpe todo ${a.soma.toFixed(1)}, de ${vida().effectiveMax}`);
        esquiva = true;
        const b = await um(q, g, d);
        check(`${g}: esquivar evita`, b.golpes === 0, `${b.golpes} golpes`);
        esquiva = false;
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
      // ---- a forma do brejo ----
      const hag = irma(L, "hag");
      health(hag.e)!.setCurrentValue(health(hag.e)!.effectiveMax * 0.5);
      await ate(() => hag.brejo && hag.e.typeId.endsWith("brejo"), 120);
      await wait(90);
      check("vira a do brejo", hag.brejo);
      for (const c of [["hag", "patada", 3], ["hag", "pancada", 3], ["hag", "garrafas", 6]] as [Qual, string, number][]) await prova(c);
      check("o dano declarado fica no degrau da Clériga", Math.max(...Object.values(DANO)) <= 14, String(Math.max(...Object.values(DANO))));

      // ---- luta solta: nunca três, e dois nunca caem juntos ----
      irmasTeste.acaba(L);
      await wait(10);
      const l2 = irmasTeste.comeca(s) as Luta;
      irmasTeste.pausa = false;
      esquiva = true;
      registro.length = 0;
      let juntas = 0;
      for (let i = 0; i < 900; i += 3) {
        await wait(3);
        cura([p]);
        juntas = Math.max(juntas, l2.irmas.filter((x) => x.golpe).length);
        if (i % 300 === 0) l2.trocaEm = system.currentTick;
        if (i % 150 === 0) p.teleport({ x: fogo.x + (i % 300 ? 5 : -5), y: fogo.y, z: fogo.z - 4 });
      }
      esquiva = false;
      const quedas = registro.filter((x) => x[0].startsWith("impacto:")).map((x) => ({ q: x[0].split(":")[1], t: x[2]! }));
      let perto = 999;
      for (const a of quedas) for (const b of quedas) if (a.q !== b.q) perto = Math.min(perto, Math.abs(a.t - b.t));
      check("na luta solta elas atacam", quedas.length >= 8 && new Set(quedas.map((x) => x.q)).size >= 2, `${quedas.length} golpes`);
      check("nunca três ao mesmo tempo", juntas <= 2, String(juntas));
      check("golpes de irmãs diferentes nunca caem juntos", perto >= REGRAS.folgaSo, `${perto} ticks`);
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
            await derrubaVelas(p, velas);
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
async function derrubaVelas(p: Player, velas: () => import("@minecraft/server").Entity[]) {
  await ate(() => {
    for (const v of velas()) if (living(v)) v.applyDamage(1, { cause: "entityAttack" as any, damagingEntity: p });
    return velas().filter(living).length === 0;
  }, 200, 12);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simirmasgolpes") void run("golpes");
  if (ev.id === "fendas:simirmasordens") void run("ordens");
});
