/**
 * Fases da lua (magia/favores.ts): toda magia classificada, custo pago de verdade (conjuração, contínua, por segundo e
 * canção), duração e alcance pedidos por cada magia favorecida, teto com o lugar de poder e o aviso do anoitecer.
 * Relógio trocado (`fingeLua`): a hora do mundo não muda.
 * scriptevent fendas:simfavores
 */
import { CAJADO } from "../magia/varinhas_dados";
import { EquipmentSlot, ItemStack, system } from "@minecraft/server";
import { SKILLS, semRequisito } from "../build/memory";
import { ABILITIES, castSelected, custoMana } from "../classes/abilities";
import { getRT, maxMp } from "../combat/state";
import { getData } from "../core/data";
import { alive } from "../core/util";
import { ativaLua, encerraLua } from "../magia/lua_viuva";
import { ajusteDe } from "../magia/ajustes";
import { noRitmo, conjuracaoDe, encerraSustentada, cancela, sustentando } from "../magia/conjuracao";
import { LUA, SEM_LUA, TABELA, avisaAoAnoitecer, avisadosTeste, desconto, descontoDoLugar, dura, favoresTeste, fingeLua, grupoDaFase, larga, lua, luaDaMagia, reforcoDaRainha, textoDaLua } from "../magia/favores";
import { paraEfeitos } from "../magia/formas";
import { palco, wait } from "./sim_poderes_shadar";

const perto = (a: number, b: number, folga = 0.15) => Math.abs(a - b) <= folga;

async function run() {
  await palco("favores", "herdeiro", 20100, async (T) => {
    const { check, p, C } = T;
    semRequisito.add(p.id);
    const lugarAntes = descontoDoLugar.f;
    const rainhaAntes = reforcoDaRainha.f;
    descontoDoLugar.f = undefined;
    const eq = p.getComponent("minecraft:equippable")!;
    try {
      // ---- classificação ----
      const naTabela = [...Object.values(TABELA).flatMap((g) => Object.values(g).flatMap((s) => s.split(" "))), ...SEM_LUA.split(" ")];
      const repetidas = naTabela.filter((id, i) => naTabela.indexOf(id) !== i);
      check("nenhuma magia em dois lugares", !repetidas.length, repetidas.join(","));
      const fantasmas = naTabela.filter((id) => !ABILITIES.has(id));
      check("tabela só tem magia que existe", !fantasmas.length, fantasmas.join(","));
      const todas = new Set([...Object.entries(SKILLS).filter(([, m]) => m.school !== "tecnica").map(([id]) => id), ...[...ABILITIES.values()].filter((a) => a.mp).map((a) => a.id)]);
      const faltam = [...todas].filter((id) => !naTabela.includes(id));
      check("toda magia do jogador foi classificada de propósito", !faltam.length, `${todas.size} magias; faltam: ${faltam.join(",")}`);
      check("fases: cheia, minguante, nova, crescente", [0, 1, 2, 3, 4, 5, 6, 7].map(grupoDaFase).join(" ") === "cheia minguante minguante minguante nova crescente crescente crescente");

      // ---- relógio ----
      lua.fase = () => 0;
      lua.hora = () => 6000;
      check("de dia nada muda", desconto(p, "luz") === 0 && larga(p, "luz", 10) === 10);
      lua.hora = () => LUA.fim;
      check("depois da noite acaba", desconto(p, "luz") === 0);
      fingeLua(0);
      check("fora do mundo comum não vale", desconto({ id: p.id, dimension: { id: "minecraft:nether" } } as never, "luz") === 0);

      // ---- custo pago ----
      const prepara = (id: string, item: string) => {
        eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(item, 1));
        const d = getData(p), r = getRT(p);
        d.learned = [...new Set([...(d.learned ?? []), id])];
        d.equip = [id];
        const set = item.includes("selo") ? "selo" : item.includes("cajado") ? "cajado" : "instrumento";
        d.abilSel = { ...(d.abilSel ?? {}), [set]: id };
        d.bonus.men = 40;
        r.mp = maxMp(d);
        r.cd.delete(id);
        // sem a mana voltar sozinha, o que some da barra é o que se pagou
        r.sustenta = "medindo";
        return r;
      };
      const limpa = async () => {
        cancela(p, "esquiva");
        encerraSustentada(p);
        getRT(p).sustenta = undefined;
        paraEfeitos();
        T.limpa();
        await T.poe(T.eu, 0, 0);
        await T.olha({ x: C.x, y: C.y + 1.4, z: C.z + 8 });
        await wait(25);
      };
      const paga = async (id: string, item: string) => {
        await limpa();
        const r = prepara(id, item);
        const antes = r.mp;
        const mostrado = custoMana(p, ABILITIES.get(id)!);
        castSelected(p);
        await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + 4);
        return { pago: antes - r.mp, mostrado };
      };
      for (const [id, item, favor, outra] of [
        ["labareda", "fendas:cajado_erudito", 5, 4],
        ["escudo_fe", "fendas:selo_sagrado", 0, 4],
        ["maldicao_peso", "fendas:cajado_erudito", 4, 0],
      ] as const) {
        await T.alvo(0, 5);
        fingeLua(outra);
        const sem = await paga(id, item);
        fingeLua(favor);
        await T.alvo(0, 5);
        const com = await paga(id, item);
        check(`${id}: 10% menos mana na lua certa`, sem.pago > 0 && perto(com.pago / sem.pago, 0.9, 0.01), `${sem.pago.toFixed(2)} → ${com.pago.toFixed(2)}`);
        check(`${id}: o mostrado é o pago`, perto(com.pago, com.mostrado) && perto(sem.pago, sem.mostrado), `mostra ${com.mostrado.toFixed(2)}, paga ${com.pago.toFixed(2)}`);
      }
      // sem magia do grupo, nada muda
      fingeLua(0);
      check("arcano não ganha em lua nenhuma", [0, 1, 4, 5].every((f) => (fingeLua(f), desconto(p, "orbe") === 0 && desconto(p, "teleporte") === 0)));

      // por segundo: contínua e canção, 40 passos
      const porSegundo = async (id: string, item: string) => {
        await limpa();
        const r = prepara(id, item);
        r.sustenta = undefined;
        castSelected(p);
        for (let i = 0; i < 80 && sustentando(p) !== id; i++) await wait(1);
        await wait(4);
        const antes = r.mp;
        await wait(40);
        const pago = antes - r.mp;
        encerraSustentada(p);
        return pago;
      };
      for (const [id, item, favor, outra, por] of [
        ["jato_glacial", "fendas:cajado_erudito", 1, 4, 12],
        ["marcha_trovao", "fendas:violino_tempestade", 0, 4, 4],
      ] as const) {
        fingeLua(outra);
        const sem = await porSegundo(id, item);
        fingeLua(favor);
        const com = await porSegundo(id, item);
        check(`${id}: por segundo também`, perto(sem, por * 2, por * 0.2) && perto(com / sem, 0.9, 0.02), `2 s: ${sem.toFixed(2)} → ${com.toFixed(2)}`);
      }

      // ---- cada magia favorecida pede a sua duração ou alcance ----
      const faltou: string[] = [];
      const semSair: string[] = [];
      for (const [grupo, porEfeito] of Object.entries(TABELA))
        for (const id of `${porEfeito.area} ${porEfeito.dura}`.split(" ")) {
          await limpa();
          fingeLua({ cheia: 0, minguante: 1, nova: 4, crescente: 5 }[grupo as "cheia"]);
          prepara(id, "fendas:cajado_erudito");
          getRT(p).sustenta = undefined;
          await T.alvo(0, 5);
          if (id === "maldicao_elo") await T.alvo(2, 6); // o elo pede um segundo inimigo
          // o amigo só fica na frente de quem precisa dele: no caminho, ele segura o projétil
          if (id === "dom_vida") await T.poe(T.amigo, 0, 3);
          const vida = T.amigo.p.getComponent("minecraft:health")!;
          vida.setCurrentValue(vida.effectiveMax / 2);
          favoresTeste.consultas.delete(id);
          let saiu = false;
          try {
            // a Lua da Viúva só sai com o conjunto vestido
            saiu = id === "lua_viuva" ? (ativaLua(p), encerraLua(p), true) : ABILITIES.get(id)!.cast(p);
          } catch (e) {
            semSair.push(`${id}(${String(e)})`);
          }
          for (let i = 0; i < 20 && !favoresTeste.consultas.has(id); i++) await wait(2);
          if (!favoresTeste.consultas.has(id)) faltou.push(`${id}${saiu ? "" : " (não saiu)"}`);
          await T.poe(T.amigo, -14, -14);
        }
      check("toda magia com alcance ou duração na tabela a pede ao ser usada", !faltou.length && !semSair.length, [...faltou, ...semSair].join(", "));

      // ---- efeitos de verdade ----
      for (const [id, efeito, base] of [["escudo_fe", "absorption", 300], ["manto_sombra", "invisibility", 100]] as const) {
        const mede = async (fase: number) => {
          await limpa();
          p.removeEffect(efeito);
          fingeLua(fase);
          ABILITIES.get(id)!.cast(p);
          await wait(2);
          return p.getEffect(efeito)?.duration ?? 0;
        };
        const fora = await mede(1);
        const dentro = await mede(id === "escudo_fe" ? 0 : 4);
        check(`${id}: dura 10% mais`, perto(fora, base, 4) && perto(dentro, base * 1.1, 4), `${fora} → ${dentro}`);
      }

      // ---- Rainha da Lua: vale o maior ----
      fingeLua(5);
      eq.setEquipment(EquipmentSlot.Mainhand, undefined); // sem o alcance do cajado na conta
      reforcoDaRainha.f = () => true;
      check("com o reforço da Rainha a área de forma não soma", larga(p, "labareda", 10) === 10, String(larga(p, "labareda", 10)));
      check("fora das formas e na duração segue valendo", perto(larga(p, "lanca_raios", 10), 11) && dura(p, "bosque", 100) === 110);
      reforcoDaRainha.f = () => false;
      check("sem o reforço, alarga", perto(larga(p, "labareda", 10), 11));
      reforcoDaRainha.f = rainhaAntes;

      // ---- teto com o lugar de poder ----
      descontoDoLugar.f = () => 0.2;
      check("lua e lugar somam até 25%", perto(desconto(p, "labareda"), 0.25, 0.001) && perto(ajusteDe(p, "labareda").mana, 0.75, 0.001), String(desconto(p, "labareda")));
      fingeLua(1);
      check("só o lugar: 20%", perto(desconto(p, "labareda"), 0.2, 0.001));
      descontoDoLugar.f = undefined;

      // ---- o que se conta ----
      getData(p).learned = ["labareda", "orbe", "luz"];
      getData(p).equip = ["labareda"];
      fingeLua(5);
      const t = textoDaLua(p);
      check("texto da lua diz a fase, o grupo e as magias", t.includes("fogo, raio e vida") && t.includes("Cone de Labareda") && !t.includes("Orbe"), t.replace(/\n/g, " | "));
      avisadosTeste.clear();
      avisaAoAnoitecer();
      check("aviso ao anoitecer para quem tem preparada", avisadosTeste.has(p.id));
      avisadosTeste.clear();
      getData(p).equip = ["orbe"];
      avisaAoAnoitecer();
      check("sem magia favorecida preparada não avisa", !avisadosTeste.has(p.id));
      fingeLua(5);
      lua.hora = () => 6000;
      getData(p).equip = ["labareda"];
      avisaAoAnoitecer();
      check("de dia não avisa", !avisadosTeste.has(p.id));
      for (const e of p.dimension.getEntities({ tags: ["fendas_teste"], location: C, maxDistance: 40 })) if (alive(e)) e.remove();
    } finally {
      fingeLua();
      descontoDoLugar.f = lugarAntes;
      reforcoDaRainha.f = rainhaAntes;
      getRT(p).sustenta = undefined;
      semRequisito.delete(p.id);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simfavores") void run();
});
