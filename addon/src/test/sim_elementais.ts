/** Elementais com ideia própria (0.15.52): cada magia e as reações entre elas. scriptevent fendas:simelementais (SÓ no mundo de teste; uns 3 minutos) */
import { Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { migrate, semRequisito } from "../build/memory";
import { castSelected, targetPoint } from "../classes/abilities";
import { getRT, maxMp } from "../combat/state";
import { PVP } from "../combat/pvp";
import { getData } from "../core/data";
import { dealDamage, health, log, now, vidaExtra } from "../core/util";
import { conjuracaoDe, encerraSustentada, estaConjurando, sustentando } from "../magia/conjuracao";
import { EL, brasas, cravadas_, estaCravada, prisoes } from "../magia/elementais";
import { cargaDe } from "../magia/continuas";
import { atinge, estadosTeste, tem } from "../magia/estados";
import { larga } from "../magia/favores";
import { paraEfeitos } from "../magia/formas";
import { devolveBlocos } from "../magia/temporarios";
import { palco, wait } from "./sim_poderes_shadar";

const MAGIAS = ["labareda", "brasa", "muralha_chamas", "rajada_fogo", "jato_dagua", "lanca_gelo", "prisao_gelo", "jato_glacial", "corrente_raios", "mare", "lanca_raios", "meteoro", "tempestade", "trilha_gelo"];

async function run() {
  await palco("elementais", "herdeiro", 9100, async (T) => {
    const { check, p, amigo, dim, C } = T;
    const q = amigo.p;
    const X = Math.floor(C.x), Y = C.y, Z = Math.floor(C.z);
    semRequisito.add(p.id);
    migrate(p); // no primeiro uso ela reescreveria as magias equipadas
    /** vida perdida por golpe, na escala que o jogador vê (a nativa vezes a vida extra), já com a couraça */
    const golpes: { em: string; dano: number; t: number; de?: string }[] = [];
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => void golpes.push({ em: ev.hurtEntity.id, dano: ev.damage * vidaExtra(ev.hurtEntity), t: now(), de: `${ev.damageSource.cause}/${ev.damageSource.damagingEntity?.typeId ?? "ninguém"}` }));
    const de = (e: Entity, desde = 0) => golpes.filter((g) => g.em === e.id && g.t >= desde).map((g) => g.dano);
    const maior = (v: number[]) => Math.max(0, ...v);
    const soma = (v: number[]) => v.reduce((a, b) => a + b, 0);
    const txt = (v: number[]) => v.map((x) => x.toFixed(1)).join("/") || "nada";

    const prepara = (id: string) => {
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_erudito", 1));
      const d = getData(p), r = getRT(p);
      d.equip = [...MAGIAS];
      d.abilSel = { ...(d.abilSel ?? {}), cajado: id };
      d.bonus.men = 40;
      r.mp = maxMp(d);
      r.cd.delete(id);
    };
    /** lança e espera sair */
    const lanca = async (id: string, extra = 2) => {
      prepara(id);
      castSelected(p);
      await wait(2);
      for (let i = 0; i < 100 && estaConjurando(p); i++) await wait(1);
      await wait(extra);
    };
    const limpa = async () => {
      encerraSustentada(p, "golpe");
      T.limpa();
      paraEfeitos();
      estadosTeste.recarga.clear();
      estadosTeste.imune.clear();
      p.extinguishFire(false);
      await T.poe(T.eu, 0, 0);
      await T.olha({ x: C.x, y: C.y + 1.6, z: C.z + 12 });
      await wait(25);
      golpes.length = 0;
    };
    const alvo = async (x: number, z: number) => {
      const e = await T.alvo(x, z);
      health(e)!.resetToMaxValue();
      return e;
    };
    /** golpe de verdade do jogador, fora da janela do anterior */
    const bate = async (e: Entity, dano: number) => {
      await wait(12);
      dealDamage(e, dano, p, "magic", "arcano");
      await wait(1);
    };
    const zde = (e: Entity) => e.location.z - C.z;
    /** diário: onde está, quanto tem de vida e quando apanhou */
    const nota = (que: string, ...es: Entity[]) =>
      log("[simelementais] DIÁRIO", que, "t", now(), "mana", getRT(p).mp.toFixed(0), "segura", sustentando(p) ?? "nada", ...es.map((e) => (e.isValid ? `| ${(e.location.x - C.x).toFixed(1)} ${(e.location.y - C.y).toFixed(1)} ${zde(e).toFixed(1)} vida ${health(e)?.currentValue.toFixed(2)}/${health(e)?.effectiveMax} nome ${e.nameTag} golpes ${golpes.filter((x) => x.em === e.id).map((x) => `${x.dano.toFixed(1)}@${x.t}(${x.de})`).join(" ")}` : "| sumiu")));

    try {
      await T.poe(amigo, -12, -12);

      // ---- Labareda: queima-roupa ----
      await limpa();
      let a = await alvo(0, 5);
      await T.olha(a);
      await lanca("labareda", 10);
      const longe = de(a)[0] ?? 0;
      await limpa();
      a = await alvo(0, 2);
      await T.olha(a);
      await lanca("labareda", 10);
      const perto = de(a)[0] ?? 0;
      check("labareda: de perto fere bem mais", longe > 0 && perto > longe * 1.5, `${longe.toFixed(1)} a 5 blocos, ${perto.toFixed(1)} a 2`);
      check("labareda: de perto joga para trás", zde(a) > 2.3, zde(a).toFixed(1));

      // ---- Brasa: gruda, é alimentada e estoura ----
      await limpa();
      a = await alvo(0, 6);
      await T.olha(a);
      await lanca("brasa", 3);
      let B = [...brasas].find((x) => x.preso?.id === a.id);
      check("brasa: gruda no alvo mirado e o acende", !!B && tem(a, "chamas") && de(a).length === 1, txt(de(a)));
      const base = de(a)[0] ?? 0;
      for (let i = 0; i < 3; i++) await bate(a, base * 2 + 4);
      check("brasa: cada golpe alimenta", !B || B.nivel === 3, String(B?.nivel));
      await wait(EL.brasa.presa > 0 ? 16 : 0);
      check("brasa: no terceiro golpe estoura forte", !brasas.size && maior(de(a)) > base * EL.brasa.estouro[3] * 0.8, `base ${base.toFixed(1)}, maior ${maior(de(a)).toFixed(1)}`);

      await limpa();
      a = await alvo(0, 6);
      await T.olha(a);
      await lanca("brasa", 3);
      const b1 = de(a)[0] ?? 0;
      await wait(EL.brasa.presa + 10);
      check("brasa: sem golpe nenhum estoura sozinha, mais fraca", !brasas.size && maior(de(a)) > b1 * 2 && maior(de(a)) < b1 * EL.brasa.estouro[3], txt(de(a)));

      await limpa();
      await T.olha({ x: C.x, y: C.y, z: C.z + 7 });
      await lanca("brasa", 3);
      check("brasa: no chão fica de tocaia", brasas.size === 1 && ![...brasas][0].preso);
      a = await alvo(2, 7);
      await wait(EL.brasa.voo + 10);
      B = [...brasas][0];
      check("brasa: pula no primeiro que passa", B?.preso?.id === a.id && de(a).length >= 1, txt(de(a)));
      atinge(a, "agua", p);
      await wait(6);
      check("brasa: água apaga, sem estouro", !brasas.size && de(a).length === 1, txt(de(a)));

      // ---- Muralha: ninguém passa ----
      await limpa();
      await T.olha({ x: C.x, y: C.y + 1.6, z: C.z + 12 });
      await lanca("muralha_chamas", 6);
      a = await alvo(0, 4.4);
      await wait(8);
      check("muralha: quem encosta se queima e é jogado de volta", de(a).length >= 1 && zde(a) > 4.8, `${txt(de(a))} z=${zde(a).toFixed(1)}`);

      // ---- Rajada: a fornalha cresce ----
      await limpa();
      a = await alvo(0, 11.8);
      await T.olha(a);
      await lanca("rajada_fogo", 6);
      check("rajada: no começo não alcança longe", sustentando(p) === "rajada_fogo" && !de(a).length, txt(de(a)));
      await wait(EL.rajada.aquece + 30);
      check("rajada: segurando, o sopro cresce e alcança", de(a).length >= 2, txt(de(a)));
      encerraSustentada(p);
      await limpa();
      a = await alvo(0, 5);
      await T.olha(a);
      await lanca("rajada_fogo", 14);
      const frio = de(a)[0] ?? 0;
      await wait(EL.rajada.aquece + 26);
      const quente = maior(de(a));
      check("rajada: e esquenta", frio > 0 && quente > frio * 1.4, `${frio.toFixed(1)} -> ${quente.toFixed(1)}`);
      encerraSustentada(p);

      // ---- Jato d'água: o baque ----
      await limpa();
      a = await alvo(0, 5);
      await T.olha(a);
      await lanca("jato_dagua", 30);
      const soltos = de(a).length;
      check("jato: sem parede, um golpe só, e molha", soltos === 1 && tem(a, "molhado"), txt(de(a)));
      await limpa();
      const parede = [-1, 0, 1].flatMap((dx) => [0, 1, 2].map((dy) => ({ x: X + dx, y: Y + dy, z: Z + 8 })));
      for (const b of parede) dim.getBlock(b)!.setType("minecraft:stone");
      a = await alvo(0, 6.5);
      await T.olha(a);
      await lanca("jato_dagua", 34);
      check("jato: contra a parede leva o baque", de(a).length === 2 && de(a)[1] > de(a)[0] * 1.3, txt(de(a)));
      for (const b of parede) dim.getBlock(b)!.setType("minecraft:air");

      // ---- Lança de Gelo: cravada ----
      await limpa();
      a = await alvo(0, 6);
      let viz = await alvo(1.5, 7);
      await T.olha(a);
      await lanca("lanca_gelo", 14);
      const l0 = de(a)[0] ?? 0;
      nota("lança cravada", a, viz);
      check("lança: fica cravada", estaCravada(p, a) && l0 > 0, txt(de(a)));
      golpes.length = 0;
      await bate(a, l0 + 4);
      await wait(16);
      nota("lança partida", a, viz);
      check("lança: outro golpe a parte em estilhaços", !estaCravada(p, a) && maior(de(a)) > l0 * 1.05 && de(viz).length >= 1, `alvo ${txt(de(a))}, vizinho ${txt(de(viz))}`);
      await limpa();
      a = await alvo(0, 6);
      await T.olha(a);
      await lanca("lanca_gelo", 14);
      await wait(EL.lanca.dura + 10);
      check("lança: sem golpe o gelo some sozinho", !estaCravada(p, a) && de(a).length === 1 && !cravadas_(), txt(de(a)));

      await limpa();
      a = await alvo(0, 6);
      await T.olha(a);
      await lanca("lanca_gelo", 20);
      golpes.length = 0;
      await lanca("lanca_gelo", 40);
      check("lança: a segunda parte a primeira uma vez só e fica no lugar", de(a).length === 2 && estaCravada(p, a), txt(de(a)));

      // ---- Prisão: rachaduras e golpe forte ----
      await limpa();
      a = await alvo(0, 6);
      await T.olha(a);
      await lanca("prisao_gelo", 3);
      check("prisão: prende", tem(a, "congelado") && prisoes.has(a.id));
      golpes.length = 0;
      await bate(a, 8);
      await bate(a, 8);
      const rachas = prisoes.get(a.id)?.rachas;
      await wait(EL.prisao.dura);
      const fimFraco = maior(de(a));
      check("prisão: golpes fracos racham e somam no fim", rachas === 2 && !prisoes.has(a.id) && fimFraco > 8 * 1.5, `rachas ${rachas}, golpes ${txt(de(a))}`);
      await limpa();
      a = await alvo(0, 6);
      await T.olha(a);
      await lanca("prisao_gelo", 3);
      golpes.length = 0;
      await bate(a, fimFraco * 2);
      await wait(16);
      check("prisão: golpe forte quebra na hora e dobra", !prisoes.has(a.id) && !tem(a, "congelado") && maior(de(a).slice(1)) > fimFraco * 1.3, `sozinho ${fimFraco.toFixed(1)}, golpes ${txt(de(a))}`);

      // ---- Jato Glacial: congela e, insistindo, parte ----
      await limpa();
      a = await alvo(0, 5);
      await T.olha(a);
      await lanca("jato_glacial", 2);
      let congelou = false;
      for (let i = 0; i < 70; i++) {
        await wait(2);
        congelou ||= tem(a, "congelado");
        await T.olha(a);
      }
      encerraSustentada(p);
      const jt = de(a);
      check("jato glacial: congela e depois parte com um golpe pesado", congelou && maior(jt) > (jt[0] ?? 99) * 3, txt(jt));

      // ---- Corrente: carga que desce do céu ----
      await limpa();
      a = await alvo(0, 6);
      await T.olha(a);
      await lanca("corrente_raios", 60);
      const carga = cargaDe(p);
      const tick = de(a)[0] ?? 0;
      golpes.length = 0;
      encerraSustentada(p, "vontade");
      await wait(16);
      check("corrente: ao soltar, o trovão cai com a carga", carga >= 3 && maior(de(a)) > tick * 2.5, `carga ${carga}, pulso ${tick.toFixed(1)}, trovão ${maior(de(a)).toFixed(1)}`);
      await limpa();
      a = await alvo(0, 6);
      await T.olha(a);
      await lanca("corrente_raios", 60);
      golpes.length = 0;
      encerraSustentada(p, "golpe");
      await wait(16);
      check("corrente: levar golpe perde a carga", !de(a).length && !cargaDe(p), txt(de(a)));

      // ---- Maré: a onda corre sozinha ----
      await limpa();
      prepara("mare");
      const jato = larga(p, "mare", 8) + 2.8, corre = larga(p, "mare", EL.mare.longe) + 3.6; // boca e grossura; saída e raio
      const meio = Math.min(18, (jato + corre) / 2);
      a = await alvo(0, meio);
      await T.olha({ x: C.x, y: C.y + 1.2, z: C.z + 12 });
      nota("maré antes", a);
      await lanca("mare", 10);
      for (let i = 0; i < 8; i++) {
        nota("maré", a);
        await wait(5);
      }
      check("maré: o jorro não chega lá", sustentando(p) === "mare" && !de(a).length, `${txt(de(a))}; jato ${jato.toFixed(1)}, alvo ${meio.toFixed(1)}, onda ${corre.toFixed(1)}`);
      encerraSustentada(p, "vontade");
      await wait(30);
      check("maré: ao soltar, a onda corre, fere e molha", de(a).length === 1 && tem(a, "molhado"), txt(de(a)));

      // ---- Lança de Raios: procura água ----
      await limpa();
      const reto = await alvo(0, 7);
      const molhado = await alvo(3.5, 8);
      const seco = await alvo(-3.5, 8);
      atinge(molhado, "agua", p);
      await T.olha(reto);
      await lanca("lanca_raios", 4);
      const r0 = de(reto)[0] ?? 0, m0 = de(molhado)[0] ?? 0;
      check("lança de raios: entorta até o molhado e fere mais", r0 > 0 && m0 > r0 * 1.3 && !de(seco).length, `reto ${r0.toFixed(1)}, molhado ${m0.toFixed(1)}, seco ${txt(de(seco))}`);

      // ---- Meteoro: guiado e em cheio ----
      await limpa();
      a = await alvo(9, 9);
      await T.olha({ x: C.x, y: C.y, z: C.z + 10 });
      prepara("meteoro");
      castSelected(p);
      await wait(2);
      for (let i = 0; i < 100 && estaConjurando(p); i++) await wait(1);
      await T.olha(a);
      await wait(EL.meteoro.queda + 4);
      const cheio = de(a)[0] ?? 0;
      check("meteoro: segue o olhar enquanto cai", cheio > 0, txt(de(a)));
      await limpa();
      a = await alvo(0, 9);
      viz = await alvo(3.5, 9);
      await T.olha(a);
      await lanca("meteoro", EL.meteoro.queda + 6);
      check("meteoro: em cheio fere muito mais que quem está na beira", maior(de(a)) > maior(de(viz)) * 2 && maior(de(viz)) > 0, `centro ${maior(de(a)).toFixed(1)}, beira ${maior(de(viz)).toFixed(1)}`);

      // ---- Tempestade: o último é o grande ----
      await limpa();
      a = await alvo(0, 8);
      await T.olha(a);
      // a sorte fica como é: metade dos raios já procura o alvo. Uma sobra da magia anterior jogava o alvo para o alto bem na hora de mirar
      nota("tempestade: alvo nasceu", a);
      await wait(30);
      a.teleport(T.em(0, 8), { keepVelocity: false });
      health(a)!.resetToMaxValue();
      await wait(10);
      await T.olha(a);
      golpes.length = 0;
      const mirado = targetPoint(p, 26);
      log("[simelementais] DIÁRIO tempestade mira", (mirado.x - C.x).toFixed(1), (mirado.y - C.y).toFixed(1), (mirado.z - C.z).toFixed(1));
      await lanca("tempestade", 5);
      for (let i = 0; i < 9; i++) {
        nota("tempestade", a);
        await wait(10);
      }
      const tp = de(a);
      check("tempestade: o último raio é muito maior", tp.length >= 3 && maior(tp) > tp[0] * 2.5, txt(tp));

      // ---- Trilha: o frio prende o molhado ----
      await limpa();
      a = await alvo(2, 1);
      atinge(a, "agua", p);
      await lanca("trilha_gelo", 26);
      check("trilha: prende o inimigo molhado perto", tem(a, "congelado"));
      encerraSustentada(p);
      devolveBlocos(true);

      // ---- PvP: nenhum golpe passa do teto ----
      await limpa();
      await T.poe(amigo, 0, 6);
      q.setDynamicProperty("fendas:pvp", true);
      p.setDynamicProperty("fendas:pvp", true);
      T.cura();
      await wait(5);
      await T.olha(q);
      golpes.length = 0;
      await lanca("meteoro", EL.meteoro.queda + 2);
      const max = health(q)!.effectiveMax;
      const levou = de(q);
      check("pvp: meteoro em cheio não passa de 45% por golpe nem mata", levou.length > 0 && maior(levou) <= max * PVP.teto + 0.01 && health(q)!.currentValue > 0, `${txt(levou)} de ${max}, soma ${soma(levou).toFixed(1)}`);
      q.setDynamicProperty("fendas:pvp", false);
      p.setDynamicProperty("fendas:pvp", false);
    } finally {
      world.afterEvents.entityHurt.unsubscribe(ouve);
      semRequisito.delete(p.id);
      encerraSustentada(p);
      devolveBlocos(true);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simelementais") void run().catch((e) => log("ERRO [simelementais]", String(e), (e as Error).stack ?? ""));
});
