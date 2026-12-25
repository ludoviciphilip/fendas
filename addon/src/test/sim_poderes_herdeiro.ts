/** Poderes dos Herdeiros: armadilha, estandarte, lição e teimosia. scriptevent fendas:simherdeiro */
import { BlockPermutation, EquipmentSlot, ItemStack, system } from "@minecraft/server";
import { cleTeste } from "../boss/cleriga";
import { devTeste } from "../boss/devorador";
import { guaTeste } from "../boss/guardiao";
import { reiTeste } from "../boss/rei_sitiado";
import { castSelected } from "../classes/abilities";
import { chao } from "../classes/golpe_util";
import { getRT, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { DE_CHEFE, Tipo, herdeiroTeste } from "../races/poderes_herdeiro";
import { spawnMob } from "../realm/mobs";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  const chefes = [reiTeste, cleTeste, guaTeste, devTeste];
  const antes = chefes.map((c) => c.pausa);
  chefes.forEach((c) => (c.pausa = true));
  await palco("herdeiro", "herdeiro", 4700, async (T) => {
    const { check, p, amigo, dim } = T;
    const q = amigo.p;
    getData(p).poderesLivres = getData(q).poderesLivres = true;

    // ---- Armadilha de Estrada ----
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, -10, -10);
    await T.olha(T.em(0, 5));
    // ---- o chão dos efeitos: neve fina, laje e mato não são bloco inteiro ----
    {
      const q = T.em(6, 6);
      const base = { x: Math.floor(q.x), y: Math.floor(q.y), z: Math.floor(q.z) };
      const alto = (b: string, estados?: Record<string, string | number>) => {
        T.dim.getBlock(base)!.setPermutation(BlockPermutation.resolve(b, estados as never));
        return +(chao(T.dim, { ...q, y: base.y + 0.5 }).y - base.y).toFixed(3);
      };
      for (const [nome, b, e, quer] of [
        ["chão liso", "minecraft:air", undefined, 0.05],
        ["neve fina", "minecraft:snow_layer", { height: 0 }, 0.175],
        ["neve de quatro camadas", "minecraft:snow_layer", { height: 3 }, 0.55],
        ["laje", "minecraft:smooth_stone_slab", undefined, 0.55],
        ["capim", "minecraft:short_grass", undefined, 0.05],
      ] as const) {
        const y = alto(b, e as never);
        check(`efeito no chão: ${nome}`, Math.abs(y - quer) < 0.01, `${y} (esperado ${quer})`);
      }
      T.dim.getBlock(base)!.setType("minecraft:air");
    }
    let c = await T.usa("armadilha_estrada");
    T.cobrou("armadilha", c, 25, 0, 300);
    const a = herdeiroTeste.armadilhas[0];
    check("armadilha: fica onde você mirou", !!a && distXZ(a.c, T.em(0, 5)) < 1.6, a ? distXZ(a.c, T.em(0, 5)).toFixed(2) : "nenhuma");
    await wait(20);
    await T.poe(amigo, 0, 5);
    check("armadilha: amigo não dispara", herdeiroTeste.armadilhas.length === 1);
    await T.poe(amigo, -10, -10);
    const e0 = await T.alvo(8, 8);
    const h0 = T.vida(e0);
    e0.removeEffect("slowness");
    e0.teleport(a.c);
    await wait(6);
    check("armadilha: fere, prende e some", T.vida(e0) < h0 && (e0.getEffect("slowness")?.amplifier ?? 0) >= 100 && !herdeiroTeste.armadilhas.length);
    for (const x of [-4, 0, 4]) {
      await T.olha(T.em(x, 5));
      await T.usa("armadilha_estrada");
    }
    check("armadilha: no máximo duas", herdeiroTeste.armadilhas.length === 2, `${herdeiroTeste.armadilhas.length}`);
    // as que sobraram pegariam os bonecos dos próximos casos
    for (const x of herdeiroTeste.armadilhas.splice(0)) x.apaga();

    // ---- Estandarte ----
    T.limpa();
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, 3, 0);
    q.removeEffect("strength");
    c = await T.usa("estandarte_povo");
    T.cobrou("estandarte", c, 30, 0, 900);
    await wait(12);
    check("estandarte: fortalece o grupo", !!q.getEffect("strength") && !!q.getEffect("resistance") && !!p.getEffect("strength"));
    await T.poe(amigo, 15, 0);
    await wait(50);
    check("estandarte: longe dele não vale", !q.getEffect("strength"));
    await wait(160);
    check("estandarte: acaba sozinho", !herdeiroTeste.estandartes.size);

    // ---- Lição Aprendida ----
    T.limpa();
    herdeiroTeste.licoes.delete(p.id);
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, 3, -3);
    c = await T.usa("licao_aprendida");
    check("lição: sem ter visto nada, não gasta", c.st === 0 && c.cd === 0, JSON.stringify(c));
    // o companheiro usa o Segundo Fôlego de verdade
    q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:emblema", 1));
    getData(q).abilSel = { emblema: "segundo_folego" };
    getRT(q).cd.clear();
    await wait(6);
    castSelected(q);
    await wait(6);
    check("lição: aprende com o companheiro", herdeiroTeste.licoes.get(p.id)?.tipo === "cura", JSON.stringify(herdeiroTeste.licoes.get(p.id)));
    health(q)!.setCurrentValue(4);
    await T.usa("licao_aprendida");
    check("lição: repete o curativo no grupo", health(q)!.currentValue > 4, health(q)!.currentValue.toFixed(1));

    // um golpe de cada chefe da 0.13, pela pose dele
    const chefesDe = ["rei_sitiado", "capitao_bandido", "cleriga_corrompida", "guardiao_gelo", "devorador_selva"];
    for (const kind of chefesDe) {
      T.limpa();
      herdeiroTeste.licoes.delete(p.id);
      const b = spawnMob(dim, kind, T.em(0, 9), { tag: "fendas_teste", hpmul: 10 })!;
      b.addEffect("weakness", 4000, { amplifier: 10, showParticles: false });
      await wait(20);
      const [acao, licao] = Object.entries(DE_CHEFE[`fendas:${kind}`])[0];
      b.setProperty("fendas:acao", Number(acao));
      await wait(6);
      check(`lição: aprende com ${kind}`, herdeiroTeste.licoes.get(p.id)?.nome === licao.nome, JSON.stringify(herdeiroTeste.licoes.get(p.id)));
      b.remove();
    }

    // cada cópia faz o que promete
    const copias: [Tipo, number][] = [["corte", 3], ["investida", 5], ["puxao", 8], ["onda", 3], ["tiro", 9], ["areia", 4], ["espinhos", 5]];
    for (const [tipo, z] of copias) {
      T.limpa();
      await T.poe(T.eu, 0, -4);
      await T.poe(amigo, 2, -4 + z);
      const e = await T.alvo(0, -4 + z);
      await T.olha(e);
      herdeiroTeste.licoes.set(p.id, { nome: tipo, tipo });
      const h = T.vida(e);
      const feriu = await T.ferido(async () => {
        await T.usa("licao_aprendida");
        await wait(8);
      });
      check(`lição (${tipo}): fere o inimigo e não o amigo`, T.vida(e) < h && feriu === 0, `${(h - T.vida(e)).toFixed(2)} / ${feriu}`);
    }
    q.removeEffect("strength");
    await T.poe(amigo, 2, -4);
    herdeiroTeste.licoes.set(p.id, { nome: "grito", tipo: "grito" });
    await T.usa("licao_aprendida");
    check("lição (grito): anima o grupo", !!q.getEffect("strength"));

    // ---- Teimosia ----
    T.limpa();
    await T.poe(T.eu, 0, 0);
    await T.poe(amigo, -10, -10);
    const e = await T.alvo(0, 3);
    p.removeEffect("strength");
    p.removeEffect("resistance");
    T.cura();
    const cheio = await T.fere(e, p, 10);
    c = await T.usa("teimosia_povo");
    T.cobrou("teimosia", c, 30, 0, 4800);
    health(p)!.setCurrentValue(2);
    const baixo = await T.fere(e, p, 10);
    check("teimosia: quanto menos vida, mais forte", cheio > 0 && baixo > cheio * 1.4, `${cheio.toFixed(2)} -> ${baixo.toFixed(2)}`);
    for (let i = 0; i < 2; i++) {
      await wait(12);
      dealDamage(p, 2000, e, "entityAttack");
      await wait(2);
    }
    check("teimosia: não cai abaixo de 1", living(p) && health(p)!.currentValue >= 0.99, `${health(p)?.currentValue}`);
    await wait(250);
    await T.olha(T.em(0, 5));
    await T.usa("armadilha_estrada");
    await T.usa("estandarte_povo");
    T.cura();
    check("teimosia: acaba", !herdeiroTeste.teimosos.size);
    dealDamage(p, 2000, e, "entityAttack");
    await wait(4);
    check("teimosia: depois, o golpe fatal derruba", !living(p));
    check("limpeza: a morte tira armadilhas e estandarte", !herdeiroTeste.armadilhas.length && !herdeiroTeste.estandartes.size);
    await T.renasce(T.eu, 0, 0);
    log("[simherdeiro] fim", maxSt(getData(p)));
  });
  chefes.forEach((c, i) => (c.pausa = antes[i]));
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simherdeiro") void run();
});
