/** O Reitor: a vela, o trono, névoa nas duas passagens, a Academia intacta, velas, canto, perguntas, três fases, volta com
 *  vida cheia, reinício, vitória com golpes comuns, prêmio por pessoa e nada sobrando. scriptevent fendas:simreitor
 *  (SÓ no mundo de teste) */
import { GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { CERA, Luta, REGRAS, Resposta, portasDe, reitorTeste, tocaVela, vidaPara } from "../boss/reitor";
import { EST, registro } from "../boss/reitor_golpes";
import { nevoaTeste } from "../boss/nevoa";
import { CONQUISTA, porDestino } from "../build/fontes";
import { getMarks } from "../combat/combat";
import { setClass } from "../combat/state";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { temConquista } from "../quests/concede";
import { countItem } from "../ui/menu";
import { REGRAS_GUARDA, TAG_GUARDA, alaEmLuta, postosVazios, renasceGuardas } from "../world/academia";
import { ate, cura, palco, wait } from "./reitor_util";

/** um golpe como o de um jogador; devolve quanto a vida desceu */
async function golpeia(L: Luta, p: Player, dano: number): Promise<number> {
  const vida = () => (L.e.isValid ? health(L.e)!.currentValue : 0);
  const antes = vida();
  reitorTeste.golpe = undefined;
  const ok = L.e.isValid && dealDamage(L.e, dano, p, "entityAttack");
  const tirou = antes - vida();
  const g = (reitorTeste as { golpe?: { motivo: string } }).golpe;
  log(`[golpe] vida ${antes.toFixed(2)} -> ${vida().toFixed(2)}, pedido ${dano}, aplicou ${ok}, ${g?.motivo ?? "não chegou ao gancho"}`);
  await wait(12);
  return tirou;
}
const tem = (s: string) => registro.some((x) => x[0] === s);

async function run() {
  const chave = CONQUISTA.ligada;
  await palco("reitor", 100, async ({ dim, s, c, novo, check, chefes, sentados, velas, comeca }) => {
    CONQUISTA.ligada = true;
    const p = await novo("Ronda", 0, -2);
    const q = await novo("Vigia", 2, -2);
    const gente = [p, q];
    const vivos = system.runInterval(() => {
      for (const j of gente) if (living(j)) (health(j)!.resetToMaxValue(), j.addEffect("resistance", 100, { amplifier: 4, showParticles: false }));
    }, 5);
    const luta = () => reitorTeste.lutas.get(s.key);
    /** pronto para medir: sem golpe, sem brecha, sem postura acumulada */
    const quieto = async (L: Luta) => {
      L.pergunta = undefined;
      L.canto = undefined;
      L.abertaAte = 0;
      L.ocupadaAte = 0;
      L.livreEm = system.currentTick + 100000;
      L.cantoEm = L.perguntaEm = system.currentTick + 100000;
      L.brasa = 0;
      Object.assign(getMarks(L.e), { post: 0, stunUntil: 0 });
      await wait(4);
    };
    try {
      for (const j of gente) j.getComponent("minecraft:inventory")!.container!.clearAll();
      // um aluno do lado de fora e um guarda dentro do salão
      const aluno = dim.spawnEntity("fendas:npc", { x: c.x + 3, y: c.y, z: c.z - 19 });
      const vidaAluno = health(aluno)?.currentValue ?? 0;
      // ---- à espera ----
      reitorTeste.cuida();
      await wait(25);
      check("ele espera sentado, um só, com uma vela acesa na frente", sentados().length === 1 && velas().length === 1 && velas()[0].getProperty("fendas:acesa") === 1 && !luta(), `${sentados().length}/${velas().length}`);
      reitorTeste.cuida();
      await wait(25);
      check("cuidar de novo não duplica", sentados().length === 1 && velas().length === 1);
      const trono = sentados()[0];
      const v0 = health(trono)!.currentValue;
      dealDamage(trono, 30, p, "entityAttack");
      await wait(4);
      check("sentado, nada o fere nem acorda", health(trono)!.currentValue >= v0 && !luta());
      // ---- começo ----
      let L = (await comeca(p))!;
      check("tocar a vela o acorda", !!L && L.estado === EST.acorda && chefes().length === 1 && sentados().length === 0, `${chefes().length}/${sentados().length}`);
      check("um só, com nome, e a vela apaga", chefes()[0].nameTag.includes("Reitor") && velas()[0].getProperty("fendas:acesa") === 0);
      check("enquanto se ergue não leva golpe", (await golpeia(L, p, 30)) === 0);
      check("oito velas, fase 1", L.velas === 8 && L.fase === 1 && L.e.getProperty("fendas:velas") === 8 && L.e.getProperty("fendas:fase") === 1);
      check("vida cresce com o grupo", L.grupo === 2 && vidaPara(2) > 1.5 && vidaPara(9) === vidaPara(6), `grupo ${L.grupo}, 5 = ${vidaPara(5)}`);
      tocaVela(p, velas()[0]);
      check("tocar de novo não cria outro", chefes().length === 1);
      reitorTeste.pausa = true;
      await ate(() => !!nevoaTeste.arenas.get(L.id)?.fechada, 200);
      const A = () => nevoaTeste.arenas.get(L.id);
      check("a névoa fecha a sala", !!A()?.fechada);
      await wait(6);
      check("uma cortina em cada passagem", A()?.v.portas?.length === 2 && !!A()?.cortinas.has("porta") && !!A()?.cortinas.has("porta1"), [...(A()?.cortinas.keys() ?? [])].join());
      for (const [k, porta] of portasDe(s).entries()) {
        q.teleport({ x: porta.min.x + 2, y: c.y, z: porta.min.z + (k ? 5 : -5) });
        await wait(20);
        check(`quem sai pela passagem ${k + 1} é devolvido`, Math.abs(q.location.z - c.z) <= 13.6, (q.location.z - c.z).toFixed(1));
      }
      // ---- a Academia ----
      const guarda = dim.spawnEntity("minecraft:husk", { x: c.x - 4, y: c.y, z: c.z });
      guarda.addTag(TAG_GUARDA);
      guarda.addTag("fendas_mob");
      guarda.setDynamicProperty("fendas:acad_posto", { x: c.x, y: c.y, z: c.z - 17 });
      await wait(14);
      check("guarda da ala não fica no salão durante a luta", guarda.isValid && Math.abs(guarda.location.z - c.z) > 13.5, guarda.isValid ? (guarda.location.z - c.z).toFixed(1) : "sumiu");
      const h0 = health(p)!.currentValue;
      p.removeEffect("resistance");
      const bateu = dealDamage(p, 4, guarda, "entityAttack");
      check("guarda não fere quem está na luta", !bateu || health(p)!.currentValue >= h0, `${h0} -> ${health(p)!.currentValue}`);
      guarda.remove();
      // ---- velas ----
      await ate(() => system.currentTick > L.intocavelAte, 120);
      await quieto(L);
      L.velaEm = 0;
      await golpeia(L, p, 3);
      check("golpe fraco não apaga vela", L.velas === 8, `${L.velas}`);
      L.brasa = 0;
      await golpeia(L, p, 40);
      check("um golpe forte sozinho não apaga (0.16.7)", L.velas === 8, `${L.velas}`);
      // com dois na luta cada golpe tira 2,35% da vida: os 10% da vela pedem cinco
      for (let i = 0; i < 4; i++) await golpeia(L, p, 40);
      await wait(4);
      check("dano forte juntado apaga uma vela e abre brecha", L.velas === 7 && L.estado === EST.cansado && L.abertaAte > system.currentTick && L.e.getProperty("fendas:velas") === 7, `${L.velas}, estado ${L.estado}`);
      await golpeia(L, p, 40);
      check("outra não apaga na hora", L.velas === 7, `${L.velas}`);
      for (let i = 0; i < 6; i++) (await quieto(L), (L.velaEm = 0), reitorTeste.apaga(L));
      check("na fase 1 os golpes levam no máximo até cinco", L.velas === 5, `${L.velas}`);
      // ---- o canto ----
      await quieto(L);
      health(L.e)!.setCurrentValue(health(L.e)!.effectiveMax * 0.9);
      await wait(4);
      reitorTeste.canta(L);
      await wait(4);
      check("ele canta para reacender", !!L.canto && L.estado === EST.canta);
      const antesCanto = health(L.e)!.currentValue;
      await ate(() => !L.canto, REGRAS.canto + 40);
      check("cantando até o fim, uma vela volta e ele se refaz um pouco", L.velas === 6 && health(L.e)!.currentValue > antesCanto, `${L.velas}, ${antesCanto.toFixed(1)} -> ${health(L.e)!.currentValue.toFixed(1)}`);
      await quieto(L);
      registro.length = 0;
      reitorTeste.canta(L);
      await wait(4);
      let k = 0;
      for (; k < 8 && L.canto; k++) await golpeia(L, p, 30);
      check("o canto se interrompe a golpes", tem("canto:interrompido") && L.velas === 6 && L.estado === EST.cansado, `${k} golpes, velas ${L.velas}`);
      // ---- postura ----
      await quieto(L);
      L.velaEm = system.currentTick + 100000;
      Object.assign(getMarks(L.e), { stunUntil: system.currentTick + 40 });
      await wait(6);
      check("postura quebrada apaga uma vela", L.velas === 5 && L.estado === EST.cansado, `${L.velas}`);
      // ---- perguntas ----
      const pergunta = async (tipo: Resposta, responde: (o: Vector3) => void) => {
        await quieto(L);
        await wait(12);
        p.isSneaking = false;
        p.teleport({ x: c.x, y: c.y, z: c.z - 3 });
        await wait(4);
        registro.length = 0;
        const o = { ...p.location };
        reitorTeste.pergunta(L, tipo, p);
        await wait(2);
        const aponta = L.estado === EST.aponta && !!L.pergunta;
        reitorTeste.pergunta(L, tipo, q);
        const so = registro.filter((x) => x[0] === "aviso:pergunta").length === 1 && L.pergunta?.alvo.id === p.id;
        responde(o);
        await ate(() => !L.pergunta, 80);
        await wait(4);
        p.isSneaking = false;
        return aponta && so;
      };
      const respostas: [Resposta, (o: Vector3) => void, (o: Vector3) => void][] = [
        ["parado", () => {}, (o) => system.runTimeout(() => p.teleport({ x: o.x + 2, y: o.y, z: o.z }), 26)],
        ["sair", (o) => p.teleport({ x: o.x + 4.5, y: o.y, z: o.z }), () => {}],
        ["agachar", () => (p.isSneaking = true), () => {}],
      ];
      for (const [tipo, certo, errado] of respostas) {
        const ok = await pergunta(tipo, certo);
        check(`pergunta ${tipo}: aponta, uma por vez`, ok);
        check(`pergunta ${tipo}: acertar abre brecha`, tem("resposta:certa") && L.estado === EST.cansado && L.abertaAte > system.currentTick, `estado ${L.estado}`);
        p.removeEffect("resistance");
        health(p)!.resetToMaxValue();
        await pergunta(tipo, errado);
        check(`pergunta ${tipo}: errar é cobrado`, tem("resposta:errada"));
      }
      // errar com quase nada de vida: dói e não mata (sem a proteção do teste)
      system.clearRun(vivos);
      p.removeEffect("resistance");
      health(p)!.setCurrentValue(2);
      await pergunta("sair", () => {});
      check("errar nunca mata", living(p) && health(p)!.currentValue >= 0.99, `${health(p)!.currentValue}`);
      // quem tem pouca vida e nenhuma armadura: Mago (16) e Feiticeiro (14)
      for (const [origem, max] of [["mago", 16], ["feiticeiro", 14]] as const) {
        setClass(p, origem);
        await wait(20);
        const h = () => health(p)!;
        check(`${origem}: ${max} de vida`, h().effectiveMax === max, `${h().effectiveMax}`);
        for (const de of [max, 6, 2, 1]) {
          p.removeEffect("resistance");
          await quieto(L);
          h().setCurrentValue(de);
          await wait(12);
          h().setCurrentValue(de);
          registro.length = 0;
          let levou = 0;
          const ouve = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === p.id && (levou += ev.damage)));
          p.teleport({ x: c.x, y: c.y, z: c.z - 3 });
          reitorTeste.pergunta(L, "agachar", p);
          p.isSneaking = false;
          await ate(() => !L.pergunta, 80);
          await wait(4);
          world.afterEvents.entityHurt.unsubscribe(ouve);
          check(`${origem} com ${de}: errar ${de > 1 ? "dói e " : ""}não mata`, tem("resposta:errada") && living(p) && h().currentValue >= 0.99 && (de > 1 ? levou > 0 : levou === 0), `${de} -> ${h().currentValue.toFixed(2)}, levou ${levou.toFixed(2)}`);
        }
      }
      setClass(p, "guerreiro");
      await wait(20);
      cura(gente);
      const vivos2 = system.runInterval(() => {
        for (const j of gente) if (living(j)) (health(j)!.resetToMaxValue(), j.addEffect("resistance", 100, { amplifier: 4, showParticles: false }));
      }, 5);
      try {
        // ---- as fases ----
        await quieto(L);
        const max = health(L.e)!.effectiveMax;
        health(L.e)!.setCurrentValue(max * 0.68);
        await wait(4);
        await golpeia(L, p, 500);
        check("um golpe enorme para na virada da fase", L.fase === 2 && health(L.e)!.currentValue >= max * 0.65, `fase ${L.fase}, ${(health(L.e)!.currentValue / max).toFixed(2)}`);
        check("fase 2: metade das velas", L.velas === 4 && L.e.getProperty("fendas:fase") === 2 && L.e.getProperty("fendas:velas") === 4);
        await wait(50);
        await quieto(L);
        health(L.e)!.setCurrentValue(max * 0.32);
        await wait(4);
        await golpeia(L, p, 500);
        await wait(4);
        check("fase 3: todas apagadas", L.fase === 3 && L.velas === 0 && L.e.getProperty("fendas:velas") === 0 && health(L.e)!.currentValue >= max * 0.29, `fase ${L.fase}, velas ${L.velas}`);
        check("na fase 3 não há vela para apagar", !reitorTeste.apaga(L));
        // ---- todos saem ----
        for (const j of gente) (j.setGameMode(GameMode.Creative), j.teleport({ x: c.x, y: c.y + 1, z: c.z - 45 }));
        await ate(() => !luta(), REGRAS.abandono + 100);
        check("sem ninguém na sala a luta se desfaz", !luta() && chefes().length === 0 && !nevoaTeste.arenas.has(L.id), `${chefes().length}`);
        for (const [i, j] of gente.entries()) (j.teleport({ x: c.x + i * 2, y: c.y, z: c.z - 2 }), j.setGameMode(GameMode.Survival));
        await wait(20);
        L = (await comeca(p))!;
        check("tentar de novo é na hora, com vida cheia e do começo", !!L && health(L.e)!.currentValue >= health(L.e)!.effectiveMax - 0.01 && L.fase === 1 && L.velas === 8);
        // ---- 3 minutos sem dano ----
        reitorTeste.pausa = true;
        L.ultimoDano = system.currentTick - REGRAS.parada;
        await wait(4);
        check("três minutos sem ninguém se ferir desfazem a luta", !luta() && chefes().length === 0);
        // ---- reinício ----
        L = (await comeca(p))!;
        reitorTeste.esquece();
        reitorTeste.varre();
        nevoaTeste.arenas.delete(L.id);
        await wait(4);
        reitorTeste.cuida();
        await wait(4);
        check("depois de um reinício nada sobra e ele volta a sentar", chefes().length === 0 && sentados().length === 1 && velas().length === 1, `${chefes().length}/${sentados().length}`);
        // ---- vitória ----
        for (const j of gente) j.getComponent("minecraft:inventory")!.container!.clearAll();
        L = (await comeca(p))!;
        reitorTeste.pausa = true;
        await ate(() => system.currentTick > L.intocavelAte, 120);
        const fases = new Set<number>();
        let n = 0;
        for (; n < 220 && L.caiu === undefined && luta(); n++) {
          cura(gente);
          await golpeia(L, p, 24);
          fases.add(L.fase);
        }
        check("cai a golpes comuns, passando pelas três fases", L.caiu !== undefined && [1, 2, 3].every((f) => fases.has(f)), `${n} golpes, fases ${[...fases].join()}, vida ${L.e.isValid ? health(L.e)!.currentValue.toFixed(1) : "-"}`);
        await wait(4);
        check("morre com uma vela para o clipe apagar", L.velas >= 1 && (L.e.getProperty("fendas:velas") as number) >= 1, `${L.velas}`);
        check("morre sem levar mais golpe", L.e.isValid && L.e.getProperty("fendas:estado") === EST.morre && (await golpeia(L, p, 100)) === 0);
        await wait(REGRAS.morre + 10);
        check("nada sobra", !luta() && chefes().length === 0 && !nevoaTeste.arenas.has(L.id), `${chefes().length}`);
        check("uma cera por pessoa, e penas", gente.every((j) => countItem(j, CERA) === 1 && countItem(j, "fendas:pena_celeste") >= 14), gente.map((j) => `${countItem(j, CERA)}/${countItem(j, "fendas:pena_celeste")}`).join(" "));
        const certos = porDestino("chefe_reitor");
        check("cada um ganha o que é dele", certos.length === 3 && gente.every((j) => certos.some((id) => temConquista(j, id))), gente.map((j) => certos.filter((id) => temConquista(j, id)).length).join("/"));
        reitorTeste.pausa = false;
        reitorTeste.sitios.includes(s) && reitorTeste.cuida();
        await wait(4);
        check("vencido, o trono fica vazio e a vela fria", sentados().length === 0 && velas()[0]?.getProperty("fendas:acesa") === 0);
        tocaVela(p, velas()[0]);
        await wait(4);
        check("a vela fria não acorda nada", !luta() && chefes().length === 0);
        check("ninguém da Academia se feriu", aluno.isValid && (health(aluno)?.currentValue ?? 0) >= vidaAluno && distXZ(aluno.location, c) > 13.5);
      } finally {
        system.clearRun(vivos2);
      }
      // ---- os guardas da ala voltam, agora que há quem more no fundo ----
      for (const [i, j] of gente.entries()) j.teleport({ x: c.x + 40 + i, y: c.y, z: c.z });
      await wait(10);
      // uma academia de mentira cuja ala cai em cima do salão de teste
      const centro = { x: c.x + 42.5, y: c.y - 19, z: c.z - 19.5 };
      const ac = { key: `${Math.round(centro.x)}_${Math.round(centro.z)}`, center: centro };
      const guardas = () => dim.getEntities({ tags: ["acad:" + ac.key, TAG_GUARDA] });
      const vence = () => [...postosVazios.keys()].filter((k) => k.startsWith(ac.key)).forEach((k) => postosVazios.set(k, system.currentTick - REGRAS_GUARDA.volta));
      check("guarda derrubado não volta na hora", renasceGuardas(dim, ac) === 0 && guardas().length === 0);
      vence();
      alaEmLuta.add(ac.key);
      check("com o chefe acordado ninguém volta", renasceGuardas(dim, ac) === 0);
      alaEmLuta.delete(ac.key);
      const n1 = renasceGuardas(dim, ac);
      await wait(2);
      check("passado o tempo, os cinco postos se enchem", n1 === 5 && guardas().length === 5, `${n1}/${guardas().length}`);
      vence();
      check("posto ocupado não ganha outro", renasceGuardas(dim, ac) === 0);
      for (const g of guardas()) g.remove();
      aluno.remove();
    } finally {
      system.clearRun(vivos);
    }
  });
  CONQUISTA.ligada = chave;
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simreitor") void run();
});
