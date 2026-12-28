/** Alquimia (0.15.54): os treze preparos. scriptevent fendas:simpreparos (SÓ no mundo de teste; uns 2 minutos) */
import { BlockVolume, Entity, EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { migrate, semRequisito } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { getMarks } from "../combat/combat";
import { definePvp } from "../combat/pvp";
import { getRT, maxMp } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, health, log, vidaExtra } from "../core/util";
import { ajusteDe, fatorRegen } from "../magia/ajustes";
import { estaConjurando } from "../magia/conjuracao";
import { tem } from "../magia/estados";
import { freios } from "../magia/freios";
import { ilusaoTeste } from "../magia/ilusao";
import { FORCA_ITEM, PREPAROS } from "../magia/preparos_dados";
import {
  BOBAGENS, DESCRICAO, Frasco, NUM, aduba, armaPara, borra, bruxaGancho, danoDoOleo, enxerga, estadoDe, kitPreparos, oleoDe, preparosTeste, quebra,
  recusa, terminouDeUsar, usa, voando, zonas,
} from "../magia/preparos_efeitos";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("preparos", "herdeiro", 9700, async (T) => {
    const { check, p, amigo, dim, C } = T;
    const q = amigo.p;
    const X = Math.floor(C.x), Y = C.y, Z = Math.floor(C.z);
    const hora = world.getTimeOfDay();
    const cont = (j: Player) => j.getComponent("minecraft:inventory")!.container;
    const eq = () => p.getComponent("minecraft:equippable")!;
    const vida = (e: Entity) => health(e)?.currentValue ?? 0;
    const item = (id: string, forca = 1) => {
      const it = new ItemStack(id, 1);
      if (forca > 1) it.setDynamicProperty(FORCA_ITEM, forca);
      return it;
    };
    const bebe = async (id: string, forca = 1, j: Player = p) => {
      terminouDeUsar(j, item(id, forca));
      await wait(3);
    };
    const cura = () => {
      for (const j of [p, q]) health(j)!.resetToMaxValue();
    };
    const limpa = async () => {
      preparosTeste.zera(p);
      preparosTeste.zera(q);
      T.limpa();
      for (const type of ["minecraft:husk", "minecraft:cow"]) for (const e of dim.getEntities({ type, location: C, maxDistance: 60 })) e.remove();
      p.removeEffect("slowness");
      p.removeEffect("jump_boost");
      p.extinguishFire(false);
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, -12, -12);
      await T.olha({ x: C.x, y: C.y + 1.6, z: C.z + 12 });
      cura();
      await wait(12);
    };
    const alvo = async (x: number, z: number, chefe = false) => {
      const e = await T.alvo(x, z, chefe);
      health(e)!.resetToMaxValue();
      return e;
    };
    /** golpe do jogador, fora da janela do anterior; devolve a vida tirada, na escala do jogador */
    const bate = async (e: Entity, dano = 10) => {
      await wait(14);
      // pelas costas o golpe vale 1,5, e a vaca vira sozinha: cada medida começa com o alvo de frente e a postura inteira
      e.teleport(e.location, { facingLocation: { ...p.location, y: p.location.y + 1 }, keepVelocity: false });
      await wait(1);
      Object.assign(getMarks(e), { post: 0, stunUntil: 0 });
      health(e)!.resetToMaxValue();
      const antes = vida(e);
      dealDamage(e, dano, p, "entityAttack");
      const depois = vida(e);
      await wait(2);
      return (antes - depois) * vidaExtra(e);
    };
    /** golpe de um inimigo no boneco */
    const leva = async (e: Entity, dano = 5) => {
      await wait(14);
      cura();
      const antes = vida(p);
      dealDamage(p, dano, e, "entityAttack");
      const depois = vida(p);
      await wait(2);
      return antes - depois;
    };

    try {
      semRequisito.add(p.id);
      migrate(p);
      await T.poe(amigo, -12, -12);
      definePvp(p, false);
      definePvp(q, false);

      // ---- itens ----
      cont(p).clearAll();
      kitPreparos(p, 2);
      const dados: ItemStack[] = [];
      for (let i = 0; i < cont(p).size; i++) {
        const it = cont(p).getItem(i);
        if (it) dados.push(it);
      }
      check("itens: os treze, um por vaga, com descrição e força", PREPAROS.every((r) => dados.some((it) => it.typeId === r.id && it.getLore().length >= 2 && it.maxAmount === 1 && it.getDynamicProperty(FORCA_ITEM) === 2)), `${dados.length}`);
      check("itens: descrição cabe no jogo (50 letras)", Object.values(DESCRICAO).every((l) => l.every((x) => x.length <= 50)));
      check("itens: preço escrito nas poções de bruxa", PREPAROS.filter((r) => r.tipo === "bruxa").every((r) => DESCRICAO[r.id].some((l) => l.includes("Preço"))));
      cont(p).clearAll();

      // ---- Sangue de Prata ----
      await limpa();
      const agressor = await alvo(0, 9);
      const conjura = async () => {
        eq().setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_erudito", 1));
        const d = getData(p), r = getRT(p);
        d.equip = ["meteoro"];
        d.abilSel = { ...(d.abilSel ?? {}), cajado: "meteoro" };
        d.bonus.men = 40;
        r.mp = maxMp(d);
        r.cd.delete("meteoro");
        castSelected(p);
        await wait(3);
      };
      await conjura();
      check("prata: sem o elixir, o golpe desfaz a magia", estaConjurando(p) && (await leva(agressor, 3)) > 0 && !estaConjurando(p), `${estaConjurando(p)}`);
      await wait(40);
      await bebe("fendas:elixir_prata");
      await conjura();
      check("prata: não bebe no meio da conjuração", recusa(p, "fendas:elixir_coruja") !== "");
      const t1 = await leva(agressor, 3);
      check("prata: o golpe fere mas não desfaz", t1 > 0 && estaConjurando(p), `tirou ${t1.toFixed(1)}`);
      check("prata: gasta no primeiro golpe que salva", !estadoDe(p).elixir);
      for (let i = 0; i < 120 && estaConjurando(p); i++) await wait(2);
      await wait(100);
      await conjura();
      await leva(agressor, 3);
      check("prata: vale para uma magia só", !estaConjurando(p));

      // ---- Olho de Coruja ----
      await limpa();
      const atras = await alvo(0, 8);
      const aberto = await alvo(5, 4);
      dim.fillBlocks(new BlockVolume({ x: X - 2, y: Y, z: Z + 4 }, { x: X + 2, y: Y + 3, z: Z + 4 }), "minecraft:stone");
      dim.getBlock({ x: X - 4, y: Y, z: Z + 2 })!.setType("minecraft:chest");
      eq().setEquipment(EquipmentSlot.Mainhand, undefined);
      await bebe("fendas:elixir_prata");
      await bebe("fendas:elixir_coruja");
      check("coruja: troca o elixir anterior", estadoDe(p).elixir?.id === "fendas:elixir_coruja");
      const v = enxerga(p);
      check("coruja: acha o inimigo atrás da parede", v.some((x) => x.id === atras.id && x.escondido), v.map((x) => `${x.bau ? "baú" : "bicho"}:${x.escondido}`).join(" "));
      check("coruja: o que está à vista não conta como escondido", v.some((x) => x.id === aberto.id && !x.escondido));
      check("coruja: mostra o baú", v.some((x) => x.bau));
      check("coruja: figurante de missão fica de fora", (atras.addTag("fendas_missao"), !enxerga(p).some((x) => x.id === atras.id)));
      atras.removeTag("fendas_missao");
      estadoDe(p).elixir!.resta = 20;
      await wait(40);
      check("coruja: acaba", !estadoDe(p).elixir);
      dim.fillBlocks(new BlockVolume({ x: X - 2, y: Y, z: Z + 4 }, { x: X + 2, y: Y + 3, z: Z + 4 }), "minecraft:air");
      dim.getBlock({ x: X - 4, y: Y, z: Z + 2 })!.setType("minecraft:air");

      // ---- óleos ----
      await limpa();
      const sent = await alvo(0, 3);
      // um morto-vivo e um bicho vivo do jogo, com vida de sobra
      const [morto, bovino] = (["minecraft:husk", "minecraft:cow"] as const).map((tipo, i) => {
        const e = dim.spawnEntity(tipo, { x: C.x + 3 - 6 * i, y: Y, z: C.z + 3 });
        e.addTag("fendas_teste");
        e.setDynamicProperty("fendas:hpmul", 20);
        e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
        return e;
      });
      await wait(10);
      cont(p).clearAll();
      p.selectedSlotIndex = 0;
      eq().setEquipment(EquipmentSlot.Mainhand, undefined);
      check("óleo: sem arma, recusa", recusa(p, "fendas:oleo_fogo") !== "");
      const espada = () => new ItemStack("minecraft:iron_sword", 1);
      /** a arma na mão, na vaga 0 (o boneco do jogo liga as duas; o de mentira não) */
      const empunha = (it: ItemStack) => {
        cont(p).setItem(0, it);
        eq().setEquipment(EquipmentSlot.Mainhand, it);
      };
      empunha(espada());
      const seco = await bate(sent);
      const secoM = await bate(morto);
      const secoV = await bate(bovino);
      await bebe("fendas:oleo_fogo");
      const armada = cont(p).getItem(0)!;
      eq().setEquipment(EquipmentSlot.Mainhand, armada);
      check("óleo: passa na arma da barra, sem trocar o item", armada.typeId === "minecraft:iron_sword" && oleoDe(armada)?.el === "fogo" && armaPara(p) === 0);
      const comFogo = await bate(sent);
      check("óleo: fogo soma dano e acende", comFogo > seco + 0.5 && tem(sent, "chamas"), `${seco.toFixed(2)} -> ${comFogo.toFixed(2)}`);
      check("óleo: gasta um golpe", oleoDe(armada)!.golpes === NUM.oleoGolpes[0] - 1, `${oleoDe(armada)!.golpes}`);
      const antes = preparosTeste.todos().size;
      await bebe("fendas:oleo_gelo");
      const gelada = cont(p).getItem(0)!;
      eq().setEquipment(EquipmentSlot.Mainhand, gelada);
      check("óleo: um por arma, o novo troca", oleoDe(gelada)?.el === "gelo" && preparosTeste.todos().size === antes);
      await bate(sent);
      check("óleo: geada deixa gelado", tem(sent, "gelado") || tem(sent, "congelado"));
      await bebe("fendas:oleo_sagrado", 3);
      eq().setEquipment(EquipmentSlot.Mainhand, cont(p).getItem(0));
      const vivo = await bate(bovino);
      const contraMorto = await bate(morto);
      check("óleo: sagrado só pesa em morto ou corrompido", Math.abs(vivo - secoV) < 0.3 && contraMorto > secoM + 3, `vivo ${secoV.toFixed(2)}->${vivo.toFixed(2)} morto ${secoM.toFixed(2)}->${contraMorto.toFixed(2)}`);
      const o = oleoDe(cont(p).getItem(0))!;
      o.golpes = 1;
      await bate(sent);
      check("óleo: seca no último golpe", !oleoDe(cont(p).getItem(0)));
      const encantada = (nivel: number) =>
        ({ getComponent: () => ({ getEnchantments: () => [{ type: { id: "fire_aspect" }, level: nivel }] }) }) as unknown as ItemStack;
      const nivel = (n: number) => danoDoOleo(encantada(n), { el: "fogo", f: 1, golpes: 1, resta: 1 }, sent);
      check("óleo: não soma além do encantamento", nivel(2) === 0 && nivel(1) > 0 && nivel(1) < NUM.oleoDano.fogo[0], `${nivel(1)} ${nivel(2)}`);
      // arco: a flecha leva o óleo; o golpe com o arco na mão, não
      empunha(new ItemStack("minecraft:bow", 1));
      await bebe("fendas:oleo_fogo");
      eq().setEquipment(EquipmentSlot.Mainhand, cont(p).getItem(0));
      const usos = () => oleoDe(cont(p).getItem(0))?.golpes ?? -1;
      await bate(sent);
      check("óleo: bater com o arco não gasta", usos() === NUM.oleoGolpes[0], `${usos()}`);
      await wait(14);
      const flecha = dim.spawnEntity("minecraft:arrow", { x: C.x, y: Y + 6, z: C.z });
      sent.applyDamage(4, { damagingProjectile: flecha, damagingEntity: p } as never);
      await wait(2);
      check("óleo: a flecha do arco leva o óleo", usos() === NUM.oleoGolpes[0] - 1, `${usos()}`);
      if (flecha.isValid) flecha.remove();

      // ---- frascos ----
      await limpa();
      cont(p).clearAll();
      p.selectedSlotIndex = 0;
      const comum = await alvo(0, 7);
      const chefe = await alvo(2, 7, true);
      await T.olha({ x: C.x, y: Y + 0.5, z: C.z + 7 });
      cont(p).setItem(0, item("fendas:frasco_nevoa"));
      usa(p, "fendas:frasco_nevoa", item("fendas:frasco_nevoa"));
      check("frasco: sai da mão e voa", !cont(p).getItem(0) && voando.length === 1);
      await wait(3);
      const alto = voando[0]?.pos.y ?? 0;
      await wait(40);
      const z = zonas[0];
      check("frasco: cai longe, num arco", !voando.length && !!z && Math.hypot(z.c.x - C.x, z.c.z - C.z) > 3 && alto > Y, z ? `${(z.c.x - C.x).toFixed(1)} ${(z.c.z - C.z).toFixed(1)} y ${(z.c.y - Y).toFixed(1)}` : "sem área");
      if (z) z.c = { x: C.x + 1, y: Y, z: C.z + 7 };
      check("névoa: o comum perde o alvo", !!freios.distraido?.(comum));
      check("névoa: o chefe não", !freios.distraido?.(chefe) && !freios.naoVe?.(p, chefe));
      if (z) z.ate = system.currentTick;
      await wait(12);
      check("névoa: acaba", !zonas.length && !freios.distraido?.(comum));
      const no = { x: C.x + 1, y: Y, z: C.z + 7 };
      const joga = (qual: string) => {
        preparosTeste.zera(p);
        usaQuebra(p, qual, no);
      };
      health(comum)!.resetToMaxValue();
      health(chefe)!.resetToMaxValue();
      const c0 = vida(comum), h0 = vida(chefe);
      joga("acido");
      await wait(50);
      const dc = (c0 - vida(comum)) * vidaExtra(comum), dh = (h0 - vida(chefe)) * vidaExtra(chefe);
      check("ácido: fere ao longo do tempo", dc > 1, dc.toFixed(1));
      check("ácido: corrói; chefe bem menos", preparosTeste.corroidos.get(comum.id)?.mult === NUM.acido.couraca && preparosTeste.corroidos.get(chefe.id)?.mult === NUM.acido.couracaForte && dh < dc, `${dc.toFixed(1)} x ${dh.toFixed(1)}`);
      comum.removeEffect("slowness");
      chefe.removeEffect("slowness");
      const chao = dim.getBlock({ x: no.x, y: Y - 1, z: no.z })!.typeId;
      joga("gelo");
      await wait(20);
      check("gelo: gela quem está em cima", tem(comum, "gelado") || tem(comum, "congelado"));
      check("gelo: chefe quase não sente", (chefe.getEffect("slowness")?.amplifier ?? 0) < 10);
      check("gelo: não mexe no chão", dim.getBlock({ x: no.x, y: Y - 1, z: no.z })!.typeId === chao && dim.getBlock(no)!.isAir);

      // ---- PvP ----
      await limpa();
      await T.poe(amigo, 0, 7);
      const noAmigo = async () => {
        cura();
        const a = vida(q);
        joga("acido");
        await wait(45);
        preparosTeste.zera(p);
        return a - vida(q);
      };
      const paz = await noAmigo();
      check("PvP desligado: o ácido não fere o amigo", paz <= 0, paz.toFixed(2));
      definePvp(p, true);
      definePvp(q, true);
      const guerra = await noAmigo();
      check("PvP ligado: fere", guerra > 0, guerra.toFixed(2));
      definePvp(p, false);
      definePvp(q, false);

      // ---- Troca-Pele ----
      await limpa();
      const bicho = await alvo(0, 4);
      const patrao = await alvo(4, 4, true);
      const base = await leva(patrao, 5);
      await bebe("fendas:bruxa_trocapele");
      check("troca-pele: os daquele tipo não o veem", !!freios.naoVe?.(p, bicho), estadoDe(p).bruxa?.alvo);
      check("troca-pele: o chefe vê", !freios.naoVe?.(p, patrao));
      const doBicho = await leva(bicho, 5);
      check("troca-pele: o golpe do enganado não chega", doBicho <= 0, doBicho.toFixed(2));
      const doChefe = await leva(patrao, 5);
      check("troca-pele: preço, o resto fere mais", doChefe > base * 1.1, `${base.toFixed(2)} -> ${doChefe.toFixed(2)}`);
      await bate(bicho, 2);
      check("troca-pele: acaba quando você bate", !estadoDe(p).bruxa && !freios.naoVe?.(p, bicho));
      check("troca-pele: o preço continua", !!estadoDe(p).preco.pele);

      // ---- Beijo do Sapo ----
      await limpa();
      await bebe("fendas:bruxa_sapo");
      check("sapo: pulo alto", (p.getEffect("jump_boost")?.amplifier ?? 0) === 3);
      cura();
      const a0 = vida(p);
      p.applyDamage(8, { cause: "fall" as never });
      check("sapo: a queda não fere", vida(p) >= a0, `${a0} -> ${vida(p)}`);
      p.teleport({ x: C.x, y: Y + 6, z: C.z }, { keepVelocity: false });
      await wait(5);
      for (let i = 0; i < 60 && !p.isOnGround; i++) await wait(1); // cai de verdade
      await wait(4);
      check("sapo: lodo onde cai", zonas.some((x) => x.qual === "lodo"));
      estadoDe(p).bruxa!.resta = 10;
      await wait(15);
      check("sapo: depois, as pernas pesam", !estadoDe(p).bruxa && !!estadoDe(p).preco.pernas && p.getEffect("slowness")?.amplifier === 1 && !p.getEffect("jump_boost"));

      // ---- Filtro da Mentira ----
      await limpa();
      const um = await alvo(0, 5);
      const rei = await alvo(3, 5, true);
      const cheio = vida(p);
      await bebe("fendas:bruxa_mentira");
      check("mentira: preço em vida", vida(p) < cheio * 0.85 && vida(p) > 0, `${cheio} -> ${vida(p)}`);
      await wait(14);
      check("mentira: a cópia existe e o comum vai atrás", ilusaoTeste.miragens.size === 1 && ilusaoTeste.iludidos.has(um.id), `${ilusaoTeste.miragens.size}`);
      check("mentira: o chefe não", !ilusaoTeste.iludidos.has(rei.id));

      // ---- Lágrima da Lua (troca o filtro) ----
      world.setTimeOfDay(6000);
      await wait(2);
      check("lua: de dia recusa", recusa(p, "fendas:bruxa_lua") !== "");
      world.setTimeOfDay(18000);
      await wait(2);
      // a maestria já mexe no poder: a lua se mede contra isto
      const antesLua = ajusteDe(p, "meteoro");
      const voltaAntes = fatorRegen(p);
      await bebe("fendas:bruxa_lua");
      await wait(4);
      check("lua: a troca desfaz a cópia", estadoDe(p).bruxa?.id === "fendas:bruxa_lua" && ilusaoTeste.miragens.size === 0);
      const aj = ajusteDe(p, "meteoro");
      check("lua: magia mais forte e barata, mana mais rápida", aj.poder > antesLua.poder * 1.1 && aj.mana < antesLua.mana * 0.85 && fatorRegen(p) > voltaAntes * 1.1, `${aj.poder} ${aj.mana} ${fatorRegen(p)}`);
      world.setTimeOfDay(1000);
      await wait(10);
      const depois = ajusteDe(p, "meteoro");
      check("lua: amanheceu, vem o cansaço", !estadoDe(p).bruxa && !!estadoDe(p).preco.cansaco && depois.poder < antesLua.poder * 0.9 && fatorRegen(p) < voltaAntes * 0.6, `${depois.poder} ${fatorRegen(p)}`);
      // sair e voltar não apaga o preço
      preparosTeste.estados.delete(p.id);
      check("persistência: o cansaço fica depois de sair", !!estadoDe(p).preco.cansaco);

      // ---- vantagem da bruxa ----
      await limpa();
      const tinha = bruxaGancho.tem;
      bruxaGancho.tem = () => true;
      await bebe("fendas:bruxa_sapo");
      const longa = estadoDe(p).bruxa!.resta;
      bruxaGancho.tem = tinha;
      check("bruxa: o conjunto alonga (gancho trocável)", longa > NUM.sapo.ticks[0] * 1.1, `${longa}`);

      // ---- morte ----
      await bebe("fendas:bruxa_trocapele", 1, q);
      check("morte: antes, com efeito", !!estadoDe(q).bruxa);
      q.kill();
      await wait(10);
      check("morte: apaga efeito e preço", !estadoDe(q).bruxa && !estadoDe(q).preco.pele);
      amigo.s.respawn();
      await wait(20);

      // ---- borra ----
      await limpa();
      let erros = 0;
      for (let i = 0; i < BOBAGENS.length; i++)
        try {
          borra(p, i);
        } catch {
          erros++;
        }
      await wait(70);
      check("borra: os seis efeitos bobos", !erros && BOBAGENS.length >= 5);
      const onde = { x: X + 2, y: Y, z: Z + 2 };
      dim.getBlock({ x: onde.x, y: Y - 1, z: onde.z })!.setType("minecraft:farmland");
      dim.getBlock(onde)!.setType("minecraft:wheat");
      cont(p).clearAll();
      p.selectedSlotIndex = 0;
      cont(p).setItem(0, item("fendas:borra"));
      const cresc = () => dim.getBlock(onde)!.permutation.getState("growth" as never) as unknown as number;
      const g0 = cresc();
      check("borra: aduba um passo e se gasta", aduba(p, onde, 0) && cresc() === g0 + 1 && !cont(p).getItem(0), `${g0} -> ${cresc()}`);
      cont(p).setItem(0, item("fendas:borra"));
      check("borra: adubo fraco, às vezes nada", aduba(p, onde, 0.99) && cresc() === g0 + 1);
      dim.getBlock(onde)!.setType("minecraft:air");
      dim.getBlock({ x: onde.x, y: Y - 1, z: onde.z })!.setType("minecraft:stone");
    } finally {
      preparosTeste.zera(p);
      preparosTeste.zera(q);
      world.setTimeOfDay(hora);
      for (const e of dim.getEntities({ type: "minecraft:husk", location: C, maxDistance: 60 })) e.remove();
      log("[simpreparos] fim");
    }
  });
}

/** quebra um frasco direto no ponto (o arco já foi provado no arremesso) */
function usaQuebra(p: Player, qual: string, onde: { x: number; y: number; z: number }) {
  quebra(p, qual as Frasco, 1, p.dimension, onde);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpreparos") void run();
});
