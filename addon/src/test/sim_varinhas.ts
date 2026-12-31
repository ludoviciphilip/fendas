/** As quatro varinhas: reconhecimento, pressa, força, bônus, artefato, loja e prêmio. scriptevent fendas:simvarinhas (SÓ no mundo de teste) */
import { temPremio } from "../core/entregas";
import { getMarks } from "../combat/combat";
import { Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { SKILLS, semRequisito } from "../build/memory";
import { catalystFor } from "../build/scaling";
import { ABILITIES, abilitiesFor, castSelected, handSet } from "../classes/abilities";
import { getRT, maxMp, maxSt } from "../combat/state";
import { launch } from "../combat/projectiles";
import { getData } from "../core/data";
import { log } from "../core/util";
import { ajusteDe, esticaRuim } from "../magia/ajustes";
import { artefatoTeste, canaliza } from "../magia/artefatos";
import { MALDICAO_DURA, amaldicoa, sofre } from "../magia/bencaos";
import { ARTEFATOS } from "../magia/artefatos_dados";
import { cancela, estaConjurando, noRitmo } from "../magia/conjuracao";
import { aplica, tem } from "../magia/estados";
import { TEMPOS } from "../magia/forcas";
import { magiasDeTeste } from "../magia/kit_teste";
import { defineNivel, escolheVia } from "../magia/maestria";
import { CAJADO, VARINHA, VARINHAS, premioDaVarinha } from "../magia/varinhas_dados";
import { SHOP_FICHA, linhaDaLoja } from "../ui/menu";
import { LAR_ESPECIAIS } from "../world/dungeons";
import { palco, wait } from "./sim_poderes_shadar";

const [APRENDIZ, LUA, BRUXA, ESTRELAS] = VARINHAS.map((v) => v.id);
const CAJADO_ITEM = "fendas:cajado_aprendiz";
const SELO = "fendas:selo_sagrado";

async function run() {
  await palco("varinhas", "herdeiro", 11500, async (T) => {
    const { check, p, s, amigo, C } = T;
    const eq = () => p.getComponent("minecraft:equippable")!;
    const segura = (mao?: string, outra?: string) => {
      eq().setEquipment(EquipmentSlot.Mainhand, mao ? new ItemStack(mao, 1) : undefined);
      eq().setEquipment(EquipmentSlot.Offhand, outra ? new ItemStack(outra, 1) : undefined);
    };
    const d = () => getData(p);
    const hora = world.getTimeOfDay();
    const semMaestria = () => void (d().maestria = {});
    /** jogador no lugar, fôlego e mana cheios, a magia escolhida */
    const pronto = async (mao: string, id?: string, outra?: string) => {
      cancela(p, "item");
      T.limpa();
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, -12, -12);
      segura(mao, outra);
      await T.olha({ x: C.x, y: C.y + 1.2, z: C.z + 7 });
      await wait(14);
      const r = getRT(p);
      Object.assign(r, { st: maxSt(d()), mp: maxMp(d()), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0 });
      r.cd.clear();
      if (!id) return;
      d().learned = [...new Set([...(d().learned ?? []), id])];
      d().equip = [id];
      d().abilSel = { ...(d().abilSel ?? {}), cajado: id };
    };
    /** conjura pelo caminho de verdade e conta quanto demorou a sair */
    const conjurar = async () => {
      const t0 = system.currentTick;
      castSelected(p);
      if (!estaConjurando(p)) return -1;
      while (estaConjurando(p) && system.currentTick - t0 < 120) await wait(1);
      return system.currentTick - t0;
    };
    try {
      semRequisito.add(p.id);
      world.setTimeOfDay(6000);

      // ---- reconhecimento ----
      for (const v of VARINHAS) {
        semMaestria();
        await pronto(v.id, "lanca_gelo");
        const hs = handSet(p);
        const c = catalystFor(p, "feitico");
        check(`${v.name}: é catalisador próprio`, c?.cat.id === v.id && c.cat.kind === "varinha" && catalystFor(p, "encantamento")?.cat.id === v.id && !catalystFor(p, "milagre"));
        check(`${v.name}: mostra os feitiços`, hs?.set === "cajado" && hs.kind === "varinha" && abilitiesFor(p).some((a) => a.id === "lanca_gelo"), JSON.stringify(hs));
        s.useItemInSlot(p.selectedSlotIndex);
        await wait(2);
        check(`${v.name}: usar o item conjura`, estaConjurando(p));
        cancela(p, "item");
        check(`${v.name}: serve ao artefato`, canaliza(p));
      }

      // ---- pressa ----
      semMaestria();
      await pronto(CAJADO_ITEM, "lanca_gelo");
      const lento = await conjurar();
      await pronto(APRENDIZ, "lanca_gelo");
      semMaestria();
      const rapido = await conjurar();
      check("conjura bem mais depressa que o cajado", Math.abs(lento - noRitmo(TEMPOS.media, CAJADO.tempo)) <= 1 && Math.abs(rapido - noRitmo(TEMPOS.media, VARINHA.tempo)) <= 1, `cajado ${lento}, varinha ${rapido}`);
      defineNivel(p, "orbe", 5);
      escolheVia(p, "orbe", "b");
      await pronto(APRENDIZ, "orbe");
      const minimo = await conjurar();
      check("com Fluidez não passa do mínimo", minimo >= 4 && noRitmo(TEMPOS.rapida, ajusteDe(p, "orbe").tempo) === 4, `${minimo} ${ajusteDe(p, "orbe").tempo}`);
      check("com Fluidez e Astrônomo também não", noRitmo(TEMPOS.media, VARINHA.tempo * 0.65 * 0.15) === 4 && noRitmo(TEMPOS.barreira, VARINHA.tempo) === 4);

      // ---- força ----
      const dano = async (mao: string) => {
        semMaestria();
        await pronto(mao, "lanca_gelo");
        const e = await T.alvo(0, 7);
        const h = T.vida(e);
        await conjurar();
        await wait(30);
        return h - T.vida(e);
      };
      const doCajado = await dano(CAJADO_ITEM);
      const daVarinha = await dano(APRENDIZ);
      const razao = daVarinha / doCajado;
      check("fere bem menos que o cajado", doCajado > 0 && Math.abs(razao - VARINHA.poder / CAJADO.poder) < 0.08, `cajado ${doCajado.toFixed(1)}, varinha ${daVarinha.toFixed(1)}`);
      segura(APRENDIZ, CAJADO_ITEM);
      check("na mão principal ela lança, mesmo com cajado na outra", catalystFor(p, "feitico")?.cat.id === APRENDIZ);

      // ---- bônus ----
      semMaestria();
      const MAGIAS = ["orbe", "labareda", "lanca_gelo", "lanca_raios", "maldicao", "garra_sombra"];
      const poder = (mao: string, id: string, outra?: string) => (segura(mao, outra), ajusteDe(p, id).poder);
      // a do Aprendiz não tem bônus de domínio: é a régua das outras
      const base = new Map(MAGIAS.map((id) => [id, poder(APRENDIZ, id)]));
      const esperado: Record<string, string[]> = { [APRENDIZ]: [], [LUA]: ["lanca_gelo"], [BRUXA]: ["maldicao", "garra_sombra"], [ESTRELAS]: ["orbe", "lanca_raios"] };
      for (const v of VARINHAS) {
        const errados = MAGIAS.filter((id) => Math.abs(poder(v.id, id) / base.get(id)! - (esperado[v.id].includes(id) ? v.bonus!.poder : 1)) > 0.001);
        check(`${v.name}: bônus só no domínio dela`, !errados.length, errados.map((id) => `${id} ${poder(v.id, id)}`).join(", "));
      }
      const solar = poder(SELO, "lanca_solar");
      check("Lua na outra mão ajuda o milagre de luz", Math.abs(poder(SELO, "lanca_solar", LUA) / solar - 1.08) < 0.001);
      check("outra varinha não ajuda o milagre de luz", Math.abs(poder(SELO, "lanca_solar", BRUXA) / solar - 1) < 0.001);
      world.setTimeOfDay(18000);
      await wait(2);
      check("Lua à noite: 12%", Math.abs(poder(LUA, "lanca_gelo") / poder(APRENDIZ, "lanca_gelo") - 1.12) < 0.001);
      world.setTimeOfDay(6000);

      // ---- males mais longos (Olho do Brejo) ----
      // o Presságio de quem segura também estica: vale a diferença entre as varinhas
      segura(APRENDIZ);
      const semBrejo = esticaRuim(p, 1000);
      segura(BRUXA);
      check("Bruxa estica os males em 15%", Math.abs(esticaRuim(p, 1000) / semBrejo - 1.15) < 0.005, `${esticaRuim(p, 1000)} / ${semBrejo}`);
      segura(LUA);
      check("as outras não esticam", esticaRuim(p, 1000) === semBrejo, `${esticaRuim(p, 1000)} / ${semBrejo}`);
      await pronto(BRUXA);
      let e: Entity = await T.alvo(0, 7);
      aplica(e, "molhado", p);
      await wait(170);
      check("estado da Bruxa ainda vale depois do tempo comum", tem(e, "molhado"));
      await pronto(BRUXA);
      e = await T.alvo(0, 7);
      await T.olha(e);
      await ABILITIES.get("maldicao")!.cast(p);
      const resta = getMarks(e).cursedUntil - system.currentTick;
      check("a maldição definhante dura mais", resta > 165, `${resta}`);

      await pronto(BRUXA);
      e = await T.alvo(0, 7);
      amaldicoa(e, "peso", p);
      await wait(MALDICAO_DURA.peso + 10);
      check("a maldição do peso dura mais", sofre(e, "peso"));

      // ---- projétil veloz (Estrelas) ----
      const veloz = (mao: string) => {
        segura(mao);
        const tiro = { dim: p.dimension, pos: T.em(0, 2, 8), vel: { x: 0, y: 0, z: 1 }, owner: p, ttl: 20, radius: 0.5, particle: "", hits: "inimigos" as const, onHit: () => {} };
        launch(tiro);
        return tiro;
      };
      const rapida = veloz(ESTRELAS), comum = veloz(APRENDIZ);
      check("Estrelas: projétil 15% mais rápido, mesmo alcance", Math.abs(rapida.vel.z - 1.15) < 0.001 && Math.abs(rapida.ttl * rapida.vel.z - 20) < 0.001 && comum.vel.z === 1);

      // ---- artefato ----
      await pronto(APRENDIZ, undefined, ARTEFATOS[0].id);
      artefatoTeste.livre.delete(p.id);
      e = await T.alvo(0, 7);
      const antes = T.vida(e);
      s.attack();
      await wait(30);
      check("o artefato ataca com a varinha na mão", T.vida(e) < antes, `${antes - T.vida(e)}`);

      // ---- loja, prêmio e kit ----
      for (const v of VARINHAS) {
        const l = linhaDaLoja(v.id);
        check(`${v.name}: a loja entrega`, !!l && l.vezes === 1 && l.preco === v.price && l.entrega().typeId === v.id && !SKILLS[v.id.replace("fendas:", "")], JSON.stringify(l));
      }
      // as três Chaves de Expedição são o mesmo item, com níveis diferentes
      const repetidos = SHOP_FICHA.filter((x, i) => SHOP_FICHA.indexOf(x) !== i && !x.includes("chave"));
      check("nenhum id repetido na loja", repetidos.length === 0, repetidos.join(", "));
      d().especiais = [];
      for (const v of VARINHAS.filter((x) => x.chefe)) {
        check(`${v.name}: o chefe existe e não dá artefato`, !!LAR_ESPECIAIS[v.chefe!] && !ARTEFATOS.some((a) => a.chefe === v.chefe));
        check(`${v.name}: primeira vitória entrega uma vez`, premioDaVarinha(p, v.chefe!) && temPremio(p, v.id) && !premioDaVarinha(p, v.chefe!));
      }
      check("chefe sem varinha não entrega nada", !premioDaVarinha(p, "guardiao_gelo"));
      const inv = p.getComponent("minecraft:inventory")!.container!;
      inv.clearAll();
      segura();
      magiasDeTeste(p, "elementos");
      const tem4 = VARINHAS.every((v) => [...Array(inv.size).keys()].some((i) => inv.getItem(i)?.typeId === v.id));
      check("o kit de magias entrega as quatro", tem4);
      magiasDeTeste(p, "volta");
    } finally {
      cancela(p, "item");
      semRequisito.delete(p.id);
      world.setTimeOfDay(hora);
      log("[simvarinhas] fim");
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simvarinhas") void run();
});
