/** Armas à distância, parte das regras (0.16.9): ponto, ritmo, cabeça, mãos, flechas e armas novas. scriptevent fendas:simdistancia2 */
import { BlockPermutation, Entity, EntityDamageCause, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { maoEsquerda, ocupaAsDuas } from "../build/scaling";
import { engrave } from "../build/memory";
import { abilitiesFor } from "../classes/abilities";
import { lastAct } from "../combat/anim";
import { cabecaDe, cabecaNaLinha } from "../combat/cabeca";
import { cliqueHooks } from "../combat/combat";
import { bocaVista, pesadoParaArpao, clicaGatilho, descarrega, dispara, distanciaTeste, flechaDaVez, soltaCorda, soltaFlecha, tiroTeste } from "../combat/distancia";
import { guardaTeste, estadoDe } from "../combat/guarda";
import { lockTarget, toggleLock } from "../combat/lockon";
import { definePvp } from "../combat/pvp";
import { getRT, maxSt, setClass } from "../combat/state";
import { PONTO, RITMO_RECARGA, TIROS } from "../combat/tiro_dados";
import { getData } from "../core/data";
import { health, log, norm, sub } from "../core/util";
import { tem as temEstado } from "../magia/estados";
import { onItemUse } from "../main";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simdistancia2]", n, x));
  const perto = (a: number, b: number, folga = 0.1) => Math.abs(a - b) <= folga;
  log("----- sim distancia2 começou -----");
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 960, 220, TEST_ZONE_Z + 500];
  const bonecos: Player[] = [];
  // quem fere os jogadores e quem aparece sem ser chamado: as falhas que vão e vêm têm de ter autor
  const lugar = (e: Entity) => `${(e.location.x - X).toFixed(1)}/${(e.location.y - Y).toFixed(1)}/${(e.location.z - Z).toFixed(1)}`;
  const feriu = world.afterEvents.entityHurt.subscribe((ev) => {
    try {
      if (!bonecos.some((b) => b.id === ev.hurtEntity.id)) return;
      const f = ev.damageSource.damagingEntity;
      log(`[quem] ${(ev.hurtEntity as Player).name} em ${lugar(ev.hurtEntity)} levou ${ev.damage.toFixed(1)} de ${ev.damageSource.cause}, autor ${f?.isValid ? `${f.typeId} em ${lugar(f)} marcas ${f.getTags().join(",")}` : "nenhum"}`);
    } catch {}
  });
  // creeper e enderman nasciam na plataforma, à noite, no meio da medida
  const nascia = world.gameRules.doMobSpawning;
  world.gameRules.doMobSpawning = false;
  for (const e of dim.getEntities({ location: { x: X, y: Y, z: Z }, maxDistance: 40, families: ["monster"] })) if (!e.hasTag("fendas_teste")) e.remove();
  const vistos = new Set<string>();
  const ronda = system.runInterval(() => {
    try {
      for (const e of dim.getEntities({ location: { x: X, y: Y, z: Z }, maxDistance: 26 })) {
        if (vistos.has(e.id) || e.typeId === "minecraft:player" || e.hasTag("fendas_teste") || !e.getComponent("minecraft:health")) continue;
        vistos.add(e.id);
        log(`[intruso] ${e.typeId} em ${lugar(e)} marcas ${e.getTags().join(",")}`);
      }
    } catch {}
  }, 5);
  try {
    await withArea(dim, "simdist2", { x: X - 20, y: Y - 2, z: Z - 20 }, { x: X + 20, y: Y + 10, z: Z + 20 }, async () => {
      await wait(20);
      const chao = () => {
        for (let x = -16; x <= 16; x++) for (let z = -16; z <= 16; z++) {
          dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
          for (let y = 0; y < 4; y++) dim.getBlock({ x: X + x, y: Y + y, z: Z + z })?.setType("minecraft:air");
        }
      };
      chao();
      const nasce = async (nome: string, x: number, z: number) => {
        const s = spawnSimulatedPlayer({ dimension: dim, x: X + x, y: Y, z: Z + z }, nome + (system.currentTick % 1000), GameMode.Survival);
        const p = s as unknown as Player;
        bonecos.push(p);
        await wait(20);
        setClass(p, "guerreiro");
        p.getComponent("minecraft:inventory")!.container.clearAll();
        return { s, p };
      };
      const { s, p } = await nasce("Atirador", 0.5, -9.5);
      const d = getData(p);
      const r = getRT(p);
      d.attr.for = d.attr.des = d.attr.int = 10;
      const eq = p.getComponent("minecraft:equippable")!;
      const inv = p.getComponent("minecraft:inventory")!.container;
      p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
      const casa = { x: X + 0.5, y: Y, z: Z - 9.5 };
      const conta = (id: string, q: Player = p) => {
        const c = q.getComponent("minecraft:inventory")!.container;
        let n = 0;
        for (let i = 0; i < c.size; i++) if (c.getItem(i)?.typeId === id) n += c.getItem(i)!.amount;
        return n;
      };
      const descansa = (q: Player = p) => {
        const rt = getRT(q);
        Object.assign(rt, { st: maxSt(getData(q)), exhaustedUntil: 0, folegoEm: 0, livreEm: 0, dodgeUntil: 0 });
        rt.cd.clear();
        distanciaTeste.proximo.delete(q.id);
        distanciaTeste.ultimoClique.delete(q.id);
      };
      /** esvazia a mochila e põe a arma na mão (a munição vem depois, para não cair em cima da arma) */
      const poe = async (item: string, cinza?: string) => {
        inv.clearAll();
        eq.setEquipment(EquipmentSlot.Offhand, undefined);
        const it = new ItemStack(item, 1);
        if (cinza) engrave(it, cinza, cinza);
        p.selectedSlotIndex = 0;
        eq.setEquipment(EquipmentSlot.Mainhand, it);
        if (lockTarget(p)) toggleLock(p);
        tiroTeste.recarga.delete(p.id);
        p.teleport(casa);
        descansa();
        await wait(4);
      };
      const alvos: Entity[] = [];
      const novo = async (z = -2, x = 0): Promise<Entity> => {
        const e = spawnMob(dim, "sentinela", { x: X + 0.5 + x, y: Y, z: Z + z }, { tag: "fendas_teste" })!;
        e.addEffect("slowness", 20000, { amplifier: 250, showParticles: false });
        alvos.push(e);
        await wait(8);
        return e;
      };
      const some = async () => {
        for (const e of alvos.splice(0)) if (e.isValid) e.remove();
        await wait(14);
      };
      const hp = (e: Entity) => (e.isValid ? (health(e)?.currentValue ?? 0) : 0) * Number(e.getDynamicProperty("fendas:hpmul") ?? 1);
      /** o empurrão tira o boneco do lugar: volta, cura e só então mede */
      const volta = async (e: Entity, z = -2, x = 0) => {
        e.clearVelocity();
        e.teleport({ x: X + 0.5 + x, y: Y, z: Z + z });
        health(e)!.resetToMaxValue();
        await wait(12);
      };
      const olha = (e: Entity, alto = 0.9) => s.lookAtLocation({ x: e.location.x, y: e.location.y + alto, z: e.location.z });
      const mede = async (e: Entity, f: () => void, t: number) => {
        const h0 = hp(e);
        f();
        await wait(t);
        return h0 - hp(e);
      };

      // ================= soltar no ponto =================
      {
        const id = "fendas:arco_longo";
        const T = TIROS[id];
        await poe(id);
        const e = await novo(-2);
        inv.addItem(new ItemStack("minecraft:arrow", 16));
        const tiro = async (ticks: number) => {
          await volta(e);
          descansa();
          olha(e);
          await wait(4);
          return mede(e, () => void soltaCorda(p, id, ticks), 14);
        };
        const antes = await tiro(T.puxa! - 4);
        const abre = await tiro(T.puxa!);
        const fim = await tiro(T.puxa! + PONTO.dura - 1);
        const fora = await tiro(T.puxa! + PONTO.dura);
        check("ponto: no começo da janela é mais forte", perto(abre / fora, PONTO.dano, 0.08), `${abre.toFixed(1)} x ${fora.toFixed(1)}`);
        check("ponto: o último tick da janela ainda vale", perto(fim / fora, PONTO.dano, 0.08), fim.toFixed(1));
        check("ponto: antes da hora sai fraco, sem bônus", antes < fora * 0.95 && antes > 0, antes.toFixed(1));
        // segurar o botão: o longo cansa depois da janela, o de roldanas não; nenhum zera
        const segura = async (arco: string) => {
          await poe(arco);
          inv.addItem(new ItemStack("minecraft:arrow", 4));
          s.useItemInSlot(0);
          await wait(TIROS[arco].puxa! + PONTO.dura + 30);
          const st = r.st;
          s.stopUsingItem();
          await wait(6);
          return st;
        };
        const longo = await segura(id);
        check("segurar cheio cansa o arco comum do mod", longo < maxSt(d) - 3 && longo > 0, longo.toFixed(1));
        const rold = await segura("fendas:arco_roldanas");
        check("o Arco de Roldanas segura sem cansar", rold >= maxSt(d) - 0.1, rold.toFixed(1));
        check("soltar o botão solta a flecha", lastAct.get(p.id) === "ar_solta");
        await some();
        await poe("fendas:arco_roldanas");
        const e2 = await novo(-2);
        inv.addItem(new ItemStack("minecraft:arrow", 8));
        const rold1 = async (ticks: number) => {
          await volta(e2);
          descansa();
          olha(e2);
          await wait(4);
          return mede(e2, () => void soltaCorda(p, "fendas:arco_roldanas", ticks), 14);
        };
        const na = await rold1(TIROS["fendas:arco_roldanas"].puxa!);
        const dep = await rold1(TIROS["fendas:arco_roldanas"].puxa! + 40);
        check("roldanas: sem bônus de ponto", na > 0 && perto(na / dep, 1, 0.08), `${na.toFixed(1)} x ${dep.toFixed(1)}`);
        await some();
      }

      // ================= recarga com ritmo =================
      {
        const id = "fendas:mosquete";
        const T = TIROS[id];
        const comeca = async () => {
          await poe(id);
          inv.addItem(new ItemStack("fendas:bala_chumbo", 8));
          tiroTeste.carga.set(tiroTeste.k(p, id), 0);
          clicaGatilho(p, id);
          return tiroTeste.recarga.get(p.id)!;
        };
        let x = await comeca();
        check("ritmo: sem clicar, a recarga é a de sempre", !!x && x.total === T.recarga && x.fim - x.t0 === T.recarga, `${x?.total}`);
        await wait(T.recarga! - 2);
        check("ritmo: sem clicar, não acaba antes", tiroTeste.recarga.has(p.id));
        await wait(4);
        check("ritmo: sem clicar, acaba na hora", !tiroTeste.recarga.has(p.id) && tiroTeste.carga.get(tiroTeste.k(p, id)) === 1 && conta("fendas:bala_chumbo") === 7);
        x = await comeca();
        await wait(x.ini + 2);
        const antes = x.fim;
        clicaGatilho(p, id);
        const curto = x.fim;
        check("ritmo: na janela, encurta", curto < antes - 6, `faltava ${antes - system.currentTick}, ficou ${curto - system.currentTick}`);
        await wait(2);
        clicaGatilho(p, id);
        check("ritmo: uma tentativa só", x.fim === curto);
        await wait(12);
        check("ritmo: o acerto recarrega de fato", !tiroTeste.recarga.has(p.id) && tiroTeste.carga.get(tiroTeste.k(p, id)) === 1 && conta("fendas:bala_chumbo") === 7);
        x = await comeca();
        await wait(8);
        const f0 = x.fim;
        clicaGatilho(p, id);
        check("ritmo: fora da janela, atrasa um pouco", x.fim - f0 === Math.max(RITMO_RECARGA.atrasoMin, Math.round(x.total * RITMO_RECARGA.atraso)), `+${x.fim - f0}`);
        await wait(x.ini - 6);
        const f1 = x.fim;
        clicaGatilho(p, id);
        check("ritmo: errou, a janela não vale mais", x.fim === f1);
        x = await comeca();
        await wait(x.ini + RITMO_RECARGA.dura);
        const f2 = x.fim;
        clicaGatilho(p, id);
        check("ritmo: depois da janela também atrasa", x.fim > f2);
        for (const passo of [2, 7]) {
          x = await comeca();
          const f = x.fim;
          for (let t = passo; t < T.recarga!; t += passo) {
            await wait(passo);
            if (tiroTeste.recarga.get(p.id) === x) clicaGatilho(p, id);
          }
          check(`ritmo: clicar sem parar (a cada ${passo}) nunca encurta`, x.fim >= f, `${x.fim - f}`);
        }
        await comeca();
        await poe("fendas:pistola");
        check("trocar de arma interrompe a recarga", !tiroTeste.recarga.has(p.id));
      }

      // ================= tiro na cabeça =================
      {
        const id = "fendas:mosquete";
        await poe(id);
        const e = await novo(-2);
        const c = cabecaDe(e)!;
        const alto = (c.de + c.ate) / 2;
        const tiro = async (y: number, mira = true) => {
          await volta(e);
          descansa();
          if (mira) olha(e, y);
          await wait(4);
          tiroTeste.carga.set(tiroTeste.k(p, id), 1);
          tiroTeste.recarga.delete(p.id);
          return mede(e, () => void dispara(p, id), 8);
        };
        const corpo = await tiro(0.9);
        const cab = await tiro(alto);
        check("cabeça com arma de fogo", perto(cab / corpo, 1.4, 0.08), `${cab.toFixed(1)} x ${corpo.toFixed(1)}`);
        await volta(e);
        olha(e, alto);
        await wait(4);
        toggleLock(p);
        await wait(4);
        const preso = await tiro(alto, false);
        check("com a mira travada não há cabeça de graça", !!lockTarget(p) && perto(preso / corpo, 1, 0.08), `${preso.toFixed(1)}`);
        toggleLock(p);
        e.addTag("fendas_nomeado");
        const forte = await tiro(alto);
        check("cabeça em inimigo forte vale menos", perto(forte / corpo, 1.2, 0.08), `${forte.toFixed(1)}`);
        e.removeTag("fendas_nomeado");
        await some();
        await poe("fendas:arco_longo");
        const a = await novo(-2);
        inv.addItem(new ItemStack("minecraft:arrow", 8));
        const flecha = async (y: number) => {
          await volta(a);
          descansa();
          olha(a, y);
          await wait(4);
          return mede(a, () => void soltaFlecha(p, "fendas:arco_longo", 1), 14);
        };
        const fc = await flecha(0.9);
        const fk = await flecha(alto + 0.15); // a flecha cai um pouco no caminho
        check("cabeça com flecha", perto(fk / fc, 1.4, 0.08), `${fk.toFixed(1)} x ${fc.toFixed(1)}`);
        await some();
        const aranha = dim.spawnEntity("minecraft:spider", { x: X + 0.5, y: Y, z: Z });
        aranha.addTag("fendas_teste");
        alvos.push(aranha);
        check("sem cabeça clara, sem bônus", !cabecaDe(aranha) && !cabecaNaLinha(aranha, { x: X + 0.5, y: Y + 0.5, z: Z - 5 }, { x: 0, y: 0, z: 1 }));
        await some();
      }

      // ================= mãos =================
      {
        const vale = async (id: string) => {
          await poe(id);
          eq.setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:escudo_cavaleiro", 1));
          return !!maoEsquerda(p);
        };
        for (const id of ["fendas:mosquete", "fendas:bacamarte", "fendas:rifle_bobina", "fendas:repetidor", "fendas:orgao", "fendas:arpao_vapor", "fendas:morteiro_mao", "fendas:besta_manivela", "minecraft:crossbow", "fendas:arco_roldanas"])
          check(`duas mãos: ${id}`, !(await vale(id)) && ocupaAsDuas(new ItemStack(id, 1)));
        for (const id of ["fendas:pistola", "fendas:revolver_engrenagens"]) check(`uma mão, combina com escudo: ${id}`, await vale(id));
        const cinza = async (id: string, arte: string) => {
          await poe(id, arte);
          return abilitiesFor(p).some((a) => a.id === arte);
        };
        check("Cinza de arco na Besta e no de Roldanas", (await cinza("fendas:besta_manivela", "leque_flechas")) && (await cinza("fendas:arco_roldanas", "leque_flechas")));
        check("Cinza de arma de fogo no revólver, arpão e morteiro", (await cinza("fendas:revolver_engrenagens", "bala_explosiva")) && (await cinza("fendas:arpao_vapor", "tiro_certeiro")) && (await cinza("fendas:morteiro_mao", "mao_ligeira")));
      }

      // ================= flechas especiais =================
      {
        const id = "fendas:arco_longo";
        await poe(id);
        const e = await novo(-2);
        inv.setItem(1, new ItemStack("fendas:flecha_fogo", 3));
        inv.setItem(2, new ItemStack("minecraft:arrow", 3));
        inv.setItem(3, new ItemStack("fendas:flecha_gelo", 3));
        check("vale a primeira flecha da barra", flechaDaVez(p)?.tipo === "fogo" && flechaDaVez(p)?.n === 3);
        const atira = async (alvo: Entity) => {
          await volta(alvo);
          descansa();
          olha(alvo);
          await wait(4);
          return mede(alvo, () => void soltaFlecha(p, id, 1), 8);
        };
        const fogo = await atira(e);
        check("flecha de fogo fere e queima", fogo > 0 && temEstado(e, "chamas"), fogo.toFixed(1));
        check("gasta a especial, não a comum", conta("fendas:flecha_fogo") === 2 && conta("minecraft:arrow") === 3);
        inv.setItem(1, undefined);
        check("sem a primeira, vale a seguinte", flechaDaVez(p)?.tipo === "comum");
        inv.setItem(2, undefined);
        e.extinguishFire(false);
        await wait(70);
        await atira(e);
        check("flecha de gelo deixa lento", temEstado(e, "gelado") && conta("fendas:flecha_gelo") === 2);
        await some();
        const chefe = await novo(-2);
        chefe.addTag("fendas_nomeado");
        await atira(chefe);
        check("gelo nunca congela chefe nem forte", !temEstado(chefe, "congelado"));
        await some();
        const comum = await novo(-2);
        const forte = await novo(-2, 1.5);
        forte.addTag("fendas_nomeado");
        inv.setItem(3, new ItemStack("fendas:flecha_fumaca", 2));
        const antesBlocos = JSON.stringify([0, 1, 2].map((y) => dim.getBlock({ x: X, y: Y + y, z: Z - 2 })?.typeId));
        await atira(comum);
        check("fumaça: o comum perde a visão", distanciaTeste.naNevoa(comum));
        check("fumaça: o forte não", !distanciaTeste.naNevoa(forte));
        check("fumaça não mexe em bloco", JSON.stringify([0, 1, 2].map((y) => dim.getBlock({ x: X, y: Y + y, z: Z - 2 })?.typeId)) === antesBlocos);
        await wait(90);
        check("fumaça: acaba", !distanciaTeste.nevoas.length && !distanciaTeste.naNevoa(comum));
        await some();
        await poe(id);
        check("sem flecha nenhuma não atira", !soltaFlecha(p, id, 1));
      }

      // ================= besta =================
      {
        const id = "fendas:besta_manivela";
        const T = TIROS[id];
        await poe(id);
        const e = await novo(-2);
        inv.setItem(1, new ItemStack("minecraft:arrow", 20));
        olha(e);
        await wait(4);
        tiroTeste.carga.set(tiroTeste.k(p, id), 0);
        dispara(p, id);
        await wait(T.recarga! + 4);
        check("besta: a recarga gasta seis flechas", tiroTeste.carga.get(tiroTeste.k(p, id)) === 6 && conta("minecraft:arrow") === 14, `${conta("minecraft:arrow")}`);
        await volta(e);
        olha(e);
        await wait(4);
        const dano = await mede(e, () => void s.useItemInSlot(0), 30);
        s.stopUsingItem();
        const sobrou = tiroTeste.carga.get(tiroTeste.k(p, id)) ?? 0;
        check("besta: segurar solta vários virotes", sobrou <= 3 && dano > T.dano * 2, `sobraram ${sobrou}, dano ${dano.toFixed(1)}`);
        await some();
      }

      // ================= revólver =================
      {
        const id = "fendas:revolver_engrenagens";
        const T = TIROS[id];
        await poe(id);
        const e = await novo(-6.5);
        const clica = () => cliqueHooks.some((h) => h(p));
        const carrega = () => tiroTeste.carga.set(tiroTeste.k(p, id), 6);
        carrega();
        await volta(e, -6.5);
        olha(e);
        await wait(4);
        const um = await mede(e, () => void dispara(p, id), 10);
        check("revólver: um tiro gasta uma bala", um > 0 && tiroTeste.carga.get(tiroTeste.k(p, id)) === 5, um.toFixed(1));
        eq.setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:escudo_cavaleiro", 1));
        check("em pé, o ataque não descarrega", !clica() && tiroTeste.carga.get(tiroTeste.k(p, id)) === 5);
        s.isSneaking = true;
        descansa();
        await wait(14);
        check("agachado, o escudo está erguido", guardaTeste.atualiza(p).erguido);
        onItemUse(p, id);
        await wait(3);
        check("agachado + usar continua sendo da técnica", tiroTeste.carga.get(tiroTeste.k(p, id)) === 5);
        estadoDe(p).respostaAte = system.currentTick + 10;
        check("logo depois de defender, o ataque é do escudo", !clica());
        estadoDe(p).respostaAte = 0;
        carrega();
        await volta(e, -6.5);
        olha(e);
        await wait(4);
        let pegou = false;
        const seis = await mede(e, () => void (pegou = clica()), 14);
        check("agachado + atacar descarrega o tambor", pegou && tiroTeste.carga.get(tiroTeste.k(p, id)) === 0 && seis > um * 3.5, `${seis.toFixed(1)} contra ${um.toFixed(1)}`);
        await wait(30);
        check("depois do tambor, recarrega sem bala = não", !tiroTeste.recarga.has(p.id));
        eq.setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:artefato_arcano", 1));
        check("com artefato na outra mão, o ataque é dele", cliqueHooks.length > 0 && !descarrega(p, id));
        s.isSneaking = false;
        await some();
      }

      // ================= arpão =================
      {
        const id = "fendas:arpao_vapor";
        const T = TIROS[id];
        const dist = (e: Entity) => Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z);
        const lanca = async (e: Entity, z: number) => {
          await poe(id);
          e.teleport({ x: X + 0.5, y: Y, z: Z + z });
          health(e)!.resetToMaxValue();
          await wait(12);
          olha(e);
          await wait(4);
          tiroTeste.carga.set(tiroTeste.k(p, id), 1);
          const h0 = hp(e);
          const saiu = dispara(p, id);
          return { saiu, dano: () => h0 - hp(e) };
        };
        const leve = await novo(1.5);
        let a = await lanca(leve, 1.5);
        check("arpão: recarga longa, não sai outro", a.saiu && !dispara(p, id) && T.recarga! >= 100);
        await wait(40);
        check("arpão: o comum leve vem até perto", a.dano() > 0 && dist(leve) < 3.2, `${dist(leve).toFixed(1)} blocos, ${a.dano().toFixed(1)}`);
        check("arpão: quem atirou fica no lugar", Math.hypot(p.location.x - casa.x, p.location.z - casa.z) < 1.5, `andou ${(p.location.x - casa.x).toFixed(1)}/${(p.location.z - casa.z).toFixed(1)}, alvo z ${(leve.location.z - Z).toFixed(1)}, pesado? ${pesadoParaArpao(leve)}`);
        await some();
        const pesado = await novo(1.5);
        pesado.addTag("fendas_nomeado");
        const vida = health(p)!.currentValue;
        a = await lanca(pesado, 1.5);
        const giro = p.getRotation().y;
        await wait(40);
        check("arpão: no pesado, quem vai é o jogador", dist(pesado) < 4 && Math.abs(pesado.location.z - (Z + 1.5)) < 1.5, `${dist(pesado).toFixed(1)} blocos`);
        check("arpão: a câmera não gira", Math.abs(p.getRotation().y - giro) < 3, `${(p.getRotation().y - giro).toFixed(1)}`);
        await wait(30);
        check("arpão: sem dano ao chegar", health(p)!.currentValue >= vida);
        p.teleport(casa);
        await some();
        // queda durante o puxão
        distanciaTeste.semQueda.set(p.id, system.currentTick + 40);
        p.removeEffect("resistance");
        const h0 = health(p)!.currentValue;
        p.applyDamage(5, { cause: EntityDamageCause.fall });
        check("arpão: sem dano de queda", health(p)!.currentValue >= h0);
        p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
        distanciaTeste.semQueda.delete(p.id);
        // parede
        const atras = await novo(1.5);
        atras.addTag("fendas_nomeado");
        const pedra = BlockPermutation.resolve("minecraft:stone");
        for (let x = -3; x <= 3; x++) for (let y = 0; y < 4; y++) dim.getBlock({ x: X + x, y: Y + y, z: Z - 4 })!.setPermutation(pedra);
        a = await lanca(atras, 1.5);
        await wait(40);
        check("arpão: não atravessa parede", a.dano() === 0 && p.location.z < Z - 4, `z ${(p.location.z - Z).toFixed(1)}`);
        chao();
        await some();
        // amigo na linha
        const amigo = await nasce("Amigo", 0.5, -4.5);
        definePvp(amigo.p, false);
        definePvp(p, false);
        const longe = await novo(1.5);
        longe.addTag("fendas_nomeado");
        const va = health(amigo.p)!.currentValue;
        a = await lanca(longe, 1.5);
        const onde = { ...amigo.p.location };
        await wait(12);
        check("arpão: amigo na linha não é puxado nem ferido", health(amigo.p)!.currentValue >= va && Math.hypot(amigo.p.location.x - onde.x, amigo.p.location.z - onde.z) < 0.6, `vida ${va} -> ${health(amigo.p)!.currentValue}, andou ${(amigo.p.location.x - onde.x).toFixed(2)}/${(amigo.p.location.z - onde.z).toFixed(2)}, atirador z ${(p.location.z - Z).toFixed(1)}`);
        await some();
        await poe(id);
        tiroTeste.carga.set(tiroTeste.k(p, id), 1);
        dispara(p, id);
        await poe("fendas:pistola");
        check("arpão: trocar de arma recolhe", !distanciaTeste.arpoando.has(p.id));

        // ================= morteiro =================
        const M = "fendas:morteiro_mao";
        await poe(M);
        const grupo = [await novo(-1), await novo(-1, 1.6), await novo(-1, -1.6)];
        amigo.p.teleport({ x: X + 0.5, y: Y, z: Z });
        await wait(12);
        olha(grupo[0]);
        await wait(4);
        toggleLock(p);
        await wait(4);
        inv.setItem(1, new ItemStack("fendas:bala_chumbo", 6));
        tiroTeste.carga.set(tiroTeste.k(p, M), 0);
        dispara(p, M);
        await wait(TIROS[M].recarga! + 4);
        check("morteiro: cada granada custa duas balas", conta("fendas:bala_chumbo") === 4 && tiroTeste.carga.get(tiroTeste.k(p, M)) === 1, `${conta("fendas:bala_chumbo")}`);
        for (const [i, e] of grupo.entries()) await volta(e, -1, [0, 1.6, -1.6][i]);
        const vidas = grupo.map(hp);
        const [meu, dele] = [health(p)!.currentValue, health(amigo.p)!.currentValue];
        const piso = () => [-2, -1, 0, 1, 2].map((x) => dim.getBlock({ x: X + x, y: Y - 1, z: Z - 1 })?.typeId).join();
        const antes = piso();
        const foi = dispara(p, M);
        log(`[mede] morteiro saiu ${foi}, carga ${tiroTeste.carga.get(tiroTeste.k(p, M))}, st ${getRT(p).st.toFixed(1)}, alvo ${lockTarget(p)?.typeId}, no ar ${distanciaTeste.granadas.length}`);
        for (let i = 0; i < 24; i++)
          system.runTimeout(() => {
            const g = distanciaTeste.granadas[0];
            if (g) log(`[mede] granada t${i} ${(g.pos.x - X).toFixed(1)}/${(g.pos.y - Y).toFixed(1)}/${(g.pos.z - Z).toFixed(1)} explode ${g.explode !== undefined}; bonecos ${grupo.map((e) => (e.isValid ? `${(e.location.x - X).toFixed(1)}/${(e.location.z - Z).toFixed(1)}` : "sumiu")).join(" ")}`);
          }, i);
        await wait(8);
        check("morteiro: é lento, ninguém se feriu ainda", grupo.every((e, i) => hp(e) >= vidas[i]));
        await wait(52);
        const feridos = grupo.map((e, i) => vidas[i] - hp(e));
        check("morteiro: fere o grupo", feridos.every((x) => x > 0), feridos.map((x) => x.toFixed(1)).join(" "));
        check("morteiro: não fere aliado nem quem atirou", health(amigo.p)!.currentValue >= dele && health(p)!.currentValue >= meu);
        check("morteiro: não quebra bloco", piso() === antes && antes.split(",").every((x) => x === "minecraft:stone"));
        toggleLock(p);
        await some();

        // ================= morrer e sair no meio =================
        const q = amigo.p;
        const rq = getRT(q);
        const prepara = async () => {
          const c = q.getComponent("minecraft:inventory")!.container;
          c.clearAll();
          q.selectedSlotIndex = 0;
          q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack(M, 1));
          descansa(q);
          rq.st = maxSt(getData(q));
          await wait(4);
          tiroTeste.carga.set(tiroTeste.k(q, M), 1);
          dispara(q, M);
          distanciaTeste.puxando.set(q.id, { t0: system.currentTick, id: "fendas:arco_longo" });
          distanciaTeste.semQueda.set(q.id, system.currentTick + 100);
        };
        const sobra = () => distanciaTeste.puxando.has(q.id) || tiroTeste.recarga.has(q.id) || distanciaTeste.semQueda.has(q.id) || distanciaTeste.arpoando.has(q.id) || distanciaTeste.granadas.some((g) => g.dono.id === q.id);
        await prepara();
        q.kill();
        await wait(6);
        check("morrer no meio não deixa nada", !sobra(), `vida ${q.isValid ? health(q)?.currentValue : "inválido"}, puxando ${distanciaTeste.puxando.has(q.id)}, recarga ${tiroTeste.recarga.has(q.id)}, queda ${distanciaTeste.semQueda.has(q.id)}, arpão ${distanciaTeste.arpoando.has(q.id)}, granadas ${distanciaTeste.granadas.length}`);
        (q as unknown as { respawn?: () => void }).respawn?.();
        await wait(20);
        await prepara();
        const id2 = q.id;
        (q as unknown as { disconnect(): void }).disconnect();
        bonecos.splice(bonecos.indexOf(q), 1);
        await wait(10);
        check("sair no meio não deixa nada", !distanciaTeste.puxando.has(id2) && !distanciaTeste.semQueda.has(id2) && !distanciaTeste.granadas.some((g) => g.dono.id === id2) && ![...tiroTeste.carga.keys()].some((k) => k.startsWith(id2 + "|")));
      }
      // o tiro é visto saindo da arma: quem atira (câmera padrão) na linha de visada; os outros, no cano junto do corpo
      for (const id of ["fendas:mosquete", "fendas:revolver_engrenagens", "fendas:besta_manivela"]) {
        const v = bocaVista(p, id);
        const l = p.location;
        const doCorpo = Math.hypot(v.outros.x - l.x, v.outros.z - l.z);
        const olho = p.getHeadLocation();
        const olha = p.getViewDirection();
        const w = sub(v.dono, olho);
        const frente = w.x * olha.x + w.y * olha.y + w.z * olha.z;
        check(`${id}: o clarão nasce na arma e à frente`, doCorpo < 2.6 && v.outros.y - l.y > 0.4 && v.outros.y - l.y < 2.4 && frente > 0.6 && frente < 3.2, `outros a ${doCorpo.toFixed(2)}, dono à frente ${frente.toFixed(2)}`);
      }
      await wait(110);
      const t = distanciaTeste;
      check("nada sobrando", !t.noAr.size && !t.granadas.length && !t.arpoando.size && !t.nevoas.length, `flechas ${t.noAr.size}, granadas ${t.granadas.length}, arpões ${t.arpoando.size}, nuvens ${t.nevoas.length}`);
      chao();
    });
  } catch (e) {
    fails++;
    log("ERRO [simdistancia2]", String(e), (e as Error).stack ?? "");
  }
  try {
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 48 })) e.remove();
    for (const b of bonecos) (b as unknown as { disconnect(): void }).disconnect();
  } catch {}
  world.afterEvents.entityHurt.unsubscribe(feriu);
  system.clearRun(ronda);
  world.gameRules.doMobSpawning = nascia;
  log(`===== SIM (distancia2) ${fails ? "FALHOU" : "OK"} =====`);
  if (fails) log("[simdistancia2] falhas:", String(fails));
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simdistancia2") void run();
});
