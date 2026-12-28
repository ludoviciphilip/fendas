/** Os sete artefatos de história (0.15.53): golpes, travas, balanço e prêmio. scriptevent fendas:simhistorias (SÓ no mundo de teste) */
import { EquipmentSlot, ItemStack, system } from "@minecraft/server";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { health, log } from "../core/util";
import { artefatoTeste } from "../magia/artefatos";
import { ARTEFATOS, Historia, premioDoLugar } from "../magia/artefatos_dados";
import { NUM, embalado, historiaTeste, pinosDe, proximaFace } from "../magia/artefatos_historia";
import { palco, wait } from "./sim_poderes_shadar";

/** dano por minuto do Guerreiro com espada contra o mesmo alvo (a conta de sim_papeis.ts) */
const GUERREIRO = 617;
/** quem apoia o grupo fere menos */
const APOIO: Historia[] = ["musica", "vida"];
const HISTORIAS = ARTEFATOS.filter((a) => a.historia);

async function run() {
  await palco("historias", "herdeiro", 9960, async (T) => {
    const { check, p, amigo, C } = T;
    const eq = () => p.getComponent("minecraft:equippable")!;
    const segura = (h?: Historia) => {
      eq().setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_aprendiz", 1));
      eq().setEquipment(EquipmentSlot.Offhand, h ? new ItemStack(`fendas:artefato_${h}`, 1) : undefined);
    };
    const pronto = async (h: Historia) => {
      T.limpa();
      historiaTeste.pinos.clear();
      historiaTeste.vez.clear();
      historiaTeste.descansoFlor.clear();
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, -12, -12);
      segura(h);
      await T.olha({ x: C.x, y: C.y + 1.6, z: C.z + 12 });
      await wait(14);
      Object.assign(getRT(p), { st: maxSt(getData(p)), mp: 50, exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0, sustenta: "teste" });
      artefatoTeste.livre.delete(p.id);
      artefatoTeste.descanso.delete(p.id);
    };
    const alvo = async (x: number, z: number, chefe = false) => {
      const e = await T.alvo(x, z, chefe);
      return { e, x, z, h: 0 };
    };
    type Alvo = Awaited<ReturnType<typeof alvo>>;
    const fixa = async (...L: Alvo[]) => {
      for (const a of L) a.e.teleport(T.em(a.x, a.z), { keepVelocity: false });
      await wait(12);
      for (const a of L) {
        health(a.e)!.resetToMaxValue();
        a.h = T.vida(a.e);
      }
    };
    const perdeu = (a: Alvo) => a.h - T.vida(a.e);
    const n = (v: number) => v.toFixed(2);
    const golpe = async (espera: number, agachado = false) => {
      artefatoTeste.ataca(p, agachado);
      await wait(espera);
    };
    try {
      for (const a of HISTORIAS) {
        const h = a.historia!;
        await pronto(h);
        check(`${h}: propriedade ${a.n}`, Number(p.getProperty("fendas:artefato")) === a.n, String(p.getProperty("fendas:artefato")));
        let x = await alvo(0, 9);
        await fixa(x);
        await golpe(34);
        check(`${h}: fere de longe e cobra mana`, perdeu(x) > 0 && getRT(p).mp < 50, `${n(perdeu(x))} mana ${n(getRT(p).mp)}`);
        await pronto(h);
        x = await alvo(0, 2.5);
        await T.poe(amigo, 0.6, 1.5);
        await fixa(x);
        let feridos = await T.ferido(async () => void (await golpe(30)));
        check(`${h}: fere de perto e poupa o amigo`, perdeu(x) > 0 && feridos === 0, `${n(perdeu(x))} ${feridos}`);
        await pronto(h);
        x = await alvo(0, 10);
        await T.poe(amigo, 1.5, 9);
        await fixa(x);
        const vidaAmigo = health(amigo.p)!;
        if (h === "vida") vidaAmigo.setCurrentValue(vidaAmigo.effectiveMax * 0.5);
        const antes = vidaAmigo.currentValue;
        feridos = await T.ferido(async () => void (await golpe(80, true)));
        check(`${h}: o forte fere, cobra 35 e poupa o amigo`, perdeu(x) > 0 && getRT(p).mp <= 15.1 && feridos === 0, `${n(perdeu(x))} mana ${n(getRT(p).mp)} ${feridos}`);
        if (h === "musica") {
          check("música: a bailarina fortalece o amigo", embalado(amigo.p) && !!amigo.p.getEffect("strength"));
          await wait(NUM.baile.dura);
          check("música: a dança acaba e a força não fica", !embalado(amigo.p));
        }
        if (h === "vida") {
          const curado = vidaAmigo.currentValue - antes;
          check("flor: cura o amigo, sem passar do teto", curado >= vidaAmigo.effectiveMax * NUM.flor.cura * 0.9 && curado < vidaAmigo.effectiveMax * 0.35, n(curado));
          vidaAmigo.setCurrentValue(vidaAmigo.effectiveMax * 0.5);
          artefatoTeste.descanso.delete(p.id);
          artefatoTeste.livre.delete(p.id);
          getRT(p).mp = 50;
          const meio = vidaAmigo.currentValue;
          await golpe(50, true);
          check("flor: a cura tem descanso (sem laço)", vidaAmigo.currentValue - meio < vidaAmigo.effectiveMax * NUM.flor.cura * 0.5, n(vidaAmigo.currentValue - meio));
        }
        if (h === "almas") {
          const total = perdeu(x);
          x.e.teleport(T.em(-5, 6), { keepVelocity: false });
          const h0 = T.vida(x.e);
          await wait(70);
          check("fantasma: persegue sozinho e fere mais, até o teto", h0 - T.vida(x.e) > 0 && total + h0 - T.vida(x.e) < 45, `${n(total)} + ${n(h0 - T.vida(x.e))}`);
          await wait(NUM.fantasma.dura);
          const fim = T.vida(x.e);
          await wait(40);
          check("fantasma: some no tempo dele", T.vida(x.e) >= fim, `${n(fim)} ${n(T.vida(x.e))}`);
        }
        T.cura();
      }
      // ---- alfinetes: somam até cinco, doem sozinhos e o aperto gasta todos ----
      await pronto("maldicao");
      const y = await alvo(0, 9);
      await fixa(y);
      for (let i = 0; i < 8; i++) {
        artefatoTeste.livre.delete(p.id);
        getRT(p).mp = 50;
        health(y.e)!.resetToMaxValue();
        await golpe(22);
      }
      health(y.e)!.resetToMaxValue();
      check("alfinetes: somam até cinco", pinosDe(y.e) === NUM.pinos, String(pinosDe(y.e)));
      const h1 = T.vida(y.e);
      await wait(41);
      check("alfinetes: doem sozinhos", T.vida(y.e) < h1, `${n(h1)} -> ${n(T.vida(y.e))}`);
      health(y.e)!.resetToMaxValue();
      const h2 = T.vida(y.e);
      artefatoTeste.livre.delete(p.id);
      getRT(p).mp = 50;
      await golpe(36, true);
      check("aperto: gasta os alfinetes e dói mais que um golpe", pinosDe(y.e) === 0 && h2 - T.vida(y.e) > 14, `${pinosDe(y.e)} ${n(h2 - T.vida(y.e))}`);
      // ---- máscara: a ordem das faces ----
      await pronto("mascara");
      const z = await alvo(0, 2.5);
      await fixa(z);
      const ordem: number[] = [];
      const danos: number[] = [];
      for (let i = 0; i < 3; i++) {
        artefatoTeste.livre.delete(p.id);
        getRT(p).mp = 50;
        health(z.e)!.resetToMaxValue();
        ordem.push(proximaFace(p.id));
        const antes = T.vida(z.e);
        await golpe(32);
        danos.push(antes - T.vida(z.e));
        z.e.teleport(T.em(0, 2.5), { keepVelocity: false });
      }
      check("máscara: riso, choro e fúria, nesta ordem", ordem.join() === "0,1,2" && proximaFace(p.id) === 0, ordem.join());
      check("máscara: a fúria fere mais", danos[2] > danos[0] * 1.15, danos.map(n).join(" "));
      // ---- prêmio: um por pessoa ----
      getData(amigo.p).especiais = [];
      for (const a of HISTORIAS)
        check(`prêmio ${a.lugar}: entrega uma vez`, premioDoLugar(amigo.p, a.lugar!)?.typeId === a.id && !premioDoLugar(amigo.p, a.lugar!));
      // ---- um minuto clicando num alvo: a conta do balanço ----
      setClass(p, "mago");
      for (const h of ["fogo", ...HISTORIAS.map((a) => a.historia!)] as (Historia | "fogo")[]) {
        for (const [onde, dz] of [["longe", 9], ["perto", 2.5]] as const) {
          await pronto(h as Historia);
          const m = await alvo(0, dz);
          await fixa(m);
          let soma = 0;
          let ultima = T.vida(m.e);
          const t0 = system.currentTick;
          while (system.currentTick - t0 < 1200) {
            artefatoTeste.ataca(p, false);
            getRT(p).mp = 50;
            await wait(2);
            soma += Math.max(0, ultima - T.vida(m.e));
            m.e.teleport(T.em(0, dz), { keepVelocity: false });
            health(m.e)!.resetToMaxValue();
            ultima = T.vida(m.e);
            getRT(p).st = maxSt(getData(p));
          }
          const pct = (100 * soma) / GUERREIRO;
          const [min, max] = APOIO.includes(h as Historia) ? [45, 66] : [55, 74];
          check(`balanço ${h} ${onde}: ${min} a ${max}% do Guerreiro`, h === "fogo" || (pct >= min && pct <= max), `${soma.toFixed(0)} por minuto (${pct.toFixed(0)}%)`);
        }
      }
    } finally {
      getRT(p).sustenta = undefined;
    }
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simhistorias") void run().catch((e) => log("ERRO [simhistorias]", String(e), (e as Error).stack ?? ""));
});
