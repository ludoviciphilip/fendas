/** Lua da Viúva: lista, canto, efeito, contas de dano, fim e descanso.
 *  scriptevent fendas:simluaviuva (SÓ no mundo de teste; leva cerca de um minuto) */
import { Entity, EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { ABILITIES, abilitiesFor, castSelected, selectedFor } from "../classes/abilities";
import { getRT } from "../combat/state";
import { definePvp } from "../combat/pvp";
import { getData } from "../core/data";
import { dealDamage, health, living, log } from "../core/util";
import { conjuracaoDe, conjuracaoTeste, conjurandoQual, estaConjurando } from "../magia/conjuracao";
import { LUA, PROP, encerraLua, luaTeste, sobALua, ativaLua } from "../magia/lua_viuva";
import { PECAS, atualiza, itemDe } from "../realm/armaduras";
import { palco, wait } from "./sim_poderes_shadar";

const SLOTS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet];

async function run() {
  await palco("luaviuva", "herdeiro", 7500, async (T) => {
    const { check, p, amigo, C } = T;
    const q = amigo.p;
    const eq = (x: Player) => x.getComponent("minecraft:equippable")!;
    const segura = (x: Player, mao?: string, outra?: string) => {
      eq(x).setEquipment(EquipmentSlot.Mainhand, mao ? new ItemStack(mao, 1) : undefined);
      eq(x).setEquipment(EquipmentSlot.Offhand, outra ? new ItemStack(outra, 1) : undefined);
    };
    const veste = async (x: Player, pecas = 4) => {
      PECAS.forEach((peca, i) => eq(x).setEquipment(SLOTS[i], i < pecas ? new ItemStack(itemDe(LUA.conjunto, peca), 1) : undefined));
      atualiza(x);
      await wait(6);
    };
    const tem = () => abilitiesFor(p).some((a) => a.id === LUA.id);
    /** põe a Lua escolhida, enche a mana e conjura; a mana fica parada para a conta */
    const pede = (zeraDescanso = true) => {
      const d = getData(p), r = getRT(p);
      d.abilSel = { ...(d.abilSel ?? {}), selo: LUA.id };
      if (zeraDescanso) r.cd.delete(LUA.id);
      Object.assign(r, { mp: 500, exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0, sustenta: "teste" });
      castSelected(p);
    };
    const canto = () => conjuracaoDe(LUA.id).tempo;
    const acesa = async () => {
      getRT(p).cd.delete(LUA.id);
      ativaLua(p);
      await wait(4);
    };
    /** vida que `em_` perde com um golpe de `de` */
    const fere = async (em_: Entity, de: Entity, dano: number, tipo?: string, causa = "magic") => {
      // virado para quem bate: de costas o golpe de arma sairia 50% mais forte e estragaria a conta
      if (causa === "entityAttack") em_.teleport(em_.location, { facingLocation: de.location, keepVelocity: false });
      await wait(12);
      health(em_)!.resetToMaxValue();
      const h = health(em_)!.currentValue;
      dealDamage(em_, dano, de, causa, tipo);
      await wait(1);
      return h - health(em_)!.currentValue;
    };
    const perto = (a: number, b: number) => Math.abs(a - b) < 0.03;

    try {
      await T.poe(amigo, -10, -10);
      segura(p, "fendas:selo_sagrado");

      // ---- só com o conjunto ----
      await veste(p, 0);
      check("sem o conjunto não aparece", !tem());
      pede();
      await wait(3);
      check("sem o conjunto não conjura", conjurandoQual(p) !== LUA.id && !sobALua(p));
      await veste(p, 3);
      check("com três peças não aparece", !tem());
      await veste(p);
      check("com as quatro aparece no selo", tem());
      segura(p, "fendas:cajado_aprendiz");
      check("e no cajado", tem());
      segura(p, "minecraft:iron_sword", "fendas:selo_sagrado");
      check("e com arma e selo na outra mão", tem());
      segura(p, "minecraft:iron_sword");
      check("sem catalisador não aparece", !tem());
      segura(p, "fendas:selo_sagrado");
      getData(p).equip = [];
      check("não ocupa memória", tem() && !getData(p).equip!.includes(LUA.id));
      getData(p).equip = ["escudo_fe"];
      getData(p).abilSel = { ...(getData(p).abilSel ?? {}), selo: LUA.id };
      await wait(40);
      check("segue na lista e escolhida enquanto vestida", tem() && selectedFor(p)?.id === LUA.id);
      await veste(p, 3);
      check("tirou uma peça: some e a escolha volta a uma magia válida", !tem() && selectedFor(p)?.id === "escudo_fe", String(selectedFor(p)?.id));
      await veste(p);
      check("vestiu de novo: volta", tem());

      // ---- golpe cancela ----
      const inimigo = await T.alvo(0, 6);
      await T.olha(inimigo);
      pede();
      await wait(10);
      check("canta com a lua", conjurandoQual(p) === LUA.id && p.getProperty(PROP) === 1, `${conjurandoQual(p)} ${p.getProperty(PROP)}`);
      let mana = getRT(p).mp;
      T.cura(); // de propósito no mesmo tick: a cura não pode esconder o golpe
      conjuracaoTeste.diz = true;
      dealDamage(p, 6, inimigo, "entityAttack");
      await wait(8);
      conjuracaoTeste.diz = false;
      check("golpe cancela", !estaConjurando(p) && !sobALua(p) && p.getProperty(PROP) === 0);
      await wait(canto());
      check("cancelada não cobra mana nem acende", getRT(p).mp === mana && !sobALua(p), `${mana} -> ${getRT(p).mp}`);
      T.cura();

      // ---- tirar peça no meio do canto ----
      pede();
      await wait(10);
      await veste(p, 3);
      check("tirar uma peça no canto cancela", !estaConjurando(p) && !sobALua(p));
      await veste(p);

      // ---- base sem a lua ----
      const sem = {
        trevas: await fere(inimigo, p, 80, "trevas"),
        sagrado: await fere(inimigo, p, 80, "sagrado"),
        fogo: await fere(inimigo, p, 80, "fogo"),
        arma: await fere(inimigo, p, 80, undefined, "entityAttack"),
      };

      // ---- completa ----
      pede();
      mana = getRT(p).mp;
      await wait(canto() + 4);
      check("completada: acende", sobALua(p) && p.getProperty(PROP) === 2, String(p.getProperty(PROP)));
      check("cobra a mana", mana - getRT(p).mp > 30 && mana - getRT(p).mp <= LUA.mana + 1, `${(mana - getRT(p).mp).toFixed(1)}`);
      const fim = system.currentTick;
      const resta = (getRT(p).cd.get(LUA.id) ?? 0) - system.currentTick;
      check("entra em descanso", resta > LUA.descanso * 0.6 && resta <= LUA.descanso, String(resta));
      const com = {
        trevas: await fere(inimigo, p, 80, "trevas"),
        sagrado: await fere(inimigo, p, 80, "sagrado"),
        fogo: await fere(inimigo, p, 80, "fogo"),
        arma: await fere(inimigo, p, 80, undefined, "entityAttack"),
      };
      const razao = (k: keyof typeof sem) => com[k] / sem[k];
      const conta = (k: keyof typeof sem) => `${sem[k].toFixed(3)} -> ${com[k].toFixed(3)}`;
      check("trevas +20%", perto(razao("trevas"), 1 + LUA.bonus), conta("trevas"));
      check("sagrado +20%", perto(razao("sagrado"), 1 + LUA.bonus), conta("sagrado"));
      check("fogo não muda", perto(razao("fogo"), 1), conta("fogo"));
      check("golpe de arma sem o tipo não muda", perto(razao("arma"), 1), conta("arma"));

      // ---- acaba no tempo, míngua antes ----
      await wait(Math.max(0, fim + LUA.dura - LUA.mingua + 10 - system.currentTick));
      check("míngua no fim", sobALua(p) && p.getProperty(PROP) === 3, String(p.getProperty(PROP)));
      await wait(Math.max(0, fim + LUA.dura + 8 - system.currentTick));
      check("acaba no tempo", !sobALua(p) && !luaTeste.ativas.has(p.id) && p.getProperty(PROP) === 0);
      check("depois do fim o dano volta ao normal", perto((await fere(inimigo, p, 80, "trevas")) / sem.trevas, 1));
      pede(false);
      await wait(3);
      check("descanso vale", !estaConjurando(p) && !sobALua(p));

      // ---- sagrado recebido (só chega de outro jogador) ----
      T.limpa();
      definePvp(p, true);
      definePvp(q, true);
      await T.poe(amigo, 0, 3);
      const recebe = async (tipo: string) => {
        T.cura();
        return await fere(p, q, 12, tipo);
      };
      encerraLua(p);
      const s0 = await recebe("sagrado"), f0 = await recebe("fogo");
      await acesa();
      const s1 = await recebe("sagrado"), f1 = await recebe("fogo");
      check("sagrado recebido -30%", s0 > 0 && perto(s1 / s0, 1 - LUA.resiste), `${s0.toFixed(3)} -> ${s1.toFixed(3)}`);
      check("fogo recebido não muda", f0 > 0 && perto(f1 / f0, 1), `${f0.toFixed(3)} -> ${f1.toFixed(3)}`);
      T.cura();

      // ---- fins ----
      await acesa();
      await veste(p, 3);
      check("tirar uma peça acaba", !sobALua(p) && p.getProperty(PROP) === 0);
      await veste(p);
      check("vestir de novo não traz o efeito de volta", !sobALua(p));

      await acesa();
      p.teleport({ x: C.x, y: 100, z: C.z }, { dimension: world.getDimension("nether") });
      await wait(10);
      check("trocar de dimensão acaba", !luaTeste.ativas.has(p.id));
      await T.poe(T.eu, 0, 0);
      p.teleport(T.em(0, 0), { dimension: T.dim });
      await wait(20);

      await acesa();
      dealDamage(p, 9999, undefined, "override");
      await wait(10);
      check("morrer acaba", !living(p) && !luaTeste.ativas.has(p.id));
      await T.renasce(T.eu, 0, 0);
      check("renasce sem a lua", p.getProperty(PROP) === 0, String(p.getProperty(PROP)));

      await veste(q);
      ativaLua(q);
      const id = q.id;
      amigo.s.disconnect();
      await wait(10);
      check("sair do mundo acaba", !luaTeste.ativas.has(id));
      check("a habilidade não repete nome", ABILITIES.get(LUA.id)?.name === LUA.nome);
    } finally {
      encerraLua(p);
      getRT(p).sustenta = undefined;
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simluaviuva") void run().catch((e) => log("ERRO [simluaviuva]", String(e), (e as Error).stack ?? ""));
});
