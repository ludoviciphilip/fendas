/** 0.16.7: postura. Pesado sozinho não quebra o médio, a segunda quebra custa mais, a resistência volta, chefe aguenta, parry,
 *  duas mãos, artefato pela metade, recuo forte só quando deve e o Reitor só cai (perde vela) com dano juntado.
 *  scriptevent fendas:simpostura (SÓ no mundo de teste) */
import { Entity, EquipmentSlot, ItemStack, system } from "@minecraft/server";
import type { SimulatedPlayer } from "@minecraft/server-gametest";
import { reitorTeste } from "../boss/reitor";
import { actNow, lastAct } from "../combat/anim";
import { CEDE } from "../combat/cede";
import { addPostureExt, aparar, forgetMarks, getMarks, posturaBase, posturaCheia } from "../combat/combat";
import { ARTEFATO, DUAS_MAOS, QUEDA, RESISTE, pesado } from "../combat/postura_regras";
import { reactTeste } from "../combat/reactions";
import { getRT, total } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, health, now } from "../core/util";
import { artefatoTeste } from "../magia/artefatos";
import { TAG_GUARDA } from "../world/academia";
import { ate, palco, wait } from "./reitor_util";

async function run() {
  await palco("postura", 1300, async ({ dim, c, novo, check, comeca }) => {
    const p = await novo("Outro", 0, -3);
    const inv = p.getComponent("minecraft:inventory")!.container!;
    inv.clearAll();
    p.selectedSlotIndex = 0;
    const eq = p.getComponent("minecraft:equippable")!;
    const mao = (id: string) => eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(id, 1));
    const d = getData(p);
    d.bonus.for += 20 - total(d, "for");
    const bonecos: Entity[] = [];
    const limpa = () => bonecos.splice(0).forEach((e) => e.isValid && e.remove());
    const alvo = async (postmax: number, kind?: string) => {
      limpa();
      const e = dim.spawnEntity("minecraft:husk", { x: c.x, y: c.y, z: c.z });
      e.addTag("fendas_teste");
      e.addTag(TAG_GUARDA); // o palco varre monstro sem marca
      e.setDynamicProperty("fendas:postmax", postmax);
      if (kind) e.setDynamicProperty("fendas:kind", kind);
      e.addEffect("slowness", 2000, { amplifier: 250, showParticles: false });
      e.addEffect("weakness", 2000, { amplifier: 250, showParticles: false });
      bonecos.push(e);
      await wait(10);
      return e;
    };
    const caido = (e: Entity) => getMarks(e).stunUntil > now();
    const cura = (e: Entity) => health(e)!.resetToMaxValue();
    /** golpe de script com a arma na mão; `pesa` marca como pesado, como o clique agachado faz */
    const bate = (e: Entity, pesa: boolean) => {
      cura(e);
      const r = getRT(p);
      r.especial = undefined;
      r.pendingExpiry = 0;
      r.heavyUntil = pesa ? now() + 8 : 0;
      dealDamage(e, 2, p, "entityAttack");
      r.heavyUntil = 0;
    };

    // ---- pesado e duas mãos ----
    mao("minecraft:iron_sword");
    let e = await alvo(60);
    bate(e, true);
    check("um pesado com 20 de Força não quebra o comum médio", !caido(e) && Math.abs(getMarks(e).post - pesado(20)) < 0.01, `${getMarks(e).post.toFixed(1)} de 60`);
    await wait(20);
    bate(e, true);
    check("dois pesados seguidos quebram", caido(e), `${getMarks(e).post.toFixed(1)}`);
    mao("fendas:espadona_ferro");
    e = await alvo(200);
    bate(e, true);
    check("duas mãos abalam mais", Math.abs(getMarks(e).post - pesado(20) * DUAS_MAOS.mult) < 0.01, `${getMarks(e).post.toFixed(1)}`);
    e = await alvo(200);
    getRT(p).deLado = true;
    bate(e, true);
    getRT(p).deLado = false;
    check("de lado, sem o bônus das duas mãos", Math.abs(getMarks(e).post - pesado(20)) < 0.01, `${getMarks(e).post.toFixed(1)}`);
    mao("minecraft:iron_sword");

    // ---- quebra seguida ----
    e = await alvo(70);
    addPostureExt(e, 70);
    check("a primeira quebra vem na barra", caido(e) && Math.abs(posturaCheia(e) - 105) < 0.5, `${posturaCheia(e).toFixed(0)}`);
    await wait(QUEDA.dura + 5);
    addPostureExt(e, 500);
    check("recém-levantado não acumula", !caido(e) && getMarks(e).post === 0, `${getMarks(e).post}`);
    await wait(QUEDA.respiro);
    addPostureExt(e, 70);
    check("a segunda quebra custa mais", !caido(e), `${getMarks(e).post.toFixed(0)} de ${posturaCheia(e).toFixed(0)}`);
    addPostureExt(e, 40);
    check("e vem com a barra maior", caido(e) && posturaCheia(e) > 130, `${posturaCheia(e).toFixed(0)}`);
    getMarks(e).quebrouEm = now() - RESISTE.espera - RESISTE.volta;
    check("a resistência volta aos poucos", Math.abs(posturaCheia(e) - 105) < 1, `${posturaCheia(e).toFixed(0)}`);
    getMarks(e).quebrouEm = now() - RESISTE.espera - 3 * RESISTE.volta;
    check("e volta inteira", Math.abs(posturaCheia(e) - 70) < 0.5, `${posturaCheia(e).toFixed(0)}`);
    getMarks(e).quebrouEm = now();
    forgetMarks(e.id);
    check("esquecer as marcas zera a resistência", Math.abs(posturaCheia(e) - 70) < 0.5);

    // ---- parry (gancho) e chefe ----
    e = await alvo(200);
    aparar(e);
    check("parry quebra o comum na hora", caido(e));
    e = await alvo(300, "capitao_bandido");
    check("chefe tem a barra maior", posturaBase(e) === 600, `${posturaBase(e)}`);
    addPostureExt(e, 300);
    check("o que quebrava o chefe não quebra mais", !caido(e), `${getMarks(e).post.toFixed(0)} de ${posturaCheia(e)}`);
    getMarks(e).post = 0;
    for (let i = 0; i < 2; i++) (aparar(e), await wait(2));
    check("dois parries não quebram o chefe", !caido(e), `${getMarks(e).post.toFixed(0)}`);
    for (let i = 0; i < 2; i++) (aparar(e), await wait(2));
    check("o parry seguido abre o chefe", caido(e) || getMarks(e).degraus === 1);

    // ---- artefato ----
    mao("fendas:cajado_aprendiz");
    eq.setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:artefato_fogo", 1));
    e = await alvo(500);
    e.teleport({ x: c.x, y: c.y, z: c.z + 4 });
    await wait(5);
    (p as unknown as SimulatedPlayer).lookAtEntity(e);
    await wait(5);
    getRT(p).mp = 50;
    artefatoTeste.livre.delete(p.id);
    cura(e);
    artefatoTeste.ataca(p, false);
    await ate(() => getMarks(e).post > 0, 30);
    check("o tiro do artefato tira metade", Math.abs(getMarks(e).post - 8 * ARTEFATO) < 0.5, `${getMarks(e).post.toFixed(1)}`);
    eq.setEquipment(EquipmentSlot.Offhand, undefined);
    mao("minecraft:iron_sword");

    // ---- recuo forte ----
    const antes = CEDE.ligado;
    CEDE.ligado = false; // sem o corpo que cede, sobra o recuo antigo
    try {
      const recuo = async (gesto: string, dano: number, causa: string, pesa = false) => {
        const b = await alvo(5000);
        lastAct.set(p.id, gesto);
        actNow.delete(p.id);
        reactTeste.tocadas.length = 0;
        const r = getRT(p);
        r.especial = undefined;
        r.pendingExpiry = 0;
        r.finalAte = 0;
        r.heavyUntil = pesa ? now() + 8 : 0;
        dealDamage(b, dano, p, causa);
        await wait(2);
        r.heavyUntil = 0;
        return reactTeste.tocadas.map((x) => x.kind).join();
      };
      let k = await recuo("s_c1", 12, "entityAttack");
      check("golpe comum de muito dano recua leve", k === "flinch", k);
      k = await recuo("s_heavy", 5, "entityAttack", true);
      check("pesado recua forte", k === "heavy", k);
      k = await recuo("s_fin", 5, "entityAttack");
      check("golpe final recua forte", k === "heavy", k);
      k = await recuo("s_c1", 6, "magic");
      check("magia fraca recua leve", k === "flinch", k);
      k = await recuo("s_c1", 16, "magic");
      check("magia forte recua forte", k === "heavy", k);
    } finally {
      CEDE.ligado = antes;
    }
    limpa();

    // ---- Reitor ----
    reitorTeste.pausa = true;
    const L = (await comeca(p))!;
    check("o Reitor acorda", !!L);
    if (!L) return;
    await ate(() => system.currentTick > L.intocavelAte, 120);
    const parado = () => {
      L.pergunta = undefined;
      L.canto = undefined;
      L.abertaAte = 0;
      L.ocupadaAte = 0;
      L.livreEm = L.cantoEm = L.perguntaEm = system.currentTick + 100000;
      L.velaEm = 0;
    };
    const golpe = async (dano: number) => {
      parado();
      dealDamage(L.e, dano, p, "magic");
      await wait(12);
    };
    await golpe(40);
    check("um golpe solto de magia não o derruba", L.velas === 8, `${L.velas} velas, juntado ${L.brasa.toFixed(3)}`);
    let n = 1;
    for (; n < 12 && L.velas === 8; n++) await golpe(40);
    check("o dano forte juntado apaga a vela", L.velas === 7 && n >= 4, `${n} golpes, ${L.velas} velas`);
    parado();
    L.brasa = 0;
    await golpe(40);
    L.brasaEm -= 1000; // parado muito tempo
    await golpe(40);
    check("parado, o juntado se perde", L.brasa < 0.04, `${L.brasa.toFixed(3)}`);
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpostura") void run();
});
