/** Criador de personagem: a lógica por trás da janela (boneco não responde formulário). scriptevent fendas:simcriador */
import { EntityDamageCause, EquipmentSlot, InputPermissionCategory, Player, system, world } from "@minecraft/server";
import { getRT } from "../combat/state";
import { camOcupada } from "../core/camera";
import { getData } from "../core/data";
import { log, health, now } from "../core/util";
import { RACE_BY_ID } from "../races/defs";
import { kitArmaduras, semDesenho } from "../realm/armaduras";
import { temCabelo } from "../realm/cabelos";
import { CORES, CORTES } from "../realm/cabelos_dados";
import { temCorpo } from "../realm/corpos";
import { ALTURAS, PORTES, POVOS_CORPO } from "../realm/corpos_dados";
import { Sessao, abre, avisaCorpo, clica, comandoCorpo, criador, criadorTeste, encerra, etapas, solta, tela } from "../ui/criador";
import { applyRace } from "../ui/menu";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("criador", "herdeiro", 6100, async (T) => {
    const { check, p, dim } = T;
    const d = getData(p);
    const prop = (k: string) => p.getProperty(`fendas:${k}`) as number;
    const corpo = () => getData(p).corpoFendas; // função: o TS acha que continua undefined
    const anda = () => p.inputPermissions.isPermissionCategoryEnabled(InputPermissionCategory.Movement);
    const bolsa = () => {
      const inv = p.getComponent("minecraft:inventory")!.container!;
      const eq = p.getComponent("minecraft:equippable")!;
      const itens = Array.from({ length: inv.size }, (_, i) => inv.getItem(i)).map((i) => (i ? `${i.typeId}x${i.amount}` : ""));
      return [...itens, ...[EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet].map((s) => eq.getEquipment(s)?.typeId ?? "")].join();
    };
    const armadura = () => ["elmo", "peito", "calca", "bota"].map((q) => prop(`arm_${q}`)).join("/");
    d.cls = "";
    d.corpoFendas = undefined;
    d.cabelo = undefined;
    getRT(p).lastCombat = -9999;
    await T.poe(T.eu, 0, 0);
    kitArmaduras(p, "rei_sitiado", "m");
    d.corte = "m"; // o desenho não muda quando o teste troca o tipo
    await wait(6);
    const vestida = armadura(), antes = bolsa();
    check("armadura desenhada antes", vestida !== "0/0/0/0", vestida);

    const novo = (primeira = false) => {
      getRT(p).lastCombat = -9999;
      const s = abre(p, primeira);
      if (typeof s === "string") throw new Error(`não abriu: ${s}`);
      return s;
    };
    const ids = (s: Sessao) => tela(s).botoes.map((b) => b.id);
    /** clica um botão que a janela mostra de verdade */
    const toca = async (s: Sessao, id: string) => {
      if (!ids(s).includes(id)) check(`botão ${id} existe em ${s.etapa}`, false, ids(s).join(" "));
      const r = clica(s, id);
      await wait(2); // a propriedade só muda no tick seguinte
      return r;
    };
    const devolvido = async (caso: string) => {
      await wait(8);
      check(`${caso}: sessão, câmera, movimento e armadura de volta`, !criadorTeste.sessoes.has(p.id) && !camOcupada.has(p.id) && !semDesenho.has(p.id) && anda() && armadura() === vestida, `${anda()} ${armadura()}`);
    };

    // ---- primeira criação ----
    let s = novo(true);
    await wait(8);
    check("primeira: parado e sem o desenho da armadura", !anda() && armadura() === "0/0/0/0", armadura());
    const hp = health(p)!.currentValue;
    p.applyDamage(5, { cause: EntityDamageCause.entityAttack });
    await wait(2);
    check("primeira: protegido", health(p)!.currentValue >= hp && criadorTeste.sessoes.has(p.id));
    check("todas as etapas têm sortear e voltar", ids(s).includes("sortear") && ids(s).includes("voltar"));
    check("voltar na primeira etapa leva ao povo", (await toca(s, "voltar")) === "povo");
    await devolvido("voltar");

    s = novo(true);
    await toca(s, "fendas");
    check("Fendas: a marca começa em nenhuma", corpo()?.tatuagem === 0 && prop("face") < 64, String(prop("face")));
    check("Fendas: corpo ligado", prop("corpo") > 0, String(prop("corpo")));
    const inicio = prop("corpo");
    await toca(s, "tipo");
    check("corpo: troca de tipo chega à propriedade", d.corpo === "f" && prop("corpo") === inicio + PORTES.length, `${inicio} ${prop("corpo")}`);
    for (let a = 0; a < ALTURAS.length; a++) {
      for (let k = 0; k < PORTES.length; k++) {
        await toca(s, "porte");
        const c = d.corpoFendas!;
        check(`corpo: porte ${c.porte} altura ${c.altura}`, prop("corpo") === 1 + PORTES.length + c.porte + 2 * PORTES.length * c.altura, String(prop("corpo")));
      }
      await toca(s, "altura");
    }
    for (const etapa of ["pele", "rosto", "olhos", "marca"] as const) {
      await toca(s, "continuar");
      const P = POVOS_CORPO[d.race];
      const n = { pele: P.peles, rosto: P.rostos, olhos: P.olhos, marca: P.tatuagens }[etapa].length;
      let ruins = "";
      for (let i = 0; i < n; i++) {
        await toca(s, `${etapa === "marca" ? "tatuagem" : etapa}:${i}`);
        const c = d.corpoFendas!;
        if (prop("pele") !== (P.n - 1) * 8 + c.pele || prop("face") !== c.rosto + 8 * c.olhos + 64 * c.tatuagem) ruins += ` ${i}`;
      }
      check(`${etapa}: ${n} opções chegam às propriedades`, s.etapa === etapa && !ruins, ruins);
      await toca(s, "sortear");
    }
    await toca(s, "continuar");
    for (const c of CORTES) {
      await toca(s, `corte:${c.id}`);
      if (prop("cabelo") !== c.n) check(`corte ${c.id}`, false, String(prop("cabelo")));
    }
    check("cabelo: o último corte ficou", prop("cabelo") === CORTES[CORTES.length - 1].n);
    await toca(s, "continuar");
    for (const c of CORES) {
      await toca(s, `cor:${c.id}`);
      if (prop("cabelo_cor") !== c.n) check(`cor ${c.id}`, false, String(prop("cabelo_cor")));
    }
    check("cor: a última ficou", prop("cabelo_cor") === CORES[CORES.length - 1].n);
    await toca(s, "continuar");
    check("revisão", s.etapa === "revisao" && ids(s).includes("pronto"));
    await toca(s, "sortear");
    await toca(s, "voltar");
    check("voltar da revisão vai à etapa anterior", s.etapa === etapas(p)[etapas(p).length - 2], s.etapa);
    await toca(s, "continuar");
    check("pronto termina", (await toca(s, "pronto")) === "ok");
    await devolvido("pronto");

    // ---- cada povo, lido dos dados ----
    for (const povo of RACE_BY_ID.keys()) {
      d.race = povo;
      d.corpoFendas = undefined;
      s = novo();
      check(`${povo}: ${temCorpo(povo) ? "Fendas primeiro, e a skin" : "só a skin"}`, ids(s).filter((i) => i === "fendas" || i === "skin").join() === (temCorpo(povo) ? "fendas,skin" : "skin"), ids(s).join(" "));
      if (temCorpo(povo)) {
        await toca(s, "fendas");
        check(`${povo}: corpo aplicado`, prop("corpo") > 0 && Math.floor(prop("pele") / 8) === POVOS_CORPO[povo].n - 1, `${prop("corpo")}/${prop("pele")}`);
        await toca(s, "voltar");
      }
      await toca(s, "skin");
      check(`${povo}: skin continua disponível`, prop("corpo") === 0 && !d.corpoFendas);
      check(`${povo}: cabelo só em povo com cabelo`, etapas(p).includes("cabelo") === temCabelo(p), etapas(p).join(" "));
      encerra(p, "fechou");
    }
    await devolvido("fechar");

    // ---- saídas ----
    d.race = "herdeiro";
    s = novo();
    check("no Ferreiro a pessoa não fica presa", anda());
    p.applyDamage(2, { cause: EntityDamageCause.entityAttack });
    await devolvido("dano");
    getRT(p).lastCombat = -9999;
    // o formulário do boneco pode nunca responder: espera um pouco e encerra como faria o fim da janela
    await Promise.race([criador(p, true), wait(60)]);
    if (criadorTeste.sessoes.has(p.id)) (log("[simcriador] AVISO: a janela não respondeu ao boneco"), criadorTeste.encerra(p));
    await devolvido("erro");
    novo(true);
    p.teleport({ x: 0, y: 100, z: 0 }, { dimension: world.getDimension("nether") });
    await wait(40);
    check("dimensão: sessão encerrada", !criadorTeste.sessoes.has(p.id) && anda(), `sessão ${criadorTeste.sessoes.has(p.id)}, anda ${anda()}, em ${p.dimension.id}`);
    p.teleport(T.em(0, 0), { dimension: dim });
    await devolvido("dimensão");
    novo(true);
    criadorTeste.esquece(p); // como queda do servidor ou saída no meio
    check("saída: a marca de preso fica", !anda());
    solta(p);
    await devolvido("volta depois de sair");
    await wait(2);
    check("inventário e armadura vestida intactos", bolsa() === antes);
    novo(true);
    p.kill();
    await wait(5);
    check("morte: sessão encerrada", !criadorTeste.sessoes.has(p.id));
    await T.renasce(T.eu, 0, 0);
    kitArmaduras(p, "rei_sitiado", "m");
    d.corte = "m";
    await devolvido("morte");

    getRT(p).lastCombat = now();
    check("não abre em combate", typeof abre(p, true) === "string" && anda() && !semDesenho.has(p.id));

    // ---- troca de povo ----
    d.cls = "guerreiro";
    Object.assign(d, { race: "herdeiro", lvl: 9, provas: ["x"], poderesLivres: true });
    d.rep.herdeiro = 33;
    check("comando de corpo", comandoCorpo(p, "herdeiro", "f", "forte") && d.corpo === "f" && corpo()?.porte === 2);
    Object.assign(d.corpoFendas!, { pele: 3, rosto: 2, olhos: 2, tatuagem: 2 });
    applyRace(p, "shadar");
    await wait(2);
    const c = d.corpoFendas!;
    check("troca de povo: apaga provações e escolhas de rosto", !d.provas && !d.poderesLivres && !c.rosto && !c.olhos && !c.tatuagem && c.porte === 2, JSON.stringify(c));
    check("troca de povo: começa do zero", d.lvl === 1 && !d.rep.herdeiro && !d.cls && d.race === "shadar", `${d.lvl} ${d.cls}`);
    check("troca de povo: propriedades do povo novo", Math.floor(prop("pele") / 8) === POVOS_CORPO.shadar.n - 1 && prop("face") === 0, `${prop("pele")}`);

    // ---- aviso a quem já jogava ----
    d.corpoFendas = undefined;
    d.cls = "guerreiro"; // a troca de povo acima zerou a origem, e o aviso é só para quem já jogava
    p.setDynamicProperty("fendas:aviso_corpo", undefined);
    check("aviso de corpo: uma vez só", avisaCorpo(p) && !avisaCorpo(p) && !d.corpoFendas);
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcriador") void run();
});
