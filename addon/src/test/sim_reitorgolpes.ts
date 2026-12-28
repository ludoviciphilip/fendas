/** O Reitor golpe a golpe: todos avisam antes de ferir, parado apanha, há saída a pé, esquivar evita, o dano com ferro
 *  completo fica no teto, os tempos falsos têm sinal, nenhuma sequência parada mata quem tem 32, sobra um efeito de área por vez e as partículas têm teto. scriptevent fendas:simreitorgolpes
 *  (SÓ no mundo de teste) */
import { Player, system, world } from "@minecraft/server";
import { Luta, reitorTeste } from "../boss/reitor";
import { CADEIAS, EST, GOLPES, MEIO, REPERTORIO, TETO, Zona, particulas, registro } from "../boss/reitor_golpes";
import { getRT } from "../combat/state";
import { health, log } from "../core/util";
import { ate, cura, palco, vesteFerro, wait } from "./reitor_util";

/** um ponto fora de tudo o que vai cair, ao alcance de um passo normal no tempo que resta */
function saida(L: Luta, p: Player) {
  const o = p.location;
  const vivas = L.zonas.filter((z) => z.ate > system.currentTick);
  // o tempo que vale é o das áreas em que se está; fora de todas, o da próxima a cair
  const sobre = vivas.filter((z) => z.dentro(o));
  const anda = 0.2 * Math.max(0, Math.min(...(sobre.length ? sobre : vivas).map((z) => z.ate - system.currentTick)));
  for (let r = 0; r <= anda; r += 0.3)
    for (let k = 0; k < 32; k++) {
      const em = (r: number) => ({ x: o.x + Math.cos((k / 32) * Math.PI * 2) * r, y: o.y, z: o.z + Math.sin((k / 32) * Math.PI * 2) * r });
      const q = em(r);
      if (Math.abs(q.x - L.centro.x) > MEIO.x - 0.5 || Math.abs(q.z - L.centro.z) > MEIO.z - 0.5) continue;
      // o ponteiro pede o raio do vão, não sair de um lugar antes da hora
      // na beirada exata o arredondamento da posição ainda conta como dentro: pede um palmo de folga
      if (vivas.every((z) => !z.dentro(q) && (!r || !z.dentro(em(r - 0.15))))) return q;
    }
  return undefined;
}

/** golpe -> [fase em que se testa, distância do boneco à frente dele] */
const CASOS: [string, number, number][] = [
  ["reguada", 1, 2.5], ["falsa", 1, 2.5], ["batida", 1, 2.5], ["licao", 1, 7], ["colunas", 1, 7], ["pauta", 1, 7], ["folheada", 1, 9], ["ditado", 1, 9],
  ["eco", 2, 2.5], ["vaievem", 2, 7], ["suspensas", 2, 6], ["ponteiro", 2, 7],
  ["chicote", 3, 2.5], ["garra", 3, 6], ["espinheiro", 3, 6], ["investida", 3, 7], ["coroa", 3, 2.5],
  ["lanterna", 3, 8],
];

async function run() {
  await palco("reitorgolpes", 400, async ({ c, novo, check, comeca }) => {
    const p = await novo("Alvo", 0, -2);
    p.getComponent("minecraft:inventory")!.container!.clearAll();
    vesteFerro(p);
    await wait(10);
    const vida = () => health(p)!;
    let maior = 0,
      soma = 0,
      primeiro = 0;
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id !== p.id) return;
      maior = Math.max(maior, ev.damage);
      soma += ev.damage;
      primeiro ||= system.currentTick;
    });
    try {
      const L = (await comeca(p))!;
      check("a luta começa", !!L);
      if (!L) return;
      reitorTeste.pausa = true;
      await ate(() => system.currentTick > L.intocavelAte, 120);
      check("o repertório inteiro está nos casos", Object.values(REPERTORIO).flat().every((g) => CASOS.some((x) => x[0] === g)));
      let fase = 1;
      for (const [g, f, d] of CASOS) {
        if (f !== fase) {
          reitorTeste.muda(L, (fase = f));
          await ate(() => L.estado !== EST.muda, 80);
          await wait(10);
        }
        const G = GOLPES[g];
        const prepara = async () => {
          L.pergunta = undefined;
          L.cantoEm = L.perguntaEm = system.currentTick + 100000;
          await ate(() => system.currentTick >= L.ocupadaAte && !L.fila.length, 260);
          L.e.teleport({ x: c.x, y: c.y, z: c.z + 3 });
          p.teleport({ x: c.x + 0.3, y: c.y, z: c.z + 3 - d });
          health(L.e)!.resetToMaxValue();
          cura([p]);
          await wait(12);
          cura([p]);
          await wait(2);
          maior = soma = primeiro = 0;
        };
        // parado
        await prepara();
        registro.length = 0;
        const t0 = system.currentTick;
        reitorTeste.usa(L, g, p);
        await ate(() => system.currentTick >= t0 + G.dura + 2, G.dura + 10);
        check(`${g}: parado apanha`, soma > 0, `${soma.toFixed(2)}`);
        check(`${g}: avisa antes de ferir`, registro.some((x) => x[0].startsWith("aviso:")) && primeiro - t0 >= G.aviso - 1 && G.aviso >= 16, `${primeiro - t0} de ${G.aviso}`);
        check(`${g}: dano no teto`, maior <= 12.5 && soma <= 16, `um ${maior.toFixed(2)}, soma ${soma.toFixed(2)}, vida ${vida().effectiveMax}`);
        await ate(() => !L.fila.length, 80);
        check(`${g}: não deixa nada no chão`, !L.zonas.some((z) => z.ate > system.currentTick + 2) && !L.fila.length && !L.marcas.length, `${L.zonas.length} zonas, ${L.fila.length} passos, ${L.marcas.length} desenhos`);
        if (g === "falsa" || g === "suspensas") {
          const s = registro.find((x) => x[0] === "sinal");
          check(`${g}: o tempo falso tem sinal antes de ferir`, !!s && primeiro - s[1] >= 8, s ? `${primeiro - s[1]} passos` : "sem sinal");
        }
        // saída a pé: a cada aviso novo, anda para onde nada cai
        await prepara();
        const vistas = new Set<Zona>();
        let semSaida = 0;
        const t1 = system.currentTick;
        reitorTeste.usa(L, g, p);
        for (let t = 0; t < G.dura + 2; t++) {
          // enquanto a mira acompanha, não adianta sair
          const novas = t < (G.trava ?? -1) + 1 ? [] : L.zonas.filter((z) => z.ate > system.currentTick && !vistas.has(z));
          if (novas.length) {
            novas.forEach((z) => vistas.add(z));
            const q = saida(L, p);
            if (q) p.teleport(q);
            else semSaida++;
          }
          await wait(1);
        }
        check(`${g}: há saída a pé`, vistas.size > 0 && !semSaida && soma === 0, `${vistas.size} avisos, ${semSaida} sem saída, levou ${soma.toFixed(2)} em ${system.currentTick - t1}`);
        // esquivar
        await prepara();
        const r = getRT(p);
        reitorTeste.usa(L, g, p);
        for (let t = 0; t < G.dura + 2; t++) {
          r.dodgeUntil = system.currentTick + 6;
          await wait(1);
        }
        r.dodgeUntil = 0;
        check(`${g}: esquivar evita`, soma === 0, `${soma.toFixed(2)}`);
      }
      // cada sequência, parado do começo ao fim
      for (const f of [1, 2, 3]) {
        reitorTeste.muda(L, f);
        await ate(() => L.estado !== EST.muda, 80);
        await wait(10);
        for (const cadeia of CADEIAS[f]) {
          L.pergunta = undefined;
          L.cantoEm = L.perguntaEm = system.currentTick + 100000;
          await ate(() => system.currentTick >= L.ocupadaAte && !L.fila.length, 300);
          L.e.teleport({ x: c.x, y: c.y, z: c.z + 3 });
          p.teleport({ x: c.x + 0.3, y: c.y, z: c.z + 0.5 });
          health(L.e)!.resetToMaxValue();
          cura([p]);
          await wait(14);
          cura([p]);
          await wait(2);
          maior = soma = 0;
          reitorTeste.pausa = false;
          L.castigoEm = system.currentTick + 100000;
          reitorTeste.cadeia(L, cadeia, p);
          await ate(() => !L.seq.length && system.currentTick >= L.ocupadaAte - 1, 500, 1);
          reitorTeste.pausa = true;
          check(`sequência ${cadeia.join("+")}: fere e não mata quem tem 32`, soma > 0 && soma < 32, soma.toFixed(2));
        }
      }
      // a resposta errada também respeita o teto
      await ate(() => system.currentTick >= L.ocupadaAte && !L.fila.length, 260);
      cura([p]);
      p.teleport({ x: c.x, y: c.y, z: c.z - 3 });
      await wait(12);
      maior = soma = 0;
      p.isSneaking = false;
      reitorTeste.pergunta(L, "agachar", p);
      await ate(() => !L.pergunta, 80);
      await wait(4);
      check("a resposta errada dói dentro do teto", soma > 0 && soma <= 12.5, soma.toFixed(2));
      for (const [g, s] of Object.entries(particulas.passos)) log(`[simreitorgolpes] partículas ${g || "fora de golpe"}: pico ${s.pico}, avisos cortados ${s.avisos}, enfeites cortados ${s.enfeites}`);
      check("partículas com teto", particulas.maior <= TETO.aviso, `${particulas.maior}`);
      check("nenhum aviso cortado", Object.values(particulas.passos).every((s) => !s.avisos));
      reitorTeste.acaba(L);
      check("desfeita, nada sobra", !reitorTeste.lutas.size && !L.e.isValid);
    } finally {
      world.afterEvents.entityHurt.unsubscribe(ouve);
    }
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simreitorgolpes") void run();
});
