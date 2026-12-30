/** 0.16.7: escudos. Sonda do escudo do próprio jogo, frente e costas, cada escudo, parry e janela, chefe, contra-ataque,
 *  só esquiva, projétil, guarda quebrada, resposta, carga, especiais, duas mãos, PvP, morrer e sair no meio.
 *  scriptevent fendas:simguarda (SÓ no mundo de teste). Linhas "[sonda]" são medição, não passam nem falham. */
import { Entity, EntityHurtBeforeEvent, EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { LookDuration, SimulatedPlayer } from "@minecraft/server-gametest";
import { catalystFor, maoEsquerda, maoEsquerdaReal } from "../build/scaling";
import { actNow, lastAct } from "../combat/anim";
import { forgetMarks, getMarks, posturaBase } from "../combat/combat";
import { CARGA } from "../combat/golpes";
import { escudoDe, estadoDe, guardaTeste, impede } from "../combat/guarda";
import { CONTRA, ESCUDOS, GUARDA, LUA, PORTAO, escudoDeTeste, golpe, guardaGancho, guardas } from "../combat/guarda_dados";
import { modeloTeste } from "../combat/guarda_modelo";
import { getRT, maxMp, maxSt } from "../combat/state";
import { definePvp } from "../combat/pvp";
import { getData } from "../core/data";
import { dealDamage, health, log, now } from "../core/util";
import { TAG_GUARDA } from "../world/academia";
import { ate, palco, wait } from "./reitor_util";

const TAG = "fendas_teste";
const DANO = 10;

async function run() {
  await palco("guarda", 1500, async ({ dim, c, novo, check }) => {
    const aviso = (t: string) => log("AVISO [simguarda]", t);
    const p = await novo("Escudeiro", 0, 0);
    p.addTag(TAG);
    const sim = p as unknown as SimulatedPlayer;
    const eq = p.getComponent("minecraft:equippable")!;
    const inv = p.getComponent("minecraft:inventory")!.container!;
    inv.clearAll();
    p.selectedSlotIndex = 0;
    const mao = (id?: string) => eq.setEquipment(EquipmentSlot.Mainhand, id ? new ItemStack(id, 1) : undefined);
    const outra = (id?: string) => eq.setEquipment(EquipmentSlot.Offhand, id ? new ItemStack(id, 1) : undefined);
    const existe = (id: string) => {
      try {
        new ItemStack(id, 1);
        return true;
      } catch {
        return false;
      }
    };
    /** põe o escudo; sem o item (antes da junção com os modelos) vale o do jogo com os números trocados */
    const escudo = (id: string) => {
      escudoDeTeste.delete(p.id);
      if (existe(id)) return outra(id);
      escudoDeTeste.set(p.id, id);
      outra("minecraft:shield");
    };

    // ---- o que chegou: registrado depois do mod, então já é o resultado das regras ----
    let visto: { dano: number; cancelado: boolean; bruto: number } | undefined;
    const noBoneco = new Map<string, number>();
    const antes = world.beforeEvents.entityHurt.subscribe((ev: EntityHurtBeforeEvent) => {
      if (ev.hurtEntity.id === p.id) visto = { dano: ev.cancel ? 0 : ev.damage, cancelado: ev.cancel, bruto: ev.damage };
      else noBoneco.set(ev.hurtEntity.id, ev.cancel ? 0 : ev.damage);
    });
    let depoisDisparou = 0;
    const depoisEv = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === p.id && depoisDisparou++));

    const bonecos: Entity[] = [];
    const limpa = () => bonecos.splice(0).forEach((e) => e.isValid && (forgetMarks(e.id), e.remove()));
    const olha = (dz = 4) => sim.lookAtLocation({ x: c.x, y: c.y + 1.5, z: p.location.z + dz }, LookDuration.Continuous);
    /** boneco parado na frente (dz > 0) ou nas costas */
    const boneco = async (dz = 2, kind?: string, manso = true) => {
      limpa();
      const e = dim.spawnEntity("minecraft:husk", { x: c.x, y: c.y, z: c.z + dz });
      e.addTag(TAG);
      e.addTag(TAG_GUARDA); // o palco varre monstro sem marca
      e.setDynamicProperty("fendas:postmax", 300);
      if (kind) e.setDynamicProperty("fendas:kind", kind);
      if (manso) {
        e.addEffect("slowness", 4000, { amplifier: 250, showParticles: false });
        e.addEffect("weakness", 4000, { amplifier: 250, showParticles: false });
      }
      e.addEffect("resistance", 4000, { amplifier: 0, showParticles: false });
      bonecos.push(e);
      await wait(8);
      return e;
    };
    const cura = () => health(p)!.resetToMaxValue();
    const volta = async () => {
      p.teleport(c);
      olha();
      cura();
      await wait(6);
    };
    const solta = async (t = GUARDA.reergue + 6) => {
      p.isSneaking = false;
      await wait(t);
    };
    const folego = () => {
      const r = getRT(p);
      r.st = maxSt(getData(p));
      r.exhaustedUntil = 0;
      r.folegoEm = 0;
      r.livreEm = 0;
      r.lastSwingTick = -999;
      r.dodgeUntil = 0;
      r.slideUntil = 0;
      actNow.delete(p.id);
      estadoDe(p).quebradoAte = 0;
    };
    /** aperta o agachar e espera `t` ticks erguido */
    const ergue = async (t = 20) => {
      await solta();
      folego();
      olha();
      p.isSneaking = true;
      await wait(t);
    };
    /** um golpe no jogador; devolve o dano que passou e a vida e o fôlego gastos */
    const leva = async (de: Entity | undefined, marca = "", causa = "entityAttack", dano = DANO) => {
      cura();
      const v0 = health(p)!.currentValue;
      const st0 = getRT(p).st;
      visto = undefined;
      golpe(marca, () => dealDamage(p, dano, de, causa));
      const st = st0 - getRT(p).st;
      const perdeuNa = v0 - health(p)!.currentValue;
      await wait(14);
      return { dano: (visto as { dano: number } | undefined)?.dano ?? perdeuNa, viu: !!visto, st, vida: perdeuNa };
    };
    const perto = (a: number, b: number, folga = 0.35) => Math.abs(a - b) <= folga;
    const n = (x: number) => x.toFixed(2);

    mao("minecraft:iron_sword");
    await volta();

    // ================= sonda: o escudo do jogo, sem o mod agir =================
    guardaTeste.parados.add(p.id);
    escudoDeTeste.delete(p.id);
    const sonda = async (nome: string, dz: number, como: "script" | "nativo" | "flecha", descanso = false) => {
      await solta(10);
      p.teleport(c);
      olha();
      outra("minecraft:shield");
      const e = await boneco(como === "nativo" ? Math.sign(dz) * 6 : dz, undefined, true);
      p.isSneaking = true;
      await wait(30);
      if (descanso)
        for (const cat of ["shield", "minecraft:shield"])
          try {
            p.startItemCooldown(cat, 100);
            log(`[sonda] startItemCooldown("${cat}") aceito`);
          } catch (x) {
            log(`[sonda] startItemCooldown("${cat}") recusado: ${String(x)}`);
          }
      cura();
      visto = undefined;
      depoisDisparou = 0;
      const v0 = health(p)!.currentValue;
      const gasto = () => {
        try {
          return eq.getEquipment(EquipmentSlot.Offhand)?.getComponent("minecraft:durability")?.damage ?? -1;
        } catch {
          return -2; // o jogo não informa
        }
      };
      const d0 = gasto();
      if (como === "script") dealDamage(p, DANO, e, "entityAttack");
      else if (como === "flecha") {
        const a = dim.spawnEntity("minecraft:arrow", { x: c.x, y: c.y + 1.2, z: c.z + dz });
        const pr = a.getComponent("minecraft:projectile") as unknown as { owner?: Entity; shoot(v: object): void } | undefined;
        if (pr) {
          pr.owner = e;
          pr.shoot({ x: 0, y: 0.05, z: -Math.sign(dz) * 1.6 });
        }
        await ate(() => !!visto || depoisDisparou > 0, 30);
      } else {
        e.removeEffect("slowness");
        e.removeEffect("weakness");
        e.teleport({ x: c.x, y: c.y, z: c.z + Math.sign(dz) * 1.5 });
        await ate(() => !!visto || depoisDisparou > 0 || gasto() !== d0, 80);
      }
      await wait(6);
      const x = visto as { bruto: number; cancelado: boolean } | undefined;
      log(`[sonda] ${nome}: antes=${x ? "sim, dano " + n(x.bruto) : "NÃO disparou"}; depois=${depoisDisparou}; vida perdida=${n(v0 - health(p)!.currentValue)}; desgaste do escudo ${d0}->${gasto()}; agachado=${p.isSneaking}`);
    };
    for (const como of ["script", "flecha", "nativo"] as const) {
      await sonda(`${como} de frente`, 3, como);
      await sonda(`${como} pelas costas`, -3, como);
    }
    await sonda("script de frente com o item em descanso", 3, "script", true);
    await sonda("nativo de frente com o item em descanso", 3, "nativo", true);
    guardaTeste.parados.delete(p.id);
    await solta();
    await volta();

    // ================= cada escudo: frente, costas, magia =================
    const pele = async () => {
      await solta();
      folego();
      const e = await boneco(2);
      return { e, cheio: (await leva(e)).dano };
    };
    for (const id of Object.keys(ESCUDOS)) {
      const E = ESCUDOS[id];
      if (!existe(id)) aviso(`${id} ainda não existe na branch: usando o escudo do jogo com os números dele`);
      escudo(id);
      await volta();
      let { e, cheio } = await pele();
      check(`${E.nome}: sem agachar o golpe entra inteiro`, cheio > 1, n(cheio));
      await ergue();
      check(`${E.nome}: agachar ergue`, estadoDe(p).erguido && modeloTeste.gestos.get(p.id) === "ergue", `${impede(p)} ${modeloTeste.gestos.get(p.id)}`);
      if (E.peso) check(`${E.nome}: anda mais devagar erguido`, p.getEffect("slowness")?.amplifier === E.peso - 1, String(p.getEffect("slowness")?.amplifier));
      const b0 = estadoDe(p).bloqueios;
      let r = await leva(e);
      check(`${E.nome}: de frente segura ${Math.round(E.fis * 100)}%`, perto(r.dano, cheio * (1 - E.fis)) && estadoDe(p).bloqueios === b0 + 1, `${n(r.dano)} de ${n(cheio)}`);
      check(`${E.nome}: gasta stamina pelo dano`, perto(r.st, Math.max(GUARDA.custoMin, cheio * E.custo), 1.5), `${n(r.st)} (esperado ${n(cheio * E.custo)})`);
      await ergue();
      r = await leva(e, "mago:estouro");
      check(`${E.nome}: magia em área passa mais`, perto(r.dano, cheio * (1 - E.mag * GUARDA.esquivaFrac)), `${n(r.dano)} de ${n(cheio)}`);
      e = await boneco(-2);
      await ergue();
      r = await leva(e);
      check(`${E.nome}: pelas costas não segura`, perto(r.dano, cheio) && r.st <= 0.5, `${n(r.dano)}, fôlego ${n(r.st)}`);

      // ---- parry ----
      e = await boneco(2);
      await ergue(1);
      const p0 = estadoDe(p).parries;
      r = await leva(e);
      if (E.parry) {
        check(`${E.nome}: parry na janela, sem dano`, r.dano === 0 && estadoDe(p).parries === p0 + 1, `${n(r.dano)}`);
        check(`${E.nome}: pouco fôlego`, perto(r.st, GUARDA.custoParry, 0.5), n(r.st));
        check(`${E.nome}: o comum fica aberto`, getMarks(e).stunUntil > now(), `${getMarks(e).stunUntil - now()}`);
        e = await boneco(2);
        await ergue(E.parry + 4);
        const p1 = estadoDe(p).parries;
        r = await leva(e);
        check(`${E.nome}: fora da janela é defesa comum`, estadoDe(p).parries === p1 && perto(r.dano, cheio * (1 - E.fis)), n(r.dano));
      } else check(`${E.nome}: não apara`, estadoDe(p).parries === p0 && r.dano > 0, n(r.dano));
    }
    escudo("fendas:escudo_cavaleiro");
    await volta();
    const cav = ESCUDOS["fendas:escudo_cavaleiro"];
    let { e, cheio } = await pele();

    // ---- abrir e fechar não dá parry de graça ----
    await ergue(1);
    for (let i = 0; i < 4; i++) {
      p.isSneaking = false;
      await wait(3);
      p.isSneaking = true;
      await wait(3);
    }
    p.isSneaking = false;
    await wait(3);
    p.isSneaking = true;
    await wait(1);
    const p0 = estadoDe(p).parries;
    let r = await leva(e);
    check("abrir e fechar encolhe a janela até sumir", estadoDe(p).parries === p0 && estadoDe(p).janela === 0, `janela ${estadoDe(p).janela}, erros ${estadoDe(p).erros}`);
    await ergue(1);
    check("depois de um tempo a janela volta", estadoDe(p).janela === cav.parry, `${estadoDe(p).janela}`);

    // ---- chefe e contra-ataque ----
    e = await boneco(2, "capitao_bandido");
    await ergue(1);
    await leva(e);
    check("parry em chefe: perde postura e não abre", getMarks(e).stunUntil <= now() && perto(getMarks(e).post, posturaBase(e) / 3, posturaBase(e) * 0.08), `${n(getMarks(e).post)} de ${posturaBase(e)}`);
    /** golpe da própria arma no boneco, como o impacto faz */
    const bate = async (alvo: Entity) => {
      const rt = getRT(p);
      health(alvo)!.resetToMaxValue();
      noBoneco.delete(alvo.id);
      rt.especial = undefined;
      rt.heavyUntil = 0;
      rt.pendingExpiry = 0;
      rt.perfectBonusUntil = 0;
      rt.doMod = true;
      dealDamage(alvo, 4, p, "entityAttack");
      rt.doMod = false;
      await wait(12);
      return noBoneco.get(alvo.id) ?? 0;
    };
    await solta();
    e = await boneco(2);
    e.setRotation({ x: 0, y: 180 });
    const normal = await bate(e);
    await ergue(1);
    await leva(e);
    p.isSneaking = false;
    e.setRotation({ x: 0, y: 180 });
    const contra = await bate(e);
    check("contra-ataque depois do parry", normal > 0 && perto(contra / normal, CONTRA.mult, 0.15), `${n(contra)} / ${n(normal)} = ${n(contra / normal)}`);
    const segundo = await bate(e);
    check("e só o primeiro golpe", segundo / normal < 1.5, n(segundo / normal));
    await ergue(1);
    e = await boneco(2);
    await ergue(1);
    await leva(e);
    e.setRotation({ x: 0, y: 0 }); // de costas para o jogador
    const costas = await bate(e);
    check("contra-ataque pelas costas vai só até o teto", perto(costas / normal, CONTRA.teto, 0.15), n(costas / normal));

    // ---- só esquiva, projétil, o que não se defende ----
    e = await boneco(2);
    await ergue(1);
    const p1 = estadoDe(p).parries;
    r = await leva(e, "irmas:salto");
    check("golpe só de esquiva não é aparado", estadoDe(p).parries === p1 && r.dano > 0, n(r.dano));
    check("e o escudo segura menos", perto(r.dano, cheio * (1 - cav.fis * GUARDA.esquivaFrac)), n(r.dano));
    check("e gasta mais", perto(r.st, cheio * cav.custo * GUARDA.esquivaCusto, 2), n(r.st));
    await ergue();
    r = await leva(e, "", "projectile");
    check("projétil comum para no escudo", r.dano === 0 && r.st > 0, n(r.dano));
    await ergue(1);
    const m0 = getMarks(e).stunUntil;
    r = await leva(e, "", "projectile");
    check("aparar um tiro não abre quem atirou", r.dano === 0 && getMarks(e).stunUntil === m0);
    for (const [nome, causa] of [["queda", "fall"], ["fogo", "fireTick"], ["veneno", "wither"], ["magia sem autor", "magic"]] as const) {
      await ergue();
      const b = estadoDe(p).bloqueios;
      r = await leva(undefined, "", causa, 4);
      check(`${nome} não é defendido`, estadoDe(p).bloqueios === b && r.st <= 0.5, `${n(r.dano)}`);
    }

    // ---- especial gasto ----
    {
      const eq = p.getComponent("minecraft:equippable")!;
      const velho = eq.getEquipment(EquipmentSlot.Offhand);
      const it = new ItemStack("fendas:escudo_portao", 1);
      const d = it.getComponent("minecraft:durability")!;
      d.damage = d.maxDurability - 2;
      eq.setEquipment(EquipmentSlot.Offhand, it);
      await wait(2);
      check("especial quase gasto ainda defende", impede(p) !== "gasto", impede(p));
      await ergue();
      await leva(e);
      await wait(3);
      const fica = eq.getEquipment(EquipmentSlot.Offhand);
      check("especial gasto não some", fica?.typeId === "fendas:escudo_portao", String(fica?.typeId));
      check("mas não defende até o conserto", impede(p) === "gasto", impede(p));
      eq.setEquipment(EquipmentSlot.Offhand, velho);
      await wait(25);
    }

    // ---- guarda quebrada ----
    await ergue();
    getRT(p).st = 3;
    const q0 = estadoDe(p).quebras;
    await leva(e);
    check("sem stamina a guarda quebra", estadoDe(p).quebras === q0 + 1 && !estadoDe(p).erguido, `${estadoDe(p).quebras}`);
    check("o desenho da quebra é acionado", modeloTeste.gestos.get(p.id) === "quebra", String(modeloTeste.gestos.get(p.id)));
    getRT(p).st = 50;
    check("quebrada, não ergue", impede(p) !== "" || estadoDe(p).erguido, impede(p));
    await ate(() => estadoDe(p).erguido, 60);
    check("passado o tempo, volta sozinho", estadoDe(p).erguido, impede(p));
    check("sem parry de graça ao voltar", estadoDe(p).janela === 0, `${estadoDe(p).janela}`);

    // ---- quando não ergue ----
    const nao = async (nome: string, faz: () => void, desfaz: () => void) => {
      await ergue();
      faz();
      await wait(2);
      check(`${nome}: baixa`, !estadoDe(p).erguido, impede(p));
      desfaz();
      await wait(14);
      check(`${nome}: passou, volta sozinho`, estadoDe(p).erguido, impede(p));
    };
    await nao("exausto", () => (getRT(p).exhaustedUntil = now() + 1000), () => (getRT(p).exhaustedUntil = 0));
    await nao("voando na vassoura", () => (getRT(p).voando = true), () => (getRT(p).voando = false));
    await nao("meio de um golpe", () => (getRT(p).livreEm = now() + 1000), () => (getRT(p).livreEm = 0));

    // ---- resposta e carga ----
    await solta();
    e = await boneco(2);
    await ergue();
    getRT(p).lastCombat = now();
    await wait(CARGA + 10);
    check("erguido, a carga não cresce", getRT(p).carga === 0, `${getRT(p).carga}`);
    outra(undefined);
    getRT(p).lastCombat = now();
    await wait(CARGA + 10);
    check("sem escudo, a carga cresce como antes", getRT(p).carga >= CARGA, `${getRT(p).carga}`);
    escudo("fendas:escudo_cavaleiro");
    const ataca = async (defendendo: boolean) => {
      await ergue();
      if (defendendo) await leva(e);
      else await wait(14);
      if (defendendo) estadoDe(p).respostaAte = now() + GUARDA.resposta;
      actNow.delete(p.id);
      lastAct.delete(p.id);
      health(e)!.resetToMaxValue();
      e.teleport({ x: c.x, y: c.y, z: p.location.z + 1.8 });
      await wait(2);
      sim.attackEntity(e);
      // lido logo: depois do golpe o escudo sobe de novo e passa a ser ele o último gesto
      await wait(4);
      const saiu = lastAct.get(p.id);
      await wait(16);
      return saiu;
    };
    let gesto = await ataca(false);
    check("agachado sem ter defendido: pesado normal", gesto === "s_heavy", String(gesto));
    gesto = await ataca(true);
    check("logo depois de defender: a resposta, mais rápida", gesto === "s_dodge", String(gesto));
    check("e o escudo volta sozinho", await ate(() => estadoDe(p).erguido, 40), impede(p));
    estadoDe(p).respostaAte = now() - 1;
    check("passada a janela não há resposta", !guardaGancho.resposta!(p, "sword", 20, 1.6));

    // ---- se o jogo segurar o golpe antes do nosso evento, o desgaste do escudo dele denuncia ----
    await solta();
    escudoDeTeste.delete(p.id);
    outra("minecraft:shield");
    e = await boneco(2);
    await ergue();
    const b0 = estadoDe(p).bloqueios;
    const st0 = getRT(p).st;
    const it = eq.getEquipment(EquipmentSlot.Offhand)!;
    let informa = true;
    try {
      it.getComponent("minecraft:durability")!.damage += 7;
    } catch {
      informa = false;
      aviso("o escudo do jogo não informa o desgaste: o golpe que ele engole sozinho não pode ser percebido");
    }
    if (informa) {
      eq.setEquipment(EquipmentSlot.Offhand, it);
      await wait(2);
      check("golpe engolido pelo escudo do jogo ainda gasta stamina", estadoDe(p).bloqueios === b0 + 1 && getRT(p).st < st0, `${estadoDe(p).bloqueios - b0}, ${n(st0 - getRT(p).st)}`);
    }

    // ---- especiais ----
    await solta();
    escudo("fendas:escudo_portao");
    e = await boneco(2);
    await ergue();
    for (let i = 0; i < 4; i++) await leva(e, "", "entityAttack", 3);
    check("Portão junta até três", estadoDe(p).forca === PORTAO.niveis, `${estadoDe(p).forca}`);
    let mult = guardaGancho.soltou!(p, e);
    check("a resposta solta a força", perto(mult, 1 + PORTAO.mult * PORTAO.niveis, 0.01) && estadoDe(p).forca === 0, n(mult));
    await leva(e, "", "entityAttack", 3);
    mult = guardaGancho.soltou!(p, e);
    check("e tem recarga", mult === 1, n(mult));

    const amigo = await novo("Amigo", 3, 0);
    amigo.addTag(TAG);
    await volta();
    escudo("fendas:escudo_lua");
    const fere = () => {
      health(amigo)!.setCurrentValue(8);
      getRT(amigo).mp = 0;
    };
    e = await boneco(2);
    await ergue(1);
    fere();
    await leva(e);
    check("Meia-Lua no parry cura e dá mana ao grupo perto", health(amigo)!.currentValue > 8 && getRT(amigo).mp >= Math.min(LUA.mana, maxMp(getData(amigo))), `vida ${n(health(amigo)!.currentValue)}, mana ${n(getRT(amigo).mp)}`);
    await ergue(1);
    fere();
    await leva(e);
    check("e tem recarga", getRT(amigo).mp < LUA.mana, `mana ${n(getRT(amigo).mp)}`);

    // ---- PvP ----
    getData(p).race ||= "herdeiro";
    getData(amigo).race ||= "herdeiro";
    definePvp(p, true);
    definePvp(amigo, true);
    escudo("fendas:escudo_cavaleiro");
    limpa();
    amigo.teleport({ x: c.x, y: c.y, z: c.z + 2 });
    await ergue(1);
    getRT(amigo).st = 80;
    r = await leva(amigo as unknown as Entity, "", "entityAttack", 8);
    check("PvP: jogador aparado perde o golpe e fôlego, sem ficar caído", r.dano === 0 && getRT(amigo).st <= 80 - GUARDA.aparadoPerde + 8 && !amigo.getEffect("slowness"), `dano ${n(r.dano)}, fôlego dele ${n(getRT(amigo).st)}`);

    // ================= duas mãos =================
    await solta();
    escudoDeTeste.delete(p.id);
    const esquerdas = ["minecraft:shield", "fendas:escudo_broquel", "fendas:escudo_cavaleiro", "fendas:escudo_torre", "fendas:escudo_portao", "fendas:escudo_lua", "fendas:cajado_aprendiz", "fendas:selo_sagrado", "fendas:varinha_aprendiz", "fendas:artefato_fogo", "fendas:artefato_arcano"];
    const pesadas = ["fendas:espadona_ferro", "fendas:foice_ferro", "fendas:alabarda_ferro", "minecraft:bow"];
    const artefato = () => Number(p.getProperty("fendas:artefato") ?? 0);
    for (const id of esquerdas) {
      if (!existe(id)) {
        aviso(`${id} não existe na branch: duas mãos não conferida para ele`);
        continue;
      }
      const falhas: string[] = [];
      outra(id);
      for (const arma of pesadas) {
        mao(arma);
        await wait(6);
        if (maoEsquerda(p)) falhas.push(`${arma}: a mão esquerda ainda vale`);
        if (maoEsquerdaReal(p)?.typeId !== id) falhas.push(`${arma}: o item saiu do lugar`);
        if (catalystFor(p, "feitico") || catalystFor(p, "milagre")) falhas.push(`${arma}: o catalisador ainda lança`);
        if (artefato()) falhas.push(`${arma}: o artefato ainda flutua`);
        p.isSneaking = true;
        await wait(4);
        if (estadoDe(p).erguido) falhas.push(`${arma}: o escudo ergueu`);
        p.isSneaking = false;
        await wait(2);
        mao("minecraft:iron_sword");
        await wait(6);
        if (maoEsquerda(p)?.typeId !== id) falhas.push(`${arma}: não voltou`);
        if (id.startsWith("fendas:artefato_") && !artefato()) falhas.push(`${arma}: o artefato não voltou a flutuar`);
      }
      check(`duas mãos desliga e religa ${id}`, !falhas.length, falhas.join("; "));
    }
    outra("fendas:cajado_aprendiz");
    mao("fendas:maca_ferro");
    check("a maça continua de uma mão", maoEsquerda(p)?.typeId === "fendas:cajado_aprendiz");
    mao("fendas:espadona_ferro");
    for (const id of ["minecraft:totem_of_undying", "minecraft:filled_map", "minecraft:torch"]) {
      try {
        outra(id);
        check(`duas mãos não toca em ${id}`, maoEsquerda(p)?.typeId === id, String(maoEsquerda(p)?.typeId));
      } catch (x) {
        aviso(`${id} não entra na mão esquerda pelo script: ${String(x)}`);
      }
    }
    check("o aviso das duas mãos saiu uma vez", guardaTeste.avisados.has(p.id));
    mao("minecraft:iron_sword");

    // ================= morrer e sair no meio, nada sobrando =================
    escudo("fendas:escudo_torre");
    await ergue();
    const item = maoEsquerdaReal(p)!.typeId;
    p.kill();
    await wait(10);
    check("morrer erguido limpa o estado", !guardas.get(p.id)?.erguido, `${guardas.get(p.id)?.erguido}`);
    p.isSneaking = false;
    (sim as unknown as { respawn(): void }).respawn();
    await wait(40);
    check("o escudo continua lá, um só", maoEsquerdaReal(p)?.typeId === item && maoEsquerdaReal(p)?.amount === 1 && !Array.from({ length: inv.size }, (_, i) => inv.getItem(i)?.typeId).includes(item), String(maoEsquerdaReal(p)?.typeId));
    check("sem lentidão sobrando", !p.getEffect("slowness"));
    check("não ergue sozinho sem agachar", !estadoDe(p).erguido);
    const id = amigo.id;
    amigo.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Offhand, new ItemStack("minecraft:shield", 1));
    getRT(amigo).livreEm = 0;
    getRT(amigo).lastSwingTick = -999;
    amigo.isSneaking = true;
    await wait(10);
    check("o amigo ergue o dele", !!guardas.get(id)?.erguido && !!escudoDe(amigo));
    (amigo as unknown as SimulatedPlayer).disconnect();
    await wait(10);
    check("sair erguido não deixa nada", !guardas.has(id));

    limpa();
    escudoDeTeste.delete(p.id);
    world.beforeEvents.entityHurt.unsubscribe(antes);
    world.afterEvents.entityHurt.unsubscribe(depoisEv);
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simguarda") void run();
});
