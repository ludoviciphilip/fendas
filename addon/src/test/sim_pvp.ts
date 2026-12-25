/** PvP entre jogadores (combat/pvp.ts). scriptevent fendas:simpvp (SÓ no mundo de teste) */
import { abencoa, temBencao } from "../magia/bencaos";
import { Entity, EntityHurtAfterEvent, EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import type { SimulatedPlayer } from "@minecraft/server-gametest";
import { abreNevoa, nevoaTeste, vigiaArena } from "../boss/nevoa";
import { ABILITIES } from "../classes/abilities";
import { addPostureExt } from "../combat/combat";
import { lockTarget, toggleLock } from "../combat/lockon";
import { PVP, definePvp, efeitoHostil, entraEmCombate, podeFerir, pvpGanchos, pvpLigado, pvpTeste } from "../combat/pvp";
import { getRT, maxMp, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, enemiesNear, health, living, log } from "../core/util";
import { encerraSustentada, sustentando } from "../magia/conjuracao";
import { MAX_TICKS, emDuelo } from "../magia/duelo";
import { congela } from "../magia/estados";
import { pontosDoUso } from "../magia/maestria";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  const padraoDosTestes = pvpGanchos.padrao;
  let ouve: ((ev: EntityHurtAfterEvent) => void) | undefined;
  await palco("pvp", "herdeiro", 10700, async (T) => {
    const { check, p, s, amigo, C } = T;
    const q = amigo.p;
    const sim = q as unknown as SimulatedPlayer;

    // ---- padrão ----
    pvpGanchos.padrao = () => true;
    for (const x of [p, q]) x.setDynamicProperty("fendas:pvp", undefined);
    check("ligado por padrão", pvpLigado(p) && pvpLigado(q) && podeFerir(p, q) && podeFerir(q, p));
    pvpGanchos.padrao = padraoDosTestes;
    check("boneco de teste começa desligado", !pvpLigado(p) && !pvpLigado(q));
    check("nunca a si mesmo", !podeFerir(p, p));
    check("sem dono a busca não traz jogador", !enemiesNear(p.dimension, q.location, 3).some((e) => e.typeId === "minecraft:player"));

    const liga = (a = true, b = true) => {
      pvpTeste.brigou.clear();
      pvpTeste.travas.clear();
      p.setDynamicProperty("fendas:pvp", a);
      q.setDynamicProperty("fendas:pvp", b);
    };
    liga();
    check("a busca do dono traz o outro e nunca ele", (() => {
      const L = enemiesNear(p.dimension, p.location, 40, p).map((e) => e.id);
      return L.includes(q.id) && !L.includes(p.id);
    })());

    /** golpes que cada um levou do outro (ou de si mesmo) */
    let golpes: { em: string; de: string; dano: number }[] = [];
    ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      const de = ev.damageSource.damagingEntity;
      if (de && ev.hurtEntity.typeId === "minecraft:player") golpes.push({ em: ev.hurtEntity.id, de: de.id, dano: ev.damage });
    });
    const noOutro = () => golpes.filter((g) => g.em === q.id && g.de === p.id);
    const emMim = () => golpes.filter((g) => g.em === p.id);

    const segura = (mao: string, outra?: string) => {
      const e = p.getComponent("minecraft:equippable")!;
      e.setEquipment(EquipmentSlot.Mainhand, new ItemStack(mao, 1));
      e.setEquipment(EquipmentSlot.Offhand, outra ? new ItemStack(outra, 1) : undefined);
    };
    const pronto = async (z: number, mao = "fendas:cajado_aprendiz", outra?: string) => {
      encerraSustentada(p);
      T.limpa();
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, 0, z);
      segura(mao, outra);
      await T.olha({ x: C.x, y: C.y + 1.2, z: C.z + z });
      await wait(14);
      T.cura();
      Object.assign(getRT(p), { st: maxSt(getData(p)), mp: maxMp(getData(p)), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0 });
      golpes = [];
    };
    const cast = (id: string) => () => void ABILITIES.get(id)!.cast(p);
    const ataques: [string, number, () => Promise<void>][] = [
      ["projétil", 6, async () => (await pronto(6), cast("lanca_gelo")(), void (await wait(30)))],
      ["área", 3, async () => (await pronto(3), cast("explosao_arcana")(), void (await wait(25)))],
      ["contínua", 4, async () => (await pronto(4), cast("rajada_fogo")(), await wait(40), encerraSustentada(p), void (await wait(5)))],
      ["técnica de arma", 2, async () => (await pronto(2, "minecraft:iron_axe"), cast("giro_lamina")(), void (await wait(30)))],
      ["artefato", 8, async () => (await pronto(8, "fendas:cajado_aprendiz", "fendas:artefato_fogo"), s.attack(), void (await wait(40)))],
      ["golpe comum de arma", 1.6, async () => (await pronto(1.6, "minecraft:iron_sword"), s.attackEntity(q), void (await wait(20)))],
    ];
    for (const [nome, , ataca] of ataques) {
      liga();
      await ataca();
      check(`${nome}: fere o outro jogador`, noOutro().length > 0, JSON.stringify(noOutro().map((g) => +g.dano.toFixed(2))));
      check(`${nome}: nunca fere quem lançou`, emMim().length === 0, JSON.stringify(emMim()));
      for (const [quem, a, b] of [["quem lança", false, true], ["o alvo", true, false]] as const) {
        liga(a, b);
        await ataca();
        check(`${nome}: com ${quem} desligado não fere`, noOutro().length === 0, JSON.stringify(noOutro()));
      }
    }

    // ---- não desliga em combate ----
    liga();
    entraEmCombate(p, q);
    check("não desliga em combate", definePvp(q, false) && pvpLigado(q));
    pvpTeste.brigou.clear();
    check("fora do combate desliga", !definePvp(q, false) && !pvpLigado(q));
    check("e volta a ligar", definePvp(q) && pvpLigado(q));

    // ---- caminho do golpe, para o registro ----
    const espia = world.beforeEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id === q.id) log("[simpvp] golpe no fim da fila:", `vida lida ${health(q)?.currentValue} dano ${ev.damage.toFixed(2)} cancelado ${ev.cancel} causa ${ev.damageSource.cause} de ${ev.damageSource.damagingEntity?.typeId}`);
    });
    await pronto(5);
    liga();
    for (const n of [5, 20, 50, 60, 200]) {
      await wait(25);
      T.cura();
      const v0 = health(q)!.currentValue;
      const foi = dealDamage(q, n, p, "magic");
      await wait(2);
      log("[simpvp] medida:", `pedi ${n} aceito ${foi} vida ${v0} -> ${health(q)?.currentValue} pode ${podeFerir(p, q)} esquiva até ${getRT(q).dodgeUntil - system.currentTick}`);
    }
    // ---- a vida lida durante o golpe já vem descontada? vale para quem salva da morte ----
    for (const [nome, de] of [["sem autor", undefined], ["de jogador", p]] as const)
      for (const n of [10, 30, 45]) {
        await wait(25);
        T.cura();
        const v0 = health(q)!.currentValue;
        dealDamage(q, n, de, "magic");
        await wait(2);
        log("[simpvp] leitura:", `${nome}, bruto ${n}, vida ${v0} -> ${health(q)?.currentValue}`);
      }
    // ---- quem salva da morte só age no golpe que mataria ----
    q.setDynamicProperty("fendas:vigilia", 0);
    await wait(25);
    T.cura();
    abencoa(q, "vigilia");
    dealDamage(q, 45, undefined, "magic");
    await wait(3);
    check("Vigília não se gasta em golpe grande que não mata", temBencao(q, "vigilia") && health(q)!.currentValue < 45 && living(q), `${health(q)?.currentValue}`);
    await wait(25);
    dealDamage(q, 200, undefined, "magic");
    await wait(3);
    check("e salva do golpe que mataria", !temBencao(q, "vigilia") && living(q), `${health(q)?.currentValue}`);
    await wait(30);
    // ---- teto e fator ----
    await pronto(5);
    liga();
    const max = health(q)!.effectiveMax;
    let h = health(q)!.currentValue;
    dealDamage(q, 200, p, "magic");
    await wait(2);
    let perdeu = h - health(q)!.currentValue;
    check("teto de 45% por golpe", perdeu > 0 && perdeu <= max * PVP.teto + 0.01, `${perdeu.toFixed(2)} de ${max}`);
    await wait(14);
    T.cura();
    h = health(q)!.currentValue;
    dealDamage(q, 10, p, "magic");
    await wait(2);
    perdeu = h - health(q)!.currentValue;
    check("dano do mod pela metade", perdeu > 0 && perdeu <= 10 * PVP.fator + 0.01, perdeu.toFixed(2));

    // ---- controle ----
    liga();
    const lento = () => q.getEffect("slowness");
    q.removeEffect("slowness");
    efeitoHostil(q, "slowness", 200, { amplifier: 250 });
    await wait(1);
    check("prender dura no máximo 1 s", !!lento() && lento()!.duration <= PVP.controle, `${lento()?.duration}`);
    await wait(30);
    efeitoHostil(q, "slowness", 200, { amplifier: 250 });
    await wait(1);
    check("imunidade ao mesmo efeito", !lento());
    await wait(PVP.imune);
    efeitoHostil(q, "slowness", 200, { amplifier: 250 });
    await wait(1);
    check("depois de 6 s pega de novo", !!lento());
    q.removeEffect("slowness");
    congela(q, p);
    await wait(1);
    check("congelar vira só lentidão", !!lento() && lento()!.amplifier <= 2, `${lento()?.amplifier}`);
    q.removeEffect("slowness");
    addPostureExt(q, 9999);
    await wait(2);
    check("jogador não quebra postura", !lento() && !q.getEffect("weakness"));

    // ---- cura e bênção no amigo ----
    liga();
    await pronto(3);
    await wait(10);
    health(q)!.setCurrentValue(6);
    cast("luz")();
    cast("escudo_fe")();
    await wait(3);
    check("cura ainda pega no amigo", health(q)!.currentValue > 6, `${health(q)!.currentValue}`);
    check("bênção ainda pega no amigo", !!q.getEffect("absorption"));
    q.removeEffect("absorption");
    q.removeEffect("resistance");
    p.removeEffect("absorption");
    p.removeEffect("resistance");

    // ---- mira ----
    liga();
    await pronto(6);
    if (lockTarget(p)) toggleLock(p);
    toggleLock(p);
    check("mira trava no jogador", lockTarget(p)?.id === q.id);
    definePvp(q, false);
    await wait(3);
    check("desligar solta a mira", !lockTarget(p));
    toggleLock(p);
    check("não trava quem está desligado", !lockTarget(p));
    liga();
    q.addEffect("invisibility", 100, { showParticles: false });
    toggleLock(p);
    check("não trava invisível", !lockTarget(p));
    q.removeEffect("invisibility");
    await wait(3);
    let bicho: Entity = await T.alvo(0.7, 6);
    await T.olha({ x: C.x + 0.35, y: C.y + 1.2, z: C.z + 6 });
    toggleLock(p);
    check("igualmente na mira, o inimigo ganha", lockTarget(p)?.id === bicho.id, lockTarget(p)?.typeId ?? "nada");
    bicho.remove();
    await wait(5);
    check("alvo morto: a mira não pula sozinha para o jogador", !lockTarget(p), lockTarget(p)?.typeId ?? "");

    // ---- pausa na arena fechada ----
    liga();
    await pronto(3);
    bicho = await T.alvo(6, 6, true);
    await T.poe(T.eu, 0, 0);
    toggleLock(p);
    vigiaArena({ siteId: "simpvp", centro: C, raio: 14, chefe: bicho });
    for (let i = 0; i < 100 && !nevoaTeste.arenas.get("simpvp")?.fechada; i++) await wait(2);
    check("a névoa fechou", !!nevoaTeste.arenas.get("simpvp")?.fechada);
    check("na luta de chefe não se ferem", !podeFerir(p, q) && !podeFerir(q, p));
    await wait(3);
    check("a pausa solta a mira do jogador", lockTarget(p)?.id !== q.id);
    if (lockTarget(p)) toggleLock(p);
    golpes = [];
    cast("explosao_arcana")();
    await wait(25);
    check("magia de área na arena não fere o amigo", noOutro().length === 0, JSON.stringify(noOutro()));
    abreNevoa("simpvp", "fim do teste");
    bicho.remove();
    check("aberta a névoa, volta a valer", podeFerir(p, q));

    // ---- duelo de feixes ----
    const atributos = (x: Player, int: number, fe: number) => {
      const d = getData(x);
      d.attr.int = int;
      d.attr.fe = fe;
    };
    for (const [nome, vence, valores] of [
      ["Intelecto alto vence baixo", p, [[40, 3], [3, 3]]],
      ["Fé alta vale igual", q, [[3, 3], [3, 40]]],
    ] as const) {
      for (const pvp of [true, false]) {
        for (const x of [p, q]) encerraSustentada(x);
        T.limpa();
        await T.poe(T.eu, 0, 0);
        await T.poe(amigo, 0, 9);
        await wait(20);
        liga(pvp, pvp);
        atributos(p, valores[0][0], valores[0][1]);
        atributos(q, valores[1][0], valores[1][1]);
        s.lookAtEntity(q);
        sim.lookAtEntity(p);
        await wait(10);
        for (const x of [p, q]) {
          getRT(x).mp = maxMp(getData(x));
          health(x)!.resetToMaxValue();
        }
        golpes = [];
        ABILITIES.get("jato_glacial")!.cast(p);
        ABILITIES.get("mare")!.cast(q);
        await wait(2);
        const travou = emDuelo(p.id);
        for (let i = 0; i < MAX_TICKS + 20 && emDuelo(p.id); i++) await wait(1);
        await wait(1);
        const perde = vence === p ? q : p;
        const rotulo = `${nome}, PvP ${pvp ? "ligado" : "desligado"}`;
        check(`${rotulo}: o maior vence`, travou && !!sustentando(vence) && !sustentando(perde), `travou ${travou}`);
        const no = golpes.filter((g) => g.em === perde.id);
        check(`${rotulo}: perdedor ${pvp ? "ferido" : "só empurrado"}`, pvp ? no.length > 0 : no.length === 0, JSON.stringify(no.map((g) => +g.dano.toFixed(2))));
        for (const x of [p, q]) encerraSustentada(x);
      }
    }
    for (const x of [p, q]) atributos(x, 20, 20);

    // ---- maestria, XP e morte ----
    liga();
    await pronto(3);
    check("jogador não conta para maestria", pontosDoUso(p, "orbe") === 0);
    const xp = getData(p).xp, lvl = getData(p).lvl;
    toggleLock(p);
    health(q)!.setCurrentValue(1);
    dealDamage(q, 20, p, "magic");
    await wait(10);
    log("[simpvp] medida do golpe que mata:", `vida ${health(q)?.currentValue} pode ${podeFerir(p, q)}`);
    check("o golpe mata", !living(q));
    world.beforeEvents.entityHurt.unsubscribe(espia);
    check("morrer solta a mira", !lockTarget(p));
    check("matar jogador não dá XP", getData(p).xp === xp && getData(p).lvl === lvl);
    await T.renasce(amigo, 0, 5);
  });
  pvpGanchos.padrao = padraoDosTestes;
  if (ouve) world.afterEvents.entityHurt.unsubscribe(ouve);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpvp") void run().catch((e) => log("ERRO [simpvp]", String(e), (e as Error).stack ?? ""));
});
