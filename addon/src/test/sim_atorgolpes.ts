/** O Último Ator golpe a golpe: parado apanha, a saída certa não, esquivar evita, o dano com ferro completo fica no teto
 *  (13 por golpe, absoluto), sequências paradas medidas também em quem tem 16 de vida, a finta com sinal, a mesura, a poça
 *  e os desenhos com teto. scriptevent fendas:simatorgolpes (SÓ no mundo de teste) */
import { Player, system, world } from "@minecraft/server";
import { Luta, atorTeste } from "../boss/ator";
import { GOLPES, POCA, REPERTORIO, TETO_VIVOS, Zona, contagem, faixaDaPoca, registro } from "../boss/ator_golpes";
import { getMarks } from "../combat/combat";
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
        await ate(() => system.currentTick >= L.ocupadaAte && !L.fila.length && !L.poca && !L.voo, 400);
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
        const fim = () => system.currentTick >= L.ocupadaAte && !L.fila.length && !L.poca && !L.voo;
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
      // ---- andando (4,3 blocos/s, de lado), a partir de 6 passos depois do aviso ----
      const CAMINHADAS: [string, number, number[]][] = [
        ["arremesso", 2, [5, 9, 14]], ["arremesso", 3, [5, 9, 14]], ["estocada", 1, [3.5, 6, 9]], ["estocada", 3, [3.5, 6, 9]],
        ["mergulho", 3, [4, 8, 12]], ["grito", 3, [3, 5, 6.6]], ["lagrimas", 2, [5, 9, 14]],
      ];
      // arena larga só aqui: andando até o golpe acabar, o boneco sairia da de 14 e deixaria de contar
      const raio = L.raio;
      L.raio = L.arena.raio = 30;
      for (const [g, f, distancias] of CAMINHADAS) {
        await muda(f);
        for (const d of distancias) {
          const levou: string[] = [];
          // lado 0 = parado: prova que à mesma distância o golpe pega
          for (const lado of [0, 1, -1]) {
            await prepara(7);
            L.e.teleport({ x: c.x, y: c.y, z: c.z + d / 2 });
            p.teleport({ x: c.x, y: c.y, z: c.z - d / 2 });
            await wait(12);
            cura([p]);
            L.vel.clear();
            maior = soma = primeiro = 0;
            atorTeste.usa(L, g, p);
            let longe = 0;
            for (let t = 0; t < 300 && !(t > 2 && system.currentTick >= L.ocupadaAte && !L.fila.length && !L.voo); t++) {
              if (lado && t >= 6) p.teleport({ x: c.x + lado * 0.215 * (t - 5), y: c.y, z: c.z - d / 2 });
              longe = Math.max(longe, Math.hypot(p.location.x - c.x, p.location.z - c.z));
              await wait(1);
            }
            await wait(2);
            if (lado === 0) check(`${g} (fase ${f}) a ${d}: parado apanha`, soma > 0, soma.toFixed(2));
            else {
              check(`${g} (fase ${f}) a ${d}: andando para ${lado > 0 ? "um lado" : "o outro"} escapa`, soma === 0 && longe < 21, `${soma.toFixed(2)}, até ${longe.toFixed(1)} do meio`);
              levou.push(soma.toFixed(1));
            }
          }
        }
      }
      L.raio = L.arena.raio = raio;
      // ---- as máscaras da cintura ----
      const fora = () => L.e.getProperty("fendas:sem_mascaras") === true;
      const noAr = () => world.getDimension("overworld").getEntities({ location: c, maxDistance: 60 }).filter((e) => e.typeId.startsWith("fendas:vfx_at_mascara_")).length;
      const atira = async () => {
        await prepara(9);
        atorTeste.usa(L, "arremesso", p);
        await wait(20);
      };
      await muda(2);
      await atira();
      check("no ar: as duas da cintura somem", fora() && noAr() === 2, `${fora()} ${noAr()}`);
      // !L.golpe e não ocupadaAte: a parada que vem depois (brecha) também ocupa, e o voo acabaria nela
      await ate(() => !L.golpe, 60);
      await wait(2);
      check("o clipe acaba antes e ele segue sem elas", !!L.voo && fora() && !L.golpe, `${!!L.voo} ${fora()} ${L.golpe}`);
      let chegou = -1,
        voltou = -1;
      for (let t = 0; t < 90 && voltou < 0; t++) {
        if (chegou < 0 && !noAr()) chegou = t;
        if (!fora()) voltou = t;
        await wait(1);
      }
      // setProperty só é lido de volta no passo seguinte
      check("reaparecem no passo em que as de voo chegam", chegou > 0 && voltou - chegou >= 0 && voltou - chegou <= 1, `${chegou} ${voltou}`);
      await atira();
      atorTeste.muda(L, (fase = 3));
      await wait(2);
      check("troca de fase no meio do voo: tudo de volta", !fora() && !L.voo && noAr() === 0, `${fora()} ${!!L.voo} ${noAr()}`);
      await ate(() => system.currentTick > L.intocavelAte, 90);
      await atira();
      Object.assign(getMarks(L.e), { stunUntil: system.currentTick + 40 });
      atorTeste.pausa = false;
      await wait(3);
      atorTeste.pausa = true;
      check("postura quebrada no meio do voo: tudo de volta", !fora() && !L.voo && noAr() === 0);
      await ate(() => system.currentTick >= L.ocupadaAte, 90);
      // na fúria emenda na volta, e os acertos nunca vêm a menos de 10 passos
      await prepara(5);
      registro.length = 0;
      atorTeste.usa(L, "arremesso", p);
      await ate(() => system.currentTick >= L.ocupadaAte, 60);
      const emVoo = !!L.voo;
      p.teleport({ x: L.e.location.x, y: c.y, z: L.e.location.z - 2.5 });
      atorTeste.usa(L, "tres", p);
      check("fúria: emenda corpo a corpo com as máscaras no ar", emVoo && !!L.voo && fora());
      await ate(() => system.currentTick >= L.ocupadaAte && !L.voo, 200);
      const quando = registro.filter((x) => x[0].startsWith("acerto:")).map((x) => x[1]);
      check("nunca dois acertos a menos de 10 passos", quando.length > 1 && quando.every((t, i) => !i || t - quando[i - 1] >= 10), quando.join());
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
      // de qualquer ponto molhado há seco dentro do palco a uma caminhada: 16 passos a 0,215 antes da água e 19 lentos até o primeiro dano
      {
        const R = 15, k = R / 14, da = 16 * 0.215 + 19 * 0.183;
        let pior = 0, pares = 0;
        for (let quer = 0; quer < POCA.periodo; quer += 0.25) {
          const s0 = POCA.variantes[faixaDaPoca(quer)];
          const molhado = (l: number) => (((l / k - s0 + POCA.meia) % POCA.periodo) + POCA.periodo) % POCA.periodo < POCA.meia * 2;
          if (Math.min((((quer - s0) % 14) + 14) % 14, (((s0 - quer) % 14) + 14) % 14) < POCA.meia) pares++;
          for (let f = -R; f <= R; f += 0.5)
            for (let l = -R; l <= R; l += 0.25) {
              if (f * f + l * l > R * R || !molhado(l)) continue;
              let melhor = 1e9;
              for (let q = -R; q <= R; q += 0.25) {
                if (molhado(q)) continue;
                const h = Math.sqrt(R * R - q * q);
                melhor = Math.min(melhor, Math.hypot(Math.max(-h, Math.min(h, f)) - f, q - l));
              }
              pior = Math.max(pior, melhor);
            }
        }
        check("poça: caminho seco sempre alcançável", pior <= da, `pior ${pior.toFixed(2)} de ${da.toFixed(2)}`);
        check("poça: a faixa continua caindo onde a pessoa está", pares === POCA.periodo * 4, `${pares} de ${POCA.periodo * 4}`);
      }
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
        await ate(() => system.currentTick >= L.ocupadaAte && !L.fila.length && !L.poca && !L.voo, 300);
        await wait(2);
        log(`[simatorgolpes] frágil ${g} (fase ${f}): maior ${maior.toFixed(2)}, soma ${soma.toFixed(2)} de 16`);
        check(`frágil ${g} (fase ${f}): nenhum acerto passa de ${TETO_UM}`, maior > 0 && maior <= TETO_UM, maior.toFixed(2));
      }
      for (const s of somas) log("[simatorgolpes] ferro, guerreiro:", s);
      check("desenhos vivos com teto, nenhum cortado", contagem.maior <= TETO_VIVOS.aviso && !contagem.cortados, `pico ${contagem.maior}, cortados ${contagem.cortados}`);
      // ---- cortado pelo fim da luta e pela morte ----
      await muda(2);
      await prepara(9);
      atorTeste.usa(L, "arremesso", p);
      await wait(20);
      health(L.e)!.setCurrentValue(1);
      await wait(4);
      check("morte no meio do voo: tudo de volta", L.caiu !== undefined && L.e.getProperty("fendas:sem_mascaras") === false && !L.voo);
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
