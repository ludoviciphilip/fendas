/** Artefatos flutuantes: projétil, as quatro formas e a limpeza. scriptevent fendas:simartefatos (SÓ no mundo de teste) */
import { temPremio } from "../core/entregas";
import { Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { getMarks } from "../combat/combat";
import { getRT, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { distXZ, log } from "../core/util";
import { CUSTO, FORTE, artefatoTeste } from "../magia/artefatos";
import { ARTEFATOS, CENTELHA, ElementoArtefato, premioDoArtefato, premioDoLugar } from "../magia/artefatos_dados";
import { cancela, conjura, estaConjurando } from "../magia/conjuracao";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("artefatos", "herdeiro", 9900, async (T) => {
    const { check, p, s, amigo, C } = T;
    const q = amigo.p;
    const eq = () => p.getComponent("minecraft:equippable")!;
    const segura = (mao?: string, outra?: string) => {
      eq().setEquipment(EquipmentSlot.Mainhand, mao ? new ItemStack(mao, 1) : undefined);
      eq().setEquipment(EquipmentSlot.Offhand, outra ? new ItemStack(outra, 1) : undefined);
    };
    const cajado = "fendas:cajado_aprendiz";
    const arte = (el: ElementoArtefato | "luz") => `fendas:artefato_${el}`;
    const olhaFrente = () => T.olha({ x: C.x, y: C.y + 1.6, z: C.z + 12 });
    /** jogador no lugar, fôlego cheio, 50 de mana parada e sem esperar o ritmo nem o descanso */
    const pronto = async (el?: ElementoArtefato, mao: string | undefined = cajado) => {
      T.limpa();
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, -12, -12);
      segura(mao, el && arte(el));
      await olhaFrente();
      await wait(14);
      const r = getRT(p);
      Object.assign(r, { st: maxSt(getData(p)), mp: 50, exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0, sustenta: "teste" }); // `sustenta`: a mana não volta sozinha
      artefatoTeste.livre.delete(p.id);
      artefatoTeste.descanso.delete(p.id);
    };
    /** a mana que sumiu desde `pronto` */
    const gastou = () => 50 - getRT(p).mp;
    const peca = () => Number(p.getProperty("fendas:artefato"));
    /** inimigo parado, de volta ao ponto na hora de medir */
    const poeAlvo = async (x: number, z: number, chefe = false) => {
      const e = await T.alvo(x, z, chefe);
      return { e, x, z, h: 0 };
    };
    type Alvo = Awaited<ReturnType<typeof poeAlvo>>;
    const fixa = async (...L: Alvo[]) => {
      for (const a of L) a.e.teleport(T.em(a.x, a.z), { keepVelocity: false });
      await wait(4);
      for (const a of L) a.h = T.vida(a.e);
    };
    const perdeu = (a: Alvo) => a.h - T.vida(a.e);
    let golpes: { id: string; causa: string; dano: number }[] = [];
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.damageSource.damagingEntity?.id === p.id) golpes.push({ id: ev.hurtEntity.id, causa: String(ev.damageSource.cause), dano: ev.damage });
    });
    const nele = (e: Entity) => golpes.filter((g) => g.id === e.id);
    const clica = async (espera: number) => {
      s.attack();
      await wait(espera);
    };
    try {
      // ---- propriedade ----
      for (const a of ARTEFATOS) {
        segura(cajado, a.id);
        await wait(6);
        check(`${a.nome}: propriedade ${a.n}`, p.getProperty("fendas:artefato") === a.n, String(p.getProperty("fendas:artefato")));
      }
      segura(cajado);
      await wait(6);
      check("sem artefato a propriedade zera", p.getProperty("fendas:artefato") === 0, String(p.getProperty("fendas:artefato")));

      // ---- de onde vem (0.16.11) ----
      getData(q).especiais = [];
      check("o castelo não entrega mais artefato", !premioDoLugar(q, "castelo"));
      check("o Rosto do Último Ato vem do Ator, uma vez", premioDoLugar(q, "ator") && temPremio(q, "fendas:artefato_mascara") && !premioDoLugar(q, "ator"));
      getData(q).especiais = ["fendas:artefato_mascara"];
      check("quem já tinha continua com ele e não ganha outro", !premioDoLugar(q, "ator") && getData(q).especiais!.includes("fendas:artefato_mascara"));
      getData(q).especiais = [];

      // ---- sem cajado ----
      await pronto("fogo", "minecraft:stick");
      let a = await poeAlvo(0, 10);
      await fixa(a);
      await clica(30);
      check("sem cajado não ataca", perdeu(a) === 0 && getRT(p).st >= maxSt(getData(p)), `${perdeu(a)}`);

      // ---- projétil ----
      await pronto("fogo");
      a = await poeAlvo(0, 10);
      let b = await poeAlvo(0, 13);
      await fixa(a, b);
      golpes = [];
      s.attack();
      await wait(3);
      const gasto = maxSt(getData(p)) - getRT(p).st;
      const v1 = peca();
      await wait(27);
      check("o tiro mexe o artefato e depois ele volta ao repouso", v1 % 16 === 1 && v1 >= 16 && peca() === 1, `${v1} -> ${peca()}`);
      check("projétil fere de longe", perdeu(a) > 0, `${perdeu(a)}`);
      check("projétil acerta só um", perdeu(b) === 0, `${perdeu(b)}`);
      check("projétil gasta fôlego", gasto > 0, `${gasto}`);
      check("projétil cobra a mana uma vez", Math.abs(gastou() - CUSTO.tiro) < 0.1, `${gastou()}`);
      await pronto("gelo");
      a = await poeAlvo(0, 8);
      await fixa(a);
      golpes = [];
      await clica(4);
      await clica(30);
      check("ritmo: clique cedo demais não dispara", nele(a.e).filter((g) => g.causa === "magic").length === 1, JSON.stringify(nele(a.e)));
      await fixa(a);
      golpes = [];
      await clica(20);
      await clica(30);
      check("ritmo: depois de 18 ticks dispara de novo", nele(a.e).filter((g) => g.causa === "magic").length === 2, JSON.stringify(nele(a.e)));

      // ---- golpes seguidos reiniciam o movimento ----
      await pronto("gelo");
      await clica(3);
      const g1 = peca();
      await wait(17);
      await clica(3);
      check("o golpe seguinte usa o outro par e recomeça", g1 >= 16 && peca() >= 16 && peca() !== g1, `${g1} -> ${peca()}`);

      // ---- sem mana o golpe sai fraco ----
      await pronto("gelo");
      a = await poeAlvo(0, 10);
      await fixa(a);
      golpes = [];
      await clica(30);
      const cheio = nele(a.e).find((g) => g.causa === "magic")?.dano ?? 0;
      await pronto("gelo");
      a = await poeAlvo(0, 10);
      await fixa(a);
      getRT(p).mp = 1;
      golpes = [];
      await clica(30);
      const fraco = nele(a.e).find((g) => g.causa === "magic")?.dano ?? 0;
      check("sem mana o tiro ainda sai, com cerca de metade do dano", fraco > 0 && fraco < cheio * 0.75, `${fraco.toFixed(2)} / ${cheio.toFixed(2)}`);
      check("e não cobra o resto de mana", Math.abs(getRT(p).mp - 1) < 0.1, `${getRT(p).mp}`);
      await pronto("sombra");
      a = await poeAlvo(0, 3);
      await fixa(a);
      getRT(p).mp = 0;
      await clica(12);
      const antes = { ...a.e.location };
      a.e.teleport(T.em(3, 3), { keepVelocity: false });
      await wait(5);
      check("sem mana a forma fere, mas não segura", perdeu(a) > 0 && distXZ(a.e.location, antes) > 1, `${perdeu(a)} ${distXZ(a.e.location, antes).toFixed(2)}`);

      // ---- olhando um pouco para o chão ----
      await pronto("raio");
      a = await poeAlvo(0, 10);
      await T.olha({ x: C.x, y: C.y, z: C.z + 4 });
      await fixa(a);
      await clica(30);
      check("com a mira baixa ainda acerta quem está à frente", perdeu(a) > 0, `${perdeu(a)}`);
      await pronto("raio");
      await T.olha({ x: C.x, y: C.y, z: C.z + 4 });
      await clica(6);
      check("olhando um bloco, sem inimigo, não dispara", getRT(p).st >= maxSt(getData(p)), `${getRT(p).st}`);

      // ---- ataque forte: Agachar + golpe ----
      for (const x of ARTEFATOS.filter((q) => q.id !== CENTELHA && !q.historia)) {
        await pronto(x.el as ElementoArtefato);
        const alvo = await poeAlvo(0, 10);
        const junto = await poeAlvo(1.6, 10);
        const solto = await poeAlvo(0, 3);
        await fixa(alvo, junto, solto);
        const r0 = getRT(p);
        // com um inimigo mais perto na linha, a trava é que decide; aqui ele sai da frente
        solto.e.teleport(T.em(5, 3), { keepVelocity: false });
        p.isSneaking = true;
        await wait(2);
        s.attack();
        await wait(FORTE.preparo - 3);
        const cedo = perdeu(alvo);
        const preparando = peca() === x.n + 80;
        const feridos = await T.ferido(async () => void (await wait(24)));
        p.isSneaking = false;
        check(`forte ${x.el}: tem preparo antes do dano`, cedo === 0, `${cedo}`);
        check(`forte ${x.el}: o artefato mostra o preparo`, preparando);
        check(`forte ${x.el}: fere longe, e quem está ao lado`, perdeu(alvo) > 0 && perdeu(junto) > 0 && perdeu(junto) < perdeu(alvo), `${perdeu(alvo)} / ${perdeu(junto)}`);
        check(`forte ${x.el}: gasta ${FORTE.mana} de mana e poupa o resto`, Math.abs(r0.mp - (50 - FORTE.mana)) < 0.1 && feridos === 0 && perdeu(solto) === 0, `${r0.mp} ${feridos} ${perdeu(solto)}`);
      }
      // ---- descanso do forte: o comum segue saindo ----
      await pronto("raio"); // sem queimadura: nada tira vida depois do golpe
      a = await poeAlvo(0, 10);
      await fixa(a);
      p.isSneaking = true;
      await wait(2);
      await clica(FORTE.preparo + 30);
      const resta = (artefatoTeste.descanso.get(p.id) ?? 0) - system.currentTick;
      check("o forte entra em descanso", resta > 0 && resta <= FORTE.ritmo - FORTE.preparo, `${resta}`);
      await fixa(a);
      getRT(p).mp = 50;
      await clica(30);
      check("forte cedo demais não sai nem cobra", perdeu(a) === 0 && gastou() === 0, `${perdeu(a)} ${gastou()}`);
      p.isSneaking = false;
      await wait(2);
      await clica(30);
      check("durante o descanso o golpe comum sai", perdeu(a) > 0 && Math.abs(gastou() - CUSTO.tiro) < 0.1, `${perdeu(a)} ${gastou()}`);

      await pronto("fogo");
      a = await poeAlvo(0, 10);
      await fixa(a);
      getRT(p).mp = 0;
      p.isSneaking = true;
      await wait(2);
      await clica(40);
      check("forte sem mana não sai nem gasta fôlego", perdeu(a) === 0 && getRT(p).st >= maxSt(getData(p)), `${perdeu(a)} ${getRT(p).st}`);
      artefatoTeste.livre.delete(p.id);
      getRT(p).mp = 50;
      s.attack();
      await wait(6);
      getRT(p).dodgeUntil = system.currentTick + 20;
      await wait(34);
      p.isSneaking = false;
      check("esquivar no preparo desiste, sem cobrar mana", perdeu(a) === 0 && Math.abs(getRT(p).mp - 50) < 0.1 && !artefatoTeste.formas.has(p.id), `${perdeu(a)} ${getRT(p).mp}`);
      check("e o forte interrompido não entra em descanso", !artefatoTeste.descanso.has(p.id) && peca() === 1, `${artefatoTeste.descanso.get(p.id)} ${peca()}`);

      // ---- Centelha do Aprendiz ----
      {
        await pronto("arcano");
        const c0 = await poeAlvo(0, 10);
        await fixa(c0);
        await clica(30);
        const longe = perdeu(c0);
        check("centelha: custa menos", Math.abs(gastou() - CUSTO.centelha) < 0.1 && CUSTO.centelha < CUSTO.tiro, `${gastou()}`);
        await pronto("fogo");
        const f0 = await poeAlvo(0, 10);
        await fixa(f0);
        await clica(4);
        await wait(26);
        check("centelha: de longe fere, menos que o fogo", longe > 0 && longe < perdeu(f0), `${longe} / ${perdeu(f0)}`);
        await pronto("arcano", "fendas:selo_sagrado");
        const s0 = await poeAlvo(0, 10);
        await fixa(s0);
        await clica(30);
        check("centelha: funciona com selo", perdeu(s0) > 0, `${perdeu(s0)}`);
        await pronto("fogo", "fendas:selo_sagrado");
        const s1 = await poeAlvo(0, 10); // pronto() limpou o anterior
        await fixa(s1);
        await clica(30);
        check("os de elemento seguem pedindo cajado ou varinha", perdeu(s1) === 0, `${perdeu(s1)}`);
        await pronto("arcano");
        const p1 = await poeAlvo(0, 2);
        const p2 = await poeAlvo(-1.5, -1.5);
        const p3 = await poeAlvo(0, 6);
        await T.poe(amigo, 1.2, 1);
        await fixa(p1, p2, p3);
        const feridos = await T.ferido(async () => void (await clica(18)));
        check("centelha: o pulso fere em volta e poupa longe e o amigo", perdeu(p1) > 0 && perdeu(p2) > 0 && perdeu(p3) === 0 && feridos === 0, `${perdeu(p1)} ${perdeu(p2)} ${perdeu(p3)} ${feridos}`);
        await pronto("arcano");
        const g0 = await poeAlvo(0, 10);
        await fixa(g0);
        p.isSneaking = true;
        await wait(2);
        await clica(30);
        p.isSneaking = false;
        check("centelha: agachado sai o ataque comum, só com o custo dele", perdeu(g0) > 0 && Math.abs(gastou() - CUSTO.centelha) < 0.1, `${perdeu(g0)} ${gastou()}`);
      }

      // ---- serpente de fogo ----
      await pronto("fogo");
      a = await poeAlvo(0, 2.5);
      b = await poeAlvo(0, 4.2);
      let fora = await poeAlvo(0, 7);
      let atras = await poeAlvo(0, -3);
      let lado = await poeAlvo(3, 0.5);
      await T.poe(amigo, 0.4, 1.5);
      await fixa(a, b, fora, atras, lado);
      golpes = [];
      let n = await T.ferido(async () => void (await clica(18)));
      check("fogo: fere o primeiro e, menos, o segundo", perdeu(a) > 0 && perdeu(b) > 0 && perdeu(b) < perdeu(a), `${perdeu(a)} / ${perdeu(b)}`);
      check("fogo: poupa longe, atrás e ao lado", !perdeu(fora) && !perdeu(atras) && !perdeu(lado), `${perdeu(fora)} ${perdeu(atras)} ${perdeu(lado)}`);
      check("fogo: não fere o amigo", n === 0);
      check("a forma cobra a mana uma vez, mesmo ferindo dois", Math.abs(gastou() - CUSTO.forma) < 0.1, `${gastou()}`);
      check("o clique não soma o golpe do cajado", nele(a.e).length === 1 && nele(a.e)[0].causa === "magic", JSON.stringify(nele(a.e)));

      // ---- lua de gelo ----
      await pronto("gelo");
      a = await poeAlvo(0, 2.5);
      b = await poeAlvo(2.3, 1.3);
      fora = await poeAlvo(0, 6);
      atras = await poeAlvo(0, -2.5);
      await T.poe(amigo, -1.5, 1);
      await fixa(a, b, fora, atras);
      n = await T.ferido(async () => void (await clica(18)));
      check("gelo: corta o arco por igual", perdeu(a) > 0 && Math.abs(perdeu(a) - perdeu(b)) < 0.05, `${perdeu(a)} / ${perdeu(b)}`);
      check("gelo: poupa longe e atrás", !perdeu(fora) && !perdeu(atras), `${perdeu(fora)} ${perdeu(atras)}`);
      check("gelo: não fere o amigo", n === 0);

      // ---- chicote de raio ----
      await pronto("raio");
      a = await poeAlvo(0, 3);
      b = await poeAlvo(2.2, 4.5);
      const c = await poeAlvo(-2.6, 4.5);
      fora = await poeAlvo(0, 9);
      atras = await poeAlvo(0, -3);
      await T.poe(amigo, 1, 2);
      await fixa(a, b, c, fora, atras);
      n = await T.ferido(async () => void (await clica(18)));
      check("raio: fere o alvo e salta para só mais um", perdeu(a) > 0 && [b, c].filter((x) => perdeu(x) > 0).length === 1, `${perdeu(a)} / ${perdeu(b)} / ${perdeu(c)}`);
      check("raio: poupa longe e atrás", !perdeu(fora) && !perdeu(atras), `${perdeu(fora)} ${perdeu(atras)}`);
      check("raio: não fere o amigo", n === 0);

      // ---- mão de sombra ----
      for (const chefe of [false, true]) {
        await pronto("sombra");
        a = await poeAlvo(0, 3, chefe);
        atras = await poeAlvo(0, -3);
        await T.poe(amigo, 0.5, 1.5);
        await fixa(a, atras);
        const marca = getMarks(a.e).post;
        n = await T.ferido(async () => void (await clica(12)));
        const onde = { ...a.e.location };
        a.e.teleport(T.em(3, 3), { keepVelocity: false });
        await wait(5);
        const voltou = distXZ(a.e.location, onde) < 0.8;
        const quem = chefe ? "no chefe" : "no comum";
        check(`sombra ${quem}: fere`, perdeu(a) > 0, `${perdeu(a)}`);
        check(`sombra ${quem}: ${chefe ? "não prende, só dá postura" : "segura"}`, chefe ? !voltou && getMarks(a.e).post > marca : voltou, `${distXZ(a.e.location, onde).toFixed(2)} postura ${getMarks(a.e).post}`);
        check(`sombra ${quem}: poupa atrás e o amigo`, !perdeu(atras) && n === 0, `${perdeu(atras)} ${n}`);
      }

      // ---- conjurando ----
      await pronto("fogo");
      a = await poeAlvo(0, 10);
      await fixa(a);
      conjura(p, "meteoro", () => true, () => {});
      const conjurando = estaConjurando(p);
      await clica(12);
      check("não sai conjurando", conjurando && !perdeu(a) && getRT(p).st >= maxSt(getData(p)), `${conjurando} ${perdeu(a)}`);
      cancela(p, "esquiva");

      // ---- troca de item no meio da forma ----
      await pronto("gelo");
      a = await poeAlvo(0, 2.5);
      await fixa(a);
      await clica(4);
      const emForma = artefatoTeste.formas.has(p.id) && p.getProperty("fendas:artefato_some") === true;
      segura(cajado);
      await wait(16);
      check("trocar de item desfaz a forma", emForma && !artefatoTeste.formas.has(p.id) && !perdeu(a), `${emForma} ${perdeu(a)}`);
      check("e as propriedades voltam", p.getProperty("fendas:artefato") === 0 && p.getProperty("fendas:artefato_some") === false);

      // ---- prêmio do chefe ----
      getData(q).especiais = [];
      check("chefe entrega o artefato só na primeira vitória", premioDoArtefato(q, "verme_dunas") && temPremio(q, "fendas:artefato_fogo") && !premioDoArtefato(q, "verme_dunas"));
    } finally {
      world.afterEvents.entityHurt.unsubscribe(ouve);
      getRT(p).sustenta = undefined;
    }
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simartefatos") void run().catch((e) => log("ERRO [simartefatos]", String(e), (e as Error).stack ?? ""));
});
