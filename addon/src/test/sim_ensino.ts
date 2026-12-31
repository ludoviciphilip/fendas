/** Onde se aprende cada magia e o ensino na Academia. scriptevent fendas:simensino (SÓ no mundo de teste) */
import { CAJADO } from "../magia/varinhas_dados";
import { EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { SKILLS, learn, scrollSkill, semRequisito } from "../build/memory";
import { habilidadeDoPergaminho, pergaminhoSorteado } from "../build/pergaminho";
import { ABILITIES, abilitiesFor, castSelected } from "../classes/abilities";
import { getRT, maxMp } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, log, rng } from "../core/util";
import { TAG_ALVO } from "../magia/aula";
import { noRitmo, conjuracaoDe } from "../magia/conjuracao";
import { forcaDe } from "../magia/forcas";
import { exclusiva, magiasDe, ondeAprende, precoDaAula } from "../magia/onde_aprende";
import { premioSupremo } from "../magia/supremas";
import { RACES } from "../races/defs";
import { withArea } from "../realm/arquipelago";
import { ficha, temLore } from "../ui/ficha";
import { SHOP_FICHA, countItem, linhaDaLoja, linhasDaAcademia, linhasDoSantuario, nomesDaLoja, rumores } from "../ui/menu";
import { ACADEMIA_ID, TAG_ACADEMIA, pontoNoMundo, saqueDaAcademia } from "../world/academia";
import { ACADEMIA } from "../world/academia_dados";
import * as E from "../world/academia_ensino";
import { pergaminhos } from "../world/castles";
import { randomRareReward } from "../world/dungeons";
import { clearForceSites, forceGenerateStructure } from "../world/placement";
import { RACE_SCHOOL, sellableSkills, tryBuyMestreSkill } from "../world/villages";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";
import { CONQUISTA, FONTE, vendidas as vendidasNoRegistro } from "../build/fontes";
import { temporariosTeste } from "../magia/temporarios";
import { desistir, missaoDe } from "../quests/etapas";
import { CasaDeLicao, comecaAula, devolvePenas, licoesDe, pedeLicao } from "../world/academia_ensino";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const SUPREMAS = ["meteoro", "tempestade", "florescer", "bencao_vigilia", "ultimo_canto"];

/** a casa com a chave CONQUISTA ligada: a lista do Mestre, a recusa, as Penas devolvidas e cada lição montada no prédio */
export async function confereEnsinoLigado(p: Player, casa: CasaDeLicao, ids: number, check: (n: string, ok: boolean, x?: string) => void) {
  const antes = CONQUISTA.ligada;
  const d = getData(p);
  const limpo = { ...d.attr };
  const pena = () => countItem(p, "fendas:pena_celeste");
  const atributos = (n: number) => {
    for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = n;
  };
  try {
    // o resto da sim usa o modo livre; aqui a regra dos atributos tem de valer
    semRequisito.delete(p.id);
    desistir(p);
    check("chave desligada: nada volta a quem pagou", ((d.ensino = { pagas: ["labareda"] }), !devolvePenas(p) && d.ensino.pagas!.length === 1));
    CONQUISTA.ligada = true;
    d.learned = [];
    d.equip = [];
    delete d.conquistas;
    p.getComponent("minecraft:inventory")!.container!.clearAll();
    const voltou = devolvePenas(p);
    check("chave ligada: as Penas da aula não terminada voltam", voltou > 0 && pena() === voltou, `${voltou} / ${pena()}`);
    check("e só uma vez", !devolvePenas(p) && pena() === voltou);
    atributos(0);
    let l = licoesDe(p, casa.onde);
    check("a lista tem todas as lições da casa", l.length === ids, `${l.length}`);
    check("sem atributos, tudo ainda falta", l.every((x) => x.falta.length));
    check("surpresa aparece só como a pista", l.every((x) => (x.surpresa ? x.rotulo === FONTE[x.id].pista : x.rotulo !== FONTE[x.id].pista)));
    const nao = pedeLicao(p, casa, l[0].id);
    check("recusa com fala própria, sem começar", nao !== "ok" && nao.includes("Ainda não") && !missaoDe(p) && pena() === voltou, nao);
    desistir(p);
    atributos(60);
    l = licoesDe(p, casa.onde);
    const falta = l.filter((x) => x.falta.length).map((x) => x.id);
    check("com os atributos, o que dá para tentar vem antes", l.slice(0, l.length - falta.length).every((x) => !x.falta.length), falta.join());
    check("a prova final pede repertório", casa.onde === "milagre" || falta.join() === "meteoro", falta.join());
    check("a aula paga não existe mais", comecaAula(p, { key: casa.key, center: p.location }, "labareda") !== "ok" && pena() === voltou);
    const naoMontou: string[] = [];
    semRequisito.add(p.id);
    for (const x of l) {
      const res = pedeLicao(p, casa, x.id);
      if (res !== "ok") naoMontou.push(`${x.id}: ${res}`);
      else {
        log("[lição]", x.id, missaoDe(p)!.lugar);
        // estas duas têm lugar marcado no prédio: cair no plano B é erro
        const marcado = ({ nuvem_estimacao: ":nuvem", constelacao: ":ceu" } as Record<string, string>)[x.id];
        if (marcado) check(`${x.id}: monta no lugar marcado da Academia`, missaoDe(p)!.lugar.endsWith(marcado), missaoDe(p)!.lugar);
      }
      await wait(10);
      desistir(p);
      await wait(4);
    }
    semRequisito.delete(p.id);
    check("toda lição monta na casa", !naoMontou.length, naoMontou.join(" | "));
    check("e não sobra bloco nem boneco", !temporariosTeste.cenario.size && !world.getDimension("overworld").getEntities({ tags: ["fendas_missao"] }).length, `${temporariosTeste.cenario.size}`);
  } finally {
    CONQUISTA.ligada = antes;
    semRequisito.delete(p.id);
    desistir(p);
    Object.assign(d.attr, limpo);
  }
}

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simensino]", n, x ? "— " + x : ""));
  log("===== SIM (ensino) =====");
  // as conferências de antes das lições valem com a chave desligada; o fim de cada sim confere a ligada
  const chaveDoJogo = CONQUISTA.ligada;
  CONQUISTA.ligada = false;
  const dim = world.getDimension("overworld");
  const gente: Player[] = [];
  const cria = async (nome: string, x: number, y: number, z: number) => {
    const p = spawnSimulatedPlayer({ dimension: dim, x, y, z }, nome + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
    gente.push(p);
    await wait(30);
    return p;
  };
  try {
    // ---- contagens ----
    const n = [magiasDe("mercador"), magiasDe("academia"), magiasDe("milagre"), magiasDe("suprema")].map((l) => l.length);
    check("divisão 20/48/13/5 = 86", n.join("/") === "20/48/13/5", n.join("/"));
    check("as cinco supremas", [...magiasDe("suprema")].sort().join() === [...SUPREMAS].sort().join(), magiasDe("suprema").join());
    const excl = magiasDe("academia").filter(exclusiva);
    check("13 exclusivas da Academia", excl.length === 13, excl.join());

    // ---- lojas ----
    nomesDaLoja();
    const vendidas = SHOP_FICHA.filter((x) => x.startsWith("skill:")).map((x) => x.slice(6));
    // a loja é montada ao carregar o jogo, com a chave como estava
    const devem = chaveDoJogo ? vendidasNoRegistro() : Object.keys(SKILLS).filter((id) => SKILLS[id].school === "tecnica" || ondeAprende(id) === "mercador");
    check("Mercador do Santuário: só o que a regra manda", [...vendidas].sort().join() === [...devem].sort().join(), `${vendidas.length}/${devem.length}`);
    const maus: string[] = [];
    for (const r of RACES) {
      const escola = RACE_SCHOOL[r.id];
      const vende = sellableSkills(r.id).map((s) => s.id);
      const certo = Object.keys(SKILLS).filter((id) => SKILLS[id].school === escola && !SKILLS[id].art && ondeAprende(id) !== "suprema" && !exclusiva(id));
      if (vende.join() !== certo.join()) maus.push(r.id);
    }
    check("Mestres das vilas: escola do povo, sem supremas nem exclusivas", !maus.length, maus.join());

    const X = TEST_ZONE_X + 14000, Z = TEST_ZONE_Z + 9000;
    const p = await cria("Andarilho", X, 250, Z);
    check("Mestre Feérico vende os 13 milagres", magiasDe("milagre").every((id) => sellableSkills("feerico").some((s) => s.id === id)));
    check("Mestre não vende exclusiva", tryBuyMestreSkill(p, "ventano", "explosao_arcana") !== "ok");
    const cat = linhasDaAcademia().map((i) => SHOP_FICHA[i]);
    check("Mercador da Academia só tem catalisadores e poções", cat.length > 4 && cat.every((id) => /cajado|selo|varinha|pocao|violino|tambores|sinos|harpa/.test(id)), cat.join());
    const pocoes = cat.filter((id) => id.includes("pocao"));
    check("Mercador da Academia: quatro poções, de 2 a 4 penas, entregues de verdade", pocoes.length === 4 && pocoes.every((id) => {
      const l = linhaDaLoja(id);
      return !!l && l.preco >= 2 && l.preco <= 4 && l.entrega().typeId === id;
    }), pocoes.join());
    check("Santuário não vende poções", !linhasDoSantuario().some((i) => SHOP_FICHA[i].includes("pocao")));
    const semFicha = [...vendidas, ...magiasDe("academia"), ...magiasDe("milagre")].filter((id) => !temLore("skill:" + id) || ficha(p, "skill:" + id).length < 40);
    check("toda magia à venda ou em aula tem ficha", !semFicha.length, semFicha.join());
  check("toda magia da Academia conta acerto (custa mana ou é do domínio Realidade)", magiasDe("academia").every((id) => (ABILITIES.get(id)?.mp ?? 0) > 0 || ["flutuar", "ponte_mana", "mao_mana", "voar"].includes(id)));

    // ---- pergaminhos ----
    const soube = (its: (ItemStack | undefined)[]) => its.map((i) => scrollSkill(i)).filter((x): x is string => !!x);
    const R = rng(4242);
    const proibida = (id: string) => ondeAprende(id) === "suprema" || exclusiva(id);
    const vila: string[] = [];
    for (let i = 0; i < 3000; i++) vila.push(...soube([pergaminhoSorteado(() => R.next())]));
    const castelo: string[] = [];
    for (let i = 0; i < 600; i++) castelo.push(...soube(pergaminhos(R, 2)));
    const chefe: string[] = [];
    for (let i = 0; i < 2000; i++) chefe.push(...soube([randomRareReward(R)]));
    check("vila, castelo e chefe: nunca supremas nem exclusivas", vila.length === 3000 && castelo.length === 1200 && chefe.length > 300 && ![...vila, ...castelo, ...chefe].some(proibida), `${vila.length}/${castelo.length}/${chefe.length}`);
    const ruina: string[] = [], outros: string[] = [];
    for (let i = 0; i < 600; i++) {
      ruina.push(...soube(saqueDaAcademia(R, 0, true)));
      outros.push(...soube(saqueDaAcademia(R, 1, true)), ...soube(saqueDaAcademia(R, 2, false)));
    }
    check("ala em ruínas solta exclusivas, nunca supremas", ruina.some(exclusiva) && !ruina.some((id) => ondeAprende(id) === "suprema") && !outros.some(proibida));
    const branco: string[] = [];
    for (let i = 0; i < 500; i++) branco.push(habilidadeDoPergaminho(p, new ItemStack("fendas:pergaminho", 1))!);
    check("pergaminho em branco: nem suprema nem exclusiva", !branco.some(proibida));

    // ---- a Academia ----
    const c = await forceGenerateStructure(ACADEMIA_ID, { x: X, y: 80, z: Z });
    check("gerou a Academia", !!c, JSON.stringify(c));
    if (!c) throw new Error("sem Academia");
    const s: E.Sitio = { key: `${Math.round(c.x)}_${Math.round(c.z)}`, center: c };
    const de = { x: c.x - 52, y: c.y - 4, z: c.z - 48 }, ate = { x: c.x + 52, y: c.y + 66, z: c.z + 48 };
    await withArea(dim, "simensino", de, ate, async () => {
      await wait(60);
      const sala = () => {
        const q = pontoNoMundo(c, ACADEMIA.npcs.mestre);
        return { x: q.x + 0.5, y: q.y, z: q.z - 1 };
      };
      const fora = { x: c.x + 80, y: c.y + 40, z: c.z };
      const poe = async (q: Player) => {
        q.teleport(sala());
        await wait(10);
      };
      const prepara = (q: Player) => {
        const d = getData(q);
        d.attr.int = d.attr.fe = d.attr.men = d.attr.pre = 30;
        d.learned = [];
        d.equip = [];
        d.ensino = undefined;
        const inv = q.getComponent("minecraft:inventory")!.container!;
        inv.clearAll();
        inv.addItem(new ItemStack("fendas:pena_celeste", 64));
        inv.addItem(new ItemStack("fendas:pena_celeste", 64));
        inv.addItem(new ItemStack("fendas:pena_celeste", 64));
        q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_erudito", 1));
        getRT(q).mp = maxMp(d);
      };
      const lanca = async (q: Player, id: string) => {
        getRT(q).mp = maxMp(getData(q));
        castSelected(q);
        await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + 8);
      };
      const listada = (q: Player, id: string) => abilitiesFor(q).some((a) => a.id === id);
      const penas = (q: Player) => countItem(q, "fendas:pena_celeste");

      // ---- aula completa ----
      await poe(p);
      prepara(p);
      const id = "labareda";
      const tinha = penas(p); // o cajado entra na mão por cima de uma das pilhas
      check("sem atributo não começa nem cobra", (() => { getData(p).attr.int = 3; const r = E.comecaAula(p, s, id); getData(p).attr.int = 30; return r !== "ok" && tinha > 100 && penas(p) === tinha; })(), `${tinha}`);
      check("o Mestre lista as 48", E.linhasDoMestre(p).length === 48, `${E.linhasDoMestre(p).length}`);
      check("começa a aula e cobra", E.comecaAula(p, s, id) === "ok" && penas(p) === tinha - precoDaAula(id), `${tinha} -> ${penas(p)}`);
      check("a magia fica na mão só durante a aula", listada(p, id) && !getData(p).learned!.includes(id));
      const precisa = E.aulas.get(p.id)!.precisa;
      for (let i = 0; i < precisa; i++) await lanca(p, id);
      check("aula completa: aprendeu", getData(p).learned!.includes(id) && !E.aulas.has(p.id) && !getData(p).ensino?.pagas?.includes(id), `${precisa} acertos`);

      // ---- interrompida e retomada ----
      const id2 = "lanca_gelo";
      E.comecaAula(p, s, id2);
      const depois = penas(p);
      p.teleport(fora);
      await wait(20);
      check("sair da Academia perde a aula", !E.aulas.has(p.id) && !listada(p, id2) && !getData(p).learned!.includes(id2));
      await poe(p);
      check("repete de graça", E.linhasDoMestre(p).find((l) => l.id === id2)?.preco === 0 && E.comecaAula(p, s, id2) === "ok" && penas(p) === depois);
      E.aulas.get(p.id)!.fim = system.currentTick;
      await wait(20);
      check("o tempo acaba a aula", !E.aulas.has(p.id) && !listada(p, id2));
      p.setGameMode(GameMode.Survival); // no criativo não morre
      await wait(5);
      const abriu = E.comecaAula(p, s, id2);
      const emCurso = E.aulas.has(p.id);
      p.kill();
      await wait(10);
      const vida = p.getComponent("minecraft:health")?.currentValue;
      check("morrer acaba a aula", emCurso && vida === 0 && !E.aulas.has(p.id), `${abriu}, vida ${vida}, aula ${E.aulas.has(p.id)}`);
      (p as unknown as SimulatedPlayer).respawn();
      await wait(20);
      p.setGameMode(GameMode.Creative);
      await poe(p);
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_erudito", 1));

      // ---- dois ao mesmo tempo, com boneco de treino ----
      const q = await cria("Parceiro", sala().x + 2, sala().y, sala().z);
      prepara(q);
      E.comecaAula(p, s, id2);
      check("outro jogador tem a própria aula", E.comecaAula(q, s, "maldicao_elo") === "ok" && E.aulas.size === 2 && listada(q, "maldicao_elo") && !listada(q, id2));
      await wait(10);
      const bonecos = dim.getEntities({ tags: [TAG_ALVO] });
      check("alvos de treino ficam na área pacífica", bonecos.length === 2, `${bonecos.length}`);
      if (bonecos[0]) q.teleport(q.location, { facingLocation: { x: bonecos[0].location.x, y: bonecos[0].location.y + 1, z: bonecos[0].location.z } });
      (q as unknown as SimulatedPlayer).lookAtEntity?.(bonecos[0]);
      await lanca(q, "maldicao_elo");
      check("a magia que pede alvo sai no boneco", getData(q).learned!.includes("maldicao_elo"), `acertos ${E.aulas.get(q.id)?.acertos}`);
      E.encerraAula(p);
      E.encerraAula(q);
      await wait(5);
      check("bonecos somem com a aula", !dim.getEntities({ tags: [TAG_ALVO] }).length);

      // ---- Realidade: sai sem ritual e conta do mesmo jeito ----
      await poe(p);
      prepara(p);
      E.comecaAula(p, s, "flutuar");
      getRT(p).cd.delete("flutuar");
      castSelected(p);
      await wait(10);
      check("Flutuar conta acerto na aula", E.aulas.get(p.id)?.acertos === 1, `${E.aulas.get(p.id)?.acertos}`);
      E.encerraAula(p);

      // ---- biblioteca ----
      const pontos = E.pontosDosLivros(dim, s);
      check("três livros nas estantes", pontos.length === 3, pontos.map((o) => `${o.x},${o.y},${o.z}`).join(" "));
      prepara(p);
      const lidos = [0, 1, 2].map((i) => E.abreLivro(p, s, i));
      check("cada livro ensina uma magia média da Academia", lidos.every((x) => !!x && ondeAprende(x) === "academia" && forcaDe(x) === "media") && new Set(lidos).size === 3, lidos.join());
      check("um livro, uma vez", E.abreLivro(p, s, 0) === undefined && E.livrosFaltam(p, s) === 0 && getData(p).learned!.length === 3);
      check("outro jogador tem os três", E.livrosFaltam(q, s) === 3);

      // ---- supremas ----
      prepara(p);
      check("Tempestade uma vez por jogador", E.pegaTempestade(p) && !E.pegaTempestade(p) && soube([...Array(36).keys()].map((i) => p.getComponent("minecraft:inventory")!.container!.getItem(i))).includes("tempestade"));
      for (const [chefe, sk] of [["devorador_selva", "florescer"], ["cleriga_corrompida", "bencao_vigilia"], ["rei_sitiado", "ultimo_canto"]]) {
        const deu = premioSupremo(p, chefe);
        const na = soube([...Array(36).keys()].map((i) => p.getComponent("minecraft:inventory")!.container!.getItem(i)));
        check(`${chefe} dá ${sk} uma vez`, deu && na.includes(sk) && !premioSupremo(p, chefe), na.join());
      }
      check("outro chefe não dá suprema; quem já sabe não recebe", !premioSupremo(p, "capitao_bandido") && (learn(q, "florescer"), !premioSupremo(q, "devorador_selva")));

      // ---- prova final ----
      prepara(p);
      await poe(p);
      check("sem 6 magias não libera", !E.estadoProva(p).pode && E.comecaProva(p, s) !== "ok");
      for (const x of magiasDe("academia").slice(0, 6)) learn(p, x);
      check("com 6 e os atributos libera", E.estadoProva(p).pode);
      check("começa a prova", E.comecaProva(p, s) === "ok");
      p.teleport(fora);
      await wait(20);
      check("sair falha e dá para repetir", !E.provas.has(p.id) && !getData(p).learned!.includes("meteoro") && E.estadoProva(p).pode);
      // o golpe de espada não conta: várias vezes, com o registro do que feriu ou tirou o eco
      const diario: string[] = [];
      let alvo = "";
      const feriu = world.afterEvents.entityHurt.subscribe((ev) => {
        if (ev.hurtEntity.id === alvo) diario.push(`${system.currentTick} feriu ${ev.damageSource.cause} ${ev.damage.toFixed(1)} de ${ev.damageSource.damagingEntity?.typeId ?? "ninguém"}`);
      });
      const tirou = world.beforeEvents.entityRemove.subscribe((ev) => {
        if (ev.removedEntity.id !== alvo) return;
        const l = ev.removedEntity.location, vida = ev.removedEntity.getComponent("minecraft:health")?.currentValue;
        diario.push(`${system.currentTick} removido a ${(l.x - c.x).toFixed(1)},${(l.y - c.y).toFixed(1)},${(l.z - c.z).toFixed(1)}, vida ${vida} ${(new Error().stack ?? "").split("\n").slice(1, 5).join(" < ")}`);
      });
      const mao = p.getComponent("minecraft:equippable")!;
      const VEZES = 8;
      let apareceram = 0, resistiram = 0;
      for (let k = 0; k < VEZES; k++) {
        if (E.provas.has(p.id)) E.encerraProva(p, false);
        await poe(p);
        E.comecaProva(p, s);
        await wait(90);
        const eco = E.provas.get(p.id)?.ecos[0];
        if (!eco?.isValid) {
          diario.push(`${k}: sem eco`);
          continue;
        }
        apareceram++;
        alvo = eco.id;
        diario.push(`${system.currentTick} golpe ${k}, vida ${eco.getComponent("minecraft:health")?.currentValue}`);
        mao.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
        const passou = dealDamage(eco, 9999, p);
        await wait(12);
        if (eco.isValid) resistiram++;
        else diario.push(`${system.currentTick} SUMIU, dano aceito: ${passou}`);
        alvo = "";
        mao.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_erudito", 1));
      }
      world.afterEvents.entityHurt.unsubscribe(feriu);
      world.beforeEvents.entityRemove.unsubscribe(tirou);
      check("os ecos aparecem no observatório e ficam", apareceram === VEZES, `${apareceram}/${VEZES}`);
      check("sem catalisador o golpe não conta", resistiram === VEZES, `${resistiram}/${VEZES} ${diario.join(" | ")}`);
      const v = E.provas.get(p.id)!;
      const antes = penas(p);
      for (let i = 0; i < 60 && E.provas.has(p.id); i++) {
        p.getComponent("minecraft:health")!.resetToMaxValue();
        for (const e of E.provas.get(p.id)!.ecos) if (e.isValid) dealDamage(e, 9999, p);
        await wait(12);
      }
      check("vencer a prova ensina Meteoro", !!getData(p).learned!.includes("meteoro"));
      check("os ecos não dão item", penas(p) === antes && !dim.getEntities({ type: "minecraft:item", location: v.centro, maxDistance: 12 }).length);
      check("prova não se repete", !E.estadoProva(p).pode);
      check("a fala da bibliotecária conta os livros", E.falaBibliotecaria(q, s).includes("3"));

      // ---- rumores ----
      const linha = rumores(p).split("\n").find((l) => l.includes("Academia")) ?? "";
      check("Diário: Academia só com direção e distância", !!linha && !/X |Z /.test(linha) && /ao /.test(linha), linha);
      // ---- chave ligada ----
      await poe(p);
      await confereEnsinoLigado(p, { onde: "academia", key: s.key, no: (a) => pontoNoMundo(c, a) }, 16, check);
      for (const e of dim.getEntities({ tags: [TAG_ACADEMIA], location: c, maxDistance: 100 })) e.remove();
    });
    clearForceSites();
  } catch (e) {
    fails++;
    log("ERRO [simensino]", String(e), (e as Error).stack ?? "");
  }
  for (const q of gente) {
    semRequisito.delete(q.id);
    try {
      (q as unknown as SimulatedPlayer).disconnect();
    } catch {}
  }
  CONQUISTA.ligada = chaveDoJogo;
  log(`===== SIM (ensino) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simensino") void run();
});
