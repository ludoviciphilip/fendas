/** O Experimento golpe a golpe: todos avisam antes de ferir, esquivar evita, dá para sair a pé, nada passa de 13 de vida
 *  com ferro completo, sozinho fica um efeito no chão por vez e as partículas têm teto.
 *  scriptevent fendas:simexpgolpes (SÓ no mundo de teste) */
import { Player, system, world } from "@minecraft/server";
import { Luta, experimentoTeste } from "../boss/experimento";
import { ALCANCE, DANO, EL, EST, GOLPES, IMPACTO, NOME_EL, REPERTORIO, Zona, registro } from "../boss/experimento_golpes";
import { PONTAS } from "../boss/experimento_pontas";
import { TETO, teto } from "../boss/irmas_golpes";
import { getRT } from "../combat/state";
import { health, living } from "../core/util";
import { LABORATORIO } from "../world/laboratorio_dados";
import { ate, cura, palco, vesteFerro, wait } from "./experimento_util";

/** procura um ponto fora do que vai cair, ao alcance de um passo normal no tempo que resta */
function temSaida(L: Luta, z: Zona, p: Player): boolean {
  const o = p.location;
  const anda = 0.2 * (z.ate - system.currentTick);
  for (let r = 0; r <= anda; r += 0.3)
    for (let k = 0; k < 32; k++) {
      const q = { x: o.x + Math.cos((k / 32) * Math.PI * 2) * r, y: o.y, z: o.z + Math.sin((k / 32) * Math.PI * 2) * r };
      if (Math.abs(q.x - L.centro.x) > LABORATORIO.meio || Math.abs(q.z - L.centro.z) > LABORATORIO.meio) continue;
      if (!z.dentro(q) && L.rastros.every((R) => R.pontos.every((x) => Math.hypot(q.x - x.x, q.z - x.z) > R.raio))) return true;
    }
  return false;
}

/** golpe -> [elemento em que se testa, distância do boneco] */
const CASOS: [string, number, number][] = [
  ["pisada", EL.fogo, 2], ["mangueira", EL.fogo, 2.5], ["jato", EL.fogo, 5], ["avanco", EL.fogo, 7], ["salto", EL.fogo, 7],
  ["lascas", EL.gelo, 6], ["espinhos", EL.gelo, 6], ["cadeia", EL.raio, 7], ["marcas", EL.raio, 6], ["investida", EL.raio, 7],
];

async function run() {
  await palco("expgolpes", 3600, async ({ s, c, novo, check }) => {
    const p = await novo("Alvo", 0, -6);
    p.getComponent("minecraft:inventory")!.container!.clearAll();
    vesteFerro(p);
    await wait(10);
    const vida = () => health(p)!;
    let maior = 0,
      soma = 0;
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id === p.id) (maior = Math.max(maior, ev.damage)), (soma += ev.damage);
    });
    let roda = 0;
    try {
      const r = experimentoTeste.comeca(s);
      check("a luta começa", typeof r !== "string", String(r));
      if (typeof r === "string") return;
      const L: Luta = r;
      experimentoTeste.pausa = true;
      await ate(() => !L.entrando && system.currentTick > L.intocavelAte, 300);
      let esquiva = false;
      let semSaida = 0,
        zonas = 0;
      const vistas = new Set<Zona>();
      roda = system.runInterval(() => {
        if (esquiva) getRT(p).dodgeUntil = system.currentTick + 5;
        for (const z of L.zonas) {
          if (vistas.has(z)) continue;
          vistas.add(z);
          zonas++;
          if (living(p) && !temSaida(L, z, p)) semSaida++;
        }
      }, 1);
      const um = async (g: string, el: number, d: number) => {
        L.fila = [];
        L.rastros = [];
        L.zonas = [];
        L.batido.clear();
        L.vez++;
        L.ocupadaAte = 0;
        L.trocaEm = system.currentTick + 100000;
        experimentoTeste.define(L, el);
        L.e.teleport({ x: c.x, y: c.y, z: c.z + 2 });
        p.teleport({ x: c.x, y: c.y, z: c.z + 2 - d });
        await wait(16);
        cura([p]);
        getRT(p).dodgeUntil = 0;
        registro.length = 0;
        maior = soma = 0;
        experimentoTeste.usa(L, g, p);
        await wait(GOLPES[g].dura + 8);
        const feriu = registro.find((x) => x[0].startsWith("acerto:"));
        const aviso = registro.find((x) => x[0].startsWith("aviso:"));
        return { feriu, aviso, dano: maior, soma, golpes: registro.filter((x) => x[0].startsWith("acerto:")).length, estados: registro.filter((x) => x[0] === "estado").map((x) => x[2]!) };
      };
      for (const [g, el, d] of CASOS) {
        esquiva = false;
        semSaida = zonas = 0;
        const a = await um(g, el, d);
        check(`${g}: acerta quem fica parado`, !!a.feriu, `vida ${vida().currentValue.toFixed(1)}; ${registro.slice(0, 6).map((x) => x[0]).join(",")}`);
        const antes = a.feriu && a.aviso ? a.feriu[1] - a.aviso[1] : -1;
        check(`${g}: avisa antes de ferir`, antes >= 16, `${antes} ticks`);
        check(`${g}: no máximo 13 por golpe com ferro completo`, a.dano <= 13, `maior ${a.dano.toFixed(1)}`);
        check(`${g}: ficar parado não mata de vida cheia`, a.soma < vida().effectiveMax, `soma ${a.soma.toFixed(1)} de ${vida().effectiveMax}`);
        check(`${g}: sempre há saída a pé`, zonas > 0 && semSaida === 0, `${zonas} avisos, ${semSaida} sem saída`);
        check(`${g}: clipes sem repetir colado`, a.estados.every((v, i) => v !== a.estados[i - 1]), a.estados.join());
        esquiva = true;
        const b = await um(g, el, d);
        check(`${g}: esquivar evita`, b.golpes === 0, `${b.golpes} golpes`);
      }
      esquiva = false;
      check("todo golpe do repertório foi medido", [...new Set(Object.values(REPERTORIO).flat())].every((g) => CASOS.some((x) => x[0] === g)));
      // faixa elite (x1,35), Difícil (x1,5) e ferro completo (x0,4): a conta que o sim não faz sozinho
      check("pela conta do Difícil, nenhum passa de 13", Object.values(DANO).every((v) => v * 1.35 * 1.5 * 0.4 <= 13), JSON.stringify(DANO));
      // o corpo a corpo não passa do que está desenhado
      for (const [g, longe] of [["mangueira", ALCANCE.mangueira + 0.5], ["pisada", ALCANCE.pisada + 1.3]] as const) {
        const a = await um(g, EL.fogo, longe);
        check(`${g}: além do corpo desenhado não acerta`, a.golpes === 0, `a ${longe.toFixed(1)}: ${a.golpes}`);
      }
      check("a mangueira alcança o que a ponta alcança", ALCANCE.mangueira <= 3 && ALCANCE.mangueira > PONTAS.golpe2[0], `${ALCANCE.mangueira}`);
      // sozinho, um efeito no chão por vez
      L.rastros = [];
      registro.length = 0;
      await um("salto", EL.fogo, 7);
      L.vez++;
      L.ocupadaAte = 0;
      cura([p]);
      experimentoTeste.usa(L, "avanco", p);
      await wait(GOLPES.avanco.dura + 8);
      check("sozinho fica um efeito no chão por vez", L.rastros.length === 1 && registro.filter((x) => x[0].startsWith("efeito:")).every((x) => x[2] === 1), `${L.rastros.length}`);
      // luta solta: cada elemento usa o que é dele
      experimentoTeste.pausa = false;
      for (const el of [EL.fogo, EL.gelo, EL.raio, EL.misto]) {
        experimentoTeste.define(L, el);
        L.racha = el === EL.misto ? 2 : 1;
        L.recarga = {};
        registro.length = 0;
        // sorteio por peso, e o gelo é lento: menos de 35 s às vezes mostra só dois
        const fim = system.currentTick + 700;
        while (system.currentTick < fim) {
          cura([p]);
          health(L.e)!.resetToMaxValue();
          L.trocaEm = system.currentTick + 100000;
          L.trocaNaVida = 0;
          if (Math.hypot(p.location.x - L.e.location.x, p.location.z - L.e.location.z) > 9) p.teleport({ x: L.e.location.x, y: c.y, z: L.e.location.z - 4 });
          await wait(20);
        }
        const usados = new Set(registro.filter((x) => x[0].startsWith("usa:")).map((x) => x[0].slice(4)));
        check(`${NOME_EL[el]}: varia os golpes na luta solta, só os do estado`, usados.size >= 3 && [...usados].every((g) => REPERTORIO[el].includes(g) || g === "cadeia"), registro.filter((x) => x[0].startsWith("usa:") || x[0] === "hesita" || x[0] === "aviso:casca").map((x) => x[0].replace("usa:", "")).join());
      }
      check("partículas com teto", teto.maior <= TETO.chamadas, `${teto.maior}`);
      check("impactos dentro dos clipes do contrato", IMPACTO.golpe1 === 12 && IMPACTO.golpe2 === 17 && IMPACTO.solta === 6 && IMPACTO.area === 24 && IMPACTO.salto === 22 && EST.para === 13);
      // queda da postura do golpe em andamento não deixa resto
      experimentoTeste.pausa = true;
      await ate(() => !L.golpe, 100);
      experimentoTeste.acaba(L);
      check("desfeita, nada sobra", !experimentoTeste.lutas.has(s.key) && !L.e.isValid);
    } finally {
      system.clearRun(roda);
      world.afterEvents.entityHurt.unsubscribe(ouve);
    }
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simexpgolpes") void run();
});
