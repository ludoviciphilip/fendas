/** Técnicas das cordas. scriptevent fendas:simteccordas */
import { Entity, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { LookDuration, SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { semRequisito } from "../build/memory";
import { PREGO, cordasTeste } from "../classes/tiro_cordas";
import { emUso, tecTeste } from "../classes/tiro_util";
import { potencia } from "../classes/abilities";
import { getMarks, tryDodge } from "../combat/combat";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getRT, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, log, vidaExtra } from "../core/util";
import { freios } from "../magia/freios";
import { spawnMob } from "../realm/mobs";
import { simTecnicas, wait } from "./sim_tec_base";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

// o mesmo lugar da plataforma de sim_tec_base
const [X, Y, Z] = [TEST_ZONE_X + 1100, 220, TEST_ZONE_Z + 500];
const tag = "[simteccordas]";

simTecnicas("teccordas", 1100, ["revoo_curto", "prego_longo", "quatro_voltas", "sentinela_manivela"], async (b) => {
  const { p, check } = b;
  const s = p as unknown as SimulatedPlayer;
  const dim = p.dimension;
  const em = (x: number, z: number, y = 0): Vector3 => ({ x: X + 0.5 + x, y: Y + y, z: Z + 0.5 + z });
  const rel = (e: Entity) => `${(e.location.x - X - 0.5).toFixed(2)},${(e.location.y - Y).toFixed(2)},${(e.location.z - Z - 0.5).toFixed(2)}`;
  const andou = (e: Entity, q: Vector3) => Math.hypot(e.location.x - q.x, e.location.z - q.z);
  const blocos = (de: [number, number, number], ate: [number, number, number], id: string) => {
    for (let x = de[0]; x <= ate[0]; x++)
      for (let y = de[1]; y <= ate[1]; y++) for (let z = de[2]; z <= ate[2]; z++) dim.getBlock({ x: X + x, y: Y + y, z: Z + z })?.setType(id);
  };
  const limpa = async () => {
    emUso(p)?.encerra("teste");
    cordasTeste.largaTudo(p.id);
    if (lockTarget(p)) toggleLock(p);
    for (const e of dim.getEntities({ location: em(0, 0), maxDistance: 40 })) if (e.typeId !== "minecraft:player") e.remove();
    blocos([-12, 0, -12], [12, 4, 12], "minecraft:air");
    blocos([-12, -1, -12], [12, -1, 12], "minecraft:stone");
    await wait(4);
  };
  /** boneco com muita vida, parado em (x, z) a partir do meio da plataforma */
  const alvo = async (x: number, z: number, tipo = "sentinela") => {
    const e = spawnMob(dim, tipo, em(x, z), { tag: "fendas_teste", hpmul: 6 })!;
    e.addEffect("slowness", 20000, { amplifier: 10, showParticles: false });
    await wait(10);
    e.teleport(em(x, z));
    await wait(2);
    return e;
  };
  const vida = (e: Entity) => (e.getComponent("minecraft:health")?.currentValue ?? 0) * vidaExtra(e);
  const olha = (q: Vector3) => s.lookAtLocation(q, LookDuration.Continuous);
  const olhaPara = (e: Entity) => olha({ x: e.location.x, y: e.location.y + 1.1, z: e.location.z });
  /** arma na mão, lugar escolhido, mira no ponto, stamina cheia */
  const arma = async (item: string, x: number, z: number, mira?: Vector3) => {
    semRequisito.add(p.id);
    await b.poe(item);
    p.teleport(em(x, z));
    await wait(4);
    if (mira) olha(mira);
    p.getComponent("minecraft:health")?.resetToMaxValue();
    await wait(6);
  };
  const dano = (e: Entity, antes: number) => antes - vida(e);
  const perto = (v: number, quer: number) => Math.abs(v - quer) <= quer * 0.1;
  /**
   * O que a base do contrato vale neste boneco agora: um golpe de script de 20 mostra o que o personagem (atributos,
   * maestria, que cresce durante a sim) e a potência fazem com ele. Espera antes, para o jogo não engolir o golpe.
   */
  const contrato = async (m: Entity, base: number, tipo?: string) => {
    await wait(12);
    const antes = vida(m);
    dealDamage(m, 20, p, "magic", tipo);
    await wait(2);
    const quer = (base * potencia() * dano(m, antes)) / 20;
    log(tag, "referência", base, "vale", quer.toFixed(2), "fator", (quer / base).toFixed(3));
    return quer;
  };
  const usa = (id: string) => {
    tecTeste.fins.length = 0;
    b.usa(id);
  };

  // =============================== Recuo da Andorinha
  await limpa();
  let e = await alvo(0, 5);
  await arma("fendas:arco_curto", 0, 0, em(0, 5, 1.1));
  let v = vida(e);
  let de = { ...p.location };
  let t0 = system.currentTick;
  usa("revoo_curto");
  await wait(28);
  check("revoo: salta uns 4 blocos para trás", andou(p, de) >= 3 && andou(p, de) <= 4.8 && p.location.z < de.z, `${andou(p, de).toFixed(2)} ${rel(p)}`);
  let d = dano(e, v);
  let quer = await contrato(e, 14);
  check("revoo: três flechas somam o dano do contrato em um alvo", perto(d, quer), `${d.toFixed(2)} (contrato ${quer.toFixed(2)})`);

  // de longe as flechas chegam depois de a técnica acabar
  for (const longe of [14, 20]) {
    await limpa();
    e = await alvo(0, 11);
    await arma("fendas:arco_curto", 0, 11 - longe, em(0, 11, 1.1));
    v = vida(e);
    usa("revoo_curto");
    await wait(40);
    d = dano(e, v);
    quer = await contrato(e, 14);
    check(`revoo: a ${longe} blocos o dano também chega`, perto(d, quer), `${d.toFixed(2)} (contrato ${quer.toFixed(2)})`);
  }

  await limpa();
  e = await alvo(0, 5);
  blocos([-3, 0, -2], [3, 3, -2], "minecraft:stone");
  await arma("fendas:arco_curto", 0, 0, em(0, 5, 1.1));
  v = vida(e);
  de = { ...p.location };
  usa("revoo_curto");
  await wait(28);
  check("revoo: parede atrás encurta o salto", andou(p, de) <= 1.3 && p.location.z - Z > -0.8, `${andou(p, de).toFixed(2)} ${rel(p)}`);
  check("revoo: com parede atrás ainda atira", dano(e, v) > 10, dano(e, v).toFixed(2));

  for (const [nome, id] of [["buraco", "minecraft:air"], ["lava", "minecraft:lava"]]) {
    await limpa();
    e = await alvo(0, 5);
    blocos([-3, -1, -6], [3, -1, -3], id);
    await arma("fendas:arco_curto", 0, 0, em(0, 5, 1.1));
    de = { ...p.location };
    usa("revoo_curto");
    await wait(28);
    check(`revoo: não salta para dentro de ${nome}`, p.location.z - Z > -2.4 && p.location.y >= Y - 0.2, `${andou(p, de).toFixed(2)} ${rel(p)}`);
  }

  await limpa();
  e = await alvo(0, 5);
  blocos([-2, 0, -1], [2, 3, -1], "minecraft:stone");
  await arma("fendas:arco_curto", 0, 0, em(0, 5, 1.1));
  v = vida(e);
  de = { ...p.location };
  usa("revoo_curto");
  await wait(28);
  check("revoo: sem espaço, só atira", andou(p, de) < 0.3 && dano(e, v) > 10, `${andou(p, de).toFixed(2)} dano ${dano(e, v).toFixed(2)}`);

  // parede na diagonal: faixa de dois blocos entre o jogador e o alvo
  const diagonal = () => {
    for (let x = -4; x <= 8; x++) for (let z = -8; z <= 6; z++) if (x + z === -2 || x + z === -1) blocos([x, 0, z], [x, 3, z], "minecraft:stone");
  };
  await limpa();
  e = await alvo(2, 2);
  diagonal();
  await arma("fendas:arco_curto", -3, -3, em(2, 2, 1.1));
  v = vida(e);
  usa("revoo_curto");
  await wait(28);
  check("revoo: parede na diagonal barra", dano(e, v) === 0, dano(e, v).toFixed(2));

  // aliado na frente e o chefe
  await limpa();
  e = await alvo(0, 5);
  const morador = dim.spawnEntity("minecraft:villager_v2", em(0, 3));
  morador.addTag("fendas_teste");
  morador.addEffect("slowness", 20000, { amplifier: 10, showParticles: false });
  await wait(6);
  morador.teleport(em(0, 3));
  await arma("fendas:arco_curto", 0, 0, em(0, 5, 1.1));
  let vm = vida(morador);
  usa("revoo_curto");
  await wait(28);
  check("revoo: aliado na frente não apanha", vida(morador) >= vm, `${vm} -> ${vida(morador)}`);

  await limpa();
  e = await alvo(0, 5, "guardiao_gelo");
  await arma("fendas:arco_curto", 0, 0, em(0, 5, 1.3));
  v = vida(e);
  usa("revoo_curto");
  await wait(28);
  check("revoo: chefe recebe o dano", dano(e, v) > 0, dano(e, v).toFixed(2));

  // =============================== Prego do Mundo
  await limpa();
  e = await alvo(0, -2);
  await arma("fendas:arco_longo", 0, -9, em(0, -2, 1.1));
  v = vida(e);
  let onde = { ...e.location };
  t0 = system.currentTick;
  usa("prego_longo");
  await wait(18);
  check("prego: firma a mira antes de soltar", dano(e, v) === 0, dano(e, v).toFixed(2));
  await wait(12);
  check("prego: sem parede, não prega", !cordasTeste.pregados.has(e.id), rel(e));
  d = dano(e, v);
  quer = await contrato(e, 22);
  check("prego: sem parede, dano do contrato", perto(d, quer), `${d.toFixed(2)} (contrato ${quer.toFixed(2)})`);

  await limpa();
  e = await alvo(0, -2);
  blocos([-3, 0, 2], [3, 3, 2], "minecraft:stone");
  await arma("fendas:arco_longo", 0, -9, em(0, -2, 1.1));
  v = vida(e);
  onde = { ...e.location };
  usa("prego_longo");
  await wait(32);
  d = dano(e, v);
  check("prego: leva até a parede sem entrar nela", cordasTeste.pregados.has(e.id) && e.location.z - Z < 2 - 0.2 && e.location.z - Z > 0.9 && andou(e, onde) <= 6.1, `${rel(e)} andou ${andou(e, onde).toFixed(2)}`);
  onde = { ...e.location };
  e.teleport(em(2, -2));
  await wait(3);
  check("prego: preso não sai do lugar", andou(e, onde) < 0.2 && !!freios.distraido?.(e), rel(e));
  const vp = p.getComponent("minecraft:health")!.currentValue;
  p.applyDamage(6, { cause: "entityAttack" as any, damagingEntity: e });
  check("prego: preso não fere", p.getComponent("minecraft:health")!.currentValue >= vp, `${vp} -> ${p.getComponent("minecraft:health")!.currentValue}`);
  await wait(PREGO.preso);
  check("prego: solta sozinho", !cordasTeste.pregados.has(e.id) && !freios.distraido?.(e), `${cordasTeste.pregados.size}`);
  quer = await contrato(e, 22 * PREGO.parede);
  check("prego: bater na parede fere 30% a mais", perto(d, quer), `${d.toFixed(2)} (contrato ${quer.toFixed(2)})`);

  // já encostado na parede
  await limpa();
  e = await alvo(0, 1.2);
  blocos([-3, 0, 2], [3, 3, 2], "minecraft:stone");
  await arma("fendas:arco_longo", 0, -6, em(0, 1.2, 1.1));
  onde = { ...e.location };
  usa("prego_longo");
  await wait(32);
  check("prego: quem já está na parede fica onde está", cordasTeste.pregados.has(e.id) && andou(e, onde) < 0.6 && e.location.z - Z < 1.75, `${rel(e)}`);
  // a luta acaba: quem atirou sai
  cordasTeste.largaTudo(p.id);
  check("prego: a saída de quem atirou solta o preso", !cordasTeste.pregados.size && !freios.distraido?.(e));

  // perigoso: 1,2 s
  await limpa();
  e = await alvo(0, -2, "urso_musgo");
  blocos([-3, 0, 2], [3, 3, 2], "minecraft:stone");
  await arma("fendas:arco_longo", 0, -9, em(0, -2, 1.1));
  usa("prego_longo");
  await wait(32);
  const preso = cordasTeste.pregados.has(e.id);
  await wait(PREGO.perigoso);
  check("prego: o perigoso fica preso só 1,2 s", preso && !cordasTeste.pregados.has(e.id), `${preso}`);

  await limpa();
  e = await alvo(0, -2, "guardiao_gelo");
  blocos([-3, 0, 2], [3, 3, 2], "minecraft:stone");
  await arma("fendas:arco_longo", 0, -9, em(0, -2, 1.3));
  v = vida(e);
  onde = { ...e.location };
  usa("prego_longo");
  await wait(32);
  check("prego: chefe recebe o dano e não é arrastado nem pregado", dano(e, v) > 15 && !cordasTeste.pregados.has(e.id) && andou(e, onde) < 0.8, `dano ${dano(e, v).toFixed(2)} andou ${andou(e, onde).toFixed(2)} postura quebrada ${getMarks(e).stunUntil > system.currentTick}`);

  await limpa();
  e = await alvo(2, 2);
  diagonal();
  await arma("fendas:arco_longo", -3, -3, em(2, 2, 1.1));
  v = vida(e);
  usa("prego_longo");
  await wait(34);
  check("prego: parede na diagonal barra", dano(e, v) === 0, dano(e, v).toFixed(2));

  // esquiva no preparo: sai de graça, nada acontece
  await limpa();
  e = await alvo(0, -2);
  await arma("fendas:arco_longo", 0, -9, em(0, -2, 1.1));
  v = vida(e);
  usa("prego_longo");
  await wait(6);
  tryDodge(p);
  await wait(30);
  check("prego: esquiva cancela o preparo de graça", !emUso(p) && tecTeste.fins.includes("prego_longo:esquiva") && dano(e, v) === 0 && !getRT(p).cd.has("prego_longo"), `${tecTeste.fins.join()} st ${getRT(p).st.toFixed(0)}/${maxSt(getData(p))}`);

  // =============================== Quatro Voltas
  await limpa();
  const fila: Entity[] = [];
  for (const [x, z] of [[0, -3], [4, -1], [1, 3], [-4, 2], [-5, -3]]) fila.push(await alvo(x, z));
  await arma("fendas:arco_roldanas", 0, -9, em(0, -3, 1.1));
  let vs = fila.map(vida);
  t0 = system.currentTick;
  usa("quatro_voltas");
  await wait(40);
  const ds = fila.map((x, i) => vs[i] - vida(x));
  const ord = [...ds].sort((a, c) => c - a);
  quer = await contrato(fila[ds.indexOf(ord[4])], 20);
  check("voltas: quatro alvos, 15% a menos por salto", [0, 1, 2, 3].every((i) => perto(ord[i], quer * 0.85 ** i)) && ord[4] === 0, ds.map((x) => x.toFixed(2)).join(" "));

  await limpa();
  e = await alvo(0, -3);
  await arma("fendas:arco_roldanas", 0, -9, em(0, -3, 1.1));
  v = vida(e);
  usa("quatro_voltas");
  await wait(40);
  d = dano(e, v);
  quer = await contrato(e, 20);
  check("voltas: sozinho acerta uma vez", perto(d, quer), `${d.toFixed(2)} (contrato ${quer.toFixed(2)})`);

  await limpa();
  e = await alvo(2, 2);
  diagonal();
  await arma("fendas:arco_roldanas", -3, -3, em(2, 2, 1.1));
  v = vida(e);
  usa("quatro_voltas");
  await wait(40);
  check("voltas: parede na diagonal barra", dano(e, v) === 0, dano(e, v).toFixed(2));

  // salto barrado por parede: o segundo está atrás dela
  await limpa();
  e = await alvo(0, -3);
  const atras = await alvo(0, 3);
  blocos([-12, 0, 0], [12, 3, 0], "minecraft:stone");
  await arma("fendas:arco_roldanas", 0, -9, em(0, -3, 1.1));
  v = vida(e);
  let va = vida(atras);
  usa("quatro_voltas");
  await wait(40);
  check("voltas: o salto exige visada livre", dano(e, v) > 0 && vida(atras) >= va, `${dano(e, v).toFixed(2)} atrás ${va - vida(atras)}`);

  await limpa();
  e = await alvo(0, -3);
  const amigo = spawnSimulatedPlayer({ dimension: dim, ...em(2.5, -2) }, "Amigo" + (system.currentTick % 1000), GameMode.Survival);
  const am = amigo as unknown as Player;
  const vil = dim.spawnEntity("minecraft:villager_v2", em(-2.5, -2));
  vil.addTag("fendas_teste");
  await wait(10);
  await arma("fendas:arco_roldanas", 0, -9, em(0, -3, 1.1));
  const va2 = am.getComponent("minecraft:health")!.currentValue;
  vm = vida(vil);
  usa("quatro_voltas");
  await wait(40);
  check("voltas: não salta em aliado nem em morador", am.getComponent("minecraft:health")!.currentValue >= va2 && vida(vil) >= vm, `${am.getComponent("minecraft:health")!.currentValue}/${va2} ${vida(vil)}/${vm}`);
  amigo.disconnect();

  await limpa();
  e = await alvo(0, -3, "guardiao_gelo");
  await arma("fendas:arco_roldanas", 0, -9, em(0, -3, 1.3));
  v = vida(e);
  onde = { ...e.location };
  usa("quatro_voltas");
  await wait(40);
  check("voltas: chefe recebe o dano sem ser arrastado", dano(e, v) > 12 && andou(e, onde) < 0.8, `${dano(e, v).toFixed(2)} andou ${andou(e, onde).toFixed(2)}`);

  // =============================== Vigia de Corda
  const vigiaDe = () => cordasTeste.vigias.get(p.id);
  const vigiasNoMundo = () => dim.getEntities({ type: "fendas:vfx_tc_vigia", location: em(0, 0), maxDistance: 40 }).length;
  await limpa();
  e = await alvo(0, -2);
  await arma("fendas:besta_manivela", 0, -8, em(0, -2, 1.1));
  v = vida(e);
  t0 = system.currentTick;
  usa("sentinela_manivela");
  await wait(12);
  check("vigia: o tripé aparece no chão, fora de bloco", !!vigiaDe() && vigiasNoMundo() === 1, `${vigiaDe() ? rel(vigiaDe()!.e) : "sem"}`);
  await wait(130);
  check("vigia: some no fim do tempo", !vigiaDe() && vigiasNoMundo() === 0, `${cordasTeste.vigias.size}/${vigiasNoMundo()}`);
  d = dano(e, v);
  quer = await contrato(e, 18, "distancia");
  check("vigia: o dano de uma vigia inteira em um alvo", perto(d, quer), `${d.toFixed(2)} (contrato ${quer.toFixed(2)})`);

  await limpa();
  e = await alvo(0, -2);
  const longe = await alvo(4, 2);
  await arma("fendas:besta_manivela", 0, -8, em(4, 2, 1.1));
  toggleLock(p);
  await wait(3);
  v = vida(e);
  let vl = vida(longe);
  usa("sentinela_manivela");
  await wait(60);
  check("vigia: atira no travado, não no mais perto", lockTarget(p)?.id === longe.id && vida(longe) < vl && vida(e) >= v, `trava ${lockTarget(p)?.id === longe.id} travado ${(vl - vida(longe)).toFixed(1)} perto ${(v - vida(e)).toFixed(1)}`);
  // segunda vigia: troca a primeira
  getRT(p).cd.clear();
  getRT(p).st = maxSt(getData(p));
  getRT(p).livreEm = 0;
  const primeira = vigiaDe()?.e.id;
  usa("sentinela_manivela");
  await wait(14);
  check("vigia: uma por jogador", vigiasNoMundo() === 1 && vigiaDe()?.e.id !== primeira, `${vigiasNoMundo()}`);
  cordasTeste.largaTudo(p.id);
  check("vigia: a saída do dono desmonta", vigiasNoMundo() === 0 && !cordasTeste.vigias.size, `${vigiasNoMundo()}`);

  await limpa();
  e = await alvo(2, 2);
  diagonal();
  await arma("fendas:besta_manivela", -3, -3, em(2, 2, 1.1));
  v = vida(e);
  usa("sentinela_manivela");
  await wait(60);
  check("vigia: parede na diagonal barra", !!vigiaDe() && dano(e, v) === 0, `${dano(e, v).toFixed(2)} vigia em ${vigiaDe() ? rel(vigiaDe()!.e) : "?"}`);

  await limpa();
  e = await alvo(0, -2);
  const vil2 = dim.spawnEntity("minecraft:villager_v2", em(2, -5));
  vil2.addTag("fendas_teste");
  await wait(6);
  await arma("fendas:besta_manivela", 0, -8, em(0, -2, 1.1));
  vm = vida(vil2);
  usa("sentinela_manivela");
  await wait(60);
  check("vigia: não atira em morador", vida(vil2) >= vm && !!vigiaDe(), `${vm} -> ${vida(vil2)}`);

  await limpa();
  e = await alvo(0, -2, "guardiao_gelo");
  await arma("fendas:besta_manivela", 0, -8, em(0, -2, 1.3));
  // o guardião bate durante a vigia inteira: sem isto o jogador morre antes do caso da morte
  p.addEffect("resistance", 400, { amplifier: 4, showParticles: false });
  v = vida(e);
  onde = { ...e.location };
  usa("sentinela_manivela");
  await wait(150);
  check("vigia: chefe recebe o dano sem ser empurrado", dano(e, v) > 0 && andou(e, onde) < 0.8, `${dano(e, v).toFixed(2)} andou ${andou(e, onde).toFixed(2)}`);

  // morte do dono: vigia some e o preso solta
  await limpa();
  s.respawn(); // o guardião do caso anterior pode tê-lo derrubado; vivo, não faz nada
  await wait(5);
  e = await alvo(0, -2);
  await arma("fendas:besta_manivela", 0, -8, em(0, -2, 1.1));
  usa("sentinela_manivela");
  await wait(14);
  const havia = vigiasNoMundo();
  p.kill();
  await wait(10);
  check("vigia: a morte do dono desmonta", havia === 1 && vigiasNoMundo() === 0 && !cordasTeste.vigias.size && !emUso(p), `${havia} -> ${vigiasNoMundo()}`);
  s.respawn();
  await wait(20);
  await limpa();
  await wait(60);
  const sobrou = dim.getEntities({ location: em(0, 0), maxDistance: 40 }).filter((x) => x.typeId.startsWith("fendas:vfx_tc"));
  check("nada sobra na plataforma", !sobrou.length && !cordasTeste.pregados.size && !cordasTeste.vigias.size, sobrou.map((x) => x.typeId).join());
  semRequisito.delete(p.id);
});
