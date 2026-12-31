/** Técnicas da pólvora. scriptevent fendas:simtecpolvora */
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { LookDuration, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { semRequisito } from "../build/memory";
import { potencia } from "../classes/abilities";
import { POLVORA, polvoraTeste, preparando } from "../classes/tiro_polvora";
import { emUso, tecTeste } from "../classes/tiro_util";
import { TECNICAS_TIRO } from "../build/tecnicas_tiro";
import { getMarks, tryDodge } from "../combat/combat";
import { getRT, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { log, vidaEfetiva } from "../core/util";
import { spawnMob } from "../realm/mobs";
import { simTecnicas, wait } from "./sim_tec_base";

simTecnicas("tecpolvora", 1160, ["baioneta", "coice_chao", "tiro_quebra", "seis_nomes"], async ({ p, check, novo, poe, usa }) => {
  semRequisito.add(p.id);
  const dim = p.dimension;
  // o meio da plataforma, tirado de onde `poe` põe o jogador
  await poe("fendas:mosquete");
  const O = { x: p.location.x - 0.5, y: p.location.y, z: p.location.z + 9.5 };
  const em = (x: number, z: number, y = 0) => ({ x: O.x + 0.5 + x, y: O.y + y, z: O.z + z });
  const criados: Entity[] = [];
  const boneco = async (z: number, x = 0, chefe = false) => {
    const e = await novo(z, x);
    if (chefe) e.addTag("fendas_nomeado");
    criados.push(e);
    return e;
  };
  const limpa = async () => {
    for (const e of criados.splice(0))
      try {
        e.remove();
      } catch {}
    await wait(3);
  };
  const olha = (e: Entity) => (p as unknown as { lookAtLocation(q: unknown, d?: unknown): void }).lookAtLocation({ x: e.location.x, y: e.location.y + 1, z: e.location.z }, LookDuration.Continuous);
  const olhaEm = (x: number, z: number, y = 1.6) => (p as unknown as { lookAtLocation(q: unknown, d?: unknown): void }).lookAtLocation(em(x, z, y), LookDuration.Continuous);
  const vida = (e: Entity) => (e.isValid ? (vidaEfetiva(e)?.atual ?? 0) : 0);
  const vivo = (e: Entity) => (e.isValid ? (e.getComponent("minecraft:health")?.currentValue ?? 0) : 0);
  const longe = (a: { x: number; z: number }, b: { x: number; z: number }) => Math.hypot(a.x - b.x, a.z - b.z);
  const efeitosNoAr = () => dim.getEntities({ location: O, maxDistance: 40 }).filter((e) => e.typeId.startsWith("fendas:vfx_tp_")).length;

  /** usa e espera o fim; devolve os ticks */
  const roda = async (id: string) => {
    tecTeste.fins.length = 0;
    const t0 = system.currentTick;
    usa(id);
    for (let i = 0; i < 100 && (i < 2 || emUso(p)); i++) await wait(1);
    return system.currentTick - t0;
  };
  const prepara = async (arma: string, id: string) => {
    await poe(arma);
    olhaEm(0, 0);
    await wait(2);
    getRT(p).cd.delete(id);
  };
  const ARMA = (id: string) => TECNICAS_TIRO[id].arma;
  /** dano de uma vez num boneco parado, dentro de 10% do contrato */
  const mede = async (id: string, z: number, chefe = false) => {
    await prepara(ARMA(id), id);
    const e = await boneco(z, 0, chefe);
    olha(e);
    await wait(2);
    const v0 = vida(e);
    const onde = { ...e.location };
    const ticks = await roda(id);
    await wait(12);
    const dano = v0 - vida(e);
    const quer = TECNICAS_TIRO[id].base * potencia();
    check(`${id}${chefe ? " (chefe)" : ""}: acerta parado, dano ${dano.toFixed(1)} de ${quer.toFixed(1)}`, Math.abs(dano - quer) <= quer * 0.1 + 1, `${ticks} ticks, v ${v0} -> ${vida(e)}`);
    return { e, onde, ticks };
  };

  // ---------------- dano, parede, aliado, chefe ----------------
  const DIST: Record<string, number> = { baioneta: -4, coice_chao: -7.5, tiro_quebra: -1.5, seis_nomes: -3 };
  for (const id of Object.keys(DIST)) {
    await mede(id, DIST[id]);
    check(`${id}: não sobra efeito`, efeitosNoAr() === 0, `${efeitosNoAr()}`);
    await limpa();

    const c = await mede(id, DIST[id], true);
    check(`${id}: chefe não é lançado nem derrubado`, longe(c.e.location, c.onde) < 0.6 && Math.abs(c.e.location.y - c.onde.y) < 0.6 && system.currentTick >= getMarks(c.e).stunUntil, `andou ${longe(c.e.location, c.onde).toFixed(2)}`);
    await limpa();

    // parede na diagonal entre os dois
    for (let k = -4; k <= 4; k++)
      for (let y = 0; y <= 3; y++)
        for (const dx of [0, 1]) dim.getBlock(em(1 + k + dx, -8 - k, y))?.setType("minecraft:stone");
    await prepara(ARMA(id), id);
    const atras = await boneco(-6.5, 3);
    olha(atras);
    await wait(2);
    const v1 = vida(atras);
    await roda(id);
    await wait(10);
    check(`${id}: parede na diagonal barra`, vida(atras) >= v1, `${v1} -> ${vida(atras)}, fim em ${(p.location.x - O.x).toFixed(1)},${(p.location.z - O.z).toFixed(1)}`);
    for (let k = -4; k <= 4; k++)
      for (let y = 0; y <= 3; y++) for (const dx of [0, 1]) dim.getBlock(em(1 + k + dx, -8 - k, y))?.setType("minecraft:air");
    await limpa();

    // aliado no caminho
    const s = spawnSimulatedPlayer({ dimension: dim, ...em(0, DIST[id]) }, "Amigo" + (system.currentTick % 1000), GameMode.Survival);
    const amigo = s as unknown as Player;
    await wait(10);
    await prepara(ARMA(id), id);
    amigo.teleport(em(0, DIST[id]));
    olha(amigo);
    await wait(2);
    const va = vivo(amigo);
    await roda(id);
    await wait(10);
    check(`${id}: aliado não apanha`, vivo(amigo) >= va, `${va} -> ${vivo(amigo)}`);
    (amigo as unknown as { disconnect(): void }).disconnect();
    await wait(5);
  }

  // ---------------- Baioneta ----------------
  await prepara("fendas:mosquete", "baioneta");
  olhaEm(0, 0);
  const z0 = p.location.z;
  await roda("baioneta");
  check("baioneta: investe até uns 6 blocos no vazio", p.location.z - z0 > 3 && p.location.z - z0 <= 7.2, `andou ${(p.location.z - z0).toFixed(1)}`);
  // parede no caminho
  for (let x = -2; x <= 2; x++) for (let y = 0; y <= 2; y++) dim.getBlock(em(x, -6.5, y))?.setType("minecraft:stone");
  await prepara("fendas:mosquete", "baioneta");
  await roda("baioneta");
  check("baioneta: para na parede", p.location.z < em(0, -6.5).z - 0.5, `z ${(p.location.z - O.z).toFixed(2)}`);
  for (let x = -2; x <= 2; x++) for (let y = 0; y <= 2; y++) dim.getBlock(em(x, -6.5, y))?.setType("minecraft:air");
  // beirada: um fosso
  for (let x = -3; x <= 3; x++) for (let z = -7; z <= -5; z++) for (let y = -3; y <= -1; y++) dim.getBlock(em(x, z, y))?.setType("minecraft:air");
  await prepara("fendas:mosquete", "baioneta");
  await roda("baioneta");
  await wait(10);
  check("baioneta: para na beirada", p.location.y >= O.y - 0.3 && p.location.z < em(0, -7).z + 0.3, `y ${(p.location.y - O.y).toFixed(2)} z ${(p.location.z - O.z).toFixed(2)}`);
  for (let x = -3; x <= 3; x++) for (let z = -7; z <= -5; z++) dim.getBlock(em(x, z, -1))?.setType("minecraft:stone");
  // não atravessa inimigo
  await prepara("fendas:mosquete", "baioneta");
  const no = await boneco(-6);
  olha(no);
  await wait(2);
  await roda("baioneta");
  check("baioneta: não atravessa o inimigo", p.location.z < no.location.z - 0.5, `${(p.location.z - O.z).toFixed(1)} x ${(no.location.z - O.z).toFixed(1)}`);
  await limpa();

  // ---------------- Chão de Pólvora ----------------
  await prepara("fendas:bacamarte", "coice_chao");
  p.teleport(em(0, -9.5, 5));
  const st0 = getRT(p).st;
  usa("coice_chao");
  check("coice_chao: no ar não funciona nem cobra", !emUso(p) && getRT(p).st >= st0, `st ${st0} -> ${getRT(p).st}`);
  await wait(40);
  await prepara("fendas:bacamarte", "coice_chao");
  const em4 = [await boneco(-9.5, 2.5), await boneco(-7, -1), await boneco(-3.5, 0)];
  const chefao = await boneco(-9.5, -2.5, true);
  const v4 = [...em4, chefao].map(vida);
  const antes = [...em4, chefao].map((e) => ({ ...e.location }));
  const y0 = p.location.y;
  const pv = vivo(p);
  let topo = y0;
  tecTeste.fins.length = 0;
  usa("coice_chao");
  for (let i = 0; i < 60; i++) {
    await wait(1);
    topo = Math.max(topo, p.location.y);
  }
  log(`[simtecpolvora] altura real do salto: ${(topo - y0).toFixed(2)} (pedida ${polvoraTeste.alto.toFixed(2)})`);
  check("coice_chao: sobe uns 5 blocos", topo - y0 > 3.5 && topo - y0 < 6.5, `subiu ${(topo - y0).toFixed(1)}`);
  check("coice_chao: sem dano da própria queda", vivo(p) >= pv, `${pv} -> ${vivo(p)}`);
  check("coice_chao: quem está a até 4 leva, quem está longe não", vida(em4[0]) < v4[0] && vida(em4[1]) < v4[1] && vida(em4[2]) >= v4[2], v4.join() + " -> " + em4.map(vida).join());
  check("coice_chao: derruba o comum", longe(em4[0].location, antes[0]) > 0.4 && longe(em4[1].location, antes[1]) > 0.4, em4.map((e, i) => longe(e.location, antes[i]).toFixed(1)).join());
  check("coice_chao: chefe leva e fica onde está", vida(chefao) < v4[3] && longe(chefao.location, antes[3]) < 0.6, `${v4[3]} -> ${vida(chefao)}`);
  await limpa();
  // teto baixo: sobe menos
  for (let x = -1; x <= 1; x++) for (let z = -11; z <= -9; z++) dim.getBlock(em(x, z, 3))?.setType("minecraft:stone");
  await prepara("fendas:bacamarte", "coice_chao");
  await roda("coice_chao");
  check("coice_chao: teto baixo encurta o salto", polvoraTeste.alto > 0.5 && polvoraTeste.alto < 1.5, `alto ${polvoraTeste.alto.toFixed(2)}`);
  for (let x = -1; x <= 1; x++) for (let z = -11; z <= -9; z++) dim.getBlock(em(x, z, 3))?.setType("minecraft:air");
  await wait(20);

  // ---------------- Palavra Final: quem prepara golpe ----------------
  for (const ehChefe of [false, true]) {
    await prepara("fendas:pistola", "tiro_quebra");
    // sem a resistência: golpe zerado não conta como golpe levado
    p.removeEffect("resistance");
    p.getComponent("minecraft:health")?.resetToMaxValue();
    const golpes: number[] = [];
    let quemBate = "";
    const escuta = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id === p.id && ev.damageSource.damagingEntity?.id === quemBate) golpes.push(system.currentTick);
    });
    const b = spawnMob(dim, "bandido_raso", em(0, -7.2), { tag: "fendas_teste", hpmul: 4 })!;
    criados.push(b);
    quemBate = b.id;
    if (ehChefe) b.addTag("fendas_nomeado");
    for (let i = 0; i < 200 && !preparando(b); i++) await wait(1);
    const pegou = preparando(b);
    olha(b);
    const t0 = system.currentTick;
    usa("tiro_quebra");
    await wait(POLVORA.palavra.tiro + 2);
    const atordoado = system.currentTick < getMarks(b).stunUntil;
    const acao = b.getProperty("fendas:acao");
    await wait(30);
    const cedo = golpes.filter((t) => t > t0 && t < t0 + 36).length;
    if (!ehChefe) {
      check("tiro_quebra: interrompe quem prepara e abre a guarda", pegou && atordoado && cedo === 0, `preparava ${pegou}, stun ${atordoado}, acao ${acao}, golpes ${cedo}`);
      golpes.length = 0;
      for (let i = 0; i < 200 && !golpes.length; i++) await wait(1);
      check("tiro_quebra: depois ele volta a lutar", golpes.length > 0, `golpes ${golpes.length}`);
    } else check("tiro_quebra: chefe só perde postura, o golpe sai", pegou && !atordoado && cedo > 0 && getMarks(b).post > 0, `preparava ${pegou}, stun ${atordoado}, golpes ${cedo}, postura ${getMarks(b).post.toFixed(1)}`);
    world.afterEvents.entityHurt.unsubscribe(escuta);
    p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
    p.getComponent("minecraft:health")?.resetToMaxValue();
    await limpa();
  }

  // ---------------- Seis Nomes ----------------
  await prepara("fendas:revolver_engrenagens", "seis_nomes");
  const tres = [await boneco(-3, -2.5), await boneco(-3, 0), await boneco(-3, 2.5)];
  const v3 = tres.map(vida);
  olha(tres[0]);
  await wait(2);
  polvoraTeste.tiros.length = 0;
  usa("seis_nomes");
  await wait(5);
  olha(tres[1]);
  await wait(5);
  olha(tres[2]);
  await wait(60);
  const d3 = tres.map((e, i) => v3[i] - vida(e));
  const soma = d3.reduce((a, x) => a + x, 0);
  const passos = polvoraTeste.tiros.map((t, i, a) => (i ? t.t - a[i - 1].t : 0)).slice(1);
  check("seis_nomes: três marcados dividem as seis balas", d3.every((d) => d > 0) && Math.abs(soma - 26 * potencia()) <= 26 * potencia() * 0.1 + 2, d3.join());
  check("seis_nomes: seis tiros em ritmo regular", polvoraTeste.tiros.length === 6 && passos.every((x) => x === POLVORA.nomes.entre), passos.join());
  await limpa();
  // o marcado morre no meio: as balas passam ao próximo
  await prepara("fendas:revolver_engrenagens", "seis_nomes");
  const dois = [await boneco(-3, -1.8), await boneco(-3, 1.8)];
  olha(dois[0]);
  await wait(2);
  polvoraTeste.tiros.length = 0;
  usa("seis_nomes");
  await wait(5);
  olha(dois[1]);
  await wait(10);
  dois[0].kill();
  const vb = vida(dois[1]);
  await wait(60);
  check("seis_nomes: morto passa as balas ao próximo", polvoraTeste.tiros.length === 6 && polvoraTeste.tiros.every((t) => t.alvo === dois[1].id) && vb - vida(dois[1]) > 20, `${polvoraTeste.tiros.length} tiros, dano ${vb - vida(dois[1])}`);
  await limpa();
  // parede sobe depois da marca: aquela bala se perde
  await prepara("fendas:revolver_engrenagens", "seis_nomes");
  const um = await boneco(-3);
  olha(um);
  await wait(2);
  polvoraTeste.tiros.length = 0;
  const vu = vida(um);
  usa("seis_nomes");
  await wait(10);
  for (let x = -2; x <= 2; x++) for (let y = 0; y <= 3; y++) dim.getBlock(em(x, -6, y))?.setType("minecraft:stone");
  await wait(60);
  check("seis_nomes: parede perde a bala", polvoraTeste.tiros.length === 6 && polvoraTeste.tiros.every((t) => t.perdeu) && vida(um) >= vu, `${polvoraTeste.tiros.filter((t) => t.perdeu).length} perdidas`);
  for (let x = -2; x <= 2; x++) for (let y = 0; y <= 3; y++) dim.getBlock(em(x, -6, y))?.setType("minecraft:air");
  await limpa();
  // ninguém na mira: devolve o custo
  await prepara("fendas:revolver_engrenagens", "seis_nomes");
  await roda("seis_nomes");
  check("seis_nomes: sem marca não cobra", !getRT(p).cd.has("seis_nomes") && getRT(p).st >= maxSt(getData(p)) - 1);

  // ---------------- limpeza: esquiva, morte, saída ----------------
  const eq = p.getComponent("minecraft:equippable")!;
  for (const id of Object.keys(DIST)) {
    await prepara(ARMA(id), id);
    Object.assign(getRT(p), { dodgeUntil: 0, livreEm: 0 });
    tecTeste.fins.length = 0;
    usa(id);
    await wait(1);
    tryDodge(p);
    await wait(3);
    check(`${id}: a esquiva no preparo cancela e devolve`, !emUso(p) && tecTeste.fins.includes(`${id}:esquiva`) && !getRT(p).cd.has(id) && efeitosNoAr() === 0, tecTeste.fins.join());
    await wait(30);
  }
  for (const id of Object.keys(DIST)) {
    await prepara(ARMA(id), id);
    tecTeste.fins.length = 0;
    usa(id);
    await wait(10);
    eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:stick", 1));
    await wait(3);
    check(`${id}: trocar no meio não deixa efeito`, !emUso(p) && efeitosNoAr() === 0, `${efeitosNoAr()}`);
  }
  p.removeEffect("resistance");
  await prepara("fendas:revolver_engrenagens", "seis_nomes");
  const alvo = await boneco(-4);
  olha(alvo);
  await wait(2);
  tecTeste.fins.length = 0;
  usa("seis_nomes");
  await wait(6);
  p.kill();
  await wait(6);
  check("seis_nomes: a morte encerra", !emUso(p) && tecTeste.fins.includes("seis_nomes:morreu") && efeitosNoAr() === 0, tecTeste.fins.join());
  await limpa();
  (p as unknown as { respawn(): void }).respawn();
  await wait(20);
  p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
  const s = spawnSimulatedPlayer({ dimension: dim, ...em(0, -9) }, "Some" + (system.currentTick % 1000), GameMode.Survival);
  const vai = s as unknown as Player;
  await wait(20);
  semRequisito.add(vai.id);
  vai.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:mosquete", 1));
  Object.assign(getRT(vai), { st: 999, livreEm: 0, exhaustedUntil: 0 });
  getData(vai).equip = [];
  getData(vai).abilSel = { arma: "baioneta" };
  tecTeste.fins.length = 0;
  const { castSelected } = await import("../classes/abilities");
  castSelected(vai);
  await wait(4);
  const tinha = !!emUso(vai);
  (vai as unknown as { disconnect(): void }).disconnect();
  await wait(8);
  check("baioneta: sair do jogo encerra", tinha && tecTeste.fins.includes("baioneta:saiu") && efeitosNoAr() === 0, `${tinha} ${tecTeste.fins.join()}`);
  semRequisito.delete(vai.id);
  log("[simtecpolvora] fim dos testes das técnicas");
});
