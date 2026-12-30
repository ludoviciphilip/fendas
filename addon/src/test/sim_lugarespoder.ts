/**
 * Lugares de poder (world/lugares_poder.ts): guardião que aparece, não abandona o lugar, não se duplica, some e volta,
 * sobrevive a reinício; a bênção de quem lutou (e não de quem só olhou), perto, longe e em outra dimensão, duas juntas, o
 * teto com a lua, o fim por tempo, o feixe único, preso ao lugar. O relógio é trocado e o sítio é gravado como um
 * forçado, sem obra nenhuma.
 * scriptevent fendas:simlugarespoder
 */
import { EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { getRT, maxMp } from "../combat/state";
import { getData, worldGet, worldSet } from "../core/data";
import { dealDamage, distXZ, living } from "../core/util";
import { CONTA, bencaosDe, textoDasBencaos } from "../world/lugares_poder";
import { FEIXE, colunas, origemDoFeixe, passoDosFeixes, releColunas } from "../world/lugares_poder_feixe";
import { sinalDe } from "../magia/sinais";
import { aoSoltar, fatorRegen } from "../magia/ajustes";
import { desconto, fingeLua } from "../magia/favores";
import { magosTeste } from "../world/magos";
import { GUARDIAO, LUGAR, TAG_GUARDA, devolveGuardiao, estadoDoLugar, livre, lugarDe, lugaresTeste, passoDosLugares, postoDe, relogio, sitios, venceGuardiao } from "../world/lugares_poder";
import { LUGARES_PODER } from "../world/lugares_poder_dados";
import { monta } from "../ui/grimorio";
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
    const apoio = (j: Player) => aoSoltar.forEach((f) => f(j, "orbe"));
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

      // ---- a bênção: de quem lutou ----
      const s = poeSitio("lugar_fogo");
      const q = T.amigo.p; // só olhou todas as lutas
      const doFogo = (j: Player) => bencaosDe(j).find((b) => b.dom === "fogo");
      const perto = (a: number, b: number) => Math.abs(a - b) < 0.001;
      await T.poe(T.eu, 0, 0);
      await T.poe(T.amigo, 3, 0);
      check("quem lutou tem as quatro bênçãos juntas", bencaosDe(p).length === 4, bencaosDe(p).map((b) => b.dom).join(","));
      check("quem só olhou não tem nenhuma, nem dentro do lugar", bencaosDe(q).length === 0 && !lugarDe(q) && desconto(q, "labareda") === 0 && fatorRegen(q) === 1);
      check("junto do lugar ativo valem os números antigos", !!lugarDe(p) && !!doFogo(p)?.perto && perto(desconto(p, "labareda"), LUGAR.desconto), String(desconto(p, "labareda")));
      fingeLua(5);
      check("com a lua junto, teto de 25%", perto(desconto(p, "labareda"), 0.25), String(desconto(p, "labareda")));
      fingeLua(1);
      await T.poe(T.eu, 0, -(LUGARES_PODER.lugar_fogo.raio + 1.5));
      check("um bloco além do alcance: 12%", !doFogo(p)?.perto && perto(desconto(p, "labareda"), LUGAR.descontoLonge), String(desconto(p, "labareda")));
      fingeLua(5);
      check("longe, com a lua: 22%", perto(desconto(p, "labareda"), 0.22), String(desconto(p, "labareda")));
      fingeLua(1);
      // as quatro juntas: cada magia com a sua, sem somar
      check("cada elemento alivia a sua magia", ["labareda", "lanca_gelo", "lanca_raios", "garra_sombra"].every((id) => desconto(p, id) >= LUGAR.descontoLonge - 1e-9 && desconto(p, id) <= 0.25 + 1e-9) && desconto(p, "orbe") === 0 && desconto(p, "jato_dagua") <= 0.1 + 1e-9, ["labareda", "lanca_gelo", "lanca_raios", "garra_sombra", "orbe", "jato_dagua"].map((id) => `${id}=${desconto(p, id).toFixed(2)}`).join(" "));
      check("na de sombra, maldições e necromancia contam", ["maldicao", "dreno", "erguer_ossos"].every((id) => CONTA.sombra!.includes(sinalDe(id)) && desconto(p, id) > 0));
      check("a parte da mana não se soma", perto(fatorRegen(p), LUGAR.regenLonge), String(fatorRegen(p)));
      check("linha do Diário sem tick nem inglês", /fogo.*faltam \d+ minutos de jogo/.test(textoDasBencaos(p)) && !/tick/i.test(textoDasBencaos(p)) && textoDasBencaos(q) === "", textoDasBencaos(p));

      // ---- o Grimório mostra as bênçãos ----
      const livro = (j: Player) => {
        let x = monta(j, { parte: "bencaos" }), tudo = x.corpo, maior = x.corpo.length;
        for (let i = 1; x.botoes.some((b) => b.texto === "Virar a folha") && i < 9; i++) {
          x = monta(j, { parte: "bencaos", folha: i });
          tudo += "\n" + x.corpo;
          maior = Math.max(maior, x.corpo.length);
        }
        return { tudo: tudo.replace(/§./g, ""), maior, botao: monta(j, { parte: "indice" }).botoes.find((b) => b.vai.parte === "bencaos")?.texto ?? "" };
      };
      const longeLivro = livro(p);
      check("Grimório: as quatro, com o número de longe e o tempo", longeLivro.botao.includes("(4)") && ["Fogo", "Gelo", "Raio", "Sombra"].every((n) => longeLivro.tudo.includes(n)) && (longeLivro.tudo.match(/12% menos mana/g) ?? []).length === 4 && longeLivro.tudo.includes("Volta 15%") && /faltam \d+ minutos/.test(longeLivro.tudo), longeLivro.tudo.replace(/\n/g, " / "));
      check("Grimório: as folhas são curtas e sem tick", longeLivro.maior < 340 && !/tick/i.test(longeLivro.tudo), String(longeLivro.maior));
      const semLivro = livro(q);
      check("Grimório: quem não tem bênção lê como conseguir", semLivro.botao.includes("nenhuma") && semLivro.tudo.includes("guardião") && !semLivro.tudo.includes("%"), semLivro.tudo.replace(/\n/g, " / "));
      await T.poe(T.eu, 0, 0);
      const pertoLivro = livro(p);
      check("Grimório: junto do lugar mostra os números maiores", pertoLivro.tudo.includes("20% menos mana") && pertoLivro.tudo.includes("Volta 50%") && pertoLivro.tudo.includes("Mais forte"), pertoLivro.tudo.replace(/\n/g, " / "));
      await T.poe(T.eu, 0, -(LUGARES_PODER.lugar_fogo.raio + 1.5));

      // ---- outra dimensão ----
      const casa = { ...p.location };
      p.teleport({ x: 8, y: 80, z: 8 }, { dimension: world.getDimension("nether") });
      await wait(10);
      check("em outra dimensão continua valendo, a fraca", p.dimension.id.includes("nether") && !doFogo(p)?.perto && perto(desconto(p, "labareda"), LUGAR.descontoLonge) && perto(fatorRegen(p), LUGAR.regenLonge), `${p.dimension.id} ${desconto(p, "labareda")}`);
      p.teleport(casa, { dimension: dim });
      await wait(10);

      // ---- a mana ----
      const volta = async (j: Player) => {
        const r = getRT(j);
        getData(j).bonus.men = 40;
        r.lastCombat = 0;
        r.sustenta = undefined;
        r.mp = 5;
        await wait(60);
        return r.mp - 5;
      };
      await T.poe(T.eu, 0, 0);
      const no = await volta(p);
      await T.poe(T.eu, -18, -18);
      const longeDele = await volta(p);
      lugaresTeste.parado = true;
      check("a mana: 50% mais depressa junto, 15% longe", longeDele > 0 && Math.abs(no / longeDele - LUGAR.regen / LUGAR.regenLonge) < 0.12, `3 s: longe ${longeDele.toFixed(2)}, junto ${no.toFixed(2)} (teto ${maxMp(getData(p))})`);

      await T.poe(T.amigo, -19, -17);

      // ---- reinício ----
      lugaresTeste.reinicia();
      check("reinício: a bênção continua, e só de quem lutou", bencaosDe(p).length === 4 && bencaosDe(q).length === 0, String(bencaosDe(p).length));

      // ---- o feixe ----
      const feixes = () => dim.getEntities({ families: ["fendas_lp"] }).filter((e) => e.getDynamicProperty("fendas:lp_chave") === s.chave);
      await T.poe(T.eu, 0, 0);
      await roda(3);
      passoDosFeixes([p]);
      check("feixe: um só por lugar", feixes().length === 1 && feixes()[0].typeId === "fendas:lp_feixe_fogo", String(feixes().length));
      const extra = dim.spawnEntity("fendas:lp_feixe_fogo" as any, origemDoFeixe(s.tipo, s.centro));
      extra.setDynamicProperty("fendas:lp_chave", s.chave);
      await roda(2);
      check("repetido sai", feixes().length === 1, String(feixes().length));
      for (const e of feixes()) e.remove();
      lugaresTeste.reinicia();
      await roda(2);
      check("sumiu (pedaço descarregado, reinício): volta, um só", feixes().length === 1, String(feixes().length));
      const o = origemDoFeixe(s.tipo, s.centro);
      const col = { x: Math.floor(o.x), z: Math.floor(o.z) };
      const blocos = () => {
        let n = 0;
        for (let y = Math.floor(o.y); y <= FEIXE.topo; y++) if (dim.getBlock({ ...col, y })?.typeId.startsWith("fendas:feixe_lp_fogo")) n++;
        return n;
      };
      const cheio = blocos();
      check("a coluna sobe do lugar até o céu, na cor dele", cheio > 60 && !!colunas()[s.chave], String(cheio));
      await T.poe(T.eu, -12, -9);
      await roda(3);
      check("andar não muda a coluna de lugar nem a repete", blocos() === cheio && Object.keys(colunas()).filter((k) => k === s.chave).length === 1, String(blocos()));
      releColunas();
      await roda(2);
      check("reinício: a mesma coluna, ainda anotada", blocos() === cheio && !!colunas()[s.chave], String(blocos()));

      // ---- dois dias e a volta ----
      hora += LUGAR.livre - 10;
      await roda(2);
      check("antes dos dois dias, ninguém volta", livre(s.chave) && guardas().length === 0);
      await T.poe(T.eu, 0, 0);
      check("antes do prazo a bênção vale", !!doFogo(p) && feixes().length === 1);
      // o fim é por tempo, sem ninguém por perto: os quatro venceram na mesma hora
      p.teleport({ x: 8, y: 80, z: 8 }, { dimension: world.getDimension("nether") });
      await wait(10);
      hora += 20;
      check("passado o prazo, sem passo nenhum, a bênção acabou para todos", bencaosDe(p).length === 0 && desconto(p, "labareda") === 0 && fatorRegen(p) === 1 && monta(p, { parte: "indice" }).botoes.some((b) => b.texto.includes("nenhuma")));
      p.teleport(casa, { dimension: dim });
      await wait(10);
      await T.poe(T.eu, 0, 0);
      releColunas();
      await roda(3);
      check("passados dois dias o lugar deixa de valer, e o feixe sai", !livre(s.chave) && !lugarDe(p) && feixes().length === 0 && blocos() === 0 && !colunas()[s.chave], `${feixes().length} ${blocos()}`);
      check("não volta com alguém a menos de 24", guardas().length === 0, String(guardas().length));
      await longe();
      getRT(p).lastCombat = system.currentTick;
      await roda(3);
      check("nem no meio de uma luta", guardas().length === 0);
      getRT(p).lastCombat = 0;
      getRT(T.amigo.p).lastCombat = 0;
      await roda(2);
      check("volta quando há folga e calma", guardas().length === 1, String(guardas().length));

      // ---- quem lutou na luta nova: ferir ou apoiar; olhar não ----
      const alvo = guardas()[0];
      alvo.setDynamicProperty("fendas:barreira", 0);
      apoio(q);
      check("magia antes de a luta começar não conta", !(estadoDoLugar(s.chave).lutou ?? []).length);
      dealDamage(alvo, 4, p, "entityAttack");
      await wait(4);
      check("quem fere entra na luta", (estadoDoLugar(s.chave).lutou ?? []).join() === p.id, String(estadoDoLugar(s.chave).lutou));
      await T.poe(T.amigo, 2, -6);
      apoio(q);
      check("quem lança magia perto, com a luta acontecendo, também", (estadoDoLugar(s.chave).lutou ?? []).includes(q.id), String(estadoDoLugar(s.chave).lutou));
      await wait(2);
      lugaresTeste.reinicia();
      check("reinício no meio da luta: a lista fica", (estadoDoLugar(s.chave).lutou ?? []).length === 2);
      await T.poe(T.amigo, -19, -17);
      await longe();
      getRT(p).lastCombat = 0;
      getRT(q).lastCombat = 0;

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
      check("quem aperta o botão ganha a bênção; o outro não", bencaosDe(p).some((b) => b.dom === "sombra") && bencaosDe(T.amigo.p).length === 0);
      devolveGuardiao(p);
      await roda(2);
      check("botão devolver: o guardião volta na hora", !livre(sombra.chave) && guardas().length === 1);
      check("e a bênção acaba com ele", !bencaosDe(p).some((b) => b.dom === "sombra"));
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
