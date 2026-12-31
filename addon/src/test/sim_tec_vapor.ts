/** Técnicas do vapor. scriptevent fendas:simtecvapor */
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { semRequisito } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { BOBINA, CALDEIRA, PASSOS, passosTeste, vaporTeste } from "../classes/tiro_vapor";
import { emUso } from "../classes/tiro_util";
import { tryDodge } from "../combat/combat";
import { dispara, tiroTeste } from "../combat/distancia";
import { log, dealDamage } from "../core/util";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getRT } from "../combat/state";
import { getData } from "../core/data";
import { simTecnicas, wait } from "./sim_tec_base";

const RIFLE = "fendas:rifle_bobina";

simTecnicas("tecvapor", 1220, ["bobina_presa", "caldeira", "arrastao", "tres_passos"], async ({ p, check, novo, poe, usa }) => {
  const s = p as unknown as { lookAtLocation(q: Vector3): void; respawn(): boolean };
  const dim = p.dimension;
  const r = getRT(p);
  const danos: { id: string; d: number; t: number; de: string; como: string }[] = [];
  const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
    const e = ev.hurtEntity;
    const f = ev.damageSource.damagingEntity;
    const de = !f ? "ninguém" : f.id === p.id ? "jogador" : f.typeId.replace(/^.*:/, "");
    danos.push({ id: e.id, d: ev.damage * Number((e.isValid && e.getDynamicProperty("fendas:hpmul")) || 1), t: system.currentTick, de, como: ev.damageSource.cause });
  });
  const de = (e: Entity, desde = 0) => danos.slice(desde).filter((x) => x.id === e.id);
  const soma = (e: Entity, desde = 0) => de(e, desde).reduce((a, x) => a + x.d, 0);
  const perto = (a: number, b: number) => Math.abs(a - b) <= b * 0.1;
  const n1 = (v: number) => v.toFixed(1);
  const n2 = (v: number) => v.toFixed(2);
  /** dano que veio do jogador da prova: o husk dos bonecos também bate em quem está perto */
  const meu = (e: Entity, desde = 0) => de(e, desde).filter((x) => x.de === "jogador").reduce((a, x) => a + x.d, 0);
  const golpes = (e: Entity, desde = 0) => de(e, desde).map((x) => `${n1(x.d)}@${x.t}:${x.de}/${x.como}`).join(" ") || "nenhum";
  const plano = (e: Entity) => Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z);
  const pos = (e: Entity) => (e.isValid ? `(${n1(e.location.x - base.x - 0.5)},${n1(e.location.z - base.z)}) a ${n1(plano(e))}` : "sumiu");

  // o meio da plataforma: o jogador fica sempre em z = -9,5 dele
  await poe(RIFLE);
  const base = { x: p.location.x - 0.5, y: p.location.y, z: p.location.z + 9.5 };
  const em = (x: number, y: number, z: number): Vector3 => ({ x: base.x + 0.5 + x, y: base.y + y, z: base.z + z });
  const bloco = (x: number, y: number, z: number, id: string) => dim.getBlock({ x: base.x + x, y: base.y + y, z: base.z + z })?.setType(id);
  /** parede em escada, atravessada na diagonal entre o jogador e (5, -4,5) */
  const parede = (id: string) => {
    for (let i = -3; i <= 3; i++) for (let y = 0; y < 4; y++) for (const k of [0, 1]) bloco(2 + i, y, -7 - i - k, id);
  };
  const vizinhanca = () => dim.getEntities({ location: em(0, 0, 0), maxDistance: 40 });
  const efeitos = () => vizinhanca().filter((e) => e.typeId.startsWith("fendas:vfx_tv_"));
  const limpa = async () => {
    emUso(p)?.encerra("teste");
    if (lockTarget(p)) toggleLock(p);
    for (const e of vizinhanca()) if (e.hasTag("fendas_teste")) e.remove();
    await wait(14);
  };
  const boneco = async (x: number, z: number, chefe = false) => {
    const e = await novo(z, x);
    e.setDynamicProperty("fendas:postmax", 1e6); // a guarda aberta multiplicaria o dano e estragaria a medida
    if (chefe) e.addTag("fendas_nomeado");
    return e;
  };
  const olha = (q: Vector3) => s.lookAtLocation(q);
  const trava = async (e: Entity) => {
    olha({ x: e.location.x, y: e.location.y + 1.2, z: e.location.z });
    await wait(4);
    if (!lockTarget(p)) toggleLock(p);
    await wait(2);
    return lockTarget(p)?.id === e.id;
  };
  const prepara = async (item: string) => {
    semRequisito.add(p.id);
    await poe(item);
  };
  /** usa a técnica e devolve o dano total que ela deve causar num alvo, já com a força da arma */
  const solta = (id: string) => {
    usa(id);
    return emUso(p)?.dano ?? -1;
  };
  const atira = async () => {
    tiroTeste.carga.set(tiroTeste.k(p, RIFLE), 3);
    const foi = dispara(p, RIFLE);
    await wait(30);
    return foi;
  };

  /**
   * Segue um inimigo tick a tick, pela distância até o jogador (+ = afastando, - = vindo): o total, o maior afastamento e o
   * quanto ele andou nos 3 ticks depois de cada golpe.
   */
  const rastreia = (e: Entity) => {
    const t0 = system.currentTick;
    const i = danos.length;
    const d: number[] = [plano(e)];
    const run = system.runInterval(() => void (e.isValid && (d[system.currentTick - t0] = plano(e))), 1);
    return () => {
      system.clearRun(run);
      const vai = d.filter((v) => v !== undefined);
      const porGolpe = de(e, i).map((x) => {
        const k = x.t - t0;
        const antes = d[Math.max(0, k - 1)] ?? d[0];
        return (d[Math.min(d.length - 1, k + 3)] ?? antes) - antes;
      });
      const total = vai[vai.length - 1] - vai[0];
      const maximo = Math.max(...vai) - vai[0];
      const maiorGolpe = Math.max(0, ...porGolpe);
      return { total, maximo, maiorGolpe, texto: `total ${n2(total)}, máximo ${n2(maximo)}, por golpe [${porGolpe.map(n2).join(" ")}], tick a tick [${vai.filter((_, k) => k % 4 === 0).map(n1).join(" ")}]` };
    };
  };
  type Rastro = ReturnType<ReturnType<typeof rastreia>>;
  /**
   * Os termos de comparação de um chefe igual, no mesmo lugar: sem apanhar (só a IA), com um tiro comum da arma e com o
   * dano da técnica inteiro num dealDamage só.
   */
  const compara = async (arma: string, z: number, previsto: number) => {
    const mede = async (faz: (e: Entity) => void) => {
      await limpa();
      await prepara(arma);
      const e = await boneco(0, z, true);
      await trava(e);
      const fim = rastreia(e);
      faz(e);
      await wait(40);
      return fim();
    };
    const parado = await mede(() => {});
    const tiro = await mede(() => {
      tiroTeste.carga.set(tiroTeste.k(p, arma), 1);
      r.livreEm = 0;
      dispara(p, arma);
    });
    const cru = await mede((e) => void dealDamage(e, previsto, p));
    return { parado, tiro, cru };
  };
  /** a regra: a técnica não empurra o chefe mais que um tiro comum (e nunca passa de 0,6 bloco) */
  const chefeFica = (nome: string, t: Rastro, c: { parado: Rastro; tiro: Rastro; cru: Rastro }) => {
    check(`${nome}: chefe que não apanha fica parado`, Math.abs(c.parado.total) < 0.3, c.parado.texto);
    check(`${nome}: chefe não sai do lugar`, t.maximo < 0.6 && t.maiorGolpe <= c.tiro.maiorGolpe + 0.15, `TÉCNICA ${t.texto} | TIRO COMUM ${c.tiro.texto} | DANO CRU ${c.cru.texto} | SEM APANHAR ${n2(c.parado.total)}`);
  };

  // um aliado (outro jogador sem PvP) e um morador no meio de tudo
  const amigo = spawnSimulatedPlayer({ dimension: dim, ...em(9, 0, -9) }, "Amigo" + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
  await wait(20);
  const poeAmigo = (x: number, z: number) => amigo.teleport(em(x, 0, z));
  const morador = () => {
    const v = dim.spawnEntity("minecraft:villager_v2", em(9, 0, -8));
    v.addTag("fendas_teste");
    v.addEffect("slowness", 20000, { amplifier: 10, showParticles: false });
    return v;
  };

  // ======================= Bobina Presa =======================
  await limpa();
  await prepara(RIFLE);
  let a = await boneco(0, -2);
  const travou = await trava(a);
  check("bobina: a mira trava no alvo", travou, `alvo ${pos(a)}, travado em ${lockTarget(p)?.typeId ?? "nada"}`);
  let i0 = danos.length;
  await atira();
  const tiro = soma(a, i0);
  check("bobina: o rifle acerta o boneco sozinho (medida de base)", tiro > 1, n1(tiro));
  await prepara(RIFLE);
  await trava(a);
  i0 = danos.length;
  let previsto = solta("bobina_presa");
  await wait(30);
  let x = vaporTeste.presas.get(p.id);
  check("bobina: prende no alvo travado", x?.alvo.id === a.id && !!x.aro?.isValid, `presa ${x ? (x.alvo.id === a.id ? "no alvo" : "noutro") : "em ninguém"}, golpes ${golpes(a, i0)}, alvo ${pos(a)}`);
  check("bobina: o laço dá o dano do contrato", perto(soma(a, i0), previsto), `${n1(soma(a, i0))} de ${n1(previsto)}`);
  a.teleport(em(1.5, 0, -2));
  await wait(2);
  x = vaporTeste.presas.get(p.id);
  const atraso = x?.aro?.isValid ? Math.hypot(x.aro.location.x - a.location.x, x.aro.location.z - a.location.z) : 99;
  check("bobina: acompanha o corpo", atraso < 0.3, `${atraso.toFixed(2)} bloco`);
  a.teleport(em(0, 0, -2));
  await wait(14);
  await trava(a);
  i0 = danos.length;
  vaporTeste.raios.length = 0;
  await atira();
  check("bobina: sozinho, o alvo apanha 15% a mais", perto(soma(a, i0), tiro * BOBINA.sozinho) && soma(a, i0) > tiro * 1.08 && vaporTeste.raios.length === 0, `${n1(soma(a, i0))} contra ${n1(tiro)}`);
  const viz = [await boneco(2, -2), await boneco(-2, -2), await boneco(2, 0), await boneco(-2, 0)];
  const v = morador();
  v.teleport(em(1.5, 0, -3));
  poeAmigo(-1.5, -3);
  await wait(10);
  await trava(a);
  i0 = danos.length;
  vaporTeste.raios.length = 0;
  await atira();
  const levou = viz.filter((e) => soma(e, i0) > 0);
  check("bobina: o raio pega 3 vizinhos, não 4", levou.length === BOBINA.raios, `${levou.length}`);
  check("bobina: cada raio tira 40% do tiro", levou.every((e) => perto(soma(e, i0), tiro * BOBINA.fracao)), levou.map((e) => n1(soma(e, i0))).join() + ` de ${n1(tiro * BOBINA.fracao)}`);
  check("bobina: com vizinhos o preso não ganha bônus", perto(soma(a, i0), tiro), `${n1(soma(a, i0))}`);
  check("bobina: raio não gera outro raio", vaporTeste.raios.length === BOBINA.raios && vaporTeste.raios.every((q) => q.de === a.id), `${vaporTeste.raios.length}`);
  check("bobina: aliado fora do raio", meu(amigo, i0) === 0, `do jogador ${n1(meu(amigo, i0))}; golpes ${golpes(amigo, i0)}; ${pos(amigo)}`);
  check("bobina: morador fora do raio", meu(v, i0) === 0, `do jogador ${n1(meu(v, i0))}; golpes ${golpes(v, i0)}; ${pos(v)}`);
  a.kill();
  await wait(6);
  check("bobina: some quando o alvo morre", !vaporTeste.presas.has(p.id) && !efeitos().some((e) => e.typeId === "fendas:vfx_tv_bobina"), `presa ${vaporTeste.presas.has(p.id)}, efeitos ${efeitos().map((e) => e.typeId.slice(11)).join() || "nenhum"}`);
  poeAmigo(9, -9);
  await limpa();
  await prepara(RIFLE);
  a = await boneco(0, -2);
  await trava(a);
  solta("bobina_presa");
  await wait(30);
  p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:stick", 1));
  await wait(3);
  check("bobina: trocar de arma tira a bobina", !vaporTeste.presas.has(p.id) && !efeitos().some((e) => e.typeId === "fendas:vfx_tv_bobina"), `presa ${vaporTeste.presas.has(p.id)}, efeitos ${efeitos().map((e) => e.typeId.slice(11)).join() || "nenhum"}`);
  await prepara(RIFLE);
  await trava(a);
  solta("bobina_presa");
  await wait(BOBINA.dura - 20);
  const antesDoFim = vaporTeste.presas.has(p.id);
  await wait(60);
  check("bobina: dura 8 s e some sozinha", antesDoFim && !vaporTeste.presas.has(p.id), `antes do fim ${antesDoFim}, depois ${vaporTeste.presas.has(p.id)}`);
  await limpa();
  await prepara(RIFLE);
  a = await boneco(0, -2, true);
  await trava(a);
  i0 = danos.length;
  let segue = rastreia(a);
  previsto = solta("bobina_presa");
  await wait(30);
  const doLaco = segue();
  segue = rastreia(a);
  await atira();
  const doTiro = segue();
  check("bobina: chefe recebe a bobina e o dano", vaporTeste.presas.get(p.id)?.alvo.id === a.id && soma(a, i0) > previsto, `${golpes(a, i0)} (contrato ${n1(previsto)})`);
  const cb = await compara(RIFLE, -2, previsto);
  chefeFica("bobina", doLaco, cb);
  check("bobina: o tiro no chefe preso empurra como um tiro comum", doTiro.maximo <= cb.tiro.maximo + 0.3, `preso ${doTiro.texto} | comum ${cb.tiro.texto}`);
  await limpa();
  await prepara(RIFLE);
  parede("minecraft:stone");
  a = await boneco(5, -4.5);
  olha(em(5, 1.2, -4.5));
  await wait(6);
  i0 = danos.length;
  solta("bobina_presa");
  await wait(30);
  check("bobina: parede na diagonal barra", soma(a, i0) === 0 && !vaporTeste.presas.has(p.id), n1(soma(a, i0)));
  parede("minecraft:air");
  await limpa();
  await prepara(RIFLE);
  a = await boneco(0, -2);
  await trava(a);
  i0 = danos.length;
  solta("bobina_presa");
  await wait(3);
  tryDodge(p);
  await wait(30);
  check("bobina: esquiva no preparo cancela de graça", !emUso(p) && soma(a, i0) === 0 && !vaporTeste.presas.has(p.id) && !r.cd.has("bobina_presa"), `em uso ${!!emUso(p)}, dano ${n1(soma(a, i0))}, presa ${vaporTeste.presas.has(p.id)}, recarga ${r.cd.has("bobina_presa")}`);

  // ======================= Caldeira no Vermelho =======================
  const passos = CALDEIRA.tiros.slice(1).map((t, i) => t - CALDEIRA.tiros[i]);
  check("caldeira: os intervalos só diminuem", passos.every((q, i) => !i || q <= passos[i - 1]) && passos[passos.length - 1] * 3 < passos[0], passos.join());
  await limpa();
  await prepara("fendas:repetidor");
  a = await boneco(0, -5.5);
  await trava(a);
  const dist0 = a.location.z;
  i0 = danos.length;
  previsto = solta("caldeira");
  await wait(30);
  check("caldeira: anda devagar enquanto atira", !!p.getEffect("slowness"), `lentidão ${p.getEffect("slowness")?.duration ?? "nenhuma"}`);
  await wait(32);
  const antesJato = a.location.z - dist0; // tick 62: o jato sai no 64
  await wait(48);
  check("caldeira: o dano total é o do contrato", perto(soma(a, i0), previsto), `${n1(soma(a, i0))} de ${n1(previsto)} em ${de(a, i0).length} golpes: ${golpes(a, i0)}; alvo ${pos(a)}`);
  check("caldeira: os tiros não tiram o alvo do alcance do jato", Math.abs(antesJato) < 0.6, `${n2(antesJato)} bloco antes do jato`);
  check("caldeira: o jato empurra o leve", a.location.z - dist0 - antesJato > 0.4, `${n2(a.location.z - dist0 - antesJato)} bloco só do jato`);
  check("caldeira: não sobra lentidão", !p.getEffect("slowness"), `lentidão ${p.getEffect("slowness")?.duration ?? "nenhuma"}`);
  await limpa();
  await prepara("fendas:repetidor");
  a = await boneco(0, -5.5, true);
  poeAmigo(1.5, -6.5);
  const w = morador();
  w.teleport(em(-1.5, 0, -6.5));
  await trava(a);
  i0 = danos.length;
  segue = rastreia(a);
  previsto = solta("caldeira");
  await wait(110);
  const daCaldeira = segue();
  check("caldeira: chefe leva o dano todo", perto(soma(a, i0), previsto), `${n1(soma(a, i0))} de ${n1(previsto)}: ${golpes(a, i0)}; ${pos(a)}`);
  check("caldeira: aliado não apanha", meu(amigo, i0) === 0, `do jogador ${n1(meu(amigo, i0))}; golpes ${golpes(amigo, i0)}; ${pos(amigo)}`);
  check("caldeira: morador não apanha", meu(w, i0) === 0, `do jogador ${n1(meu(w, i0))}; golpes ${golpes(w, i0)}; ${pos(w)}`);
  poeAmigo(9, -9);
  chefeFica("caldeira", daCaldeira, await compara("fendas:repetidor", -5.5, previsto));
  poeAmigo(9, -9);
  await limpa();
  await prepara("fendas:repetidor");
  parede("minecraft:stone");
  a = await boneco(5, -4.5);
  olha(em(5, 1.2, -4.5));
  await wait(6);
  i0 = danos.length;
  solta("caldeira");
  await wait(110);
  check("caldeira: parede na diagonal barra", soma(a, i0) === 0, n1(soma(a, i0)));
  parede("minecraft:air");
  await limpa();
  await prepara("fendas:repetidor");
  a = await boneco(0, -5.5);
  await trava(a);
  i0 = danos.length;
  previsto = solta("caldeira");
  await wait(30);
  tryDodge(p);
  await wait(3);
  check("caldeira: esquiva interrompe e tira a lentidão", !emUso(p) && !p.getEffect("slowness"), `em uso ${!!emUso(p)}, lentidão ${p.getEffect("slowness")?.duration ?? "nenhuma"}`);
  await wait(90);
  check("caldeira: depois da esquiva não há mais tiro", soma(a, i0) < previsto * 0.5, `${n1(soma(a, i0))}`);

  // ======================= Arrastão =======================
  /** distância até o jogador a cada 2 ticks; `fim` é a do fim do puxão (depois dele o bicho anda por conta própria) */
  const trilha = (e: Entity) => {
    const v: number[] = [];
    const t0 = system.currentTick;
    const run = system.runInterval(() => void (e.isValid && (v[system.currentTick - t0] = Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z))), 1);
    return () => {
      system.clearRun(run);
      const fim = v[24] ?? NaN;
      return { fim, texto: `fim ${n2(fim)}, depois ${n2(v[v.length - 1])} [${v.filter((_, k) => k % 2 === 0).map((x) => x.toFixed(1)).join(" ")}]` };
    };
  };
  // sonda: com um morador parado bem no caminho dos puxados (só mede; quem está na frente segura o corpo de quem vem)
  {
    await limpa();
    await prepara("fendas:arpao_vapor");
    const tres = [await boneco(0, -3.5), await boneco(2.2, -4.5), await boneco(-2.2, -4)];
    const meioCaminho = morador();
    const la = em(0.1, 0, -6.7);
    const segura = system.runInterval(() => meioCaminho.isValid && meioCaminho.teleport(la), 1);
    await wait(8);
    olha(em(0, 1.4, 0));
    await wait(6);
    const segue = tres.map(trilha);
    solta("arrastao");
    await wait(46);
    system.clearRun(segura);
    log("[simtecvapor] SONDA arrastão com morador no caminho:", segue.map((x) => x().texto).join(" | "));
  }
  await limpa();
  await prepara("fendas:arpao_vapor");
  const leves = [await boneco(0, -3.5), await boneco(2.2, -4.5), await boneco(-2.2, -4)];
  const chefao = await boneco(0.9, -4.5, true);
  const fora = await boneco(0, 0.5);
  const m2 = morador();
  m2.teleport(em(-1, 0, -5));
  poeAmigo(1, -5.5);
  await wait(8);
  olha(em(0, 1.4, 0));
  await wait(6);
  const lc = { ...chefao.location };
  i0 = danos.length;
  const segueC = rastreia(chefao);
  // o morador passeava para o caminho dos puxados e a medida virava sorte: aqui ele fica onde foi posto
  const lugarM = { ...m2.location };
  const prendeM = system.runInterval(() => m2.isValid && m2.teleport(lugarM), 1);
  const segueL = leves.map(trilha);
  previsto = solta("arrastao");
  await wait(12);
  // o instante do golpe
  const noGolpe = [fora, amigo as unknown as Entity, m2].map((e) => `${pos(e)}`);
  await wait(4);
  const cabos = efeitos().filter((e) => e.typeId === "fendas:vfx_tv_cabo").length;
  check("arrastão: um cabo visível em cada um", cabos === 4, `${cabos}`);
  await wait(30);
  system.clearRun(prendeM);
  const trilhas = segueL.map((x) => x());
  check("arrastão: dano do contrato em todos do cone", [...leves, chefao].every((e) => perto(soma(e, i0), previsto)), [...leves, chefao].map((e) => n1(soma(e, i0))).join() + ` de ${n1(previsto)}`);
  check("arrastão: os leves param a uns 2,5 blocos", trilhas.every((x) => x.fim > 1.9 && x.fim < 3.1), trilhas.map((x) => x.texto).join(" | "));
  const doArrasto = segueC();
  check("arrastão: chefe só leva o dano", Math.hypot(chefao.location.x - lc.x, chefao.location.z - lc.z) < 0.6, `andou ${n2(Math.hypot(chefao.location.x - lc.x, chefao.location.z - lc.z))}; ${doArrasto.texto}`);
  (["fora do alcance", "aliado", "morador"] as const).forEach((quem, k) => {
    const e = [fora, amigo as unknown as Entity, m2][k];
    check(`arrastão: ${quem} intacto`, meu(e, i0) === 0, `do jogador ${n1(meu(e, i0))}; no golpe ${noGolpe[k]}; agora ${pos(e)}; golpes ${golpes(e, i0)}`);
  });
  poeAmigo(9, -9);
  await limpa();
  await prepara("fendas:arpao_vapor");
  parede("minecraft:stone");
  a = await boneco(4.5, -5);
  olha(em(4.5, 1.2, -5));
  await wait(6);
  const lp = { ...a.location };
  i0 = danos.length;
  solta("arrastao");
  await wait(50);
  check("arrastão: parede na diagonal barra o dano e o puxão", soma(a, i0) === 0 && Math.hypot(a.location.x - lp.x, a.location.z - lp.z) < 0.6, `dano ${n1(soma(a, i0))}, andou ${n2(Math.hypot(a.location.x - lp.x, a.location.z - lp.z))}`);
  parede("minecraft:air");
  await limpa();
  await prepara("fendas:arpao_vapor");
  a = await boneco(0, -4);
  olha(em(0, 1.4, 0));
  await wait(4);
  i0 = danos.length;
  solta("arrastao");
  await wait(5);
  tryDodge(p);
  await wait(30);
  check("arrastão: esquiva no preparo cancela de graça", !emUso(p) && soma(a, i0) === 0 && !r.cd.has("arrastao"), `em uso ${!!emUso(p)}, dano ${n1(soma(a, i0))}, recarga ${r.cd.has("arrastao")}`);

  // ======================= Três Passos =======================
  const MORTEIRO = "fendas:morteiro_mao";
  const frente = () => olha(em(0, 1.62, 6));
  await limpa();
  await prepara(MORTEIRO);
  const em5 = await boneco(0, -4.5);
  const em13 = await boneco(0, 3.5);
  frente();
  await wait(6);
  passosTeste.estouros.length = 0;
  i0 = danos.length;
  previsto = solta("tres_passos");
  await wait(60);
  const onde = passosTeste.estouros.map((q) => q.z - p.location.z);
  check("três passos: três explosões a 5, 9 e 13 blocos", onde.length === 3 && onde.every((z, i) => Math.abs(z - PASSOS.dist[i]) < 1.2), onde.map(n1).join());
  check("três passos: cada granada dá um terço", perto(soma(em5, i0), previsto / 3) && perto(soma(em13, i0), previsto / 3), `${n1(soma(em5, i0))} e ${n1(soma(em13, i0))} de ${n1(previsto / 3)}`);
  await limpa();
  await prepara(MORTEIRO);
  a = await boneco(0, -1.5);
  poeAmigo(1.5, -1.5);
  const m3 = morador();
  m3.teleport(em(-1.5, 0, -1.5));
  const travou3 = await trava(a);
  passosTeste.estouros.length = 0;
  check("três passos: a mira trava", travou3, `alvo ${pos(a)}, travado em ${lockTarget(p)?.typeId ?? "nada"}`);
  i0 = danos.length;
  previsto = solta("tres_passos");
  await wait(60);
  check("três passos: no alvo travado as três somam o contrato", perto(soma(a, i0), previsto), `${n1(soma(a, i0))} de ${n1(previsto)} em ${de(a, i0).length} golpes; alvo ${pos(a)}; estouros ${passosTeste.estouros.map((q) => n1(q.z - p.location.z)).join()}`);
  check("três passos: aliado não apanha", meu(amigo, i0) === 0, `do jogador ${n1(meu(amigo, i0))}; golpes ${golpes(amigo, i0)}; ${pos(amigo)}`);
  check("três passos: morador não apanha", meu(m3, i0) === 0, `do jogador ${n1(meu(m3, i0))}; golpes ${golpes(m3, i0)}; ${pos(m3)}`);
  const chaoAgora = [0, 1, 2, 3, 4].map((k) => dim.getBlock(em(0, -1, -1.5 + k))?.typeId.replace("minecraft:", ""));
  check("três passos: o chão fica inteiro", chaoAgora.every((b) => b === "stone"), chaoAgora.join());
  poeAmigo(9, -9);
  await limpa();
  await prepara(MORTEIRO);
  a = await boneco(0, -1.5, true);
  await trava(a);
  i0 = danos.length;
  segue = rastreia(a);
  previsto = solta("tres_passos");
  await wait(60);
  const dosPassos = segue();
  check("três passos: chefe leva o dano", perto(soma(a, i0), previsto), `${n1(soma(a, i0))} de ${n1(previsto)}: ${golpes(a, i0)}`);
  chefeFica("três passos", dosPassos, await compara(MORTEIRO, -1.5, previsto));
  await limpa();
  await prepara(MORTEIRO);
  parede("minecraft:stone");
  a = await boneco(5, -4.5);
  olha(em(5, 1.62, -4.5));
  await wait(6);
  i0 = danos.length;
  solta("tres_passos");
  await wait(60);
  check("três passos: parede na diagonal barra", soma(a, i0) === 0, n1(soma(a, i0)));
  parede("minecraft:air");
  await limpa();
  await prepara(MORTEIRO);
  // corredor baixo: teto a 3 blocos e parede no fundo
  for (let qx = -2; qx <= 2; qx++) for (let qz = -9; qz <= -3; qz++) bloco(qx, 2, qz, "minecraft:stone");
  for (let qx = -2; qx <= 2; qx++) for (let qy = 0; qy < 2; qy++) bloco(qx, qy, -3, "minecraft:stone");
  a = await boneco(0, -1);
  frente();
  await wait(6);
  passosTeste.estouros.length = 0;
  i0 = danos.length;
  solta("tres_passos");
  await wait(60);
  const q = passosTeste.estouros;
  check("três passos: em corredor baixo estoura onde bate", q.length === 3 && q.every((e) => e.y < base.y + 2 && e.z < base.z - 3), q.map((e) => `${n1(e.y - base.y)}/${n1(e.z - base.z)}`).join());
  check("três passos: nada atravessa a parede do fundo", soma(a, i0) === 0, golpes(a, i0));
  for (let qx = -2; qx <= 2; qx++) for (let qz = -9; qz <= -3; qz++) for (let qy = 0; qy <= 2; qy++) bloco(qx, qy, qz, "minecraft:air");
  await limpa();
  await prepara(MORTEIRO);
  passosTeste.estouros.length = 0;
  solta("tres_passos");
  await wait(3);
  tryDodge(p);
  await wait(60);
  check("três passos: esquiva no preparo cancela de graça", !emUso(p) && passosTeste.estouros.length === 0 && !r.cd.has("tres_passos"), `em uso ${!!emUso(p)}, estouros ${passosTeste.estouros.length}, recarga ${r.cd.has("tres_passos")}`);

  // ======================= saída e morte =======================
  await limpa();
  a = await boneco(0, -2);
  const outro = spawnSimulatedPlayer({ dimension: dim, ...em(0, 0, -7) }, "Sai" + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
  await wait(20);
  const od = getData(outro);
  od.equip = [];
  semRequisito.add(outro.id);
  outro.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack(RIFLE, 1));
  (outro as unknown as typeof s).lookAtLocation({ x: a.location.x, y: a.location.y + 1.1, z: a.location.z });
  await wait(6);
  vaporTeste.presas.clear();
  od.abilSel = { arma: "bobina_presa" };
  castSelected(outro);
  await wait(30);
  const tinha = vaporTeste.presas.has(outro.id);
  const oid = outro.id;
  (outro as unknown as { disconnect(): void }).disconnect();
  await wait(6);
  check("saída: a bobina vai embora com o dono", tinha && !vaporTeste.presas.has(oid), `tinha ${tinha}`);
  await limpa();
  await prepara(RIFLE);
  a = await boneco(0, -2);
  await trava(a);
  solta("bobina_presa");
  await wait(30);
  await prepara(MORTEIRO);
  solta("tres_passos");
  await wait(14);
  i0 = danos.length;
  passosTeste.estouros.length = 0;
  p.kill();
  await wait(60);
  check("morte: limpa a bobina e as granadas", !emUso(p) && !vaporTeste.presas.has(p.id) && passosTeste.estouros.length === 0 && soma(a, i0) === 0, `em uso ${!!emUso(p)}, presa ${vaporTeste.presas.has(p.id)}, estouros ${passosTeste.estouros.length}, golpes ${golpes(a, i0)}`);
  s.respawn?.();
  await wait(200);
  check("não sobra efeito no mundo", efeitos().length === 0, `${efeitos().length} ${efeitos().map((e) => e.typeId).join()}`);
  world.afterEvents.entityHurt.unsubscribe(ouve);
  semRequisito.delete(amigo.id);
  (amigo as unknown as { disconnect(): void }).disconnect();
  await limpa();
});
