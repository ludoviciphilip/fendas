/** O Experimento: alavanca, trocas em ordem fixa e depois sorteadas, troca estragada, fraquezas, cenário, fases, volta
 *  com vida cheia, reinício, vitória com golpes comuns em cada elemento, prêmio por pessoa e nada sobrando.
 *  scriptevent fendas:simexperimento (SÓ no mundo de teste) */
import { BlockVolume, GameMode, Player, system } from "@minecraft/server";
import { CACO, CRISTAL_CONTRA, Luta, REGRAS, experimentoTeste, pocaDe, ponto, puxaAlavanca, vidaPara, noAlto } from "../boss/experimento";
import { EL, EST, NOME_EL, registro } from "../boss/experimento_golpes";
import { nevoaTeste } from "../boss/nevoa";
import { CONQUISTA, porDestino } from "../build/fontes";
import { getMarks } from "../combat/combat";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { temConquista } from "../quests/concede";
import { countItem } from "../ui/menu";
import { LABORATORIO } from "../world/laboratorio_dados";
import { ate, cura, palco, wait } from "./experimento_util";

/** um golpe como o de um jogador; devolve quanto a vida desceu */
async function golpeia(L: Luta, p: Player, dano: number, tipo?: string): Promise<number> {
  const vida = () => (L.e.isValid ? health(L.e)!.currentValue : 0);
  const antes = vida();
  experimentoTeste.golpe = undefined;
  const ok = L.e.isValid && dealDamage(L.e, dano, p, "entityAttack", tipo);
  const tirou = antes - vida();
  const g = (experimentoTeste as { golpe?: { motivo: string; dano: number } }).golpe;
  log(`[golpe] vida ${antes.toFixed(2)} -> ${vida().toFixed(2)}, pedido ${dano}, aplicou ${ok}, ${g?.motivo ?? "não chegou ao gancho"}`);
  await wait(12);
  return tirou;
}

async function run() {
  const chave = CONQUISTA.ligada;
  await palco("experimento", 3300, async ({ dim, s, c, novo, check, chefes }) => {
    CONQUISTA.ligada = true;
    const p = await novo("Ronda", 0, -10);
    const q = await novo("Vigia", 2, -10);
    const gente = [p, q];
    const vivos = system.runInterval(() => {
      for (const j of gente) if (living(j)) (health(j)!.resetToMaxValue(), j.addEffect("resistance", 100, { amplifier: 4, showParticles: false }));
    }, 5);
    const luta = () => experimentoTeste.lutas.get(s.key);
    const limpa = () => gente.forEach((j) => j.getComponent("minecraft:inventory")!.container!.clearAll());
    /** pronto para medir: sem golpe em andamento, sem brecha, sem casca */
    const quieto = async (L: Luta) => {
      L.troca = undefined;
      L.abertaAte = 0;
      Object.assign(getMarks(L.e), { post: 0, stunUntil: 0 });
      L.casca = 0;
      L.trocaEm = system.currentTick + 100000;
      L.trocaNaVida = 0;
      await wait(4);
    };
    try {
      limpa();
      // ---- começo ----
      check("mexer em outro bloco não acorda nada", !puxaAlavanca(p, { x: c.x + 3, y: c.y, z: c.z }) && !luta() && chefes().length === 0);
      check("a alavanca acorda o tanque", puxaAlavanca(p, ponto(s, LABORATORIO.alavanca)));
      let L = luta()!;
      check("um só, com nome", chefes().length === 1 && chefes()[0].nameTag.includes("Experimento"), chefes().map((e) => e.nameTag).join());
      await wait(3);
      check("sai do tanque grande, se erguendo, já com fogo", L.estado === EST.desperta && L.elemento === EL.fogo && distXZ(L.e.location, ponto(s, LABORATORIO.tanque)) < 1.5, `estado ${L.estado}, elemento ${L.elemento}`);
      check("enquanto se ergue não leva golpe", (await golpeia(L, p, 30)) === 0);
      check("vida cresce com o grupo", L.grupo === 2 && vidaPara(2) > 1.5 && vidaPara(9) === vidaPara(6), `grupo ${L.grupo}, 5 = ${vidaPara(5)}`);
      experimentoTeste.pausa = true;
      await ate(() => !!nevoaTeste.arenas.get(L.id)?.fechada, 200);
      check("a névoa fecha a arena", !!nevoaTeste.arenas.get(L.id)?.fechada);
      q.teleport({ x: c.x, y: c.y, z: c.z - 20 });
      await wait(20);
      check("quem sai é devolvido", Math.abs(q.location.z - c.z) <= 16, (q.location.z - c.z).toFixed(1));
      await ate(() => !L.entrando && system.currentTick > L.intocavelAte, 300);
      check("sai do tanque e chega ao piso", !L.entrando && Math.abs(L.e.location.z - c.z) <= LABORATORIO.meio, (L.e.location.z - c.z).toFixed(1));
      // ---- trocas ----
      experimentoTeste.pausa = false;
      const vistos = [L.elemento];
      for (let k = 0; k < 7 && luta(); k++) {
        const antes = L.elemento;
        L.fila = [];
        L.ocupadaAte = 0;
        experimentoTeste.troca(L);
        const alvo = L.troca?.para ?? 0;
        if (k === 0) check("a troca avisa e ele vai até a poça", !!L.troca && !L.troca.bebendo);
        await ate(() => !!L.troca?.bebendo, 260);
        if (k === 0) check("bebe na poça do elemento que vem", distXZ(L.e.location, pocaDe(s, alvo)) < 3.5 && L.estado === EST.bebe && L.elemento === antes, `${distXZ(L.e.location, pocaDe(s, alvo)).toFixed(1)}, estado ${L.estado}`);
        await ate(() => !L.troca, REGRAS.bebe + 60);
        vistos.push(L.elemento);
        experimentoTeste.pausa = true;
        await wait(4);
        experimentoTeste.pausa = false;
      }
      check("primeira volta em ordem fixa: fogo, gelo, raio", vistos.slice(0, 3).join() === "1,2,3", vistos.join());
      check("depois sorteada, sem repetir", vistos.length === 8 && vistos.every((v, i) => v >= 1 && v <= 3 && v !== vistos[i - 1]), vistos.join());
      // ---- estragar a troca ----
      experimentoTeste.pausa = true;
      await quieto(L);
      const el = L.elemento;
      registro.length = 0;
      L.ocupadaAte = 0;
      experimentoTeste.troca(L);
      experimentoTeste.pausa = false;
      await ate(() => !!L.troca?.bebendo, 260);
      const atras = { x: L.e.location.x - L.dir.x * 2.5, y: c.y, z: L.e.location.z - L.dir.z * 2.5 };
      p.teleport(atras);
      let golpes = 0;
      const h = health(L.e)!;
      while (L.troca && golpes < 8) (await golpeia(L, p, 14), golpes++);
      experimentoTeste.pausa = true;
      await wait(2);
      check("golpes nas mangueiras estragam a troca", !L.troca && L.elemento === el && L.estado === EST.cansado && registro.some((x) => x[0] === "troca:estragada"), `${golpes} golpes, elemento ${el} -> ${L.elemento}, vida ${h.currentValue.toFixed(1)}`);
      // ---- quem sobe numa cobertura: o raio alcança; quem só pula, não ----
      experimentoTeste.pausa = true;
      await quieto(L);
      const chao = L.chao, base = { x: Math.floor(c.x) - 8, y: Math.floor(c.y), z: Math.floor(c.z) - 8 };
      let pulou = 0, falsos = 0;
      for (const forca of [-1, 1, 3]) {
        p.removeEffect("jump_boost");
        if (forca >= 0) p.addEffect("jump_boost", 200, { amplifier: forca, showParticles: false });
        p.teleport({ x: base.x + 4.5, y: c.y, z: base.z + 0.5 });
        await wait(10);
        (p as unknown as { jump(): boolean }).jump();
        for (let t = 0; t < 30; t++) {
          await wait(1);
          pulou = Math.max(pulou, p.location.y - chao);
          if (noAlto(chao, p)) falsos++;
        }
      }
      p.removeEffect("jump_boost");
      check("pulo, comum ou reforçado, não chama o raio", falsos === 0 && pulou > 2.2, `${falsos} ticks contados, subiu até ${pulou.toFixed(2)}`);
      dim.fillBlocks(new BlockVolume(base, { ...base, y: base.y + 2 }), "minecraft:stone");
      p.teleport({ x: base.x + 0.5, y: base.y + 3, z: base.z + 0.5 });
      await wait(10);
      check("parado a 3 blocos conta como no alto", noAlto(chao, p), `${(p.location.y - chao).toFixed(2)} no chão ${p.isOnGround}`);
      L.ultimo = "";
      experimentoTeste.define(L, EL.fogo);
      await ate(() => !L.fila.length, 100);
      experimentoTeste.pausa = false;
      const pegou = await ate(() => L.ultimo === "cadeia", 200, 1);
      experimentoTeste.pausa = true;
      check("e ele usa o raio em quem está lá", pegou, `último golpe ${L.ultimo}`);
      dim.fillBlocks(new BlockVolume(base, { ...base, y: base.y + 2 }), "minecraft:air");
      p.teleport(atras);
      await quieto(L);
      // ---- fraquezas ----
      health(L.e)!.resetToMaxValue();
      for (const [e, fraco, outro] of [[EL.fogo, "gelo", "fogo"], [EL.gelo, "fogo", "gelo"], [EL.raio, "arcano", "tempestade"]] as const) {
        experimentoTeste.define(L, e);
        await ate(() => !L.fila.length, 100);
        await quieto(L);
        health(L.e)!.resetToMaxValue();
        await wait(4);
        const a = await golpeia(L, p, 24, fraco);
        await quieto(L);
        const b = await golpeia(L, p, 24, "sagrado");
        await quieto(L);
        const d = await golpeia(L, p, 24, outro);
        check(`${NOME_EL[e]}: sofre mais com a fraqueza e menos com o próprio elemento`, a > b && b > d && d > 0, `${a.toFixed(2)} / ${b.toFixed(2)} / ${d.toFixed(2)}`);
      }
      // ---- o cenário, para quem só tem arma ----
      for (const e of [EL.fogo, EL.gelo, EL.raio]) {
        experimentoTeste.define(L, e);
        await quieto(L);
        health(L.e)!.resetToMaxValue();
        await wait(4);
        L.cristalGeral = 0;
        L.cristalEm = {};
        L.ocupadaAte = 0;
        const antes = health(L.e)!.currentValue;
        L.e.teleport(ponto(s, LABORATORIO.cristais[CRISTAL_CONTRA[e]!]));
        await wait(6);
        check(`${NOME_EL[e]}: esbarrar no cristal certo fere e cansa`, health(L.e)!.currentValue < antes - 1 && L.estado === EST.cansado, `${antes.toFixed(1)} -> ${health(L.e)!.currentValue.toFixed(1)}`);
        L.e.teleport({ x: c.x, y: c.y, z: c.z });
      }
      // ---- casca de gelo ----
      experimentoTeste.define(L, EL.gelo);
      await wait(90);
      await quieto(L);
      health(L.e)!.resetToMaxValue();
      await wait(4);
      const nua = await golpeia(L, p, 30, "sagrado");
      experimentoTeste.casca(L);
      await wait(36);
      const casca = L.casca;
      const coberta = await golpeia(L, p, 30, "sagrado");
      check("a casca protege", casca > 0 && coberta < nua * 0.5, `${nua.toFixed(2)} x ${coberta.toFixed(2)}`);
      for (let k = 0; k < 12 && L.casca > 0; k++) await golpeia(L, p, 30, "fogo");
      await wait(4);
      check("quebrada, ele cansa e ela não volta na hora", L.casca === 0 && L.cascaEm > system.currentTick + 200 && L.estado === EST.cansado, `${L.casca}`);
      // ---- o vidro racha e a mistura ----
      health(L.e)!.resetToMaxValue();
      L.racha = 0;
      await wait(60);
      await quieto(L);
      const max = health(L.e)!.effectiveMax;
      health(L.e)!.setCurrentValue(max * 0.62);
      await wait(4);
      await golpeia(L, p, 500);
      await wait(4);
      check("um golpe enorme para no vidro rachando", L.racha === 1 && health(L.e)!.currentValue >= max * 0.55, `racha ${L.racha}, vida ${health(L.e)!.currentValue.toFixed(1)}`);
      await wait(50);
      health(L.e)!.setCurrentValue(max * 0.27);
      await wait(4);
      await golpeia(L, p, 500);
      await wait(8);
      check("perto do fim tudo se mistura", L.elemento === EL.misto && L.racha === 2 && L.e.getProperty("fendas:elemento") === EL.misto, `elemento ${L.elemento}, racha ${L.racha}`);
      const antesGasta = health(L.e)!.currentValue;
      await wait(100);
      check("na mistura ele também se gasta, sem morrer sozinho", health(L.e)!.currentValue < antesGasta && health(L.e)!.currentValue > 1, `${antesGasta.toFixed(1)} -> ${health(L.e)!.currentValue.toFixed(1)}`);
      // ---- todos saem ----
      for (const j of gente) (j.setGameMode(GameMode.Creative), j.teleport({ x: c.x, y: c.y + 1, z: c.z - 45 }));
      await ate(() => !luta(), REGRAS.abandono + 100);
      check("sem ninguém na arena a luta se desfaz", !luta() && chefes().length === 0 && !nevoaTeste.arenas.has(L.id), `${chefes().length}`);
      for (const [k, j] of gente.entries()) (j.teleport({ x: c.x + k * 2, y: c.y, z: c.z - 10 }), j.setGameMode(GameMode.Survival));
      await wait(20);
      puxaAlavanca(p, ponto(s, LABORATORIO.alavanca));
      L = luta()!;
      await wait(3);
      check("tentar de novo é na hora, com vida cheia e do começo", !!L && health(L.e)!.currentValue >= health(L.e)!.effectiveMax - 0.01 && L.racha === 0 && L.elemento === EL.fogo);
      // ---- reinício ----
      experimentoTeste.esquece();
      experimentoTeste.varre();
      await wait(10);
      check("depois de um reinício nada sobra", chefes().length === 0, `${chefes().length}`);
      nevoaTeste.arenas.delete(L.id);
      // ---- vitória em cada elemento ----
      limpa();
      let n = 0;
      for (const e of [EL.fogo, EL.gelo, EL.raio]) {
        const r = experimentoTeste.comeca(s);
        check(`vitória com ${NOME_EL[e]}: começa`, typeof r !== "string", String(r));
        if (typeof r === "string") break;
        await ate(() => !r.entrando && system.currentTick > r.intocavelAte, 300);
        experimentoTeste.pausa = true;
        experimentoTeste.define(r, e);
        await wait(4);
        let k = 0;
        for (; k < 150 && r.caiu === undefined && luta(); k++) {
          cura(gente);
          r.trocaEm = system.currentTick + 100000;
          r.trocaNaVida = 0;
          if (r.racha < 2 && r.elemento !== EL.misto) r.e.isValid && r.elemento !== e && experimentoTeste.define(r, e);
          await golpeia(r, p, 40);
        }
        check(`vitória com ${NOME_EL[e]}: cai a golpes comuns`, r.caiu !== undefined, `${k} golpes, vida ${r.e.isValid ? health(r.e)!.currentValue.toFixed(1) : "-"}`);
        await wait(4);
        check(`vitória com ${NOME_EL[e]}: para, apagado, sem levar mais golpe`, r.e.isValid && r.e.getProperty("fendas:estado") === EST.para && r.e.getProperty("fendas:elemento") === EL.vazio && (await golpeia(r, p, 100)) === 0);
        await wait(80);
        experimentoTeste.pausa = false;
        n++;
        check(`vitória com ${NOME_EL[e]}: nada sobra`, !luta() && chefes().length === 0 && !nevoaTeste.arenas.has(r.id), `${chefes().length}`);
        check(`vitória com ${NOME_EL[e]}: um caco por pessoa`, gente.every((j) => countItem(j, CACO) === n), gente.map((j) => countItem(j, CACO)).join("/"));
        const certos = porDestino("chefe_experimento");
        check(`vitória com ${NOME_EL[e]}: cada um ganha a habilidade dele, uma por vitória`, certos.length === 3 && gente.every((j) => certos.filter((id) => temConquista(j, id)).length >= n), gente.map((j) => certos.filter((id) => temConquista(j, id)).length).join("/"));
      }
    } finally {
      system.clearRun(vivos);
    }
  });
  CONQUISTA.ligada = chave;
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simexperimento") void run();
});
