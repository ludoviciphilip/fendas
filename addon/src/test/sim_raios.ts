/**
 * Parede na diagonal bloqueia: a função de core/raio.ts e cinco golpes/magias de verdade. scriptevent fendas:simraios
 * O maxDistance do jogo conta blocos atravessados, então o caso que o defeito deixava passar é a parede perto do fim do
 * alcance, em direção oblíqua. A consulta crua vai junto, para provar que a geometria do teste pega o defeito.
 */
import { BlockVolume, Entity, EquipmentSlot, ItemStack, Vector3, system } from "@minecraft/server";
import { migrate, semRequisito } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { lockTarget, tapado, toggleLock } from "../combat/lockon";
import { getRT, maxMp, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { raioBloco } from "../core/raio";
import { log } from "../core/util";
import { artefatoTeste } from "../magia/artefatos";
import { ITEM_DO_INSTRUMENTO, bardoTeste, tocar } from "../magia/bardo";
import { estaConjurando } from "../magia/conjuracao";
import { palco, wait } from "./sim_poderes_shadar";

const DIRECOES: [number, number, number][] = [
  [1, 0, 1],
  [-1, 0, -1],
  [1, 0, -1],
  [1, 1, 0],
  [0, 1, 1],
  [1, 1, 1],
  [-1, 1, -1],
  [2, 1, 3],
];
const ALCANCES = [5, 8, 12];

async function run() {
  await palco("raios", "herdeiro", 13700, async (T) => {
    const { check, p, dim, C } = T;
    const X = Math.floor(C.x), Y = C.y, Z = Math.floor(C.z);
    const limpaBlocos = () => dim.fillBlocks(new BlockVolume({ x: X - 16, y: Y, z: Z - 16 }, { x: X + 16, y: Y + 12, z: Z + 16 }), "minecraft:air");
    const pedra = (x: number, y: number, z: number) => dim.getBlock({ x, y, z })?.setType("minecraft:stone");

    // ======================= a função =======================
    const de = { x: C.x, y: Y + 1.5, z: C.z };
    /** parede atravessada na linha: blocos cujo centro fica entre `a` e `b` ao longo de `u`, a até 2,2 do raio */
    const parede = (u: Vector3, a: number, b: number) => {
      for (let x = -15; x <= 15; x++)
        for (let y = 0; y <= 12; y++)
          for (let z = -15; z <= 15; z++) {
            const q = { x: X + x + 0.5 - de.x, y: Y + y + 0.5 - de.y, z: Z + z + 0.5 - de.z };
            const ao = q.x * u.x + q.y * u.y + q.z * u.z;
            if (ao >= a && ao <= b && Math.hypot(q.x - u.x * ao, q.y - u.y * ao, q.z - u.z * ao) <= 2.2) pedra(X + x, Y + y, Z + z);
          }
    };
    let cruaLivre = 0;
    for (const [dx, dy, dz] of DIRECOES) {
      const n = Math.hypot(dx, dy, dz);
      const u = { x: dx / n, y: dy / n, z: dz / n };
      for (const max of ALCANCES) {
        const nome = `direção ${dx},${dy},${dz} alcance ${max}`;
        const fim = { x: de.x + u.x * max, y: de.y + u.y * max, z: de.z + u.z * max };
        limpaBlocos();
        await wait(2);
        check(`${nome}: sem parede, livre`, !raioBloco(dim, de, u, max) && !tapado(dim, de, fim));
        for (const onde of [2.5, max - 2]) {
          limpaBlocos();
          parede(u, onde - 1.2, onde + 0.8); // 2 de espessura: nem o canto da diagonal em 3D passa entre os blocos
          await wait(2);
          const h = raioBloco(dim, de, u, max);
          check(`${nome}: parede a ${onde} bloqueia`, !!h && h.dist <= max && tapado(dim, de, fim), h ? h.dist.toFixed(2) : "livre");
          if (!dim.getBlockFromRay(de, u, { maxDistance: max })) cruaLivre++;
        }
        limpaBlocos();
        parede(u, max + 1, max + 3);
        await wait(2);
        const alem = raioBloco(dim, de, u, max), longe = raioBloco(dim, de, u, max + 4);
        check(`${nome}: parede logo além não bloqueia`, !alem && !tapado(dim, de, fim) && !!longe, `${alem?.dist.toFixed(2) ?? "livre"} | com +4: ${longe?.dist.toFixed(2) ?? "NÃO ACHOU"}`);
      }
    }
    check("a consulta crua erra em algum caso (o teste pega o defeito)", cruaLivre > 0, `${cruaLivre} vezes disse livre com parede`);
    limpaBlocos();
    pedra(X + 3, Y + 1, Z + 3);
    await wait(2);
    const a = raioBloco(dim, de, { x: 1, y: 0, z: 1 }, 8), b = raioBloco(dim, de, { x: 7, y: 0, z: 7 }, 8);
    check("direção sem normalizar dá o mesmo", !!a && !!b && Math.abs(a.dist - b.dist) < 0.01, `${a?.dist.toFixed(2)} / ${b?.dist.toFixed(2)}`);
    check("direção nula não acha nada", !raioBloco(dim, de, { x: 0, y: 0, z: 0 }, 8));
    pedra(X, Y + 1, Z);
    await wait(2);
    const dentro = raioBloco(dim, de, { x: 1, y: 0, z: 1 }, 0.4);
    check("origem dentro de bloco conta como parede", !!dentro && dentro.block.location.x === X && dentro.block.location.z === Z, dentro ? `dist ${dentro.dist.toFixed(2)}` : "livre");
    limpaBlocos();
    await wait(5);

    // ======================= golpes e magias de verdade =======================
    semRequisito.add(p.id);
    migrate(p);
    const eq = p.getComponent("minecraft:equippable")!;
    const segura = (mao: string, outra?: string) => {
      eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(mao, 1));
      eq.setEquipment(EquipmentSlot.Offhand, outra ? new ItemStack(outra, 1) : undefined);
    };
    /** diagonal de dois blocos de espessura encostada no alvo em (k, k) */
    const muro = (k: number, tipo: string) => {
      for (let x = -2; x <= k + 4; x++)
        for (const s of [2 * k - 2, 2 * k - 1]) if (Math.abs(x - (s - x)) <= 7) for (let y = 0; y <= 3; y++) dim.getBlock({ x: X + x, y: Y + y, z: Z + s - x })?.setType(tipo);
    };
    const cenas: { nome: string; k: number; arma: () => void; usa: () => Promise<void> }[] = [
      {
        nome: "corpo a corpo (espadona)",
        k: 3,
        arma: () => segura("fendas:espadona_ferro"),
        usa: async () => {
          T.s.attack();
          await wait(40);
        },
      },
      {
        nome: "técnica de arma (Soco a Vapor)",
        k: 4,
        arma: () => {
          segura("fendas:luvas_pistao");
          const d = getData(p);
          d.abilSel = { ...(d.abilSel ?? {}), arma: "soco_vapor" };
        },
        usa: async () => {
          castSelected(p);
          await wait(50);
        },
      },
      {
        nome: "canção do bardo (harpa)",
        k: 5,
        arma: () => {
          segura(ITEM_DO_INSTRUMENTO.harpa);
          bardoTeste.compasso.clear();
        },
        usa: async () => {
          tocar(p, false);
          await wait(30);
        },
      },
      {
        nome: "magia de fogo (Labareda)",
        k: 4,
        arma: () => {
          segura("fendas:cajado_erudito");
          const d = getData(p);
          d.equip = ["labareda"];
          d.abilSel = { ...(d.abilSel ?? {}), cajado: "labareda" };
          d.bonus.men = 40;
          getRT(p).mp = maxMp(d);
        },
        usa: async () => {
          castSelected(p);
          await wait(2);
          for (let i = 0; i < 100 && estaConjurando(p); i++) await wait(1);
          await wait(30);
        },
      },
      {
        nome: "artefato de fogo (tiro)",
        k: 5,
        arma: () => {
          segura("fendas:cajado_aprendiz", "fendas:artefato_fogo");
          artefatoTeste.livre.delete(p.id);
          artefatoTeste.descanso.delete(p.id);
        },
        usa: async () => {
          artefatoTeste.ataca(p, false);
          await wait(40);
        },
      },
    ];
    for (const c of cenas) {
      T.limpa();
      limpaBlocos();
      await T.poe(T.eu, 0, 0);
      const e: Entity = await T.alvo(c.k, c.k);
      const tenta = async () => {
        await wait(50);
        await T.poe(T.eu, 0, 0);
        e.teleport(T.em(c.k, c.k), { keepVelocity: false });
        if (lockTarget(p)) toggleLock(p);
        c.arma();
        await T.olha(e);
        await wait(8);
        const r = getRT(p);
        r.cd.clear();
        Object.assign(r, { st: maxSt(getData(p)), mp: maxMp(getData(p)), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0 });
        const h = T.vida(e);
        await c.usa();
        return h - T.vida(e);
      };
      muro(c.k, "minecraft:stone");
      const com = await tenta();
      check(`${c.nome}: alvo atrás da parede na diagonal não apanha`, e.isValid && com === 0, `perdeu ${com.toFixed(1)}`);
      muro(c.k, "minecraft:air");
      const sem = await tenta();
      check(`${c.nome}: sem parede o mesmo alvo apanha`, sem > 0, `perdeu ${sem.toFixed(1)}`);
    }
    semRequisito.delete(p.id);
    limpaBlocos();
    log("[simraios] fim", system.currentTick);
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simraios") void run();
});
