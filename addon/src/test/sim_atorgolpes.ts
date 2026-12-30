/** O Último Ator golpe a golpe: parado apanha, a saída certa não, esquivar evita, o dano com ferro completo fica no teto
 *  (13 por golpe, absoluto), sequências paradas medidas também em quem tem 16 de vida, a finta com sinal, a mesura, a poça
 *  e os desenhos com teto. scriptevent fendas:simatorgolpes (SÓ no mundo de teste) */
import { Player, system, world } from "@minecraft/server";
import { Luta, atorTeste } from "../boss/ator";
import { GOLPES, REPERTORIO, TETO_VIVOS, Zona, contagem, registro } from "../boss/ator_golpes";
import { ACAO } from "../boss/ator_pontas";
import { setClass } from "../combat/state";
import { getRT } from "../combat/state";
import { dealDamage, health, living, log } from "../core/util";
import { palco } from "./sim_ator";
import { ate, cura, vesteFerro, wait } from "./reitor_util";

/** um ponto fora de tudo o que vai cair, ao alcance de um passo normal no tempo que resta */
function saida(L: Luta, p: Player) {
  const o = p.location;
  const vivas = L.zonas.filter((z) => z.ate > system.currentTick);
  const sobre = vivas.filter((z) => z.dentro(o));
  if (!sobre.length) return o;
  const anda = 0.2 * Math.max(0, Math.min(...sobre.map((z) => z.ate - system.currentTick)));
  for (let r = 0.1; r <= anda + 1e-9; r += 0.1)
    for (let k = 0; k < 48; k++) {
      const em = (r: number) => ({ x: o.x + Math.cos((k / 48) * Math.PI * 2) * r, y: o.y, z: o.z + Math.sin((k / 48) * Math.PI * 2) * r });
      const q = em(r);
      if (Math.hypot(q.x - L.centro.x, q.z - L.centro.z) > L.raio - 0.4) continue;
      // na beirada exata o arredondamento da posição ainda conta como dentro: pede 5 cm de folga
      // 5 cm para dentro também tem de estar livre: r + 0,05 deixava o boneco em cima da linha
      if (vivas.every((z) => !z.dentro(q) && !z.dentro(em(r - 0.05)))) return q;
    }
  return undefined;
}

/** golpe -> [fase em que se testa, distância do boneco à frente dele] */
const CASOS: [string, number, number][] = [
  ["duplo", 1, 2.5], ["finta", 1, 2.5], ["estocada", 1, 6], ["resposta", 1, 2.8],
  ["arrasto", 2, 3], ["lagrimas", 2, 7], ["poca", 2, 7], ["arremesso", 2, 7],
  ["tres", 3, 2.5], ["mergulho", 3, 7], ["grito", 3, 5], ["estocada", 3, 6], ["arremesso", 3, 7],
];
/** teto absoluto de um golpe com ferro completo */
const TETO_UM = 13;

async function run() {
  await palco("atorgolpes", 600, async ({ c, novo, check, comeca }) => {
    const p = await novo("Alvo", 0, -4);
    p.getComponent("minecraft:inventory")!.container!.clearAll();
    vesteFerro(p);
    await wait(10);
    let maior = 0,
      soma = 0,
      primeiro = 0;
    const somas: string[] = [];
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id !== p.id) return;
      maior = Math.max(maior, ev.damage);
      soma += ev.damage;
      primeiro ||= system.currentTick;
      // curado a cada acerto, para a soma inteira de um golpe aparecer mesmo em quem tem pouca vida
      if (living(p)) health(p)!.resetToMaxValue();
    });
    try {
      const L = (await comeca(p))!;
      check("a luta começa", !!L);
      if (!L) return;
      atorTeste.pausa = true;
      check("o repertório inteiro está nos casos", Object.values(REPERTORIO).flat().every((g) => g === "mesura" || CASOS.some((x) => x[0] === g)));
      let fase = 1;
      const muda = async (f: number) => {
        if (f === fase) return;
        atorTeste.muda(L, (fase = f));
        await ate(() => system.currentTick > L.intocavelAte, 90);
        await wait(12);
      };
      const prepara = async (d: number) => {
        await ate(() => system.currentTick >= L.ocupadaAte && !L.fila.length && !L.poca, 400);
        L.e.teleport({ x: c.x, y: c.y, z: c.z + 3 });
        p.teleport({ x: c.x + 0.3, y: c.y, z: c.z + 3 - d });
        health(L.e)!.resetToMaxValue();
        cura([p]);
        await wait(14);
        cura([p]);
        await wait(2);
        maior = soma = primeiro = 0;
      };
      for (const [g, f, d] of CASOS) {
        await muda(f);
        const G = GOLPES[g];
        const nome = `${g} (fase ${f})`;
        // parado
        await prepara(d);
        registro.length = 0;
        let t0 = system.currentTick;
        atorTeste.usa(L, g, p);
        const fim = () => system.currentTick >= L.ocupadaAte && !L.fila.length && !L.poca;
        await ate(fim, 300);
        await wait(2);
        check(`${nome}: parado apanha`, soma > 0, soma.toFixed(2));
        check(`${nome}: avisa antes de ferir`, registro.some((x) => x[0] === "aviso:" + g) && primeiro - t0 >= G.aviso - 1 && G.aviso >= 8, `${primeiro - t0} de ${G.aviso}`);
        check(`${nome}: nenhum acerto passa de ${TETO_UM}`, maior <= TETO_UM, `um ${maior.toFixed(2)}, soma ${soma.toFixed(2)} de ${health(p)!.effectiveMax}`);
        somas.push(`${nome}: um ${maior.toFixed(2)}, soma ${soma.toFixed(2)}`);
        check(`${nome}: não deixa nada armado`, !L.zonas.some((z) => z.ate > system.currentTick + 2) && !L.marcas.length && !L.poca, `${L.zonas.length} zonas, ${L.marcas.length} desenhos`);
        if (g === "finta") {
          const s = registro.find((x) => x[0] === "sinal");
          check("finta: o sinal vem 6 passos antes do corte", !!s && primeiro - s[1] >= 5 && primeiro - s[1] <= 8, s ? `${primeiro - s[1]}` : "sem sinal");
          check("finta: segura um tempo que muda, de 0,3 a 0,9 s", !!s && s[1] - t0 >= 21 && s[1] - t0 <= 35, s ? `${s[1] - t0}` : "");
        }
        // a saída certa: a cada área nova, anda para onde nada cai; o arrasto se pula
        await prepara(d);
        const vistas = new Set<Zona>();
        // tick a tick: onde o boneco está e o que caiu nele, para explicar um acerto em quem saiu
        const trilha: string[] = [];
        const v2 = (q: { x: number; z: number }) => `${(q.x - c.x).toFixed(2)},${(q.z - c.z).toFixed(2)}`;
        let semSaida = 0;
        t0 = system.currentTick;
        atorTeste.usa(L, g, p);
        for (let t = 0; t < 300 && !(t > 2 && fim()); t++) {
          const novas = L.zonas.filter((z) => z.ate > system.currentTick && !vistas.has(z));
          novas.forEach((z) => vistas.add(z));
          if (g === "arrasto") {
            if (system.currentTick - t0 === 16) p.teleport({ x: p.location.x, y: c.y + 1.1, z: p.location.z });
            if (system.currentTick - t0 === 24) p.teleport({ x: p.location.x, y: c.y, z: p.location.z });
          } else if (novas.length) {
            const q = saida(L, p);
            trilha.push(`${system.currentTick - t0}: área até ${novas.map((z) => z.ate - t0).join()}, de ${v2(p.location)} para ${q ? v2(q) : "nada"}`);
            if (q) p.teleport(q);
            else semSaida++;
          }
          const antesDoPasso = soma;
          await wait(1);
          if (soma > antesDoPasso) trilha.push(`${system.currentTick - t0}: FERIDO em ${v2(p.location)}, dentro de ${[...vistas].filter((z) => z.dentro(p.location)).map((z) => z.ate - t0).join() || "nada"}`);
        }
        await wait(2);
        check(`${nome}: a saída certa não apanha`, vistas.size > 0 && !semSaida && soma === 0, `${vistas.size} áreas, ${semSaida} sem saída, levou ${soma.toFixed(2)}${soma ? " | " + trilha.join(" | ") : ""}`);
        // esquivar
        await prepara(d);
        const r = getRT(p);
        atorTeste.usa(L, g, p);
        for (let t = 0; t < 300 && !(t > 2 && fim()); t++) {
          r.dodgeUntil = system.currentTick + 6;
          await wait(1);
        }
        r.dodgeUntil = 0;
        await wait(2);
        check(`${nome}: esquivar evita`, soma === 0, soma.toFixed(2));
      }
      // ---- a mesura ----
      await muda(1);
      const curva = async () => {
        await prepara(2.8);
        registro.length = 0;
        atorTeste.usa(L, "mesura", p);
        await wait(8);
      };
      await curva();
      check("mesura: curva-se (ação 6) sem ferir", L.e.getProperty("fendas:acao") === ACAO.mesura && soma === 0 && !!L.mesura);
      await ate(() => !L.golpe, 60);
      await wait(3);
      check("mesura: quem espera ganha 3 s de brecha", registro.some((x) => x[0] === "brecha" && x[2] === 60) && L.abertaAte > system.currentTick && soma === 0);
      await curva();
      p.teleport({ x: c.x, y: c.y, z: c.z - 6 });
      await wait(1);
      dealDamage(L.e, 3, p, "entityAttack");
      await wait(4);
      check("mesura: golpe de longe não provoca", !registro.some((x) => x[0] === "usa:resposta"));
      await curva();
      registro.length = 0;
      dealDamage(L.e, 3, p, "entityAttack");
      await wait(3);
      check("mesura: ferir de perto provoca a resposta", registro.some((x) => x[0] === "usa:resposta"));
      await ate(() => !L.golpe, 60);
      check("mesura: parado, a resposta acerta", soma > 0 && maior <= TETO_UM, soma.toFixed(2));
      await curva();
      registro.length = 0;
      soma = 0;
      dealDamage(L.e, 3, p, "entityAttack");
      // reage tarde: só recua 8 passos depois da pancada que provocou
      await wait(8);
      p.teleport({ x: c.x, y: c.y, z: c.z - 1.5 });
      await ate(() => !L.golpe, 60);
      check("mesura: quem recua no aviso escapa", registro.some((x) => x[0] === "usa:resposta") && soma === 0, soma.toFixed(2));
      // ---- a poça: deixa lento, não prende, não muda bloco, uma só ----
      await muda(2);
      await prepara(7);
      const chao = () => [-6, -2, 2, 6].map((k) => `${world.getDimension("overworld").getBlock({ x: c.x + k, y: c.y - 1, z: c.z })?.typeId}${world.getDimension("overworld").getBlock({ x: c.x + k, y: c.y, z: c.z })?.typeId}`).join();
      const antes = chao();
      atorTeste.usa(L, "poca", p);
      await wait(2);
      const folha = L.marcas[0];
      check("poça: aviso numa folha só, no meio da arena", L.marcas.length === 1 && !!folha && /at_poca_aviso_[0-6]$/.test(folha.typeId) && Math.hypot(folha.location.x - c.x, folha.location.z - c.z) < 0.1, `${L.marcas.length} ${folha?.typeId}`);
      check("poça: a faixa passa pela pessoa", L.zonas.some((z) => z.oque === "poca" && z.dentro(p.location)));
      await ate(() => !!L.poca, 40);
      check("poça: alaga depois do aviso", !!L.poca);
      await ate(() => system.currentTick >= L.ocupadaAte, 60);
      let molhados = 0,
        total = 0;
      for (let x = -13.5; x <= 13.5; x += 1)
        for (let z = -13.5; z <= 13.5; z += 1)
          if (Math.hypot(x, z) <= 14) (total++, L.poca?.dentro({ x: c.x + x, y: c.y, z: c.z + z }) && molhados++);
      check("poça: cerca de metade da arena", molhados / total > 0.35 && molhados / total < 0.65, (molhados / total).toFixed(2));
      p.teleport({ x: c.x + 0.3, y: c.y, z: c.z - 4 });
      await wait(6);
      const molhado = !!L.poca?.dentro(p.location);
      check("poça: na água fica lento, nunca preso", !molhado || (p.getEffect("slowness")?.amplifier ?? 0) <= 1, `${molhado}`);
      await ate(() => !L.poca, 140);
      check("poça: seca sozinha e não muda bloco do mundo", !L.poca && chao() === antes);
      // ---- contra quem voa ----
      await muda(1);
      await prepara(7);
      p.teleport({ x: c.x, y: c.y + 6, z: c.z - 3 });
      registro.length = 0;
      const segura = system.runInterval(() => p.teleport({ x: c.x, y: c.y + 6, z: c.z - 3 }), 1);
      L.historia = [];
      L.livreEm = 0;
      atorTeste.pausa = false;
      await wait(90);
      atorTeste.pausa = true;
      system.clearRun(segura);
      p.teleport({ x: c.x, y: c.y, z: c.z - 3 });
      check("quem voa: as máscaras sobem e acertam", registro.some((x) => x[0] === "usa:arremesso") && soma > 0, soma.toFixed(2));
      // ---- quem tem 16 de vida: cada golpe parado, medido (só o teto absoluto reprova) ----
      setClass(p, "mago");
      vesteFerro(p);
      await wait(20);
      check("o boneco frágil tem 16 de vida", health(p)!.effectiveMax === 16, `${health(p)!.effectiveMax}`);
      for (const [g, f, d] of CASOS) {
        await muda(f);
        await prepara(d);
        atorTeste.usa(L, g, p);
        await ate(() => system.currentTick >= L.ocupadaAte && !L.fila.length && !L.poca, 300);
        await wait(2);
        log(`[simatorgolpes] frágil ${g} (fase ${f}): maior ${maior.toFixed(2)}, soma ${soma.toFixed(2)} de 16`);
        check(`frágil ${g} (fase ${f}): nenhum acerto passa de ${TETO_UM}`, maior > 0 && maior <= TETO_UM, maior.toFixed(2));
      }
      for (const s of somas) log("[simatorgolpes] ferro, guerreiro:", s);
      check("desenhos vivos com teto, nenhum cortado", contagem.maior <= TETO_VIVOS.aviso && !contagem.cortados, `pico ${contagem.maior}, cortados ${contagem.cortados}`);
      atorTeste.acaba(L);
      check("desfeita, nada sobra", !atorTeste.lutas.size && !L.e.isValid);
    } finally {
      world.afterEvents.entityHurt.unsubscribe(ouve);
    }
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simatorgolpes") void run();
});
