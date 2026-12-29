/** Vulto na esquiva (combat/vulto.ts). scriptevent fendas:simvulto (SÓ no mundo de teste) */
import { Entity, system } from "@minecraft/server";
import { toggleLock, lockTarget } from "../combat/lockon";
import { tryAirDash, tryDash, tryDodge, visualEsquiva } from "../combat/combat";
import { getRT, maxSt } from "../combat/state";
import { VULTO } from "../combat/vulto";
import { getData } from "../core/data";
import { enemiesNear, isTarget, log } from "../core/util";
import { encerraForma, transforma } from "../races/formas";
import { RACES } from "../races/defs";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("vulto", "shadar", 11900, async (T) => {
    const { check, p, C } = T;
    const dim = p.dimension;
    const vultos = () => dim.getEntities({ type: "fendas:vulto", location: C, maxDistance: 60 });
    const antes = { ...VULTO };
    const camAntes = p.getDynamicProperty("fendas:camMode");
    const camera = (m: "acao" | "vanilla") => p.setDynamicProperty("fendas:camMode", m);
    const pronto = async () => {
      await T.poe(T.eu, 0, 0);
      await wait(14); // os vultos anteriores e a corrida acabaram
      T.cura();
      Object.assign(getRT(p), { st: maxSt(getData(p)), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0, dashCdUntil: 0, airDashUsed: false });
    };
    try {
      camera("acao"); // o boneco não tem vetor de movimento: a esquiva dele é sempre para trás
      VULTO.ligado = true;
      VULTO.escondeNaFrente = true;

      // ---- um vulto, no ponto de partida, virado como o corpo, na cor do povo ----
      await pronto();
      const de = { ...p.location };
      const giro = p.getRotation().y;
      tryDodge(p);
      await wait(2);
      let v = vultos();
      check("esquiva cria um vulto", v.length === 1, String(v.length));
      if (v[0]) {
        const l = v[0].location;
        const longe = Math.hypot(l.x - de.x, l.y - de.y, l.z - de.z);
        check("no ponto de partida", longe < 0.3, longe.toFixed(2));
        check("virado como o corpo", Math.abs(((v[0].getRotation().y - giro + 540) % 360) - 180) < 5, `${v[0].getRotation().y.toFixed(0)} x ${giro.toFixed(0)}`);
        check("paleta do povo (Shadar)", v[0].getProperty("fendas:povo") === 2, String(v[0].getProperty("fendas:povo")));
      }
      await wait(10);
      check("some em até 12 ticks", vultos().length === 0, String(vultos().length));

      // ---- as seis paletas e quem não tem povo ----
      const povo = getData(p).race;
      const vistos: string[] = [];
      for (const [raca, n] of [...RACES.map((r) => [r.id, r.idx + 1] as [string, number]), ["", 0] as [string, number]]) {
        await pronto();
        getData(p).race = raca;
        tryDodge(p);
        await wait(2);
        vistos.push(`${raca || "sem povo"}=${vultos()[0]?.getProperty("fendas:povo")}/${n}`);
      }
      getData(p).race = povo;
      check("cada povo com a sua paleta", vistos.every((s) => s.split("=")[1].split("/")[0] === s.split("/")[1]), vistos.join(" "));

      // ---- três seguidas: nunca mais de 2 ----
      await pronto();
      let maximo = 0;
      const conta = system.runInterval(() => (maximo = Math.max(maximo, vultos().length)), 1);
      const nascidos = new Set<string>();
      for (let i = 0; i < 3; i++) {
        Object.assign(getRT(p), { st: maxSt(getData(p)), dodgeUntil: 0 });
        tryDodge(p);
        for (const e of vultos()) nascidos.add(e.id);
        await wait(2);
      }
      system.clearRun(conta);
      check("três esquivas: três vultos nascem", nascidos.size === 3, String(nascidos.size));
      check("três esquivas: nunca mais de 2 vivos", maximo === 2, String(maximo));
      await wait(12);
      check("todos somem", vultos().length === 0, String(vultos().length));

      // ---- não é alvo de nada ----
      await pronto();
      tryDodge(p);
      await wait(1);
      const alvo: Entity | undefined = vultos()[0];
      if (alvo) {
        await T.olha(alvo);
        const vivo = alvo.isValid;
        check("não é alvo de técnica nem busca de inimigo", !vivo || (!isTarget(alvo, p) && !enemiesNear(dim, alvo.location, 2, p).some((e) => e.id === alvo.id)));
        check("fora das buscas que excluem efeitos", !dim.getEntities({ location: C, maxDistance: 60, excludeFamilies: ["fendas_vfx"] }).some((e) => e.typeId === "fendas:vulto"));
      } else check("vulto para o teste de alvo", false);
      await pronto();
      tryDodge(p);
      await wait(1);
      const novo = vultos()[0];
      if (novo) await T.olha({ x: novo.location.x, y: novo.location.y + 1, z: novo.location.z });
      const vivo = !!novo?.isValid;
      toggleLock(p);
      check("a trava de mira não pega o vulto", vivo && lockTarget(p)?.typeId !== "fendas:vulto", `vivo ${vivo} alvo ${lockTarget(p)?.typeId}`);
      if (lockTarget(p)) toggleLock(p);

      // ---- transformado, invisível e sob véu ----
      await pronto();
      const virou = transforma(p, { id: "teste_vulto", nome: "Teste", visual: 1, dura: 200 });
      await wait(2);
      tryDodge(p);
      await wait(2);
      check("transformado não deixa vulto", virou && vultos().length === 0, `${virou} ${vultos().length}`);
      encerraForma(p, "vontade");
      await pronto();
      p.addEffect("invisibility", 100, { showParticles: false });
      await wait(2);
      tryDodge(p);
      await wait(2);
      check("invisível não deixa vulto", vultos().length === 0, String(vultos().length));
      p.removeEffect("invisibility");
      await pronto();
      p.addTag("fendas_veu");
      tryDodge(p);
      await wait(2);
      check("sob o véu não deixa vulto", vultos().length === 0, String(vultos().length));
      p.removeTag("fendas_veu");

      // ---- desligado; custo e janela iguais ----
      const medida = async (ligado: boolean) => {
        await pronto();
        VULTO.ligado = ligado;
        const r = getRT(p);
        const st = r.st;
        tryDodge(p);
        const m = { custo: st - r.st, janela: r.dodgeUntil - system.currentTick };
        await wait(2);
        return { ...m, vultos: vultos().length };
      };
      const sem = await medida(false);
      const com = await medida(true);
      check("desligado não cria", sem.vultos === 0 && com.vultos === 1, `${sem.vultos} ${com.vultos}`);
      check("custo e janela iguais com e sem", sem.custo > 0 && Math.abs(sem.custo - com.custo) < 0.01 && sem.janela === com.janela, `${JSON.stringify(sem)} ${JSON.stringify(com)}`);

      // ---- efeitos antigos da esquiva: só saem quando o vulto nasce de fato ----
      const marca = async (prepara: () => void, desfaz: () => void) => {
        await pronto();
        prepara();
        await wait(2);
        visualEsquiva.vulto = true; // sobra de outra esquiva não pode valer para esta
        tryDodge(p);
        const m = visualEsquiva.vulto;
        desfaz();
        return m;
      };
      const marcas = {
        normal: await marca(() => {}, () => {}),
        desligado: await marca(() => (VULTO.ligado = false), () => (VULTO.ligado = true)),
        invisivel: await marca(() => p.addEffect("invisibility", 100, { showParticles: false }), () => p.removeEffect("invisibility")),
        transformado: await marca(() => void transforma(p, { id: "teste_vulto", nome: "Teste", visual: 1, dura: 200 }), () => encerraForma(p, "vontade")),
        classica: await marca(() => camera("vanilla"), () => camera("acao")),
      };
      check("efeitos antigos só saem com vulto", marcas.normal && !marcas.desligado && !marcas.invisivel && !marcas.transformado && !marcas.classica, JSON.stringify(marcas));

      // ---- câmera clássica: para trás não nasce na frente da tela ----
      camera("vanilla");
      await pronto();
      tryDodge(p);
      await wait(2);
      check("clássica, para trás: sem vulto na frente", vultos().length === 0, String(vultos().length));
      VULTO.escondeNaFrente = false;
      await pronto();
      tryDodge(p);
      await wait(2);
      check("sem a regra, nasce na clássica também", vultos().length === 1, String(vultos().length));
      VULTO.escondeNaFrente = true;

      // ---- investidas (para a frente: nascem até na clássica) ----
      await pronto();
      tryDash(p);
      await wait(2);
      check("investida deixa um", vultos().length === 1, String(vultos().length));
      await pronto();
      p.teleport({ x: C.x, y: C.y + 4, z: C.z });
      await wait(2);
      tryAirDash(p);
      await wait(2);
      check("investida no ar deixa um", vultos().length === 1, String(vultos().length));

      // ---- trajetória real da esquiva, para a conta da 1ª pessoa (olho a 1,62; o render esconde com d3 <= 2,4) ----
      camera("acao");
      await pronto();
      const o = { ...p.location };
      const linha: string[] = [];
      tryDodge(p);
      let s8 = 0;
      for (let k = 1; k <= 9; k++) {
        await wait(1);
        const h = Math.hypot(p.location.x - o.x, p.location.z - o.z);
        const d3 = Math.hypot(h, p.location.y - o.y + 1.62);
        if (k === 8) s8 = h;
        linha.push(`t${k} s=${h.toFixed(2)} d3=${d3.toFixed(2)}`);
      }
      log("[simvulto] trajetória:", linha.join(" | "));
      check("a esquiva sai de perto do vulto", s8 > 1.5, s8.toFixed(2));
    } finally {
      Object.assign(VULTO, antes);
      p.setDynamicProperty("fendas:camMode", camAntes);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simvulto") void run();
});
