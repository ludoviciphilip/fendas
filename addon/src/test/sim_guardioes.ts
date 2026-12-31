/**
 * Os quatro guardiões: cada um se aproxima, usa todos os golpes, fere quem fica parado, erra quem sai da área, e nenhum
 * golpe sozinho mata um personagem de couro completo com 14 de vida.
 * scriptevent fendas:simguardioes
 */
import { Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { distXZ, living, log, now } from "../core/util";
import { spawnMob } from "../realm/mobs";
import { DO_GUARDA, GOLPES_GUARDA, GolpeGuarda, TAG_GUARDA, comecaGolpe, guardaDe, guardasTeste, eventoDeGuarda } from "../world/guardioes";
import { GUARDIAO } from "../world/lugares_poder";
import { DO_MAGO, GOLPES, Golpe, Mago, conjura, estadoDe, magosTeste } from "../world/magos";
import { palco, wait } from "./sim_poderes_shadar";

/** o que o personagem mais frágil aguenta num golpe só */
const TETO = 14;
const S = 20;

async function run() {
  await palco("guardioes", "herdeiro", 21300, async (T) => {
    const { check, p, C } = T;
    const dim = p.dimension;
    const vida = () => p.getComponent("minecraft:health")!.currentValue;
    const cura = () => p.getComponent("minecraft:health")!.resetToMaxValue();
    const poe = async (x: number, z: number) => {
      await T.poe(T.eu, x, z);
    };
    /** muda de lugar sem esperar, para a medida não perder o golpe */
    const vai = (x: number, z: number) => p.teleport({ x: C.x + x, y: C.y, z: C.z + z });
    for (const [slot, peca] of [[EquipmentSlot.Head, "helmet"], [EquipmentSlot.Chest, "chestplate"], [EquipmentSlot.Legs, "leggings"], [EquipmentSlot.Feet, "boots"]] as const)
      p.getComponent("minecraft:equippable")!.setEquipment(slot, new ItemStack(`minecraft:leather_${peca}`, 1));
    await T.poe(T.amigo, -19, -19);
    T.amigo.p.addEffect("invisibility", 20000, { showParticles: false });
    // o amigo não entra na conta de ninguém
    T.amigo.p.addTag("fendas_sumido");

    const nasce = (dom: "raio" | "sombra" | "fogo" | "gelo", x: number, z: number): Entity => {
      const g = GUARDIAO[dom]!;
      const e = spawnMob(dim, g.kind, { x: C.x + x, y: C.y, z: C.z + z }, { tag: TAG_GUARDA, hpmul: g.hpmul, dmgmul: g.dmgmul, name: g.nome, couraca: g.premio ? 3 : undefined, evento: eventoDeGuarda(g.kind) })!;
      e.addTag("fendas_teste");
      return e;
    };
    const tira = (e: Entity) => {
      guardasTeste.estados.delete(e.id);
      magosTeste.esquece(e.id);
      e.remove();
    };
    /** até o golpe causar dano (ou o tempo acabar): quanto tirou de uma vez, no máximo, e no total */
    const mede = async (ticks: number, durante?: (t: number) => Promise<void> | void) => {
      let maior = 0,
        total = 0,
        antes = vida();
      const t0 = now();
      while (now() - t0 < ticks) {
        await durante?.(now() - t0);
        antes = Math.max(antes, vida()); // a cura não esconde o golpe seguinte
        await wait(1);
        const v = vida();
        if (v < antes) {
          maior = Math.max(maior, antes - v);
          total += antes - v;
        }
        antes = v;
      }
      return { maior, total };
    };

    // ---------------- Tormenta e Sombra ----------------
    for (const dom of ["raio", "sombra"] as const) {
      const e = nasce(dom, 0, -16);
      const tipo = guardaDe(e)!;
      check(`${tipo}: tem a luta de guardião`, !!tipo);
      await poe(0, 0);
      cura();
      await wait(2);
      const s = () => guardasTeste.estados.get(e.id)!;
      let perto = distXZ(e.location, p.location);
      for (let i = 0; i < 80; i++) {
        await wait(2);
        perto = Math.min(perto, distXZ(e.location, p.location));
        cura();
      }
      check(`${tipo}: aproxima-se de 16 blocos`, perto <= (tipo === "tormenta" ? 4 : 11), perto.toFixed(1));
      check(`${tipo}: fica na altura de quem persegue`, Math.abs(e.location.y - p.location.y) <= 1.5, (e.location.y - p.location.y).toFixed(2));

      // o jogador anda em volta: o corpo tem de apontar para ele, sem trocar de lado a cada instante (vídeo do Luis, 30/12)
      {
        let fora = 0, n = 0, pulos = 0, pior = 0, ant: number | undefined;
        const dif = (a: number, b: number) => Math.abs(((((a - b + 180) % 360) + 360) % 360) - 180);
        for (let i = 0; i < 160; i++) {
          s().fase = "livre";
          s().prox = now() + 100000;
          vai(Math.sin(i / 25) * 6, Math.cos(i / 25) * 6);
          cura();
          await wait(1);
          const y = e.getRotation().y;
          const quer = (Math.atan2(-(p.location.x - e.location.x), p.location.z - e.location.z) * 180) / Math.PI;
          if (i < 10) continue;
          n++;
          pior = Math.max(pior, dif(y, quer));
          if (dif(y, quer) > 25) fora++;
          if (ant !== undefined && dif(y, ant) > 25) pulos++;
          ant = y;
        }
        check(`${tipo}: anda de frente para o jogador`, fora <= n * 0.05 && pulos <= 3, `${fora} de ${n} fora, ${pulos} viradas bruscas, pior ${pior.toFixed(0)} graus`);
      }

      for (const g of DO_GUARDA[tipo] as GolpeGuarda[]) {
        const d = g === "garra" ? 2.5 : g === "lamento" ? 3 : 8;
        const arma = async () => {
          await poe(0, 0);
          s().fase = "livre";
          s().prox = now() + 100000;
          s().quer = undefined;
          e.teleport({ x: C.x, y: C.y + 0.15, z: C.z - d });
          await wait(14);
          cura();
          comecaGolpe(e, g, p);
        };
        const dur = GOLPES_GUARDA[g].preparo + 30;
        await arma();
        const parado = await mede(dur);
        check(`${tipo} ${g}: fere quem fica parado`, parado.total > 0, parado.total.toFixed(1));
        check(`${tipo} ${g}: não mata de um golpe (couro, ${TETO} de vida)`, parado.maior < TETO, parado.maior.toFixed(1));
        await arma();
        // a saída de cada um: garra, recuar; lança e áreas, sair de lado ou para longe (depois de o golpe travar)
        const quando = g === "avanco" ? 12 : g === "lanca" ? GOLPES_GUARDA.lanca.preparo - 4 : 3;
        let saiu = false;
        const fora = await mede(dur, async (t) => {
          if (saiu || t < quando) return;
          saiu = true;
          if (g === "garra") vai(0, 3);
          else if (g === "lamento") vai(0, GOLPES_GUARDA.lamento.raio - 3 + 1.5);
          else vai(g === "lanca" ? 3 : 5, 0);
        });
        check(`${tipo} ${g}: erra quem sai`, fora.total === 0, fora.total.toFixed(1));
      }

      // luta solta, o boneco parado: todos os golpes, sem repetir o último, e dano de sobra para matar
      await poe(0, 0);
      e.teleport({ x: C.x, y: C.y + 0.15, z: C.z - 9 });
      s().fase = "livre";
      s().prox = now();
      s().quer = undefined;
      s().ultimo = undefined;
      const usados: GolpeGuarda[] = [];
      let inicio = -1;
      const solta = await mede(30 * S, () => {
        const q = s();
        if (q.fase === "preparo" && q.inicio !== inicio) (inicio = q.inicio), usados.push(q.quer!);
        if (living(p)) cura();
      });
      check(`${tipo}: usa todos na luta`, DO_GUARDA[tipo].every((g) => usados.includes(g)), usados.join(","));
      check(`${tipo}: não repete o golpe em seguida`, usados.every((g, i) => !i || g !== usados[i - 1]), usados.join(","));
      check(`${tipo}: parado em 30 s morre várias vezes`, solta.total >= 40, `${solta.total.toFixed(1)} de dano em ${usados.length} golpes; maior ${solta.maior.toFixed(1)}`);
      tira(e);
      cura();
    }

    // ---------------- os dois magos ----------------
    for (const dom of ["fogo", "gelo"] as const) {
      const tipo = GUARDIAO[dom]!.kind as Mago;
      const e = nasce(dom, 0, -18);
      await poe(0, 0);
      await wait(2);
      let perto = distXZ(e.location, p.location);
      for (let i = 0; i < 120; i++) {
        estadoDe(e).prox = now() + 100000;
        await wait(2);
        perto = Math.min(perto, distXZ(e.location, p.location));
      }
      check(`${tipo}: aproxima-se de 18 blocos`, perto <= 13, perto.toFixed(1));

      for (const g of DO_MAGO[tipo] as Golpe[]) {
        const d = g === "estouro" ? 3 : g === "sopro" ? 5 : g === "muro" ? 7 : 8;
        const arma = async () => {
          await poe(0, 0);
          estadoDe(e).fase = "livre";
          estadoDe(e).prox = now() + 100000;
          await wait(40);
          cura();
          // o mago parado recua sozinho: a distância é posta na hora de conjurar
          e.teleport({ x: C.x, y: C.y, z: C.z - d });
          estadoDe(e).passoEm = now() + 100000;
          conjura(e, g, p);
        };
        const dur = (GOLPES[g].conjura || 24) + (g === "lancas" ? 90 : 60);
        await arma();
        // o muro só fere quem encosta nele: o boneco vai até onde ele nasceu
        let foi = false;
        const parado = await mede(dur, async (t) => {
          estadoDe(e).prox = now() + 100000;
          if (g === "muro" && !foi && t > 30) (foi = true), vai(0, -d + 3.5);
        });
        check(`${tipo} ${g}: fere quem fica na área`, parado.total > 0, parado.total.toFixed(1));
        check(`${tipo} ${g}: não mata de um golpe (couro, ${TETO} de vida)`, parado.maior < TETO, parado.maior.toFixed(1));
        magosTeste.esquece(e.id);
        await arma();
        let x = 0;
        let saiu = false;
        const fora = await mede(dur, async (t) => {
          estadoDe(e).prox = now() + 100000;
          if (g === "lancas") {
            // andando sempre, em roda: a lança cai onde o boneco estava
            if (t % 4 === 0) (x += 1 / 8), vai(8 * Math.sin(x), 8 * (1 - Math.cos(x)));
            return;
          }
          const solto = g === "estouro" || g === "sopro" ? t >= 3 : estadoDe(e).feito;
          if (saiu || !solto) return;
          saiu = true;
          // para trás do mago (tiros), para fora do alcance (sopro, já na conjuração) ou para longe do aro
          if (g === "leque" || g === "bola") vai(0, -d - 5);
          else if (g === "sopro") vai(0, 4);
          else if (g === "estouro") vai(0, 3);
          else if (g === "chao") vai(6, 0);
        });
        check(`${tipo} ${g}: erra quem sai`, fora.total === 0, fora.total.toFixed(1));
        magosTeste.esquece(e.id);
      }

      // luta solta: perto, no meio e longe, para cada golpe ter a sua distância
      const usados = new Set<Golpe>();
      let vezes = 0;
      let antes: Golpe | undefined;
      e.teleport({ x: C.x, y: C.y, z: C.z - 8 });
      estadoDe(e).prox = now();
      const solta = await mede(120 * S, async (t) => {
        const s = estadoDe(e);
        // sem o passo curto, para os golpes de perto terem vez
        s.passoEm = now() + 100000;
        if (s.golpe && s.golpe !== antes) usados.add(s.golpe), vezes++;
        antes = s.golpe;
        // o mago recua: o boneco fica a repor a distância do trecho
        if (t % 10 === 0) {
          const dz = [8, 3, 5, 3][Math.floor(t / 100) % 4];
          vai(e.location.x - C.x, e.location.z - C.z + dz);
        }
        if (living(p)) cura();
      });
      check(`${tipo}: usa todos na luta`, DO_MAGO[tipo].every((g) => usados.has(g)), [...usados].join(","));
      check(`${tipo}: fere na luta solta`, solta.total >= 30, `${solta.total.toFixed(1)} em 120 s, ${vezes} conjurações`);
      check(`${tipo}: o boneco chegou vivo ao fim`, living(p), vida().toFixed(1));
      tira(e);
      cura();
    }
    log("[simguardioes] fim");
    check("nenhum guardião sobrou", !dim.getEntities({ tags: [TAG_GUARDA], location: C, maxDistance: 80 }).some((e) => living(e)));
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simguardioes") void run();
});
