/** Técnicas da pólvora. scriptevent fendas:simtecpolvora */
import { Entity, EntityHurtAfterEvent, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { LookDuration, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { semRequisito } from "../build/memory";
import { potencia } from "../classes/abilities";
import { POLVORA, firme, polvoraTeste, preparando } from "../classes/tiro_polvora";
import { emUso, tecTeste } from "../classes/tiro_util";
import { TECNICAS_TIRO } from "../build/tecnicas_tiro";
import { getMarks, tryDodge } from "../combat/combat";
import { dispara, tiroTeste } from "../combat/distancia";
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

  /** todo dano na bancada, com tick e autor: é o que a conferência que falhar imprime */
  const golpesVistos: { t: number; em: string; de: string; d: number }[] = [];
  const anota = world.afterEvents.entityHurt.subscribe((ev: EntityHurtAfterEvent) => {
    const de = ev.damageSource.damagingEntity;
    golpesVistos.push({ t: system.currentTick, em: ev.hurtEntity.id, de: !de ? ev.damageSource.cause : de.id === p.id ? "jogador" : de.typeId, d: ev.damage });
    if (golpesVistos.length > 300) golpesVistos.shift();
  });
  const golpesEm = (id: string, t0: number) => golpesVistos.filter((g) => g.em === id && g.t >= t0).map((g) => `+${g.t - t0}:${g.d.toFixed(1)}(${g.de})`).join(" ") || "nenhum";
  const onde = (v: { x: number; y: number; z: number }) => `${(v.x - O.x).toFixed(2)},${(v.y - O.y).toFixed(2)},${(v.z - O.z).toFixed(2)}`;
  const andou = (a: { x: number; y: number; z: number }, b: { x: number; y: number; z: number }) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
  const tiroComum = () => {
    tiroTeste.carga.set(tiroTeste.k(p, "fendas:pistola"), 1);
    Object.assign(getRT(p), { livreEm: 0, exhaustedUntil: 0 });
    return dispara(p, "fendas:pistola");
  };
  /** dois chefes iguais para comparar: um que não apanha e um que leva um tiro comum da pistola */
  const controles = async (z: number) => {
    await prepara("fendas:pistola", "nenhuma");
    const quieto = await boneco(z, 0, true);
    const a0 = { ...quieto.location };
    await wait(30);
    const parado = andou(a0, quieto.location);
    await limpa();
    await prepara("fendas:pistola", "nenhuma");
    const b = await boneco(z, 0, true);
    olha(b);
    await wait(2);
    const b0 = { ...b.location };
    const t0 = system.currentTick;
    const saiu = tiroComum();
    await wait(30);
    const comum = andou(b0, b.location);
    const texto = `controles: sem golpe andou ${parado.toFixed(2)}; tiro comum (saiu ${saiu}) andou ${comum.toFixed(2)} [${golpesEm(b.id, t0)}]`;
    await limpa();
    return { parado, comum, texto };
  };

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
    const antes = { ...e.location };
    const t0 = system.currentTick;
    const ticks = await roda(id);
    await wait(12);
    const dano = v0 - vida(e);
    const quer = TECNICAS_TIRO[id].base * potencia();
    check(`${id}${chefe ? " (chefe)" : ""}: acerta parado, dano ${dano.toFixed(1)} de ${quer.toFixed(1)}`, Math.abs(dano - quer) <= quer * 0.1 + 1, `${ticks} ticks, v ${v0} -> ${vida(e)}; golpes ${golpesEm(e.id, t0)}; pos ${onde(antes)} -> ${onde(e.location)}`);
    return { e, antes, t0, ticks };
  };

  // ---------------- dano, parede, aliado, chefe ----------------
  const DIST: Record<string, number> = { baioneta: -4, coice_chao: -7.5, tiro_quebra: -1.5, seis_nomes: -3 };
  for (const id of Object.keys(DIST)) {
    await mede(id, DIST[id]);
    check(`${id}: não sobra efeito`, efeitosNoAr() === 0, `${efeitosNoAr()}`);
    await limpa();

    const ctl = await controles(DIST[id]);
    const c = await mede(id, DIST[id], true);
    const saiuDoLugar = andou(c.antes, c.e.location);
    check(`${id}: chefe não é lançado nem derrubado`, saiuDoLugar <= ctl.parado + 0.2 && system.currentTick >= getMarks(c.e).stunUntil,
      `andou ${saiuDoLugar.toFixed(2)} (${onde(c.antes)} -> ${onde(c.e.location)}), jogador em ${onde(p.location)}, golpes ${golpesEm(c.e.id, c.t0)}; ${ctl.texto}`);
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
  const noAr = `isOnGround ${p.isOnGround}, bloco firme ${firme(p)}, pés ${onde(p.location)}`;
  usa("coice_chao");
  check("coice_chao: no ar não funciona nem cobra", !emUso(p) && getRT(p).st >= st0, `st ${st0} -> ${getRT(p).st}; ${noAr}`);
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
  const tc = system.currentTick;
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
  check("coice_chao: chefe leva e fica onde está", vida(chefao) < v4[3] && andou(chefao.location, antes[3]) <= 0.2, `v ${v4[3]} -> ${vida(chefao)}, pos ${onde(antes[3])} -> ${onde(chefao.location)}, golpes ${golpesEm(chefao.id, tc)}`);
  await limpa();
  // teto baixo: sobe menos
  for (let x = -1; x <= 1; x++) for (let z = -11; z <= -9; z++) dim.getBlock(em(x, z, 3))?.setType("minecraft:stone");
  await prepara("fendas:bacamarte", "coice_chao");
  await roda("coice_chao");
  check("coice_chao: teto baixo encurta o salto", polvoraTeste.alto > 0.5 && polvoraTeste.alto < 1.5, `alto ${polvoraTeste.alto.toFixed(2)}`);
  for (let x = -1; x <= 1; x++) for (let z = -11; z <= -9; z++) dim.getBlock(em(x, z, 3))?.setType("minecraft:air");
  await wait(20);

  // ---------------- Palavra Final: quem prepara golpe ----------------
  /** um bandido arma o golpe; no preparo: nada, um tiro comum ou a Palavra Final */
  const duelo = async (ehChefe: boolean, modo: "nada" | "comum" | "tecnica") => {
    await prepara("fendas:pistola", "tiro_quebra");
    // sem a resistência: golpe zerado não conta como golpe levado
    p.removeEffect("resistance");
    p.getComponent("minecraft:health")?.resetToMaxValue();
    const b = spawnMob(dim, "bandido_raso", em(0, -7.2), { tag: "fendas_teste", hpmul: 4 })!;
    criados.push(b);
    if (ehChefe) b.addTag("fendas_nomeado");
    for (let i = 0; i < 200 && !preparando(b); i++) await wait(1);
    const pegou = preparando(b);
    olha(b);
    const t0 = system.currentTick;
    const b0 = { ...b.location };
    const dist0 = longe(b0, p.location);
    if (modo === "tecnica") usa("tiro_quebra");
    else if (modo === "comum") tiroComum();
    const linha: string[] = [];
    let atordoado = false;
    let visto = "";
    let longeNoGolpe = dist0;
    for (let k = 1; k <= 36; k++) {
      await wait(1);
      if (system.currentTick < getMarks(b).stunUntil) atordoado = true;
      const agora = `acao ${b.getProperty("fendas:acao") ?? "-"}`;
      if (agora !== visto) linha.push(`+${k} ${agora} a ${longe(b.location, p.location).toFixed(2)}`);
      if (agora === "acao 2" && visto !== agora) longeNoGolpe = longe(b.location, p.location);
      visto = agora;
    }
    const golpes = golpesVistos.filter((g) => g.em === p.id && g.de === b.typeId && g.t > t0 && g.t < t0 + 36).length;
    const texto = `preparava ${pegou}, stun ${atordoado}, golpes ${golpes}, dist ${dist0.toFixed(2)} -> ${longe(b.location, p.location).toFixed(2)} (no golpe ${longeNoGolpe.toFixed(2)}), chefe andou ${andou(b0, b.location).toFixed(2)}, jogador em ${onde(p.location)}, postura ${getMarks(b).post.toFixed(1)}; [${linha.join("; ")}]; no bandido ${golpesEm(b.id, t0)}; no jogador ${golpesEm(p.id, t0)}`;
    const r = { b, pegou, atordoado, golpes, andou: andou(b0, b.location), post: getMarks(b).post, texto, t0 };
    return r;
  };
  const fimDuelo = async () => {
    p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
    p.getComponent("minecraft:health")?.resetToMaxValue();
    await limpa();
  };
  {
    const c = await duelo(false, "tecnica");
    check("tiro_quebra: interrompe quem prepara e abre a guarda", c.pegou && c.atordoado && c.golpes === 0, c.texto);
    const t1 = system.currentTick;
    let voltou = false;
    for (let i = 0; i < 200 && !voltou; i++) {
      await wait(1);
      voltou = golpesVistos.some((g) => g.em === p.id && g.de === c.b.typeId && g.t > t1);
    }
    check("tiro_quebra: depois ele volta a lutar", voltou, `golpes no jogador desde o fim do duelo: ${golpesEm(p.id, t1)}; bandido em ${onde(c.b.location)}`);
    await fimDuelo();
    let quieto = await duelo(true, "nada");
    await fimDuelo();
    const passos = [quieto.andou];
    for (let i = 0; i < 2; i++) {
      const outro = await duelo(true, "nada");
      await fimDuelo();
      passos.push(outro.andou);
      if (outro.andou > quieto.andou) quieto = outro;
    }
    log(`[simtecpolvora] chefe sem tiro andou ${passos.map((n) => n.toFixed(2)).join(" ")}`);
    const comum = await duelo(true, "comum");
    await fimDuelo();
    const chefe = await duelo(true, "tecnica");
    const controle = `SEM TIRO: ${quieto.texto} || TIRO COMUM: ${comum.texto}`;
    log(`[simtecpolvora] chefe sem tiro: ${quieto.texto}`);
    log(`[simtecpolvora] chefe com tiro comum: ${comum.texto}`);
    check("tiro_quebra: chefe só perde postura, o golpe sai", quieto.golpes > 0 && chefe.pegou && !chefe.atordoado && chefe.golpes > 0 && chefe.post > 0 && chefe.andou <= quieto.andou + 0.2, `${chefe.texto} || ${controle}`);
    await fimDuelo();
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
  check("seis_nomes: três marcados dividem as seis balas", d3.every((d) => d > 0) && Math.abs(soma - 26 * potencia()) <= 26 * potencia() * 0.1 + 2, `${d3.join()}; ${tres.map((e) => golpesEm(e.id, system.currentTick - 80)).join(" | ")}`);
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
  check("seis_nomes: morto passa as balas ao próximo", polvoraTeste.tiros.length === 6 && polvoraTeste.tiros.every((t) => t.alvo === dois[1].id) && vb - vida(dois[1]) >= 26 * potencia() * 0.9 - 1, `${polvoraTeste.tiros.length} tiros, dano ${vb - vida(dois[1])}; tiros ${polvoraTeste.tiros.map((t) => `${t.t - polvoraTeste.tiros[0].t}:${t.alvo === dois[1].id ? "vivo" : t.alvo}`).join(" ")}; golpes ${golpesEm(dois[1].id, system.currentTick - 80)}`);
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
  world.afterEvents.entityHurt.unsubscribe(anota);
  log("[simtecpolvora] fim dos testes das técnicas");
});
