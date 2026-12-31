/**
 * O comum aos testes das técnicas de tiro (0.16.13): plataforma, boneco, vigia de intrusos e os testes da base para as armas
 * da equipe. Cada sim_tec_<equipe>.ts chama `simTecnicas` e escreve os testes dela em `extra`.
 */
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { TECNICAS_TIRO, aprendeTecnica } from "../build/tecnicas_tiro";
import { engrave, migrate, semRequisito } from "../build/memory";
import { abilitiesFor, castSelected, repetidas } from "../classes/abilities";
import { emUso, tecTeste } from "../classes/tiro_util";
import { lastAct } from "../combat/anim";
import { tiroTeste } from "../combat/distancia";
import { getRT, maxSt, setClass } from "../combat/state";
import { TIROS } from "../combat/tiro_dados";
import { getData } from "../core/data";
import { log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { ficha } from "../ui/ficha";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

export const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

export interface Bancada {
  p: Player;
  check: (nome: string, ok: boolean, extra?: string) => void;
  /** boneco parado a `z` blocos do meio da plataforma (o jogador fica em z = -9,5) */
  novo: (z?: number, x?: number) => Promise<Entity>;
  /** põe a arma na mão, o jogador no lugar, stamina cheia e recargas zeradas */
  poe: (item: string, cinza?: string) => Promise<void>;
  /** escolhe a técnica e usa (como agachar + usar) */
  usa: (id: string) => void;
}

export function simTecnicas(nome: string, deslocaX: number, ids: string[], extra: (b: Bancada) => Promise<void>) {
  let rodando = false;
  async function run() {
    if (rodando) return;
    rodando = true;
    let fails = 0;
    let feitos = 0;
    const tag = `[sim${nome}]`;
    const check = (n: string, ok: boolean, x = "") => (feitos++, ok || fails++, log(ok ? "OK  " : "FALHA", tag, n, x));
    const dim = world.getDimension("overworld");
    const [X, Y, Z] = [TEST_ZONE_X + deslocaX, 220, TEST_ZONE_Z + 500];
    let q: Player | undefined;
    log(`----- sim ${nome} começou -----`);
    // quem nasce ou cai na plataforma empurra o boneco e o alvo e entra na frente do tiro: sai, e o registro diz quem era
    let intrusos = 0;
    const vigia = system.runInterval(() => {
      try {
        for (const m of dim.getEntities({ location: { x: X, y: Y, z: Z }, maxDistance: 45 })) {
          if (m.typeId === "minecraft:player" || m.hasTag("fendas_teste") || m.typeId.startsWith("fendas:vfx_") || !m.getComponent("minecraft:health")) continue;
          if (!m.typeId.startsWith("minecraft:") && !m.matches({ families: ["monster"] })) continue;
          intrusos++;
          log(tag, "INTRUSO", m.typeId, `${(m.location.x - X).toFixed(1)},${(m.location.y - Y).toFixed(1)},${(m.location.z - Z).toFixed(1)}`);
          m.remove();
        }
      } catch {}
    }, 2);
    try {
      await withArea(dim, `sim${nome}`, { x: X - 14, y: Y - 2, z: Z - 14 }, { x: X + 14, y: Y + 8, z: Z + 14 }, async () => {
        await wait(20);
        for (let x = -12; x <= 12; x++) for (let z = -12; z <= 12; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
        const s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z - 9.5 }, "Mira" + (system.currentTick % 1000), GameMode.Survival);
        const p = (q = s as unknown as Player);
        await wait(20);
        setClass(p, "guerreiro");
        const d = getData(p);
        // sem as habilidades da origem: o Brado de Guerra entraria na lista e sairia no lugar da técnica não aprendida
        migrate(p); // converte o personagem antes, ou a conversão repõe as habilidades
        d.equip = [];
        const r = getRT(p);
        const eq = p.getComponent("minecraft:equippable")!;
        const inv = p.getComponent("minecraft:inventory")!.container;
        inv.clearAll();
        p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
        semRequisito.delete(p.id);
        delete d.tecTiro;

        const novo = async (z = 0, x = 0) => {
          const e = spawnMob(dim, "sentinela", { x: X + 0.5 + x, y: Y, z: Z + z }, { tag: "fendas_teste" })!;
          e.addEffect("slowness", 20000, { amplifier: 10, showParticles: false });
          await wait(8);
          return e;
        };
        const poe = async (item: string, cinza?: string) => {
          const it = new ItemStack(item, 1);
          if (cinza) engrave(it, cinza, cinza);
          eq.setEquipment(EquipmentSlot.Mainhand, it);
          p.teleport({ x: X + 0.5, y: Y, z: Z - 9.5 });
          Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0 });
          r.cd.clear();
          await wait(4);
        };
        const usa = (id: string) => {
          d.abilSel = { ...(d.abilSel ?? {}), arma: id };
          castSelected(p);
        };
        const lista = () => abilitiesFor(p).map((a) => a.id);
        const municao = () => {
          let n = 0;
          for (let i = 1; i < inv.size; i++) {
            const it = inv.getItem(i);
            if (it && /arrow$|:bala_chumbo$|:celula_raio$|:flecha_/.test(it.typeId)) n += it.amount; // as poções do kit chegam depois e não contam
          }
          return n;
        };
        // a mão fica na vaga 0: a munição entra nas seguintes
        p.selectedSlotIndex = 0;
        inv.setItem(1, new ItemStack("minecraft:arrow", 20));
        inv.setItem(2, new ItemStack("fendas:bala_chumbo", 20));
        inv.setItem(3, new ItemStack("fendas:celula_raio", 8));

        check("nenhuma habilidade repetida", repetidas.length === 0, repetidas.join());
        for (const id of ids) {
          const x = TECNICAS_TIRO[id];
          const clipe = `tt_${x.arma.replace("fendas:", "")}`;
          const T = TIROS[x.arma];
          const cinza = T.pf === "ar" || x.arma === "fendas:besta_manivela" ? "flecha_estelar" : "tiro_certeiro";
          delete d.tecTiro;
          semRequisito.delete(p.id);

          await poe(x.arma);
          lastAct.delete(p.id);
          usa(id);
          if (x.aprende) {
            check(`${id}: sem aprender não sai`, !lista().includes(id) && !emUso(p) && lastAct.get(p.id) !== clipe && r.st >= maxSt(d) - 0.01, lista().join());
            check(`${id}: a ficha diz que não aprendeu`, ficha(p, x.arma).includes("ainda não aprendida"));
            check(`${id}: aprende uma vez só`, aprendeTecnica(p, id) && !aprendeTecnica(p, id) && !!getData(p).tecTiro?.includes(id));
            await poe(x.arma);
          } else check(`${id}: já vem na arma`, !aprendeTecnica(p, id) && lista().includes(id) && !!emUso(p), lista().join());
          emUso(p)?.encerra("teste");

          await poe(x.arma);
          if (T.pente) tiroTeste.carga.set(tiroTeste.k(p, x.arma), 1);
          const [antes, carga] = [municao(), tiroTeste.carga.get(tiroTeste.k(p, x.arma))];
          tecTeste.fins.length = 0;
          lastAct.delete(p.id);
          usa(id);
          const u = emUso(p);
          check(`${id}: sai, toca o clipe e cobra a stamina`, !!u && lastAct.get(p.id) === clipe && r.st <= maxSt(d) - x.st + 0.5, `${lastAct.get(p.id)} st ${r.st.toFixed(0)}/${maxSt(d)}`);
          check(`${id}: entra em recarga`, (r.cd.get(id) ?? 0) > system.currentTick);
          await wait(100);
          check(`${id}: termina limpo`, !emUso(p) && tecTeste.fins.includes(`${id}:fim`), tecTeste.fins.join());
          check(`${id}: munição e carga não mudam`, municao() === antes && tiroTeste.carga.get(tiroTeste.k(p, x.arma)) === carga, `${antes} -> ${municao()}`);

          await poe(x.arma);
          tecTeste.fins.length = 0;
          usa(id);
          await wait(3);
          eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:stick", 1));
          await wait(3);
          check(`${id}: trocar de arma encerra`, !emUso(p) && tecTeste.fins.includes(`${id}:trocou`), tecTeste.fins.join());

          delete d.tecTiro;
          semRequisito.add(p.id);
          await poe(x.arma, cinza);
          check(`${id}: semRequisito libera, com a Cinza junto`, lista().indexOf(id) === 0 && lista().includes(cinza), lista().join());
          semRequisito.delete(p.id);
        }
        await extra({ p, check, novo, poe, usa });
      });
    } catch (e) {
      check("sem exceção", false, `${e} ${(e as Error).stack ?? ""}`);
    }
    system.clearRun(vigia);
    log(tag, "intrusos removidos:", intrusos, "conferências:", feitos);
    try {
      for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 40 })) e.remove();
      if (q) semRequisito.delete(q.id);
      (q as unknown as { disconnect(): void })?.disconnect();
    } catch {}
    rodando = false;
    log(`===== SIM (${nome}) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
  }
  system.afterEvents.scriptEventReceive.subscribe((ev) => {
    if (ev.id === `fendas:sim${nome}`) void run();
  });
}
