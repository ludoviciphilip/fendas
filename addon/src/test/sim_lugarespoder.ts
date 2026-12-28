/**
 * Lugares de poder (world/lugares_poder.ts): guardião que aparece, não abandona o lugar, não se duplica, some e volta,
 * sobrevive a reinício; vitória, prêmio, desconto, mana voltando mais depressa e a volta depois de dois dias, com o relógio
 * trocado. O sítio é gravado como um forçado, sem obra nenhuma.
 * scriptevent fendas:simlugarespoder
 */
import { EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { getRT, maxMp } from "../combat/state";
import { getData, worldGet, worldSet } from "../core/data";
import { dealDamage, distXZ, living } from "../core/util";
import { ajusteDe, fatorRegen } from "../magia/ajustes";
import { desconto, fingeLua } from "../magia/favores";
import { magosTeste } from "../world/magos";
import { GUARDIAO, LUGAR, TAG_GUARDA, devolveGuardiao, estadoDoLugar, livre, lugarDe, lugaresTeste, passoDosLugares, postoDe, relogio, sitios, venceGuardiao } from "../world/lugares_poder";
import { LUGARES_PODER } from "../world/lugares_poder_dados";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("lugarespoder", "herdeiro", 20700, async (T) => {
    const { check, p, C } = T;
    const dim = p.dimension;
    const antes = relogio.agora;
    let hora = 1_000_000;
    relogio.agora = () => hora;
    lugaresTeste.parado = true;
    fingeLua(1);
    const centro = { x: C.x, y: C.y, z: C.z };
    const ids: string[] = [];
    const poeSitio = (tipo: string) => {
      const todos = worldGet<Record<string, unknown>>("struct_sites", {});
      for (const k of ids) delete todos[k];
      const id = `${tipo}:force:simlugares`;
      ids.push(id);
      todos[id] = { type: tipo, rx: 0, rz: 0, status: "done", cx: Math.floor(centro.x), cz: Math.floor(centro.z), center: centro };
      worldSet("struct_sites", todos);
      lugaresTeste.reinicia();
      return sitios().find((s) => s.tipo === tipo && distXZ(s.centro, centro) < 1)!;
    };
    const guardas = () => dim.getEntities({ tags: [TAG_GUARDA], location: centro, maxDistance: 96 }).filter((e) => living(e));
    // o palco varre monstros sem marca: o guardião ganha a dele no mesmo instante em que nasce
    const marca = () => guardas().forEach((e) => e.addTag("fendas_teste"));
    const roda = async (n = 1) => {
      for (let i = 0; i < n; i++) {
        passoDosLugares();
        marca();
        await wait(2);
      }
    };
    /** o boneco não morre nem é ferido enquanto se olha o guardião */
    const protege = () => {
      p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
      T.amigo.p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
    };
    const longe = () => T.poe(T.eu, -18, -18);
    const mata = async () => {
      const e = guardas()[0];
      if (!e) return;
      e.setDynamicProperty("fendas:barreira", 0);
      e.setDynamicProperty("fendas:barreira_volta", Date.now() + 1e7);
      magosTeste.esquece(e.id);
      for (let i = 0; i < 40 && e.isValid && living(e); i++) {
        dealDamage(e, 60, p, "entityAttack");
        await wait(12);
      }
      await wait(40);
    };
    try {
      await T.poe(T.amigo, -19, -17);
      protege();
      for (const tipo of Object.keys(LUGARES_PODER)) {
        const s = poeSitio(tipo);
        lugaresTeste.esquece(s.chave);
        await longe();
        await roda(2);
        const g = GUARDIAO[LUGARES_PODER[tipo].dominio]!;
        check(`${tipo}: o guardião aparece quando alguém chega`, guardas().length === 1 && guardas()[0].typeId === `fendas:${g.kind}`, guardas().map((e) => e.typeId).join(",") + " " + dim.getEntities({ tags: [TAG_GUARDA] }).map((e) => `${e.typeId} vivo=${living(e)} hp=${JSON.stringify(e.getComponent("minecraft:health"))} ${distXZ(e.location, centro)}`).join(";"));
        await roda(3);
        check(`${tipo}: não se duplica`, guardas().length === 1, String(guardas().length));
        check(`${tipo}: sem vencer, nada muda`, !livre(s.chave) && !lugarDe(p));
        await mata();
        await roda();
        check(`${tipo}: vencido, o lugar fica livre`, livre(s.chave) && guardas().length === 0, JSON.stringify(estadoDoLugar(s.chave)));
      }

      // ---- o efeito, no lugar de fogo ----
      const s = poeSitio("lugar_fogo");
      await T.poe(T.eu, 0, 0);
      check("o lugar vencido vale perto do centro", !!lugarDe(p));
      await T.poe(T.eu, 0, -(LUGARES_PODER.lugar_fogo.raio + 1));
      check("um bloco além do alcance já não vale", !lugarDe(p));
      await T.poe(T.eu, 0, 0);
      check("fogo gasta 20% menos; raio não", Math.abs(desconto(p, "labareda") - 0.2) < 0.001 && desconto(p, "lanca_raios") === 0 && Math.abs(ajusteDe(p, "meteoro").mana / 1 - 0.8) < 0.001, String(desconto(p, "labareda")));
      check("vale para todos (o amigo, e portanto em duelo)", (await T.poe(T.amigo, 3, 0), Math.abs(desconto(T.amigo.p, "labareda") - 0.2) < 0.001));
      fingeLua(5);
      check("com a lua junto, teto de 25%", Math.abs(desconto(p, "labareda") - 0.25) < 0.001, String(desconto(p, "labareda")));
      fingeLua(1);
      await T.poe(T.amigo, -19, -17);

      // ---- a mana volta 50% mais depressa ----
      const volta = async (q: Player) => {
        const r = getRT(q);
        getData(q).bonus.men = 40;
        r.lastCombat = 0;
        r.sustenta = undefined;
        r.mp = 5;
        await wait(60);
        return r.mp - 5;
      };
      await T.poe(T.eu, 0, 0);
      const no = await volta(p);
      await T.poe(T.eu, -18, -18);
      const fora = await volta(p);
      check("a mana volta 50% mais depressa no lugar", fora > 0 && Math.abs(no / fora - LUGAR.regen) < 0.1, `3 s: fora ${fora.toFixed(2)}, dentro ${no.toFixed(2)} (teto ${maxMp(getData(p))})`);
      check("fator de regeneração", fatorRegen(p) === 1);

      // ---- dois dias e a volta ----
      hora += LUGAR.livre - 10;
      await roda(2);
      check("antes dos dois dias, ninguém volta", livre(s.chave) && guardas().length === 0);
      await T.poe(T.eu, 0, 0);
      hora += 20;
      await roda(3);
      check("passados dois dias o lugar deixa de valer", !livre(s.chave) && !lugarDe(p));
      check("não volta com alguém a menos de 24", guardas().length === 0, String(guardas().length));
      await longe();
      getRT(p).lastCombat = system.currentTick;
      await roda(3);
      check("nem no meio de uma luta", guardas().length === 0);
      getRT(p).lastCombat = 0;
      getRT(T.amigo.p).lastCombat = 0;
      await roda(2);
      check("volta quando há folga e calma", guardas().length === 1, String(guardas().length));

      // ---- reinício, sumiço, cópia, corrente ----
      const e = guardas()[0];
      lugaresTeste.reinicia();
      await roda(3);
      check("reinício: o mesmo guardião, um só", guardas().length === 1 && guardas()[0].id === e.id && estadoDoLugar(s.chave).guarda === e.id);
      const copia = dim.spawnEntity(e.typeId, postoDe(s));
      copia.addTag(TAG_GUARDA);
      copia.addTag("fendas_teste");
      copia.setDynamicProperty("fendas:lugar", s.chave);
      await roda(2);
      check("cópia sobrando sai", guardas().length === 1 && guardas()[0].id === e.id, String(guardas().length));
      e.teleport({ x: centro.x + 19, y: centro.y, z: centro.z + 4 });
      await roda();
      check("não abandona o lugar", distXZ(e.location, postoDe(s)) < 3, distXZ(e.location, postoDe(s)).toFixed(1));
      magosTeste.esquece(e.id);
      e.remove();
      await roda(LUGAR.sumico - 2);
      check("sumido: espera antes de desistir", guardas().length === 0 && !!estadoDoLugar(s.chave).guarda);
      await roda(6);
      check("sumido não prende o lugar: outro volta", guardas().length === 1 && !livre(s.chave), String(guardas().length));

      // ---- prêmio dos que não são magos, e botões de teste ----
      // o sítio de fogo sai do registro: o guardião dele sai junto
      for (const e of guardas()) magosTeste.esquece(e.id), e.remove();
      const sombra = poeSitio("lugar_sombra");
      lugaresTeste.esquece(sombra.chave);
      const inv = p.getComponent("minecraft:inventory")!.container;
      inv.clearAll();
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
      await T.poe(T.eu, 0, -10);
      venceGuardiao(p);
      let penas = 0;
      for (let i = 0; i < inv.size; i++) {
        const it = inv.getItem(i);
        if (it?.typeId === "fendas:pena_celeste") penas += it.amount;
      }
      check("botão vencer: livre e prêmio modesto", livre(sombra.chave) && penas >= 3 && penas <= 5, `${penas} penas`);
      devolveGuardiao(p);
      await roda(2);
      check("botão devolver: o guardião volta na hora", !livre(sombra.chave) && guardas().length === 1);
      lugaresTeste.esquece(sombra.chave);
    } finally {
      for (const e of guardas()) magosTeste.esquece(e.id), e.remove();
      for (const s of sitios()) if (distXZ(s.centro, centro) < 1) lugaresTeste.esquece(s.chave);
      const todos = worldGet<Record<string, unknown>>("struct_sites", {});
      for (const k of ids) delete todos[k];
      worldSet("struct_sites", todos);
      lugaresTeste.reinicia();
      relogio.agora = antes;
      lugaresTeste.parado = false;
      fingeLua();
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simlugarespoder") void run();
});
