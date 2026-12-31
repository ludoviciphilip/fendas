/** Luta da Clériga Corrompida: cada golpe acerta parado e erra pela saída certa; o ritual protege, cura e se parte. scriptevent fendas:simcleriga (inteira), ou simclerigagolpes e simclerigaritual */
import { BlockVolume, Entity, EntityTypes, GameMode, Player, system, world } from "@minecraft/server";
import { LookDuration, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { DANO, Golpe, LEQUE, MAX_EFEITOS, PRISAO, REQUIEM, RITUAL, SELO, cleTeste, comeca, numSelos, ritual } from "../boss/cleriga";
import { getMarks } from "../combat/combat";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getRT, setClass } from "../combat/state";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const PASSO = 0.216; // andar, em blocos por tick
/** "golpes" e "ritual" são as duas metades, para rodar ao mesmo tempo em servidores separados; sem nada, a luta inteira */
async function run(parte?: "golpes" | "ritual") {
  const nome = "cleriga" + (parte ? ` ${parte}` : "");
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", `[sim${nome}]`, n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1700, 220, TEST_ZONE_Z + 500];
  const C = { x: X + 0.5, y: Y, z: Z + 0.5 };
  const sims: Player[] = [];
  const F = cleTeste.feitos;
  const conta = (s: string) => F.filter((x) => x === s).length;
  const caixa = (x1: number, y1: number, z1: number, x2: number, y2: number, z2: number, b: string) =>
    dim.fillBlocks(new BlockVolume({ x: X + x1, y: Y + y1, z: Z + z1 }, { x: X + x2, y: Y + y2, z: Z + z2 }), b);
  let parar = () => {};
  try {
    if (!EntityTypes.get(SELO)) check(`a entidade ${SELO} existe no pacote`, false, "sem ela não há ritual: falta o arquivo da entidade (equipe das animações); os testes do ritual vão falhar");
    await withArea(dim, "simcleriga", { x: X - 24, y: Y - 2, z: Z - 24 }, { x: X + 24, y: Y + 12, z: Z + 24 }, async () => {
      await wait(20);
      caixa(-20, 0, -20, 20, 10, 20, "minecraft:air");
      caixa(-20, -1, -20, 20, -1, 20, "minecraft:stone");
      const novo = (nome: string, dz: number) => {
        const p = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z + 0.5 + dz }, nome + (system.currentTick % 1000), GameMode.Survival) as unknown as Player;
        sims.push(p);
        return p;
      };
      const p = novo("Exorcista", -10);
      await wait(20);
      setClass(p, "guerreiro");
      const r = getRT(p);
      p.addEffect("resistance", 20000, { amplifier: 3, showParticles: false });
      const cura = () => health(p)?.resetToMaxValue();
      cleTeste.pausa = cleTeste.semPulso = true;
      const fixa = (o: typeof cleTeste.fixo = {}) => (cleTeste.fixo = { emenda: false, revolta: false, surge: "nada", ...o });
      fixa();
      F.length = 0;
      // de noite nascem monstros na plataforma; e urso-polar, que não é "monster", já empurrou o boneco para fora dela
      const varre = system.runInterval(() => {
        // duas buscas: os inimigos do mod são "monster" e não "mob"; os bichos do Minecraft, o contrário
        for (const familia of ["monster", "mob"])
          for (const m of dim.getEntities({ families: [familia], excludeTypes: ["minecraft:player"], location: C, maxDistance: 45 }))
            if ((familia === "monster" || m.typeId.startsWith("minecraft:")) && !m.hasTag("fendas_teste") && !m.hasTag("fendas_boss_add")) m.remove();
      }, 2);
      const e = spawnMob(dim, "cleriga_corrompida", C, { tag: "fendas_teste" })!;
      // diário: se ela ficar sem ninguém, ou se algo de fora mexer na luta, o log diz o quê
      let fora = false;
      const onde = (x: { x: number; y: number; z: number }) => `${(x.x - X).toFixed(1)} ${(x.y - Y).toFixed(1)} ${(x.z - Z).toFixed(1)}`;
      const nota = (...x: unknown[]) => log("[simcleriga] DIÁRIO", system.currentTick, ...x);
      const vigia = system.runInterval(() => {
        const ok = p.isValid && living(p) && p.dimension.id === e.dimension?.id && Math.hypot(p.location.x - C.x, p.location.z - C.z) <= 28;
        if (ok !== fora) return;
        fora = !ok;
        nota(ok ? "o boneco voltou" : "SEM O BONECO", p.isValid ? `vida ${health(p)?.currentValue} em ${onde(p.location)} modo ${p.getGameMode()}` : "inválido");
      }, 1);
      const quem = (x?: { typeId: string }) => x?.typeId ?? "ninguém";
      const feriu_ = world.afterEvents.entityHurt.subscribe((ev) => {
        const autor = ev.damageSource.damagingEntity;
        if (ev.hurtEntity.id === p.id && autor?.id !== e.id) nota("boneco levou", ev.damage.toFixed(1), ev.damageSource.cause, "de", quem(autor), "por", quem(ev.damageSource.damagingProjectile));
        if (ev.hurtEntity.id === e.id && autor?.id !== p.id) nota("ela levou", ev.damage.toFixed(1), ev.damageSource.cause, "de", quem(autor), "por", quem(ev.damageSource.damagingProjectile));
      });
      const morreu_ = world.afterEvents.entityDie.subscribe((ev) => {
        if (ev.deadEntity.id === p.id) nota("BONECO MORREU", ev.damageSource.cause, "de", quem(ev.damageSource.damagingEntity));
      });
      parar = () => {
        system.clearRun(varre);
        system.clearRun(vigia);
        world.afterEvents.entityHurt.unsubscribe(feriu_);
        world.afterEvents.entityDie.unsubscribe(morreu_);
      };
      e.addTag("fendas_boss_arena");
      await wait(45);
      let L = cleTeste.lutas.get(e.id)!;
      check("a luta começa e se apresenta", !!L && F.includes("fase1"), F.join(","));
      const h = () => health(e)!;
      const frac = () => h().currentValue / h().effectiveMax;
      const vida = (f: number) => h().setCurrentValue(h().effectiveMax * f);
      const selos = () => dim.getEntities({ type: SELO, location: C, maxDistance: 40 }).filter(living);
      let trocas = 0;
      /** os empurrões jogam o boneco para fora da plataforma aberta, e longe dela a luta recomeça: aqui ele não sai do salão, como na cripta */
      const segura = () => {
        if (distXZ(p.location, C) > 9 || p.location.y < Y - 1.5) p.teleport({ x: X + 0.5, y: Y, z: Z - 4.5 });
      };
      const poe = async (d: number) => {
        await wait(12);
        // a luta não pode recomeçar no meio: quem estivesse jogando veria a vida dela voltar cheia
        const atual = cleTeste.lutas.get(e.id);
        if (atual !== L) {
          trocas++;
          console.warn(`[Fendas] simcleriga: a luta foi trocada no tick ${system.currentTick}; visto ${L.vistoEm}, nova ${atual ? "sim, visto " + atual.vistoEm : "não"}; vida ${h().currentValue}; jogador ${living(p)} a ${distXZ(p.location, e.location).toFixed(1)}; ${F.slice(-6).join(",")}`);
          if (atual) L = atual;
        }
        e.teleport(C);
        L.casa = { ...C };
        p.teleport({ x: X + 0.5, y: Y, z: Z + 0.5 - d });
        r.dodgeUntil = 0;
        getMarks(e).stunUntil = 0;
        cura();
        await wait(3);
        F.length = 0;
        cleTeste.tempos.length = 0;
      };
      const espera = async () => {
        for (let i = 0; i < 80 && system.currentTick < L.livreEm; i++) (await wait(3), cura());
        await wait(20); // projéteis
      };
      const esquivaSempre = () => system.runInterval(() => void (r.dodgeUntil = system.currentTick + 5), 1);
      /** anda em círculo em volta dela, na velocidade de caminhada */
      const anda = () => {
        let a = Math.atan2(p.location.z - C.z, p.location.x - C.x);
        const d = distXZ(p.location, C);
        return system.runInterval(() => {
          a += PASSO / d;
          p.teleport({ x: C.x + Math.cos(a) * d, y: Y, z: C.z + Math.sin(a) * d });
        }, 1);
      };
      const usa = async (g: Golpe, d: number, saida?: () => number) => {
        await poe(d);
        const id = saida?.();
        comeca(e, L, g, p);
        await espera();
        if (id !== undefined) system.clearRun(id);
        r.dodgeUntil = 0;
        return conta("acerto:" + g);
      };

      const acertos = (s: string) => conta("acerto:" + s);
      const quando = (s: string, t0: number) => cleTeste.tempos.filter((x) => x[0] === s).map((x) => x[1] - t0);

      if (parte !== "ritual") {
      // ---- parado apanha; esquivando, não; andando, não (os que se evitam andando) ----
      const casos: [Golpe, number, boolean][] = [["lancas", 8, false], ["espinhos", 6, false], ["varre", 2.5, false], ["chuva", 7, true], ["correntes", 7, true], ["dupla", 8, true], ["requiem", 6, false]];
      for (const [g, d, andando] of casos) {
        const parado = await usa(g, d);
        check(`${g}: acerta quem fica parado`, parado > 0, F.slice(0, 12).join(","));
        const esq = await usa(g, d, esquivaSempre);
        check(`${g}: esquivar evita`, esq === 0, F.slice(0, 12).join(","));
        if (andando) {
          const n = await usa(g, d, anda);
          check(`${g}: andar de lado evita`, n === 0, `${n} acertos; ${F.slice(0, 12).join(",")}`);
        }
      }
      check("dano dentro da faixa (leve 8, forte 12, máximo 14)", Math.max(...Object.values(DANO)) <= 14 && DANO.lanca === 8);
      for (const [nome, dz] of [["recuar", -6], ["passar para as costas", 2.5]] as const) {
        await poe(2.5);
        comeca(e, L, "varre", p);
        await wait(8); // a direção já travou
        p.teleport({ x: X + 0.5, y: Y, z: Z + 0.5 + dz });
        await espera();
        check(`varre: ${nome} evita`, conta("acerto:varre") === 0, F.join(","));
      }
      await poe(7);
      comeca(e, L, "correntes", p);
      let preso = 0;
      for (let i = 0; i < 50; i++) (await wait(1), (preso = Math.max(preso, p.getEffect("slowness")?.duration ?? 0)));
      check("correntes: prendem por no máximo 1 s", preso > 0 && preso <= PRISAO, `${preso} ticks`);
      await espera();

      // ---- fases 1 e 2: cada variação, parado apanha e com a saída certa não ----
      /** anda em volta dela e troca de lado a cada "agora" */
      const vaiVolta = () => {
        let a = Math.atan2(p.location.z - C.z, p.location.x - C.x);
        const d = distXZ(p.location, C);
        let lado = 1;
        let vistos = 0;
        return system.runInterval(() => {
          if (conta("agora") > vistos) (vistos = conta("agora")), (lado = -lado);
          a += (lado * PASSO) / d;
          p.teleport({ x: C.x + Math.cos(a) * d, y: Y, z: C.z + Math.sin(a) * d });
        }, 1);
      };
      for (const segura of [1, 2]) {
        fixa({ segura });
        await poe(8);
        let t0 = system.currentTick;
        comeca(e, L, "lancas", p);
        await espera();
        const soltas = quando("solta:lancas", t0);
        const estalos = quando("agora", t0);
        const passos = soltas.slice(1).map((t, i) => t - soltas[i]);
        check(`lanças (segura a ${segura + 1}ª): ritmo irregular, nunca menos de 13 ticks`, soltas.length === 3 && Math.min(...passos) >= 13 && Math.abs(passos[0] - passos[1]) >= 8, soltas.join(" "));
        check("lanças: estalo 5 ticks antes de cada uma", estalos.length === 3 && soltas.every((t, i) => Math.abs(t - estalos[i] - 5) <= 1), `${estalos.join(" ")} > ${soltas.join(" ")}`);
        await usa("lancas", 8, anda);
        const n = acertos("lancas");
        check("lanças: andar sempre para o mesmo lado apanha em parte delas", n >= 1 && n < 3, `${n} acertos`);
        await usa("lancas", 8, vaiVolta);
        check("lanças: mudar de rumo no estalo escapa", acertos("lancas") === 0, `${acertos("lancas")} acertos; ${F.join(",")}`);
      }
      fixa();

      // leque: o vão entre as linhas é seguro, as três linhas ferem
      for (const [graus, fere] of [[LEQUE / 2, false], [-LEQUE / 2, false], [LEQUE, true], [-LEQUE, true]] as const) {
        await poe(6);
        comeca(e, L, "espinhos", p);
        await wait(20); // a direção já travou
        const a = (graus * Math.PI) / 180;
        p.teleport({ x: C.x + Math.sin(a) * 6, y: Y, z: C.z - Math.cos(a) * 6 });
        await espera();
        check(`espinhos em leque: a ${graus} graus ${fere ? "a linha do lado fere" : "o vão é seguro"}`, acertos("espinhos") === (fere ? 1 : 0), F.join(","));
      }

      // varrida que volta
      fixa({ revolta: true });
      const volta_ = async (depois?: () => void, quandoMexe = 18) => {
        await poe(2.5);
        const t0 = system.currentTick;
        comeca(e, L, "varre", p);
        await wait(quandoMexe);
        p.clearVelocity(); // o empurrão do primeiro não tira o parado do alcance
        p.teleport({ x: X + 0.5, y: Y, z: Z - 2 });
        depois?.();
        await espera();
        return quando("solta:varre", t0);
      };
      const soltasV = await volta_();
      check("varre que volta: quem fica colado apanha duas vezes", acertos("varre") === 2, F.join(","));
      check("varre que volta: o segundo tempo é outro", soltasV.length === 2 && Math.abs(soltasV[0] - 13) <= 1 && Math.abs(soltasV[1] - 29) <= 1, soltasV.join(" "));
      await volta_(() => p.teleport({ x: X + 0.5, y: Y, z: Z - 5.5 }));
      check("varre que volta: recuar depois do primeiro evita o segundo", acertos("varre") === 1, F.join(","));
      await volta_(() => p.teleport({ x: X + 0.5, y: Y, z: Z + 3 }), 25);
      check("varre que volta: passar para as costas depois de travada evita", acertos("varre") === 1, F.join(","));
      await usa("varre", 2.5, esquivaSempre);
      check("varre que volta: esquivar evita os dois", acertos("varre") === 0, F.join(","));
      fixa();

      // véu: às vezes chega atacando
      const veu = async (surge: "nada" | "varre" | "lanca", saida?: "recua" | "esquiva" | "lado") => {
        fixa({ surge });
        await poe(2);
        comeca(e, L, "some", p);
        for (let i = 0; i < 40 && !conta("surgiu"); i++) await wait(1);
        let id: number | undefined;
        if (saida === "recua") {
          await wait(8);
          const dx = p.location.x - e.location.x;
          const dz = p.location.z - e.location.z;
          const l = Math.hypot(dx, dz) || 1;
          p.teleport({ x: e.location.x + (dx / l) * 6, y: Y, z: e.location.z + (dz / l) * 6 });
        }
        if (saida === "esquiva") id = esquivaSempre();
        if (saida === "lado") {
          let a = Math.atan2(p.location.z - e.location.z, p.location.x - e.location.x);
          const d = distXZ(p.location, e.location);
          id = system.runInterval(() => p.teleport({ x: e.location.x + Math.cos((a += PASSO / d)) * d, y: Y, z: e.location.z + Math.sin(a) * d }), 1);
        }
        await espera();
        if (id !== undefined) system.clearRun(id);
        r.dodgeUntil = 0;
        return acertos("varre") + acertos("lancas");
      };
      check("véu sem ataque: não fere", (await veu("nada")) === 0 && !conta("solta:varre") && !conta("solta:lancas"), F.join(","));
      check("véu com varrida: acerta quem fica parado", (await veu("varre")) > 0, F.join(","));
      check("véu com varrida: recuar evita", (await veu("varre", "recua")) === 0 && conta("solta:varre") === 1, F.join(","));
      check("véu com varrida: esquivar evita", (await veu("varre", "esquiva")) === 0, F.join(","));
      check("véu com lança: acerta quem fica parado", (await veu("lanca")) > 0, F.join(","));
      check("véu com lança: andar de lado evita", (await veu("lanca", "lado")) === 0 && conta("solta:lancas") === 1, F.join(","));
      check("véu com lança: esquivar evita", (await veu("lanca", "esquiva")) === 0, F.join(","));
      fixa();

      // réquiem: pular e sair do alcance
      const pula = () => system.runInterval(() => p.teleport({ x: X + 0.5, y: Y + 1.3, z: Z - 5.5 }), 1);
      const volta6 = () => system.runTimeout(() => (p.clearVelocity(), p.teleport({ x: X + 0.5, y: Y, z: Z - 5.5 })), 41);
      await poe(6);
      comeca(e, L, "requiem", p);
      volta6();
      await espera();
      check("réquiem: dois anéis ferem quem fica parado", acertos("requiem") === 2, F.join(","));
      await usa("requiem", 6, pula);
      check("réquiem: pular evita", acertos("requiem") === 0, F.join(","));
      await usa("requiem", REQUIEM.raio + 2);
      check("réquiem: além do alcance não fere", acertos("requiem") === 0, F.join(","));

      // emenda
      fixa({ emenda: true });
      await poe(2.5);
      let t0 = system.currentTick;
      comeca(e, L, "varre", p);
      await espera();
      await espera();
      const emendadas = F.filter((x) => x.startsWith("usa:")).length;
      check("emenda: dois golpes e uma só brecha", conta("emenda") === 1 && emendadas === 2 && conta("brecha") === 1, F.join(","));
      const segundo = quando("emenda", t0)[0];
      const golpe2 = cleTeste.tempos.find((x) => x[0].startsWith("solta:") && x[1] - t0 > segundo);
      check("emenda: o segundo golpe tem o seu aviso (13 ticks ou mais)", !!golpe2 && golpe2[1] - t0 - segundo >= 12, `${golpe2 ? golpe2[1] - t0 - segundo : "nada"}`);
      await usa("varre", 2.5, esquivaSempre);
      check("emenda: esquivar evita os dois", !acertos("varre") && !acertos("espinhos") && !acertos("lancas"), F.join(","));

      // correntes da fase 2: o golpe seguinte só chega depois de solto
      await poe(7);
      comeca(e, L, "correntes", p);
      await espera();
      check("correntes na fase 1: não emendam", acertos("correntes") === 1 && !conta("emenda"), F.join(","));
      L.fase = 1;
      for (const sai of [false, true]) {
        await poe(7);
        t0 = system.currentTick;
        comeca(e, L, "correntes", p);
        for (let i = 0; i < 40 && !conta("acerto:correntes"); i++) await wait(1);
        const preso_ = system.currentTick - t0;
        await wait(PRISAO);
        const id = sai ? esquivaSempre() : undefined;
        await espera();
        await espera();
        if (id !== undefined) system.clearRun(id);
        r.dodgeUntil = 0;
        const depois = cleTeste.tempos.find((x) => x[0].startsWith("solta:") && x[1] - t0 > preso_);
        const folga = depois ? depois[1] - t0 - preso_ : -1;
        const feriu = acertos("lancas") + acertos("espinhos") + acertos("varre");
        check(`correntes na fase 2 (${sai ? "esquivando depois de solto" : "parado"}): emendam com tempo de esquivar`, conta("emenda") === 1 && folga >= PRISAO + 12 && (sai ? feriu === 0 : feriu > 0), `folga ${folga}, ${feriu} acertos; ${F.join(",")}`);
      }

      L.fase = 0;
      fixa();

      // ---- parede ----
      caixa(-4, 0, -3, 4, 4, -3, "minecraft:stone");
      for (const g of ["lancas", "espinhos", "correntes"] as Golpe[]) {
        await poe(6);
        comeca(e, L, g, p);
        await espera();
        check(`${g}: não atravessa parede`, conta("acerto:" + g) === 0, F.join(","));
      }
      caixa(-4, 0, -3, 4, 4, -3, "minecraft:air");

      // ---- some e surge: chão de verdade, nunca dentro de parede, sempre com brecha ----
      for (const [x, z] of [[4, 4], [-4, 4], [4, -4], [-4, -4], [0, 5], [5, 0], [-5, 0]]) caixa(x - 1, 0, z - 1, x + 1, 3, z + 1, "minecraft:stone");
      let bons = 0;
      let recarga = 1e9;
      const ruins: string[] = [];
      await poe(2);
      for (let i = 0; i < 8; i++) {
        F.length = 0;
        const de = { ...e.location };
        comeca(e, L, "some", p);
        recarga = Math.min(recarga, (L.recarga.some ?? 0) - system.currentTick);
        for (let k = 0; k < 40 && !conta("brecha"); k++) (await wait(2), cura());
        const q = e.location;
        const livreAqui = [0, 1, 2].every((k) => dim.getBlock({ x: q.x, y: q.y + 0.1 + k, z: q.z })?.isAir);
        const piso = !dim.getBlock({ x: q.x, y: q.y - 0.5, z: q.z })?.isAir;
        if (livreAqui && piso && distXZ(q, C) <= 11 && distXZ(q, de) > 1 && L.aberto) bons++;
        else ruins.push(`(${(q.x - X).toFixed(1)}, ${(q.y - Y).toFixed(1)}, ${(q.z - Z).toFixed(1)}) livre ${livreAqui} piso ${piso} aberta ${L.aberto}`);
        await espera();
      }
      check("some: surge sempre em lugar válido, dentro do salão e aberta", bons === 8, ruins.join(" | "));
      // quem caiu num buraco não a leva junto
      caixa(-1, -21, -1, 1, -21, 1, "minecraft:stone");
      F.length = 0;
      p.teleport({ x: X + 0.5, y: Y - 20, z: Z + 0.5 });
      await wait(5);
      comeca(e, L, "some", p);
      for (let k = 0; k < 40 && !conta("brecha"); k++) (await wait(2), cura());
      check("some: não vai atrás de quem caiu", p.location.y < Y - 15 && Math.abs(e.location.y - Y) < 1.5, `ela ${(e.location.y - Y).toFixed(1)}, boneco ${(p.location.y - Y).toFixed(1)}`);
      caixa(-1, -21, -1, 1, -21, 1, "minecraft:air");
      await poe(2);
      await espera();
      check("some: no mínimo 12 s entre dois", recarga >= 240, `${recarga} ticks`);
      // o salão é de 25 x 25: com alguém a 10 do centro ela chega além de 9, e nunca passa de 11
      const marcada = e.hasTag("fendas_boss_arena");
      e.addTag("fendas_boss_arena");
      let longe = 0;
      await poe(10);
      for (let i = 0; i < 20; i++) {
        p.teleport({ x: X + 0.5, y: Y, z: Z - 9.5 });
        F.length = 0;
        comeca(e, L, "some", p);
        for (let k = 0; k < 40 && !conta("brecha"); k++) (await wait(2), cura());
        longe = Math.max(longe, distXZ(e.location, C));
        await espera();
      }
      if (!marcada) e.removeTag("fendas_boss_arena");
      check("some: usa o salão de 25 x 25 sem encostar na parede", longe > 9 && longe <= 11.2, `mais longe do centro ${longe.toFixed(1)}`);
      caixa(-6, 0, -6, 6, 3, 6, "minecraft:air");

      // ---- postura quebrada cancela ----
      await poe(2.5);
      comeca(e, L, "varre", p);
      await wait(4);
      getMarks(e).stunUntil = system.currentTick + 40;
      await wait(32);
      check("postura quebrada cancela o golpe", conta("acerto:varre") === 0, F.join(","));
      getMarks(e).stunUntil = 0;

      if (parte === "golpes") {
        check(`efeitos dentro do teto de ${MAX_EFEITOS}, sem aviso de fora`, cleTeste.maxVivos > 0 && cleTeste.maxVivos <= MAX_EFEITOS && !cleTeste.arte?.negados.aviso, `${cleTeste.maxVivos}`);
        check("os feitiços desenham efeito e aviso (cl_)", ["cl_clarao", "cl_linha", "cl_impacto"].every((q) => cleTeste.arte?.postos.includes(q)), [...new Set(cleTeste.arte?.postos)].join(" "));
        check("a luta nunca recomeça com alguém de pé", trocas === 0, `${trocas} vezes`);
        return;
      }
      }

      // ---- a fase 3 mantém os tempos de sempre; nas outras a brecha pesa menos ----
      const mede = async (g: Golpe, fase: number) => {
        L.fase = fase;
        fixa();
        await poe(g === "varre" || g === "some" ? 2.5 : 7);
        const ini = system.currentTick;
        comeca(e, L, g, p);
        const livre = L.livreEm; // ainda provisório nos golpes com véu
        for (let i = 0; i < 70 && !conta("fecha"); i++) (await wait(3), cura());
        const abre = quando("brecha", ini)[0];
        const fim = quando("fecha", ini)[0];
        const total = L.livreEm - ini;
        const soltas = cleTeste.tempos.filter((x) => x[0].startsWith("solta:")).map((x) => x[1] - ini);
        await espera();
        return { soltas, abre, fim, folga: total - fim, peso: (fim - abre) / total, livre };
      };
      const HOJE: [Golpe, number[], number, number][] = [["lancas", [13, 31, 49], 54, 84], ["espinhos", [26], 48, 88], ["varre", [13], 21, 51], ["some", [], 31, 61], ["correntes", [15], 23, 53], ["dupla", [15, 23], 30, 70]];
      const perto_ = (a: number, b: number) => Math.abs(a - b) <= 1;
      for (const [g, soltas, abre, fim] of HOJE) {
        const m = await mede(g, 2);
        const lista = g === "espinhos" ? m.soltas.slice(0, 1) : m.soltas;
        check(`fase 3, ${g}: tempos de hoje`, lista.length === soltas.length && soltas.every((t, i) => perto_(lista[i], t)) && perto_(m.abre, abre) && perto_(m.fim, fim) && perto_(m.folga, 8), `soltas ${m.soltas.join(" ")}, brecha ${m.abre} a ${m.fim}, pausa ${m.folga}`);
        if (g === "dupla") continue;
        const n = await mede(g, 0);
        check(`${g}: a brecha pesa menos nas fases 1 e 2, sem sumir`, n.peso > 0.1 && n.peso < m.peso - 0.03, `${(m.peso * 100).toFixed(0)}% > ${(n.peso * 100).toFixed(0)}%`);
      }
      L.fase = 0;
      fixa();

      /** 40 s de luta solta: fração do tempo com ela aberta */
      const solta_ = async (vidaEm?: number) => {
        await poe(5);
        L.recarga = {};
        cleTeste.fixo = {};
        cleTeste.pausa = false;
        let aberta = 0;
        for (let i = 0; i < 800; i++) (await wait(1), L.aberto && aberta++, i % 3 || cura(), segura(), vidaEm && vida(vidaEm));
        cleTeste.pausa = true;
        await espera();
        await espera();
        fixa();
        return aberta / 800;
      };
      const brechas1 = await solta_();
      check("luta solta na fase 1: há brecha, e pouca", brechas1 > 0.05 && brechas1 < 0.34, `${(brechas1 * 100).toFixed(0)}% do tempo`);

      const tira = async () => {
        if (L.rit) L.rit.curaEm = system.currentTick + 40; // a cura no mesmo tick estragaria a medida
        const h0 = h().currentValue;
        dealDamage(e, 40, p, "magic", "arcano");
        await wait(1);
        const v = h0 - h().currentValue;
        h().setCurrentValue(h0);
        await wait(14);
        return v;
      };
      await poe(10);
      const normal = await tira();

      // ---- fase 2: o ritual ----
      await poe(6);
      vida(0.55);
      await wait(70);
      let lista = selos();
      check("a 60% começa o ritual, com 3 selos para uma pessoa", L.fase === 1 && !!L.rit && lista.length === 3 && numSelos(1) === 3, `fase ${L.fase}, ${lista.length} selos, ${F.join(",")}`);
      check("número de selos por jogador, até 6", [1, 2, 3, 4, 5, 8].map(numSelos).join() === "3,4,5,6,6,6");
      const dists = lista.map((s) => distXZ(s.location, e.location));
      check("selos entre 5 e 8 blocos dela, ela no centro", lista.length > 0 && dists.every((d) => d >= 5 && d <= 8) && distXZ(e.location, C) < 1.5, dists.map((d) => d.toFixed(1)).join(" "));
      vida(0.4);
      await wait(2);
      const guardada = await tira();
      check("com selos, só 15% do dano", Math.abs(guardada / normal - RITUAL.guarda) < 0.03, `${normal.toFixed(2)} > ${guardada.toFixed(2)}`);
      const antes = frac();
      for (let i = 0; i < 30; i++) (await wait(10), cura());
      const ganho = frac() - antes;
      check("cura até o teto de 12% e para", L.rit!.curado >= RITUAL.teto - 1e-6 && ganho > 0.07 && ganho <= RITUAL.teto + 0.002 && L.rit!.curado <= RITUAL.teto + 1e-6, `+${(ganho * 100).toFixed(1)}% da vida`);
      check("a cura não devolve a fase nem repete o ritual", L.fase === 1 && L.rituais === 1);

      L.rit!.prazoEm = system.currentTick + 100000; // os testes de pulso e selo passam dos 25 s
      // pulsos: parado apanha, andando não, nunca dois na mesma pessoa
      p.teleport({ x: X + 0.5, y: Y, z: Z - 2.5 });
      F.length = 0;
      cleTeste.semPulso = false;
      let juntos = 0;
      cleTeste.tempos.length = 0;
      for (let i = 0; i < 150; i++) (await wait(1), cura(), (juntos = Math.max(juntos, L.rit?.alvos.size ?? 0)));
      const quandoPulsa = cleTeste.tempos.filter((x) => x[0] === "pulso").map((x) => x[1]);
      const entre = quandoPulsa.slice(1).map((t, i) => t - quandoPulsa[i]);
      check("pulso: acerta quem fica parado", conta("acerto:pulso") > 0, F.join(","));
      check("pulso: duas vozes alternadas, no máximo uma de cada na mesma pessoa", conta("pulso:0") > 0 && conta("pulso:1") > 0 && juntos <= 2, `${juntos}; ${F.join(",")}`);
      check("pulso: nunca dois saem juntos", entre.length > 0 && Math.min(...entre) >= 15, entre.join(" "));
      cleTeste.semPulso = true;
      await wait(70);
      F.length = 0;
      const esq_ = esquivaSempre();
      cleTeste.semPulso = false;
      for (let i = 0; i < 90; i++) (await wait(1), cura());
      cleTeste.semPulso = true;
      await wait(60);
      system.clearRun(esq_);
      r.dodgeUntil = 0;
      check("pulso: esquivar evita as duas vozes", conta("pulso") > 0 && conta("acerto:pulso") === 0, F.join(","));
      await wait(70);
      // cada voz sozinha: de lado em relação ao SELO que mira (andar em volta dela às vezes leva direto para ele)
      for (const voz of [0, 1]) {
      cleTeste.fixo.voz = voz;
      F.length = 0;
      let mirando = "";
      const volta = system.runInterval(() => {
        mirando = L.rit?.alvos.get(p.id + "|" + voz) ?? mirando;
        const q = L.rit?.selos.find((x) => x.id === mirando);
        if (!q?.isValid) return;
        const dq = distXZ(p.location, q.location);
        const a = Math.atan2(p.location.z - q.location.z, p.location.x - q.location.x) + PASSO / dq;
        p.teleport({ x: q.location.x + Math.cos(a) * dq, y: Y, z: q.location.z + Math.sin(a) * dq });
      }, 1);
      cleTeste.semPulso = false;
      for (let i = 0; i < 90; i++) (await wait(1), cura());
      cleTeste.semPulso = true;
      await wait(60);
      system.clearRun(volta);
      check(`pulso ${voz}: andar de lado evita`, conta("pulso:" + voz) > 0 && conta("acerto:pulso") === 0, F.join(","));
      }
      fixa();

      // dois golpes leves por selo; a mira presa volta para ela
      lista = selos();
      p.teleport({ x: lista[0].location.x, y: Y, z: lista[0].location.z - 2 });
      await wait(5);
      (p as unknown as { lookAtLocation(v: object, d: LookDuration): void }).lookAtLocation({ x: lista[0].location.x, y: lista[0].location.y + 0.5, z: lista[0].location.z }, LookDuration.Continuous);
      await wait(10);
      toggleLock(p);
      const travado = lockTarget(p)?.typeId;
      check("a mira presa trava num selo", travado === SELO, travado ?? "nada");
      const alvo: Entity = travado === SELO ? lockTarget(p)! : lista[0];
      dealDamage(alvo, 6, p, "magic");
      await wait(14);
      check("um golpe leve não derruba o selo", living(alvo), `${health(alvo)?.currentValue}`);
      dealDamage(alvo, 6, p, "magic");
      await wait(8);
      check("o segundo golpe derruba", !living(alvo));
      check("quebrado o selo, a mira volta para ela", lockTarget(p)?.id === e.id, lockTarget(p)?.typeId ?? "solta");
      if (lockTarget(p)) toggleLock(p);
      for (const s of selos()) dealDamage(s, 6, p, "magic");
      await wait(14);
      for (const s of selos()) dealDamage(s, 6, p, "magic");
      await wait(10);
      check("sem selos o ritual se parte e ela cai", !L.rit && !!L.aberto && conta("quebra") === 1, F.join(","));
      const parado = frac();
      const naQueda = await tira();
      check("caída: 25% a mais", Math.abs(naQueda / normal - 1.25) < 0.08, `${normal.toFixed(2)} > ${naQueda.toFixed(2)}`);
      await wait(30);
      check("a cura para quando os selos caem", frac() <= parado + 0.001);
      for (let i = 0; i < 12; i++) (await wait(5), cura());
      check("levanta depois de 5 s e a luta segue", conta("levanta") === 1 && !L.aberto, F.join(","));

      // depois do ritual a fase 2 tem golpes novos
      const brechas2 = await solta_(0.4);
      const usados = new Set(F.filter((x) => x.startsWith("usa:")));
      check("fase 2 depois do ritual: correntes e réquiem, sem a chuva nem a dupla", L.fase === 1 && usados.has("usa:correntes") && usados.has("usa:requiem") && !usados.has("usa:chuva") && !usados.has("usa:dupla"), [...usados].join(" "));
      check("luta solta na fase 2: há brecha, e pouca", brechas2 > 0.05 && brechas2 < 0.36, `${(brechas2 * 100).toFixed(0)}% do tempo`);

      // ---- fase 3: segundo ritual, o prazo e a onda ----
      F.length = 0;
      await poe(3);
      vida(0.25);
      await wait(70);
      check("a 30% começa o segundo ritual", L.fase === 2 && L.rituais === 2 && selos().length === 3, F.join(","));
      L.rit!.prazoEm = system.currentTick + 100000;
      F.length = 0;
      cleTeste.semPulso = false;
      for (let i = 0; i < 100; i++) (await wait(1), cura());
      cleTeste.semPulso = true;
      check("segundo ritual: um pulso por vez, como sempre", conta("pulso:0") > 0 && conta("pulso:1") === 0, F.join(","));
      await wait(70);
      const onda = async (modo: "parado" | "esquiva" | "fuga" | "pulo") => {
        if (!L.rit) {
          ritual(e, L); // direto: o teste repete o ritual para provar cada saída
          await wait(60);
        }
        p.teleport({ x: X + 0.5, y: Y, z: Z - (modo === "fuga" ? RITUAL.raioOnda + 2 : 5) + 0.5 });
        cura();
        F.length = 0;
        const fuga = modo === "esquiva" ? esquivaSempre() : undefined;
        const pulo = modo === "pulo" ? system.runInterval(() => p.teleport({ x: X + 0.5, y: Y + 1.3, z: Z - 4.5 }), 1) : undefined;
        L.rit!.prazoEm = system.currentTick + 4;
        for (let i = 0; i < 25; i++) (await wait(4), cura());
        if (fuga !== undefined) system.clearRun(fuga);
        if (pulo !== undefined) system.clearRun(pulo);
        r.dodgeUntil = 0;
        check(`prazo (${modo}): o ritual acaba na onda e os selos somem`, conta("prazo") === 1 && conta("onda") === 1 && !L.rit && !selos().length, F.join(","));
        check(`onda: ${modo === "parado" ? "acerta quem fica parado" : modo + " escapa"}`, modo === "parado" ? conta("acerto:onda") === 1 : conta("acerto:onda") === 0, F.join(","));
        await espera();
        await wait(60);
      };
      for (const m of ["parado", "esquiva", "fuga", "pulo"] as const) await onda(m);
      check("o prazo é de 25 s", RITUAL.prazo === 500);
      L.rituais = 2;
      cleTeste.pausa = false;
      F.length = 0;
      for (let i = 0; i < 200; i++) (await wait(3), cura(), segura(), vida(0.2)); // 30 s: em 15 o sorteio às vezes só mostrava dois
      check("no máximo dois rituais", conta("ritual") === 0 && L.rituais === 2, F.join(","));
      const uso = new Set(F.filter((x) => x.startsWith("usa:")));
      check("luta solta na fase 3: golpes variados", uso.size >= 3, [...uso].join(" "));
      check(`efeitos dentro do teto de ${MAX_EFEITOS}, sem aviso de fora`, cleTeste.maxVivos > 0 && cleTeste.maxVivos <= MAX_EFEITOS && !cleTeste.arte?.negados.aviso, `${cleTeste.maxVivos}`);
        check("os feitiços desenham efeito e aviso (cl_)", ["cl_clarao", "cl_linha", "cl_impacto"].every((q) => cleTeste.arte?.postos.includes(q)), [...new Set(cleTeste.arte?.postos)].join(" "));
      cleTeste.pausa = true;
      await espera();

      check("a luta nunca recomeça com alguém de pé", trocas === 0, `${trocas} vezes`);

      // ---- ninguém de pé: recomeça e os selos somem ----
      await poe(6);
      ritual(e, L);
      await wait(60);
      vida(0.25);
      const havia = selos().length;
      p.teleport({ x: X + 0.5, y: Y + 60, z: Z + 60 });
      L.vistoEm = system.currentTick - 190;
      await wait(30);
      check("sem ninguém de pé por 10 s: recomeça inteira e sem selos", havia > 0 && !cleTeste.lutas.has(e.id) && h().currentValue === h().effectiveMax && !selos().length, `${havia} selos antes, vida ${h().currentValue}`);

      // ---- duas pessoas: 4 selos; a morte dela leva tudo ----
      const q = novo("Coroinha", -8);
      await wait(20);
      q.addEffect("resistance", 2000, { amplifier: 3, showParticles: false });
      p.teleport({ x: X + 0.5, y: Y, z: Z - 6 });
      cura();
      await wait(30);
      L = cleTeste.lutas.get(e.id)!;
      vida(0.55);
      await wait(70);
      check("duas pessoas: 4 selos", selos().length === 4, `${selos().length}`);
      dealDamage(e, 99999, undefined, "override");
      await wait(20);
      check("ela morre e os selos somem", !cleTeste.lutas.has(e.id) && !selos().length, `${selos().length}`);
      check("morta, nenhum desenho sobra", cleTeste.arte?.vivos() === 0, `${cleTeste.arte?.vivos()}`);
    });
  } catch (x) {
    fails++;
    log("ERRO [simcleriga]", String(x), (x as Error).stack ?? "");
  }
  cleTeste.pausa = cleTeste.semPulso = false;
  cleTeste.fixo = {};
  try {
    for (const t of ["fendas_teste", "fendas_boss_add"]) for (const e of dim.getEntities({ tags: [t], location: C, maxDistance: 80 })) e.remove();
    for (const s of sims) (s as unknown as { disconnect(): void }).disconnect();
  } catch (x) {
    log("[simcleriga] limpeza falhou", String(x));
  }
  parar();
  log(`===== SIM (${nome}) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcleriga") void run();
  if (ev.id === "fendas:simclerigagolpes") void run("golpes");
  if (ev.id === "fendas:simclerigaritual") void run("ritual");
});
