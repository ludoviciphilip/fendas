/** Foice (0.16.2): golpes, puxão, Foice Lançada e a Ceifadora do Inverno convertida. scriptevent fendas:simfoice */
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { capTeste } from "../boss/capitao";
import { castSelected } from "../classes/abilities";
import { VOO, aparencia, foiceTeste } from "../classes/foice";
import { canUse, engrave } from "../build/memory";
import { weaponKind } from "../build/scaling";
import { lastAct } from "../combat/anim";
import { tryDodge } from "../combat/combat";
import { FOICES, semFoice } from "../combat/foice_base";
import { PARA_A, arrasta } from "../combat/puxao";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { distXZ, health, log } from "../core/util";
import { apaga, vfx } from "../core/vfx";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const CEIFA = "fendas:ceifa_inverno";

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simfoice]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1900, 220, TEST_ZONE_Z + 500];
  const bonecos: Player[] = [];
  let parar = () => {};
  capTeste.pausa = true; // o Capitão aqui é só o chefe que não pode sair do lugar
  try {
    await withArea(dim, "simfoice", { x: X - 18, y: Y - 2, z: Z - 18 }, { x: X + 18, y: Y + 12, z: Z + 18 }, async () => {
      await wait(20);
      const pronto = () => [[-16, -16], [-16, 16], [16, -16], [16, 16], [0, 0]].every(([x, z]) => {
        try {
          return !!dim.getBlock({ x: X + x, y: Y - 1, z: Z + z });
        } catch {
          return false;
        }
      });
      for (let i = 0; i < 60 && !pronto(); i++) await wait(10);
      check("terreno carregado", pronto());
      for (let x = -16; x <= 16; x++) for (let z = -16; z <= 16; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");

      // o jogador fica em (0, -6) olhando para +z; os alvos são medidos a partir dele
      const casa = { x: X + 0.5, y: Y, z: Z - 5.5 };
      const novo = (nome: string) => {
        const s = spawnSimulatedPlayer({ dimension: dim, ...casa }, nome + (system.currentTick % 1000), GameMode.Survival);
        bonecos.push(s as unknown as Player);
        return s;
      };
      const s = novo("Ceifeiro");
      const p = s as unknown as Player;
      await wait(20);
      setClass(p, "guerreiro");
      const d = getData(p);
      const r = getRT(p);
      for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 20;
      const eq = p.getComponent("minecraft:equippable")!;
      const inv = p.getComponent("minecraft:inventory")!.container;
      const quantas = () => {
        let n = 0;
        for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === CEIFA) n += inv.getItem(i)!.amount;
        return n;
      };
      /** golpes que cada alvo levou */
      const levou = new Map<string, number>();
      const ouve = world.afterEvents.entityHurt.subscribe((ev) => void levou.set(ev.hurtEntity.id, (levou.get(ev.hurtEntity.id) ?? 0) + 1));
      // de noite nascem zumbis na plataforma e empurram o boneco
      const varre = system.runInterval(() => {
        for (const e of dim.getEntities({ families: ["monster"], location: casa, maxDistance: 60 })) if (!e.hasTag("fendas_teste")) e.remove();
      }, 4);
      parar = () => {
        system.clearRun(varre);
        world.afterEvents.entityHurt.unsubscribe(ouve);
      };
      const limpa = () => {
        for (const e of dim.getEntities({ tags: ["fendas_teste"], location: casa, maxDistance: 60 })) e.remove();
      };
      const muls = new Map<string, number>(); // lido ao nascer: depois de morto não dá mais para perguntar
      const mul = (e: Entity) => muls.get(e.id) ?? 1;
      const vida = (e: Entity) => (e.isValid ? (health(e)?.currentValue ?? 0) : 0);
      const parado = (e: Entity) => {
        e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
        e.addEffect("weakness", 4000, { amplifier: 10, showParticles: false });
      };
      const cria = (x: number, z: number, kind = "sentinela") => {
        const e = spawnMob(dim, kind, { x: casa.x + x, y: Y, z: casa.z + z }, { tag: "fendas_teste", ...(kind === "sentinela" ? { hpmul: 25 } : {}) })!; // aguenta o combo inteiro de quem tem 20 em tudo
        muls.set(e.id, Number(e.getDynamicProperty("fendas:hpmul") ?? 1));
        for (const k of ["head", "chest", "legs", "feet"]) e.runCommand(`replaceitem entity @s slot.armor.${k} 0 air`); // husk às vezes nasce de armadura, e o dano muda
        parado(e);
        return e;
      };
      const arma = () => {
        const it = new ItemStack(CEIFA, 1);
        engrave(it, "foice_lancada", "Foice Lançada");
        p.selectedSlotIndex = 0;
        eq.setEquipment(EquipmentSlot.Mainhand, it);
      };
      const zera = () => {
        r.cd.clear();
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0, comboStep: 0, correuEm: -9999, dodgeStartTick: -9999, carga: 0, fila: undefined, atual: undefined });
      };
      /** jogador em casa, alvos nos lugares pedidos e de frente para ele */
      const monta = async (onde: [number, number][], kind = "sentinela") => {
        limpa();
        p.addEffect("resistance", 4000, { amplifier: 4, showParticles: false });
        arma();
        p.teleport(casa);
        await wait(3);
        const L = onde.map(([x, z]) => cria(x, z, kind));
        await wait(8);
        s.lookAtLocation({ x: casa.x, y: Y + 1.5, z: casa.z + 8 });
        await wait(5);
        onde.forEach(([x, z], i) => L[i].teleport({ x: casa.x + x, y: Y, z: casa.z + z }, { facingLocation: casa }));
        await wait(1);
        levou.clear();
        zera();
        return L;
      };
      /** um clique e o que cada um perdeu, já na vida que o jogador sente */
      const golpe = async (L: Entity[], ticks = 24) => {
        const h0 = L.map(vida);
        s.attack();
        await wait(ticks);
        return L.map((e, i) => (h0[i] - vida(e)) * mul(e));
      };
      const fmt = (v: number[]) => v.map((x) => x.toFixed(1)).join("/");

      arma();
      check("a Ceifadora é uma foice", weaponKind(eq.getEquipment(EquipmentSlot.Mainhand)) === "scythe");

      // ---- combo inteiro ----
      {
        const [e] = await monta([[0, 2.8]]);
        let longe = 0; // puxado, o alvo não pode ganhar um soco de graça que jogue o jogador para trás
        const atos: string[] = [], danos: number[] = [], vezes: number[] = [];
        for (let i = 0; i < 3; i++) {
          health(e)!.resetToMaxValue();
          e.teleport({ x: casa.x, y: Y, z: casa.z + 2.8 }, { facingLocation: casa });
          await wait(1);
          levou.clear();
          Object.assign(r, { st: maxSt(d), exhaustedUntil: 0 });
          const [v] = await golpe([e], i === 2 ? 42 : 30); // o ritmo mais a parada do acerto: antes disso o clique fica na fila
          atos.push((lastAct.get(p.id) ?? "").replace("_hit", ""));
          danos.push(v);
          vezes.push(levou.get(e.id) ?? 0);
          longe = Math.max(longe, distXZ(p.location, casa));
        }
        check("puxão: não entrega o jogador ao soco do inimigo", longe < 0.6, `jogador saiu ${longe.toFixed(2)} do lugar`);
        check("combo: três golpes próprios, o último é o giro", atos.join() === "fc_c1,fc_c2,fc_fin", atos.join(" > "));
        check("combo: cada golpe acerta uma vez", vezes.every((n) => n === 1) && danos.every((v) => v > 1), `${vezes.join()}; dano ${fmt(danos)}`);
        check("combo: o final bate mais", danos[2] > danos[0] * 1.3, fmt(danos));
      }
      // ---- colado, sem zona morta, e o alcance ----
      {
        const L = await monta([[0, 0.8], [0.8, 0]]);
        const v = await golpe(L);
        check("colado (0,8): leva, de frente e de lado", v.every((x) => x > 1), fmt(v));
      }
      for (const [z, pega] of [[3.7, true], [5.3, false]] as [number, boolean][]) {
        const L = await monta([[0, z]]);
        const [v] = await golpe(L);
        check(`alcance: a ${z} ${pega ? "acerta" : "não acerta"}`, pega ? v > 1 : v === 0, v.toFixed(1));
      }
      // ---- vários alvos ----
      {
        const L = await monta([[0, 2.8], [1.7, 2.4], [-1.7, 2.4]]);
        const v = await golpe(L);
        check("o arco pega vários por inteiro: em grupo, cada um leva quase o mesmo", v.every((x) => x > 1) && v[1] > v[0] * 0.85 && v[2] > v[0] * 0.85, fmt(v));
        const soma = v.reduce((a, b) => a + b, 0);
        check("dano em grupo: três alvos rendem perto de três vezes um", soma > v[0] * 2.6, `${soma.toFixed(1)} contra ${v[0].toFixed(1)}`);
      }
      // ---- aparência de voo ----
      {
        const ids = [...FOICES.map((n) => `fendas:${n}`)];
        const tipos = ids.map((id) => aparencia(id));
        const nascem = tipos.every((t) => {
          const e = vfx(dim, t, { x: casa.x, y: Y + 6, z: casa.z }, { x: 0, y: 0, z: 1 });
          const ok = e?.typeId === `fendas:vfx_${t}`;
          apaga(e);
          return ok;
        });
        check("cada foice tem a própria aparência voando", new Set(tipos).size === ids.length && ids.length === 10 && nascem, tipos.join());
      }
      // ---- puxão ----
      {
        const L = await monta([[0, 3.5], [1.4, 3]]);
        const antes = L.map((e) => distXZ(e.location, p.location));
        await golpe(L, 26);
        const depois = L.map((e) => distXZ(e.location, p.location));
        check("puxão: os dois vêm na direção do jogador", depois.every((x, i) => x < antes[i] - 0.3 && x >= PARA_A - 0.15), `${fmt(antes)} > ${fmt(depois)}`);
      }
      {
        const [e] = await monta([[0, 5.7]]);
        const d0 = distXZ(e.location, p.location);
        const [v] = await golpe([e], 24);
        const d1 = distXZ(e.location, p.location);
        check("puxão: traz quem está além da lâmina, sem ferir", v === 0 && d1 < d0 - 0.9 && d1 > PARA_A, `${d0.toFixed(2)} > ${d1.toFixed(2)}, dano ${v.toFixed(1)}`);
      }
      {
        const [e] = await monta([[0, 1.25]]);
        let perto = 99;
        const t = system.runInterval(() => e.isValid && (perto = Math.min(perto, distXZ(e.location, p.location))), 1);
        await golpe([e], 26);
        system.clearRun(t);
        check("puxão: quem já está perto não entra no jogador", perto >= 1.1 && e.location.z > p.location.z, `mais perto ${perto.toFixed(2)}`);
      }
      {
        // o puxão sozinho, para medir o limite sem o resto do golpe
        const [e] = await monta([[0, 5]]);
        const trilha: string[] = [];
        let menor = 99;
        for (let i = 0; i < 6; i++) {
          arrasta(p, e, "fc_heavy", 1);
          for (let k = 0; k < 10; k++) {
            await wait(1);
            menor = Math.min(menor, distXZ(e.location, p.location));
            trilha.push(distXZ(e.location, p.location).toFixed(2));
          }
          trilha.push("|");
        }
        log("[simfoice] trilha do puxão", trilha.join(" "));
        // o menor valor, não o último: entre um puxão e outro o inimigo anda por conta própria
        check("puxão: repetido, para na ponta da lâmina e nunca passa", menor >= PARA_A - 0.15 && menor < PARA_A + 0.2 && e.location.z > p.location.z, menor.toFixed(2));
      }
      const fileira = (dz: number, y: number, tipo: string) => {
        for (let x = -3; x <= 3; x++) dim.getBlock({ x: X + x, y, z: Math.floor(casa.z) + dz })?.setType(tipo);
      };
      {
        fileira(2, Y, "minecraft:stone");
        fileira(2, Y + 1, "minecraft:stone");
        const [e] = await monta([[0, 3.5]]);
        const z0 = e.location.z;
        arrasta(p, e, "fc_heavy", 1);
        await wait(12);
        check("puxão: não arrasta através de parede", e.location.z >= Math.floor(casa.z) + 3 + 0.25, `de ${(z0 - casa.z).toFixed(2)} a ${(e.location.z - casa.z).toFixed(2)}`);
        fileira(2, Y, "minecraft:air");
        fileira(2, Y + 1, "minecraft:air");
      }
      {
        fileira(2, Y - 1, "minecraft:air");
        const [e] = await monta([[0, 3.5]]);
        arrasta(p, e, "fc_heavy", 1);
        await wait(20);
        check("puxão: não joga no buraco sem chão", e.location.y > Y - 0.5 && e.location.z >= Math.floor(casa.z) + 3 - 0.05, `z ${(e.location.z - casa.z).toFixed(2)}, y ${(e.location.y - Y).toFixed(2)}`);
        fileira(2, Y - 1, "minecraft:stone");
      }
      {
        const [e] = await monta([[0, 3]]);
        for (let i = 0; i < 2; i++) {
          Object.assign(r, { st: maxSt(d), exhaustedUntil: 0 });
          await golpe([e], 30);
          e.teleport({ x: casa.x, y: Y, z: casa.z + 3 }, { facingLocation: casa });
          await wait(1);
        }
        const x0 = e.location.x;
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0 });
        const [v] = await golpe([e], 42);
        check("o golpe final joga para o lado do corte (esquerda)", v > 1 && e.location.x > x0 + 0.5, `andou ${(e.location.x - x0).toFixed(2)}`);
      }
      {
        const [b] = await monta([[0, 3]], "capitao_bandido");
        const q = { ...b.location };
        const [v] = await golpe([b], 30);
        check("chefe: apanha e não sai do lugar", v > 0 && distXZ(b.location, q) < 0.25, `dano ${v.toFixed(1)}, andou ${distXZ(b.location, q).toFixed(2)}`);
      }

      // ---- Foice Lançada ----
      const solta = async () => {
        for (let i = 0; i < 120 && foiceTeste.voos.size; i++) await wait(1);
      };
      const lancar = () => {
        d.abilSel = { ...(d.abilSel ?? {}), arma: "foice_lancada" };
        zera();
        castSelected(p);
      };
      const voando = () => dim.getEntities({ type: "fendas:vfx_foice_voa_ceifa_inverno" }).length;
      {
        const L = await monta([[0, 6], [1.6, 6.5], [-1.6, 5.8]]);
        for (const e of L) health(e)!.resetToMaxValue();
        const h0 = L.map(vida);
        const n0 = quantas();
        const vez = foiceTeste.soltos.length;
        const batidas: string[] = [];
        const t0 = system.currentTick;
        const ve = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === L[0].id && batidas.push(`t${system.currentTick - t0}:${ev.damage.toFixed(2)}`)));
        let antesDela = vida(L[0]);
        const quedas: string[] = [];
        const olha = system.runInterval(() => {
          const v = vida(L[0]);
          if (v !== antesDela) quedas.push(`t${system.currentTick - t0}:${((antesDela - v) * mul(L[0])).toFixed(1)}`);
          antesDela = v;
        }, 1);
        lancar();
        check("lançada: sai da mão e o jogador fica desarmado", semFoice(p) && foiceTeste.voos.has(p.id) && lastAct.get(p.id) === "fc_lanca");
        await wait(VOO.preparo + 2);
        check("lançada: a foice voa", voando() === 1, String(voando()));
        check("lançada: o item continua na mão do inventário", eq.getEquipment(EquipmentSlot.Mainhand)?.typeId === CEIFA && quantas() === n0, `${n0} > ${quantas()}`);
        for (let i = 0; i < 40 && foiceTeste.voos.get(p.id)?.fase !== "giro"; i++) await wait(1);
        const onde = foiceTeste.voos.get(p.id);
        check("lançada: para no primeiro inimigo e gira", onde?.fase === "giro" && distXZ(onde.pos, L[0].location) < 2, onde ? `a ${distXZ(onde.pos, L[0].location).toFixed(1)} do alvo` : "sumiu");
        // desarmado: nem golpe nem técnica; esquivar continua
        const perto = cria(0, 1.5);
        await wait(2);
        const vp = vida(perto);
        s.attack();
        await wait(8);
        check("lançada: sem a foice não ataca", vida(perto) === vp);
        const act = lastAct.get(p.id);
        d.abilSel = { ...(d.abilSel ?? {}), arma: "ultima_nevasca" };
        castSelected(p);
        await wait(2);
        check("lançada: nem usa técnica", lastAct.get(p.id) === act && !r.cd.has("ultima_nevasca"), `${lastAct.get(p.id)}`);
        perto.remove();
        tryDodge(p);
        check("lançada: esquiva normal", lastAct.get(p.id) === "dodge", `${lastAct.get(p.id)}`);
        await solta();
        world.afterEvents.entityHurt.unsubscribe(ve);
        system.clearRun(olha);
        log("[simfoice] batidas", batidas.join(" "), "| vida perdida", quedas.join(" "));
        const foi = L.map((e, i) => (h0[i] - vida(e)) * mul(e));
        check("lançada: o giro fere em volta", foi.every((x) => x > 1), fmt(foi));
        check("lançada: as quatro batidas do giro (a da volta é leve e pode cair no meio segundo da última)", [VOO.batidas.length, VOO.batidas.length + 1].includes(levou.get(L[0].id) ?? 0), String(levou.get(L[0].id) ?? 0));
        check("lançada: volta para a mão", !semFoice(p) && foiceTeste.soltos.length > vez && foiceTeste.soltos[foiceTeste.soltos.length - 1] === "voltou" && voando() === 0 && quantas() === n0, foiceTeste.soltos.join());
        log("[simfoice] depois da volta, o jogador está a", distXZ(p.location, casa).toFixed(2), "de casa");
        for (const e of L) if (e.isValid) e.remove();
        p.teleport(casa); // a esquiva o tirou do lugar
        await wait(3);
        const x = cria(0, 2.5);
        s.lookAtLocation({ x: casa.x, y: Y + 1.5, z: casa.z + 8 });
        await wait(12);
        zera();
        const [v] = await golpe([x], 20);
        check("lançada: depois ataca de novo", v > 1, v.toFixed(1));
      }
      {
        // parede: a foice para antes dela, e volta para onde o jogador estiver
        for (let x = -4; x <= 4; x++) for (let y = 0; y < 4; y++) dim.getBlock({ x: X + x, y: Y + y, z: Math.floor(casa.z) + 5 })?.setType("minecraft:stone");
        await monta([]);
        lancar();
        for (let i = 0; i < 40 && foiceTeste.voos.get(p.id)?.fase !== "giro"; i++) await wait(1);
        const z = foiceTeste.voos.get(p.id)?.pos.z ?? 0;
        check("lançada: para na parede", z > casa.z + 3 && z < Math.floor(casa.z) + 5, `${(z - casa.z).toFixed(2)}`);
        p.teleport({ x: casa.x + 5, y: Y, z: casa.z - 4 });
        await solta();
        check("lançada: acha o jogador onde ele estiver", !semFoice(p) && foiceTeste.soltos[foiceTeste.soltos.length - 1] === "voltou", foiceTeste.soltos.join());
        for (let x = -4; x <= 4; x++) for (let y = 0; y < 4; y++) dim.getBlock({ x: X + x, y: Y + y, z: Math.floor(casa.z) + 5 })?.setType("minecraft:air");
      }
      {
        await monta([]);
        const n0 = quantas();
        lancar();
        await wait(VOO.preparo + 3);
        p.selectedSlotIndex = 1;
        await wait(3);
        check("trocar de item no meio solta tudo", !semFoice(p) && voando() === 0 && foiceTeste.soltos[foiceTeste.soltos.length - 1] === "trocou" && quantas() === n0, `${foiceTeste.soltos.join()}; itens ${n0} > ${quantas()}`);
        p.selectedSlotIndex = 0;
      }
      {
        await monta([]);
        const maximo = VOO.maximo;
        VOO.maximo = 10;
        lancar();
        await wait(16);
        VOO.maximo = maximo;
        check("tempo máximo solta tudo", !semFoice(p) && voando() === 0 && foiceTeste.soltos[foiceTeste.soltos.length - 1] === "tempo", foiceTeste.soltos.join());
      }
      // saída e morte com um segundo boneco
      for (const como of ["saiu", "morreu"] as const) {
        await monta([]);
        p.teleport({ x: casa.x + 8, y: Y, z: casa.z });
        const s2 = novo(como === "saiu" ? "Sai" : "Cai");
        const q = s2 as unknown as Player;
        await wait(20);
        setClass(q, "guerreiro");
        for (const k of Object.keys(getData(q).attr)) (getData(q).attr as Record<string, number>)[k] = 20;
        const it = new ItemStack(CEIFA, 1);
        engrave(it, "foice_lancada", "Foice Lançada");
        q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, it);
        getData(q).abilSel = { arma: "foice_lancada" };
        await wait(5);
        getRT(q).cd.clear();
        getRT(q).st = maxSt(getData(q));
        castSelected(q);
        await wait(VOO.preparo + 3);
        const voava = foiceTeste.voos.has(q.id);
        const id = q.id;
        if (como === "saiu") (s2 as unknown as { disconnect(): void }).disconnect();
        else q.kill();
        await wait(8);
        check(`${como === "saiu" ? "sair" : "morrer"} no meio solta tudo`, voava && !foiceTeste.voos.has(id) && voando() === 0, `${voava}; ${foiceTeste.soltos.join()}`);
        if (como === "morreu") {
          const c = q.getComponent("minecraft:inventory")!.container;
          let n = 0;
          for (let i = 0; i < c.size; i++) if (c.getItem(i)?.typeId === CEIFA) n++;
          check("morrer não perde nem copia a arma", n === 1 && !semFoice(q), String(n));
          (s2 as unknown as { disconnect(): void }).disconnect();
        }
      }

      // ---- Última Nevasca e a Cinza de alabarda ----
      {
        const L = await monta([[0, 3], [2.5, 0], [-2.5, 2]]);
        const h0 = L.map(vida);
        d.abilSel = { ...(d.abilSel ?? {}), arma: "ultima_nevasca" };
        zera();
        castSelected(p);
        await wait(45);
        const foi = L.map((e, i) => (h0[i] - vida(e)) * mul(e));
        check("Última Nevasca funciona na foice", lastAct.get(p.id) === "h_nevasca" && foi.every((x) => x > 1), `${fmt(foi)}; ${lastAct.get(p.id)}`);
      }
      {
        await monta([]);
        const it = new ItemStack(CEIFA, 1);
        engrave(it, "lua_cheia", "Lua Cheia");
        eq.setEquipment(EquipmentSlot.Mainhand, it);
        for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 20;
        const why = canUse(p, "lua_cheia").why;
        d.abilSel = { ...(d.abilSel ?? {}), arma: "lua_cheia" };
        zera();
        castSelected(p);
        await wait(3);
        check("Cinza de alabarda: fica indisponível, com aviso", why.includes("alabarda") && !r.cd.has("lua_cheia"), why);
        zera();
        d.abilSel = { ...(d.abilSel ?? {}), arma: "ultima_nevasca" };
        castSelected(p);
        await wait(3);
        check("Cinza de alabarda: a técnica própria continua saindo", r.cd.has("ultima_nevasca"));
        await wait(40);
      }
      limpa();
    });
  } catch (e) {
    fails++;
    log("ERRO [simfoice]", String(e), (e as Error).stack ?? "");
  }
  parar();
  capTeste.pausa = false;
  try {
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 60 })) e.remove();
  } catch {}
  for (const b of bonecos)
    try {
      if (b.isValid) (b as unknown as { disconnect(): void }).disconnect();
    } catch {}
  log(`===== SIM (foice) ${fails ? "FALHOU" : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simfoice") void run();
});
